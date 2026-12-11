import httpx

from app.domain.errors import ContentFetchError
from app.domain.lesson import LessonListing, LessonRef, ParsedLesson, Section, UnitSpec
from ingestion.pipeline import IngestionReport, format_report, ingest
from tests.helpers import BASE_URL, Harness, html_response, read_fixture

UNIT = UnitSpec(grade=6, unit=2)


class FakeSource:
    """A ContentSource with canned lessons. A lesson mapped to None fails to download."""

    def __init__(
        self,
        lessons: dict[int, list[Section] | None],
        from_cache: bool = False,
        excluded=(),
    ):
        self._lessons = lessons
        self._from_cache = from_cache
        self._excluded = list(excluded)

    def list_lessons(self, unit: UnitSpec) -> LessonListing:
        refs = [
            LessonRef(unit.grade, unit.unit, n, f"Title {n}", f"url-{n}") for n in self._lessons
        ]
        return LessonListing(refs, self._excluded)

    def fetch_lesson(self, lesson: LessonRef) -> ParsedLesson:
        sections = self._lessons[lesson.number]
        if sections is None:
            raise ContentFetchError(f"{lesson.url}: HTTP 500")
        return ParsedLesson(lesson, sections, self._from_cache)


def sections(*kinds: str) -> list[Section]:
    return [Section(kind, kind, kind, f"text of {kind}") for kind in kinds]


def test_every_section_of_every_lesson_becomes_a_chunk():
    source = FakeSource({1: sections("activity", "glossary"), 2: sections("activity")})

    chunks, report = ingest(source, [UNIT])

    assert [chunk.id for chunk in chunks] == [
        "g6-u2-l1-activity",
        "g6-u2-l1-glossary",
        "g6-u2-l2-activity",
    ]
    assert report.listed == 2
    assert report.chunks_by_kind == {"activity": 2, "glossary": 1}
    assert not report.failed


def test_a_lesson_that_cannot_be_downloaded_is_skipped_and_reported():
    source = FakeSource({1: sections("activity"), 2: None, 3: sections("activity")})

    chunks, report = ingest(source, [UNIT])

    assert len(chunks) == 2
    assert report.skipped == ["Grade 6 Unit 2 Lesson 2: url-2: HTTP 500"]


def test_a_lesson_with_no_sections_is_flagged_and_adds_no_chunks():
    source = FakeSource({1: sections("activity"), 2: []})

    chunks, report = ingest(source, [UNIT])

    assert len(chunks) == 1
    assert report.no_sections == ["Grade 6 Unit 2 Lesson 2"]


def test_excluded_assessments_are_reported():
    source = FakeSource({1: sections("activity")}, excluded=["Mid-Unit Assessment"])

    _, report = ingest(source, [UNIT])

    assert report.excluded == ["Mid-Unit Assessment"]


def test_report_separates_network_from_cache():
    _, from_network = ingest(FakeSource({1: sections("activity")}, from_cache=False), [UNIT])
    _, from_cache = ingest(FakeSource({1: sections("activity")}, from_cache=True), [UNIT])

    assert (from_network.from_network, from_network.from_cache) == (1, 0)
    assert (from_cache.from_network, from_cache.from_cache) == (0, 1)


def test_report_names_the_longest_chunk():
    source = FakeSource(
        {
            1: [
                Section("activity", "A", "a", "short"),
                Section("glossary", "G", "g", "x" * 50),
            ]
        }
    )

    _, report = ingest(source, [UNIT])

    assert report.longest_chunk == ("g6-u2-l1-g", 50)


def test_run_fails_when_more_than_20_percent_of_lessons_are_bad():
    def run_with(bad: int) -> bool:
        lessons: dict[int, list[Section] | None] = {n: sections("activity") for n in range(1, 18)}
        for n in range(1, bad + 1):
            lessons[n] = None
        return ingest(FakeSource(lessons), [UNIT])[1].failed

    assert run_with(bad=3) is False  # 3 of 17 is 17.6%
    assert run_with(bad=4) is True  # 4 of 17 is 23.5%


def test_run_fails_when_no_lessons_are_found():
    assert IngestionReport().failed


def test_report_text_lists_problems_and_the_result():
    source = FakeSource({1: sections("activity"), 2: None}, excluded=["Mid-Unit Assessment"])
    _, report = ingest(source, [UNIT])

    text = format_report(report, "out.json")

    assert "SKIPPED  Grade 6 Unit 2 Lesson 2" in text
    assert "EXCLUDED Mid-Unit Assessment" in text
    assert "RESULT: FAILED" in text  # 1 of 2 lessons skipped
    assert "chunks written" not in text


def test_full_pipeline_through_the_real_adapter_and_then_again_from_cache(tmp_path):
    def serve(request: httpx.Request) -> httpx.Response:
        if str(request.url).endswith("/unit-2/index.html"):
            return html_response(read_fixture("unit-2-index.html"))
        return html_response(read_fixture("lesson-1.html"))  # every lesson page looks like lesson 1

    harness = Harness(tmp_path, serve)

    chunks, report = ingest(harness.source, [UNIT])

    assert report.listed == 17
    assert (report.from_network, report.from_cache) == (17, 0)
    assert len(chunks) == 17 * 8
    assert len({chunk.id for chunk in chunks}) == len(chunks)
    assert "g6-u2-l17-practice-problems" in {chunk.id for chunk in chunks}
    assert chunks[0].url == f"{BASE_URL}/grade-6/unit-2/lesson-1/index.html"
    requests_before = len(harness.requests)

    again_chunks, again_report = ingest(harness.source, [UNIT])

    assert again_chunks == chunks
    assert (again_report.from_network, again_report.from_cache) == (0, 17)
    assert len(harness.requests) == requests_before
