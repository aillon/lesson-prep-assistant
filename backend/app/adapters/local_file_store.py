import json
import re
from dataclasses import asdict
from pathlib import Path

from app.domain.chunk import Chunk
from app.domain.errors import IndexMissingError
from app.domain.search_index import SearchIndex

INDEX_FILE = re.compile(r"index-v(\d+)\.json")


class LocalFileStore:
    """Versioned indexes as index-v{N}.json plus current.json pointing at the live one (D15).

    Files are written to a temporary name and renamed, so a crash never leaves a half file
    (Java: Files.move with ATOMIC_MOVE). Implements the IndexStore port.
    """

    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def save(self, chunks: list[Chunk], tokens: list[list[str]]) -> int:
        version = self._latest_version() + 1
        document = {"version": version, "chunks": [asdict(c) for c in chunks], "tokens": tokens}
        self._write_atomically(self._index_path(version), document)
        return version

    def load(self, version: int) -> SearchIndex:
        try:
            document = json.loads(self._index_path(version).read_text(encoding="utf-8"))
            chunks = [Chunk(**fields) for fields in document["chunks"]]
            index = SearchIndex(document["version"], chunks, document["tokens"])
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise IndexMissingError(f"Index version {version} is missing or corrupt") from error
        if index.version != version or len(index.tokens) != len(index.chunks):
            raise IndexMissingError(f"Index version {version} is inconsistent")
        return index

    def set_current(self, version: int) -> None:
        if not self._index_path(version).exists():
            raise IndexMissingError(f"Cannot publish version {version}: no such index")
        self._write_atomically(self._directory / "current.json", {"version": version})

    def load_current(self) -> SearchIndex:
        try:
            pointer = json.loads((self._directory / "current.json").read_text(encoding="utf-8"))
            version = int(pointer["version"])
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise IndexMissingError("No current index is published") from error
        return self.load(version)

    def _index_path(self, version: int) -> Path:
        return self._directory / f"index-v{version}.json"

    def _latest_version(self) -> int:
        if not self._directory.exists():
            return 0
        versions = [
            int(m.group(1))
            for p in self._directory.iterdir()
            if (m := INDEX_FILE.fullmatch(p.name))
        ]
        return max(versions, default=0)

    def _write_atomically(self, path: Path, document: dict) -> None:
        self._directory.mkdir(parents=True, exist_ok=True)
        temporary_path = path.with_suffix(".tmp")
        temporary_path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
        temporary_path.replace(path)
