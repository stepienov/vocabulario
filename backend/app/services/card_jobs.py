"""Enrichment poza cyklem żądania.

Karta zapisuje się natychmiast ze statusem `pending`. Po rdzeniu leksykalnym
(znaczenia + przykłady) status idzie na `learnable` — karta jest w kolejce SRS.
Dystraktory i odmianę dociąga tło; dopiero pełna treść to `ready` i wpis
do wspólnego cache `lexical_entries`.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.schemas.similar_words import MIN_SIMILAR_FOR_QUIZ
from app.core.deps import lang_pair_key, normalize_text
from app.core.lemma_keys import cache_lookup_keys, canonical_lemma
from app.db.lifecycle import LifecycleBlocked, pin_lifecycle
from app.db.session import async_session_factory
from app.lsp.enrichment import (
    finish_side_jobs,
    has_required_inflection,
    normalize_inflection_status,
    run_lemma_enrichment,
)
from app.lsp.lang_utils import articles_for
from app.models import LanguageProfile, LearningCard, LexicalEntry, User
from app.services.ai_budget import AiBudgetExhausted, AiBudgetUnavailable
from app.services.app_log import log_event
from app.services.background import spawn_background
from app.services.distractors import in_learning_lemma, lemma_keys
from app.services.enrichment import enrich_adaptive_card_content, enrich_card_content
from app.services.lexical import LexicalService
from app.services.llm import ProviderRefusal
from app.services.llm_usage import bind_llm_usage_context
from app.services.pos_normalize import infer_gender_from_lemma, normalize_pos_bucket
from app.services.similar_words import ensure_similar_words
from app.services.word_families import attach_card_to_word_family, sync_word_family

logger = logging.getLogger(__name__)

STATUS_PENDING = "pending"
STATUS_PREPARING = "preparing"
STATUS_PREPARATION_PROBLEM = "prep_problem"
STATUS_LEARNABLE = "learnable"
STATUS_READY = "ready"
STATUS_FAILED = "failed"

# Cause of waiting, not a status: the card keeps pending/preparing/learnable while the AI cap is hit.
WAITING_BUDGET = "waiting_budget"
# Kolejka SRS / dashboard: nauka po rdzeniu, nie dopiero po pełnym słowniku.
STUDYABLE_STATUSES = (STATUS_READY, STATUS_LEARNABLE)

ADAPTIVE_ENTRY_KINDS = frozenset({"phrase", "construction", "sentence", "other"})


async def _log_enrich_pipeline(
    card: LearningCard,
    event: str,
    *,
    source: str,
    content: dict | None = None,
) -> None:
    data = content if content is not None else dict(card.content or {})
    family = data.get("word_family_l2") or []
    syn = data.get("synonyms_l2") or []
    user_id, profile_id, card_id = card.user_id, card.profile_id, card.id
    lemma, pos = card.lemma_l2, card.pos
    lookup_event_id = card.lookup_event_id
    enrichment_status = card.enrichment_status
    side_retries = int(getattr(card, "enrichment_side_retries", 0) or 0)
    spawn_background(
        lambda: log_event(
            level="info",
            category="enrichment",
            event=event,
            status="ok",
            user_id=user_id,
            profile_id=profile_id,
            entity_type="card",
            entity_id=str(card_id),
            message=event,
            payload={
                "lemma": lemma,
                "pos": pos,
                "family_len": len(family) if isinstance(family, list) else 0,
                "synonym_len": len(syn) if isinstance(syn, list) else 0,
                "source": source,
                "lookup_event_id": str(lookup_event_id) if lookup_event_id else None,
                "enrichment_status": enrichment_status,
                "side_retries": side_retries,
            },
        ),
        name="enrich_pipeline",
    )


def resolve_enrichment_entry_kind(content: dict | None, *, pos: str | None = None) -> str:
    """Lemma vs adaptive: entry_kind z content, a gdy brak — POS (import zapisywał construction bez kind)."""
    data = content or {}
    kind = str(data.get("entry_kind") or "").strip().lower()
    if kind == "lemma":
        # Lookup może mieć pos=phrase/construction, ale karta ma iść ścieżką lematu
        # (koniugacja zwrotu). Adaptive tylko przy jawnym entry_kind z importu.
        return "lemma"
    if kind in ADAPTIVE_ENTRY_KINDS:
        return kind
    pos_kind = str(data.get("pos") or pos or "").strip().lower()
    if pos_kind in ADAPTIVE_ENTRY_KINDS:
        return pos_kind
    return kind or "lemma"


_MAX_MANUAL_ENRICH_RETRIES = 3
_MAX_SIDE_RETRIES = 3
_AUTO_RETRY_DELAY = timedelta(minutes=15)

# Max kart wzbogacanych naraz. 9× równolegle = ~36 calli reasoning-modelu i lawina.
_ENRICH_CONCURRENCY = 3
_ENRICH_TIMEOUT_S = 120
_ENRICH_STALE_S = 45
_ENRICH_RESUME_BATCH = 40
_enrich_gate: asyncio.Semaphore | None = None
_claimed: set[UUID] = set()
_resume_lock = asyncio.Lock()


def _enrich_semaphore() -> asyncio.Semaphore:
    global _enrich_gate
    if _enrich_gate is None:
        _enrich_gate = asyncio.Semaphore(_ENRICH_CONCURRENCY)
    return _enrich_gate


def _card_lookup_resolved(card: LearningCard) -> bool:
    """Lookup w enrichment pomijamy, gdy karta ma już rozwiązany lemat (z UI / importu)."""
    if card.lexical_entry_id is not None:
        return True
    gloss = (card.gloss_primary or "").strip()
    pos = (card.pos or "").strip()
    return bool(gloss and pos)


def spawn_enrich(card_id: UUID, *, source_card_id: UUID | None = None) -> None:
    """Odpal enrichment w tle. Bezpieczne do wielokrotnego wołania."""
    if card_id in _claimed:
        return
    _claimed.add(card_id)
    task = asyncio.create_task(
        _run_claimed_enrich(card_id, source_card_id=source_card_id),
        name=f"enrich:{card_id}",
    )

    def _done(done: asyncio.Task) -> None:
        _claimed.discard(card_id)
        if done.cancelled():
            return
        exc = done.exception()
        if exc is not None:
            logger.error("enrich task %s died: %s", card_id, exc)

    task.add_done_callback(_done)


async def _mark_enrich_failed(card_id: UUID, error: str) -> None:
    try:
        async with async_session_factory() as db:
            card = (
                await db.execute(select(LearningCard).where(LearningCard.id == card_id))
            ).scalar_one_or_none()
            if card is None or card.enrichment_status in STUDYABLE_STATUSES:
                return
            _apply_enrich_retry(card, RuntimeError(error))
            await db.commit()
    except LifecycleBlocked:
        return
    except Exception:
        logger.exception("Nie udało się oznaczyć karty %s jako failed", card_id)


def _apply_enrich_retry(card: LearningCard, exc: BaseException) -> None:
    """Jeden auto-retry za 15 min, potem prep_problem; ręcznie max 3×.

    Learnable nie schodzi z kolejki — dociągamy tylko brakujące sekcje.
    """
    err = public_enrichment_error(exc)

    if isinstance(exc, (AiBudgetExhausted, AiBudgetUnavailable)):
        # Not the card's fault: no retry is spent and the status stays; maintenance resumes it
        # once the monthly cap has room again.
        card.enrichment_error = WAITING_BUDGET
        card.enrichment_retry_at = None
        logger.info("Enrichment karty %s czeka na budżet AI (%s)", card.id, card.lemma_l2)
        return

    if isinstance(exc, ProviderRefusal):
        # A refusal is a result: no automatic or manual retry, never learnable-with-content.
        card.enrichment_error = err
        card.enrichment_retry_at = None
        card.enrichment_manual_triggered = False
        card.enrichment_auto_retry_used = True
        if card.enrichment_status != STATUS_LEARNABLE:
            card.enrichment_status = STATUS_FAILED
        else:
            card.enrichment_side_retries = _MAX_SIDE_RETRIES
        logger.info("Enrichment karty %s odrzucony przez dostawcę (%s)", card.id, card.lemma_l2)
        return

    if card.enrichment_status == STATUS_LEARNABLE:
        card.enrichment_error = err
        retries = int(getattr(card, "enrichment_side_retries", 0) or 0) + 1
        card.enrichment_side_retries = retries
        if retries >= _MAX_SIDE_RETRIES:
            card.enrichment_retry_at = None
        else:
            card.enrichment_retry_at = datetime.now(UTC) + _AUTO_RETRY_DELAY
        if not bool(getattr(card, "enrichment_auto_retry_used", False)):
            card.enrichment_auto_retry_used = True
        logger.info(
            "Enrichment karty %s zostaje learnable; side-retry %s/%s (%s)",
            card.id,
            retries,
            _MAX_SIDE_RETRIES,
            card.lemma_l2,
        )
        return

    if bool(getattr(card, "enrichment_manual_triggered", False)):
        card.enrichment_manual_triggered = False
        card.enrichment_retry_count = int(card.enrichment_retry_count or 0) + 1
        card.enrichment_retry_at = None
        if card.enrichment_retry_count >= _MAX_MANUAL_ENRICH_RETRIES:
            card.enrichment_status = STATUS_FAILED
            card.enrichment_error = err
            logger.info(
                "Enrichment karty %s → failed po %s ręcznych próbach (%s)",
                card.id,
                card.enrichment_retry_count,
                card.lemma_l2,
            )
            return
        card.enrichment_status = STATUS_PREPARATION_PROBLEM
        card.enrichment_error = err
        logger.info(
            "Enrichment karty %s → prep_problem (manual %s/%s) (%s)",
            card.id,
            card.enrichment_retry_count,
            _MAX_MANUAL_ENRICH_RETRIES,
            card.lemma_l2,
        )
        return

    if not bool(getattr(card, "enrichment_auto_retry_used", False)):
        card.enrichment_auto_retry_used = True
        card.enrichment_status = STATUS_PREPARING
        card.enrichment_error = err
        card.enrichment_retry_at = datetime.now(UTC) + _AUTO_RETRY_DELAY
        logger.info(
            "Enrichment karty %s → preparing; auto-retry za %s (%s)",
            card.id,
            _AUTO_RETRY_DELAY,
            card.lemma_l2,
        )
        return

    card.enrichment_status = STATUS_PREPARATION_PROBLEM
    card.enrichment_error = err
    card.enrichment_retry_at = None
    logger.info(
        "Enrichment karty %s → prep_problem po auto-retry (%s)",
        card.id,
        card.lemma_l2,
    )


def _clear_enrich_retry(card: LearningCard) -> None:
    card.enrichment_retry_count = 0
    card.enrichment_retry_at = None
    card.enrichment_error = None
    card.enrichment_auto_retry_used = False
    card.enrichment_manual_triggered = False
    card.enrichment_side_retries = 0


async def request_manual_enrichment_retry(db: AsyncSession, card: LearningCard) -> None:
    """Użytkownik klika refresh — max 3 ręczne próby przed trwałym failed."""
    if card.enrichment_status != STATUS_PREPARATION_PROBLEM:
        raise ValueError("card_not_retryable")
    if int(card.enrichment_retry_count or 0) >= _MAX_MANUAL_ENRICH_RETRIES:
        raise ValueError("manual_retries_exhausted")
    card.enrichment_status = STATUS_PENDING
    card.enrichment_error = None
    card.enrichment_retry_at = None
    card.enrichment_manual_triggered = True
    if card._content is None:
        card._content = card.content
    card.lexical_entry_id = None
    card.lexical_entry = None
    await db.flush()
    spawn_enrich(card.id)


def build_pending_content(
    *,
    lemma: str,
    pos: str | None,
    gloss: str | None,
    learning_lang: str,
    entry_kind: str = "lemma",
    base_lemma: str | None = None,
    pattern: str | None = None,
) -> dict:
    """Minimalna treść karty z danych, które lookup zwrócił bez dodatkowego kosztu."""
    meanings = [{"gloss_l1": gloss, "synonyms_l1": [], "examples": [], "usages": []}] if gloss else []
    kind = (entry_kind or "lemma").strip().lower()
    base: dict = {
        "schema_version": "vocabulario.card.v1" if kind == "lemma" else "vocabulario.adaptive.v1",
        "entry_kind": kind,
        "lemma": lemma,
        "language": learning_lang,
        "pos": pos,
        "ipa": None,
        "meanings": meanings,
        "synonyms_l2": [],
        "antonyms_l2": [],
        "word_family_l2": [],
        "associations_l2": [],
        "similar_words": [],
        "inflection": None,
        "conjugation": None,
    }
    if kind != "lemma":
        base["pattern"] = pattern
        base["related_lemma"] = base_lemma
        base["source_import"] = {
            "gloss_hint": gloss,
            "base_lemma": base_lemma,
            "pattern": pattern,
        }
    return base


def _meanings_have_examples(content: dict) -> bool:
    meanings = content.get("meanings") or []
    if not meanings:
        return False
    return all(isinstance(m, dict) and m.get("examples") for m in meanings)


def content_is_learnable(content: dict | None) -> bool:
    """Można ćwiczyć fiszką / wpisywaniem: znaczenia z przykładami (bez similar/odmiany)."""
    if not content:
        return False
    return _meanings_have_examples(content)


def content_is_complete(content: dict | None, *, learning_lang: str | None = None) -> bool:
    """Pełna treść do cache: learnable + dystraktory (+ odmiana, gdy LSP jej chce).

    Ta sama reguła co ``finish_side_jobs`` / ``inflect_pos_key``: fraza z rodzajnikiem
    (la red social) nie dostaje koniugacji i jest kompletna bez niej. Werbalny zwrot
    bez rodzajnika (pagar a plazos) nadal wymaga odmiany.
    """
    if not content_is_learnable(content):
        return False
    assert content is not None
    if content.get("related_pending"):
        return False
    pos = str(content.get("pos") or "").strip().lower()
    lemma = str(content.get("lemma") or "")
    lang = learning_lang or str(content.get("language") or "")
    if content.get("schema_version") != "vocabulario.adaptive.v1":
        if not has_required_inflection(
            content, pos=pos, lemma=lemma, learning_lang=lang
        ):
            return False
    return len(content.get("similar_words") or []) >= MIN_SIMILAR_FOR_QUIZ


def lexical_lookup_variants(raw: str, learning_lang: str | None) -> set[str]:
    """el negocio / negocio / le rêve — te same klucze do cache."""
    articles = articles_for(learning_lang)
    variants = {normalize_text(v) for v in lemma_keys(raw, articles)}
    bare = ""
    for key in list(variants):
        parts = key.split()
        if len(parts) > 1:
            bare = " ".join(parts[1:])
            variants.add(bare)
        else:
            bare = key
    if bare:
        for art in ("el", "la", "los", "las", "le", "la", "les", "the"):
            variants.add(f"{art} {bare}")
    key = canonical_lemma(raw)
    if key:
        variants.add(key)
    return {v for v in variants if v}


def apply_lexical_keys(entry: LexicalEntry) -> None:
    entry.lemma_key_l2 = canonical_lemma(entry.lemma_l2) or None
    entry.lemma_key_l1 = canonical_lemma(entry.lemma_l1_primary) or None


def public_enrichment_error(exc: BaseException) -> str:
    """Nigdy nie pokazuj userowi raw OpenAI / billingu."""
    raw = str(exc)
    lowered = raw.lower()
    if any(
        tok in lowered
        for tok in (
            "insufficient_quota",
            "credit_balance",
            "you have no credits",
            "error code:",
            "rate limit",
            "429",
            "openai",
        )
    ):
        return "enrichment_unavailable"
    return raw[:500]


def _entry_has_paid_content(entry: LexicalEntry) -> bool:
    """Tylko pełna treść — samo similar_words / odmiana bez znaczeń nie wchodzi do cache."""
    content = dict(getattr(entry, "content", None) or {})
    content["lemma"] = content.get("lemma") or getattr(entry, "lemma_l2", None)
    content["pos"] = content.get("pos") or getattr(entry, "pos", None)
    language = str(getattr(entry, "lang_pair", "") or "").partition(">")[2] or None
    return content_is_complete(content, learning_lang=language)


def same_pos_bucket(left: str | None, right: str | None) -> bool:
    """True when both sides name the same POS, or one side is unknown."""
    a = normalize_pos_bucket(left)
    b = normalize_pos_bucket(right)
    if a == "unknown" or b == "unknown":
        return True
    return a == b


def same_headword(left: str | None, right: str | None) -> bool:
    """True when both sides are the same citation form (articles/punct ignored)."""
    a = canonical_lemma(left)
    b = canonical_lemma(right)
    return bool(a and b and a == b)


def pick_ready_entry(rows: list, pos: str | None, require_lemma: str | None = None):
    """Pick a cached lexical row. Never return a different POS than requested."""
    if not rows:
        return None
    pool = [e for e in rows if _entry_has_paid_content(e)]
    if not pool:
        return None
    if require_lemma:
        pool = [e for e in pool if same_headword(require_lemma, getattr(e, "lemma_l2", None))]
        if not pool:
            return None
    if not pos:
        return pool[0]
    want = normalize_pos_bucket(pos)
    if want == "unknown":
        return None
    for e in pool:
        content = getattr(e, "content", None) or {}
        entry_pos = None
        if isinstance(content, dict):
            entry_pos = content.get("pos")
        entry_pos = entry_pos or getattr(e, "pos", None)
        if normalize_pos_bucket(entry_pos) == want:
            return e
    return None


def _entry_matches_identity(
    lemma: str,
    pos: str | None,
    requested_content: dict | None,
    entry: LexicalEntry,
    learning_lang: str | None,
) -> bool:
    content = dict(entry.content or {})
    if not same_pos_bucket(pos, content.get("pos") or entry.pos):
        return False
    for headword in (entry.lemma_l2, content.get("lemma") or entry.lemma_l2):
        if not same_headword(lemma, headword):
            return False
        requested_gender = infer_gender_from_lemma(lemma, learning_lang or "")
        entry_gender = infer_gender_from_lemma(headword, learning_lang or "")
        if requested_gender and entry_gender and requested_gender != entry_gender:
            return False
    if requested_content and requested_content.get("entry_kind"):
        if resolve_enrichment_entry_kind(requested_content, pos=pos) != resolve_enrichment_entry_kind(
            content, pos=entry.pos
        ):
            return False
    return True


def entry_compatible_with_card(card: LearningCard, entry: LexicalEntry) -> bool:
    learning_lang = str(getattr(entry, "lang_pair", "") or "").partition(">")[2]
    return _entry_matches_identity(
        card.lemma_l2, card.pos, getattr(card, "content", None), entry, learning_lang
    )


async def find_ready_entry(
    db: AsyncSession,
    *,
    lang_pair: str,
    lemma: str,
    pos: str | None,
    learning_lang: str | None = None,
    gloss: str | None = None,
    require_l2: bool = False,
) -> LexicalEntry | None:
    """Szuka po kanonicznym kluczu L2 albo L1. Trafienie = zero OpenAI.

    ``require_l2=True`` (hydrate karty): tylko ten sam headword L2 — synonim
    z tym samym glossem (acabar/terminar → kończyć) nie może nadpisać lematu.
    """
    keys = cache_lookup_keys(lemma) if require_l2 else cache_lookup_keys(lemma, gloss)
    if not keys:
        return None
    match = or_(
        LexicalEntry.lemma_key_l2.in_(keys),
        LexicalEntry.lemma_key_l1.in_(keys),
    )
    stmt = select(LexicalEntry).where(LexicalEntry.lang_pair == lang_pair, match)
    rows = [e for e in (await db.execute(stmt)).scalars().all() if _entry_has_paid_content(e)]
    if not rows:
        # Stare wiersze sprzed backfillu kluczy — ostatnia siatka, nadal bez LLM.
        variants = lexical_lookup_variants(lemma, learning_lang)
        if gloss:
            variants |= lexical_lookup_variants(gloss, learning_lang)
        variants |= keys
        if variants:
            legacy = or_(
                func.lower(LexicalEntry.lemma_l2).in_(variants),
                func.lower(LexicalEntry.lemma_l1_primary).in_(variants),
            )
            legacy_rows = list(
                (
                    await db.execute(
                        select(LexicalEntry).where(LexicalEntry.lang_pair == lang_pair, legacy)
                    )
                ).scalars().all()
            )
            rows = [e for e in legacy_rows if _entry_has_paid_content(e)]
    if not rows:
        logger.info("lexical cache MISS pair=%s", lang_pair)
        spawn_background(
            lambda: log_event(
                level="info",
                category="enrichment",
                event="lexical_cache_miss",
                status="ok",
                message="cache miss",
                payload={
                    "lang_pair": lang_pair,
                    "keys": sorted(keys),
                    "lemma": lemma,
                    "gloss": gloss,
                },
            ),
            name="lexical_cache_miss",
        )
        return None
    if require_l2:
        matching = [
            entry
            for entry in rows
            if pick_ready_entry([entry], pos, require_lemma=lemma) is not None
            and _entry_matches_identity(lemma, pos, None, entry, learning_lang)
        ]
        hit = matching[0] if len(matching) == 1 else None
    else:
        hit = pick_ready_entry(rows, pos)
    if hit is None:
        logger.info(
            "lexical cache MISS pair=%s keys=%s lemma=%r pos=%r (wrong-POS only)",
            lang_pair,
            keys,
            lemma,
            pos,
        )
        return None
    logger.info(
        "lexical cache HIT pair=%s query=%r pos=%r → %r / %r",
        lang_pair,
        lemma,
        pos,
        hit.lemma_l2,
        hit.lemma_l1_primary,
    )
    return hit


async def hydrate_from_lexical_cache(
    db: AsyncSession,
    card: LearningCard,
    profile: LanguageProfile,
) -> bool:
    """Jeśli PG ma już gotową kartę — wstaw treść i READY. Zero LLM."""
    pair = lang_pair_key(profile.app_lang, profile.learning_lang)
    if card.lexical_entry_id is not None:
        pinned = (
            await db.execute(
                select(LexicalEntry).where(LexicalEntry.id == card.lexical_entry_id)
            )
        ).scalar_one_or_none()
        if (
            pinned is not None
            and pinned.lang_pair == pair
            and _entry_has_paid_content(pinned)
            and entry_compatible_with_card(card, pinned)
        ):
            try:
                async with db.begin_nested():
                    content = await sync_word_family(
                        db, profile, dict(pinned.content or {}), pinned
                    )
                    pinned.content = content
                    _apply_entry_to_card(card, pinned, profile)
                    pinned.usage_count = (pinned.usage_count or 0) + 1
                    await db.flush()
            except IntegrityError:
                return False
            await _log_enrich_pipeline(card, "enrich_cache_hit", source="cache")
            return True
        if card._content is None:
            raise LookupError("shared_card_content_unavailable")
        card.lexical_entry = None
        card.lexical_entry_id = None
    cached = await find_ready_entry(
        db,
        lang_pair=pair,
        lemma=card.lemma_l2,
        pos=card.pos,
        learning_lang=profile.learning_lang,
        require_l2=True,
    )
    if cached is None or not entry_compatible_with_card(card, cached):
        return False
    try:
        async with db.begin_nested():
            content = await sync_word_family(
                db, profile, dict(cached.content or {}), cached
            )
            cached.content = content
            _apply_entry_to_card(card, cached, profile)
            cached.usage_count = (cached.usage_count or 0) + 1
            await db.flush()
    except IntegrityError:
        # Unique (lemma, pos) — nie zatruwaj sesji importu. Karta zostaje pending.
        return False
    await _log_enrich_pipeline(card, "enrich_cache_hit", source="cache")
    return True


def _apply_entry_to_card(
    card: LearningCard,
    entry: LexicalEntry,
    profile: LanguageProfile,
) -> None:
    content = dict(entry.content or {})
    applied_pos = content.get("pos") or entry.pos
    if card.pos and applied_pos and not same_pos_bucket(card.pos, applied_pos):
        applied_pos = card.pos
        content["pos"] = card.pos
        card.lexical_entry = None
        card.lexical_entry_id = None
    else:
        card.lexical_entry = entry
        card.lexical_entry_id = entry.id
        card._content = None
    card.pos = applied_pos or card.pos
    meanings = content.get("meanings") or []
    card.gloss_primary = (
        meanings[0].get("gloss_l1") if meanings else None
    ) or entry.lemma_l1_primary or card.gloss_primary
    if same_headword(card.lemma_l2, entry.lemma_l2):
        from app.services.pos_normalize import prefer_citation_headword

        card.lemma_l2 = prefer_citation_headword(
            card.lemma_l2,
            entry.lemma_l2,
            pos=card.pos,
            learning_lang=profile.learning_lang,
        )
    if card.lexical_entry is None:
        card.content = content
    card.enrichment_status = STATUS_READY
    _clear_enrich_retry(card)


async def _find_ready_entry(
    db: AsyncSession,
    *,
    lang_pair: str,
    lemma: str,
    pos: str | None,
    learning_lang: str | None = None,
) -> LexicalEntry | None:
    return await find_ready_entry(
        db, lang_pair=lang_pair, lemma=lemma, pos=pos, learning_lang=learning_lang
    )


async def _store_lexical_entry(
    db: AsyncSession,
    profile: LanguageProfile,
    content: dict,
    *,
    user_id: UUID | None,
    requested_pos: str | None = None,
) -> tuple[dict, LexicalEntry | None]:
    """Zapisuje pełną kartę do wspólnego cache. Nie wołać z treścią niekompletną."""
    if not content_is_complete(content, learning_lang=profile.learning_lang):
        return content, None
    pair = lang_pair_key(profile.app_lang, profile.learning_lang)
    final_lemma = content.get("lemma")
    final_pos = content.get("pos") or requested_pos
    if requested_pos and final_pos and not same_pos_bucket(requested_pos, final_pos):
        content = dict(content)
        content["pos"] = requested_pos
        final_pos = requested_pos
    cached = await find_ready_entry(
        db,
        lang_pair=pair,
        lemma=final_lemma,
        pos=final_pos,
        learning_lang=profile.learning_lang,
        require_l2=True,
    )
    if cached is not None and not _entry_matches_identity(
        final_lemma, final_pos, content, cached, profile.learning_lang
    ):
        cached = None
    if cached is not None:
        cached.usage_count = (cached.usage_count or 0) + 1
        synced = await sync_word_family(db, profile, dict(cached.content or {}), cached)
        cached.content = synced
        return dict(cached.content), cached

    meanings = content.get("meanings") or []
    gloss = meanings[0].get("gloss_l1", "") if meanings else ""
    entry = LexicalEntry(
        lang_pair=pair,
        lemma_l2=final_lemma,
        lemma_l1_primary=gloss,
        pos=final_pos,
        cefr=profile.cefr_level,
        content=content,
        source="ai",
        created_by_user_id=user_id,
        usage_count=1,
    )
    apply_lexical_keys(entry)
    try:
        async with db.begin_nested():
            db.add(entry)
            await db.flush()
        synced = await sync_word_family(db, profile, content, entry)
        entry.content = synced
        return synced, entry
    except IntegrityError:
        existing = await find_ready_entry(
            db,
            lang_pair=pair,
            lemma=final_lemma,
            pos=final_pos,
            learning_lang=profile.learning_lang,
            require_l2=True,
        )
        if existing is not None and _entry_matches_identity(
            final_lemma, final_pos, content, existing, profile.learning_lang
        ):
            synced = await sync_word_family(
                db, profile, dict(existing.content or {}), existing
            )
            existing.content = synced
            return dict(existing.content), existing
        raise


async def _resolve_content(
    db: AsyncSession,
    profile: LanguageProfile,
    lemma: str,
    pos: str | None,
    *,
    user_id: UUID | None,
    gloss_hint: str | None = None,
) -> tuple[dict, LexicalEntry | None]:
    """Zwraca gotową treść — z bazy, jeśli ktoś już to słowo wzbogacił."""
    pair = lang_pair_key(profile.app_lang, profile.learning_lang)

    cached = await find_ready_entry(
        db,
        lang_pair=pair,
        lemma=lemma,
        pos=pos,
        learning_lang=profile.learning_lang,
        require_l2=True,
    )
    if cached is not None:
        cached.usage_count = (cached.usage_count or 0) + 1
        synced = await sync_word_family(db, profile, dict(cached.content or {}), cached)
        cached.content = synced
        return dict(cached.content), cached

    content = await enrich_card_content(profile, lemma, pos, gloss_hint=gloss_hint)
    content = await ensure_similar_words(
        content, profile, content.get("lemma") or lemma, content.get("pos") or pos
    )
    return await _store_lexical_entry(
        db, profile, content, user_id=user_id, requested_pos=pos
    )


async def enrich_card(card_id: UUID) -> None:
    """Zadanie w tle dla karty dodanej do nauki. Awaitowalne (testy)."""
    if card_id in _claimed:
        return
    _claimed.add(card_id)
    try:
        await _run_claimed_enrich(card_id)
    finally:
        _claimed.discard(card_id)


async def _hydrate_before_queue(
    card_id: UUID,
    source_card_id: UUID | None = None,
) -> bool:
    """Hydracja i rodzina przed semaforem. True = zadanie skończone."""
    async with async_session_factory() as db:
        card = (
            await db.execute(select(LearningCard).where(LearningCard.id == card_id))
        ).scalar_one_or_none()
        if card is None:
            return True
        if card.enrichment_status == STATUS_READY and content_is_complete(card.content):
            return True
        if card.enrichment_status == STATUS_FAILED:
            return True
        if card.enrichment_status == STATUS_PREPARATION_PROBLEM:
            return True
        if card.enrichment_status == STATUS_LEARNABLE:
            if int(card.enrichment_side_retries or 0) >= _MAX_SIDE_RETRIES:
                return True
            retry_at = card.enrichment_retry_at
            if retry_at is not None and retry_at > datetime.now(UTC):
                return True

        profile = (
            await db.execute(
                select(LanguageProfile).where(LanguageProfile.id == card.profile_id)
            )
        ).scalar_one_or_none()
        if profile is None:
            return True

        if not await hydrate_from_lexical_cache(db, card, profile):
            return False

        await db.commit()
        source = None
        if source_card_id is not None:
            source = (
                await db.execute(
                    select(LearningCard).where(
                        LearningCard.id == source_card_id,
                        LearningCard.user_id == card.user_id,
                        LearningCard.profile_id == card.profile_id,
                        LearningCard.deleted_at.is_(None),
                    )
                )
            ).scalar_one_or_none()
        await attach_card_to_word_family(db, profile, card, source_card=source)
        await db.commit()
        from app.services.push import notify_cards_ready

        await notify_cards_ready(db, card.user_id, card_id=card.id)
        return True


async def _import_queue_allows(card_id: UUID) -> tuple[bool, UUID | None, bool]:
    """(allowed, profile_id, is_import_card). Bramka kolejki importu."""
    from app.services.import_jobs import import_queue_head

    async with async_session_factory() as db:
        card = (
            await db.execute(select(LearningCard).where(LearningCard.id == card_id))
        ).scalar_one_or_none()
        if card is None or card.import_job_id is None:
            return True, (card.profile_id if card else None), False
        if card.enrichment_status != STATUS_PENDING:
            return True, card.profile_id, True
        head = await import_queue_head(db, card.profile_id)
        if head is None or head == card_id:
            return True, card.profile_id, True
        return False, card.profile_id, True


async def _run_claimed_enrich(
    card_id: UUID,
    *,
    source_card_id: UUID | None = None,
) -> None:
    passed_import_gate = False
    import_profile_id: UUID | None = None
    try:
        allowed, import_profile_id, is_import = await _import_queue_allows(card_id)
        if is_import and not allowed:
            return
        if await _hydrate_before_queue(card_id, source_card_id):
            if is_import and import_profile_id is not None:
                from app.services.import_jobs import spawn_next_import_card

                spawn_next_import_card(import_profile_id)
            return
        if is_import:
            passed_import_gate = True
        async with _enrich_semaphore():
            try:
                await asyncio.wait_for(
                    _enrich_card_unlocked(card_id, source_card_id=source_card_id),
                    timeout=_ENRICH_TIMEOUT_S,
                )
            except TimeoutError:
                logger.error(
                    "Enrichment timeout card=%s after %ss",
                    card_id,
                    _ENRICH_TIMEOUT_S,
                )
                async with async_session_factory() as db:
                    card = (
                        await db.execute(
                            select(LearningCard).where(LearningCard.id == card_id)
                        )
                    ).scalar_one_or_none()
                    if card is not None and card.enrichment_status != STATUS_READY:
                        _apply_enrich_retry(card, TimeoutError("enrichment_timeout"))
                        await db.commit()
    except asyncio.CancelledError:
        raise
    except LifecycleBlocked:
        return
    except Exception:
        logger.exception("Enrichment karty %s wywalił się", card_id)
        await _mark_enrich_failed(card_id, "enrichment_crash")
    finally:
        if passed_import_gate and import_profile_id is not None:
            async with async_session_factory() as db:
                card = (
                    await db.execute(
                        select(LearningCard.enrichment_status).where(
                            LearningCard.id == card_id
                        )
                    )
                ).scalar_one_or_none()
            if card is not None and card != STATUS_PENDING:
                from app.services.import_jobs import spawn_next_import_card

                spawn_next_import_card(import_profile_id)


async def _enrich_card_unlocked(
    card_id: UUID,
    *,
    source_card_id: UUID | None = None,
) -> None:
    async with async_session_factory() as db:
        card = (
            await db.execute(select(LearningCard).where(LearningCard.id == card_id))
        ).scalar_one_or_none()
        if card is None:
            return
        await pin_lifecycle(db, card.user_id)
        if card.enrichment_status == STATUS_READY and content_is_complete(card.content):
            return
        if card.enrichment_status == STATUS_FAILED:
            return
        if card.enrichment_status == STATUS_PREPARATION_PROBLEM:
            return
        if card.enrichment_status == STATUS_LEARNABLE:
            if int(card.enrichment_side_retries or 0) >= _MAX_SIDE_RETRIES:
                return
            retry_at = card.enrichment_retry_at
            if retry_at is not None and retry_at > datetime.now(UTC):
                return

        if card.enrichment_status not in STUDYABLE_STATUSES:
            card.enrichment_status = STATUS_PENDING
            await db.flush()

        profile = (
            await db.execute(
                select(LanguageProfile).where(LanguageProfile.id == card.profile_id)
            )
        ).scalar_one_or_none()
        if profile is None:
            return

        source = None
        if source_card_id is not None:
            source = (
                await db.execute(
                    select(LearningCard).where(
                        LearningCard.id == source_card_id,
                        LearningCard.user_id == card.user_id,
                        LearningCard.profile_id == card.profile_id,
                        LearningCard.deleted_at.is_(None),
                    )
                )
            ).scalar_one_or_none()

        user_id, profile_id = card.user_id, card.profile_id
        try:
            content0 = dict(card.content or {})
            if content_is_complete(content0, learning_lang=profile.learning_lang):
                await _persist_enrichment_result(
                    db, card, profile, content0, entry=None, notified=False
                )
                await attach_card_to_word_family(
                    db, profile, card, source_card=source
                )
                await db.commit()
                return

            bind_llm_usage_context(
                overwrite_operation=True,
                operation_id=uuid4(),
                operation_kind="lemma_enrich",
                lemma=card.lemma_l2,
                pos=card.pos,
                lang_pair=lang_pair_key(profile.app_lang, profile.learning_lang),
                card_id=card.id,
                user_id=card.user_id,
                profile_id=card.profile_id,
                lookup_event_id=card.lookup_event_id,
            )
            await _log_enrich_pipeline(card, "enrich_started", source="llm")

            if not _card_lookup_resolved(card):
                user = (
                    await db.execute(select(User).where(User.id == card.user_id))
                ).scalar_one_or_none()
                if user is not None:
                    resolved = await LexicalService(db).best_lookup_candidate(
                        user, card.profile_id, card.lemma_l2
                    )
                    resolved_lemma = (resolved or {}).get("lemma") if resolved else None
                    articles = articles_for(profile.learning_lang)
                    same_headword = bool(
                        resolved_lemma
                        and in_learning_lemma(
                            resolved_lemma,
                            lemma_keys(card.lemma_l2, articles),
                            articles,
                        )
                    )
                    if resolved and same_headword:
                        resolved_pos = resolved.get("pos")
                        if card.pos and resolved_pos and not same_pos_bucket(card.pos, resolved_pos):
                            resolved = None
                    if resolved and same_headword:
                        card.lemma_l2 = resolved_lemma or card.lemma_l2
                        card.pos = resolved.get("pos") or card.pos
                        card.gloss_primary = resolved.get("gloss") or card.gloss_primary
                        if resolved.get("lexical_entry_id"):
                            card.lexical_entry_id = UUID(resolved["lexical_entry_id"])
                        card.content = build_pending_content(
                            lemma=card.lemma_l2,
                            pos=card.pos,
                            gloss=card.gloss_primary,
                            learning_lang=profile.learning_lang,
                        )
                        content0 = dict(card.content or {})

            entry_kind = resolve_enrichment_entry_kind(content0, pos=card.pos)
            schema0 = content0.get("schema_version") or "vocabulario.card.v1"
            if schema0 == "vocabulario.adaptive.v1" or entry_kind in ADAPTIVE_ENTRY_KINDS:
                bind_llm_usage_context(
                    overwrite_operation=True,
                    operation_kind="adaptive_enrich",
                    lemma=card.lemma_l2,
                    pos=card.pos,
                    lookup_event_id=card.lookup_event_id,
                )
                src = content0.get("source_import") or {}
                content = await enrich_adaptive_card_content(
                    profile,
                    headword=card.lemma_l2,
                    entry_kind=entry_kind if entry_kind != "lemma" else "other",
                    gloss=card.gloss_primary or src.get("gloss_hint"),
                    pos=card.pos,
                    base_lemma=src.get("base_lemma") or content0.get("related_lemma"),
                    pattern=src.get("pattern") or content0.get("pattern"),
                )
                content = _guard_enrichment_lemma(card, content)
                await _persist_enrichment_result(
                    db, card, profile, content, entry=None, notified=False
                )
                await attach_card_to_word_family(
                    db, profile, card, source_card=source
                )
                await db.commit()
                return

            await _enrich_lemma_staged(
                db, card, profile, content0, source_card=source
            )
            return
        except asyncio.CancelledError:
            raise
        except LifecycleBlocked:
            await db.rollback()
            return
        except Exception as exc:
            logger.exception("Enrichment karty %s nie powiódł się", card_id)
            await db.rollback()
            await log_event(
                level="error",
                category="enrichment",
                event="enrichment_failed",
                status="error",
                user_id=user_id,
                profile_id=profile_id,
                entity_type="card",
                entity_id=str(card_id),
                message="enrichment failed",
                exc=exc,
            )
            card = await db.get(LearningCard, card_id, with_for_update=True)
            if card is None or card.deleted_at is not None or card.enrichment_status in (
                STATUS_READY, STATUS_FAILED, STATUS_PREPARATION_PROBLEM
            ):
                return
            retry_error = RuntimeError("enrichment_database_error") if isinstance(
                exc, SQLAlchemyError
            ) else exc
            _apply_enrich_retry(card, retry_error)
            await db.commit()
            return


def _guard_enrichment_lemma(card: LearningCard, content: dict) -> dict:
    """Hasło karty zostaje; LLM nie może podmienić go tłumaczeniem."""
    from app.services.pos_normalize import prefer_citation_headword

    content = dict(content)
    returned = content.get("lemma")
    if not card.lemma_l2:
        return content
    if not returned:
        content["lemma"] = card.lemma_l2
        return content
    if same_headword(returned, card.lemma_l2):
        content["lemma"] = prefer_citation_headword(
            card.lemma_l2,
            str(returned),
            pos=card.pos or content.get("pos"),
            learning_lang=str(content.get("language") or ""),
        )
        return content
    kind = resolve_enrichment_entry_kind(content, pos=card.pos)
    if kind in ADAPTIVE_ENTRY_KINDS or content.get("schema_version") == "vocabulario.adaptive.v1":
        raise ValueError("adaptive_lemma_mismatch")
    content["lemma"] = card.lemma_l2
    return content


def _apply_content_fields(card: LearningCard, content: dict) -> None:
    if card.lexical_entry is None or card._content is not None:
        content = _guard_enrichment_lemma(card, content)
        card.content = content
    else:
        content = dict(card.lexical_entry.content or {})
    meanings = content.get("meanings") or []
    card.pos = content.get("pos") or card.pos
    card.gloss_primary = (
        meanings[0].get("gloss_l1") if meanings else card.gloss_primary
    )


async def _persist_enrichment_result(
    db: AsyncSession,
    card: LearningCard,
    profile: LanguageProfile,
    content: dict,
    *,
    entry: LexicalEntry | None,
    notified: bool,
) -> None:
    """Zapisuje treść: ready+cache gdy kompletna, learnable gdy jest rdzeń."""
    from app.services.push import notify_cards_ready

    content = _guard_enrichment_lemma(card, content)
    if content.get("schema_version") != "vocabulario.adaptive.v1":
        content = normalize_inflection_status(
            content, pos=content.get("pos"), learning_lang=profile.learning_lang
        )
    if content_is_complete(content, learning_lang=profile.learning_lang):
        if entry is None:
            content, entry = await _store_lexical_entry(
                db, profile, content, user_id=card.user_id, requested_pos=card.pos
            )
        if entry is not None:
            card.lexical_entry = entry
            card.lexical_entry_id = entry.id
            card._content = None
        _apply_content_fields(card, content)
        card.enrichment_status = STATUS_READY
        _clear_enrich_retry(card)
        await db.commit()
        await _log_enrich_pipeline(card, "enrich_ready", source="llm", content=content)
        if not notified:
            await notify_cards_ready(db, card.user_id, card_id=card.id)
        return

    if content_is_learnable(content):
        content = await sync_word_family(db, profile, content, None)
        was_learnable = card.enrichment_status == STATUS_LEARNABLE
        unchanged = was_learnable and content == dict(card.content or {})
        retries = int(card.enrichment_side_retries or 0)
        if was_learnable:
            retries += 1
        now = datetime.now(UTC)
        if retries >= _MAX_SIDE_RETRIES:
            retry_at = None
        elif card.enrichment_retry_at is None or card.enrichment_retry_at <= now:
            retry_at = now + _AUTO_RETRY_DELAY
        else:
            retry_at = card.enrichment_retry_at
        if unchanged:
            kept_error = card.enrichment_error
            db.expunge(card)
            await db.execute(
                update(LearningCard)
                .where(LearningCard.id == card.id)
                .values(
                    enrichment_side_retries=retries,
                    enrichment_retry_at=retry_at,
                    enrichment_error=kept_error,
                    updated_at=LearningCard.updated_at,
                )
            )
            card.enrichment_status = STATUS_LEARNABLE
            card.enrichment_side_retries = retries
            card.enrichment_retry_at = retry_at
            card.enrichment_error = kept_error
            await db.commit()
            await _log_enrich_pipeline(
                card, "enrich_side_retry", source="llm", content=content
            )
            return
        _apply_content_fields(card, content)
        card.enrichment_status = STATUS_LEARNABLE
        card.enrichment_side_retries = retries
        card.enrichment_retry_at = retry_at
        await db.commit()
        await _log_enrich_pipeline(card, "enrich_ready", source="llm", content=content)
        if not notified:
            await notify_cards_ready(db, card.user_id, card_id=card.id)
        return

    raise ValueError("enrichment_core_incomplete")


async def _enrich_lemma_staged(
    db: AsyncSession,
    card: LearningCard,
    profile: LanguageProfile,
    content0: dict,
    *,
    source_card: LearningCard | None = None,
) -> None:
    """Nauka → learnable, powiązane doklejane, similar+odmiana → ready."""
    from app.services.push import notify_cards_ready

    notified = False
    family_attached = False

    if content_is_complete(content0, learning_lang=profile.learning_lang):
        await _persist_enrichment_result(
            db, card, profile, content0, entry=None, notified=False
        )
        await attach_card_to_word_family(db, profile, card, source_card=source_card)
        await db.commit()
        return

    if content_is_learnable(content0) and not content_is_complete(
        content0, learning_lang=profile.learning_lang
    ):
        content = await finish_side_jobs(profile, dict(content0))
        await _persist_enrichment_result(
            db,
            card,
            profile,
            content,
            entry=None,
            notified=card.enrichment_status == STATUS_LEARNABLE,
        )
        if content_is_complete(content, learning_lang=profile.learning_lang) or not content.get(
            "related_pending"
        ):
            await attach_card_to_word_family(db, profile, card, source_card=source_card)
            await db.commit()
        return

    async def on_meanings(meanings_card: dict) -> None:
        await db.refresh(card, with_for_update=True)
        meanings_card = await sync_word_family(db, profile, meanings_card, None)
        _apply_content_fields(card, meanings_card)
        # Glosy bez zdań — status zostaje pending/preparing (nie learnable).
        await db.commit()
        await notify_cards_ready(db, card.user_id, card_id=card.id)

    async def on_study(study_card: dict) -> None:
        nonlocal notified, family_attached
        if not content_is_learnable(study_card):
            return
        await db.refresh(card, with_for_update=True)
        study_card = await sync_word_family(db, profile, study_card, None)
        _apply_content_fields(card, study_card)
        card.enrichment_status = STATUS_LEARNABLE
        await db.commit()
        await notify_cards_ready(db, card.user_id, card_id=card.id)
        notified = True
        if card.import_job_id is not None:
            from app.services.import_jobs import spawn_next_import_card

            spawn_next_import_card(card.profile_id)
        if not study_card.get("related_pending"):
            await attach_card_to_word_family(
                db, profile, card, source_card=source_card
            )
            await db.commit()
            family_attached = True

    async def on_related(part: dict) -> None:
        nonlocal family_attached
        await db.refresh(card, with_for_update=True)
        content = dict(card.content or {})
        for key in ("synonyms_l2", "antonyms_l2", "word_family_l2", "associations_l2"):
            if key in part:
                content[key] = part[key]
        content.pop("related_pending", None)
        content = await sync_word_family(db, profile, content, None)
        _apply_content_fields(card, content)
        await db.commit()
        await attach_card_to_word_family(db, profile, card, source_card=source_card)
        await db.commit()
        family_attached = True

    content = await run_lemma_enrichment(
        profile,
        card.lemma_l2,
        card.pos,
        gloss_hint=card.gloss_primary,
        on_meanings=on_meanings,
        on_study=on_study,
        on_related=on_related,
        require_similar=False,
    )
    await _persist_enrichment_result(
        db, card, profile, content, entry=None, notified=notified
    )
    if not family_attached:
        await attach_card_to_word_family(db, profile, card, source_card=source_card)
        await db.commit()


async def resume_pending_enrichment(*, stale_only: bool = False) -> None:
    """Wznowienie pending/preparing/learnable. Failed nie jest retry'owany — backoff w preparing."""
    if _resume_lock.locked():
        return
    async with _resume_lock:
        try:
            await _resume_pending_enrichment(stale_only=stale_only)
        except asyncio.CancelledError:
            logger.info("Resume enrichment przerwany (shutdown/reload)")
            return


