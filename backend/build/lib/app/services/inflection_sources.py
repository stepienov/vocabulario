"""Versioned offline inflection data; no card or LLM side effects."""

from __future__ import annotations

import csv
import gzip
import hashlib
import json
import logging
import shutil
import sqlite3
import tempfile
import unicodedata
from collections.abc import Iterator
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, TypedDict

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Source:
    id: str
    language: str
    revision: str
    url: str
    license: str
    format: Literal["unimorph", "unimorph_seg", "german_nouns", "morphynet", "polimorf", "ud"]
    attribution: str = ""
    license_url: str = ""


class SourceEntry(TypedDict):
    id: str
    data: dict[str, str]


class SourceLookup(TypedDict):
    source: str
    revision: str
    sha256: str
    license: str
    url: str
    language: str
    variant: str | None
    lemma: str
    pos: str
    attribution: str
    license_url: str
    entries: list[SourceEntry]


def _unimorph(code: str, language: str, revision: str, license: str) -> Source:
    return Source(
        f"unimorph-{code}",
        language,
        revision,
        f"https://raw.githubusercontent.com/unimorph/{code}/{revision}/{code}",
        license,
        "unimorph",
        (
            "Kosuke Matsuzaki, Masaya Taniguchi, Kentaro Inui, Keisuke Sakaguchi; "
            "J-UniMorph / UniMorph"
            if code == "jpn"
            else "UniMorph; English Wiktionary contributors"
            if code == "spa"
            else "UniMorph; upstream provenance requires clarification"
        ),
        "https://creativecommons.org/licenses/by/4.0/"
        if code == "jpn"
        else "https://creativecommons.org/licenses/by-sa/3.0/",
    )


def _unimorph_spa_segmentations(part: int) -> Source:
    # The main `spa` file omits common lemmas (tener, venir, poner, querer, escribir…)
    # that the same commit ships only in the segmentation files.
    main = _unimorph("spa", "es", "b9655efb0e5ce0f99809badaa7f4e93017ab8430", "CC-BY-SA-3.0")
    return Source(
        f"unimorph-spa-seg{part}",
        main.language,
        main.revision,
        f"{main.url}.segmentations.part{part}",
        main.license,
        "unimorph_seg",
        main.attribution,
        main.license_url,
    )


def _morphynet(code: str, language: str) -> Source:
    revision = "378144f64df58c78db5245af19d16a511ccecf3a"
    return Source(
        f"morphynet-{code}",
        language,
        revision,
        f"https://raw.githubusercontent.com/kbatsuren/MorphyNet/{revision}/"
        f"{code}/{code}.inflectional.v1.tsv",
        "CC-BY-SA-3.0",
        "morphynet",
        "Khuyagbaatar Batsuren, Gabor Bella, Fausto Giunchiglia; "
        "MorphyNet; Wiktionary contributors",
        "https://creativecommons.org/licenses/by-sa/3.0/",
    )


