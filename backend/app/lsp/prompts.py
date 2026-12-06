"""Prompty LSP — budowane z manifestu."""

from __future__ import annotations

from app.ai.language_typology import lang_name_en, language_pair_guidance, morphology_hint
from app.lsp.models import LanguageManifest


def build_inflection_prompt_parts(
    manifest: LanguageManifest,
    *,
    lemma: str,
    pos: str,
    app_lang: str,
    meaning_context: list[str] | None = None,
) -> tuple[str, str]:
    """Static manifest prefix (cacheable) + dynamic lemma block."""
    verbs = manifest.verbs
    if not verbs:
        body = (
            f"Lemma '{lemma}' ({manifest.code}): no verbal inflection catalog. "
            'Return {"verbs": null, "nouns": null, "adjectives": null, "periphrases": []}.'
        )
        return body, ""

    tense_keys = ", ".join(manifest.tense_keys()) or "(none)"
    nf_keys = ", ".join(manifest.non_finite_keys()) or "(none)"
    grids_desc = []
    for name, grid in verbs.person_grids.items():
        grids_desc.append(f"  - {name}: {', '.join(grid.keys)}")
    feature_shape = (
        '    "features": {"aspect": "perfective|imperfective|unknown"},\n'
        if manifest.code in {"pl", "ru"} else ""
    )
    aspect_rule = (
        "\n9. Set verbs.features.aspect to exactly perfective, imperfective, or unknown for this "
        "lemma. Do not infer the aspect from an incomplete answer; use unknown when unsure."
        if manifest.code in {"pl", "ru"} else ""
    )

    static = f"""
Generate COMPLETE inflection for an L2 lemma. JSON shape:
{{
  "verbs": {{
{feature_shape}\
    "ui_meta": {{
      "inflection_kind": "{manifest.inflection_kind}",
      "person_order": ["..."],
      "person_labels": {{}},
      "tense_labels": {{}},
      "non_finite_labels": {{}}
    }},
    "tenses": {{ "tense_key": {{ "person_key": "form" }} }},
    "non_finite": {{ "key": "form" }}
  }},
  "nouns": null,
  "adjectives": null,
  "periphrases": []
}}

L2 language: {manifest.name_en} [{manifest.code}]

{language_pair_guidance(native=app_lang, learning=manifest.code)}

ACCURACY:
1. Every form must be real and attested — no placeholders (—, -, n/a).
2. Omit entire tense if grammatically impossible for this lemma.
3. Use ONLY these finite tense keys: {tense_keys}
4. Use ONLY these non_finite keys: {nf_keys}
5. person_order must list keys used, in display order.
6. Glosses in periphrases in L1 ({lang_name_en(app_lang)}). Forms in L2.
7. Use the supplied card meanings to choose the intended sense. If one slot needs different
   forms for multiple meanings and no single form covers them, omit that field rather than guessing.
8. Use ONLY the exact person keys from the applicable Person Grid. Do not invent aliases or
   combine multiple people into one key.{aspect_rule}

Person grids (reference):
{chr(10).join(grids_desc) if grids_desc else "  (language-specific)"}

Morphology: {morphology_hint(manifest.code)}
""".strip()

    paradigm = verbs.paradigm_rules.format(lemma=lemma) if verbs.paradigm_rules else ""
    quality_guidance = _lemma_quality_guidance(manifest.code, lemma)
    meanings = _meaning_context_block(meaning_context)
    dynamic = f"""
INFLECTION for lemma "{lemma}" (POS={pos}) in L2={manifest.name_en} [{manifest.code}].

{meanings}

{paradigm}

{quality_guidance}
""".strip()
    return static, dynamic


def build_inflection_prompt(
    manifest: LanguageManifest,
    *,
    lemma: str,
    pos: str,
    app_lang: str,
    meaning_context: list[str] | None = None,
) -> str:
    static, dynamic = build_inflection_prompt_parts(
        manifest,
        lemma=lemma,
        pos=pos,
        app_lang=app_lang,
        meaning_context=meaning_context,
    )
    if not dynamic:
        return static
    return static + "\n\n" + dynamic


