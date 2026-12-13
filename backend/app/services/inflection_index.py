"""E-006/F-004/T-003: reproducible build, verification and readiness of the inflection index."""

from __future__ import annotations

import logging
import os
import sqlite3
import tempfile
from collections.abc import Callable, Iterable
from contextlib import closing
from pathlib import Path
from urllib.request import Request, urlopen

from app.services.inflection_mapping import QUALIFIED_SOURCES
from app.services.inflection_sources import SOURCES, SourceDataError, import_source

logger = logging.getLogger(__name__)

# Full artifacts verified in E-006/F-004/T-002; a changed upstream file must fail the build.
PINNED_SHA256 = {
    "morphynet-eng": "6295cd9a0e72e260298d8d80dc1e512e5d37ea44617dd2df6fbeef02f50bcc3f",
    "morphynet-deu": "a5715136406aa37e2b8aa7e1ad4e5f228bc4d9885fd0abe4f29950c4aa020c86",
    "morphynet-fra": "191f644875cd64cb0de7d5bf020dc1e4fa6fb7d4fb820c9c06bb8a24810b99b8",
    "morphit-ud": "38729f34bcf2897bd91cfa4ed59a46294fd55819a8aa057b594ca7800b958bf7",
    "polimorf": "e9b2633bf384b7a778bdb4d17dd4c8055b1d040da9f5113dae513718854216b2",
    "unimorph-spa": "7a165d4b44eb078d23964f3eee3813f5140c5df0ffab0143c806c562e67f8771",
    "unimorph-spa-seg1": "accad9db6e5f9b8a4691fc3aefc6af06ef30fbfc6a1b8d42950c8a08ce211f6a",
    "unimorph-spa-seg2": "135afd6bfad6c1e2774349cde2eba052a35c5d697e89ae92a526521ede83a057",
    "unimorph-jpn": "6ba4589cd43846c8afab5bdf5f4c498e03e32849f95c3e5c9840be2975d4b888",
    "german-nouns": "7b34ca76bb753fa5d3d2b683ecc987824ae874b375ac999a797074fafba2768e",
}
PINNED_ROWS = {
    "morphynet-eng": 649_591,
    "morphynet-deu": 485_445,
    "morphynet-fra": 453_224,
    "morphit-ud": 479_008,
    "polimorf": 6_281_974,
    "unimorph-spa": 1_196_224,
    "unimorph-spa-seg1": 539_317,
    "unimorph-spa-seg2": 749_983,
    "unimorph-jpn": 12_687,
    "german-nouns": 102_444,
}

Fetch = Callable[[str, Path], None]


def required_sources(languages: Iterable[str] | None = None) -> tuple[str, ...]:
    """Qualified sources for the given L2 codes; all qualified sources when None."""
    codes = QUALIFIED_SOURCES if languages is None else languages
    seen: dict[str, None] = {}
    for code in codes:
        base = "pt" if code in {"pt-br", "pt-pt"} else code
        for source_id in QUALIFIED_SOURCES.get(base, ()):
            seen[source_id] = None
    return tuple(seen)


def download(url: str, target: Path) -> None:
    request = Request(url, headers={"User-Agent": "Vocabulario/1.0"})
    with urlopen(request, timeout=120) as response, target.open("wb") as output:
        for chunk in iter(lambda: response.read(1024 * 1024), b""):
            output.write(chunk)


def build_index(
    target: Path,
    *,
    sources: Iterable[str] | None = None,
    artifacts: Path | None = None,
    fetch: Fetch = download,
    expected_rows: dict[str, int] | None = PINNED_ROWS,
    sha256: dict[str, str] = PINNED_SHA256,
) -> dict[str, int]:
    """Build a fresh index next to `target` and swap it in only after full verification.

    Any failure (download, checksum, parse, disk) leaves the previous index untouched.
    `artifacts` may hold already downloaded files named by source id.
    """
    source_ids = tuple(sources) if sources is not None else required_sources()
    for source_id in source_ids:
        if source_id not in SOURCES or source_id not in sha256:
            raise SourceDataError(f"source has no pinned artifact: {source_id}")
    target.parent.mkdir(parents=True, exist_ok=True)
    building = target.with_name(target.name + ".building")
    building.unlink(missing_ok=True)
    counts: dict[str, int] = {}
    try:
        with tempfile.TemporaryDirectory(prefix="inflection-artifacts-", dir=target.parent) as tmp:
            for source_id in source_ids:
                artifact = artifacts / source_id if artifacts else None
                if artifact is None or not artifact.is_file():
                    artifact = Path(tmp) / source_id
                    fetch(SOURCES[source_id].url, artifact)
                counts[source_id] = import_source(
                    building, source_id, artifact, sha256=sha256[source_id]
                )
                logger.info("inflection index: %s imported (%d rows)", source_id, counts[source_id])
                if artifact.parent == Path(tmp):
                    artifact.unlink()
        problems = verify_index(
            building,
            source_ids,
            sha256=sha256,
            expected_rows=expected_rows,
            deep=True,
        )
        if problems:
            raise SourceDataError("built index failed verification: " + "; ".join(problems))
        os.replace(building, target)
    finally:
        building.unlink(missing_ok=True)
    return counts


