"""06 - A reusable, production-style RAGPipeline class

Labs 01-04 were scripts. Real projects need a small, testable component:
  - config in ONE place (chunk size, k, threshold, prompt)
  - ingest()   : load + chunk + embed, with doc ids and de-duplication
  - retrieve() : top-k + metadata filter + score threshold
  - query()    : answer + citations + refusal + latency/token/cost metrics
  - outputs that are "evaluation-ready" (question, answer, contexts) for 10-evals

Run:  python 05-rag\06_rag_pipeline_class.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import hashlib
import json
import re
import time
from dataclasses import asdict, dataclass, field

from common.embeddings import SimpleVectorStore, chunk_text
from common.llm import banner, get_llm


@dataclass
class RAGConfig:
    chunk_size: int = 500
    chunk_overlap: int = 80
    top_k: int = 3
    min_score: float = 0.25
    temperature: float = 0.0
    max_tokens: int = 400
    refusal: str = "I don't know based on the provided documents."
    system_prompt: str = (
        "You answer questions about company policies. Use ONLY the <context>. "
        "Cite sources like [S1]. If the answer is not in the context, reply exactly: {refusal}"
    )


@dataclass
class RAGAnswer:
    question: str
    answer: str
    refused: bool
    citations: list[dict] = field(default_factory=list)
    contexts: list[str] = field(default_factory=list)      # what the LLM saw -> needed for faithfulness evals
    metrics: dict = field(default_factory=dict)

    def to_eval_record(self, ground_truth: str = "") -> dict:
        """Shape used by RAG evaluation tools (e.g. RAGAS, Bedrock evaluations)."""
        return {"question": self.question, "answer": self.answer, "contexts": self.contexts, "ground_truth": ground_truth}


class RAGPipeline:
    def __init__(self, config: RAGConfig | None = None):
        self.cfg = config or RAGConfig()
        self.store = SimpleVectorStore()   # swap for OpenSearch / pgvector / S3 Vectors in production
        self.llm = get_llm()
        self._seen: set[str] = set()       # content hashes -> re-ingesting the same file is a no-op

    # ------------------------------------------------------------------ ingest
    def ingest(self, folder: Path, extra_metadata: dict | None = None) -> dict:
        added = skipped = 0
        for path in sorted(folder.glob("*.*")):
            text = path.read_text(encoding="utf-8")
            for i, chunk in enumerate(chunk_text(text, self.cfg.chunk_size, self.cfg.chunk_overlap)):
                h = hashlib.sha256(chunk.encode()).hexdigest()[:16]
                if h in self._seen:
                    skipped += 1
                    continue
                self._seen.add(h)
                meta = {"source": path.name, "chunk": i, "chunk_id": f"{path.stem}#{i}", **(extra_metadata or {})}
                self.store.add([chunk], [meta])
                added += 1
        return {"added": added, "skipped_duplicates": skipped, "total": len(self.store.items)}

    # ---------------------------------------------------------------- retrieve
    def retrieve(self, question: str, where: dict | None = None) -> list[dict]:
        hits = self.store.search(question, k=self.cfg.top_k, where=where)
        return [h for h in hits if h["score"] >= self.cfg.min_score]

    # ------------------------------------------------------------------- query
    def query(self, question: str, where: dict | None = None) -> RAGAnswer:
        t0 = time.perf_counter()
        hits = self.retrieve(question, where)
        t_retrieve = (time.perf_counter() - t0) * 1000
        if not hits:
            return RAGAnswer(question, self.cfg.refusal, True,
                             metrics={"retrieve_ms": round(t_retrieve, 1), "llm_called": False})

        context = "\n\n".join(f"[S{i}]\n{h['text']}" for i, h in enumerate(hits, start=1))
        prompt = f"<context>\n{context}\n</context>\n\n<question>{question}</question>"
        resp = self.llm.chat([{"role": "user", "content": prompt}],
                             system=self.cfg.system_prompt.format(refusal=self.cfg.refusal),
                             temperature=self.cfg.temperature, max_tokens=self.cfg.max_tokens)
        text = self._ensure_citations(resp.text.strip(), hits)
        refused = "don't know" in text.lower()
        cited = sorted({int(n) for n in re.findall(r"\[S(\d+)\]", text) if 1 <= int(n) <= len(hits)})
        return RAGAnswer(
            question=question,
            answer=self.cfg.refusal if refused else text,
            refused=refused,
            citations=[] if refused else [
                {"id": f"S{n}", "chunk_id": hits[n - 1]["metadata"]["chunk_id"],
                 "score": round(hits[n - 1]["score"], 3)} for n in cited],
            contexts=[h["text"] for h in hits],
            metrics={"retrieve_ms": round(t_retrieve, 1), "llm_ms": round(resp.latency_ms, 1),
                     "input_tokens": resp.input_tokens, "output_tokens": resp.output_tokens,
                     "cost_usd": round(resp.cost_usd, 6), "model": resp.model, "llm_called": True},
        )

    @staticmethod
    def _ensure_citations(text: str, hits: list[dict]) -> str:
        """Attach [S#] to sentences if the model forgot to cite (the mock never cites)."""
        if re.search(r"\[S\d+\]", text):
            return text
        parts = []
        for sent in re.split(r"(?<=[.!?])\s+", text):
            ids = [i for i, h in enumerate(hits, start=1) if sent[:40] in h["text"]]
            parts.append(f"{sent} [S{ids[0]}]" if ids else sent)
        return " ".join(parts)


# =========================================================================== demo
if __name__ == "__main__":
    banner("05-rag / 06 - RAGPipeline class")
    data = Path(__file__).parent / "data"

    rag = RAGPipeline(RAGConfig(top_k=3, min_score=0.25))
    print("\n[1] ingest():", rag.ingest(data, {"tenant": "anycompany"}))
    print("    ingest() again (idempotent):", rag.ingest(data, {"tenant": "anycompany"}))

    golden = [  # tiny "golden set": question + expected answer (used later in 10-evals)
        ("Within how many days of discharge must a reimbursement claim be submitted?", "Within 30 days of discharge."),
        ("Is MFA mandatory for VPN?", "Yes, MFA is mandatory for email, VPN and the AWS console."),
        ("What is the parking policy for visitors?", "Not in the documents - should refuse."),
    ]
    records = []
    for q, truth in golden:
        ans = rag.query(q)
        print("\n" + "-" * 70)
        print(f"Q: {q}")
        print(f"A: {ans.answer}")
        print(f"   refused={ans.refused} citations={[c['chunk_id'] for c in ans.citations]}")
        print(f"   metrics={ans.metrics}")
        records.append(ans.to_eval_record(ground_truth=truth))

    print("\n[2] Metadata filter (e.g. a user who may only see some sources), same claim question:")
    for src in ["insurance_claims_process.txt", "it_security_policy.md"]:
        filtered = rag.query(golden[0][0], where={"source": src})
        print(f"    where source={src:<30} -> refused={filtered.refused}: {filtered.answer[:70]}")

    print("\n[3] Evaluation-ready records (JSON Lines; contexts trimmed for display):")
    for r in records:
        r = {**r, "contexts": [" ".join(c.split())[:50] + "..." for c in r["contexts"]]}
        print("   " + json.dumps(r))
    print("\nFull answer object example:", json.dumps(asdict(rag.query(golden[1][0])))[:200], "...")
