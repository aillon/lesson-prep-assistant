from app.adapters.text_normalizer import normalize
from app.domain.chunk import Chunk
from app.domain.errors import IndexMissingError
from app.ports.index_store import IndexStore


class IndexValidationError(Exception):
    """The newly saved index does not look right, so it was not published."""


def build_and_publish(chunks: list[Chunk], store: IndexStore) -> int:
    """Flow A step 4: normalize, save as a new version, validate, then move the pointer (D15).

    The searchable text is the lesson title, the section name and the section text.
    A failed validation leaves the previous index live.
    """
    tokens = [normalize(f"{c.lesson_title} {c.section} {c.text}") for c in chunks]
    version = store.save(chunks, tokens)
    try:
        saved = store.load(version)
    except IndexMissingError as error:
        raise IndexValidationError(f"Saved index v{version} cannot be read back") from error
    if not saved.chunks or len(saved.chunks) != len(chunks):
        raise IndexValidationError(f"Saved index v{version} has the wrong number of chunks")
    if any(not chunk_tokens for chunk_tokens in saved.tokens):
        raise IndexValidationError(f"Saved index v{version} has a chunk with no search tokens")
    store.set_current(version)
    return version