async def _resume_pending_enrichment(*, stale_only: bool = False) -> None:
    now = datetime.now(UTC)
    preparing_due = and_(
        LearningCard.enrichment_status == STATUS_PREPARING,
        LearningCard.enrichment_retry_at.isnot(None),
        LearningCard.enrichment_retry_at <= now,
    )
    learnable_due = and_(
        LearningCard.enrichment_status == STATUS_LEARNABLE,
        LearningCard.enrichment_side_retries < _MAX_SIDE_RETRIES,
        or_(
            LearningCard.enrichment_retry_at.is_(None),
            LearningCard.enrichment_retry_at <= now,
        ),
    )
    if stale_only:
        cutoff = datetime.now(UTC) - timedelta(seconds=_ENRICH_STALE_S)
        pending_stuck = and_(
            LearningCard.enrichment_status == STATUS_PENDING,
            LearningCard.updated_at < cutoff,
        )
        learnable_stuck = and_(
            learnable_due,
            LearningCard.updated_at < cutoff,
        )
        eligible = or_(pending_stuck, preparing_due, learnable_stuck)
    else:
        eligible = or_(
            LearningCard.enrichment_status == STATUS_PENDING,
            LearningCard.enrichment_status == STATUS_PREPARING,
            learnable_due,
        )
    stmt = (
        select(LearningCard.id)
        .where(
            LearningCard.deleted_at.is_(None),
            LearningCard.user_id.in_(select(User.id).where(User.account_status == "active")),
            or_(
                LearningCard.enrichment_error.is_(None),
                LearningCard.enrichment_error != WAITING_BUDGET,
            ),
            eligible,
        )
        .limit(_ENRICH_RESUME_BATCH)
    )
    async with async_session_factory() as db:
        rows = await db.execute(stmt)
        card_ids = [row[0] for row in rows.all()]
    spawned = 0
    for card_id in card_ids:
        if card_id in _claimed:
            continue
        spawn_enrich(card_id)
        spawned += 1
    if spawned:
        logger.info(
            "Wznawiam enrichment %s kart (max %s naraz)",
            spawned,
            _ENRICH_CONCURRENCY,
        )


async def resume_waiting_budget(limit: int = _ENRICH_RESUME_BATCH) -> int:
    """Wake cards parked by the AI cap; the caller checked that the cap has room."""
    async with async_session_factory() as db:
        ids = (
            await db.execute(
                select(LearningCard.id)
                .where(
                    LearningCard.deleted_at.is_(None),
                    LearningCard.enrichment_error == WAITING_BUDGET,
                    LearningCard.user_id.in_(
                        select(User.id).where(User.account_status == "active")
                    ),
                )
                .order_by(LearningCard.updated_at)
                .limit(limit)
            )
        ).scalars().all()
        if not ids:
            return 0
        await db.execute(
            update(LearningCard)
            .where(LearningCard.id.in_(ids))
            .values(enrichment_error=None)
        )
        await db.commit()
    for card_id in ids:
        if card_id not in _claimed:
            spawn_enrich(card_id)
    return len(ids)
