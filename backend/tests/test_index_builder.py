from pathlib import Path

import pytest

from app.adapters.local_file_store import LocalFileStore
from ingestion.index_builder import IndexValidationError, build_and_publish
from tests.helpers import make_chunk


def test_publishes_a_new_version(tmp_path: Path):
    store = LocalFileStore(tmp_path)
    version = build_and_publish([make_chunk("a", text="ratios")], store)
    assert version == 1
    assert "ratio" in store.load_current().tokens[0]


def test_includes_title_and_section_in_search_tokens(tmp_path: Path):
    store = LocalFileStore(tmp_path)
    build_and_publish([make_chunk("a", section="Glossary", text="words")], store)
    assert {"titl", "glossari", "word"} <= set(store.load_current().tokens[0])


def test_invalid_index_leaves_the_previous_one_live(tmp_path: Path):
    store = LocalFileStore(tmp_path)
    build_and_publish([make_chunk("good", text="ratios")], store)
    with pytest.raises(IndexValidationError):
        build_and_publish([], store)
    assert store.load_current().chunks[0].id == "good"
