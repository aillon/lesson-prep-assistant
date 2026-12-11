from dataclasses import dataclass


@dataclass(frozen=True)
class UnitSpec:
    """One unit to load, as listed in content/units.yaml."""

    grade: int
    unit: int


@dataclass(frozen=True)
class LessonRef:
    """Where to find one lesson, before it is downloaded."""

    grade: int
    unit: int
    number: int
    title: str
    url: str


@dataclass(frozen=True)
class LessonListing:
    """The lessons of a unit that we may load, plus the titles we refused to load."""

    lessons: list[LessonRef]
    excluded: list[str]


@dataclass(frozen=True)
class Section:
    """One curriculum section of a lesson, as clean text.

    kind is the section type (activity, lesson-summary, ...), name is what a teacher
    sees in a citation, and slug is the stable part of the chunk id.
    """

    kind: str
    name: str
    slug: str
    text: str


@dataclass(frozen=True)
class ParsedLesson:
    ref: LessonRef
    sections: list[Section]
    from_cache: bool