SOURCES = {
    source.id: source
    for source in (
        _unimorph("eng", "en", "66e0e9e8e2dcd196da081a25a48e5c1fe3d8b49b", "CC-BY-SA-3.0"),
        _unimorph("spa", "es", "b9655efb0e5ce0f99809badaa7f4e93017ab8430", "CC-BY-SA-3.0"),
        _unimorph_spa_segmentations(1),
        _unimorph_spa_segmentations(2),
        _unimorph("por", "pt", "fc2778e08e2da476d9d2f27f15f218b1cbb25ad5", "CC-BY-SA-3.0"),
        _unimorph("jpn", "ja", "ef6d7bf780d177d4b0802568cff45a76056396e5", "CC-BY-4.0"),
        Source(
            "german-nouns",
            "de",
            "da71a2bc519b952b28c9b0b80971cff6efb508f6",
            "https://raw.githubusercontent.com/gambolputty/german-nouns/"
            "da71a2bc519b952b28c9b0b80971cff6efb508f6/german_nouns/nouns.csv",
            "CC-BY-SA-4.0",
            "german_nouns",
            "gambolputty / German-nouns; German Wiktionary contributors",
            "https://creativecommons.org/licenses/by-sa/4.0/",
        ),
        _morphynet("eng", "en"),
        _morphynet("deu", "de"),
        _morphynet("fra", "fr"),
        Source(
            "polimorf",
            "pl",
            "0.6.7",
            "https://zil.ipipan.waw.pl/PoliMorf?"
            "action=AttachFile&do=get&target=PoliMorf-0.6.7.tab.gz",
            "BSD-2-Clause",
            "polimorf",
            "PoliMorf / SGJP / Morfologik / CESAR; Marcin Woliński, Marcin Miłkowski, "
            "Maciej Ogrodniczuk, Adam Przepiórkowski, Łukasz Szałkiewicz",
            "https://zil.ipipan.waw.pl/PoliMorf",
        ),
        Source(
            "morphit-ud",
            "it",
            "82b0571d68d3ee2d9cc1845045efcb250064f7a1",
            "https://raw.githubusercontent.com/ellepannitto/morph-it-ud/"
            "82b0571d68d3ee2d9cc1845045efcb250064f7a1/data/it_morphit_ud.tsv",
            "CC-BY-SA-2.0",
            "ud",
            "ellepannitto / morph-it-ud; Morph-it!: Marco Baroni, Eros Zanchetta",
            "https://creativecommons.org/licenses/by-sa/2.0/",
        ),
    )
}
_POS = {
    "V": "verb",
    "V.PTCP": "verb",
    "N": "noun",
    "ADJ": "adj",
    "ADV": "adv",
    "PRO": "pron",
    "PRON": "pron",
    "DET": "det",
    "NUM": "num",
}
_POLIMORF_POS = {
    **dict.fromkeys(("subst", "depr"), "noun"),
    **dict.fromkeys(
        ("fin", "bedzie", "praet", "impt", "imps", "inf", "pcon", "pant", "pact", "ppas", "winien"),
        "verb",
    ),
    "adj": "adj",
    "adv": "adv",
    **dict.fromkeys(("ppron12", "ppron3", "siebie"), "pron"),
    **dict.fromkeys(("num", "numcol"), "num"),
}
_UD_POS = {
    "VERB": "verb",
    "AUX": "verb",
    "NOUN": "noun",
    "ADJ": "adj",
    "ADV": "adv",
    "PRON": "pron",
    "DET": "det",
    "NUM": "num",
}


class SourceDataError(ValueError):
    """An invalid source is never evidence that a word is absent."""


class SourceUnavailableError(RuntimeError):
    """The offline index or requested source is unavailable."""


def normalize_lemma(text: str) -> str:
    if not text.strip():
        raise SourceDataError("empty lemma")
    return unicodedata.normalize("NFC", text.strip())


