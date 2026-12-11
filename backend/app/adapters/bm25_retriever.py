from rank_bm25 import BM25Okapi

from app.adapters.text_normalizer import normalize
from app.domain.filters import Filters
from app.domain.scored_chunk import ScoredChunk
from app.domain.search_index import SearchIndex


class BM25Retriever:
    """In-memory BM25 keyword search over a SearchIndex (D7). Implements the Retriever port."""

    def __init__(self, index: SearchIndex) -> None:
        self._index = index
        self._bm25 = BM25Okapi(index.tokens)
        self._token_sets = [set(tokens) for tokens in index.tokens]

    def search(self, query: str, filters: Filters, limit: int = 5) -> list[ScoredChunk]:
        query_tokens = normalize(query)
        if not query_tokens:
            return []
        # Score the whole corpus so term weights do not change with the filter, then filter.
        scores = self._bm25.get_scores(query_tokens)
        unique_query_tokens = set(query_tokens)
        results = []
        for chunk, score, token_set in zip(
            self._index.chunks, scores, self._token_sets, strict=True
        ):
            if score <= 0 or not _matches(chunk, filters):
                continue
            matched = len(unique_query_tokens & token_set)
            results.append(ScoredChunk(chunk, float(score), matched, len(unique_query_tokens)))
        results.sort(key=lambda result: (-result.score, result.chunk.id))
        return results[:limit]

    def has_chunks(self, filters: Filters) -> bool:
        return any(_matches(chunk, filters) for chunk in self._index.chunks)


def _matches(chunk, filters: Filters) -> bool:
    return (
        (filters.grade is None or chunk.grade == filters.grade)
        and (filters.unit is None or chunk.unit == filters.unit)
        and (filters.lesson is None or chunk.lesson == filters.lesson)
    )
