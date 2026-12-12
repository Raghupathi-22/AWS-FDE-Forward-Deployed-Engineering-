"""LangChain / LangGraph adapters.

    from common.lc_models import get_chat_model, get_lc_embeddings
    model = get_chat_model()          # a real LangChain BaseChatModel
    model.invoke("hello")

Backends:
  bedrock -> langchain_aws.ChatBedrockConverse   (pip install langchain-aws)
  openai  -> langchain_openai.ChatOpenAI
  ollama  -> langchain_ollama.ChatOllama
  mock    -> MockChatModel (offline, supports tools + structured output)
"""
from __future__ import annotations

from typing import Any, Sequence

from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from langchain_core.utils.function_calling import convert_to_openai_tool

from common import config
from common.embeddings import MockEmbedder
from common.llm import resolve_backend
from common.mock_llm import MockEngine, approx_tokens


def _text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(c.get("text", "") if isinstance(c, dict) else str(c) for c in content)
    return str(content)


class MockChatModel(BaseChatModel):
    """Offline LangChain chat model backed by common.mock_llm.MockEngine."""

    temperature: float = 0.0
    bound_tools: list[dict] = []
    tool_choice: str | None = None

    @property
    def _llm_type(self) -> str:
        return "mock-llm"

    def bind_tools(self, tools: Sequence[Any], *, tool_choice: str | None = None, **kwargs: Any):
        specs = [convert_to_openai_tool(t)["function"] for t in tools]
        if tool_choice is True:
            tool_choice = "any"
        return self.model_copy(update={"bound_tools": specs, "tool_choice": tool_choice})

    def _generate(self, messages: list[BaseMessage], stop=None, run_manager=None, **kwargs: Any) -> ChatResult:
        system, neutral = "", []
        for m in messages:
            if isinstance(m, SystemMessage):
                system += _text(m.content) + "\n"
            elif isinstance(m, HumanMessage):
                neutral.append({"role": "user", "content": _text(m.content)})
            elif isinstance(m, ToolMessage):
                neutral.append({"role": "tool", "content": _text(m.content), "tool_call_id": m.tool_call_id})
            elif isinstance(m, AIMessage):
                neutral.append({
                    "role": "assistant",
                    "content": _text(m.content),
                    "tool_calls": [{"id": tc["id"], "name": tc["name"], "args": tc["args"]} for tc in m.tool_calls],
                })
        text, calls = MockEngine().respond(system, neutral, self.bound_tools or None, self.tool_choice, self.temperature)
        prompt = system + "".join(m["content"] for m in neutral)
        in_tok, out_tok = approx_tokens(prompt), approx_tokens(text) if text else 10
        msg = AIMessage(
            content=text,
            tool_calls=[{"name": c["name"], "args": c["args"], "id": c["id"], "type": "tool_call"} for c in calls],
            usage_metadata={"input_tokens": in_tok, "output_tokens": out_tok, "total_tokens": in_tok + out_tok},
            response_metadata={"model_name": "mock-llm"},
        )
        return ChatResult(generations=[ChatGeneration(message=msg)])


class MockLCEmbeddings(Embeddings):
    def __init__(self) -> None:
        self._e = MockEmbedder()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._e.embed_many(texts)

    def embed_query(self, text: str) -> list[float]:
        return self._e.embed(text)


def get_chat_model(temperature: float = 0.0, backend: str | None = None, model: str | None = None) -> BaseChatModel:
    """Same model selection rules as common.llm.get_llm (argument > --model > GENAI_MODEL > default)."""
    name = resolve_backend(backend)
    model = config.requested_model(model)
    if name == "bedrock":
        try:
            from langchain_aws import ChatBedrockConverse
        except ImportError as e:
            raise ImportError("Run: pip install langchain-aws") from e
        return ChatBedrockConverse(
            model=model or config.BEDROCK_CHAT_MODEL, region_name=config.AWS_REGION,
            credentials_profile_name=config.AWS_PROFILE, temperature=temperature,
        )
    if name == "openai":
        from langchain_openai import ChatOpenAI

        return ChatOpenAI(model=model or config.OPENAI_CHAT_MODEL, temperature=temperature)
    if name == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(model=model or config.OLLAMA_CHAT_MODEL, base_url=config.OLLAMA_URL, temperature=temperature)
    return MockChatModel(temperature=temperature)


def get_lc_embeddings(backend: str | None = None) -> Embeddings:
    name = resolve_backend(backend)
    if name == "bedrock":
        from langchain_aws import BedrockEmbeddings

        return BedrockEmbeddings(model_id=config.BEDROCK_EMBED_MODEL, region_name=config.AWS_REGION,
                                 credentials_profile_name=config.AWS_PROFILE)
    if name == "openai":
        from langchain_openai import OpenAIEmbeddings

        return OpenAIEmbeddings(model=config.OPENAI_EMBED_MODEL)
    if name == "ollama":
        from langchain_ollama import OllamaEmbeddings

        return OllamaEmbeddings(model=config.OLLAMA_EMBED_MODEL, base_url=config.OLLAMA_URL)
    return MockLCEmbeddings()
