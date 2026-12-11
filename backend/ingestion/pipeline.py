from collections import Counter
from dataclasses import dataclass, field

from app.domain.chunk import Chunk
from app.domain.errors import ContentFetchError
from app.domain.lesson import UnitSpec
from app.ports.content_source import ContentSource
from ingestion.chunker import chunk_lesson

# Fail the run if more than this share of lessons was skipped or parsed to nothing (D29).
MAX_BAD_LESSON_SHARE = 0.20


@dataclass
class IngestionReport:
    listed: int = 0
    from_network: int = 0
    from_cache: int = 0
    skipped: list[str] = field(default_factory=list)
    excluded: list[str] = field(default_factory=list)
    no_sections: list[str] = field(default_factory=list)
    chunks_by_kind: Counter[str] = field(default_factory=Counter)
    longest_chunk: tuple[str, int] = ("", 0)

    @property
    def failed(self) -> bool:
        if self.listed == 0:
            return True
        bad_lessons = len(self.skipped) + len(self.no_sections)
        return bad_lessons / self.listed > MAX_BAD_LESSON_SHARE


def ingest(source: ContentSource, units: list[UnitSpec]) -> tuple[list[Chunk], IngestionReport]:
    """Flow A, steps 1 to 3: list the lessons, fetch and parse each, chunk by section.

    A lesson that cannot be downloaded is skipped and reported. ContentFetchError from
    listing a unit's lessons is not caught: without the list there is nothing to load.
    """
    report = IngestionReport()
    chunks: list[Chunk] = []
    for unit in units:
        listing = source.list_lessons(unit)
        report.listed += len(listing.lessons)
        report.excluded.extend(listing.excluded)
        for ref in listing.lessons:
            label = f"Grade {ref.grade} Unit {ref.unit} Lesson {ref.number}"
            try:
                lesson = source.fetch_lesson(ref)
            except ContentFetchError as error:
                report.skipped.append(f"{label}: {error}")
                continue
            if lesson.from_cache:
                report.from_cache += 1
            else:
                report.from_network += 1
            if not lesson.sections:
                report.no_sections.append(label)
                continue
            lesson_chunks = chunk_lesson(lesson)
            chunks.extend(lesson_chunks)
            for section, chunk in zip(lesson.sections, lesson_chunks, strict=True):
                report.chunks_by_kind[section.kind] += 1
                if len(chunk.text) > report.longest_chunk[1]:
                    report.longest_chunk = (chunk.id, len(chunk.text))
    return chunks, report


def format_report(report: IngestionReport, output_path: str) -> str:
    lines = [
        "Ingestion report",
        f"  Lessons listed:        {report.listed}",
        f"  Fetched from network:  {report.from_network}",
        f"  Served from cache:     {report.from_cache}",
        f"  Skipped (download failed): {len(report.skipped)}",
        f"  Flagged (no sections): {len(report.no_sections)}",
        f"  Excluded assessments:  {len(report.excluded)}",
        f"  Chunks:                {sum(report.chunks_by_kind.values())}",
    ]
    for kind, count in sorted(report.chunks_by_kind.items()):
        lines.append(f"    {kind}: {count}")
    longest_id, longest_chars = report.longest_chunk
    lines.append(f"  Longest chunk:         {longest_id} ({longest_chars} characters)")
    lines.extend(f"  SKIPPED  {problem}" for problem in report.skipped)
    lines.extend(f"  FLAGGED  {label} parsed to no sections" for label in report.no_sections)
    lines.extend(f"  EXCLUDED {title}" for title in report.excluded)
    if report.failed:
        lines.append("RESULT: FAILED, chunks were not written")
    else:
        lines.append(f"RESULT: OK, chunks written to {output_path}")
    return "\n".join(lines)
