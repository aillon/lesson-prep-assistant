from typing import Protocol

from app.domain.chunk import Chunk
from app.domain.search_index import SearchIndex


class IndexStore(Protocol):
    """Saves versioned indexes and tracks which one is current.

    load and load_current raise IndexMissingError when the index is missing or corrupt.
    """

    def save(self, chunks: list[Chunk], tokens: list[list[str]]) -> int:
        """Stores a new index under the next version number and returns it. Does not publish it."""
        ...

    def load(self, version: int) -> SearchIndex: ...

    def set_current(self, version: int) -> None: ...

    def load_current(self) -> SearchIndex: ...
