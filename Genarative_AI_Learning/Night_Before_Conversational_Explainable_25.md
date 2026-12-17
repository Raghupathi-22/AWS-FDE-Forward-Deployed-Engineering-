# Night Before Interview: Top 25 Conversational Explanations (30-Min Revision)

This version converts every answer to natural conversational language you can speak in interviews.

---

## 1) What is Generative AI?
Generative AI is technology that can create brand new content like text, code, images, or audio. The key idea is that instead of predicting categories or labels like traditional machine learning does, Generative AI actually generates something new based on patterns it learned from tons of training data. Think of it like someone who read millions of books and can now write new original stories.

## 2) What is an LLM?
An LLM is a Large Language Model—it's essentially a giant neural network trained on massive amounts of text. The core mechanism is that it learns to predict the next word or token in a sequence. So if you say "The sky is", the model figures out the next most likely word, which is probably "blue". It keeps doing this over and over to generate a complete response. Because it's trained on so much text, it can answer questions, write code, summarize documents, and reason through complex problems.

## 3) What is a token and why important?
A token is the smallest unit the model processes—it could be a word, part of a word, or punctuation. Everything about LLMs is measured in tokens: the cost you pay is per token, the latency depends on token count, and the context window limit is a token limit. So if a model has a 4000 token limit, that's how much text you can feed it at once. Understanding tokens is critical for understanding why APIs cost money and why responses take time.

## 4) What is a vector database?
A vector database is a specialized storage system optimized for finding similar items quickly. It stores dense numeric vectors—lists of numbers that represent meaning. The magic is that the database can find semantically similar items in milliseconds instead of scanning everything. This is essential for RAG because we need to find the most relevant documents based on meaning, not just keyword matching. A regular SQL database would be much slower at this semantic similarity search.

## 5) Explain vector DB internals in simple flow.
Here's the journey: a document chunk gets converted to an embedding, which is a vector—a list of numbers. This embedding is inserted into the vector database along with metadata like source and chunk ID. The database maintains special index structures like HNSW or IVF that organize vectors for fast retrieval. When a user asks a question, that question is also embedded. The database uses its index to quickly find the vectors most similar to the query vector. It returns the top-k most similar vectors along with their metadata. Your application then uses these retrieved chunks to build a prompt for the LLM.

## 6) What is ANN and why is it necessary?
ANN stands for Approximate Nearest Neighbor search. The key word is "approximate"—it finds very good nearest neighbors very quickly, but not necessarily the mathematically perfect ones. This is necessary because exact nearest neighbor search at scale is impossibly slow. If you have a million vectors and need to check every single one to find the 10 nearest, that takes forever. ANN uses clever index structures so it only checks a fraction of vectors while still finding excellent results. You trade a tiny bit of accuracy for massive speed gains, which is a great deal.

## 7) What are HNSW and IVF? When do you use each?
HNSW is a graph-based approach. It organizes vectors into multiple layers where each layer has connections to nearby vectors. Search starts at a top layer and navigates down through layers, getting closer to the target each layer. IVF is partition-based: it divides vectors into clusters and during search finds the nearest clusters, then only searches within those. HNSW typically offers better recall—you find more of the truly nearest vectors. IVF is often faster for huge vector counts. In practice, HNSW is a solid all-around choice for most production systems.

## 8) What is an embedding?
An embedding is a translation of text into a list of numbers. Think of it like this: language is structured for humans but meaningless to computers. An embedding takes a piece of text and converts it to maybe 768 numbers. The magic is that this conversion preserves meaning—two pieces of text with similar meaning produce numbers that are close together in space. Two pieces with opposite meaning produce numbers far apart. This is how we can measure similarity mathematically and do semantic search.

## 9) How are embeddings created? Walk me through it step by step.
Text comes in and gets tokenized—broken into small pieces the model understands. Each token becomes a number ID. These IDs go into a transformer neural network. The transformer has multiple layers; each layer looks at the tokens and learns relationships between them. So it figures out which words matter for understanding the sentence. As information flows through layers, understanding gets richer. After the transformer finishes, we have a number for each token. We then pool these—usually averaging them—into a single vector. That single vector is your embedding.

## 10) Why is chunking important in RAG?
Chunking is splitting documents into retrievable pieces. If you embed an entire 100-page handbook as one vector, and a user asks a specific question, you get back all 100 pages. That's wasteful and confusing. With chunking, you split into sections: "Claims", "Appeals", "Enrollment". Now the right question retrieves only the right section. Chunking also improves quality because each chunk is about one topic, so the embedding is more focused. So chunking is crucial for both precision and efficiency.

## 11) What is hallucination and how do you reduce it?
Hallucination is when an LLM generates something fluent-sounding but false. It happens when context is weak or missing—the model fills gaps with plausible-sounding but unsupported statements. To reduce it, I use layered controls. First, I use RAG to provide real sources. Second, I give strict instructions to answer only from provided context. Third, I require citations. Fourth, I set confidence thresholds. Finally, I return "I don't know" when evidence is weak. No single technique eliminates hallucination, but this combination is very effective.

## 12) What is hybrid retrieval?
Hybrid retrieval combines two search methods. Keyword search like BM25 finds exact terms—if you search for "apple," it finds documents with "apple". Vector search finds meaning—"I want fruit" matches "apple" even without the word. Neither is perfect alone. BM25 is fast but misses synonyms and intent. Vector search handles meaning but can miss exact terms. Hybrid search does both and typically gives better results than either alone. Then you can optionally rerank combined results for final quality.

