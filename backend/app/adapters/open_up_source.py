"""ContentSource for the public student pages of Open Up Resources 6-8 Math (D24, D25).

Fetching is polite: one request per second, a User-Agent that names the project, and every
downloaded page is kept in a local folder so later runs make no requests.
"""

import re
import time
from collections.abc import Callable
from pathlib import Path

import httpx

from app.adapters.open_up_parser import (
    is_excluded_assessment,
    parse_lesson,
    parse_unit_index,
)
from app.domain.errors import ContentFetchError, RetryableFetchError
from app.domain.lesson import LessonListing, LessonRef, ParsedLesson, UnitSpec

USER_AGENT = "im-teacher-assistant/0.1 (educational project)"
REQUEST_TIMEOUT_S = 20.0
_LESSON_NUMBER = re.compile(r"Lesson\s+(\d+)", re.IGNORECASE)


class RateLimiter:
    """Makes sure at least min_interval_s passes between requests.

    The clock and sleep functions are parameters so tests can run without waiting.
    """

    def __init__(
        self,
        min_interval_s: float = 1.0,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._min_interval_s = min_interval_s
        self._clock = clock
        self._sleep = sleep
        self._last_request_at: float | None = None

    def wait(self) -> None:
        if self._last_request_at is not None:
            remaining = self._min_interval_s - (self._clock() - self._last_request_at)
            if remaining > 0:
                self._sleep(remaining)
        self._last_request_at = self._clock()


class OpenUpSource:
    def __init__(
        self,
        base_url: str,
        cache_dir: Path,
        client: httpx.Client,
        rate_limiter: RateLimiter,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._cache_dir = cache_dir
        self._client = client
        self._rate_limiter = rate_limiter

    def list_lessons(self, unit: UnitSpec) -> LessonListing:
        index_url = f"{self._base_url}/grade-{unit.grade}/unit-{unit.unit}/index.html"
        html, _ = self._get_page(index_url)
        lessons: list[LessonRef] = []
        excluded: list[str] = []
        for tile in parse_unit_index(html, index_url):
            title = f"{tile.label} {tile.title}".strip()
            if is_excluded_assessment(title, tile.url):
                excluded.append(title)
                continue
            number = _LESSON_NUMBER.search(tile.label)
            if number is None:
                continue  # a tile that is not a lesson
            lessons.append(
                LessonRef(unit.grade, unit.unit, int(number.group(1)), tile.title, tile.url)
            )
        return LessonListing(lessons, excluded)

    def fetch_lesson(self, lesson: LessonRef) -> ParsedLesson:
        html, from_cache = self._get_page(lesson.url)
        return ParsedLesson(lesson, parse_lesson(html), from_cache)

    def _get_page(self, url: str) -> tuple[str, bool]:
        """Returns the page HTML and whether it came from the local cache."""
        cache_path = self._cache_path(url)
        if cache_path.exists():
            return cache_path.read_text(encoding="utf-8"), True
        html = self._download_with_one_retry(url)
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(html, encoding="utf-8")
        return html, False

    def _cache_path(self, url: str) -> Path:
        prefix = f"{self._base_url}/"
        if not url.startswith(prefix):
            raise ContentFetchError(f"Refusing to fetch {url}: it is outside {self._base_url}")
        return self._cache_dir / url.removeprefix(prefix)

    def _download_with_one_retry(self, url: str) -> str:
        try:
            return self._download(url)
        except RetryableFetchError:
            return self._download(url)

    def _download(self, url: str) -> str:
        self._rate_limiter.wait()
        try:
            # Redirects are not followed: pages behind the login redirect to a sign-in page,
            # and we must never save that page as if it were lesson content.
            response = self._client.get(
                url,
                headers={"User-Agent": USER_AGENT},
                timeout=REQUEST_TIMEOUT_S,
                follow_redirects=False,
            )
        except httpx.HTTPError as error:
            # Timeouts and connection errors are all httpx.HTTPError subclasses.
            raise RetryableFetchError(f"{url}: {type(error).__name__}") from error
        status = response.status_code
        if status >= 500 or status == 429:
            raise RetryableFetchError(f"{url}: HTTP {status}")
        if status != 200:
            raise ContentFetchError(
                f"{url}: HTTP {status}"
            )  # 404, 403, 302...: retrying won't help
        return response.text
