# 03. Transformers and LLMs

This chapter is the heart of modern GenAI. You need to understand how transformer architecture works, how LLMs are trained to predict tokens, and why inference settings change output quality so much.

## What You Must Understand
- How attention and self-attention work.
- Why transformers scale better than older sequence models.
- How decoder-only models generate text.
- How decoding parameters affect creativity, stability, and hallucination risk.

## 3.1 Why Transformers Mattered
Before transformers, many sequence models struggled with:
- long-range dependencies
- parallel training
- stable scaling to huge datasets

Transformers improved all three, which is why they became the base for LLMs, code models, and multimodal models.

## 3.2 Attention, Query, Key, Value
Attention lets the model focus on relevant tokens.

Mechanically:
- Query asks what information is needed now
- Key represents what each token offers
- Value contains the information to pass forward

The model computes relevance scores and uses them to combine information from the sequence.

Example intuition:
- In “The cat did not jump because it was tired,” the model should connect “it” to “cat” or “the cat,” not to the whole sentence equally.

## 3.3 Multi-Head Attention
Multi-head attention lets the model look at different relationships at the same time.

One head may track:
- syntax
- another may track semantic relations
- another may track long-distance dependencies

This gives the model more expressive power.

## 3.4 Decoder-Only LLMs
Most chat and code LLMs are decoder-only.

Generation loop:
1. Read prompt.
2. Predict next token.
3. Append token to context.
4. Repeat.

Because the model is doing next-token prediction, it may produce text that sounds right even when it is factually wrong.

## 3.5 Tokens and Context Window
- A token is a subword unit, not always a full word.
- Prompt length affects cost and memory.
- Context window limits what the model can “see” at once.

Practical advice:
- keep prompts focused
- use retrieval instead of dumping entire documents
- compress conversation history when needed

## 3.6 Decoding Strategies
Inference is not just “run the model.” Decoding matters.

Key controls:
- temperature: randomness level
- top-p: token sampling cutoff
- max_new_tokens: output length cap
- stop sequences: end generation cleanly

Low temperature:
- more stable
- less creative
- better for extraction or policy responses

High temperature:
- more diverse
- more creative
- more hallucination risk

## Worked Example
Use a model and observe how outputs vary.

```python
from transformers import pipeline

generator = pipeline("text-generation", model="gpt2")
result = generator(
	"Generative AI is",
	max_new_tokens=20,
	do_sample=True,
	temperature=0.7,
)
print(result[0]["generated_text"])
```

Change one setting at a time:
- `temperature=0.1`
- `temperature=1.2`
- `max_new_tokens=5` versus `50`

## 3.7 How to Use in Real Projects
Use LLMs for:
- drafting responses
- generating summaries
- extracting structured information
- transforming text style

Do not rely on them alone when:
- exact factual correctness is mandatory
- the output is legally or medically sensitive
- deterministic logic is required

In a real system, the model output should usually be validated, grounded, or post-processed.

## 3.8 Hands-On Lab
Record how output changes across different decoding settings.

Measure:
- factuality
- repetition
- creativity
- length
- consistency across runs

## 3.9 Interview Questions and Answers
Q1. Why did transformers replace older sequence models in many applications?
A1. They scale better, parallelize training more efficiently, and model long-range relationships more effectively.

Q2. What is self-attention?
A2. Self-attention lets each token look at other tokens in the same sequence to decide what matters most.

Q3. Why does temperature matter?
A3. Temperature changes sampling randomness, which affects creativity, stability, and the chance of hallucination.

## 3.10 Chapter Summary
Transformers are the mechanism behind modern LLMs, but decoding and context management are what make those models useful or unsafe in a product.
