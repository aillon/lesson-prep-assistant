import json
from pathlib import Path

import pytest

from app.domain.chunk import Chunk
from app.domain.lesson import UnitSpec
from ingestion.run import write_chunks
from ingestion.units import load_units

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_the_real_units_file_lists_grade_6_unit_2():
    config = load_units(REPO_ROOT / "content" / "units.yaml")

    assert config.base_url == "https://access.openupresources.org/curricula/our6-8math/en"
    assert config.units == [UnitSpec(grade=6, unit=2)]


def test_units_file_without_units_is_rejected(tmp_path):
    path = tmp_path / "units.yaml"
    path.write_text("base_url: https://example.com\nunits: []\n")

    with pytest.raises(ValueError, match="no units"):
        load_units(path)


def test_units_file_missing_a_field_gets_a_helpful_message(tmp_path):
    path = tmp_path / "units.yaml"
    path.write_text("base_url: https://example.com\nunits:\n  - grade: 6\n")

    with pytest.raises(ValueError, match="grade and unit"):
        load_units(path)


def test_chunks_json_has_every_field_a_citation_needs(tmp_path):
    chunk = Chunk(
        "g6-u2-l1-glossary",
        6,
        2,
        1,
        "Title",
        "Glossary terms",
        "https://x/y",
        "ratio: ...",
    )
    output = tmp_path / "chunks" / "chunks.json"

    write_chunks([chunk], output)

    [written] = json.loads(output.read_text(encoding="utf-8"))
    assert set(written) == {
        "id",
        "grade",
        "unit",
        "lesson",
        "lesson_title",
        "section",
        "url",
        "text",
    }
    assert written["id"] == "g6-u2-l1-glossary"
    assert list(output.parent.iterdir()) == [output]  # no temporary file left behind
