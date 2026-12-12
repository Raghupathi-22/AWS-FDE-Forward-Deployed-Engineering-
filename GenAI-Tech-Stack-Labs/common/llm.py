"""One simple LLM interface for every lab.

    from common.llm import get_llm
    llm = get_llm()                       # picks backend from GENAI_BACKEND
    r = llm.chat([{"role": "user", "content": "Hi"}], system="Be brief")
    print(r.text, r.usage, r.cost_usd)

Message format (provider-neutral):
    {"role": "user" | "assistant" | "tool", "content": str,
     "tool_calls": [{"id", "name", "args"}]   # assistant only
     "tool_call_id": str}                     # tool only
Tool format:
    {"name": str, "description": str, "parameters": <JSON schema>}
"""
from __future__ import annotations

import json
import time
import urllib.request
from dataclasses import dataclass, field
from typing import Iterator

from common import config
from common.mock_llm import MockEngine, approx_tokens


@dataclass
class LLMResponse:
    text: str
    tool_calls: list[dict] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: float = 0.0
    model: str = ""
    stop_reason: str = ""

    @property
    def usage(self) -> dict:
        return {"input_tokens": self.input_tokens, "output_tokens": self.output_tokens}

    @property
    def cost_usd(self) -> float:
        pin, pout = config.price_for(self.model)
        return (self.input_tokens * pin + self.output_tokens * pout) / 1_000_000


class BaseLLM:
    backend = "base"
    model = ""

    def chat(
        self,
        messages: list[dict],
        system: str = "",
        tools: list[dict] | None = None,
        tool_choice: str | None = None,
        temperature: float = 0.0,
        max_tokens: int = 512,
        top_p: float | None = None,
    ) -> LLMResponse:
        raise NotImplementedError

    def stream(self, messages: list[dict], system: str = "", temperature: float = 0.0, max_tokens: int = 512) -> Iterator[str]:
        yield self.chat(messages, system=system, temperature=temperature, max_tokens=max_tokens).text

    def ask(self, prompt: str, system: str = "", **kwargs) -> str:
        """Shortcut for a single-turn question."""
        return self.chat([{"role": "user", "content": prompt}], system=system, **kwargs).text


# --------------------------------------------------------------------------- Mock
class MockLLM(BaseLLM):
    backend = "mock"
    model = "mock-llm"

    def __init__(self) -> None:
        self.engine = MockEngine()

    def chat(self, messages, system="", tools=None, tool_choice=None, temperature=0.0, max_tokens=512, top_p=None):
        start = time.perf_counter()
        text, calls = self.engine.respond(system, messages, tools, tool_choice, temperature)
        words = text.split()
        approx_words = max(1, int(max_tokens * 0.75))
        truncated = len(words) > approx_words
        if truncated:
            text = " ".join(words[:approx_words])
        prompt_text = system + "".join(str(m.get("content", "")) for m in messages)
        return LLMResponse(
            text=text,
            tool_calls=calls,
            input_tokens=approx_tokens(prompt_text),
            output_tokens=approx_tokens(text) if text else 10,
            latency_ms=(time.perf_counter() - start) * 1000,
            model=self.model,
            stop_reason="tool_use" if calls else ("max_tokens" if truncated else "end_turn"),
        )

    def stream(self, messages, system="", temperature=0.0, max_tokens=512):
        text = self.chat(messages, system=system, temperature=temperature, max_tokens=max_tokens).text
        for word in text.split(" "):
            time.sleep(0.03)
            yield word + " "


