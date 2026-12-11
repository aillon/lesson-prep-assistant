from collections.abc import Callable
from pathlib import Path

import httpx

from app.adapters.open_up_source import OpenUpSource, RateLimiter
from app.domain.chunk import Chunk

FIXTURES_DIR = Path(__file__).parent / "fixtures"
BASE_URL = "https://access.openupresources.org/curricula/our6-8math/en"
UNIT_INDEX_URL = f"{BASE_URL}/grade-6/unit-2/index.html"


def read_fixture(name: str) -> str:
    return (FIXTURES_DIR / name).read_text(encoding="utf-8")


class FakeClock:
    """A clock that only moves when someone sleeps, so rate limiting is tested without waiting."""

    def __init__(self) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


class Harness:
    """An OpenUpSource wired to a fake web server. Records every request it receives."""

    def __init__(self, tmp_path: Path, respond: Callable[[httpx.Request], httpx.Response]) -> None:
        self.requests: list[httpx.Request] = []
        self.clock = FakeClock()

        def handler(request: httpx.Request) -> httpx.Response:
            self.requests.append(request)
            return respond(request)

        self.cache_dir = tmp_path / "raw"
        self.client = httpx.Client(transport=httpx.MockTransport(handler))
        self.source = OpenUpSource(
            BASE_URL,
            self.cache_dir,
            self.client,
            RateLimiter(1.0, clock=self.clock, sleep=self.clock.sleep),
        )

    @property
    def requested_urls(self) -> list[str]:
        return [str(request.url) for request in self.requests]


def html_response(html: str) -> httpx.Response:
    return httpx.Response(200, text=html)


def make_chunk(
    chunk_id: str = "c1",
    *,
    grade: int = 6,
    unit: int = 2,
    lesson: int = 1,
    section: str = "Lesson summary",
    text: str = "text",
) -> Chunk:
    return Chunk(chunk_id, grade, unit, lesson, "A title", section, "https://example.org", text)
