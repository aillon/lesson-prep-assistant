import json
from pathlib import Path

import pytest
import yaml

from app.adapters.bm25_retriever import BM25Retriever
from app.adapters.text_normalizer import normalize
from app.domain.chunk import Chunk
from app.domain.relevance import passes_relevance_gate
from app.domain.search_index import SearchIndex
from app.service.query_parser import parse_query

TESTS_DIR = Path(__file__).parent
QUESTIONS = yaml.safe_load((TESTS_DIR / "eval_questions.yaml").read_text(encoding="utf-8"))
ANSWERABLE = [q for q in QUESTIONS if q["expected_status"] == "answered"]


@pytest.fixture(scope="module")
def retriever() -> BM25Retriever:
    raw = json.loads((TESTS_DIR / "fixtures" / "unit-2-chunks.json").read_text(encoding="utf-8"))
    chunks = [Chunk(**fields) for fields in raw]
    tokens = [normalize(f"{c.lesson_title} {c.section} {c.text}") for c in chunks]
    return BM25Retriever(SearchIndex(1, chunks, tokens))


@pytest.mark.parametrize("entry", ANSWERABLE, ids=[q["question"] for q in ANSWERABLE])
def test_expected_lesson_is_in_top_5(retriever: BM25Retriever, entry: dict):
    parsed = parse_query(entry["question"])
    results = retriever.search(parsed.search_text, parsed.filters, limit=5)
    assert {r.chunk.lesson for r in results} & set(entry["expected_lessons"])


# These pass the gate on purpose. The passages are on topic or share vocabulary with the
# question, so the model's INSUFFICIENT marker has to say they do not answer it (D36, D42).
EXPECTED_MODEL_LAYER_NOT_FOUND = {
    "What are the answers to the practice problems in Lesson 4?",
    "How do I teach dividing fractions?",
}


@pytest.mark.parametrize("entry", QUESTIONS, ids=[q["question"] for q in QUESTIONS])
def test_relevance_gate_matches_expected_status(retriever: BM25Retriever, entry: dict):
    parsed = parse_query(entry["question"])
    results = retriever.search(parsed.search_text, parsed.filters, limit=5)
    lesson_is_loaded = retriever.has_chunks(parsed.filters)
    expected_to_pass = (
        entry["expected_status"] == "answered"
        or entry["question"] in EXPECTED_MODEL_LAYER_NOT_FOUND
    )
    assert passes_relevance_gate(results, parsed.filters, lesson_is_loaded) == expected_to_pass
