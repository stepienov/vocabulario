#!/usr/bin/env python3
"""Check E-006/F-004/T-002 mapping against a fully imported local source index.

The index is built with ``import_inflection_source.py`` from the pinned artifacts
qualified in F-003/T-004. Expectations are hand-written; no source data is stored here.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.lsp.registry import get_manifest
from app.services.inflection_mapping import (
    QUALIFIED_SOURCES,
    lookup_mapped_inflection,
    mapping_coverage,
)

# (language, lemma, pos, slot, expected): a form, a set of conflicting forms, or None
# when the slot must stay empty (e.g. an unresolved homograph without word features).
CASES: tuple[tuple[str, str, str, str, str | frozenset[str] | None], ...] = (
    ("en", "go", "verb", "catalog_past_simple_p_i", "went"),
    ("en", "go", "verb", "catalog_present_continuous_p_i", "am going"),
    ("en", "go", "verb", "catalog_present_perfect_p_he_she_it", "has gone"),
    ("en", "go", "verb", "catalog_future_will_p_i", "will go"),
    ("en", "go", "verb", "catalog_going_to_p_they", "are going to go"),
    ("en", "mouse", "noun", "plural", "mice"),
    ("en", "good", "adj", "comparative_synthetic", "better"),
    ("de", "Haus", "noun", "nominative_plural", "Häuser"),
    ("de", "gehen", "verb", "catalog_prasens_p_ich", "gehe"),
    ("de", "erlöschen", "verb", "catalog_prasens_p_ich", None),
    ("de", "gut", "adj", "comparative_synthetic", "besser"),
    ("de", "schön", "adj", "comparative_synthetic", "schöner"),
    ("es", "ir", "verb", "catalog_preterito_indefinido_p_yo", "fui"),
    ("es", "comer", "verb", "catalog_preterito_indefinido_p_yo", "comí"),
    (
        "es",
        "freír",
        "verb",
        "catalog_presente_subjuntivo_p_tu",
        frozenset({"frías", "frias"}),
    ),
    ("es", "casa", "noun", "nominative_plural", "casas"),
    ("es", "bueno", "adj", "agreement_sg_fem", "buena"),
    ("fr", "manger", "verb", "catalog_present_p_nous", "mangeons"),
    ("fr", "cheval", "noun", "nominative_plural", "chevaux"),
    ("fr", "beau", "adj", "agreement_pl_fem", "belles"),
    ("it", "andare", "verb", "catalog_presente_p_io", "vado"),
    ("it", "mangiare", "verb", "catalog_presente_p_io", "mangio"),
    ("it", "uomo", "noun", "nominative_plural", "uomini"),
    ("it", "bello", "adj", "agreement_sg_fem", "bella"),
    ("it", "bene", "adv", "positive", "bene"),
    ("it", "io", "pron", "number_singular", "io"),
    ("it", "lui", "pron", "number_singular", "lui"),
    ("it", "due", "num", "cardinal", "due"),
    ("it", "il", "det", "agreement_sg_fem", "la"),
    ("ja", "行く", "verb", "catalog_te", "行って"),
    ("ja", "食べる", "verb", "catalog_masu", "食べます"),
    ("ja", "食べる", "verb", "catalog_te", "食べて"),
    ("ja", "来る", "verb", "catalog_masu", "来ます"),
    ("ja", "来る", "verb", "catalog_potential", "来られる"),
    ("pl", "kot", "noun", "genitive_singular", "kota"),
    ("pl", "kot", "noun", "genitive_singular", None),
    ("pl", "czytać", "verb", "catalog_czas_terazniejszy_p_ty", "czytasz"),
    ("pl", "być", "verb", "catalog_czas_przyszly_p_ja", "będę"),
    ("pl", "dobry", "adj", "agreement_gen_sg_masc", "dobrego"),
    ("pl", "dobrze", "adv", "comparative_synthetic", "lepiej"),
    ("pl", "szybko", "adv", "comparative_synthetic", "szybciej"),
    ("pl", "ja", "pron", "case_gen", frozenset({"mię", "mnie"})),
    ("pl", "on", "pron", "case_dat", frozenset({"jemu", "mu"})),
    (
        "pl",
        "dwa",
        "num",
        "agreement_pl_personal_gen",
        frozenset({"dwojga", "dwu", "dwóch"}),
    ),
)
OOV_LEMMA = "zzqxvocabulariooov"
# Word features normally confirmed upstream (F-005); PoliMorf lists "kot" as m1 and m2.
WORD_FEATURES = {("pl", "kot", "noun", "kota"): {"gender": "masc_animate"}}
EMPTY_SOURCE_CELLS = frozenset(
    {
        ("es", "noun", "unimorph-spa-seg2"),
        ("es", "adj", "unimorph-spa-seg2"),
    }
)


def _confirmed_features(
    language: str, lemma: str, pos: str, slot_key: str, expected: object
) -> dict[str, str]:
    """Constructions need word features confirmed upstream (F-005); supply the slot's own."""
    if isinstance(expected, str) and (language, lemma, pos, expected) in WORD_FEATURES:
        return dict(WORD_FEATURES[(language, lemma, pos, expected)])
    category = get_manifest(language).inflection_grids.categories[pos]
    slot = next(s for s in category.slots if s.key == slot_key)
    if slot.kind != "construction":
        return {}
    features = {"paradigm": "inflecting"}
    features.update({c.feature: c.one_of[0] for c in slot.when})
    return features


