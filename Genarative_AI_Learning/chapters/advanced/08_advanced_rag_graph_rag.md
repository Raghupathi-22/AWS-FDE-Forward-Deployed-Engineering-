# Chapter 08 Advanced Guide: Advanced RAG and Graph RAG

## Why This Chapter Matters
Basic RAG fails for multi-hop questions and relationship-heavy knowledge. Advanced RAG addresses this.

## Advanced Retrieval Patterns
- Query decomposition.
- Multi-hop retrieval.
- Graph-assisted retrieval.
- Tool-augmented retrieval.
- Context compression.

## Graph RAG Design
Graph entities:
- People
- Policies
- Systems
- Products

Graph relations:
- belongs_to
- governed_by
- depends_on
- exception_of

## Real-Time Project Usage
Project: Compliance assistant.

Question type:
- “Which rule applies to contractors in region X using system Y?”

Requires:
- multi-entity reasoning
- relationship traversal
- citation trace

## Code Pattern
```python
def rewrite_query(q: str) -> str:
    return f"policy rules and exceptions for: {q}"

print(rewrite_query("leave carryover for contractors"))
```

## Failure Modes
- Overengineering graph layer for simple FAQ.
- Missing entity normalization.
- No quality measurement for multi-hop retrieval.

## Interview Q&A
Q1: When is Graph RAG useful?
A1: When answers depend on relationships across entities, not isolated chunks.

Q2: What is multi-hop retrieval?
A2: Retrieving evidence iteratively across multiple intermediate steps.

Q3: Why query rewriting?
A3: It improves retrieval recall by clarifying intent.
