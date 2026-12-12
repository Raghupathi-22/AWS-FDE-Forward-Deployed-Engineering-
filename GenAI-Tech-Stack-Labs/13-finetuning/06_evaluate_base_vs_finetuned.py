"""06 - Evaluate base model vs fine-tuned model on a HELD-OUT set.

Never trust the training loss alone. Compare the base model and the tuned model on examples the tuned model
has NEVER seen (held-out), with the metrics that matter for the business:
  * correctness  - token F1 vs reference reply, keyword (fact) recall
  * style        - starts with "Hi there," and ends with "Regards, ShopEasy Support." (what we fine-tuned for)
  * brevity      - <= 60 words
  * cost         - base needs a long few-shot prompt on a bigger model; the tuned small model needs a short prompt
Offline, the "fine-tuned model" is SIMULATED: it answers with the closest training reply (it learned our style
and domain). With Bedrock, set FT_MODEL_ARN to your custom model deployment ARN to compare for real.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import importlib
import json
import os
import re
import string

from common import config
from common.embeddings import cosine, get_embedder
from common.llm import banner, get_llm, resolve_backend

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
banner("13-finetuning / 06 - Evaluate base vs fine-tuned model")
SYSTEM = "You are ShopEasy's friendly support agent. Reply in 1-3 short sentences, start with 'Hi there,' and end with 'Regards, ShopEasy Support.'"


# ------------------------------------------------------------------------------------- metrics (local copies)
def norm(t: str) -> list[str]:
    return "".join(c for c in t.lower() if c not in string.punctuation).split()


def token_f1(pred: str, ref: str) -> float:
    p, r = norm(pred), norm(ref)
    common = sum(min(p.count(w), r.count(w)) for w in set(p))
    if not common:
        return 0.0
    prec, rec = common / len(p), common / len(r)
    return 2 * prec * rec / (prec + rec)


def keyword_recall(pred: str, kws: list[str]) -> float:
    return sum(k.lower() in pred.lower() for k in kws) / len(kws) if kws else 1.0


def style_ok(pred: str) -> bool:
    return pred.strip().startswith("Hi there") and pred.strip().endswith("Regards, ShopEasy Support.")


# ------------------------------------------------------------------------------------- models
class SimulatedFineTuned:
    """Stand-in for a tuned model: returns the reply of the most similar training example."""
    model = "us.amazon.nova-micro-v1:0"  # priced as the small model we would fine-tune

    def __init__(self, train_file: Path):
        self.emb = get_embedder()
        self.pairs = []
        for line in open(train_file, encoding="utf-8"):
            rec = json.loads(line)
            self.pairs.append((rec["messages"][0]["content"][0]["text"], rec["messages"][1]["content"][0]["text"]))
        self.vecs = self.emb.embed_many([q for q, _ in self.pairs])

    def answer(self, question: str) -> str:
        v = self.emb.embed(question)
        best = max(range(len(self.pairs)), key=lambda i: cosine(v, self.vecs[i]))
        return self.pairs[best][1]


train_file = HERE / "output" / "train.jsonl"
if not train_file.exists():
    importlib.import_module("02_prepare_dataset").prepare(verbose=False)
heldout = [json.loads(line) for line in open(HERE / "data" / "heldout_eval.jsonl", encoding="utf-8")]
tuned = SimulatedFineTuned(train_file)

# Data leakage check: held-out questions must NOT be (near-)copies of training questions.
emb = tuned.emb
leaks = [h["customer_message"] for h in heldout
         if max(cosine(emb.embed(h["customer_message"]), v) for v in tuned.vecs) > 0.95]
print(f"\n[Step 1] {len(heldout)} held-out items, {len(tuned.pairs)} training pairs. Leakage check: "
      f"{'OK - no near-duplicates' if not leaks else f'WARNING {leaks}'}")

base_llm = get_llm()
ft_arn = os.getenv("FT_MODEL_ARN")
real_tuned = get_llm(model=ft_arn) if ft_arn and resolve_backend() == "bedrock" else None
print(f"  Base model: {base_llm.model} | Tuned model: {'REAL ' + ft_arn if real_tuned else 'SIMULATED (nearest training reply)'}")

# Base model gets a few-shot prompt (5 examples) to TRY to match the style - that is what you do without tuning.
few_shot = "\n\n".join(f"Customer: {q}\nReply: {a}" for q, a in tuned.pairs[:5])

print("\n[Step 2] Per-item comparison")
rows, totals = [], {"base": [], "tuned": []}
for h in heldout:
    q = h["customer_message"]
    base_resp = base_llm.chat([{"role": "user", "content": f"Examples:\n{few_shot}\n\nCustomer: {q}\nReply:"}],
                              system=SYSTEM, temperature=0, max_tokens=150)
    tuned_text = (real_tuned.chat([{"role": "user", "content": q}], system=SYSTEM, temperature=0).text
                  if real_tuned else tuned.answer(q))
    for name, text in (("base", base_resp.text), ("tuned", tuned_text)):
        totals[name].append({"f1": token_f1(text, h["reference_reply"]), "kw": keyword_recall(text, h["keywords"]),
                             "style": style_ok(text), "short": len(text.split()) <= 60,
                             "in_tok": len(f"{SYSTEM}{few_shot if name == 'base' else ''}{q}") // 4,
                             "out_tok": max(1, len(text) // 4)})
    b, t = totals["base"][-1], totals["tuned"][-1]
    print(f"  Q: {q}")
    print(f"     base : F1={b['f1']:.2f} kw={b['kw']:.2f} style={'Y' if b['style'] else 'N'} | {base_resp.text[:80]}")
    print(f"     tuned: F1={t['f1']:.2f} kw={t['kw']:.2f} style={'Y' if t['style'] else 'N'} | {tuned_text[:80]}")

print("\n[Step 3] Summary")
price = {"base": config.price_for("us.amazon.nova-pro-v1:0"), "tuned": config.price_for(SimulatedFineTuned.model)}
print(f"  {'model':<36} {'TokenF1':>8} {'KwRecall':>9} {'Style%':>7} {'<=60w%':>7} {'avg in tok':>10} {'$ per 1M req':>13}")
for name, label in (("base", "base (Nova Pro + 5-shot prompt)"), ("tuned", "fine-tuned (Nova Micro, short)")):
    rs = totals[name]
    avg = lambda k: sum(r[k] for r in rs) / len(rs)  # noqa: E731
    pin, pout = price[name]
    cost = (avg("in_tok") * pin + avg("out_tok") * pout)  # $ per 1M requests = tokens x price per 1M tokens
    print(f"  {label:<36} {avg('f1'):>8.2f} {avg('kw'):>9.2f} {avg('style'):>7.0%} {avg('short'):>7.0%} {avg('in_tok'):>10.0f} {cost:>13.2f}")
wins = sum(t["f1"] + t["kw"] > b["f1"] + b["kw"] for b, t in zip(totals["base"], totals["tuned"]))
print(f"\n  Tuned model wins on {wins}/{len(heldout)} items.")
print("  Read failures too: a tuned model can confidently give the closest-but-wrong answer (see the lowest kw rows).")
print("  Decision rule: ship only if quality >= base on held-out AND style/cost goals are met; re-check every retrain.")
