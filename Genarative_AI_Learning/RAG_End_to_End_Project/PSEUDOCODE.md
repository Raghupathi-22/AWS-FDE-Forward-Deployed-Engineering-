# RAG Project Pseudocode

## Ingestion Pseudocode
1. Load all text files from data folder.
2. For each file:
   - Clean text.
   - Split into overlapping chunks.
   - Save chunk metadata (source, chunk_id, content).
3. Convert chunks to embeddings.
4. Build FAISS index from embeddings.
5. Save index and metadata to vector_store.

## Query Pseudocode
1. Receive user query.
2. Convert query into embedding.
3. Search FAISS index for top_k nearest chunks.
4. Build context from retrieved chunks.
5. Create grounded prompt:
   - Include query + context
   - Instruct model to answer only from context
6. Generate answer with LLM (or fallback mode if no API key).
7. Return answer + citations + retrieved chunks.

## API Pseudocode
POST /ask
Input: {query}
Output: {
  answer,
  citations,
  retrieved_chunks
}
