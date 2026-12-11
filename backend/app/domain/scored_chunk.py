from dataclasses import dataclass

from app.domain.chunk import Chunk


@dataclass(frozen=True)
class ScoredChunk:
    """A search result: the chunk, its BM25 score and how many of the question's distinct
    (normalized, stemmed) terms it contains, out of query_terms."""

    chunk: Chunk
    score: float
    matched_terms: int
    query_terms: int
