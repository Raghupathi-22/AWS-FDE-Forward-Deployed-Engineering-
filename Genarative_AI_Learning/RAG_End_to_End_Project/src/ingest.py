from __future__ import annotations

import json
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from config import settings
from text_utils import chunk_text


def read_documents(data_dir: Path) -> list[dict]:
    docs: list[dict] = []
    for file in data_dir.glob("*.txt"):
        docs.append({"source": file.name, "text": file.read_text(encoding="utf-8")})
    return docs


def build_index(project_root: Path) -> None:
    data_dir = project_root / "data"
    store_dir = project_root / "vector_store"
    store_dir.mkdir(exist_ok=True)

    docs = read_documents(data_dir)
    if not docs:
        raise ValueError("No .txt files found in data/ folder")

    model = SentenceTransformer(settings.embedding_model)

    all_chunks: list[str] = []
    metadata: list[dict] = []

    for doc in docs:
        chunks = chunk_text(doc["text"], settings.chunk_size, settings.chunk_overlap)
        for idx, chunk in enumerate(chunks):
            all_chunks.append(chunk)
            metadata.append({
                "source": doc["source"],
                "chunk_id": idx,
                "content": chunk,
            })

    embeddings = model.encode(all_chunks, convert_to_numpy=True)
    embeddings = embeddings.astype(np.float32)

    index = faiss.IndexFlatL2(embeddings.shape[1])
    index.add(embeddings)

    faiss.write_index(index, str(store_dir / "index.faiss"))
    (store_dir / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    print(f"Indexed {len(all_chunks)} chunks from {len(docs)} files")


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    build_index(root)
