"""04 - LoRA intuition with pure numpy (no GPU, no torch).

Full fine-tuning updates EVERY weight of the model -> billions of parameters, huge GPU memory, one big copy
of the model per customer. LoRA (Low-Rank Adaptation) freezes the original weight matrix W and learns a small
"adapter":   W_new = W + (alpha / r) * B @ A      with  B: (d_out x r),  A: (r x d_in),  r << d
Why does that work? The CHANGE a task needs is usually "low rank" - it lives in a few directions.
Here we build a toy layer, create a target that differs from W by a rank-2 change, and train only A and B.
"""
import sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np

from common.llm import banner

banner("13-finetuning / 04 - LoRA concepts with numpy")
rng = np.random.default_rng(0)

D_IN, D_OUT, N = 64, 64, 512
W = rng.normal(0, 1 / np.sqrt(D_IN), (D_OUT, D_IN))        # "pretrained" weights - FROZEN
true_delta = rng.normal(0, 0.3, (D_OUT, 2)) @ rng.normal(0, 0.3, (2, D_IN))   # the task needs a rank-2 change
X = rng.normal(0, 1, (N, D_IN))                              # training inputs
Y = X @ (W + true_delta).T + rng.normal(0, 0.01, (N, D_OUT))  # desired outputs for our "task"


def mse(pred: np.ndarray) -> float:
    return float(np.mean((pred - Y) ** 2))


def train_lora(r: int, alpha: float | None = None, lr: float = 0.02, steps: int = 300, verbose: bool = False):
    """Train only A and B with plain gradient descent. Returns (final loss, #trainable params, merged W)."""
    A = rng.normal(0, 0.1, (r, D_IN))   # A random, B zeros -> adapter starts as "no change" (same as original model)
    B = np.zeros((D_OUT, r))
    scale = (alpha or 2 * r) / r        # common default: alpha = 2r -> scale 2 (keeps lr stable across ranks)
    for step in range(steps + 1):
        H = X @ A.T                       # (N, r)   low-rank "bottleneck"
        pred = X @ W.T + scale * H @ B.T  # frozen path + adapter path
        err = (pred - Y) / N              # gradient of 0.5 * squared error, averaged over samples
        grad_B = scale * err.T @ H        # (D_OUT, r)
        grad_A = scale * (err @ B).T @ X  # (r, D_IN)
        if verbose and step in (0, 2, 5, 10, 20, 40, 80, 160, 300):
            print(f"    step {step:>4}  loss={mse(pred):.5f}")
        B -= lr * grad_B                  # gradient descent: step against the gradient
        A -= lr * grad_A
    final = mse(X @ (W + scale * B @ A).T)
    return final, A.size + B.size, (W + scale * B @ A)


full_params = W.size
print(f"\n[Step 1] Frozen layer W: {D_OUT} x {D_IN} = {full_params} parameters")
print(f"  Loss with the ORIGINAL model (no tuning): {mse(X @ W.T):.5f}")

print("\n[Step 2] Train a rank-4 LoRA adapter (only A and B change, W stays frozen)")
loss, trainable, W_merged = train_lora(r=4, verbose=True)
print("  (0.0001 is the noise floor we added to Y - the adapter learned the task)")
print(f"  Final loss {loss:.5f} with {trainable} trainable params = {trainable / full_params:.1%} of full fine-tuning")

print("\n[Step 3] Effect of rank r (the main LoRA hyperparameter)")
print(f"  {'rank':>4} {'trainable':>10} {'% of full':>10} {'final loss':>11}")
for r in (1, 2, 4, 8, 16):
    l, p, _ = train_lora(r=r)
    print(f"  {r:>4} {p:>10} {p / full_params:>10.1%} {l:>11.5f}")
print("  -> rank 1 is too small for a rank-2 change; rank >= 2 already fits. Bigger r = more params, little gain.")

print("\n[Step 4] Merge for inference: W_merged = W + (alpha/r) * B @ A  -> same shape, ZERO extra latency")
print(f"  W_merged shape {W_merged.shape}, merged loss {mse(X @ W_merged.T):.5f}")
print("  Or keep adapters separate: one base model + many small adapters (one per customer/task).")

print("\n[Scale it up] A 7B-parameter model, LoRA r=16 on attention matrices trains ~0.1-1% of the weights.")
print("  QLoRA = LoRA on a 4-bit quantised frozen model -> fine-tune 7B-13B models on a single GPU.")
print("  On AWS: SageMaker training jobs / JumpStart / HyperPod for LoRA on open models; Bedrock manages")
print("  this for you in model customization jobs (you only give data + hyperparameters).")
