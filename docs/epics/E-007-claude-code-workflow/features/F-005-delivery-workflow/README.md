# E-007/F-005 · Proces dostarczania zmian i review w CI

**Status:** `draft` · **Epic:** [E-007](../../README.md)

## Problem

Nie ma uzgodnionej kolejności kroków od taska do scalonego PR przy pracy z agentami. Plany nie są zapisywane, kontrole są uruchamiane, gdy ktoś o nich pamięta, równoległa praca zderza się w jednej kopii roboczej, a PR nie pokazuje, jak zmiana została zweryfikowana.

## Rezultat

Każda zmiana przechodzi tę samą pętlę, a PR zawiera dowody.

## Pętla

| Krok | Jak | Dowód |
|---|---|---|
| 1 · Plan | Zacznij w trybie plan. Przeczytaj dokument taska (albo issue błędu przy małym błędzie) i kod; zaproponuj podejście, pliki, których dotyczy zmiana, i kontrole. Właściciel zatwierdza albo poprawia plan. | Podsumowanie planu dopisane do dokumentu taska albo opisu PR |
| 2 · Izolacja | Implementuj na osobnej gałęzi, w worktree (`claude --worktree <name>`), gdy działa inna sesja | Nazwa gałęzi według istniejącej konwencji (`feat/`, `fix/`, `docs/` + ID epica) |
| 3 · Implementacja | Małe commity; skille z [F-003](../F-003-project-skills/README.md); reset kontekstu (`/clear`) między niepowiązanymi taskami | Commity z trailerem `Co-Authored-By` dla agenta |
| 4 · Weryfikacja | Uruchom `ci_check.py` i właściwe kontrole Androida; przy poprawce błędu najpierw nieprzechodzący test; sprawdź strony renderowane na serwerze w przeglądarce, gdy zmienia się `public_web` lub `admin_ui`; warunek `/goal` określa definicję ukończenia taska | Komenda, wynik i środowisko w PR; zrzuty ekranu przy zmianach stron |
| 5 · Review | `/simplify`, potem macierz review poniżej; popraw albo uzasadnij każde ustalenie | Tabela ustaleń w PR: poprawione / nie dotyczy z powodem |
| 6 · PR | Otwórz PR z szablonem (albo przez `/ship`); działa CI; review Claude w GitHub Actions komentuje diff; `/steward` pilnuje CI, konfliktów i komentarzy | Wypełniony szablon PR; zielone CI |
| 7 · Scalenie | Wyłącznie decyzja człowieka | — |

## Definicja ukończenia z `/goal`

Każda sesja taska ustawia warunek `/goal` wyprowadzony z kryteriów akceptacji taska, co najmniej: wymagane kontrole przechodzą, dowody są zapisane w dokumencie taska, a status w dokumencie zgadza się z indeksem rodzica. Osobny model oceniający sprawdza warunek po każdej turze, więc „gotowe” nie jest deklaracją samego agenta.

## Macierz review

| Zmiana dotyczy | Review |
|---|---|
| Dowolnego kodu | `/code-review` i pasujące subagenty z [F-004](../F-004-specialised-subagents/README.md) |
| Uwierzytelniania, kont, usuwania kont, `public_web`, `admin_ui` | dodatkowo `/security-review` |
| Wywołań LLM lub promptów | dodatkowo `llm-cost-reviewer` |
| Manifestów LSP lub odmian | dodatkowo `lsp-linguist` |
| Bardzo dużych albo przekrojowych PR-ów (np. F-009 etap 4, integracja E-006) | dodatkowo Ultrareview albo workflow `pr-deep-review` ([F-011](../F-011-multi-agent-workflows/README.md)) |
| Konfiguracji zabezpieczeń: `.claude/settings.json`, `.claude/hooks/`, `.github/workflows/` | Review w CI: te pliki egzekwują zasady z [F-002](../F-002-guardrails-and-hooks/README.md) i są traktowane jak kod |
| Tylko dokumentacji, łącznie z definicjami skilli i agentów | `docs-steward`; bez review w CI |

