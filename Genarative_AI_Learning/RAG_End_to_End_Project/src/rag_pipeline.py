from __future__ import annotations

import json
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from config import settings

try:
    from openai import OpenAI
except Exception:
    OpenAI = None


class RAGPipeline:
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.store_dir = project_root / "vector_store"

        self.index = faiss.read_index(str(self.store_dir / "index.faiss"))
        self.metadata = json.loads((self.store_dir / "metadata.json").read_text(encoding="utf-8"))
        self.embedder = SentenceTransformer(settings.embedding_model)

        self.client = None
        if settings.openai_api_key and OpenAI:
            self.client = OpenAI(api_key=settings.openai_api_key)

    def retrieve(self, query: str, top_k: int | None = None) -> list[dict]:
        k = top_k or settings.top_k
        q_vec = self.embedder.encode([query], convert_to_numpy=True).astype(np.float32)
        distances, ids = self.index.search(q_vec, k)

        results: list[dict] = []
        for i, chunk_id in enumerate(ids[0]):
            meta = self.metadata[int(chunk_id)]
            results.append(
                {
                    "rank": i + 1,
                    "distance": float(distances[0][i]),
                    "source": meta["source"],
                    "chunk_id": meta["chunk_id"],
                    "content": meta["content"],
                }
            )
        return results

    def answer(self, query: str) -> dict:
        contexts = self.retrieve(query)

        if self.client:
            prompt = self._build_grounded_prompt(query, contexts)
            reply = self.client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": "You are a helpful assistant. Answer only from provided context and include citations."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
            )
            text = reply.choices[0].message.content
        else:
            text = self._fallback_answer(query, contexts)

        citations = [f"{c['source']}#chunk-{c['chunk_id']}" for c in contexts]
        return {"query": query, "answer": text, "citations": citations, "retrieved": contexts}

    @staticmethod
    def _build_grounded_prompt(query: str, contexts: list[dict]) -> str:
        joined = "\n\n".join(
            [f"Source: {c['source']} chunk:{c['chunk_id']}\n{c['content']}" for c in contexts]
        )
        return (
            f"Question: {query}\n\n"
            f"Context:\n{joined}\n\n"
            "Instruction: Answer strictly from context. If unavailable, say you do not know."
        )

    @staticmethod
    def _fallback_answer(query: str, contexts: list[dict]) -> str:
        if not contexts:
            return "I do not have enough information from the indexed documents."
        bullets = "\n".join([f"- {c['content'][:180]}... ({c['source']})" for c in contexts[:3]])
        return (
            "Fallback grounded answer mode (no LLM API key configured).\n"
            f"Question: {query}\n"
            "Most relevant evidence:\n"
            f"{bullets}"
        )
