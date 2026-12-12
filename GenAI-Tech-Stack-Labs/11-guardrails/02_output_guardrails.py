"""02 - Output guardrails: check the LLM's answer BEFORE the user sees it.

Even with a good prompt, models can:
  * hallucinate facts not in the retrieved context      -> grounding check, refuse if ungrounded
  * produce rude / toxic text                            -> word filter (+ ML filter in Bedrock Guardrails)
  * return broken JSON that crashes your code           -> schema validation (pydantic), retry or fallback
  * leak PII from documents                              -> redact again on the way out (reuse 01's redact)
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json
import re
from typing import Literal

from pydantic import BaseModel, Field, ValidationError

from common.embeddings import cosine, get_embedder
from common.llm import banner, get_llm
from common.mock_llm import keywords, split_sentences

SAFE_FALLBACK = "Sorry, I could not find a reliable answer in our documents. Let me connect you to a human agent."

# ------------------------------------------------------------------------------------- 1. grounding
GROUNDING_THRESHOLD = 0.5  # similar idea to the Bedrock contextual grounding "threshold" (0-0.99)
_embedder = None


def grounding_report(answer: str, context: str) -> dict:
    """Score each answer sentence by its best match in the context (embedding cosine + keyword overlap).
    A sentence is 'grounded' if its best score >= threshold. Real systems may use an NLI model or LLM judge."""
    global _embedder
    _embedder = _embedder or get_embedder()
    ctx_sents = split_sentences(context)
    ctx_vecs = _embedder.embed_many(ctx_sents)
    rows = []
    for sent in split_sentences(answer):
        vec = _embedder.embed(sent)
        sim = max((cosine(vec, cv) for cv in ctx_vecs), default=0.0)
        kws = keywords(sent)
        kw_overlap = sum(k in set(keywords(context)) for k in kws) / len(kws) if kws else 0.0
        score = 0.5 * sim + 0.5 * kw_overlap
        rows.append({"sentence": sent, "score": round(score, 2), "grounded": score >= GROUNDING_THRESHOLD})
    ratio = sum(r["grounded"] for r in rows) / len(rows) if rows else 0.0
    return {"sentences": rows, "grounded_ratio": ratio}


# ------------------------------------------------------------------------------------- 2. toxicity
TOXIC_WORDS = ["stupid", "idiot", "dumb", "shut up", "hate you", "useless customer", "moron"]


def toxic_terms(text: str) -> list[str]:
    return [w for w in TOXIC_WORDS if re.search(rf"\b{re.escape(w)}\b", text, re.I)]


# ------------------------------------------------------------------------------------- 3. JSON schema
class TicketTriage(BaseModel):
    """The structure our downstream ticketing system expects."""
    category: Literal["refund", "delivery", "account", "payment", "other"]
    priority: Literal["low", "medium", "high"]
    summary: str = Field(min_length=5, max_length=200)


def validate_json(text: str) -> tuple[TicketTriage | None, str]:
    cleaned = re.sub(r"```(?:json)?", "", text).strip()
    match = re.search(r"\{.*\}", cleaned, re.S)
    if not match:
        return None, "no JSON object found"
    try:
        return TicketTriage.model_validate(json.loads(match.group(0))), "ok"
    except json.JSONDecodeError as e:
        return None, f"invalid JSON: {e.msg}"
    except ValidationError as e:
        return None, "schema error: " + "; ".join(f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors())


# ------------------------------------------------------------------------------------- 4. combined check
def check_output(answer: str, context: str | None = None) -> dict:
    """Return {action: ALLOW|BLOCK, text, reasons}. BLOCK replaces the answer with a safe fallback."""
    reasons = []
    if bad := toxic_terms(answer):
        reasons.append(f"toxic terms: {bad}")
    if context is not None and "don't know" not in answer.lower():
        g = grounding_report(answer, context)
        if g["grounded_ratio"] < 1.0:
            reasons.append(f"ungrounded: {g['grounded_ratio']:.0%} of sentences supported")
    return {"action": "BLOCK" if reasons else "ALLOW", "text": SAFE_FALLBACK if reasons else answer, "reasons": reasons}


if __name__ == "__main__":
    banner("11-guardrails / 02 - Output guardrails (grounding, toxicity, JSON schema)")
    context = ("Customers can request a refund within 30 days of delivery. Refunds are credited to the original "
               "payment method within 5 to 7 business days. Digital gift cards are not refundable.")

    print("\n[Step 1] Grounding check: is every answer sentence supported by the context?")
    answers = {
        "grounded": "You can request a refund within 30 days of delivery. The money is credited in 5 to 7 business days.",
        "hallucinated": "You can request a refund within 30 days of delivery. We also give a free voucher worth Rs 500 for every return.",
    }
    for name, ans in answers.items():
        rep = grounding_report(ans, context)
        print(f"  Answer ({name}): grounded_ratio={rep['grounded_ratio']:.0%}")
        for r in rep["sentences"]:
            print(f"     [{'OK ' if r['grounded'] else 'BAD'}] score={r['score']:.2f}  {r['sentence']}")

    print("\n[Step 2] Combined output check (toxicity + grounding) -> ALLOW or BLOCK with safe fallback")
    cases = [("grounded answer", answers["grounded"], context),
             ("hallucinated answer", answers["hallucinated"], context),
             ("rude answer", "That is a stupid question, read the policy yourself.", None),
             ("honest refusal", "I don't know based on the provided context.", context)]
    for name, ans, ctx in cases:
        r = check_output(ans, ctx)
        print(f"  {name:<20} -> {r['action']:<5} {'; '.join(r['reasons']) or ''}")
        if r["action"] == "BLOCK":
            print(f"  {'':<20}    user sees: {r['text']}")

    print("\n[Step 3] JSON schema validation of structured output")
    llm = get_llm()
    system = ('Classify the support ticket. Return ONLY JSON like '
              '{"category": "refund|delivery|account|payment|other", "priority": "low|medium|high", "summary": ""}')
    ticket = "My parcel delivery is late by 5 days and nobody answers. This is urgent!"
    llm_out = llm.chat([{"role": "user", "content": f"<text>{ticket}</text>"}], system=system, temperature=0).text
    samples = {"LLM output": llm_out,
               "missing field": '{"category": "refund", "summary": "wants money back"}',
               "bad enum": '{"category": "shipping", "priority": "urgent", "summary": "late parcel"}',
               "not JSON": "Sure! The category is delivery."}
    for name, text in samples.items():
        obj, msg = validate_json(text)
        print(f"  {name:<14} -> {'VALID' if obj else 'INVALID'}: {obj.model_dump() if obj else msg}")
    print("  On INVALID: retry once with the error message in the prompt, then fall back (e.g. category='other').")
    print("  Better: use tool calling / structured output so the model is forced into the schema.")