## Review w CI

- Zainstaluj aplikację Claude GitHub App i dodaj workflow, który robi review PR-ów dotykających `backend/`, `android/`, `scripts/`, `.claude/settings.json`, `.claude/hooks/` lub `.github/workflows/`.
- PR-y zawierające tylko dokumentację celowo nie dostają review w CI. Obejmuje je `docs-steward` przed PR, deterministyczne kontrole z [F-009](../F-009-repository-cleanup/README.md) etap 1 przy każdym PR i cotygodniowy steward ([F-010](../F-010-repository-steward/README.md)).
- Workflow czyta `CLAUDE.md`, ma uprawnienia do repozytorium tylko do odczytu plus komentarze w PR i działa z ograniczoną liczbą tur i limitem czasu.
- **PR-y z forków:** automatyczne review działa tylko dla PR-ów, których gałąź źródłowa jest w tym repozytorium (`github.event.pull_request.head.repo.full_name == github.repository`). GitHub nie przekazuje sekretów do uruchomień `pull_request` z forków, a `pull_request_target` nie jest używany, bo wystawiłby poświadczenie uruchomieniu, które mogłoby wykonać kod, hooki lub ustawienia należące do PR. PR z forka sprawdza właściciel w lokalnej sesji, z zaufanej kopii roboczej.
- Poświadczenie jest przechowywane w sekretach repozytorium i współdzielone z [F-010](../F-010-repository-steward/README.md) (decyzja D-008): token OAuth subskrypcji Claude (`CLAUDE_CODE_OAUTH_TOKEN`, wygenerowany przez `claude setup-token`, przekazywany jako `claude_code_oauth_token`). Uruchomienia mają ograniczoną liczbę tur i limit czasu.
- Review Claude zastępuje review Copilota (decyzja D-007); plik instrukcji Copilota zostaje ograniczony do odesłania.
- Wzmianki `@claude` w issues i PR-ach są włączone dla pytań, analiz i komentarzy review, z tymi samymi uprawnieniami tylko do odczytu. Workflow działa tylko wtedy, gdy komentującym jest właściciel repozytorium: w publicznym repozytorium każdy może otworzyć issue, a otwarty wyzwalacz zużywałby poświadczenie. Implementacja z issue (wypchnięcie gałęzi i otwarcie PR) jest poza zakresem pierwszej wersji i odbywa się w lokalnych sesjach; osobny workflow z własnymi uprawnieniami (tylko push gałęzi, nigdy `main`, bez scalania, ograniczona liczba tur, wyzwalacz tylko dla właściciela) to dalszy krok uruchamiany warunkiem.

## Śledzenie pracy (decyzja D-018)

Każdy rodzaj pracy ma jedno źródło prawdy; nic nie jest śledzone ręcznie dwa razy.

| Praca | Źródło prawdy | Gdzie jest status |
|---|---|---|
| Epiki, feature'y, taski | `docs/epics/` | Nagłówek dokumentu i indeks rodzica ([zasady.md](../../../zasady.md)) |
| Błędy | GitHub Issues z szablonu błędu | Issue; zamyka je PR z `Fixes #N` |
| Raporty stewarda | GitHub Issues z etykietą `steward` | Issue ([F-010](../F-010-repository-steward/README.md)) |
| Praca w toku | Pull requesty | PR i jego CI |

**Tablica GitHub Projects** jest widokiem na issues i PR-y, wypełnianym przez wbudowane workflowy tablicy, a nie ręcznie:

