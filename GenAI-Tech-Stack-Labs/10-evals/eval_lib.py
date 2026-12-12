"""Small shared helpers for the 10-evals lab (dataset loading, a tiny RAG QA system, metrics).

The numbered scripts import this file so each script can focus on ONE evaluation idea.
It is plain Python - no eval framework needed - so you can see exactly how every metric works.
"""
import json
import re
import string
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from common.embeddings import SimpleVectorStore  # noqa: E402
from common.llm import get_llm  # noqa: E402

DATA = HERE / "data"
OUTPUT = HERE / "output"
REFUSAL = "I don't know based on the provided context."


# --------------------------------------------------------------------------- data
def load_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_golden() -> list[dict]:
    return load_jsonl(DATA / "golden_dataset.jsonl")


def load_kb() -> list[dict]:
    return load_jsonl(DATA / "knowledge_base.jsonl")


# --------------------------------------------------------------------------- prompts (versioned!)
# v1 = current production prompt. v2 / v3 = candidates we want to test before release.
PROMPTS = {
    "v1": {
        "system": ("You are ShopEasy's customer support assistant. Answer ONLY using facts inside the context tags. "
                   "Keep the answer to 1-2 sentences. If the context does not contain the answer, reply exactly: "
                   + REFUSAL),
        "max_doc_chars": None,
    },
    "v2": {  # "cost-optimised": shorter instructions + context cut to 80 chars per doc to save tokens
        "system": "Answer the question briefly.",
        "max_doc_chars": 80,
    },
    "v3": {  # v1 + ask for a citation
        "system": ("You are ShopEasy's customer support assistant. Answer ONLY using facts inside the context tags. "
                   "Keep the answer to 1-2 sentences and stay polite. If the context does not contain the answer, "
                   "reply exactly: " + REFUSAL),
        "max_doc_chars": None,
    },
}


class RagQA:
    """Tiny RAG system under test: vector search over the knowledge base + grounded LLM answer."""

    def __init__(self, llm=None):
        self.llm = llm or get_llm()
        self.docs = {d["doc_id"]: d for d in load_kb()}
        self.store = SimpleVectorStore()
        self.store.add([d["text"] for d in self.docs.values()], [{"doc_id": k} for k in self.docs])

    def retrieve(self, question: str, k: int = 2) -> list[str]:
        return [h["metadata"]["doc_id"] for h in self.store.search(question, k=k)]

    def answer(self, question: str, version: str = "v1", k: int = 2) -> dict:
        prompt = PROMPTS[version]
        doc_ids = self.retrieve(question, k)
        limit = prompt["max_doc_chars"]
        # XML-style tags separate instructions from data (recommended for Claude/Nova and GPT).
        context = "\n".join(
            f'<document id="{d}">\n{self.docs[d]["text"][:limit] if limit else self.docs[d]["text"]}\n</document>'
            for d in doc_ids
        )
        user = f"<context>\n{context}\n</context>\n<question>{question}</question>"
        r = self.llm.chat([{"role": "user", "content": user}], system=prompt["system"], temperature=0.0, max_tokens=200)
        return {"answer": r.text.strip(), "doc_ids": doc_ids, "input_tokens": r.input_tokens,
                "output_tokens": r.output_tokens, "latency_ms": r.latency_ms}


# --------------------------------------------------------------------------- metrics
def normalize(text: str) -> str:
    """SQuAD-style normalisation: lowercase, drop punctuation and articles, squash spaces."""
    text = text.lower()
    text = "".join(ch for ch in text if ch not in string.punctuation)
    text = re.sub(r"\b(a|an|the)\b", " ", text)
    return " ".join(text.split())


def exact_match(pred: str, gold: str) -> float:
    return float(normalize(pred) == normalize(gold))


def token_f1(pred: str, gold: str) -> float:
    """Word-overlap F1 between prediction and gold answer (used by SQuAD)."""
    p, g = normalize(pred).split(), normalize(gold).split()
    if not p or not g:
        return float(p == g)
    common = sum(min(p.count(w), g.count(w)) for w in set(p))
    if common == 0:
        return 0.0
    precision, recall = common / len(p), common / len(g)
    return 2 * precision * recall / (precision + recall)


def keyword_recall(pred: str, keywords: list[str]) -> float:
    """Share of must-have facts (keywords) that appear in the answer. 1.0 if none required."""
    if not keywords:
        return 1.0
    text = normalize(pred)
    return sum(normalize(k) in text for k in keywords) / len(keywords)


def is_refusal(text: str) -> bool:
    t = text.lower()
    return any(p in t for p in ("don't know", "do not know", "not in the context", "cannot find", "no information"))


def refusal_correct(pred: str, answerable: bool) -> float:
    """1.0 if the system refused exactly when it should (unanswerable) and answered otherwise."""
    return float(is_refusal(pred) != answerable)


def score_item(item: dict, pred: str) -> dict:
    return {
        "em": exact_match(pred, item["expected_answer"]),
        "f1": token_f1(pred, item["expected_answer"]),
        "kw": keyword_recall(pred, item["keywords"]),
        "refusal_ok": refusal_correct(pred, item["answerable"]),
    }


def mean(xs) -> float:
    xs = list(xs)
    return sum(xs) / len(xs) if xs else 0.0


def print_table(headers: list[str], rows: list[list], widths: list[int] | None = None) -> None:
    widths = widths or [max(len(str(h)), *(len(str(r[i])) for r in rows)) for i, h in enumerate(headers)]
    fmt = " | ".join(f"{{:<{w}}}" for w in widths)
    print(fmt.format(*headers))
    print("-+-".join("-" * w for w in widths))
    for r in rows:
        print(fmt.format(*[str(c)[:w] for c, w in zip(r, widths)]))