def run(index: Path) -> dict:
    results = []
    evidenced_sources: set[tuple[str, str, str]] = set()
    for language, lemma, pos, slot, expected in CASES:
        features = _confirmed_features(language, lemma, pos, slot, expected)
        started = time.perf_counter()
        mapped = lookup_mapped_inflection(
            index, language, lemma, pos, features=features
        )
        elapsed = round((time.perf_counter() - started) * 1000, 3)
        if expected is None:
            actual = None
            checked_forms = []
            passed = (
                slot not in mapped.forms
                and slot not in mapped.conflicts
                and bool(mapped.issues)
            )
            expected_out: str | list[str] | None = None
        elif isinstance(expected, frozenset):
            checked_forms = mapped.conflicts.get(slot, [])
            actual = sorted(form.text for form in checked_forms)
            passed = slot not in mapped.forms and set(actual) == expected
            expected_out = sorted(expected)
        else:
            form = mapped.forms.get(slot)
            checked_forms = [form] if form else []
            actual = form.text if form else None
            passed = actual == expected and all(
                p.sha256 and p.license for p in form.provenance
            )
            expected_out = expected
        oov = lookup_mapped_inflection(index, language, OOV_LEMMA, pos)
        oov_ok = not oov.forms and not oov.conflicts
        if passed and oov_ok:
            evidenced_sources.update(
                (language, pos, provenance.source)
                for checked_form in checked_forms
                for provenance in checked_form.provenance
            )
        results.append(
            {
                "language": language,
                "lemma": lemma,
                "pos": pos,
                "slot": slot,
                "expected": expected_out,
                "actual": actual,
                "passed": passed and oov_ok,
                "oov_empty": oov_ok,
                "features": features,
                "mapped_slots": len(mapped.forms),
                "conflicts": len(mapped.conflicts),
                "issues": len(mapped.issues),
                "lookup_ms": elapsed,
            }
        )
    coverage = mapping_coverage()
    cells = sum(len(row) for row in coverage.values())
    sourced = sorted(
        f"{lang}/{pos}"
        for lang, row in coverage.items()
        for pos, info in row.items()
        if info["sources"]
    )
    source_cells = {
        (lang, pos, source)
        for lang, row in coverage.items()
        for pos, info in row.items()
        for source in info["sources"]
    }
    with sqlite3.connect(f"{index.resolve().as_uri()}?mode=ro", uri=True) as db:
        still_empty = {
            (lang, pos, source)
            for lang, pos, source in EMPTY_SOURCE_CELLS & source_cells
            if db.execute(
                "SELECT 1 FROM forms WHERE source = ? AND pos = ? LIMIT 1", (source, pos)
            ).fetchone()
            is None
        }
    missing_source_evidence = sorted(source_cells - evidenced_sources - still_empty)
    unqualified_sources = sorted(
        {
            s
            for row in coverage.values()
            for info in row.values()
            for s in info["sources"]
        }
        - {s for ids in QUALIFIED_SOURCES.values() for s in ids}
    )
    return {
        "cases": results,
        "failures": [r for r in results if not r["passed"]],
        "coverage_cells": cells,
        "sourced_cells": sourced,
        "source_cells": len(source_cells),
        "evidenced_source_cells": len(source_cells & evidenced_sources),
        "empty_source_cells": sorted(still_empty),
        "missing_source_evidence": missing_source_evidence,
        "unqualified_sources": unqualified_sources,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--index", required=True, type=Path)
    parser.add_argument("--output", type=Path, help="Optional JSON report path")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if not args.index.is_file():
        parser.error(f"index not found: {args.index}")
    report = run(args.index)
    if args.output:
        args.output.write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    for case in report["cases"]:
        mark = "OK  " if case["passed"] else "FAIL"
        print(
            f"{mark} {case['language']}/{case['pos']} {case['lemma']} {case['slot']}: {case['actual']}"
        )
    print(
        f"{len(report['cases']) - len(report['failures'])}/{len(report['cases'])} passed; "
        f"coverage cells={report['coverage_cells']}; sourced={len(report['sourced_cells'])}; "
        f"source cells evidenced={report['evidenced_source_cells']}/{report['source_cells']}; "
        f"empty={len(report['empty_source_cells'])}; "
        f"missing source evidence={report['missing_source_evidence']}; "
        f"unqualified={report['unqualified_sources']}"
    )
    ok = (
        not report["failures"]
        and report["coverage_cells"] == 112
        and not report["missing_source_evidence"]
        and not report["unqualified_sources"]
    )
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
