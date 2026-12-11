from app.adapters.open_up_parser import parse_lesson
from app.domain.lesson import LessonRef, ParsedLesson, Section
from ingestion.chunker import chunk_lesson
from tests.helpers import BASE_URL, read_fixture

LESSON_1_URL = f"{BASE_URL}/grade-6/unit-2/lesson-1/index.html"
LESSON_1 = LessonRef(6, 2, 1, "Introducing Ratios and Ratio Language", LESSON_1_URL)


def lesson_1_chunks():
    lesson = ParsedLesson(LESSON_1, parse_lesson(read_fixture("lesson-1.html")), from_cache=True)
    return chunk_lesson(lesson)


def test_one_chunk_per_section_with_citation_metadata():
    chunks = {chunk.id: chunk for chunk in lesson_1_chunks()}

    chunk = chunks["g6-u2-l1-activity-1.2"]
    assert (chunk.grade, chunk.unit, chunk.lesson) == (6, 2, 1)
    assert chunk.lesson_title == "Introducing Ratios and Ratio Language"
    assert chunk.section == "Activity 1.2: The Teacher’s Collection"
    assert chunk.url == LESSON_1_URL
    assert chunk.text.startswith("1. Think of a way to sort")


def test_ids_follow_the_documented_pattern():
    ids = [chunk.id for chunk in lesson_1_chunks()]

    assert ids == [
        "g6-u2-l1-learning-targets",
        "g6-u2-l1-activity-1.1",
        "g6-u2-l1-activity-1.2",
        "g6-u2-l1-activity-1.3",
        "g6-u2-l1-ready-for-more-1.3",
        "g6-u2-l1-lesson-summary",
        "g6-u2-l1-glossary",
        "g6-u2-l1-practice-problems",
    ]


def test_ids_are_the_same_on_every_run():
    assert lesson_1_chunks() == lesson_1_chunks()


def test_a_repeated_slug_gets_a_number_so_ids_stay_unique():
    sections = [
        Section("activity", "Activity 3.2: A", "activity-3.2", "first"),
        Section("activity", "Activity 3.2: B", "activity-3.2", "second"),
    ]
    lesson = ParsedLesson(LessonRef(6, 2, 3, "Recipes", "u"), sections, from_cache=False)

    ids = [chunk.id for chunk in chunk_lesson(lesson)]

    assert ids == ["g6-u2-l3-activity-3.2", "g6-u2-l3-activity-3.2-2"]
