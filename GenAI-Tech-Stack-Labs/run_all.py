"""Run every lab script and report pass/fail.

    python run_all.py              # all modules
    python run_all.py 05-rag       # one module
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> int:
    only = sys.argv[1:] or None
    modules = sorted(p for p in ROOT.iterdir() if p.is_dir() and p.name[:2].isdigit())
    if only:
        modules = [m for m in modules if m.name in only]
    results = []
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    for module in modules:
        for script in sorted(module.glob("[0-9][0-9]_*.py")):
            start = time.perf_counter()
            proc = subprocess.run([sys.executable, str(script)], cwd=ROOT, capture_output=True,
                                  text=True, encoding="utf-8", errors="replace", timeout=300, env=env)
            secs = time.perf_counter() - start
            ok = proc.returncode == 0
            results.append((f"{module.name}\\{script.name}", ok, secs))
            print(f"{'PASS' if ok else 'FAIL'}  {secs:5.1f}s  {module.name}\\{script.name}")
            if not ok:
                print("      " + "\n      ".join((proc.stderr or proc.stdout).strip().splitlines()[-8:]))
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} scripts passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
