"""Command-line entry point: uv run python -m ingestion.run --units ../content/units.yaml"""

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

import httpx

from app.adapters.local_file_store import LocalFileStore
from app.adapters.open_up_source import OpenUpSource, RateLimiter
from app.domain.chunk import Chunk
from app.domain.errors import ContentFetchError
from ingestion.index_builder import IndexValidationError, build_and_publish
from ingestion.pipeline import format_report, ingest
from ingestion.units import load_units


def write_chunks(chunks: list[Chunk], output_path: Path) -> None:
    """Writes to a temporary file first, so a crash never leaves a half-written chunks file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = output_path.with_suffix(".tmp")
    temporary_path.write_text(
        json.dumps([asdict(chunk) for chunk in chunks], indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    temporary_path.replace(output_path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Load curriculum pages and write chunks to JSON.")
    parser.add_argument("--units", type=Path, required=True, help="path to content/units.yaml")
    parser.add_argument(
        "--raw-dir", type=Path, default=Path("../data/raw"), help="cache of raw pages"
    )
    parser.add_argument("--output", type=Path, default=Path("../data/chunks/chunks.json"))
    parser.add_argument("--index-dir", type=Path, default=Path("../data/index"))
    args = parser.parse_args(argv)

    config = load_units(args.units)
    with httpx.Client() as client:
        source = OpenUpSource(config.base_url, args.raw_dir, client, RateLimiter())
        try:
            chunks, report = ingest(source, config.units)
        except ContentFetchError as error:
            print(f"Could not list the lessons of a unit: {error}", file=sys.stderr)
            return 1

    print(format_report(report, str(args.output)))
    if report.failed:
        return 1
    write_chunks(chunks, args.output)
    try:
        version = build_and_publish(chunks, LocalFileStore(args.index_dir))
    except IndexValidationError as error:
        print(f"Index not published, the previous index stays live: {error}", file=sys.stderr)
        return 1
    print(f"Published search index version {version} in {args.index_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