def build_inflection_gap_prompt_parts(
    manifest: LanguageManifest,
    *,
    lemma: str,
    pos: str,
    app_lang: str,
    known: dict[str, str],
    requested: list[tuple[str, str]],
    reading_forms: dict[str, str] | None = None,
    meaning_context: list[str] | None = None,
    request_aspect: bool = False,
) -> tuple[str, str]:
    """E-006/F-005: prompt only for missing fields; static part is cacheable per pair."""
    reading_rule = (
        "\nJAPANESE READING-ONLY FIELDS: Give kana only and never null for these fields."
        if manifest.code == "ja"
        else ""
    )
    aspect_shape = (
        ', "features": {"aspect": "perfective|imperfective|unknown"}'
        if request_aspect else ""
    )
    aspect_rule = (
        "\nAlso return features.aspect for this lemma as perfective, imperfective, "
        "or unknown. Use unknown if unsure; do not infer aspect from an incomplete answer."
        if request_aspect else ""
    )
    static = f"""
Fill ONLY the requested inflection fields of an L2 lemma. JSON shape:
{{"forms": {{"<field key>": "form" | null}}{aspect_shape}}}

L2 language: {manifest.name_en} [{manifest.code}]

{language_pair_guidance(native=app_lang, learning=manifest.code)}

ACCURACY:
1. Inflect this exact lemma and POS in the exact requested language; do not substitute a related lemma,
   aspect partner, or a superficially similar verb.
2. Return the standard form for the requested tense/person/feature. Use only a regional, archaic,
   or rare variant when the request explicitly calls for it.
3. Answer every requested field key exactly as given and no other keys. Each value is one real L2
   form (include the complete auxiliary phrase for periphrastic fields).
4. Known forms below are already retained inputs (from sources, rules, or earlier AI gap fills).
   Preserve them exactly; never rewrite, correct, or replace them.
5. Use null only when you are certain that the requested form does not exist for this lemma.
   Uncertainty, a disputed form, or a meaning-dependent choice is not proof of non-existence:
   omit that key instead. Never use placeholders or invent forms.
6. If the supplied meanings do not identify one form, do not choose arbitrarily; omit the affected
   key. Use null only for a form known not to exist, never to express uncertainty.
7. Use supplied card meanings to select the intended sense; if multiple meanings require different
   forms for one field, omit it rather than selecting arbitrarily.
   Return no explanation or extra keys.{reading_rule}{aspect_rule}

Morphology: {morphology_hint(manifest.code)}
""".strip()

    paradigm = (
        manifest.verbs.paradigm_rules.format(lemma=lemma)
        if manifest.verbs and manifest.verbs.paradigm_rules
        else ""
    )
    quality_guidance = _lemma_quality_guidance(manifest.code, lemma)
    known_lines = "\n".join(f"  {k}: {v}" for k, v in known.items()) or "  (none)"
    requested_lines = "\n".join(f"  {k}  ({label})" for k, label in requested)
    meanings = _meaning_context_block(meaning_context)
    reading_block = ""
    if manifest.code == "ja":
        reading_block = """
For Japanese forms containing kanji, include a complete kana reading in parentheses.
Use the reading of the exact inflected surface form, including its okurigana; never guess or copy
the lemma reading when the inflected form is different. If unsure, omit the field.
For fields listed below, the written form already exists: return ONLY its full kana reading
as the value for that field, not the written form. Do not return null for these fields;
omit a field if you cannot give its reading.

Existing forms needing readings:
""" + ("\n".join(f"  {k}: {v}" for k, v in (reading_forms or {}).items()) or "  (none)")
    dynamic = f"""
LEMMA "{lemma}" (POS={pos}) in L2={manifest.name_en} [{manifest.code}].

{meanings}

{paradigm}

{quality_guidance}

Known forms:
{known_lines}
{reading_block}

Requested field keys:
{requested_lines}
""".strip()
    return static, dynamic


def _meaning_context_block(meaning_context: list[str] | None) -> str:
    meanings = [meaning.strip() for meaning in (meaning_context or []) if meaning.strip()]
    if not meanings:
        return "Card meanings (L1): unavailable; do not guess a sense."
    return "Card meanings (L1):\n" + "\n".join(f"  - {meaning}" for meaning in meanings)


def _lemma_quality_guidance(language: str, lemma: str) -> str:
    lemma_key = lemma.strip().casefold()
    if language == "fr" and lemma_key == "clore":
        return (
            "SOURCE-BASED EXCEPTION: Larousse marks the imparfait of clore as inusité. "
            "Omit requested imparfait fields; do not form them by analogy. Omission here "
            "means unresolved/unusable, not proof that the form is impossible."
        )
    if language == "fr" and lemma_key == "falloir":
        return (
            "SOURCE DISAGREEMENT: Larousse marks the present participle as inusité, while "
            "CNRTL lists fallant/en fallant. Do not select either form; omit the gerund field "
            "rather than guessing or declaring it nonexistent."
        )
    if language == "ja" and lemma_key in {"ある", "有る", "在る"}:
        return (
            "SOURCE DISAGREEMENT: Teaching materials do not recommend a potential form "
            "for existential ある, while automatic conjugators list one. Omit the potential "
            "field rather than presenting it as useful or declaring it nonexistent."
        )
    if language == "pl" and lemma_key == "móc":
        return (
            "SOURCE-BASED EXCEPTION: WSJP marks the imperative as unused. "
            "Omit imperative forms; unused does not mean proof that the forms cannot exist. "
            "This verb is imperfective: omit the prior adverbial participle; "
            "the contemporaneous adverbial participle is mogąc."
        )
    if language == "pl" and lemma_key == "pójść":
        return (
            "SOURCE-BASED EXCEPTION: the imperative of pójść is pójdź, pójdźmy, pójdźcie. "
            "Do not substitute idź, idźmy, idźcie, which belong to iść."
        )
    if language == "pl" and lemma_key == "potrafić":
        return (
            "SOURCE DISAGREEMENT: prefer the simple future potrafię, potrafisz, potrafi, "
            "potrafimy, potraficie, potrafią; do not use compound future forms with będę. "
            "WSJP lists adverbial participles that PWN describes as awkward or unused: "
            "omit those fields as unresolved, not as proof they cannot exist."
        )
    if language == "ru" and lemma_key == "победить":
        return (
            "SOURCE-BASED EXCEPTION: Gramota's paradigm for победить leaves the first-person "
            "singular future blank. Do not invent я побежу/победю; omit that field rather "
            "than generating a form by analogy."
        )
    return ""
