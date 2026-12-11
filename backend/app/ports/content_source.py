from typing import Protocol

from app.domain.lesson import LessonListing, LessonRef, ParsedLesson, UnitSpec


class ContentSource(Protocol):
    """Fetches and parses curriculum content from one origin.

    Both methods raise ContentFetchError when a page cannot be downloaded.
    """

    def list_lessons(self, unit: UnitSpec) -> LessonListing: ...

    def fetch_lesson(self, lesson: LessonRef) -> ParsedLesson: ...
