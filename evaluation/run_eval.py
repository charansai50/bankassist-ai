"""Evaluate the RAG system on the curated test set.

Run from the backend/ directory (so app imports resolve):

    python ../evaluation/run_eval.py

Reports, with no API key required:
  * Retrieval hit-rate@k  — is the expected source among the retrieved chunks?
  * MRR (mean reciprocal rank) of the expected source
  * Guardrail accuracy    — are out-of-scope questions correctly declined?

If the `ragas` package and an ANTHROPIC_API_KEY are available, you can extend
this script with generation-quality metrics (faithfulness, answer relevance).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

# Allow running from backend/ with `python ../evaluation/run_eval.py`
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.rag.retriever import retrieve  # noqa: E402

QUESTIONS_PATH = Path(__file__).with_name("test_questions.json")


def main() -> None:
    cases = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))

    in_scope = [c for c in cases if c["expected_source"]]
    out_scope = [c for c in cases if not c["expected_source"]]

    hits = 0
    reciprocal_ranks: list[float] = []
    misses: list[str] = []

    for case in in_scope:
        result = retrieve(case["question"])
        sources = [c.source for c in result.chunks]
        if case["expected_source"] in sources:
            hits += 1
            rank = sources.index(case["expected_source"]) + 1
            reciprocal_ranks.append(1.0 / rank)
        else:
            reciprocal_ranks.append(0.0)
            misses.append(case["question"])

    guarded_correctly = 0
    false_answers: list[str] = []
    for case in out_scope:
        result = retrieve(case["question"])
        if not result.is_confident:
            guarded_correctly += 1
        else:
            false_answers.append(
                f"{case['question']} (best similarity {result.best_similarity:.2f})"
            )

    print("=" * 60)
    print("BankAssist RAG Evaluation")
    print("=" * 60)
    print(f"In-scope questions:      {len(in_scope)}")
    print(f"Retrieval hit-rate@k:    {hits / len(in_scope):.0%}")
    print(f"MRR:                     {sum(reciprocal_ranks) / len(reciprocal_ranks):.2f}")
    print(f"Out-of-scope questions:  {len(out_scope)}")
    print(f"Guardrail accuracy:      {guarded_correctly / len(out_scope):.0%}")

    if misses:
        print("\nMissed retrievals:")
        for q in misses:
            print(f"  - {q}")
    if false_answers:
        print("\nOut-of-scope questions that were NOT guarded:")
        for q in false_answers:
            print(f"  - {q}")


if __name__ == "__main__":
    main()