# --------------------------------------------------------------------------- Bedrock
class BedrockLLM(BaseLLM):
    """Uses the Bedrock Converse API (same request shape for every model)."""

    backend = "bedrock"

    def __init__(self, model: str | None = None) -> None:
        import boto3

        session = boto3.Session(profile_name=config.AWS_PROFILE, region_name=config.AWS_REGION)
        self.client = session.client("bedrock-runtime")
        self.model = model or config.BEDROCK_CHAT_MODEL

    @staticmethod
    def _to_converse(messages: list[dict]) -> list[dict]:
        out: list[dict] = []
        for m in messages:
            if m["role"] == "user":
                out.append({"role": "user", "content": [{"text": m["content"]}]})
            elif m["role"] == "assistant":
                blocks = [{"text": m["content"]}] if m.get("content") else []
                for tc in m.get("tool_calls", []):
                    blocks.append({"toolUse": {"toolUseId": tc["id"], "name": tc["name"], "input": tc["args"]}})
                out.append({"role": "assistant", "content": blocks})
            elif m["role"] == "tool":
                block = {"toolResult": {"toolUseId": m["tool_call_id"], "content": [{"text": str(m["content"])}]}}
                # Bedrock wants all tool results of one turn inside ONE user message.
                if out and out[-1]["role"] == "user" and "toolResult" in out[-1]["content"][0]:
                    out[-1]["content"].append(block)
                else:
                    out.append({"role": "user", "content": [block]})
        return out

    def _request(self, messages, system, tools, tool_choice, temperature, max_tokens, top_p) -> dict:
        req: dict = {
            "modelId": self.model,
            "messages": self._to_converse(messages),
            "inferenceConfig": {"maxTokens": max_tokens, "temperature": temperature},
        }
        if top_p is not None:
            req["inferenceConfig"]["topP"] = top_p
        if system:
            req["system"] = [{"text": system}]
        if tools:
            cfg: dict = {
                "tools": [
                    {"toolSpec": {"name": t["name"], "description": t["description"], "inputSchema": {"json": t["parameters"]}}}
                    for t in tools
                ]
            }
            if tool_choice == "any":
                cfg["toolChoice"] = {"any": {}}
            elif tool_choice and tool_choice not in ("auto", "none"):
                cfg["toolChoice"] = {"tool": {"name": tool_choice}}
            req["toolConfig"] = cfg
        return req

    def chat(self, messages, system="", tools=None, tool_choice=None, temperature=0.0, max_tokens=512, top_p=None):
        start = time.perf_counter()
        resp = self.client.converse(**self._request(messages, system, tools, tool_choice, temperature, max_tokens, top_p))
        text, calls = "", []
        for block in resp["output"]["message"]["content"]:
            if "text" in block:
                text += block["text"]
            elif "toolUse" in block:
                tu = block["toolUse"]
                calls.append({"id": tu["toolUseId"], "name": tu["name"], "args": tu["input"]})
        return LLMResponse(
            text=text,
            tool_calls=calls,
            input_tokens=resp["usage"]["inputTokens"],
            output_tokens=resp["usage"]["outputTokens"],
            latency_ms=(time.perf_counter() - start) * 1000,
            model=self.model,
            stop_reason=resp.get("stopReason", ""),
        )

    def stream(self, messages, system="", temperature=0.0, max_tokens=512):
        req = self._request(messages, system, None, None, temperature, max_tokens, None)
        resp = self.client.converse_stream(**req)
        for event in resp["stream"]:
            delta = event.get("contentBlockDelta", {}).get("delta", {})
            if "text" in delta:
                yield delta["text"]


