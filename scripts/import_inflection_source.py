#!/usr/bin/env python3
"""Manual, checksum-verified import of pinned offline inflection sources."""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.services.inflection_sources import SOURCES, import_source


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=sorted(SOURCES))
    parser.add_argument("--index", required=True, type=Path)
    parser.add_argument(
        "--sha256", required=True, help="Expected hash from a trusted source"
    )
    parser.add_argument(
        "--file", type=Path, help="Existing complete artifact; otherwise download"
    )
    args = parser.parse_args()
    if args.file:
        count = import_source(args.index, args.source, args.file, sha256=args.sha256)
    else:
        with tempfile.TemporaryDirectory(prefix="vocabulario-inflection-") as temporary:
            artifact = Path(temporary) / "source"
            request = Request(
                SOURCES[args.source].url, headers={"User-Agent": "Vocabulario/1.0"}
            )
            with (
                urlopen(request, timeout=60) as response,
                artifact.open("wb") as output,
            ):
                for chunk in iter(lambda: response.read(1024 * 1024), b""):
                    output.write(chunk)
            count = import_source(args.index, args.source, artifact, sha256=args.sha256)
    print(f"Imported {args.source}: {count} rows into {args.index}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
