# 01. AI Foundations and Generative AI Basics

This chapter gives you the complete foundation. The goal is not just to define terms, but to understand the role each model class plays in a real system, how GenAI differs from classical ML, and why successful projects use multiple components instead of only an LLM.

## What You Must Understand
- What AI, ML, deep learning, and generative AI mean in practical terms.
- How discriminative and generative models differ mathematically and operationally.
- Why GenAI is useful for language-heavy tasks but risky without control layers.
- How to map a business problem to the right AI approach.

## 1.1 Core Vocabulary
- AI is the broad field of machines performing tasks that normally require human intelligence.
- ML is a subset of AI where models learn patterns from data instead of being explicitly programmed.
- Deep learning is ML using layered neural networks that can learn complex representations.
- Generative AI is a class of models that can create new text, code, images, audio, or video.

## 1.2 Discriminative vs Generative Models
Discriminative models learn the boundary between classes and predict $P(y \mid x)$. They answer questions like “Is this spam?” or “What is the sentiment?”

Generative models learn to model data distribution or conditional output distributions. They answer questions like “What is the next token?” or “Write a summary of this document.”

In practice:
- Discriminative models are good for classification, ranking, and detection.
- Generative models are good for content creation, transformation, and synthesis.

## 1.3 Why GenAI Feels Different
GenAI does not merely label input. It produces fluent, variable, open-ended output. That makes it useful for:
- drafting emails and reports
- summarizing documents
- rewriting text in a new tone
- creating code snippets
- assisting users through natural conversation

It is risky because:
- it may hallucinate facts
- it may over-generalize from incomplete context
- it may sound confident while being wrong

## 1.4 Real-World GenAI System Shape
A useful GenAI application usually includes:
- user interface or API
- prompt templates
- retrieval or knowledge access
- tools and actions
- safety filters
- logging and evaluation
- deployment and monitoring

Think of the model as the reasoning/generation engine, not the entire product.

## 1.5 When to Use GenAI
Use GenAI when the problem involves:
- language understanding
- content generation
- summarization
- flexible transformation
- conversational assistance

Do not use it as the default when a smaller deterministic solution is enough.

Examples of better alternatives:
- SQL for reporting
- rule engines for policy checks
- classification models for fixed labels
- search or keyword lookup for exact matching

## 1.6 End-to-End Product Example
Support assistant flow:
1. User asks a question.
2. Intent is classified.
3. Relevant policy or document chunks are retrieved.
4. The LLM generates an answer grounded in the retrieved facts.
5. A policy layer checks for unsafe output.
6. Logs capture prompt version, citations, and latency.

## 1.7 Hands-On Project
Build a tiny sentiment classifier first so you can contrast it with generation.

```python
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB

texts = ["I love AI", "This is bad", "Great result", "Terrible output"]
labels = [1, 0, 1, 0]

vectorizer = CountVectorizer()
X = vectorizer.fit_transform(texts)
model = MultinomialNB().fit(X, labels)

test_text = ["I love results"]
print(model.predict(vectorizer.transform(test_text)))
```

Project extension:
- add a second step that generates a one-sentence explanation of the prediction
- compare structured prediction versus free-form generation

## 1.8 Common Mistakes
- Assuming a model output is truth rather than a probabilistic guess.
- Using GenAI when a deterministic system is enough.
- Skipping verification for critical outputs.
- Treating the model as the whole product.

## 1.9 Interview Questions and Answers
Q1. What is the difference between AI and GenAI?
A1. AI is the broad umbrella. GenAI is the part of AI focused on creating new content rather than only classifying or detecting.

Q2. Why is hallucination common in LLMs?
A2. LLMs generate the most likely next token based on context, so they can produce fluent text even when they do not have reliable factual grounding.

Q3. When would you choose a classifier instead of an LLM?
A3. Use a classifier when the output is a fixed label and the task must be fast, cheap, and deterministic.

## 1.10 Chapter Summary
GenAI is one component in a larger system. The best real products combine model reasoning, retrieval, tools, safety, and evaluation.
