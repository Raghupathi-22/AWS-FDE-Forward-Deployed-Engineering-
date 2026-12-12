"""06 - Memory and chat history

LLMs are STATELESS: every call starts from zero. "Memory" = YOU send the
earlier messages again with each new question. This lab shows:
  A. an explicit history list (simplest, full control)
  B. RunnableWithMessageHistory (LangChain manages history per session_id)
  C. trimming history so prompts do not grow forever (cost + context limit)
  D. long-term "facts" memory injected into the system prompt

Run:  python 06-langchain\06_memory_and_chat_history.py
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import re
import warnings

from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, trim_messages
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables.history import RunnableWithMessageHistory

from common.lc_models import get_chat_model
from common.llm import banner

banner("06-langchain / 06 - Memory and chat history")
model = get_chat_model(temperature=0.0)

# ---------------------------------------------------------------------------
# A. Explicit history list. Every turn: append the question, send EVERYTHING,
# append the answer. Watch the input tokens grow - that is the cost of memory.
# ---------------------------------------------------------------------------
print("\n[A] Explicit history list")
history = [SystemMessage(content="You are a GenAI tutor. Answer in one sentence.")]
for question in ["What is RAG?", "What is an embedding?", "And what is a token?"]:
    history.append(HumanMessage(content=question))
    reply = model.invoke(history)
    history.append(reply)
    print(f"  user: {question}")
    print(f"  ai  : {reply.content[:90]}...")
    print(f"        messages sent={len(history) - 1}  input_tokens={reply.usage_metadata['input_tokens']}")

# ---------------------------------------------------------------------------
# B. RunnableWithMessageHistory: LangChain loads/saves history for a session_id.
# In production, replace the dict with DynamoDB (DynamoDBChatMessageHistory in
# langchain-aws / langchain-community) or Redis, so memory survives restarts and
# works across many Lambda / container instances.
# ---------------------------------------------------------------------------
print("\n[B] RunnableWithMessageHistory with two sessions")
SESSIONS: dict[str, InMemoryChatMessageHistory] = {}


def get_session_history(session_id: str) -> InMemoryChatMessageHistory:
    if session_id not in SESSIONS:
        SESSIONS[session_id] = InMemoryChatMessageHistory()
    return SESSIONS[session_id]


prompt = ChatPromptTemplate.from_messages([
    ("system", "You are a helpful AWS learning assistant. Keep answers short."),
    MessagesPlaceholder(variable_name="history"),   # past messages are inserted here
    ("human", "{input}"),
])
# NOTE: in langchain-core 1.x RunnableWithMessageHistory still works but is DEPRECATED
# in favour of LangGraph checkpointers (see 08-langgraph). We hide the warning to keep
# the output readable - for new production code prefer LangGraph persistence.
with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    chat = RunnableWithMessageHistory(
        prompt | model | StrOutputParser(),
        get_session_history,
        input_messages_key="input",
        history_messages_key="history",
    )

conversation = [("ravi", "What is Amazon Bedrock?"), ("priya", "What is MCP?"), ("ravi", "What is an agent?")]
for session_id, text in conversation:
    answer = chat.invoke({"input": text}, config={"configurable": {"session_id": session_id}})
    print(f"  [{session_id}] user: {text}\n  [{session_id}] ai  : {answer[:80]}...")

for session_id, hist in SESSIONS.items():
    print(f"  session '{session_id}' stores {len(hist.messages)} messages: "
          f"{[m.type for m in hist.messages]}")
print("  -> each user has a separate memory; Priya never sees Ravi's chat.")

# ---------------------------------------------------------------------------
# C. Trimming. Keep the system message + only the most recent messages.
# token_counter=len counts MESSAGES; pass the model (token_counter=model) to count real tokens.
# ---------------------------------------------------------------------------
print("\n[C] Trim long history (keep system + last 4 messages)")
long_history = [SystemMessage(content="You are a tutor.")]
for i in range(1, 7):
    long_history += [HumanMessage(content=f"question {i}"), AIMessage(content=f"answer {i}")]
trimmed = trim_messages(long_history, max_tokens=5, token_counter=len, strategy="last",
                        include_system=True, start_on="human")
print(f"  before: {len(long_history)} messages -> after: {len(trimmed)} messages")
print("  kept  :", [m.content for m in trimmed])
print("  Tip: for very long chats, SUMMARISE old turns into one message instead of dropping them.")

# ---------------------------------------------------------------------------
# D. Long-term memory: store important FACTS about the user and add them to the
# system prompt. Here a regex extracts facts; in production use an LLM with
# with_structured_output, or Amazon Bedrock AgentCore Memory.
# ---------------------------------------------------------------------------
print("\n[D] Long-term facts memory")
facts: list[str] = []


def remember(text: str) -> None:
    if m := re.search(r"my name is (\w+)", text, re.I):
        facts.append(f"The user's name is {m.group(1)}.")
    if m := re.search(r"I work in (\w+)", text, re.I):
        facts.append(f"The user works in the {m.group(1)} office.")


remember("Hi! My name is Ravi and I work in Hyderabad.")
print(f"  stored facts: {facts}")
fact_prompt = ChatPromptTemplate.from_messages([
    ("system", "Use these known facts about the user when relevant:\n<context>{facts}</context>"),
    ("human", "<question>{question}</question>"),
])
fact_chain = fact_prompt | model | StrOutputParser()
for q in ["What is my name?", "Which office do I work in?"]:
    print(f"  user: {q}\n  ai  : {fact_chain.invoke({'facts': ' '.join(facts), 'question': q})}")

print("\nKey takeaway: memory = which messages/facts you send. Store it per session, trim it, and")
print("never put secrets or unnecessary personal data in it.")