def verify_index(
    index: Path,
    source_ids: Iterable[str],
    *,
    sha256: dict[str, str] = PINNED_SHA256,
    expected_rows: dict[str, int] | None = None,
    deep: bool = False,
) -> list[str]:
    """Problems with the index for the given sources; empty list means usable.

    The shallow check reads only the `sources` table and is cheap enough for readiness.
    `deep` adds an integrity check and per-source row counts.
    """
    source_ids = tuple(source_ids)
    if not index.is_file():
        return ["index missing"]
    try:
        with closing(sqlite3.connect(index.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            rows = {
                row[0]: (row[1], row[2])
                for row in db.execute("SELECT id, revision, checksum FROM sources")
            }
            problems = []
            for source_id in source_ids:
                found = rows.get(source_id)
                if found is None:
                    problems.append(f"{source_id}: not imported")
                elif found != (SOURCES[source_id].revision, sha256.get(source_id)):
                    problems.append(f"{source_id}: revision or checksum mismatch")
            if deep and not problems:
                if db.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                    return ["integrity check failed"]
                counts = dict(db.execute("SELECT source, COUNT(*) FROM forms GROUP BY source"))
                for source_id in source_ids:
                    expected = (expected_rows or {}).get(source_id)
                    actual = counts.get(source_id, 0)
                    if not actual or (expected is not None and actual != expected):
                        problems.append(f"{source_id}: {actual} rows, expected {expected or '>0'}")
            return problems
    except sqlite3.Error as exc:
        return [f"index unreadable ({type(exc).__name__})"]


_ready_cache: tuple[tuple, str | None] | None = None


def readiness_problem(languages: frozenset[str], index: Path | None) -> str | None:
    """Category of the index problem for enabled languages, cached until the file changes."""
    global _ready_cache
    if not languages:
        return None
    if index is None:
        return "inflection index not configured"
    try:
        stat = index.stat()
        key: tuple = (str(index), stat.st_mtime_ns, stat.st_size, tuple(sorted(languages)))
    except OSError:
        return "inflection index missing"
    if _ready_cache and _ready_cache[0] == key:
        return _ready_cache[1]
    problems = verify_index(index, required_sources(languages), sha256=PINNED_SHA256)
    problem = None
    if problems:
        unreadable = any(p.startswith(("index ", "integrity")) for p in problems)
        problem = "inflection index unreadable" if unreadable else "inflection source mismatch"
    _ready_cache = (key, problem)
    return problem


def main(argv: list[str] | None = None) -> int:
    import argparse
    import time

    parser = argparse.ArgumentParser(
        description="Build or verify the E-006 inflection index (python -m app.services.inflection_index)."
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("build", "verify"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--index", required=True, type=Path)
        cmd.add_argument(
            "--langs",
            help="comma-separated L2 codes; default: every language with a qualified source",
        )
    sub.choices["build"].add_argument(
        "--artifacts", type=Path, help="directory with files named by source id; otherwise download"
    )
    args = parser.parse_args(argv)
    langs = [c.strip().lower() for c in (args.langs or "").split(",") if c.strip()] or None
    source_ids = required_sources(langs)
    started = time.monotonic()
    if args.command == "build":
        counts = build_index(args.index, sources=source_ids, artifacts=args.artifacts)
        for source_id, count in counts.items():
            print(f"{source_id}: {count} rows")
        print(f"built {args.index} ({args.index.stat().st_size} B) in {time.monotonic() - started:.1f} s")
        return 0
    problems = verify_index(args.index, source_ids, expected_rows=PINNED_ROWS, deep=True)
    for problem in problems:
        print(problem)
    print(
        ("FAILED" if problems else "OK")
        + f": {len(source_ids)} sources in {time.monotonic() - started:.1f} s"
    )
    return 1 if problems else 0


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    raise SystemExit(main())
