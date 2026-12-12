"""02 - Prepare a fine-tuning dataset for Amazon Bedrock.

Data quality matters more than data quantity. "Garbage in, garbage out" is extra true for fine-tuning:
the model copies EVERYTHING - including typos, rude replies, and customer phone numbers.
Pipeline:  raw tickets -> clean -> drop bad rows -> scrub PII -> dedupe -> convert format -> split -> stats -> files

Two Bedrock formats are produced:
  * Conversation (Converse) format - used by Amazon Nova and newer models:
      {"schemaVersion": "bedrock-conversation-2024", "system": [{"text": ...}],
       "messages": [{"role": "user", "content": [{"text": ...}]}, {"role": "assistant", "content": [{"text": ...}]}]}
  * Prompt/completion format - used by older text models (e.g. Titan Text, Cohere, Llama 2 era):
      {"prompt": "...", "completion": "..."}
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import hashlib
import json
import random
import re
import statistics

from common.llm import banner

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
SYSTEM_PROMPT = "You are ShopEasy's friendly support agent. Reply in 1-3 short sentences, start with 'Hi there,' and end with 'Regards, ShopEasy Support.'"
MAX_CHARS = 2000          # drop very long rows (they waste tokens and may exceed the model's context limit)
VALIDATION_SHARE = 0.2
PII = {"[EMAIL]": r"[\w.+-]+@[\w-]+\.[\w.-]+", "[CARD]": r"\b(?:\d[ -]?){12,18}\d\b",
       "[PHONE]": r"(?:\+91[ -]?)?\b[6-9]\d{9}\b"}


def approx_tokens(text: str) -> int:
    return max(1, round(len(text) / 4))  # ~4 characters per token in English


def scrub(text: str) -> tuple[str, int]:
    n = 0
    for tag, pattern in PII.items():
        text, k = re.subn(pattern, tag, text)
        n += k
    return text, n


def to_conversation(user: str, assistant: str) -> dict:
    return {"schemaVersion": "bedrock-conversation-2024", "system": [{"text": SYSTEM_PROMPT}],
            "messages": [{"role": "user", "content": [{"text": user}]},
                         {"role": "assistant", "content": [{"text": assistant}]}]}


def to_prompt_completion(user: str, assistant: str) -> dict:
    return {"prompt": f"{SYSTEM_PROMPT}\n\nCustomer: {user}\nAgent:", "completion": f" {assistant}"}


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def prepare(verbose: bool = True) -> dict:
    log = print if verbose else (lambda *a, **k: None)
    raw = [json.loads(line) for line in open(HERE / "data" / "raw_support_tickets.jsonl", encoding="utf-8")]
    log(f"\n[Step 1] Loaded {len(raw)} raw tickets")
    counts = {"empty_reply": 0, "too_long": 0, "low_csat": 0, "duplicate": 0, "pii_masked": 0}
    seen, clean = set(), []
    for t in raw:
        user = " ".join(t["customer_message"].split())   # collapse whitespace
        reply = " ".join(t["agent_reply"].split())
        if not reply:
            counts["empty_reply"] += 1
            continue
        if len(user) + len(reply) > MAX_CHARS:
            counts["too_long"] += 1
            continue
        if t.get("csat", 5) < 4:      # learn only from GOOD agent answers
            counts["low_csat"] += 1
            continue
        user, n1 = scrub(user)
        reply, n2 = scrub(reply)
        counts["pii_masked"] += n1 + n2
        key = hashlib.md5(re.sub(r"\W+", " ", user.lower()).strip().encode()).hexdigest()
        if key in seen:               # same question (ignoring case/punctuation) = duplicate
            counts["duplicate"] += 1
            continue
        seen.add(key)
        clean.append({"id": t["ticket_id"], "category": t["category"], "user": user, "assistant": reply})
    log("[Step 2] Cleaning report")
    for k, v in counts.items():
        log(f"  {k:<12}: {v}")
    log(f"  kept        : {len(clean)}")
    log(f"  example after PII scrub: {next(c['user'] for c in clean if '[' in c['user'])}")

    # Step 3: split. Shuffle with a fixed seed so the split is reproducible; keep every category in train.
    rng = random.Random(42)
    rng.shuffle(clean)
    n_val = max(1, int(len(clean) * VALIDATION_SHARE))
    val, train = clean[:n_val], clean[n_val:]
    log(f"\n[Step 3] Split: train={len(train)}  validation={len(val)}  (seed 42)")

    OUT.mkdir(exist_ok=True)
    paths = {"train": OUT / "train.jsonl", "validation": OUT / "validation.jsonl",
             "train_prompt_completion": OUT / "train_prompt_completion.jsonl"}
    write_jsonl(paths["train"], [to_conversation(c["user"], c["assistant"]) for c in train])
    write_jsonl(paths["validation"], [to_conversation(c["user"], c["assistant"]) for c in val])
    write_jsonl(paths["train_prompt_completion"], [to_prompt_completion(c["user"], c["assistant"]) for c in train])

    toks = [approx_tokens(SYSTEM_PROMPT + c["user"] + c["assistant"]) for c in train]
    log("\n[Step 4] Token statistics (train, approx 4 chars/token)")
    log(f"  records={len(toks)}  min={min(toks)}  mean={statistics.mean(toks):.0f}  max={max(toks)}  total={sum(toks)}")
    epochs = 2
    log(f"  Tokens processed for {epochs} epochs = {sum(toks) * epochs}. Bedrock bills customization per 1K tokens")
    log("  processed (+ monthly model storage + inference). Check the Bedrock pricing page for your model.")
    log("\n[Step 5] Files written")
    for name, p in paths.items():
        log(f"  {p.relative_to(HERE.parent)}  ({sum(1 for _ in open(p, encoding='utf-8'))} lines)")
    log("  First conversation record:")
    log("  " + open(paths["train"], encoding="utf-8").readline().strip()[:260] + " ...")
    return paths


if __name__ == "__main__":
    banner("13-finetuning / 02 - Prepare dataset (clean, PII scrub, dedupe, Bedrock JSONL, split)")
    prepare()
    print("\n  Real projects: aim for 100s-1000s of high-quality examples; Bedrock has min/max record and token limits")
    print("  per base model (see 'Prepare your training datasets' in the Bedrock docs).")
