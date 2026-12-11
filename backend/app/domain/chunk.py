from dataclasses import dataclass


@dataclass(frozen=True)
class Chunk:
    """One searchable passage: a curriculum section plus the metadata used for citations."""

    id: str
    grade: int
    unit: int
    lesson: int
    lesson_title: str
    section: str
    url: str
    text: str
