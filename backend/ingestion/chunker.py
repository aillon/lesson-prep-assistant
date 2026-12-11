from app.domain.chunk import Chunk
from app.domain.lesson import ParsedLesson


def chunk_lesson(lesson: ParsedLesson) -> list[Chunk]:
    """One chunk per curriculum section (D6), with a stable id like g6-u2-l3-activity-3.2."""
    ref = lesson.ref
    slugs_used: dict[str, int] = {}
    chunks = []
    for section in lesson.sections:
        count = slugs_used.get(section.slug, 0) + 1
        slugs_used[section.slug] = count
        slug = section.slug if count == 1 else f"{section.slug}-{count}"
        chunks.append(
            Chunk(
                id=f"g{ref.grade}-u{ref.unit}-l{ref.number}-{slug}",
                grade=ref.grade,
                unit=ref.unit,
                lesson=ref.number,
                lesson_title=ref.title,
                section=section.name,
                url=ref.url,
                text=section.text,
            )
        )
    return chunks
