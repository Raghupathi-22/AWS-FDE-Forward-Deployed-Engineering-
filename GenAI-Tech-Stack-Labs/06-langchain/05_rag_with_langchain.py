"""05 - RAG with LangChain

Same RAG steps as 05-rag, but with LangChain building blocks:
  Document -> text splitter -> InMemoryVectorStore (+ embeddings) -> retriever
  -> ChatPromptTemplate with <context>/<question> -> model -> StrOutputParser
Swap InMemoryVectorStore for OpenSearchVectorSearch / PGVector, or use
AmazonKnowledgeBasesRetriever (langchain-aws) - the chain stays the same.

Run:  python 06-langchain\05_rag_with_langchain.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda, RunnableParallel, RunnablePassthrough
from langchain_core.vectorstores import InMemoryVectorStore

from common.embeddings import chunk_text
from common.lc_models import get_chat_model, get_lc_embeddings
from common.llm import banner

banner("06-langchain / 05 - RAG with LangChain")

# We reuse the policy documents from the 05-rag lab (read-only).
DATA = Path(__file__).resolve().parents[1] / "05-rag" / "data"

# ---------------------------------------------------------------------------
# Step 1: load files as Documents (page_content + metadata).
# ---------------------------------------------------------------------------
docs = [Document(page_content=p.read_text(encoding="utf-8"), metadata={"source": p.name})
        for p in sorted(DATA.glob("*.*"))]
print(f"\n[Step 1] Loaded {len(docs)} Documents: {[d.metadata['source'] for d in docs]}")

# ---------------------------------------------------------------------------
# Step 2: split. RecursiveCharacterTextSplitter lives in the separate package
# "langchain-text-splitters". If it is not installed we fall back to our own
# sentence splitter - the output (a list of Documents) is the same.
# ---------------------------------------------------------------------------
try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter

    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=80)
    chunks = splitter.split_documents(docs)
    how = "RecursiveCharacterTextSplitter"
except ImportError:
    chunks = [Document(page_content=c, metadata={**d.metadata, "chunk": i})
              for d in docs for i, c in enumerate(chunk_text(d.page_content, 500, 80))]
    how = "common.chunk_text fallback (pip install langchain-text-splitters for the real one)"
print(f"[Step 2] {len(chunks)} chunks using {how}")

# ---------------------------------------------------------------------------
# Step 3: embed + store. get_lc_embeddings() = BedrockEmbeddings (Titan) on AWS.
# ---------------------------------------------------------------------------
vector_store = InMemoryVectorStore(embedding=get_lc_embeddings())
ids = vector_store.add_documents(chunks)
print(f"[Step 3] Stored {len(ids)} vectors in InMemoryVectorStore")

query = "How many days do I have to submit travel expense claims?"
print(f"\n[Step 4] similarity_search_with_score('{query}')")
for doc, score in vector_store.similarity_search_with_score(query, k=3):
    print(f"   {score:.2f}  {doc.metadata['source']:<30} {' '.join(doc.page_content.split())[:60]}...")

# ---------------------------------------------------------------------------
# Step 5: a retriever is a Runnable: question in -> list[Document] out.
# ---------------------------------------------------------------------------
# as_retriever() gives a plain top-k retriever. We wrap our own search in a
# RunnableLambda to add a SCORE THRESHOLD, so off-topic questions get no context.
# (InMemoryVectorStore does not support search_type="similarity_score_threshold".)
plain_retriever = vector_store.as_retriever(search_kwargs={"k": 3})
retriever = RunnableLambda(
    lambda q: [d for d, score in vector_store.similarity_search_with_score(q, k=3) if score >= 0.15])
print(f"\n[Step 5] plain_retriever.invoke() -> {len(plain_retriever.invoke('dog in office'))} docs for 'dog in office' "
      f"vs threshold retriever -> {len(retriever.invoke('dog in office'))} docs")


def format_docs(documents: list[Document]) -> str:
    # Label each chunk with its source so the model can cite it.
    if not documents:
        return "NO RELEVANT DOCUMENTS FOUND."
    return "\n\n".join(f"[{d.metadata['source']}]\n{d.page_content}" for d in documents)


prompt = ChatPromptTemplate.from_messages([
    ("system", "You answer HR and policy questions. Use ONLY the context. Cite the source file in "
               "square brackets, e.g. [travel_policy.md]. If the answer is not in the context, say you don't know."),
    ("human", "<context>\n{context}\n</context>\n\n<question>{question}</question>"),
])
model = get_chat_model(temperature=0.0)

# The classic RAG chain: the dict runs retriever and passthrough in parallel.
rag_chain = (
    {"context": retriever | RunnableLambda(format_docs), "question": RunnablePassthrough()}
    | prompt | model | StrOutputParser()
)

# A variant that ALSO returns the source documents (needed for citations in a UI).
rag_with_sources = RunnableParallel(docs=retriever, question=RunnablePassthrough()).assign(
    answer=(lambda x: {"context": format_docs(x["docs"]), "question": x["question"]})
    | prompt | model | StrOutputParser()
)

print("\n[Step 6] rag_chain.invoke(...)")
for q in [query, "Is cosmetic surgery covered by health insurance?", "Can I bring my dog to the office?"]:
    print(f"\n  Q: {q}")
    print(f"  A: {rag_chain.invoke(q)}")

print("\n[Step 7] rag_with_sources.invoke(...) -> dict with answer + docs")
out = rag_with_sources.invoke("How long do refunds to UPI take?")
print(f"  answer : {out['answer']}")
print(f"  sources: {sorted({d.metadata['source'] for d in out['docs']})}")
print("\nKey takeaway: LangChain RAG = the same 5 steps, wired as reusable Runnables.")
