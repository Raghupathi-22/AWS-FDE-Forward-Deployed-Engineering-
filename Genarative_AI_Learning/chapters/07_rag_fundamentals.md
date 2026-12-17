# 07. RAG Fundamentals

This chapter is the centerpiece of enterprise GenAI. Retrieval-Augmented Generation combines your documents and your LLM so answers are grounded in evidence rather than model memory alone.

## What You Must Understand
- The full RAG pipeline from ingestion to answer.
- Why chunking, retrieval, and grounding are separate problems.
- How citations improve trust and debugging.
- Where RAG works best and where it breaks down.

## 7.1 Why RAG Exists
LLMs can forget facts, hallucinate, or be outdated. RAG reduces this by pulling evidence from your own data at query time.

Benefits:
- fresher answers
- domain-specific grounding
- lower fine-tuning cost
- easier audit and traceability

## 7.2 RAG Pipeline
The standard flow is:
1. Ingest documents
2. Clean and chunk them
3. Create embeddings
4. Store them in a vector database
5. Retrieve top-k chunks
6. Optionally rerank results
7. Build a grounded prompt
8. Generate the answer

## 7.3 Chunking Strategy
Chunking is not just splitting every N characters.

Good chunking uses:
- headings
- paragraphs
- semantic boundaries
- tables and code-aware handling
- overlap where needed

Chunking must balance:
- precision
- recall
- context size

## 7.4 Retrieval Quality
Retrieval quality depends on:
- embedding model
- chunk quality
- query wording
- metadata filters
- reranking

If retrieval is wrong, the LLM often cannot recover.

## 7.5 Grounding and Citations
A grounded answer uses retrieved text as evidence.

Good behavior:
- answer from retrieved context
- say when evidence is missing
- cite the source chunk
- avoid making up facts outside context

## Worked Example
If a user asks how many leave days employees get, the system should retrieve the leave policy section and answer only from that section.

## Hands-On Lab
Build a simple RAG app over 3 documents.

```python
query = "What is our leave policy?"
context = ["Leave policy: employees get 24 days annually."]
answer = f"Based on the documents: {context[0]}"
print(answer)
```

Improve it by adding:
- document title
- section number
- confidence note
- source citation

## 7.6 How to Use in Real Projects
RAG is used for:
- enterprise search
- policy assistants
- document Q&A
- helpdesk copilots
- compliance review
- knowledge-base chat systems

Practical flow:
1. User asks a question.
2. The system builds a retrieval query.
3. Relevant chunks are fetched.
4. The prompt includes only those chunks.
5. The model answers with citations.

## 7.7 Production Prompt Pattern
Use a prompt like:
- Answer only from the provided context.
- If the answer is missing, say you do not know.
- Cite the section used.

## 7.8 Common Pitfalls
- Sending the whole document every time.
- Poor chunk size.
- No citations.
- Expecting the model to fix bad retrieval.

## 7.9 Interview Questions and Answers
Q1. Why does RAG reduce hallucination risk?
A1. Because the model is grounded on retrieved evidence rather than relying only on its internal memory.

Q2. What happens if chunking is poor?
A2. Retrieval quality drops because the system may miss context or retrieve noisy fragments.

Q3. Why are citations important?
A3. Citations make answers auditable and easier to verify.

## 7.10 Chapter Summary
RAG is a retrieval-first architecture. Strong RAG depends on retrieval quality, chunking, grounding, and citations more than on the generation step alone.
