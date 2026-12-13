"""Pipeline enrichment: parallel side-jobs, learnable vs complete, POS retry."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.ai.schemas.similar_words import MIN_SIMILAR_FOR_QUIZ
from app.lsp.constants import SUPPORTED_L2_LANGS
from app.lsp.enrichment import (
    assemble_core_card,
    fetch_lsp_inflection,
    finish_side_jobs,
    has_required_inflection,
    inflect_pos_key,
    run_lemma_enrichment,
    side_jobs_need_retry,
)
from tests.inflection_fixtures import checked_slot_inflection
from app.lsp.registry import get_manifest
from app.services.card_jobs import (
    STATUS_LEARNABLE,
    STATUS_PREPARING,
    _apply_enrich_retry,
    _entry_has_paid_content,
    content_is_complete,
    content_is_learnable,
)


def _core_payload(lemma="hablar", pos="verb"):
    return {
        "lemma": lemma,
        "pos": pos,
        "ipa": "aˈβlaɾ",
        "meanings": [
            {
                "gloss_l1": "mówić",
                "synonyms_l1": [],
                "usages": [],
                "examples": [
                    {"l2": "Hablo español.", "l1": "Mówię po hiszpańsku.", "cefr": "A2"},
                    {"l2": "Hablamos del tema.", "l1": "Rozmawiamy o temacie.", "cefr": "B2"},
                    {"l2": "No cabe duda.", "l1": "Nie ulega wątpliwości.", "cefr": "C2"},
                ],
            }
        ],
        "synonyms_l2": [],
        "antonyms_l2": [],
        "word_family_l2": [],
    }


def _meanings_payload(lemma="hablar", pos="verb", gloss="mówić"):
    return {
        "lemma": lemma,
        "pos": pos,
        "meanings": [{"gloss_l1": gloss}],
    }


def _patch_meanings_finish(monkeypatch, enrich_mod, *, core_fn=None, meanings_fn=None, finish_fn=None):
    """Stare testy patchowały `_fetch_core_with_examples` — teraz meanings+finish."""

    async def _default_meanings(llm, profile, lemma, pos, *, gloss_hint=None):
        if core_fn is not None:
            core = await core_fn(llm, profile, lemma, pos, gloss_hint=gloss_hint)
            return {
                "lemma": core.get("lemma") or lemma,
                "pos": core.get("pos") or pos,
                "meanings": [
                    {"gloss_l1": m.get("gloss_l1")}
                    for m in (core.get("meanings") or [])
                    if isinstance(m, dict)
                ],
            }
        return _meanings_payload(lemma=lemma, pos=pos)

    async def _default_finish(llm, profile, lemma, pos, locked_meanings):
        if core_fn is not None:
            core = await core_fn(llm, profile, lemma, pos, gloss_hint=None)
        else:
            core = _core_payload(lemma=lemma, pos=pos)
        locked = [
            str(m.get("gloss_l1") or "").strip()
            for m in locked_meanings
            if isinstance(m, dict) and str(m.get("gloss_l1") or "").strip()
        ] or ["mówić"]
        src = [m for m in (core.get("meanings") or []) if isinstance(m, dict)]
        meanings = []
        for i, gloss in enumerate(locked):
            base = dict(src[min(i, len(src) - 1)]) if src else {
                "gloss_l1": gloss,
                "examples": [
                    {"l2": "a", "l1": "b", "cefr": "A2"},
                    {"l2": "c", "l1": "d", "cefr": "B2"},
                    {"l2": "e", "l1": "f", "cefr": "C2"},
                ],
                "usages": [],
            }
            base["gloss_l1"] = gloss
            meanings.append(base)
        out = dict(core)
        out["lemma"] = lemma
        out["pos"] = pos
        out["meanings"] = meanings
        return out

    monkeypatch.setattr(enrich_mod, "_fetch_meanings", meanings_fn or _default_meanings)
    monkeypatch.setattr(enrich_mod, "_fetch_study_finish", finish_fn or _default_finish)


def _similar(n: int = 12) -> list[dict]:
    return [{"lemma": f"w{i}", "pos": "verb", "gloss_l1": f"g{i}"} for i in range(n)]


def _profile():
    return SimpleNamespace(app_lang="pl", learning_lang="es", cefr_level="A2")


def test_side_jobs_stable_when_pos_matches():
    assert side_jobs_need_retry("hablar", "verb", "hablar", "verb") == (False, False)
    assert side_jobs_need_retry("el gato", "noun", "gato", "noun") == (False, False)


def test_side_jobs_retry_on_pos_change():
    assert side_jobs_need_retry("play", "noun", "play", "verb") == (True, True)


def test_side_jobs_retry_when_lookup_pos_unknown():
    retry_similar, retry_inflection = side_jobs_need_retry("hablar", None, "hablar", "verb")
    assert retry_similar is True
    assert retry_inflection is True


def test_side_jobs_retry_when_inflection_identity_changes():
    assert side_jobs_need_retry(
        "la red social", "phrase", "red social", "phrase", learning_lang="es"
    ) == (False, True)
    assert side_jobs_need_retry(
        "play", "verb", "play", "phrase", learning_lang="en"
    ) == (True, True)
    assert side_jobs_need_retry(
        "hablar", "verb", "comer", "verb", learning_lang="es"
    ) == (True, True)


def test_content_is_learnable_without_similar_or_inflection():
    content = {
        "schema_version": "vocabulario.card.v1",
        "pos": "verb",
        "meanings": [{"gloss_l1": "mówić", "examples": [{"l2": "a", "l1": "b"}]}],
        "similar_words": [],
    }
    assert content_is_learnable(content)
    assert not content_is_complete(content)
    assert not _entry_has_paid_content(SimpleNamespace(content=content))


def test_assemble_normalizes_stem_change_note():
    core = _core_payload("pensar", "verb")
    core["headword_note"] = "e:ie"
    card = assemble_core_card(_profile(), "pensar", "verb", core)
    assert card["headword_note"] == "(e>ie)"


def test_assemble_drops_regular_headword_note():
    core = _core_payload()
    core["headword_note"] = "regular"
    card = assemble_core_card(_profile(), "hablar", "verb", core)
    assert card["headword_note"] is None


def test_content_complete_phrase_needs_inflection_and_similar():
    content = {
        "schema_version": "vocabulario.card.v1",
        "entry_kind": "lemma",
        "lemma": "pagar a plazos",
        "language": "es",
        "pos": "phrase",
        "meanings": [{"gloss_l1": "płacić na raty", "examples": [{"l2": "a", "l1": "b"}]}],
        "similar_words": [],
        "conjugation": {"presente": {"yo": "pago a plazos"}},
    }
    assert not content_is_complete(content)
    content["similar_words"] = _similar(MIN_SIMILAR_FOR_QUIZ)
    for item in content["similar_words"]:
        item["pos"] = "phrase"
    assert content_is_learnable(content)
    assert not content_is_complete(content)


def test_content_complete_noun_phrase_with_article_without_inflection():
    """la/el + rzeczownik: LSP nie odmienia — karta jest gotowa bez koniugacji."""
    content = {
        "schema_version": "vocabulario.card.v1",
        "entry_kind": "lemma",
        "lemma": "la red social",
        "language": "es",
        "pos": "phrase",
        "meanings": [
            {
                "gloss_l1": "sieć społecznościowa",
                "examples": [{"l2": "Uso una red social.", "l1": "Używam sieci.", "cefr": "A2"}],
            }
        ],
        "similar_words": [
            {"lemma": f"la red {i}", "pos": "phrase", "gloss_l1": f"g{i}"}
            for i in range(MIN_SIMILAR_FOR_QUIZ)
        ],
        "conjugation": None,
        "inflection": None,
    }
    assert content_is_learnable(content)
    assert content_is_complete(content)
    assert _entry_has_paid_content(SimpleNamespace(content=content))


def test_content_complete_verbal_phrase_without_article_needs_inflection():
    content = {
        "schema_version": "vocabulario.card.v1",
        "entry_kind": "lemma",
        "lemma": "pagar a plazos",
        "language": "es",
        "pos": "phrase",
        "meanings": [{"gloss_l1": "płacić na raty", "examples": [{"l2": "a", "l1": "b"}]}],
        "similar_words": [],
        "conjugation": None,
        "inflection": None,
    }
    assert content_is_learnable(content)
    assert not content_is_complete(content)


def test_content_complete_verb_needs_inflection_and_similar():
    content = {
        "schema_version": "vocabulario.card.v1",
        "pos": "verb",
        "meanings": [{"gloss_l1": "mówić", "examples": [{"l2": "a", "l1": "b"}]}],
        "similar_words": _similar(MIN_SIMILAR_FOR_QUIZ),
        "conjugation": {"present": ["hablo"]},
    }
    assert content_is_complete(content)


def _noun_card(lemma: str, gloss: str, *, language: str = "es") -> dict:
    return {
        "schema_version": "vocabulario.card.v1",
        "lemma": lemma,
        "language": language,
        "pos": "noun",
        "meanings": [{"gloss_l1": gloss, "examples": [{"l2": "a", "l1": "b"}]}],
        "similar_words": _similar(MIN_SIMILAR_FOR_QUIZ),
    }


def test_content_complete_noun_requires_a_checked_grid_when_the_language_inflects():
    content = _noun_card("la botella", "butelka")
    content["inflection"] = {
        "verbs": None,
        "nouns": {"singular": "la botella", "plural": "las botellas"},
        "adjectives": None,
    }
    assert not content_is_complete(content, learning_lang="es")
    content["inflection"] = None
    assert not content_is_complete(content, learning_lang="es")
    content["inflection"] = checked_slot_inflection(
        language="es", lemma="la botella", pos="noun", glosses=["butelka"]
    )
    assert content_is_complete(content, learning_lang="es")

    invariant = _noun_card("猫", "kot", language="ja")
    assert content_is_complete(invariant, learning_lang="ja")


def test_content_complete_adj_requires_a_checked_grid():
    content = {
        "schema_version": "vocabulario.card.v1",
        "lemma": "cariñoso",
        "language": "es",
        "pos": "adj",
        "meanings": [{"gloss_l1": "czuły", "examples": [{"l2": "a", "l1": "b"}]}],
        "similar_words": _similar(MIN_SIMILAR_FOR_QUIZ),
        "inflection": {
            "verbs": None,
            "nouns": None,
            "adjectives": {"forms": {"m_sg": "cariñoso"}},
        },
    }
    assert not content_is_complete(content, learning_lang="es")
    content["inflection"] = None
    assert not content_is_complete(content, learning_lang="es")
    content["inflection"] = checked_slot_inflection(
        language="es", lemma="cariñoso", pos="adj", glosses=["czuły"]
    )
    assert content_is_complete(content, learning_lang="es")


def test_assemble_keeps_spanish_noun_article_when_llm_returns_stem():
    core = _core_payload(lemma="cerrajero", pos="noun")
    card = assemble_core_card(_profile(), "el cerrajero", "noun", core)
    assert card["lemma"] == "el cerrajero"


def test_assemble_promotes_article_from_llm_when_lookup_is_bare():
    core = _core_payload(lemma="el cerrajero", pos="noun")
    card = assemble_core_card(_profile(), "cerrajero", "noun", core)
    assert card["lemma"] == "el cerrajero"


def test_guard_keeps_article_when_llm_returns_stem():
    from types import SimpleNamespace

    from app.services.card_jobs import _guard_enrichment_lemma

    card = SimpleNamespace(lemma_l2="el cerrajero", pos="noun")
    pinned = _guard_enrichment_lemma(
        card,
        {
            "schema_version": "vocabulario.card.v1",
            "lemma": "cerrajero",
            "pos": "noun",
            "language": "es",
        },
    )
    assert pinned["lemma"] == "el cerrajero"


def test_select_live_card_treats_article_variant_as_same_word():
    from types import SimpleNamespace

    from app.services.word_lists import select_live_card_for_lemma

    existing = SimpleNamespace(lemma_l2="el cerrajero", pos="noun")
    assert select_live_card_for_lemma([existing], "cerrajero", "noun") is existing
    assert select_live_card_for_lemma([existing], "el cerrajero", "noun") is existing
    assert select_live_card_for_lemma([existing], "cerrajero", "verb") is None


def test_assemble_core_keeps_lookup_lemma_not_translation():
    core = _core_payload(lemma="do something gradually", pos="verb")
    card = assemble_core_card(_profile(), "ir haciendo algo", "construction", core)
    assert card["lemma"] == "ir haciendo algo"
    assert card["pos"] == "construction"
    assert card["entry_kind"] == "lemma"


def test_guard_pins_lemma_on_lemma_path_and_raises_on_adaptive():
    from app.services.card_jobs import _guard_enrichment_lemma

    lemma_card = SimpleNamespace(lemma_l2="ir haciendo algo", pos="verb")
    pinned = _guard_enrichment_lemma(
        lemma_card,
        {"schema_version": "vocabulario.card.v1", "lemma": "do something gradually", "pos": "verb"},
    )
    assert pinned["lemma"] == "ir haciendo algo"

    adaptive_card = SimpleNamespace(lemma_l2="ir a hacer algo", pos="construction")
    try:
        _guard_enrichment_lemma(
            adaptive_card,
            {
                "schema_version": "vocabulario.adaptive.v1",
                "entry_kind": "construction",
                "lemma": "going to do something",
            },
        )
    except ValueError as exc:
        assert "adaptive_lemma_mismatch" in str(exc)
    else:
        raise AssertionError("expected adaptive_lemma_mismatch")


async def _fake_related(llm, profile, lemma, pos, *, gloss_hint=None):
    return {
        "synonyms_l2": [],
        "antonyms_l2": [],
        "word_family_l2": [],
        "associations_l2": [],
    }


@pytest.mark.asyncio
@pytest.mark.parametrize("learning_lang", sorted(SUPPORTED_L2_LANGS))
@pytest.mark.parametrize("pos", ["noun", "adj", "verb"])
async def test_inflection_model_calls_for_first_run_and_retry(
    monkeypatch, learning_lang, pos
):
    from app.lsp import enrichment as enrich_mod

    requires_model = inflect_pos_key(
        pos, lemma="testword", learning_lang=learning_lang
    ) is not None
    profile = SimpleNamespace(app_lang="pl", learning_lang=learning_lang, cefr_level="A2")
    non_finite = get_manifest(learning_lang).non_finite_keys()[0]
    form = "する" if learning_lang == "ja" else "test-form"
    llm = SimpleNamespace(
        generate_lsp_inflection=AsyncMock(
            return_value={"verbs": {"non_finite": {non_finite: form}}}
        ),
        generate_lsp_inflection_gaps=AsyncMock(return_value={"forms": {}}),
    )

    async def fake_similar(llm, profile, lemma, pos):
        return _similar()

    _patch_meanings_finish(monkeypatch, enrich_mod)
    monkeypatch.setattr(enrich_mod, "_fetch_related_part", _fake_related)
    monkeypatch.setattr(enrich_mod, "fetch_similar_words", fake_similar)

    result = await run_lemma_enrichment(profile, "testword", pos, llm=llm)
    assert content_is_learnable(result)
    assert llm.generate_lsp_inflection.await_count == int(requires_model)
    if not requires_model:
        assert content_is_complete(result, learning_lang=learning_lang)
        assert result["inflection"] is None
        assert result["conjugation"] is None
        assert result["inflection_status"] == "not_applicable"
    else:
        assert not content_is_complete(result, learning_lang=learning_lang)
        assert result.get("inflection_status") != "not_applicable"
        if pos == "verb":
            assert result["inflection"]["verbs"]["non_finite"][non_finite] == form
        else:
            assert result["inflection"]["check"]["category"] == pos
            assert result["inflection"]["check"]["status"] != "complete"

    retried = await finish_side_jobs(profile, result, llm=llm)
    if not requires_model:
        assert llm.generate_lsp_inflection.await_count == 0
        assert llm.generate_lsp_inflection_gaps.await_count == 0
    elif pos == "verb":
        assert llm.generate_lsp_inflection.await_count == 1
        assert llm.generate_lsp_inflection_gaps.await_count == 1
    else:
        assert llm.generate_lsp_inflection.await_count == 2
        assert llm.generate_lsp_inflection_gaps.await_count == 0
    assert retried["meanings"] == result["meanings"]
    assert retried.get("inflection_status") == result.get("inflection_status")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("learning_lang", "pos"),
    [("es", "rzeczownik"), ("es", "adjective"), ("zh", "verbo"), ("vi", "verbo")],
)
async def test_inflection_aliases_follow_the_grid(learning_lang, pos):
    profile = SimpleNamespace(app_lang="pl", learning_lang=learning_lang)
    llm = SimpleNamespace(
        generate_lsp_inflection=AsyncMock(return_value={"forms": {}})
    )
    result = await fetch_lsp_inflection(llm, profile, "testword", pos)
    key = inflect_pos_key(pos, lemma="testword", learning_lang=learning_lang)
    if key is None:
        assert result == {}
        llm.generate_lsp_inflection.assert_not_awaited()
    else:
        llm.generate_lsp_inflection.assert_awaited()
        assert result["check"]["category"] == key
        assert result["check"]["source_mode"] == "full_ai"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("lookup_pos", "meanings_pos", "study_pos"),
    [
        ("noun", "verb", "verb"),
        ("verb", "noun", "noun"),
        ("noun", "noun", "verb"),
        ("verb", "verb", "noun"),
    ],
)
async def test_inflection_result_follows_pos_after_meanings_and_study(
    monkeypatch, lookup_pos, meanings_pos, study_pos
):
    from app.lsp import enrichment as enrich_mod

    llm = SimpleNamespace(
        generate_lsp_inflection=AsyncMock(
            return_value={"verbs": {"non_finite": {"gerundio": "test-form"}}}
        )
    )

    async def meanings(llm, profile, lemma, pos, *, gloss_hint=None):
        await asyncio.sleep(0.01)
        return _meanings_payload(lemma=lemma, pos=meanings_pos)

    async def finish(llm, profile, lemma, pos, locked_meanings):
        return _core_payload(lemma=lemma, pos=study_pos)

    async def fake_similar(llm, profile, lemma, pos):
        return _similar()

    _patch_meanings_finish(monkeypatch, enrich_mod, meanings_fn=meanings, finish_fn=finish)
    monkeypatch.setattr(enrich_mod, "_fetch_related_part", _fake_related)
    monkeypatch.setattr(enrich_mod, "fetch_similar_words", fake_similar)

    result = await run_lemma_enrichment(_profile(), "testword", lookup_pos, llm=llm)
    assert result["pos"] == study_pos
    calls = llm.generate_lsp_inflection.await_args_list
    same_grid = inflect_pos_key(meanings_pos, lemma="testword", learning_lang="es") == (
        inflect_pos_key(study_pos, lemma="testword", learning_lang="es")
    )
    assert calls
    assert len(calls) == 1 if same_grid else 1 <= len(calls) <= 2
    requested = calls[-1].kwargs["prompt_dynamic"].split("POS=", 1)[1].split(")", 1)[0]
    assert requested == study_pos
    assert "Card meanings (L1); meaning 0 is the primary table:\n  0. mówić" in (
        calls[-1].kwargs["prompt_dynamic"]
    )
    assert result.get("inflection_status") != "not_applicable"
    if study_pos == "noun":
        assert result["inflection"]["check"]["category"] == "noun"
        assert result["conjugation"] is None
    else:
        assert result["inflection"]["verbs"]["non_finite"]["gerundio"] == "test-form"


@pytest.mark.asyncio
@pytest.mark.parametrize("ignore_cancellation", [False, True])
async def test_obsolete_inflection_is_discarded_after_delayed_completion(
    monkeypatch, ignore_cancellation
):
    from app.lsp import enrichment as enrich_mod

    started = asyncio.Event()
    calls = {"n": 0}

    async def generate(*args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            started.set()
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                if not ignore_cancellation:
                    raise
                return {"verbs": {"non_finite": {"gerundio": "old-form"}}}
        return {
            "forms": {
                "nominative_singular": "testword",
                "nominative_plural": "testwords",
            },
            "features": {"gender": "masc"},
        }

    llm = SimpleNamespace(generate_lsp_inflection=AsyncMock(side_effect=generate))

    async def meanings(llm, profile, lemma, pos, *, gloss_hint=None):
        return _meanings_payload(lemma=lemma, pos="verb")

    async def finish(llm, profile, lemma, pos, locked_meanings):
        await started.wait()
        return _core_payload(lemma=lemma, pos="noun")

    async def fake_similar(llm, profile, lemma, pos):
        return _similar()

    _patch_meanings_finish(monkeypatch, enrich_mod, meanings_fn=meanings, finish_fn=finish)
    monkeypatch.setattr(enrich_mod, "_fetch_related_part", _fake_related)
    monkeypatch.setattr(enrich_mod, "fetch_similar_words", fake_similar)

    result = await asyncio.wait_for(
        run_lemma_enrichment(_profile(), "testword", "verb", llm=llm), timeout=1
    )
    assert result["pos"] == "noun"
    assert result["inflection"]["check"]["category"] == "noun"
    assert result["inflection"]["forms"]["nominative_singular"] == "testword"
    assert result["conjugation"] is None
    assert result.get("inflection_status") != "not_applicable"
    assert "old-form" not in str(result["inflection"])
    assert llm.generate_lsp_inflection.await_count == 2
    await finish_side_jobs(_profile(), result, llm=llm)
    assert llm.generate_lsp_inflection.await_count == 2


@pytest.mark.asyncio
async def test_study_is_delivered_before_obsolete_inflection_cancellation_finishes(monkeypatch):
    from app.lsp import enrichment as enrich_mod

    started = asyncio.Event()
    cancelling = asyncio.Event()
    release = asyncio.Event()
    study_delivered = asyncio.Event()
    calls = {"n": 0}

    async def generate(*args, **kwargs):
        calls["n"] += 1
        if calls["n"] > 1:
            return {
                "forms": {
                    "nominative_singular": "testword",
                    "nominative_plural": "testwords",
                }
            }
        started.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            cancelling.set()
            await release.wait()
            return {"verbs": {"non_finite": {"gerundio": "old-form"}}}

    async def meanings(llm, profile, lemma, pos, *, gloss_hint=None):
        return _meanings_payload(lemma=lemma, pos="verb")

    async def finish(llm, profile, lemma, pos, locked_meanings):
        await started.wait()
        return _core_payload(lemma=lemma, pos="noun")

    async def on_study(card):
        assert content_is_learnable(card)
        study_delivered.set()

    async def fake_similar(llm, profile, lemma, pos):
        return _similar()

    _patch_meanings_finish(monkeypatch, enrich_mod, meanings_fn=meanings, finish_fn=finish)
    monkeypatch.setattr(enrich_mod, "_fetch_related_part", _fake_related)
    monkeypatch.setattr(enrich_mod, "fetch_similar_words", fake_similar)
    llm = SimpleNamespace(generate_lsp_inflection=AsyncMock(side_effect=generate))
    task = asyncio.create_task(
        run_lemma_enrichment(_profile(), "testword", "verb", llm=llm, on_study=on_study)
    )
    try:
        await asyncio.wait_for(cancelling.wait(), timeout=1)
        await asyncio.wait_for(study_delivered.wait(), timeout=0.1)
    finally:
        release.set()
        result = await asyncio.wait_for(task, timeout=1)
    assert result["pos"] == "noun"
    assert result["inflection"]["check"]["category"] == "noun"
    assert result["inflection"]["forms"]["nominative_singular"] == "testword"
    assert result.get("inflection_status") != "not_applicable"
    assert "old-form" not in str(result["inflection"])


@pytest.mark.asyncio
@pytest.mark.parametrize("fails", [False, True])
async def test_stale_not_applicable_cannot_complete_required_verb(fails):
    content = {
        "schema_version": "vocabulario.card.v1",
        "lemma": "hablar",
        "language": "es",
        "pos": "verb",
        "meanings": [{"gloss_l1": "mówić", "examples": [{"l2": "a", "l1": "b"}]}],
        "similar_words": _similar(),
        "inflection_status": "not_applicable",
    }
    llm = SimpleNamespace(
        generate_lsp_inflection=AsyncMock(
            side_effect=TimeoutError("inflection timeout") if fails else None,
            return_value={"verbs": {"non_finite": {"gerundio": "hablando"}}},
        )
    )
    assert not content_is_complete(content)
    result = await finish_side_jobs(_profile(), content, llm=llm)
    llm.generate_lsp_inflection.assert_awaited_once()
    assert result.get("inflection_status") != "not_applicable"
    assert result["inflection"]["check"]["ai_error"] is fails
    assert not content_is_complete(result)


def test_checked_inflection_does_not_bypass_other_readiness_requirements():
    content = {
        "schema_version": "vocabulario.card.v1",
        "lemma": "botella",
        "language": "es",
        "pos": "noun",
        "meanings": [{"gloss_l1": "butelka", "examples": [{"l2": "a", "l1": "b"}]}],
        "similar_words": _similar(),
        "inflection_status": "not_applicable",
    }
    assert not content_is_complete(content, learning_lang="es")
    content["inflection"] = checked_slot_inflection(
        language="es", lemma="botella", pos="noun", glosses=["butelka"]
    )
    content.pop("inflection_status", None)
    assert content_is_complete(content, learning_lang="es")
    content["related_pending"] = True
    assert not content_is_complete(content, learning_lang="es")
    content.pop("related_pending")
    content["similar_words"] = _similar(MIN_SIMILAR_FOR_QUIZ - 1)
    assert not content_is_complete(content, learning_lang="es")
    content["meanings"][0]["examples"] = []
    assert not content_is_learnable(content)
    assert not content_is_complete(content, learning_lang="es")


def test_run_lemma_enrichment_fetches_similar_for_construction(monkeypatch):
    from app.lsp import enrichment as enrich_mod

    similar_calls: list[str] = []

    async def fake_core(llm, profile, lemma, pos, *, gloss_hint=None):
        return _core_payload(lemma=lemma, pos="verb")

    async def fake_similar(llm, profile, lemma, pos):
        similar_calls.append(str(pos))
        return _similar()

    async def fake_infl(llm, profile, lemma, pos, **kwargs):
        return {}

    _patch_meanings_finish(monkeypatch, enrich_mod, core_fn=fake_core)
    monkeypatch.setattr(enrich_mod, "_fetch_related_part", _fake_related)
    monkeypatch.setattr(enrich_mod, "fetch_similar_words", fake_similar)
    monkeypatch.setattr(enrich_mod, "fetch_lsp_inflection", fake_infl)

    asyncio.run(
        run_lemma_enrichment(
            _profile(), "ir a hacer algo", "construction", require_similar=True
        )
    )
    assert similar_calls == ["construction"]


def test_assemble_core_omits_similar_and_inflection():
    card = assemble_core_card(_profile(), "hablar", "verb", _core_payload())
    assert card["lemma"] == "hablar"
    assert card["pos"] == "verb"
    assert card["meanings"]
    assert card["similar_words"] == []
    assert card["inflection"] is None
    assert content_is_learnable(card)
    assert not content_is_complete(card)


def test_learnable_retry_stays_on_queue():
    card = SimpleNamespace(
        id=uuid4(),
        lemma_l2="hablar",
        enrichment_retry_count=0,
        enrichment_status=STATUS_LEARNABLE,
        enrichment_error=None,
        enrichment_retry_at=None,
        enrichment_auto_retry_used=False,
        enrichment_manual_triggered=False,
    )
    _apply_enrich_retry(card, RuntimeError("side_jobs_timeout"))
    assert card.enrichment_status == STATUS_LEARNABLE
    assert card.enrichment_status != STATUS_PREPARING
    assert card.enrichment_retry_at is not None


def test_core_callback_runs_before_slow_similar(monkeypatch):
    from app.lsp import enrichment as enrich_mod

    order: list[str] = []

    async def fake_core(llm, profile, lemma, pos, *, gloss_hint=None):
        order.append("core_start")
        await asyncio.sleep(0.02)
        order.append("core_done")
        return _core_payload()

    async def fake_similar(llm, profile, lemma, pos):
        order.append("similar_start")
        await asyncio.sleep(0.08)
        order.append("similar_done")
        return _similar()

    async def fake_infl(llm, profile, lemma, pos, **kwargs):
        order.append("infl_start")
        await asyncio.sleep(0.01)
        order.append("infl_done")
        return {"verbs": {"tenses": {"present": {}}}}

    _patch_meanings_finish(monkeypatch, enrich_mod, core_fn=fake_core)
    monkeypatch.setattr(enrich_mod, "_fetch_related_part", _fake_related)
    monkeypatch.setattr(enrich_mod, "fetch_similar_words", fake_similar)
    monkeypatch.setattr(enrich_mod, "fetch_lsp_inflection", fake_infl)

    async def on_study(card: dict):
        order.append("on_study")
        assert content_is_learnable(card)
        assert card["similar_words"] == []

    async def run():
        return await run_lemma_enrichment(
            _profile(),
            "hablar",
            "verb",
            on_study=on_study,
            require_similar=False,
        )

    result = asyncio.run(run())
    assert "on_study" in order
    assert order.index("on_study") < order.index("similar_done")
    assert "similar_start" in order
    assert "infl_start" in order
    assert len(result.get("similar_words") or []) >= MIN_SIMILAR_FOR_QUIZ


def test_pos_mismatch_refetches_similar(monkeypatch):
    from app.lsp import enrichment as enrich_mod

    similar_calls: list[str] = []

    async def fake_core(llm, profile, lemma, pos, *, gloss_hint=None):
        return _core_payload(lemma="play", pos="verb")

    async def fake_similar(llm, profile, lemma, pos):
        similar_calls.append(str(pos))
        return _similar()

    async def fake_infl(llm, profile, lemma, pos, **kwargs):
        return {"verbs": {"tenses": {"present": {}}}}

    _patch_meanings_finish(monkeypatch, enrich_mod, core_fn=fake_core)
    monkeypatch.setattr(enrich_mod, "_fetch_related_part", _fake_related)
    monkeypatch.setattr(enrich_mod, "fetch_similar_words", fake_similar)
    monkeypatch.setattr(enrich_mod, "fetch_lsp_inflection", fake_infl)

    asyncio.run(
        run_lemma_enrichment(_profile(), "play", "noun", require_similar=False)
    )
    assert "noun" in similar_calls
    assert "verb" in similar_calls


def test_has_required_inflection_treats_null_forms_as_missing():
    empty = {"verbs": {"tenses": None, "non_finite": None}}
    assert has_required_inflection(
        {"inflection": empty}, pos="phrase", lemma="de repente", learning_lang="es"
    ) is False
    assert not has_required_inflection(
        {"inflection": empty, "inflection_status": "not_applicable"},
        pos="phrase",
        lemma="de repente",
        learning_lang="es",
    ) is True
    assert has_required_inflection(
        {}, pos="phrase", lemma="la red social", learning_lang="es"
    ) is True
    assert has_required_inflection(
        {"inflection": empty}, pos="verb", lemma="enviar", learning_lang="es"
    ) is False


def _phrase_shell(lemma: str, pos: str = "phrase") -> dict:
    return {
        "lemma": lemma,
        "pos": pos,
        "language": "es",
        "meanings": [{"gloss_l1": "nagle", "examples": [{"l2": "a", "l1": "b"}]}],
        "similar_words": _similar(),
        "inflection": {"verbs": {"tenses": None, "non_finite": None}},
    }


def test_finish_side_jobs_calls_model_for_null_inflection(monkeypatch):
    from app.lsp import enrichment as enrich_mod

    calls: list[str] = []

    async def fake_infl(llm, profile, lemma, pos, **kwargs):
        calls.append(lemma)
        return {"verbs": {"tenses": None, "non_finite": None}}

    monkeypatch.setattr(enrich_mod, "fetch_lsp_inflection", fake_infl)
    result = asyncio.run(finish_side_jobs(_profile(), _phrase_shell("de repente"), llm=object()))
    assert calls == ["de repente"]
    assert result["inflection_status"] == "not_applicable"
    assert result["inflection"] is None
    assert result["conjugation"] is None


def test_finish_side_jobs_keeps_phrase_open_when_inflection_fails(monkeypatch):
    from app.lsp import enrichment as enrich_mod

    async def fake_infl(llm, profile, lemma, pos, **kwargs):
        raise RuntimeError("model down")

    monkeypatch.setattr(enrich_mod, "fetch_lsp_inflection", fake_infl)
    result = asyncio.run(finish_side_jobs(_profile(), _phrase_shell("de repente"), llm=object()))
    assert "inflection_status" not in result


def test_empty_verb_inflection_is_not_marked_inapplicable(monkeypatch):
    from app.lsp import enrichment as enrich_mod

    async def fake_infl(llm, profile, lemma, pos, **kwargs):
        return {"verbs": {"tenses": None, "non_finite": None}}

    monkeypatch.setattr(enrich_mod, "fetch_lsp_inflection", fake_infl)
    result = asyncio.run(
        finish_side_jobs(_profile(), _phrase_shell("enviar", pos="verb"), llm=object())
    )
    assert result.get("inflection_status") != "not_applicable"


def test_run_lemma_marks_empty_phrase_not_applicable(monkeypatch):
    from app.lsp import enrichment as enrich_mod

    async def fake_core(llm, profile, lemma, pos, *, gloss_hint=None):
        return _core_payload(lemma=lemma, pos="phrase")

    async def fake_similar(llm, profile, lemma, pos):
        return _similar()

    async def fake_infl(llm, profile, lemma, pos, **kwargs):
        return {}

    async def fake_fill(llm, core, lang):
        return None

    _patch_meanings_finish(monkeypatch, enrich_mod, core_fn=fake_core)
    monkeypatch.setattr(enrich_mod, "_fetch_related_part", _fake_related)
    monkeypatch.setattr(enrich_mod, "fetch_similar_words", fake_similar)
    monkeypatch.setattr(enrich_mod, "fetch_lsp_inflection", fake_infl)
    monkeypatch.setattr(
        "app.services.related_articles.fill_related_articles_on_core", fake_fill
    )
    result = asyncio.run(
        run_lemma_enrichment(
            _profile(), "de repente", "phrase", require_similar=False
        )
    )
    assert result["inflection_status"] == "not_applicable"
    assert result["inflection"] is None


def test_related_pending_blocks_complete():
    from app.lsp.enrichment import _guard_full_inflection
    from app.services import inflection_check as icheck

    fields = icheck.verb_fields(get_manifest("es"))
    values = {key: f"form-{index}" for index, key in enumerate(fields.fields)}
    inflection = _guard_full_inflection(
        {"verbs": icheck.verbs_from_values(fields, values)},
        "es", "hablar", "verb", meaning_context=["mówić"],
    )
    content = {
        "schema_version": "vocabulario.card.v1",
        "pos": "verb",
        "lemma": "hablar",
        "language": "es",
        "meanings": [{"gloss_l1": "mówić", "examples": [{"l2": "a", "l1": "b"}]}],
        "similar_words": _similar(),
        "inflection": inflection,
        "related_pending": True,
    }
    assert content_is_learnable(content)
    assert not content_is_complete(content, learning_lang="es")
    content.pop("related_pending")
    assert content_is_complete(content, learning_lang="es")


def test_related_before_study_merges_without_pending(monkeypatch):
    from app.lsp import enrichment as enrich_mod

    events: list[str] = []

    async def fake_core(llm, profile, lemma, pos, *, gloss_hint=None):
        await asyncio.sleep(0.05)
        return _core_payload()

    async def fake_related(llm, profile, lemma, pos, *, gloss_hint=None):
        events.append("related_done")
        return {
            "synonyms_l2": [
                {"lemma": "decir", "pos": "verb", "article": None, "gloss_l1": "mówić"}
            ],
            "antonyms_l2": [],
            "word_family_l2": [],
            "associations_l2": [],
        }

    async def fake_similar(llm, profile, lemma, pos):
        return _similar()

    async def fake_infl(llm, profile, lemma, pos, **kwargs):
        return {"verbs": {"tenses": {"present": {}}}}

    _patch_meanings_finish(monkeypatch, enrich_mod, core_fn=fake_core)
    monkeypatch.setattr(enrich_mod, "_fetch_related_part", fake_related)
    monkeypatch.setattr(enrich_mod, "fetch_similar_words", fake_similar)
    monkeypatch.setattr(enrich_mod, "fetch_lsp_inflection", fake_infl)

    async def on_study(card: dict):
        events.append("on_study")
        assert card.get("related_pending") is not True
        assert card.get("synonyms_l2")

    result = asyncio.run(
        run_lemma_enrichment(
            _profile(), "hablar", "verb", on_study=on_study, require_similar=False
        )
    )
    assert events.index("related_done") < events.index("on_study")
    assert "related_pending" not in result or result.get("related_pending") is not True
    assert result["synonyms_l2"]


def test_related_failure_keeps_pending(monkeypatch):
    from app.lsp import enrichment as enrich_mod

    async def fake_core(llm, profile, lemma, pos, *, gloss_hint=None):
        return _core_payload()

    async def fake_related(llm, profile, lemma, pos, *, gloss_hint=None):
        raise RuntimeError("related down")

    async def fake_similar(llm, profile, lemma, pos):
        return _similar()

    async def fake_infl(llm, profile, lemma, pos, **kwargs):
        return {"verbs": {"tenses": {"present": {}}}}

    _patch_meanings_finish(monkeypatch, enrich_mod, core_fn=fake_core)
    monkeypatch.setattr(enrich_mod, "_fetch_related_part", fake_related)
    monkeypatch.setattr(enrich_mod, "fetch_similar_words", fake_similar)
    monkeypatch.setattr(enrich_mod, "fetch_lsp_inflection", fake_infl)

    result = asyncio.run(
        run_lemma_enrichment(_profile(), "hablar", "verb", require_similar=False)
    )
    assert result.get("related_pending") is True
    assert content_is_learnable(result)
    assert not content_is_complete(result, learning_lang="es")
