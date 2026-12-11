from dataclasses import dataclass

from app.domain.chunk import Chunk


@dataclass(frozen=True)
class SearchIndex:
    """A published index: the chunks (original text, for display) and their search tokens.

    tokens[i] is the normalized token list of chunks[i].
    """

    version: int
    chunks: list[Chunk]
    tokens: list[list[str]]
