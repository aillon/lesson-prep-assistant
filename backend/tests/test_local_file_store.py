import json
from pathlib import Path

import pytest

from app.adapters.local_file_store import LocalFileStore
from app.domain.errors import IndexMissingError
from tests.helpers import make_chunk


def test_save_assigns_increasing_versions_and_current_follows_the_pointer(tmp_path: Path):
    store = LocalFileStore(tmp_path)
    first = store.save([make_chunk("a")], [["a"]])
    second = store.save([make_chunk("b")], [["b"]])
    assert (first, second) == (1, 2)
    store.set_current(first)
    assert store.load_current().chunks[0].id == "a"
    store.set_current(second)
    assert store.load_current().chunks[0].id == "b"


def test_saving_does_not_publish(tmp_path: Path):
    store = LocalFileStore(tmp_path)
    store.save([make_chunk("a")], [["a"]])
    with pytest.raises(IndexMissingError):
        store.load_current()


def test_missing_directory_is_index_missing(tmp_path: Path):
    with pytest.raises(IndexMissingError):
        LocalFileStore(tmp_path / "nope").load_current()


def test_cannot_publish_a_version_that_does_not_exist(tmp_path: Path):
    with pytest.raises(IndexMissingError):
        LocalFileStore(tmp_path).set_current(7)


def test_corrupt_index_file_is_index_missing(tmp_path: Path):
    store = LocalFileStore(tmp_path)
    version = store.save([make_chunk("a")], [["a"]])
    store.set_current(version)
    (tmp_path / "index-v1.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(IndexMissingError):
        store.load_current()


def test_token_count_mismatch_is_index_missing(tmp_path: Path):
    store = LocalFileStore(tmp_path)
    version = store.save([make_chunk("a")], [["a"]])
    path = tmp_path / "index-v1.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    document["tokens"] = []
    path.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(IndexMissingError):
        store.load(version)
