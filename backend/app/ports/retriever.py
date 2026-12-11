from typing import Protocol

from app.domain.filters import Filters
from app.domain.scored_chunk import ScoredChunk


class Retriever(Protocol):
    """Question text and filters in, best passages out, highest score first.

    Only passages that match at least one query term are returned.
    """

    def search(self, query: str, filters: Filters, limit: int = 5) -> list[ScoredChunk]: ...

    def has_chunks(self, filters: Filters) -> bool:
        """True if any loaded passage is in scope of the filters (does lesson 25 exist?)."""
        ...
