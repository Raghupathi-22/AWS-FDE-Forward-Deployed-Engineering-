# 08. Advanced RAG and Graph RAG

This chapter covers advanced retrieval design: query rewriting, multi-hop retrieval, reranking, and graph-based knowledge expansion.

## What You Must Understand
- Why basic RAG sometimes fails.
- How query rewriting improves recall.
- What multi-hop retrieval means.
- When graph structures help retrieval.

## 8.1 When Basic RAG Fails
Basic RAG struggles when:
- the query is ambiguous
- the answer needs multiple sources
- the evidence is spread across entities and relationships
- business logic is needed to connect facts

## 8.2 Query Rewriting
Rewrite the user question into a cleaner retrieval query.

Examples:
- User: “Can I carry leave?”
- Rewritten: “employee leave carryover policy”

This improves recall by making the search intent more explicit.

## 8.3 Multi-Hop Retrieval
Multi-hop retrieval means gathering evidence in steps.

Example:
1. Find the policy document.
2. Find the section.
3. Find the exception or definition.
4. Synthesize the answer.

This is useful when the answer is not contained in one chunk.

## 8.4 Graph RAG
Graph RAG represents knowledge as entities and relationships.

Example graph:
- Employee -> belongs_to -> Department
- Department -> governed_by -> Policy
- Policy -> contains -> Leave Rule

Questions it helps answer:
- Which policy applies to a department?
- What exception applies to a user group?

## 8.5 Reranking and Context Compression
After retrieval, rerank results using a stronger scoring method.

Then compress context:
- remove duplicates
- keep only relevant sections
- preserve exact source snippets when needed

This keeps prompts smaller and answers more focused.

## Worked Example
In a product compatibility question, query rewriting identifies the accessory name, retrieval gets the rule, and the graph links accessory -> product -> compatibility note.

## Hands-On Lab
Build a small two-hop retrieval flow.

```python
query = "Which product works with this accessory?"
rewritten_query = "Find compatible products for the accessory"
print(rewritten_query)
```

Then create:
- a list of entities
- a list of relationships
- first-hop evidence
- second-hop evidence

## 8.6 How to Use in Real Projects
Use advanced RAG for:
- policy systems with exceptions
- product compatibility assistants
- enterprise knowledge graphs
- research assistants
- troubleshooting copilots

## 8.7 Common Pitfalls
- Using graph RAG for simple FAQ problems.
- Overengineering before basic RAG is solid.
- Not measuring whether the extra hop improves answers.

## 8.8 Interview Questions and Answers
Q1. Why does query rewriting help retrieval?
A1. It turns a vague user phrase into a clearer retrieval query with stronger intent signals.

Q2. What is multi-hop retrieval?
A2. Retrieval that collects evidence in steps instead of relying on one chunk.

Q3. When is graph RAG worth the complexity?
A3. When relationships between entities are important to answer the question correctly.

## 8.9 Chapter Summary
Advanced RAG is about connecting evidence more intelligently. Use it when the answer depends on multiple pieces of knowledge or entity relationships.
