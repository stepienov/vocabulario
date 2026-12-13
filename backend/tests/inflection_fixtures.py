"""Sprawdzone siatki nieczasownikowe do testów.

Kształt bierze ten sam guard co pełne AI, więc fixture jest kompletny tylko wtedy,
gdy produkcja też by go przyjęła. Budowa jest synchroniczna, bo testy współdzielonej
treści składają kartę wewnątrz działającej pętli zdarzeń.
"""

from __future__ import annotations

from app.lsp.inflection_arbitration import _guard_slot
from app.lsp.registry import get_manifest
from app.services.pos_normalize import normalize_pos_bucket


def checked_slot_inflection(
    *,
    language: str,
    lemma: str,
    pos: str,
    glosses: list[str],
    forms: dict[str, str] | None = None,
) -> dict:
    manifest = get_manifest(language)
    category_name = normalize_pos_bucket(pos)
    category = manifest.inflection_grids.categories[category_name]
    if category.state == "invariant" or not category.slots:
        raise ValueError(f"{language} {pos} has no inflection grid")
    filled = forms or {slot.key: f"{lemma} {slot.key}" for slot in category.slots}
    gender = category.features.get("gender") if category_name == "noun" else None
    features = {"gender": next(iter(gender.values))} if gender else {}
    body = _guard_slot(
        {"forms": filled, "features": features},
        manifest,
        category_name,
        lemma,
        pos,
        list(glosses),
    )
    body.pop("inflection_variants", None)
    return body
