"""Offline, deterministic "mock LLM".

It is NOT a real model. It uses simple keyword rules so every lab can run
without AWS credentials, API keys or a GPU. Its behaviour (documented in
common/README.md):

1. Tools given + no tool result yet  -> picks the tool whose name/description
   best matches the user text and fills arguments from the text.
2. Tool results present              -> calls another matching tool (for
   multi-part questions joined by "and") or writes a final answer.
3. Prompt contains <context>...</context> or "Context:" -> extractive answer:
   returns the context sentences that best match the question, or
   "I don't know" when nothing matches.
4. Prompt asks for JSON and shows a JSON example -> returns JSON with the same
   keys, filled using heuristics (sentiment, numbers, ids, scores...).
5. Otherwise -> a short built-in definition for common GenAI terms, or a
   generic reply. Temperature > 0 adds random variation.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
from typing import Any

STOPWORDS = set(
    """a an the is are was were be been being to of and or in on at for with by from as it its this that
    these those what which who whom how why when where do does did can could should would will shall may
    might must i you he she we they me my your our their his her them us please tell about give show me
    explain describe into than then so if not no yes also just only very there here have has had any some
    all each per vs""".split()
)

SYNONYMS = {
    "refund": "refund", "return": "refund", "reimburse": "refund", "money": "refund",
    "cancel": "cancel", "terminate": "cancel", "stop": "cancel",
    "price": "cost", "cost": "cost", "fee": "cost", "charge": "cost", "bill": "cost", "pricing": "cost",
    "error": "issue", "bug": "issue", "problem": "issue", "issue": "issue", "fail": "issue", "broken": "issue",
    "login": "login", "signin": "login", "password": "login", "logon": "login",
    "ship": "deliver", "deliver": "deliver", "delivery": "deliver", "shipping": "deliver",
    "car": "vehicle", "automobile": "vehicle", "vehicle": "vehicle",
    "doctor": "physician", "physician": "physician",
    "leave": "leave", "vacation": "leave", "holiday": "leave", "pto": "leave",
}

POSITIVE = set("good great excellent love amazing happy fast helpful awesome perfect satisfied nice best smooth easy".split())
NEGATIVE = set("bad terrible awful hate slow broken angry worst poor disappointed refund issue fail never late rude useless".split())

GLOSSARY = {
    "rag": "RAG (Retrieval-Augmented Generation) retrieves relevant documents and adds them to the prompt so the LLM answers from your data, with citations.",
    "embedding": "An embedding is a list of numbers (a vector) that represents the meaning of text; similar meanings produce nearby vectors.",
    "token": "A token is a small piece of text (about 4 characters in English). LLMs read, write and bill by tokens.",
    "agent": "An AI agent is an LLM in a loop that decides which tools to call, observes results and continues until the goal is done.",
    "prompt": "A prompt is the instruction and context you send to an LLM; clear role, task, context and output format give better answers.",
    "bedrock": "Amazon Bedrock is a fully managed AWS service that gives API access to foundation models (Claude, Nova, Llama, Titan...) with security and guardrails.",
    "mcp": "MCP (Model Context Protocol) is an open standard that lets AI apps connect to tools and data through reusable servers.",
    "langgraph": "LangGraph builds stateful agent workflows as graphs of nodes and edges, with loops, memory and human-in-the-loop.",
    "langchain": "LangChain is a framework with standard interfaces for models, prompts, retrievers and tools, composed with LCEL pipes.",
    "guardrail": "Guardrails are safety checks around an LLM: block harmful topics, redact PII, detect prompt injection and check grounding.",
    "fine": "Fine-tuning continues training a model on your labelled examples to teach a style, format or domain behaviour.",
    "eval": "Evals measure LLM quality with a golden dataset and metrics such as correctness, faithfulness and relevance.",
    "llm": "A Large Language Model predicts the next token; trained on huge text data, it can answer, summarise, classify and reason.",
    "llmops": "LLMOps is running LLM apps in production: tracing, cost tracking, caching, retries, prompt versioning and monitoring.",
}

GENERIC_REPLIES = [
    "That is a good question. In short: break the problem into steps, measure results, and iterate.",
    "Here is a short answer: start simple, test with real examples, then improve step by step.",
    "Good question! A practical approach is to prototype quickly, evaluate, and harden for production.",
]


# --------------------------------------------------------------------------- text utils
def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def stem(word: str) -> str:
    for suffix in ("ing", "ed", "es", "s"):
        if len(word) > 4 and word.endswith(suffix):
            word = word[: -len(suffix)]
            break
    return SYNONYMS.get(word, word)


def keywords(text: str) -> list[str]:
    return [stem(w) for w in words(text) if w not in STOPWORDS and len(w) > 1]


def overlap(query: str, doc: str) -> float:
    """Fraction of query keywords found in doc (0..1)."""
    # Compare 6-char prefixes so "calculate" ~ "calculator", "summarise" ~ "summary".
    q = {w[:6] for w in keywords(query)}
    d = {w[:6] for w in keywords(doc)}
    return len(q & d) / len(q) if q else 0.0


def approx_tokens(text: str) -> int:
    return max(1, round(len(text) / 4))


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [p.strip(" -*\t") for p in parts if len(p.strip()) > 3]


def sentiment(text: str) -> str:
    ws = set(words(text))
    pos, neg = len(ws & POSITIVE), len(ws & NEGATIVE)
    if pos > neg:
        return "positive"
    if neg > pos:
        return "negative"
    return "neutral"


def extract_tag(text: str, tag: str) -> str | None:
    m = re.search(rf"<{tag}>(.*?)</{tag}>", text, re.S | re.I)
    return m.group(1).strip() if m else None


def extract_json_template(text: str) -> dict | None:
    """Find the first {...} block in text that parses as a JSON object."""
    for start in [m.start() for m in re.finditer(r"\{", text)]:
        depth = 0
        for i in range(start, len(text)):
            if text[i] == "{":
                depth += 1
            elif text[i] == "}":
                depth -= 1
                if depth == 0:
                    try:
                        obj = json.loads(text[start : i + 1])
                        if isinstance(obj, dict) and obj:
                            return obj
                    except json.JSONDecodeError:
                        pass
                    break
    return None


# --------------------------------------------------------------------------- value filling
def _score_1_to_5(prompt: str) -> int:
    answer = extract_tag(prompt, "answer") or ""
    reference = (
        extract_tag(prompt, "reference")
        or extract_tag(prompt, "context")
        or extract_tag(prompt, "expected")
        or ""
    )
    if not answer or not reference:
        return 3
    if "don't know" in answer.lower() or "do not know" in answer.lower():
        return 2
    sim = overlap(answer, reference)
    return max(1, min(5, 1 + round(sim * 4)))


def _value_for(key: str, spec: dict, text: str, prompt: str, numbers: list[str]) -> Any:
    k = key.lower()
    typ = spec.get("type")
    options = spec.get("enum")
    if options:
        if "sentiment" in k and sentiment(text) in options:
            return sentiment(text)
        best = max(options, key=lambda o: overlap(str(o), text))
        return best if overlap(str(best), text) > 0 else options[0]
    if "sentiment" in k:
        return sentiment(text)
    if typ in ("number", "integer"):
        if k in ("score", "rating", "faithfulness", "relevance", "correctness"):
            return _score_1_to_5(prompt)
        if k in ("confidence", "probability"):
            return 0.8
        val = float(numbers.pop(0)) if numbers else 0
        return int(val) if typ == "integer" else val
    if typ == "boolean":
        if any(w in k for w in ("urgent", "escalat")):
            return bool(set(words(text)) & {"urgent", "asap", "immediately", "angry", "lawyer", "escalate"})
        if any(w in k for w in ("grounded", "faithful", "supported", "pass")):
            return _score_1_to_5(prompt) >= 4
        return bool(set(words(k)) & set(words(text)))
    if typ == "array":
        return list(dict.fromkeys(keywords(text)))[:3]
    if typ == "object":
        return fill_from_schema(spec, text, prompt)
    # strings
    if re.search(r"(^|_)id$|order|ticket|claim", k):
        m = re.search(r"\b[A-Z]{2,6}-?\d{2,}\b", text)
        if m:
            return m.group(0)
    if "email" in k:
        m = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text)
        return m.group(0) if m else ""
    if k in ("city", "location", "place", "destination"):
        m = re.search(r"\b(?:in|for|at|to)\s+([A-Z][a-zA-Z]+(?:\s[A-Z][a-zA-Z]+)?)", text)
        return m.group(1) if m else "Unknown"
    if "expression" in k or k in ("expr", "formula"):
        cands = re.findall(r"[\d\.\s\+\-\*/\(\)%]+", text)
        cands = [c.strip() for c in cands if re.search(r"\d\s*[\+\-\*/%]\s*\d", c)]
        return max(cands, key=len) if cands else "0"
    if k in ("currency", "from_currency", "to_currency"):
        codes = re.findall(r"\b[A-Z]{3}\b", text)
        idx = 1 if k == "to_currency" else 0
        return codes[idx] if len(codes) > idx else "USD"
    if "name" in k:
        m = re.search(r"\b([A-Z][a-z]+(?:\s[A-Z][a-z]+)+)\b", text)
        return m.group(1) if m else ""
    if any(w in k for w in ("summary", "reason", "explanation", "rationale")):
        sents = split_sentences(text)
        return sents[0][:160] if sents else text[:160]
    if any(w in k for w in ("category", "topic", "intent", "label", "department")):
        desc = spec.get("description", "")
        opts = re.findall(r"[a-z_]+", desc.split(":", 1)[1]) if ":" in desc else []
        if opts:
            return max(opts, key=lambda o: overlap(o.replace("_", " "), text))
        kws = keywords(text)
        return kws[0] if kws else "general"
    return text.strip()[:200]


def fill_from_schema(schema: dict, text: str, prompt: str = "") -> dict:
    numbers = re.findall(r"-?\d+(?:\.\d+)?", text)
    props = schema.get("properties", {})
    return {k: _value_for(k, v or {}, text, prompt, numbers) for k, v in props.items()}


def fill_from_template(template: dict, text: str, prompt: str) -> dict:
    """Build a schema from an example JSON object, then fill it."""
    props: dict[str, dict] = {}
    for k, v in template.items():
        if isinstance(v, bool):
            props[k] = {"type": "boolean"}
        elif isinstance(v, (int, float)):
            props[k] = {"type": "number"}
        elif isinstance(v, list):
            props[k] = {"type": "array"}
        elif isinstance(v, dict):
            props[k] = {"type": "object", "properties": {kk: {"type": "string"} for kk in v}}
        elif isinstance(v, str) and "|" in v:
            props[k] = {"type": "string", "enum": [o.strip() for o in v.split("|")]}
        else:
            props[k] = {"type": "string"}
    result = fill_from_schema({"properties": props}, text, prompt)
    for k, v in template.items():
        if isinstance(v, int) and not isinstance(v, bool) and isinstance(result.get(k), float):
            result[k] = int(result[k])
    return result


# --------------------------------------------------------------------------- engine
class MockEngine:
    model_id = "mock-llm"

    def respond(
        self,
        system: str,
        messages: list[dict],
        tools: list[dict] | None = None,
        tool_choice: str | None = None,
        temperature: float = 0.0,
    ) -> tuple[str, list[dict]]:
        """Return (text, tool_calls). tool_calls = [{"id","name","args"}]."""
        last_user_idx = max((i for i, m in enumerate(messages) if m["role"] == "user"), default=-1)
        user_text = messages[last_user_idx]["content"] if last_user_idx >= 0 else ""
        after = messages[last_user_idx + 1 :]
        tool_results = [m for m in after if m["role"] == "tool"]
        called = {tc["name"] for m in after if m["role"] == "assistant" for tc in m.get("tool_calls", [])}
        full_prompt = f"{system}\n{user_text}"

        if tools:
            call = self._maybe_call_tool(user_text, tools, tool_choice, called, bool(tool_results), full_prompt)
            if call:
                return "", [call]
            if tool_results:
                facts = "; ".join(str(m["content"]) for m in tool_results)
                return f"Based on the tool results: {facts}", []

        rng = random.Random(self._seed(full_prompt) if temperature <= 0 else None)

        if "json" in full_prompt.lower():
            template = extract_json_template(system) or extract_json_template(user_text)
            if template:
                payload = extract_tag(user_text, "input") or extract_tag(user_text, "text") or user_text
                return json.dumps(fill_from_template(template, payload, full_prompt)), []

        context = extract_tag(full_prompt, "context") or self._section(full_prompt, "context")
        if context:
            question = extract_tag(user_text, "question") or extract_tag(full_prompt, "question") or user_text
            question = question.split("Question:")[-1]
            return self._extractive_answer(context, question), []

        lowered = user_text.lower()
        if "summar" in lowered:
            body = max(user_text.split("\n\n"), key=len)
            sents = split_sentences(body)
            return " ".join(sents[1:3] if len(sents) > 2 else sents[:2]), []

        for key, definition in GLOSSARY.items():
            if re.search(rf"\b{key}", lowered):
                if temperature > 0.7:
                    return rng.choice(["Sure! ", "Great question. ", "In simple words: "]) + definition, []
                return definition, []
        return rng.choice(GENERIC_REPLIES), []

    # ----------------------------------------------------------------------- helpers
    @staticmethod
    def _seed(text: str) -> int:
        return int(hashlib.md5(text.encode()).hexdigest()[:8], 16)

    @staticmethod
    def _section(text: str, label: str) -> str | None:
        m = re.search(rf"{label}\s*:\s*(.+?)(?:\n\s*question\s*:|\Z)", text, re.S | re.I)
        return m.group(1).strip() if m else None

    @staticmethod
    def _extractive_answer(context: str, question: str) -> str:
        sents = split_sentences(context)
        scored = sorted(((overlap(question, s), i, s) for i, s in enumerate(sents)), reverse=True)
        best = [x for x in scored if x[0] >= 0.25][:2]
        if not best:
            return "I don't know based on the provided context."
        best.sort(key=lambda x: x[1])
        return " ".join(s for _, _, s in best)

    def _maybe_call_tool(self, user_text, tools, tool_choice, called, have_results, full_prompt):
        forced = None
        if tool_choice and tool_choice not in ("auto", "none", "any"):
            forced = next((t for t in tools if t["name"] == tool_choice), None)
        elif tool_choice == "any" and len(tools) == 1:
            forced = tools[0]
        if forced:
            if forced["name"] in called:
                return None
            return self._make_call(forced, user_text, full_prompt)

        def score(t):
            return overlap(t["name"].replace("_", " ") + " " + t.get("description", ""), user_text) + overlap(
                user_text, t["name"].replace("_", " ") + " " + t.get("description", "")
            )

        ranked = sorted((t for t in tools if t["name"] not in called), key=score, reverse=True)
        if not ranked or score(ranked[0]) < 0.15:
            return None
        if have_results and not re.search(r"\band\b|\balso\b|\bthen\b", user_text.lower()):
            return None
        return self._make_call(ranked[0], user_text, full_prompt)

    def _make_call(self, tool, user_text, full_prompt):
        args = fill_from_schema(tool.get("parameters", {}), user_text, full_prompt)
        call_id = "call_" + hashlib.md5((tool["name"] + user_text).encode()).hexdigest()[:8]
        return {"id": call_id, "name": tool["name"], "args": args}
