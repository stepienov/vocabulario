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
2. If a tense is grammatically impossible for this lemma in meaning 0, return null for each of
   its fields. Do not omit the field.
3. Use ONLY these finite tense keys: {tense_keys}
4. Use ONLY these non_finite keys: {nf_keys}
5. person_order must list keys used, in display order.
6. Glosses in periphrases in L1 ({lang_name_en(app_lang)}). Forms in L2.
7. Fill the complete table for meaning 0. Every applicable field gets a real form or null.
   null means the form does not exist for this lemma in that meaning. Rarity, awkwardness,
   or a usage note is not a reason for null when the form exists.
8. If another supplied meaning needs a different form in any field, also return
   "variants": [{{"meanings": [1], "verbs": {{...complete table for that group...}}}}].
   Each variant is a full table, not a diff. Omit "variants" only when every meaning shares
   meaning 0's table. Without glosses, inflect the most common sense and omit variants.
9. Use ONLY the exact person keys from the applicable Person Grid. Do not invent aliases or
   combine multiple people into one key.{aspect_rule}

Person grids (reference):
{chr(10).join(grids_desc) if grids_desc else "  (language-specific)"}

Morphology: {morphology_hint(manifest.code)}
""".strip()

    paradigm = verbs.paradigm_rules.format(lemma=lemma) if verbs.paradigm_rules else ""
    meanings = _meaning_context_block(meaning_context)
    dynamic = f"""
INFLECTION for lemma "{lemma}" (POS={pos}) in L2={manifest.name_en} [{manifest.code}].

{meanings}

{paradigm}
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
    disputes: dict[str, dict] | None = None,
    independent_forms: dict[str, str | None] | None = None,
    request_sense: bool = False,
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
    sense_shape = (
        ', "sense": {"mismatches": [{"meaning": 1, "reject": ["<independent field key>"], '
        '"forms": {"<independent field key>": "form" | null}}]}'
        if request_sense else ""
    )
    aspect_rule = (
        "\nAlso return features.aspect for this lemma as perfective, imperfective, "
        "or unknown. Use unknown if unsure; do not infer aspect from an incomplete answer."
        if request_aspect else ""
    )
    static = f"""
Fill ONLY the requested inflection fields of an L2 lemma. JSON shape:
{{"forms": {{"<field key>": "form" | null}}{aspect_shape}{sense_shape}}}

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
5. Answer every requested key you can determine with a real form or null. null means that
   form genuinely does not exist for this lemma in meaning 0. If uncertain, omit that key
   instead of guessing or declaring it absent. Rarity, awkwardness, or a usage note is not
   a reason for null. Never invent regular-looking forms for a defective paradigm.
6. For a disputed key, the dynamic block lists source candidates. Choose the form that belongs
   to meaning 0, or another real form if both candidates are wrong, or null only if no such
   form exists. If uncertain, omit the key rather than guessing.
7. Fill meaning 0. Other meanings are context for the sense object, not a reason to skip a key.
   Return no explanation.{reading_rule}{aspect_rule}{_sense_rule(request_sense)}

Morphology: {morphology_hint(manifest.code)}
""".strip()

    paradigm = (
        manifest.verbs.paradigm_rules.format(lemma=lemma)
        if manifest.verbs and manifest.verbs.paradigm_rules
        else ""
    )
    known_lines = "\n".join(f"  {k}: {v}" for k, v in known.items()) or "  (none)"
    requested_lines = "\n".join(f"  {k}  ({label})" for k, label in requested) or "  (none)"
    meanings = _meaning_context_block(meaning_context)
    dispute_block = _dispute_block(disputes)
    independent_block = _independent_block(independent_forms) if request_sense else ""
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

