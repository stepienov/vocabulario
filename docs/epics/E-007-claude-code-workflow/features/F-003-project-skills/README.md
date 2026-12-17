# E-007/F-003 · Skille projektu

**Status:** `draft` · **Epic:** [E-007](../../README.md)

## Problem

Kilka wieloetapowych procedur powtarza się niemal w każdej sesji pracy i za każdym razem jest tłumaczonych od nowa. Gdy jakiś krok zostanie pominięty, wynik wygląda na skończony, ale nie jest: emulator nie łączy się z API, brakuje lokalizacji albo dokument taska łamie zasady numeracji.

Największą z tych procedur jest pisanie specyfikacji. [zasady.md](../../../zasady.md) wymagają wiele przed `ready`: wartości, zakresu, przepływów, UX, kontraktów technicznych z aktualnym stanem kodu, decyzji, zależności, mierzalnych kryteriów akceptacji i weryfikacji. Dziś opiekun pisze epiki, feature'y i taski ręcznie, choć większość treści pochodzi z czytania kodu i istniejących dokumentów. Błędy nie mają w ogóle określonej drogi: nie ma issues, a pojedynczy błąd nie uzasadnia epica ani feature'a.

## Rezultat

Powtarzalne procedury są wersjonowanymi skillami w `.claude/skills/`. Wywołuje się je po nazwie albo uruchamiają się automatycznie, gdy zadanie pasuje, i korzystają z istniejących skryptów zamiast powielać logikę.

## Proponowane skille

