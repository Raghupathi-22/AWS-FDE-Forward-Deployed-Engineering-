# End-to-End RAG Project (Interview Ready)

This project is a complete Retrieval-Augmented Generation pipeline you can explain in interviews with architecture, code flow, pseudocode, and API usage.

## 1) Project Objective
Build an enterprise-style assistant that answers user questions from internal documents with citations.

## 2) Tech Stack
- Python
- sentence-transformers for embeddings
- FAISS for vector similarity search
- FastAPI for API layer
- Optional OpenAI model for final answer generation

## 3) End-to-End Architecture
1. Ingestion layer:
   - Read files from data folder.
   - Chunk text with overlap.
   - Generate embeddings.
   - Build and save FAISS index.
2. Retrieval layer:
   - Convert user query to embedding.
   - Retrieve top-k chunks.
3. Generation layer:
   - Build grounded prompt from retrieved chunks.
   - Generate answer (OpenAI model if key is available).
   - Fallback grounded response if no key.
4. API layer:
   - POST /ask endpoint returns answer + citations.

## 4) How to Run
### Step A: Install dependencies
python -m pip install -r requirements.txt

### Step B: Build index
python src/ingest.py

### Step C: Run API
uvicorn src.app:app --reload

### Step D: Test endpoint
curl -X POST http://127.0.0.1:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"query":"How many annual leave days do employees get?"}'

## 5) Interview Explanation Script (2 Minutes)
"I built an end-to-end RAG assistant with ingestion, retrieval, grounded generation, and API serving. During ingestion, I chunked enterprise documents with overlap, generated embeddings, and indexed them in FAISS. At query time, I embed the user question, retrieve top-k relevant chunks, and create a grounded prompt that forces context-based answers with citations. I exposed the pipeline through FastAPI so applications can call it. I also included a fallback mode for environments without model API keys, so retrieval can still be demonstrated."

## 6) Key Files
- src/ingest.py: builds embeddings + FAISS index.
- src/rag_pipeline.py: retrieval + prompt grounding + answer generation.
- src/app.py: FastAPI endpoints.
- PSEUDOCODE.md: design logic in simple sequence.
- data/*.txt: sample enterprise documents.

## 7) What You Can Say You Improved
- Better chunking and metadata design improved retrieval relevance.
- Grounded prompt pattern reduced unsupported answers.
- Citation output improved trust and auditability.
- API layer made the solution reusable for web and chatbot apps.

## 8) Potential Enhancements
- Hybrid retrieval (BM25 + vector).
- Reranking model for precision.
- Access control filters by user role.
- Evaluation harness with golden test set.
- Production observability dashboard.

## 9) Common Interview Questions for This Project
Q: Why RAG over fine-tuning?
A: Knowledge updates are frequent and need source grounding, so RAG is cheaper and easier to maintain.

Q: How did you reduce hallucination?
A: I constrained generation to retrieved evidence and returned citations.

Q: How did you measure quality?
A: By checking retrieval relevance, answer grounding, citation correctness, and response latency.
