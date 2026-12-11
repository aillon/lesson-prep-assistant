import re
from dataclasses import dataclass

from app.domain.filters import Filters

LESSON_PATTERN = re.compile(r"\blesson\s+(\d+)\b", re.IGNORECASE)
ACTIVITY_PATTERN = re.compile(r"\bactivity\s+(\d+)\.\d+\b", re.IGNORECASE)
# In IM the first activity of a lesson is always the warm-up, numbered N.1.
FIRST_ACTIVITY_PATTERN = re.compile(r"\b(?:warm[\s-]?ups?|first\s+activity)\b", re.IGNORECASE)


@dataclass(frozen=True)
class ParsedQuery:
    search_text: str
    filters: Filters


def parse_query(question: str) -> ParsedQuery:
    """Turns "lesson N" into a lesson filter and removes it from the search text.

    "activity N.M" also sets lesson N but stays in the text, so the "Activity N.M" section
    scores higher. "warm-up" and "first activity" mean "activity N.1" once the lesson is known.
    Two different lessons in one question set no filter at all.
    """
    lessons = {int(n) for n in LESSON_PATTERN.findall(question)}
    lessons |= {int(n) for n in ACTIVITY_PATTERN.findall(question)}
    if len(lessons) != 1:
        return ParsedQuery(question, Filters())
    lesson = lessons.pop()
    search_text = LESSON_PATTERN.sub(" ", question)
    search_text = FIRST_ACTIVITY_PATTERN.sub(f"activity {lesson}.1", search_text)
    return ParsedQuery(" ".join(search_text.split()), Filters(lesson=lesson))