# --------------------------------------------------------------------------- OpenAI / Ollama
class OpenAICompatLLM(BaseLLM):
    """OpenAI API, or Ollama through its OpenAI-compatible /v1 endpoint."""

    def __init__(self, backend: str = "openai", model: str | None = None) -> None:
        from openai import OpenAI

        self.backend = backend
        if backend == "ollama":
            self.client = OpenAI(base_url=f"{config.OLLAMA_URL}/v1", api_key="ollama")
            self.model = model or config.OLLAMA_CHAT_MODEL
        else:
            self.client = OpenAI()
            self.model = model or config.OPENAI_CHAT_MODEL

    @staticmethod
    def _to_openai(messages: list[dict], system: str) -> list[dict]:
        out: list[dict] = [{"role": "system", "content": system}] if system else []
        for m in messages:
            if m["role"] == "assistant" and m.get("tool_calls"):
                out.append({
                    "role": "assistant",
                    "content": m.get("content") or None,
                    "tool_calls": [
                        {"id": tc["id"], "type": "function", "function": {"name": tc["name"], "arguments": json.dumps(tc["args"])}}
                        for tc in m["tool_calls"]
                    ],
                })
            elif m["role"] == "tool":
                out.append({"role": "tool", "tool_call_id": m["tool_call_id"], "content": str(m["content"])})
            else:
                out.append({"role": m["role"], "content": m["content"]})
        return out

    def chat(self, messages, system="", tools=None, tool_choice=None, temperature=0.0, max_tokens=512, top_p=None):
        start = time.perf_counter()
        kwargs: dict = {"model": self.model, "messages": self._to_openai(messages, system),
                        "temperature": temperature, "max_tokens": max_tokens}
        if top_p is not None:
            kwargs["top_p"] = top_p
        if tools:
            kwargs["tools"] = [{"type": "function", "function": t} for t in tools]
            if tool_choice == "any":
                kwargs["tool_choice"] = "required"
            elif tool_choice and tool_choice not in ("auto", "none"):
                kwargs["tool_choice"] = {"type": "function", "function": {"name": tool_choice}}
        resp = self.client.chat.completions.create(**kwargs)
        msg = resp.choices[0].message
        calls = [
            {"id": tc.id, "name": tc.function.name, "args": json.loads(tc.function.arguments or "{}")}
            for tc in (msg.tool_calls or [])
        ]
        return LLMResponse(
            text=msg.content or "",
            tool_calls=calls,
            input_tokens=resp.usage.prompt_tokens if resp.usage else 0,
            output_tokens=resp.usage.completion_tokens if resp.usage else 0,
            latency_ms=(time.perf_counter() - start) * 1000,
            model=self.model,
            stop_reason=resp.choices[0].finish_reason or "",
        )

    def stream(self, messages, system="", temperature=0.0, max_tokens=512):
        resp = self.client.chat.completions.create(
            model=self.model, messages=self._to_openai(messages, system),
            temperature=temperature, max_tokens=max_tokens, stream=True,
        )
        for chunk in resp:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content


# --------------------------------------------------------------------------- selection
def _bedrock_available() -> bool:
    try:
        import boto3

        creds = boto3.Session(profile_name=config.AWS_PROFILE, region_name=config.AWS_REGION).get_credentials()
        return creds is not None and creds.get_frozen_credentials().access_key is not None
    except Exception:
        return False


def _ollama_available() -> bool:
    try:
        with urllib.request.urlopen(f"{config.OLLAMA_URL}/api/tags", timeout=1):
            return True
    except Exception:
        return False


_resolved: str | None = None


def resolve_backend(backend: str | None = None) -> str:
    """auto -> bedrock (if AWS creds) -> openai (if key) -> ollama (if running) -> mock."""
    global _resolved
    choice = (backend or config.backend_from_model() or config.requested_backend()).lower()
    if choice != "auto":
        return choice
    if _resolved:
        return _resolved
    import os

    if _bedrock_available():
        _resolved = "bedrock"
    elif os.getenv("OPENAI_API_KEY"):
        _resolved = "openai"
    elif _ollama_available():
        _resolved = "ollama"
    else:
        _resolved = "mock"
    return _resolved


def get_llm(backend: str | None = None, model: str | None = None) -> BaseLLM:
    """Pick the model at run time. Priority for the model name:
    get_llm(model=...) > --model flag > GENAI_MODEL env var > backend default.
    Examples:  get_llm(model="claude-haiku")   |   python script.py --model nova-pro
               $env:GENAI_MODEL="ollama:llama3.2"
    """
    name = resolve_backend(backend)
    model = config.requested_model(model)
    if name == "bedrock":
        return BedrockLLM(model)
    if name in ("openai", "ollama"):
        return OpenAICompatLLM(name, model)
    if name == "mock":
        return MockLLM()
    raise ValueError(f"Unknown backend: {name}")


def banner(title: str) -> None:
    """Print a header showing which backend the lab is using."""
    name = resolve_backend()
    print("=" * 70)
    model = "mock-llm" if name == "mock" else (config.requested_model() or "backend default")
    print(f"{title}   [backend: {name} | model: {model}]")
    if name == "mock":
        print("(offline mock model - set GENAI_BACKEND=bedrock for real answers)")
    print("=" * 70)
