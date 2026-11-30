#!/usr/bin/env python3
"""Weryfikuje spójność manifestów LSP z Android LanguagePacks (klucze czasów)."""

from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LSP_ROOT = ROOT / "backend" / "app" / "lsp"
ANDROID_PACKS = ROOT / "android" / "app" / "src" / "main" / "java" / "com" / "vocabulario" / "app" / "data" / "LanguagePacks.kt"

TENSE_ITEM_RE = re.compile(r'TenseItem\("([^"]+)"')


def grid_key(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return text if text and text[0].isalpha() else "p_" + text


def extract_android_tense_keys(lang: str) -> set[str]:
    text = ANDROID_PACKS.read_text(encoding="utf-8")
    match = re.search(rf'code\s*=\s*"{re.escape(lang)}"', text)
    if not match:
        return set()
    idx = match.start()
    chunk = text[idx : idx + 8000]
    end_markers = [
        chunk.find("\n    private val ", 1),
        chunk.find("\n    private val packs", 1),
        chunk.find('\n        "', 1),
    ]
    ends = [e for e in end_markers if e > 0]
    if ends:
        chunk = chunk[: min(ends)]

    keys = set(TENSE_ITEM_RE.findall(chunk))
    if "ptBr.tenses" in chunk or "ptBr.nonFinite" in chunk:
        keys |= extract_android_tense_keys("pt-br")
    return keys


def audit_manifest(code, manifest) -> list[str]:
    errors = []
    if manifest.code != code:
        errors.append(f"{code}: kod manifestu to {manifest.code!r}")
    grids = manifest.inflection_grids
    if grids is None:
        return [f"{code}: brak inflection_grids"]

    required = {"verb", "noun", "adj", "adv", "pron", "det", "num"}
    present = set(grids.categories)
    if present != required:
        errors.append(
            f"{code}: kategorie siatek niezgodne "
            f"(brak={sorted(required - present)}, nadmiar={sorted(present - required)})"
        )

    for category_name, category in grids.categories.items():
        if category.state == "conditional" and not any(slot.when for slot in category.slots):
            errors.append(f"{code}/{category_name}: siatka warunkowa bez warunkowego slotu")

    verb = grids.categories["verb"]
    if code not in {"zh", "vi"} and manifest.verbs:
        slots = {slot.key: slot for slot in verb.slots}
        seen_tenses = set()
        for item in manifest.verbs.tenses + manifest.verbs.non_finite:
            if item.key in seen_tenses:
                continue
            seen_tenses.add(item.key)
            prefix = "catalog_" + grid_key(item.key)
            if code in {"ja", "ko"} or item.person_grid is None:
                expected_keys = {prefix}
            else:
                person_grid = manifest.verbs.person_grids.get(item.person_grid)
                if person_grid is None:
                    errors.append(f"{code}/verb/{item.key}: brak person_grid={item.person_grid}")
                    continue
                expected_keys = {
                    prefix + "_p_" + grid_key(person) for person in person_grid.keys
                }
            missing = expected_keys - slots.keys()
            if missing:
                errors.append(f"{code}/verb/{item.key}: brak slotów {sorted(missing)}")
            for key in expected_keys & slots.keys():
                slot = slots[key]
                expected_axes = {"form": grid_key(item.key)}
                if item.person_grid is not None and code not in {"ja", "ko"}:
                    expected_axes["person"] = "p_" + key.removeprefix(prefix + "_p_")
                if any(slot.axes.get(axis) != value for axis, value in expected_axes.items()):
                    errors.append(f"{code}/verb/{item.key}: błędne osie slotu {key}")
    if code in {"ja", "ko"} and (
        "person" in verb.axes or any("person" in slot.axes for slot in verb.slots)
    ):
        errors.append(f"{code}/verb: niedozwolona fikcyjna oś osób")

    if code in {"zh", "vi"} and grids.categories["verb"].state != "invariant":
        errors.append(f"{code}/verb: język nie odmienia czasownika przez osoby ani czas")
    if code in {"ja", "ko"} and grids.categories["noun"].state != "invariant":
        errors.append(f"{code}/noun: rzeczownik nie ma ogólnej odmiany przypadkowej")
    if code == "ja":
        adjective = grids.categories["adj"]
        class_feature = adjective.features.get("class")
        if (
            adjective.state != "conditional"
            or class_feature is None
            or not {"i", "na"}.issubset(class_feature.values)
        ):
            errors.append("ja/adj: wymagane są warunkowe klasy i/na")
    if code in {"pt-br", "pt-pt"}:
        verb = grids.categories["verb"]
        variant = verb.features.get("regional_variant")
        expected = "pt_br" if code == "pt-br" else "pt_pt"
        if variant is None or expected not in variant.values:
            errors.append(f"{code}/verb: brak regional_variant={expected}")
        elif any(
            not any(
                condition.feature == "regional_variant"
                and expected in condition.one_of
                for condition in slot.when
            )
            for slot in verb.slots
        ):
            errors.append(f"{code}/verb: slot bez warunku wariantu {expected}")
    return errors


def main() -> int:
    from app.lsp.constants import SUPPORTED_L2_LANGS
    from app.lsp.loader import load_manifest, lsp_root

    errors: list[str] = []
    manifest_codes = {
        path.name
        for path in lsp_root().iterdir()
        if path.is_dir() and (path / "manifest.yaml").is_file()
    }
    for code in sorted(manifest_codes - SUPPORTED_L2_LANGS):
        errors.append(f"{code}: manifest nie należy do SUPPORTED_L2_LANGS")
    for code in sorted(SUPPORTED_L2_LANGS - manifest_codes):
        errors.append(f"{code}: brak manifestu LSP")

    for code in sorted(SUPPORTED_L2_LANGS):
        if code not in manifest_codes:
            continue
        try:
            m = load_manifest(code)
        except (OSError, TypeError, ValueError) as exc:
            errors.append(f"{code}: nie można załadować manifestu: {exc}")
            continue
        errors.extend(audit_manifest(code, m))
        manifest_keys = set(m.tense_keys() + m.non_finite_keys())
        android_keys = extract_android_tense_keys(code)
        if not android_keys and manifest_keys:
            errors.append(f"{code}: brak packa w LanguagePacks.kt")
            continue
        only_manifest = sorted(manifest_keys - android_keys)
        only_android = sorted(android_keys - manifest_keys)
        if only_manifest:
            errors.append(f"{code}: tylko w LSP: {only_manifest[:8]}")
        if only_android:
            errors.append(f"{code}: tylko w Android: {only_android[:8]}")

    if errors:
        print("BŁĘDY synchronizacji LSP ↔ Android:")
        for e in errors:
            print(f"  - {e}")
        return 1
    print(f"OK — {len(SUPPORTED_L2_LANGS)} języków zsynchronizowanych")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "backend"))
    raise SystemExit(main())