Known forms:
{known_lines}
{reading_block}
{dispute_block}
{independent_block}
Requested field keys:
{requested_lines}
""".strip()
    return static, dynamic


def build_inflection_sense_prompt_parts(
    manifest: LanguageManifest,
    *,
    lemma: str,
    pos: str,
    app_lang: str,
    independent_forms: dict[str, str | None],
    meaning_context: list[str] | None = None,
    gender_values: list[str] | None = None,
    disputes: dict[str, dict] | None = None,
) -> tuple[str, str]:
    """One binding check for the complete table, including generated and derived forms."""
    feature_shape = (
        ', "meaning_features": [{"meaning": 0, "gender": "<gender>" | null}]'
        if gender_values else ""
    )
    feature_rule = (
        "\n5. Return meaning_features with exactly one entry for EVERY meaning index. "
        f"Give that meaning's grammatical noun gender as one of: {', '.join(gender_values)}. "
        "Use null only when grammatical gender genuinely does not apply; never use null "
        "for uncertainty. Meanings may have different genders even if their forms match."
        if gender_values else ""
    )
    static = f"""
Decide whether each listed form belongs to each card meaning. JSON shape:
{{"mismatches": [{{"meaning": 1, "reject": ["<field key>"], "forms": {{"<field key>": "form" | null}}}}]{feature_shape}}}

Return {{"mismatches": []}} when every listed form belongs to every listed meaning.
A mismatch lists only forms that do NOT belong to that meaning, plus the correct form or null
if that form does not exist for the lemma in that meaning.
If you cannot determine whether a listed form is real or what the correct form is, return
{{"uncertain": true}} rather than guessing or declaring it absent.

L2 language: {manifest.name_en} [{manifest.code}]

{language_pair_guidance(native=app_lang, learning=manifest.code)}

ACCURACY:
1. Determine whether each listed form is a real grammatical inflection of this lemma in that
   meaning. Reject an invented or incorrectly inflected form, including an imaginary form of
   a defective verb. Do not reject an attested form for style, rarity, awkwardness, or usage advice.
2. Check every listed form, including forms generated by AI or composed by rules, for every
   meaning. Different meanings can require different auxiliaries, genders or declensions.
   Do not rewrite a form that belongs to the meaning. Do not add fields that are not listed.
   First independently determine the correct paradigm and grammatical features for EACH
   numbered meaning, including meaning 0, then compare that paradigm field by field with
   the listed table. Do not assume the primary table or any source candidate is correct.
   Source candidates may belong to different meanings or be wrong.
   Check agreement and consistency across the entire paradigm, including every case and number,
   not just the nominative or a principal part.
3. "forms" must contain exactly the rejected keys. null means the form does not exist for
   that meaning, not that you are unsure.
4. Return no explanation.{feature_rule}

Morphology: {morphology_hint(manifest.code)}
""".strip()
    dynamic = f"""
LEMMA "{lemma}" (POS={pos}) in L2={manifest.name_en} [{manifest.code}].

{_indexed_meanings(meaning_context)}

{_dispute_block(disputes)}

Complete table to check (including explicit absences):
{chr(10).join(f'  {key}: {value if value is not None else "ABSENT"}' for key, value in sorted(independent_forms.items()))}
""".strip()
    return static, dynamic


def build_noun_meaning_profiles_prompt_parts(
    manifest: LanguageManifest, *, lemma: str, app_lang: str,
    meaning_context: list[str], gender_values: list[str],
) -> tuple[str, str]:
    static = f"""
Act as a lexicographer. Independently identify the noun represented by EACH numbered
meaning. Identical spellings can be different homonyms with different grammatical genders
and paradigms; do not copy one meaning's analysis to another without checking.
For each meaning provide the dictionary singular and plural forms as evidence and its
grammatical gender, using exactly one of: {', '.join(gender_values)}.
Use null for gender only if grammatical gender genuinely does not apply; use null for a
dictionary form only if that form genuinely does not exist. If unsure, return
{{"uncertain": true}} rather than guessing.
Return JSON only:
{{"meaning_features": [{{"meaning": 0, "gender": "<gender>" | null,
"singular": "form" | null, "plural": "form" | null}}]}}

