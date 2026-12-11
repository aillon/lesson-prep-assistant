from app.adapters.bm25_retriever import BM25Retriever
from app.adapters.text_normalizer import normalize
from app.domain.filters import Filters
from app.domain.search_index import SearchIndex
from tests.helpers import make_chunk


def make_retriever(*chunks):
    # rank-bm25 gives a term zero weight when half or more of the chunks contain it,
    # so tiny corpora need unrelated filler to behave like a real one.
    chunks = (*chunks, *FILLER)
    tokens = [normalize(f"{c.section} {c.text}") for c in chunks]
    return BM25Retriever(SearchIndex(1, list(chunks), tokens))


FILLER = [make_chunk(f"filler-{n}", lesson=9, text=f"unrelated words {n}") for n in range(8)]

CHUNKS = [
    make_chunk("g6-u2-l1", lesson=1, text="A ratios compares two quantities."),
    make_chunk("g6-u2-l2", lesson=2, text="Equivalent ratios come from multiplying."),
    make_chunk("g7-u1-l2", grade=7, unit=1, lesson=2, text="Equivalent ratios in proportions."),
    make_chunk("g6-u3-l2", unit=3, lesson=2, text="Unrelated unit about area."),
]


def test_finds_matching_chunks_best_first():
    results = make_retriever(*CHUNKS).search("equivalent ratios", Filters())
    assert {r.chunk.id for r in results[:2]} == {"g6-u2-l2", "g7-u1-l2"}
    assert results[0].score >= results[1].score > 0
    assert (results[0].matched_terms, results[0].query_terms) == (2, 2)


def test_filters_by_grade_unit_and_lesson():
    retriever = make_retriever(*CHUNKS)
    assert [r.chunk.id for r in retriever.search("ratios", Filters(grade=7))] == ["g7-u1-l2"]
    assert [r.chunk.id for r in retriever.search("ratios", Filters(unit=2, lesson=2))] == [
        "g6-u2-l2"
    ]
    assert retriever.search("ratios", Filters(lesson=3)) == []


def test_limit():
    assert len(make_retriever(*CHUNKS).search("ratio ratios equivalent", Filters(), limit=1)) == 1


def test_no_matching_term_returns_nothing():
    assert make_retriever(*CHUNKS).search("photosynthesis", Filters()) == []


def test_question_of_only_stopwords_returns_nothing():
    assert make_retriever(*CHUNKS).search("what is the", Filters()) == []


def test_result_keeps_the_original_text():
    chunk = make_chunk("x", text=r"Fill in \boxed{\phantom{3}} ratios")
    result = make_retriever(chunk, make_chunk("y", text="other")).search("ratios", Filters())[0]
    assert result.chunk.text == r"Fill in \boxed{\phantom{3}} ratios"


def test_singular_query_finds_plural_text():
    results = make_retriever(*CHUNKS).search("ratio", Filters())
    assert {r.chunk.id for r in results} >= {"g6-u2-l1", "g6-u2-l2"}


def test_has_chunks_tells_whether_a_lesson_is_loaded():
    retriever = make_retriever(*CHUNKS)
    assert retriever.has_chunks(Filters(lesson=2))
    assert not retriever.has_chunks(Filters(lesson=25))
    assert not retriever.has_chunks(Filters(grade=7, lesson=1))
