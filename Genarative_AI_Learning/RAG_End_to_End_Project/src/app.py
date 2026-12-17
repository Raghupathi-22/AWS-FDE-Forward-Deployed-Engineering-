from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from pydantic import BaseModel

from rag_pipeline import RAGPipeline


class AskRequest(BaseModel):
    query: str


app = FastAPI(title="RAG End-to-End Project")
project_root = Path(__file__).resolve().parents[1]
pipeline = RAGPipeline(project_root)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/ask")
def ask(req: AskRequest) -> dict:
    return pipeline.answer(req.query)
