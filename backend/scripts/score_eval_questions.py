"""Prints the top 5 results and BM25 scores for every eval question.

Used to choose the relevance threshold. Run from backend/:
    uv run python -m scripts.score_eval_questions
"""

import statistics
from pathlib import Path

import yaml

from app.adapters.bm25_retriever import BM25Retriever
from app.adapters.local_file_store import LocalFileStore
from app.domain.relevance import passes_relevance_gate
from app.service.query_parser import parse_query

EVAL_QUESTIONS = Path("tests/eval_questions.yaml")
INDEX_DIR = Path("../data/index")


def main() -> None:
    retriever = BM25Retriever(LocalFileStore(INDEX_DIR).load_current())
    questions = yaml.safe_load(EVAL_QUESTIONS.read_text(encoding="utf-8"))
    best_by_status: dict[str, list[float]] = {}
    passed_but_not_found: list[str] = []
    answerable_rejected: list[str] = []
    for entry in questions:
        parsed = parse_query(entry["question"])
        results = retriever.search(parsed.search_text, parsed.filters, limit=5)
        print(f"\n{entry['question']}  [expected: {entry['expected_status']}]")
        print(f"  filters={parsed.filters}  search_text={parsed.search_text!r}")
        for rank, result in enumerate(results, start=1):
            print(f"  {rank}. {result.score:6.2f}  terms={result.matched_terms}  {result.chunk.id}")
        if not results:
            print("  (no passage matches any query term)")
        passed = passes_relevance_gate(
            results, parsed.filters, retriever.has_chunks(parsed.filters)
        )
        print(f"  gate: {'PASS' if passed else 'BLOCK'}")
        if passed and entry["expected_status"] == "not_found":
            passed_but_not_found.append(entry["question"])
        if not passed and entry["expected_status"] == "answered":
            answerable_rejected.append(entry["question"])
        best = results[0].score if results else 0.0
        best_by_status.setdefault(entry["expected_status"], []).append(best)
    print("\nBest score per expected status")
    for status, scores in best_by_status.items():
        print(
            f"  {status:10} n={len(scores)} min={min(scores):.2f} "
            f"median={statistics.median(scores):.2f} max={max(scores):.2f}"
        )
    print("\nGate errors")
    print(f"  Answerable questions rejected: {len(answerable_rejected)}")
    for question in answerable_rejected:
        print(f"    {question}")
    print(f"  Not-found questions that pass (left to the model layer): {len(passed_but_not_found)}")
    for question in passed_but_not_found:
        print(f"    {question}")


if __name__ == "__main__":
    main()
