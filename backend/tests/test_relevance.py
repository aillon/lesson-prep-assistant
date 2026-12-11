from app.domain.filters import Filters
from app.domain.relevance import passes_relevance_gate
from app.domain.scored_chunk import ScoredChunk
from tests.helpers import make_chunk

NO_LESSON = Filters()
LESSON_5 = Filters(lesson=5)


def result(score: float, matched_terms: int, query_terms: int = 1) -> list[ScoredChunk]:
    return [ScoredChunk(make_chunk(), score, matched_terms, query_terms)]


def gate(results, filters=NO_LESSON, lesson_is_loaded=False, **settings) -> bool:
    return passes_relevance_gate(results, filters, lesson_is_loaded, **settings)


def test_no_results_fail_even_when_a_lesson_is_named():
    assert not gate([])
    assert not gate([], LESSON_5, lesson_is_loaded=True)


def test_named_lesson_that_is_loaded_passes_whatever_the_score():
    assert gate(result(0.08, 1, 8), LESSON_5, lesson_is_loaded=True)


def test_named_lesson_that_does_not_exist_fails():
    assert not gate(result(5.0, 2, 2), Filters(lesson=25), lesson_is_loaded=False)


def test_without_a_lesson_enough_terms_and_score_pass():
    assert gate(result(1.0, 1))


def test_without_a_lesson_score_below_floor_fails():
    assert not gate(result(0.4, 2, 2))


def test_without_a_lesson_too_few_matched_terms_fail():
    assert not gate(result(3.0, 1), min_terms=2)


def test_without_a_lesson_half_of_the_terms_is_enough_but_less_is_not():
    assert gate(result(3.0, 2, 4))
    assert not gate(result(3.0, 1, 4))


def test_settings_are_configurable():
    assert gate(result(0.4, 1), score_floor=0.3)
    assert gate(result(3.0, 1, 4), min_term_share=0.25)
