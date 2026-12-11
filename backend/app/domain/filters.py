from dataclasses import dataclass


@dataclass(frozen=True)
class Filters:
    """Optional narrowing of a search. None means "any". (Java: a record with nullable fields.)"""

    grade: int | None = None
    unit: int | None = None
    lesson: int | None = None
