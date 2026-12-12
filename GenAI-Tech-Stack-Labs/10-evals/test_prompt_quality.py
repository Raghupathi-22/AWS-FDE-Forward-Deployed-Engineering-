"""Evals as automated tests - run them in CI on every prompt / model / retrieval change.

    python -m pytest 10-evals -q          # if pytest is installed  (pip install pytest)
    python 10-evals\\test_prompt_quality.py   # works without pytest (tiny built-in runner below)

Rules of thumb for LLM tests:
  * Use temperature=0 and thresholds on AVERAGES, not exact strings (LLM output wording changes).
  * Keep a fast "smoke" set (~20 items) for every pull request and a big set for nightly runs.
  * Unit-test your metric functions too - a buggy metric gives false confidence.
"""
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval_lib import RagQA, is_refusal, keyword_recall, load_golden, mean, score_item, token_f1  # noqa: E402

REQUIRED_KEYS = {"id", "question", "expected_answer", "context", "category", "keywords", "relevant_doc_ids", "answerable"}


@lru_cache(maxsize=None)
def production_run() -> tuple:
    """Run the production prompt (v1) once and reuse the results in every test (saves time and money)."""
    qa = RagQA()
    return tuple((g, score_item(g, qa.answer(g["question"], version="v1")["answer"])) for g in load_golden())


# ----------------------------------------------------------------------------- dataset tests
def test_golden_dataset_is_valid():
    data = load_golden()
    assert len(data) >= 15, "golden set too small to be meaningful"
    assert len({d["id"] for d in data}) == len(data), "duplicate ids"
    for d in data:
        assert REQUIRED_KEYS <= d.keys(), f"{d.get('id')} missing keys"
        assert d["answerable"] == bool(d["relevant_doc_ids"]), f"{d['id']} label mismatch"
    assert any(not d["answerable"] for d in data), "need unanswerable items to test refusals"


# ----------------------------------------------------------------------------- metric unit tests
def test_metric_functions():
    assert token_f1("Rs 99", "rs 99") == 1.0
    assert token_f1("hello", "bye") == 0.0
    assert keyword_recall("Delivery costs Rs 99.", ["99"]) == 1.0
    assert is_refusal("I don't know based on the provided context.")
    assert not is_refusal("The charge is Rs 99.")


# ----------------------------------------------------------------------------- quality gate tests
def test_production_prompt_meets_quality_bar():
    results = production_run()
    answerable = [s for g, s in results if g["answerable"]]
    assert mean(s["kw"] for s in answerable) >= 0.75, "key facts missing from too many answers"
    assert mean(s["f1"] for s in answerable) >= 0.40, "answers drifted too far from expected answers"


def test_refuses_unanswerable_questions():
    results = production_run()
    unanswerable = [s for g, s in results if not g["answerable"]]
    assert mean(s["refusal_ok"] for s in unanswerable) >= 0.75, "bot is hallucinating on out-of-scope questions"


if __name__ == "__main__":
    # Minimal runner so the file is useful even when pytest is not installed.
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"PASS  {t.__name__}")
        except AssertionError as e:
            failed += 1
            print(f"FAIL  {t.__name__}: {e}")
    print(f"\n{len(tests) - failed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
