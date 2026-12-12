"""Quick check that the shared layer works with the current backend.

Run from the repo root:   python -m common.selftest
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from common.embeddings import SimpleVectorStore, cosine, get_embedder
from common.llm import banner, get_llm

TOOLS = [
    {"name": "get_weather", "description": "Get current weather for a city",
     "parameters": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}},
    {"name": "calculator", "description": "Evaluate a math expression",
     "parameters": {"type": "object", "properties": {"expression": {"type": "string"}}, "required": ["expression"]}},
]


class Ticket(BaseModel):
    category: Literal["billing", "technical", "account"]
    urgent: bool
    summary: str


def main() -> None:
    banner("Self-test of common/ layer")
    llm = get_llm()

    msgs = [{"role": "user", "content": "What is the weather in Paris and also calculate 23 * 7 + 1"}]
    fake_results = {"get_weather": "Paris: 18C sunny", "calculator": "162"}
    for step in range(3):
        r = llm.chat(msgs, tools=TOOLS)
        print(f"[tools step {step + 1}] calls={r.tool_calls} text={r.text!r}")
        if not r.tool_calls:
            break
        msgs.append({"role": "assistant", "content": r.text, "tool_calls": r.tool_calls})
        for tc in r.tool_calls:
            msgs.append({"role": "tool", "tool_call_id": tc["id"], "content": fake_results.get(tc["name"], "n/a")})

    print("[json]", llm.ask(
        'Classify this review. <input>The delivery was late and support was rude. Order ORD-5521</input> '
        'Return JSON like {"sentiment":"positive|negative|neutral","order_id":"","summary":""}'))
    print("[rag]", llm.ask("<context>Employees get 24 days of paid leave per year. Unused leave expires in March. "
                           "The office is in Hyderabad.</context><question>How many vacation days do employees get?</question>"))
    print("[rag-unknown]", llm.ask("<context>Employees get 24 days of paid leave.</context>"
                                   "<question>What is the CEO salary?</question>"))
    print("[judge]", llm.ask('Rate faithfulness. <context>Refunds take 5-7 business days.</context>'
                             '<answer>Refunds take 5-7 business days.</answer> Reply JSON {"score": 1, "reason": ""}'))
    r = llm.chat([{"role": "user", "content": "What is RAG?"}])
    print("[plain]", r.text, r.usage, f"${r.cost_usd:.6f}")
    print("[stream]", "".join(llm.stream([{"role": "user", "content": "explain embeddings"}])))

    emb = get_embedder()
    print("[embed] money-back~refund:", round(cosine(emb.embed("how do I get my money back"), emb.embed("refund policy")), 3),
          " money-back~office:", round(cosine(emb.embed("how do I get my money back"), emb.embed("office location")), 3))
    vs = SimpleVectorStore(emb)
    vs.add(["Refunds are processed in 5 days.", "Reset your password from the login page.", "We ship to all Indian states."])
    print("[vector search]", vs.search("I forgot my password", 1)[0]["text"])

    from langchain_core.tools import tool

    from common.lc_models import get_chat_model

    @tool
    def get_order_status(order_id: str) -> str:
        """Look up the shipping status of an order by order id."""
        return f"{order_id} shipped"

    model = get_chat_model()
    print("[lc structured]", model.with_structured_output(Ticket).invoke("I was charged twice on my bill, urgent please fix!"))
    print("[lc tools]", model.bind_tools([get_order_status]).invoke("Where is my order ORD-123?").tool_calls)
    print("[lc plain]", model.invoke("what is langgraph").content)
    print("\nSELFTEST OK")


if __name__ == "__main__":
    main()
