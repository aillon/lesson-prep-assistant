from app.domain.filters import Filters
from app.domain.scored_chunk import ScoredChunk

# Chosen from the eval score data (D35, D40, D42). The environment variables RELEVANCE_MIN_TERMS,
# RELEVANCE_SCORE_FLOOR and RELEVANCE_MIN_TERM_SHARE override them once config.py exists (slice 3).
DEFAULT_MIN_TERMS = 1
DEFAULT_SCORE_FLOOR = 0.5
DEFAULT_MIN_TERM_SHARE = 0.5


def passes_relevance_gate(
    results: list[ScoredChunk],
    filters: Filters,
    lesson_is_loaded: bool,
    min_terms: int = DEFAULT_MIN_TERMS,
    score_floor: float = DEFAULT_SCORE_FLOOR,
    min_term_share: float = DEFAULT_MIN_TERM_SHARE,
) -> bool:
    """Decides whether to call the model (D42).

    No matching passage: no. The question names a lesson: yes if that lesson is loaded, no if it
    does not exist, and the model's INSUFFICIENT marker judges relevance. No lesson named: the
    best passage must match enough of the question's terms and score above the floor.
    """
    if not results:
        return False
    if filters.lesson is not None:
        return lesson_is_loaded
    best = results[0]
    return (
        best.matched_terms >= min_terms
        and best.score >= score_floor
        and best.matched_terms / best.query_terms >= min_term_share
    )