| Kolumna | Zawartość | Przesuwa |
|---|---|---|
| Backlog | Nowe issues błędów | Automatyczne dodanie przy utworzeniu issue |
| Accepted | Błędy przyjęte do poprawy (etykieta `accepted`; nie `ready`, które zachowuje znaczenie z [zasady.md](../../../zasady.md)) | Właściciel (decyzja o przyjęciu) |
| In progress | Issues z połączonym PR | Połączenie PR z issue |
| In review | Otwarte PR-y | Automatyczne dodanie przy utworzeniu PR |
| Done | Zamknięte issues, scalone PR-y | Zamknięcie issue, scalenie PR |

Taski z `docs/epics/` nie dostają kart na tablicy: rejestr epików i indeksy feature'ów są ich tablicą, a task pojawia się na tablicy przez swój PR. Tytuły PR-ów zachowują dotychczasowy styl conventional commits, `type(scope): summary`. PR, który dostarcza jeden task, kończy tytuł jego pełnym ID, np. `feat(lsp): mapuj formy polskich rzeczowników (E-006/F-005/T-002)`, i podaje je w sekcji „Powiązany task” szablonu PR; PR na poziomie epica lub feature'a używa ID jako zakresu, jak w `docs(E-007): …`; poprawka błędu łączy swoje issue przez `Fixes #N`. Tablica pokazuje więc całą bieżącą pracę, a status planu zostaje tylko w repozytorium.

## Szablon PR

`.github/pull_request_template.md` z sekcjami: powiązany task (pełne ID), podsumowanie planu, uruchomione kontrole z wynikami, ustalenia z review i sposób ich rozwiązania, ryzyka i wycofanie zmiany oraz informacja, czy zmiana wymaga wdrożenia (tylko backend).

## Zakres

- Opisana pętla w `CLAUDE.md` (krótko) i w przewodniku po sposobie pracy ([F-008](../F-008-adoption-and-measurement/README.md)).
- Szablon PR, workflow review w GitHub Actions, wpis w `.gitignore` dla worktree.
- Tablica GitHub Projects z wbudowanymi workflowami, etykiety `bug`, `accepted` i `steward` oraz konwencja tytułów PR.

## Poza zakresem

- Automatyczne scalanie lub automatyczne zatwierdzanie.
- Jedno issue śledzące na każdy task. Przy jednym opiekunie dublowałoby status trzymany w dokumentach. Warunek ponownego rozpatrzenia: drugi stały współtwórca; ta zmiana wymaga też aktualizacji statusów w [zasady.md](../../../zasady.md).
- Uruchamianie agentów na produkcji.

## Kryteria akceptacji

1. Jeden kompletny task E-006 jest dostarczony przez wszystkie siedem kroków, a jego PR zawiera każdy element dowodów.
2. Review w CI publikuje komentarze w testowym PR, nie działa dla PR-ów zawierających tylko dokumentację i jest pomijane (a nie kończy się błędem) dla PR z forka.
3. Dwie sesje mogą pracować równolegle w osobnych worktree bez dotykania swoich plików.
4. Workflow review nie ma prawa zapisu do zawartości repozytorium i nie może scalać; komentarz `@claude` z konta innego niż właściciel nie uruchamia workflow.
5. PR dotykający usuwania konta pokazuje wynik `/security-review` w tabeli ustaleń.
6. Sesja taska kończy się dopiero, gdy jej model oceniający `/goal` potwierdzi definicję ukończenia.
7. Na tablicy nowe issue błędu pojawia się w kolumnie Backlog, przechodzi do In progress, gdy połączy się z nim PR, i do Done po scaleniu PR, bez ręcznego przesuwania poza Accepted.

## Weryfikacja

Linki do pilotażowego PR i testowego PR zapisane w tym README.

## Zależności

- **Start:** [E-007/F-001](../F-001-repository-foundation/README.md), [E-007/F-002](../F-002-guardrails-and-hooks/README.md).
- **Integracja:** [E-007/F-003](../F-003-project-skills/README.md), [E-007/F-004](../F-004-specialised-subagents/README.md).
- **Decyzje:** D-007 i D-008 w [epicu](../../README.md#decyzje).
