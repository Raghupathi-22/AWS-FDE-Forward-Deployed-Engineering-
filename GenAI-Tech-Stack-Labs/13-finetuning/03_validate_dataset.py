"""03 - Validate a Bedrock fine-tuning JSONL file BEFORE you upload it.

A customization job that fails after 40 minutes because line 812 has a bad role costs time and money.
Bedrock validates too, but checking locally gives faster, clearer errors. We check:
  * every line is valid JSON and has schemaVersion "bedrock-conversation-2024"
  * "system" (optional) is a list of {"text": str}
  * "messages" alternate user -> assistant -> user ..., start with user and END with assistant
  * every content block has non-empty text
  * size limits: characters/tokens per record, number of records
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import importlib
import json
from collections import Counter

from common.llm import banner

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
MAX_RECORD_TOKENS = 4000    # example limit - check the real limit for your base model / context length
MIN_RECORDS = 8             # example minimum - Bedrock enforces model-specific minimums


def validate_record(rec: dict) -> list[str]:
    errors = []
    if rec.get("schemaVersion") != "bedrock-conversation-2024":
        errors.append("schemaVersion must be 'bedrock-conversation-2024'")
    system = rec.get("system", [])
    if not isinstance(system, list) or any(not isinstance(s, dict) or not str(s.get("text", "")).strip() for s in system):
        errors.append("system must be a list of {'text': non-empty str}")
    msgs = rec.get("messages")
    if not isinstance(msgs, list) or len(msgs) < 2:
        return errors + ["messages must be a list with at least 2 turns"]
    for i, m in enumerate(msgs):
        expected = "user" if i % 2 == 0 else "assistant"
        if m.get("role") != expected:
            errors.append(f"message {i}: role '{m.get('role')}' but expected '{expected}' (roles must alternate)")
        content = m.get("content")
        if not isinstance(content, list) or not content:
            errors.append(f"message {i}: content must be a non-empty list of blocks")
        elif any(not str(b.get("text", "")).strip() for b in content if isinstance(b, dict)):
            errors.append(f"message {i}: empty text block")
    if msgs[-1].get("role") != "assistant":
        errors.append("last message must be from the assistant (that is what the model learns)")
    tokens = len(json.dumps(rec)) // 4
    if tokens > MAX_RECORD_TOKENS:
        errors.append(f"record too long: ~{tokens} tokens > {MAX_RECORD_TOKENS}")
    return errors


def validate_file(path: Path) -> dict:
    report = {"file": path.name, "records": 0, "valid": 0, "errors": [], "roles": Counter(), "tokens": []}
    for line_no, line in enumerate(open(path, encoding="utf-8"), 1):
        if not line.strip():
            continue
        report["records"] += 1
        try:
            rec = json.loads(line)
        except json.JSONDecodeError as e:
            report["errors"].append((line_no, f"invalid JSON: {e.msg}"))
            continue
        errs = validate_record(rec)
        report["errors"] += [(line_no, e) for e in errs]
        report["valid"] += not errs
        report["roles"].update(m.get("role") for m in rec.get("messages", []) if isinstance(m, dict))
        report["tokens"].append(len(line) // 4)
    return report


def print_report(r: dict, min_records: int = 1) -> None:
    status = "PASS" if not r["errors"] and r["records"] >= min_records else "FAIL"
    toks = r["tokens"] or [0]
    print(f"  {r['file']:<28} records={r['records']:<3} valid={r['valid']:<3} roles={dict(r['roles'])} "
          f"tokens/record max={max(toks)} -> {status}")
    if r["records"] < min_records:
        print(f"     ! only {r['records']} records (< {min_records} required for this file)")
    for line_no, err in r["errors"][:8]:
        print(f"     line {line_no}: {err}")


if __name__ == "__main__":
    banner("13-finetuning / 03 - Validate fine-tuning JSONL")
    out = HERE / "output"
    if not (out / "train.jsonl").exists():
        print("\n  output/train.jsonl not found -> running 02_prepare_dataset.prepare() first")
        importlib.import_module("02_prepare_dataset").prepare(verbose=False)

    print("\n[Step 1] Validate the files produced by 02_prepare_dataset.py")
    print_report(validate_file(out / "train.jsonl"), min_records=MIN_RECORDS)
    print_report(validate_file(out / "validation.jsonl"))

    print("\n[Step 2] Validate a deliberately BROKEN file (to see the error messages)")
    good = json.loads(open(out / "train.jsonl", encoding="utf-8").readline())
    bad_rows = [
        json.dumps(good),
        json.dumps({**good, "schemaVersion": "2023"}),
        json.dumps({**good, "messages": [good["messages"][1], good["messages"][0]]}),               # wrong order
        json.dumps({**good, "messages": good["messages"][:1]}),                                     # no assistant
        json.dumps({**good, "messages": [good["messages"][0], {"role": "assistant", "content": [{"text": ""}]}]}),
        '{"schemaVersion": "bedrock-conversation-2024", "messages": [ broken json',
    ]
    bad_path = out / "broken_example.jsonl"
    bad_path.write_text("\n".join(bad_rows) + "\n", encoding="utf-8")
    print_report(validate_file(bad_path))
    print("\n  Fix every error, then upload: aws s3 cp 13-finetuning\\output\\train.jsonl s3://<bucket>/finetune/")