def _rows(path: Path, source: Source) -> Iterator[tuple[str, str, str, str]]:
    with (
        gzip.open(path, "rt", encoding="utf-8", newline="")
        if source.format == "polimorf"
        else path.open(encoding="utf-8", newline="")
    ) as stream:
        if source.format in {"unimorph", "unimorph_seg", "morphynet"}:
            empty_forms = 0
            unsupported: dict[str, int] = {}
            for number, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                fields = line.rstrip("\r\n").split("\t")
                expected = 3 if source.format == "unimorph" else 4
                if len(fields) != expected or not fields[2].strip():
                    raise SourceDataError(f"{source.id} line {number}: invalid TSV record")
                lemma, form, tags = fields[:3]
                if not form.strip():
                    empty_forms += 1
                    continue
                # PRO after V marks an attached pronoun, not the lemma's POS.
                leading = tags.replace("|", ";").split(";")[0]
                pos = _POS.get(leading)
                if pos is None:
                    if source.format == "morphynet":
                        unsupported[leading] = unsupported.get(leading, 0) + 1
                        continue
                    raise SourceDataError(f"{source.id} line {number}: unknown leading POS")
                yield (
                    normalize_lemma(lemma),
                    pos,
                    str(number),
                    json.dumps({"form": form, "tags": tags}, ensure_ascii=False),
                )
            if empty_forms:
                logger.warning("%s: excluded %d empty source forms", source.id, empty_forms)
            if unsupported:
                logger.warning("%s: excluded unsupported tag rows: %s", source.id, unsupported)
        elif source.format == "german_nouns":
            reader = csv.DictReader(stream)
            required = {"lemma", "pos", "genus", "nominativ plural"}
            if not reader.fieldnames or not required.issubset(reader.fieldnames):
                raise SourceDataError("german-nouns: missing required CSV columns")
            if len(set(reader.fieldnames)) != len(reader.fieldnames):
                raise SourceDataError("german-nouns: duplicate CSV columns")
            for number, row in enumerate(reader, 2):
                if None in row or any(value is None for value in row.values()):
                    raise SourceDataError(f"german-nouns line {number}: malformed CSV")
                # Empty columns are absent data; retain populated columns and row identity.
                yield (
                    normalize_lemma(row["lemma"]),
                    "noun",
                    str(number),
                    json.dumps(
                        {key: value for key, value in row.items() if value}, ensure_ascii=False
                    ),
                )
        else:
            ignored: dict[str, int] = {}
            for number, line in enumerate(stream, 1):
                fields = line.rstrip("\r\n").split("\t")
                if source.format == "ud" and fields == ["FORM", "LEMMA", "UPOS", "FEATS"]:
                    continue
                if len(fields) != 4 or not fields[0].strip() or not fields[1].strip():
                    raise SourceDataError(f"{source.id} line {number}: invalid TSV record")
                form, lemma, tags, qualifier = fields
                if source.format == "polimorf":
                    pos = _POLIMORF_POS.get(tags.split(":")[0])
                    data = {"form": form, "tags": tags, "qualifier": qualifier, "lexeme": lemma}
                    lemma = lemma.split(":")[0]
                else:
                    pos = _UD_POS.get(tags)
                    data = {"form": form, "upos": tags, "features": qualifier}
                if pos is None:
                    ignored[tags.split(":")[0]] = ignored.get(tags.split(":")[0], 0) + 1
                    continue
                yield normalize_lemma(lemma), pos, str(number), json.dumps(data, ensure_ascii=False)
            if ignored:
                logger.warning("%s: excluded non-grid POS records: %s", source.id, ignored)


def import_source(index: Path, source_id: str, artifact: Path, *, sha256: str) -> int:
    """Read a private snapshot so source mutation cannot invalidate verification."""
    if source_id not in SOURCES:
        raise SourceDataError(f"unsupported source: {source_id}")
    if len(sha256) != 64 or any(c not in "0123456789abcdef" for c in sha256.lower()):
        raise SourceDataError("expected SHA-256 must have 64 hexadecimal characters")
    with tempfile.TemporaryDirectory(prefix="vocabulario-source-") as temporary:
        snapshot = Path(temporary) / "artifact"
        shutil.copyfile(artifact, snapshot)
        return _import_snapshot(index, source_id, snapshot, sha256=sha256)