L2 language: {manifest.name_en} [{manifest.code}]
{language_pair_guidance(native=app_lang, learning=manifest.code)}
""".strip()
    dynamic = (
        f'LEMMA "{lemma}" (POS=noun) in L2={manifest.name_en} [{manifest.code}].\n\n'
        f"{_indexed_meanings(meaning_context)}"
    )
    return static, dynamic


def build_slot_inflection_prompt_parts(
    manifest: LanguageManifest,
    *,
    lemma: str,
    pos: str,
    app_lang: str,
    slots: list[tuple[str, str]],
    meaning_context: list[str] | None = None,
) -> tuple[str, str]:
    """Full AI table for a non-verb grid. Slot key is the field key."""
    slot_lines = "\n".join(f"  {key}  ({label})" for key, label in slots)
    category = manifest.inflection_grids.categories[pos]
    feature_lines = "\n".join(
        f"  {key}: {', '.join(dimension.values)}"
        for key, dimension in category.features.items()
    ) or "  (none)"
    gender_rule = (
        "\n6. Include features.gender for the primary meaning and each variant using exactly "
        "one of the listed gender values. Use null only when grammatical gender genuinely "
        "does not apply, never for uncertainty."
        if pos == "noun" and "gender" in category.features else ""
    )
    static = f"""
Generate the COMPLETE inflection of one L2 lemma for the requested part of speech. JSON shape:
{{"forms": {{"<slot key>": "form" | null}}, "features": {{}}, "variants": [{{"meanings": [1], "forms": {{"<slot key>": "form" | null}}, "features": {{}}}}]}}

L2 language: {manifest.name_en} [{manifest.code}]

{language_pair_guidance(native=app_lang, learning=manifest.code)}

ACCURACY:
1. Every listed slot gets a real L2 form or null. null means the form does not exist for this
   lemma in meaning 0. Rarity or a usage note is not a reason for null when the form exists.
2. Use only the listed slot keys. Do not invent placeholders.
3. Fill meaning 0. If another meaning needs a different form or grammatical feature, return
   a complete "variants" entry for that group. Omit "variants" only when every meaning shares
   the same table and grammatical features.
4. Without glosses, inflect the most common sense and omit variants.
5. features may include only the listed feature keys and exact values. Omit an optional
   feature rather than guessing.{gender_rule}

Morphology: {morphology_hint(manifest.code)}
""".strip()
    dynamic = f"""
INFLECTION for lemma "{lemma}" (POS={pos}) in L2={manifest.name_en} [{manifest.code}].

{_meaning_context_block(meaning_context)}

Slot keys:
{slot_lines}

Grid features and allowed values:
{feature_lines}
""".strip()
    return static, dynamic


def _meaning_context_block(meaning_context: list[str] | None) -> str:
    meanings = [meaning.strip() for meaning in (meaning_context or []) if meaning.strip()]
    if not meanings:
        return (
            "Card meanings (L1): unavailable. Inflect the most common sense of this lemma. "
            "Still answer every requested key."
        )
    return "Card meanings (L1); meaning 0 is the primary table:\n" + "\n".join(
        f"  {index}. {meaning}" for index, meaning in enumerate(meanings)
    )


def _indexed_meanings(meaning_context: list[str] | None) -> str:
    return _meaning_context_block(meaning_context)


def _sense_rule(request_sense: bool) -> str:
    if not request_sense:
        return ""
    return (
        "\n8. Also return sense.mismatches for independent source forms listed below. "
        "Include a meaning only when at least one listed form does not belong to it, and then "
        "give the correct form or null for each rejected key. {} means every listed form "
        "belongs to every listed meaning. This is not a second task and not a reason to omit forms."
    )


def _dispute_block(disputes: dict[str, dict] | None) -> str:
    if not disputes:
        return ""
    lines = ["Alternative candidates for disputed fields:"]
    for key, item in disputes.items():
        candidates = " | ".join(str(value) for value in item.get("candidates") or []) or "(none)"
        lines.append(f"  {key}: {item.get('reason') or 'unresolved'}; candidates: {candidates}")
    return "\n".join(lines)


def _independent_block(forms: dict[str, str | None] | None) -> str:
    if not forms:
        return "Independent source forms:\n  (none)"
    lines = ["Independent source forms (values and explicit absences; not rule-composed):"]
    for key in sorted(forms):
        value = forms[key]
        lines.append(f"  {key}: {value if value is not None else 'ABSENT'}")
    return "\n".join(lines)
