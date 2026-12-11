from app.domain.filters import Filters
from app.service.query_parser import parse_query


def test_lesson_number_becomes_filter_and_leaves_the_text():
    parsed = parse_query("What are the learning targets for Lesson 5?")
    assert parsed.filters == Filters(lesson=5)
    assert "5" not in parsed.search_text and "esson" not in parsed.search_text


def test_activity_sets_lesson_but_stays_in_text():
    parsed = parse_query("What happens in activity 4.2?")
    assert parsed.filters == Filters(lesson=4)
    assert "activity 4.2" in parsed.search_text


def test_no_lesson_means_no_filter():
    parsed = parse_query("Which lessons cover equivalent ratios?")
    assert parsed.filters == Filters()
    assert parsed.search_text == "Which lessons cover equivalent ratios?"


def test_two_different_lessons_set_no_filter():
    parsed = parse_query("Compare lesson 3 and lesson 4")
    assert parsed.filters == Filters()
    assert parsed.search_text == "Compare lesson 3 and lesson 4"


def test_same_lesson_twice_is_still_one_filter():
    assert parse_query("lesson 3 targets, lesson 3 summary").filters == Filters(lesson=3)


def test_first_activity_means_activity_n_1():
    parsed = parse_query("What do students do in the first activity of Lesson 2?")
    assert parsed.filters == Filters(lesson=2)
    assert "activity 2.1" in parsed.search_text
    assert "first" not in parsed.search_text


def test_warm_up_spellings_mean_activity_n_1():
    for phrase in ("warm-up", "warm up", "warmup", "Warm-Up"):
        parsed = parse_query(f"What is the {phrase} in lesson 7?")
        assert "activity 7.1" in parsed.search_text, phrase


def test_warm_up_without_a_lesson_is_left_alone():
    parsed = parse_query("What is a warm-up?")
    assert parsed.filters == Filters()
    assert parsed.search_text == "What is a warm-up?"
