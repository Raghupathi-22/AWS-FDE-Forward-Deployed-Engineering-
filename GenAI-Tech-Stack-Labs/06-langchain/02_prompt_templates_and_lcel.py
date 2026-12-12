"""02 - Prompt templates and LCEL (LangChain Expression Language)

ChatPromptTemplate = a reusable prompt with {placeholders}.
LCEL = connect steps with the pipe operator "|":   prompt | model | parser
Every step is a "Runnable", so the whole chain also has invoke/batch/stream.

Run:  python 06-langchain\02_prompt_templates_and_lcel.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda, RunnableParallel, RunnablePassthrough

from common.lc_models import get_chat_model
from common.llm import banner

banner("06-langchain / 02 - Prompt templates and LCEL")
model = get_chat_model(temperature=0.0)

# ---------------------------------------------------------------------------
# Step 1: a prompt template. Variables in {curly braces} are filled at run time.
# WHY: prompts become versioned, testable assets - not strings copied everywhere.
# ---------------------------------------------------------------------------
explain_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a friendly tutor. Explain to a {audience} in at most 2 sentences."),
    ("human", "What is {topic}?"),
])
print("\n[Step 1] Template variables:", explain_prompt.input_variables)
filled = explain_prompt.invoke({"audience": "college student", "topic": "RAG"})
print("  Filled messages:")
for m in filled.to_messages():
    print(f"   {m.type:<6}: {m.content}")

# ---------------------------------------------------------------------------
# Step 2: the classic LCEL chain:  prompt | model | StrOutputParser()
# The parser turns the AIMessage into a plain string.
# ---------------------------------------------------------------------------
explain_chain = explain_prompt | model | StrOutputParser()
print("\n[Step 2] explain_chain.invoke(...)")
print("  ->", explain_chain.invoke({"audience": "college student", "topic": "an embedding"}))

# batch() works on the whole chain, not only on the model.
topics = [{"audience": "manager", "topic": t} for t in ["an agent", "MCP"]]
for t, out in zip(topics, explain_chain.batch(topics)):
    print(f"  batch [{t['topic']}] -> {out}")

# ---------------------------------------------------------------------------
# Step 3: RunnableLambda - wrap ANY Python function as a chain step.
# Useful for cleaning input, adding data, or post-processing output.
# ---------------------------------------------------------------------------
def clean_question(q: str) -> dict:
    # Normalise whitespace and cut very long input (cheap protection against huge prompts).
    return {"question": " ".join(q.split())[:500]}


SUPPORT_CONTEXT = (
    "Refunds to UPI and wallets take 1 to 3 business days. "
    "Refunds to credit or debit cards take 5 to 7 business days."
)
qa_prompt = ChatPromptTemplate.from_messages([
    ("system", "Answer only from the context. If it is not there, say you don't know."),
    ("human", "<context>{context}</context>\n<question>{question}</question>"),
])
qa_chain = (
    RunnableLambda(clean_question)
    # RunnablePassthrough.assign adds a new key and keeps the existing ones.
    | RunnablePassthrough.assign(context=lambda _: SUPPORT_CONTEXT)
    | qa_prompt
    | model
    | StrOutputParser()
    | RunnableLambda(lambda text: text.strip())
)
messy = "   How long   do refunds to   UPI take?   "
print("\n[Step 3] RunnableLambda + RunnablePassthrough.assign")
print(f"  input : {messy!r}")
print(f"  output: {qa_chain.invoke(messy)}")

# ---------------------------------------------------------------------------
# Step 4: RunnableParallel - run several chains on the SAME input at the same time
# and get a dict of results. Example: one support ticket -> summary + sentiment JSON.
# ---------------------------------------------------------------------------
summary_chain = (
    ChatPromptTemplate.from_template("Summarize this ticket in one line:\n\n{ticket}")
    | model | StrOutputParser()
)
sentiment_chain = (
    ChatPromptTemplate.from_template(
        'Classify the sentiment. Return JSON like {{"sentiment": "positive|neutral|negative"}}\n<text>{ticket}</text>'
    )
    | model | StrOutputParser()
)
analyse = RunnableParallel(summary=summary_chain, sentiment=sentiment_chain, length=RunnableLambda(lambda x: len(x["ticket"])))
ticket = (
    "Order ORD-1234 arrived broken.\n\n"
    "The delivery was late. The box was damaged and the phone screen is broken. "
    "I am very disappointed and want a replacement quickly."
)
print("\n[Step 4] RunnableParallel on one ticket")
for key, value in analyse.invoke({"ticket": ticket}).items():
    print(f"  {key:<10}: {value}")

# Every chain can print its structure - helpful for debugging.
print("\n[Step 5] Chain graph of qa_chain:")
print("  " + " -> ".join(type(step).__name__ for step in qa_chain.steps))
print("\nKey takeaway: small Runnables + '|' = readable pipelines with batch/stream/async for free.")