def _import_snapshot(index: Path, source_id: str, artifact: Path, *, sha256: str) -> int:
    """Replace one source atomically; verified artifacts only."""
    source = SOURCES[source_id]
    digest = hashlib.sha256()
    with artifact.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != sha256.lower():
        raise SourceDataError(f"{source_id}: checksum mismatch")
    index.parent.mkdir(parents=True, exist_ok=True)
    try:
        with closing(sqlite3.connect(index, timeout=30)) as db, db:
            db.execute("PRAGMA foreign_keys = ON")
            db.execute("BEGIN IMMEDIATE")
            db.execute(
                "CREATE TABLE IF NOT EXISTS sources "
                "(id TEXT PRIMARY KEY, revision TEXT NOT NULL, checksum TEXT NOT NULL, "
                "license TEXT NOT NULL, url TEXT NOT NULL, language TEXT NOT NULL)"
            )
            db.execute(
                "CREATE TABLE IF NOT EXISTS forms "
                "(source TEXT NOT NULL REFERENCES sources(id), lemma TEXT NOT NULL, "
                "pos TEXT NOT NULL, entry TEXT NOT NULL, payload TEXT NOT NULL)"
            )
            db.execute("CREATE INDEX IF NOT EXISTS forms_lookup ON forms(source, lemma, pos)")
            columns = {row[1] for row in db.execute("PRAGMA table_info(sources)")}
            for column in ("attribution", "license_url"):
                if column not in columns:
                    db.execute(f"ALTER TABLE sources ADD COLUMN {column} TEXT NOT NULL DEFAULT ''")
            db.execute("DELETE FROM forms WHERE source = ?", (source_id,))
            db.execute(
                "INSERT OR REPLACE INTO sources "
                "(id, revision, checksum, license, url, language, attribution, license_url) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    source.id,
                    source.revision,
                    sha256.lower(),
                    source.license,
                    source.url,
                    source.language,
                    source.attribution,
                    source.license_url,
                ),
            )
            count = 0
            for lemma, pos, entry, payload in _rows(artifact, source):
                db.execute(
                    "INSERT INTO forms VALUES (?, ?, ?, ?, ?)",
                    (source_id, lemma, pos, entry, payload),
                )
                count += 1
            if not count:
                raise SourceDataError(f"{source_id}: empty source")
            return count
    except (OSError, sqlite3.Error, SourceDataError, UnicodeError):
        logger.exception("Inflection source import failed: %s", source_id)
        raise


def lookup_source(index: Path, source_id: str, language: str, lemma: str, pos: str) -> SourceLookup:
    """Return raw records and provenance, never a completeness claim."""
    if source_id not in SOURCES:
        raise SourceDataError(f"unsupported source: {source_id}")
    source = SOURCES[source_id]
    base_language = "pt" if language in {"pt-br", "pt-pt"} else language
    if base_language != source.language:
        raise SourceDataError(f"{source_id} does not supply {language}")
    if pos not in set(_POS.values()):
        raise SourceDataError(f"unsupported POS: {pos}")
    normalized = normalize_lemma(lemma)
    try:
        with closing(sqlite3.connect(index.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            db.execute("BEGIN")
            metadata = db.execute(
                "SELECT revision, checksum, license, url, language FROM sources WHERE id = ?",
                (source_id,),
            ).fetchone()
            if metadata is None:
                raise SourceUnavailableError(f"source not imported: {source_id}")
            rows = db.execute(
                "SELECT entry, payload FROM forms WHERE source = ? AND lemma = ? AND pos = ?",
                (source_id, normalized, pos),
            ).fetchall()
            columns = {row[1] for row in db.execute("PRAGMA table_info(sources)")}
            notices = (
                db.execute(
                    "SELECT attribution, license_url FROM sources WHERE id = ?", (source_id,)
                ).fetchone()
                if {"attribution", "license_url"}.issubset(columns)
                else ("", "")
            )
            entries: list[SourceEntry] = []
            for entry, payload in rows:
                data = json.loads(payload)
                if not isinstance(data, dict) or not all(
                    isinstance(key, str) and isinstance(value, str) for key, value in data.items()
                ):
                    logger.error(
                        "Inflection source payload has invalid shape: %s/%s", source_id, entry
                    )
                    raise SourceUnavailableError(f"invalid source payload for {source_id}")
                entries.append({"id": entry, "data": data})
            return {
                "source": source_id,
                "revision": metadata[0],
                "sha256": metadata[1],
                "license": metadata[2],
                "url": metadata[3],
                "language": metadata[4],
                "variant": None,
                "lemma": normalized,
                "pos": pos,
                "attribution": notices[0],
                "license_url": notices[1],
                "entries": entries,
            }
    except sqlite3.Error as exc:
        logger.exception("Inflection source index unavailable: %s", source_id)
        raise SourceUnavailableError(f"index unavailable for {source_id}") from exc
    except json.JSONDecodeError as exc:
        logger.exception("Inflection source payload corrupt: %s", source_id)
        raise SourceUnavailableError(f"corrupt source payload for {source_id}") from exc