| Skill | Wyzwalacz | Kroki | Korzysta z |
|---|---|---|---|
| `local-api` | „uruchom API”, „chcę testować na emulatorze” | Uruchom lokalny PostgreSQL; uruchom API bez nieaktualnego kodu; ustaw przekierowanie portów emulatora; potwierdź `/health` od strony urządzenia; zgłoś, co działa i jak to zatrzymać | Jeden skrypt startowy backendu z [F-009](../F-009-repository-cleanup/README.md) etap 5 (w `scripts/`, przez `uv`), wartości z `CLAUDE.local.md` |
| `new-epic`, `new-feature`, `new-task` | „Chcę …”, pomysł w jednym zdaniu, ustalenie stewarda albo błąd, który przerósł issue | Zob. [Skille specyfikacji](#skille-specyfikacji) | [zasady.md](../../../zasady.md), `docs-steward` z [F-004](../F-004-specialised-subagents/README.md) |
| `report-bug` | „to nie działa”, awaria, błędny wynik | Zob. [Zgłoszenia błędów](#zgłoszenia-błędów) | GitHub Issues, szablon issue błędu z [F-001](../F-001-repository-foundation/README.md) |
| `close-task` | Kończenie taska | Uruchom wymagane kontrole; zapisz wyniki, wersję buildu i środowisko jako dowody; zaktualizuj status w dokumencie i indeksie rodzica razem; odmów `done`, gdy wymagana kontrola została pominięta | `scripts/ci_check.py`, kontrole Gradle |
| `ui-string` | Dodanie lub zmiana tekstu interfejsu | Dodaj klucz w każdej lokalizacji; przetłumacz albo oznacz zgodnie z istniejącymi narzędziami i18n; uruchom kontrolę tekstów | `scripts/i18n_*.py`, `scripts/check_ui_strings.py` |
| `tester-apk` | Budowanie APK dla testerów | Zbuduj podpisaną alfę przez `build-alpha.ps1` z nowym `versionCode`; skrypt sam sprawdza pakiet, wersję i certyfikat; w `dist/` zostaje tylko `Vocabulario.apk` | `build-alpha.ps1` i `scripts/check_alpha_apk.py`: jedyna ścieżka APK dla testerów ([D-020](../../README.md#decyzje)), opis w [wydaniu Androida](../../../../setup/wydanie-android.md#publiczna-alpha-przed-play) |
| `lsp-language` | Praca nad manifestem języka albo siatką odmian | Wczytaj zasady manifestu, skrypt walidacji i konwencje siatek z E-006; uruchom synchronizację i walidację LSP | `backend/app/lsp/`, `scripts/lsp_sync.py`, skrypty walidacji E-006 po ich scaleniu |

Każdy skill ma zwięzły `SKILL.md` (cel, kiedy używać, kroki, definicja ukończenia), a dłuższe materiały referencyjne trzyma w plikach pomocniczych obok.

## Skille specyfikacji

Trzy skille dzielą jeden plik procedury i różnią się tylko poziomem i szablonem. Z krótkiego opisu tworzą kompletny dokument, a nie szkielet:

1. **Rozpoznanie.** W trybie plan przeczytaj kod, nadrzędny epic lub feature, powiązane epiki i ich decyzje. Zapisz aktualny stan kodu, punkty integracji i zależności z pełnymi ID.
2. **Pytaj tylko o sprawy właściciela.** Zachowanie produktu, koszty i zobowiązania to decyzje właściciela ([zasady.md](../../../zasady.md)); skill pyta o nie krótkimi pytaniami wielokrotnego wyboru. Wybory techniczne skill proponuje, a nie o nie pyta.
3. **Pisanie.** Gdy właściciel odpowie, wyjdź z trybu plan (przełącz na `acceptEdits`), bo tryb plan nie edytuje plików. Znajdź następne wolne ID, utwórz katalog i plik z szablonu, wypełnij każdą sekcję wymaganą przez [zasady.md](../../../zasady.md) (albo oznacz ją jako „nie dotyczy” z powodem), dodaj wiersz do indeksu rodzica i ustaw `draft`. Nierozstrzygnięte pytania są wypisane z właścicielem i blokowanym taskiem.
4. **Review.** Uruchom `docs-steward` na nowym dokumencie i popraw jego ustalenia.
5. **Przekazanie.** Otwórz PR z dokumentem. Właściciel robi review i ustawia `ready` (decyzja D-017); skill nigdy sam nie ustawia `ready` na swojej specyfikacji.

`new-epic` proponuje też podział na feature'y; każdy feature jest potem pisany przez `new-feature` w tej samej albo późniejszej sesji.

## Zgłoszenia błędów

**Najpierw bezpieczeństwo.** Repozytorium jest publiczne. Błąd istotny dla bezpieczeństwa (uwierzytelnianie, konta i usuwanie kont, ujawnienie danych, sekrety, `public_web`, `admin_ui`) nigdy nie jest zgłaszany jako publiczne issue: `report-bug` kieruje go do prywatnego GitHub security advisory (prywatne zgłaszanie podatności, [F-001](../F-001-repository-foundation/README.md)). Neutralny opis PR nie ukrywa diffu ani testu regresji, więc droga poprawki zależy od wagi błędu, o której właściciel decyduje w advisory:

| Waga | Droga poprawki |
|---|---|
| Możliwy do wykorzystania we wdrożonej wersji | Poprawka powstaje i przechodzi review w tymczasowym prywatnym forku advisory. Właściciel ją scala i wdraża, a potem publikuje advisory; nic o błędzie nie jest publiczne, zanim nie działa poprawiona wersja |
| Ukryty albo o niskim ryzyku (niemożliwy do wykorzystania we wdrożonej konfiguracji, jak ustalenie audytu 1.2 po sprawdzeniu Railway) | Zwykły PR z neutralnym opisem; advisory jest zamykane z linkiem |

Dla pozostałych błędów `report-bug` zamienia opis w GitHub issue z szablonu błędu: kroki odtworzenia, oczekiwane i faktyczne zachowanie, środowisko i wersja aplikacji oraz dowody (fragment logu bez danych osobowych, zrzut ekranu). Przed zgłoszeniem przeszukuje kod i istniejące issues, a potem dopisuje podejrzewane miejsce i ewentualny duplikat.

| Wielkość błędu | Droga |
|---|---|
| Błąd z jasną, lokalną poprawką | Issue jest specyfikacją. Poprawka idzie pętlą dostarczania z [F-005](../F-005-delivery-workflow/README.md): gałąź `fix/`, nieprzechodzący test, który odtwarza błąd, poprawka, PR połączony przez `Fixes #N`. Poprawka powstaje w lokalnej sesji Claude Code; `@claude` w CI pozostaje tylko do odczytu ([F-005](../F-005-delivery-workflow/README.md#review-w-ci)) |
| Błąd, który zmienia zachowanie, wymaga decyzji produktowej albo obejmuje kilka obszarów | Skill proponuje task lub feature w epiku, do którego błąd należy, i pisze go przez `new-task` albo `new-feature`; issue do niego linkuje |

Błędy znalezione podczas pracy nad taskiem są poprawiane w tym tasku, jeśli mieszczą się w jego zakresie; w przeciwnym razie dostają issue, zamiast rozszerzać task.

## Zakres

- Powyższe skille, zaczynając od skilli specyfikacji, `report-bug`, `close-task` i `local-api`.
- Usunięcie procedur z promptów i lokalnych notatek, gdy obejmie je skill.

## Poza zakresem

- Nowe skrypty z nowym zachowaniem. Skill, który potrzebuje brakującej automatyzacji, zapisuje tę lukę jako osobny task.

## Kryteria akceptacji

1. Każdy skill pojawia się w menu `/` i działa od początku do końca na komputerze opiekuna.
2. `local-api` kończy się żądaniem z emulatora widocznym w logu API, a nie samym `/health` na hoście.
3. Z opisu w jednym zdaniu `new-feature` tworzy dokument, który przechodzi `docs-steward` względem [zasady.md](../../../zasady.md) (ID, status, wiersz w indeksie rodzica, linki względne, każda wymagana sekcja wypełniona albo oznaczona jako nie dotyczy), a każde zadane pytanie było decyzją właściciela. Sprawdzone na dwóch prawdziwych prośbach.
4. Żaden skill specyfikacji nie ustawia `ready`; PR zostawia status `draft`.
5. `report-bug` zgłasza issue z szablonu z krokami odtworzenia i podejrzewanym miejscem w kodzie; podstawiony duplikat zostaje wykryty; podstawiony błąd bezpieczeństwa trafia do prywatnego advisory, a nie do publicznego issue, a skill proponuje drogę poprawki odpowiednią do jego wagi.
6. `close-task` odmawia oznaczenia `done`, gdy wymagana kontrola nie przeszła albo została pominięta, i mówi, która.
7. Żaden skill nie zawiera sekretów ani wartości zależnych od komputera; te pochodzą z `CLAUDE.local.md`.

## Weryfikacja

Każdy skill jest użyty co najmniej raz przy prawdziwej pracy nad E-006; wynik sesji jest zapisany w tym README.

## Zależności

- **Start:** [E-007/F-001](../F-001-repository-foundation/README.md).
- **Integracja:** uprawnienia z [E-007/F-002](../F-002-guardrails-and-hooks/README.md) muszą dopuszczać komendy uruchamiane przez skille.
- **Wejścia:** [E-007/F-009](../F-009-repository-cleanup/README.md) etap 2 (jedna ścieżka APK dla testerów, rozstrzygnięta w D-020) dla `tester-apk` i etap 5 (jeden skrypt startowy backendu) dla `local-api`.
