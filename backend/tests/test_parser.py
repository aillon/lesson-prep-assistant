import pytest

from app.adapters.open_up_parser import (
    is_excluded_assessment,
    parse_lesson,
    parse_unit_index,
)
from tests.helpers import UNIT_INDEX_URL, read_fixture

LESSON_FIXTURES = ["lesson-1.html", "lesson-5.html", "lesson-17.html", "lesson-3.html"]


def sections_by_slug(fixture: str) -> dict:
    return {section.slug: section for section in parse_lesson(read_fixture(fixture))}


def test_unit_index_lists_all_17_lessons():
    tiles = parse_unit_index(read_fixture("unit-2-index.html"), UNIT_INDEX_URL)

    assert [tile.label for tile in tiles] == [f"Lesson {n}" for n in range(1, 18)]
    assert tiles[0].title == "Introducing Ratios and Ratio Language"
    assert (
        tiles[0].url
        == "https://access.openupresources.org/curricula/our6-8math/en/grade-6/unit-2/lesson-1/index.html"
    )


def test_lesson_1_has_every_section_in_order():
    slugs = list(sections_by_slug("lesson-1.html"))

    assert slugs == [
        "learning-targets",
        "activity-1.1",
        "activity-1.2",
        "activity-1.3",
        "ready-for-more-1.3",
        "lesson-summary",
        "glossary",
        "practice-problems",
    ]


def test_ready_for_more_follows_its_own_activity():
    slugs = list(sections_by_slug("lesson-5.html"))

    assert slugs.index("ready-for-more-5.2") == slugs.index("activity-5.2") + 1


def test_lesson_without_summary_glossary_or_practice_still_parses():
    slugs = list(sections_by_slug("lesson-17.html"))

    assert slugs == [
        "learning-targets",
        "activity-17.1",
        "activity-17.2",
        "activity-17.3",
    ]


def test_learning_targets_include_the_goal_sentence_and_the_targets():
    section = sections_by_slug("lesson-1.html")["learning-targets"]

    assert section.name == "Learning targets"
    assert "Let’s describe two quantities at the same time." in section.text
    assert "- I can write or say a sentence that describes a ratio." in section.text


def test_activity_name_has_number_and_title():
    section = sections_by_slug("lesson-1.html")["activity-1.2"]

    assert section.name == "Activity 1.2: The Teacher’s Collection"
    assert section.kind == "activity"


def test_activity_text_keeps_numbered_steps_and_table_rows():
    text = sections_by_slug("lesson-1.html")["activity-1.2"].text

    assert "1. Think of a way to sort your teacher’s collection" in text
    assert "2. Write at least two sentences" in text
    assert "category name" in text


def test_nested_list_items_are_lettered_and_indented_under_their_step():
    text = sections_by_slug("lesson-3.html")["activity-3.2"].text

    assert text.splitlines()[-5:] == [
        "1. How would the taste of Mixture A compare to the taste of Mixture B?",
        "2. Use the diagrams to complete each statement:",
        "   a. Mixture B uses ______ cups of water and ______ teaspoons of drink mix. "
        "The ratio of cups of water to teaspoons of drink mix in Mixture B is ________.",
        "   b. Mixture C uses ______ cups of water and ______ teaspoons of drink mix. "
        "The ratio of cups of water to teaspoons of drink mix in Mixture C is ________.",
        "3. How would the taste of Mixture B compare to the taste of Mixture C?",
    ]


def test_images_become_their_alt_text():
    text = sections_by_slug("lesson-1.html")["activity-1.1"].text

    assert "[Image: Different figures are formed by blocks]" in text


def test_math_becomes_readable_text():
    text = sections_by_slug("lesson-1.html")["lesson-summary"].text

    assert "6:3" in text


def test_glossary_is_term_and_definition():
    text = sections_by_slug("lesson-1.html")["glossary"].text

    assert text.startswith("ratio: A ratio is an association between two or more quantities.")


def test_practice_problems_are_numbered():
    text = sections_by_slug("lesson-1.html")["practice-problems"].text

    assert text.startswith(
        "Problem 1:\nIn a fruit basket there are 9 bananas, 4 apples, and 3 plums."
    )
    assert "Problem 2:" in text


@pytest.mark.parametrize("fixture", LESSON_FIXTURES)
def test_text_has_no_markup_scripts_or_latex_noise(fixture):
    for section in parse_lesson(read_fixture(fixture)):
        for noise in ["<", "dataLayer", "MathJax", "\\boldcdot", "\\hspace", "\xa0"]:
            assert noise not in section.text, f"{noise!r} in {section.slug}"


@pytest.mark.parametrize("fixture", LESSON_FIXTURES)
def test_every_section_has_text(fixture):
    for section in parse_lesson(read_fixture(fixture)):
        assert section.text.strip(), section.slug


def test_page_with_no_curriculum_sections_parses_to_nothing():
    assert parse_lesson("<html><body><p>Sign in</p></body></html>") == []


@pytest.mark.parametrize(
    ("title", "url"),
    [
        ("Pre-Unit Assessment", "pre-unit-assessment/index.html"),
        ("Mid-Unit Assessment", "mid-unit-assessment/index.html"),
        ("End-of-Unit Assessment", "end-of-unit-assessment/index.html"),
        ("End of Unit assessment", "x/index.html"),
        ("Unit 2 Practice", "unit-2/end_of_unit_assessment.html"),
        ("Pre Unit Readiness Check", "x/index.html"),
    ],
)
def test_assessments_are_excluded(title, url):
    assert is_excluded_assessment(title, url)


def test_no_real_unit_2_lesson_is_mistaken_for_an_assessment():
    for tile in parse_unit_index(read_fixture("unit-2-index.html"), UNIT_INDEX_URL):
        assert not is_excluded_assessment(f"{tile.label} {tile.title}", tile.url), tile.title
