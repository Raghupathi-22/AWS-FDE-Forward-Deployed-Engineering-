"""Embeddings for every lab: Bedrock Titan, OpenAI, Ollama or offline mock.

    from common.embeddings import get_embedder, cosine
    emb = get_embedder()
    v = emb.embed("refund policy")          # list[float]
    vs = emb.embed_many(["a", "b"])
"""
from __future__ import annotations

import hashlib
import json
import math
import re

from common import config
from common.llm import resolve_backend
from common.mock_llm import keywords


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def _normalize(v: list[float]) -> list[float]:
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


class BaseEmbedder:
    model = ""
    dim = 0

    def embed(self, text: str) -> list[float]:
        raise NotImplementedError

    def embed_many(self, texts: list[str]) -> list[list[float]]:
        return [self.embed(t) for t in texts]


class MockEmbedder(BaseEmbedder):
    """Hashing embedder: keywords (with synonyms) + character trigrams.

    No meaning is learned; it only makes texts that share words/synonyms close.
    Good enough to demonstrate search, chunking and RAG offline.
    """

    model = "mock-hash-embed"
    dim = 384

    def embed(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        for word in keywords(text):
            h = int(hashlib.md5(word.encode()).hexdigest(), 16)
            vec[h % self.dim] += 1.0 if (h >> 8) % 2 else -1.0
            for i in range(len(word) - 2):
                g = int(hashlib.md5(("#" + word[i : i + 3]).encode()).hexdigest(), 16)
                vec[g % self.dim] += 0.25 if (g >> 8) % 2 else -0.25
        return _normalize(vec)


class BedrockEmbedder(BaseEmbedder):
    def __init__(self, model: str | None = None, dim: int = 512) -> None:
        import boto3

        session = boto3.Session(profile_name=config.AWS_PROFILE, region_name=config.AWS_REGION)
        self.client = session.client("bedrock-runtime")
        self.model = model or config.BEDROCK_EMBED_MODEL
        self.dim = dim

    def embed(self, text: str) -> list[float]:
        body = {"inputText": text, "dimensions": self.dim, "normalize": True}
        resp = self.client.invoke_model(modelId=self.model, body=json.dumps(body))
        return json.loads(resp["body"].read())["embedding"]


class OpenAICompatEmbedder(BaseEmbedder):
    def __init__(self, backend: str = "openai") -> None:
        from openai import OpenAI

        if backend == "ollama":
            self.client = OpenAI(base_url=f"{config.OLLAMA_URL}/v1", api_key="ollama")
            self.model = config.OLLAMA_EMBED_MODEL
        else:
            self.client = OpenAI()
            self.model = config.OPENAI_EMBED_MODEL

    def embed(self, text: str) -> list[float]:
        return self.embed_many([text])[0]

    def embed_many(self, texts: list[str]) -> list[list[float]]:
        resp = self.client.embeddings.create(model=self.model, input=texts)
        vecs = [d.embedding for d in resp.data]
        self.dim = len(vecs[0]) if vecs else 0
        return vecs


def get_embedder(backend: str | None = None) -> BaseEmbedder:
    name = resolve_backend(backend)
    if name == "bedrock":
        return BedrockEmbedder()
    if name in ("openai", "ollama"):
        return OpenAICompatEmbedder(name)
    return MockEmbedder()


# --------------------------------------------------------------------------- tiny vector store
class SimpleVectorStore:
    """In-memory vector store (brute-force cosine). Real systems use
    OpenSearch, pgvector, S3 Vectors, etc. - same idea, with ANN indexes."""

    def __init__(self, embedder: BaseEmbedder | None = None) -> None:
        self.embedder = embedder or get_embedder()
        self.items: list[dict] = []

    def add(self, texts: list[str], metadatas: list[dict] | None = None) -> None:
        metadatas = metadatas or [{} for _ in texts]
        for text, vec, meta in zip(texts, self.embedder.embed_many(texts), metadatas):
            self.items.append({"text": text, "vector": vec, "metadata": meta})

    def search(self, query: str, k: int = 3, where: dict | None = None) -> list[dict]:
        qv = self.embedder.embed(query)
        hits = []
        for item in self.items:
            if where and any(item["metadata"].get(key) != val for key, val in where.items()):
                continue
            hits.append({**item, "score": cosine(qv, item["vector"])})
        hits.sort(key=lambda h: h["score"], reverse=True)
        return hits[:k]


def chunk_text(text: str, chunk_size: int = 400, overlap: int = 80) -> list[str]:
    """Split text into ~chunk_size character chunks on sentence boundaries,
    carrying `overlap` characters of context into the next chunk."""
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    chunks: list[str] = []
    current = ""
    for s in sentences:
        if len(current) + len(s) + 1 > chunk_size and current:
            chunks.append(current.strip())
            current = current[-overlap:] + " " + s if overlap else s
        else:
            current = f"{current} {s}" if current else s
    if current.strip():
        chunks.append(current.strip())
    return chunks
