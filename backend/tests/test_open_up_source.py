import httpx
import pytest

from app.domain.errors import ContentFetchError
from app.domain.lesson import LessonRef, UnitSpec
from tests.helpers import BASE_URL, UNIT_INDEX_URL, Harness, html_response, read_fixture

LESSON_1_URL = f"{BASE_URL}/grade-6/unit-2/lesson-1/index.html"
LESSON_1 = LessonRef(6, 2, 1, "Introducing Ratios and Ratio Language", LESSON_1_URL)


def serve_lesson_1(request: httpx.Request) -> httpx.Response:
    return html_response(read_fixture("lesson-1.html"))


def test_fetch_lesson_parses_the_page(tmp_path):
    harness = Harness(tmp_path, serve_lesson_1)

    lesson = harness.source.fetch_lesson(LESSON_1)

    assert lesson.ref == LESSON_1
    assert lesson.from_cache is False
    assert [section.slug for section in lesson.sections][0] == "learning-targets"


def test_requests_identify_the_project(tmp_path):
    harness = Harness(tmp_path, serve_lesson_1)

    harness.source.fetch_lesson(LESSON_1)

    assert (
        harness.requests[0].headers["User-Agent"]
        == "im-teacher-assistant/0.1 (educational project)"
    )


def test_a_page_is_downloaded_once_and_then_read_from_the_cache(tmp_path):
    harness = Harness(tmp_path, serve_lesson_1)

    first = harness.source.fetch_lesson(LESSON_1)
    second = harness.source.fetch_lesson(LESSON_1)

    assert len(harness.requests) == 1
    assert (first.from_cache, second.from_cache) == (False, True)
    assert second.sections == first.sections
    assert (harness.cache_dir / "grade-6/unit-2/lesson-1/index.html").exists()


def test_requests_are_spaced_one_second_apart(tmp_path):
    harness = Harness(tmp_path, serve_lesson_1)
    other_lessons = [
        LessonRef(6, 2, n, "x", f"{BASE_URL}/grade-6/unit-2/lesson-{n}/index.html") for n in (2, 3)
    ]

    for lesson in [LESSON_1, *other_lessons]:
        harness.source.fetch_lesson(lesson)

    assert harness.clock.sleeps == [1.0, 1.0]  # none before the first request


def test_a_failed_page_is_retried_once(tmp_path):
    responses = [httpx.Response(503), html_response(read_fixture("lesson-1.html"))]
    harness = Harness(tmp_path, lambda request: responses.pop(0))

    lesson = harness.source.fetch_lesson(LESSON_1)

    assert len(harness.requests) == 2
    assert lesson.sections
    assert harness.clock.sleeps == [1.0]  # the retry is rate limited too


def test_a_page_that_fails_twice_is_an_error_and_is_not_cached(tmp_path):
    harness = Harness(tmp_path, lambda request: httpx.Response(500))

    with pytest.raises(ContentFetchError, match="HTTP 500"):
        harness.source.fetch_lesson(LESSON_1)

    assert len(harness.requests) == 2
    assert not harness.cache_dir.exists()


@pytest.mark.parametrize("status", [500, 503, 429])
def test_server_errors_and_rate_limiting_are_retried_once(tmp_path, status):
    responses = [httpx.Response(status), html_response(read_fixture("lesson-1.html"))]
    harness = Harness(tmp_path, lambda request: responses.pop(0))

    assert harness.source.fetch_lesson(LESSON_1).sections
    assert len(harness.requests) == 2


@pytest.mark.parametrize("error", [httpx.ConnectError("no route"), httpx.ReadTimeout("slow")])
def test_connection_errors_and_timeouts_are_retried_once(tmp_path, error):
    outcomes = [error, html_response(read_fixture("lesson-1.html"))]

    def respond(request: httpx.Request) -> httpx.Response:
        outcome = outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    harness = Harness(tmp_path, respond)

    assert harness.source.fetch_lesson(LESSON_1).sections
    assert len(harness.requests) == 2


def test_a_timeout_that_repeats_is_an_error_after_two_attempts(tmp_path):
    def slow(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow")

    harness = Harness(tmp_path, slow)

    with pytest.raises(ContentFetchError, match="ReadTimeout"):
        harness.source.fetch_lesson(LESSON_1)
    assert len(harness.requests) == 2


@pytest.mark.parametrize("status", [404, 403, 400])
def test_other_client_errors_are_not_retried(tmp_path, status):
    harness = Harness(tmp_path, lambda request: httpx.Response(status))

    with pytest.raises(ContentFetchError, match=f"HTTP {status}"):
        harness.source.fetch_lesson(LESSON_1)

    assert len(harness.requests) == 1
    assert harness.clock.sleeps == []


def test_a_redirect_to_the_sign_in_page_is_not_followed_saved_or_retried(tmp_path):
    sign_in = httpx.Response(
        302, headers={"Location": "https://access.openupresources.org/sign_in"}
    )
    harness = Harness(tmp_path, lambda request: sign_in)

    with pytest.raises(ContentFetchError, match="HTTP 302"):
        harness.source.fetch_lesson(LESSON_1)

    assert len(harness.requests) == 1
    assert not harness.cache_dir.exists()
    assert all("sign_in" not in url for url in harness.requested_urls)


def test_urls_outside_the_base_url_are_refused_without_a_request(tmp_path):
    harness = Harness(tmp_path, serve_lesson_1)
    elsewhere = LessonRef(6, 2, 1, "x", "https://example.com/lesson-1/index.html")

    with pytest.raises(ContentFetchError, match="outside"):
        harness.source.fetch_lesson(elsewhere)

    assert harness.requests == []


def test_list_lessons_returns_the_17_lessons(tmp_path):
    harness = Harness(tmp_path, lambda request: html_response(read_fixture("unit-2-index.html")))

    listing = harness.source.list_lessons(UnitSpec(grade=6, unit=2))

    assert harness.requested_urls == [UNIT_INDEX_URL]
    assert [lesson.number for lesson in listing.lessons] == list(range(1, 18))
    assert listing.lessons[2] == LessonRef(
        6, 2, 3, "Recipes", f"{BASE_URL}/grade-6/unit-2/lesson-3/index.html"
    )
    assert listing.excluded == []


def test_list_lessons_leaves_out_assessments(tmp_path):
    href = "mid-unit-assessment/index.html"
    assessment_tile = (
        '<li class="c-nav-tiles__tile">'
        f'<a href="{href}"><span class="c-nav-tiles__hedprefix">Mid-Unit</span></a>'
        f'<a class="c-nav-tiles__lesson-title-students" href="{href}">Assessment</a>'
        "</li>"
    )
    first_lesson_tile = '<li class="c-nav-tiles__tile c-nav-tiles__tile_lesson">'
    html = read_fixture("unit-2-index.html").replace(
        first_lesson_tile, assessment_tile + first_lesson_tile, 1
    )
    harness = Harness(tmp_path, lambda request: html_response(html))

    listing = harness.source.list_lessons(UnitSpec(grade=6, unit=2))

    assert listing.excluded == ["Mid-Unit Assessment"]
    assert len(listing.lessons) == 17
    assert all("assessment" not in lesson.url for lesson in listing.lessons)
    assert harness.requested_urls == [UNIT_INDEX_URL]  # the assessment page is never requested