## 13) How do you evaluate RAG quality?
Evaluation has multiple levels. Retrieval level: do you retrieve all the relevant chunks? This is measured by Recall@k. Are retrieved chunks actually relevant? This is Precision. Generation level: is the answer grounded in sources? This is Groundedness. Are sources correctly cited? This is Citation Accuracy. Safety level: do refusals work? Do dangerous queries get blocked? Operational level: how fast is the system? What does it cost? You track all these metrics and look for regressions when you change prompts or models.

## 14) How did you integrate Java with GenAI?
I built a Java service with Spring Boot. The flow goes like this: a user query arrives at a REST endpoint. The controller passes it to a service layer. The service calls a retrieval client to get relevant chunks from the vector database. Then the service builds a grounded prompt using the user query and retrieved chunks. It sends this prompt to an LLM client, which handles the API call with retries and timeout logic. The LLM returns a response. The service post-processes it—adds citations, checks safety policies—and returns it. Throughout, everything is logged with correlation IDs for tracing.

## 15) How did you integrate Python with GenAI?
I used FastAPI for the web service. The flow is: user query comes to the `/ask` endpoint. The query is embedded using sentence-transformers. I search the FAISS index for similar vectors. The search returns chunk IDs. I look up the actual chunks from a metadata file. I build a prompt with these chunks. I call an LLM if the API key is available; if not, I generate a fallback retrieval-only response. I attach citations and a disclaimer. Everything is validated with Pydantic for schema correctness.

## 16) Why do you use FastAPI?
FastAPI is built on async/await, so it handles many concurrent requests efficiently. Instead of processing one request at a time, it processes many in parallel. It automatically generates API documentation from type hints, so users can see what endpoints exist. It has strict schema validation with Pydantic, catching bad requests early. It's lightweight and production-ready. All of these make it ideal for GenAI services.

## 17) How do you handle model or provider failure?
Resilience is critical. I implement bounded retries: try the call, wait a bit, try again, with exponential backoff. I use circuit breakers: if a service is failing repeatedly, stop trying for a bit so it can recover. I implement timeouts: don't wait forever for a response. I have fallback strategies: if the LLM fails, return a retrieval-only response. All of this is combined in a resilience framework like Resilience4j in Java.

## 18) How do you optimize latency and cost?
Latency is optimized by: tuning top-k—fewer chunks mean fewer tokens. Caching repeated queries. Using smaller models when possible. Compression—summarizing chunks instead of sending them in full. Cost is optimized similarly plus: model routing—send simple queries to cheap models, complex to expensive models. Batching embeddings. Monitoring all of this so you know where improvements help.

## 19) How do you make systems secure?
Security is layered. Authentication: users prove who they are. Authorization: authenticated users can only do what their role allows. Input validation: all inputs are checked for type and content. Secret management: credentials are in vaults, not code. Encryption: HTTPS for transport, encryption at rest for storage. Audit logging: every action is logged with who did it and when. Access control: sensitive data is only accessible to authorized users.

## 20) How do you handle PHI/PII in healthcare?
PHI is medical data and PII is personal identifying information. Handling requires: minimizing data—only collect what you need. Redaction—before indexing, remove names and IDs. Encryption—encrypt sensitive data. Access control—only authorized users access it. Audit logs—track all access. Retention policies—delete data after a period. The goal is to ensure sensitive data is protected from unauthorized access or leakage.

## 21) How do you handle scenarios when retrieval is weak?
If retrieval returns nothing relevant, I don't let the LLM guess. I return an abstain response: "I don't have information about this. Please check the full policy or contact support." This is transparent and helpful. If retrieval returns weak evidence, I lower the temperature to make the response more conservative, or I require higher confidence before providing an answer. The key is never to silently hallucinate.

## 22) What was your biggest implementation challenge?
Typically this is about balancing precision and speed. Initial retrieval with k=10 gave me good precision but latency was high. I solved it by tuning chunk size, adding metadata filters, and optimizing top-k. The lesson: good system design requires experimentation and measurement, not guessing.

## 23) Tell me your 60-second project pitch.
I built an end-to-end RAG system for healthcare operations Q&A. Documents are chunked and embedded, indexed in FAISS, and retrieved based on semantic similarity. Retrieved chunks ground the LLM response. I added guardrails to block clinical advice and always return a disclaimer. The system is FastAPI-based with monitoring for quality, latency, and cost. It demonstrates production-ready GenAI: grounded retrieval, safe guardrails, measurable quality.

## 24) How do you know your system works?
I measure. Retrieval Recall@4 tells me if I'm finding relevant chunks. Citation accuracy tells me if sources are correct. Latency p95 tells me speed. Token cost per request tells me efficiency. Refusal accuracy tells me safety. User satisfaction surveys tell me if people actually find it useful. All these metrics feed into dashboards and alerts.

## 25) Your final closing confidence statement.
I understand GenAI systems end-to-end. I can explain vector databases and embeddings deeply. I can walk through Java and Python integration architectures. I know how to reduce hallucinations, handle safety, monitor production systems, and optimize costs. I build systems that are reliable, safe, and measurable.

---

## 10-Minute Speaking Drill
1. Practice Q1-Q5 (fundamentals) until smooth.
2. Practice Q6-Q10 (vector DB, embedding, chunking) until confident.
3. Practice Q14-Q16 (Java/Python integration) until natural.
4. End with Q23 (project pitch) and Q25 (closing) 3 times each.

This should take 10 minutes and prepare you for interview conversations.
