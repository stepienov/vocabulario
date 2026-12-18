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
| `local-api` | „uruchom API”, „chcę testować na emulatorze” | Uruchom lokalny PostgreSQL; uruchom API bez nieaktualnego kodu; ustaw przekierowanie portów emulatora; potwierdź `/health` od strony urządzenia; zgłoś, co działa i jak to zatrzymać | Dziś `start-backend.ps1` z katalogu głównego; po [F-009](../F-009-repository-cleanup/README.md) etap 5 jeden skrypt startowy w `scripts/`, a skill zmienia tylko komendę startu. Port, katalog danych PostgreSQL i ścieżka `adb` z `CLAUDE.local.md` |
| `new-epic`, `new-feature`, `new-task` | „Chcę …”, pomysł w jednym zdaniu, ustalenie stewarda albo błąd, który przerósł issue | Zob. [Skille specyfikacji](#skille-specyfikacji) | [zasady.md](../../../zasady.md), `docs-steward` z [F-004](../F-004-specialised-subagents/README.md) |
| `report-bug` | „to nie działa”, awaria, błędny wynik | Zob. [Zgłoszenia błędów](#zgłoszenia-błędów) | GitHub Issues, szablon issue błędu z [F-001](../F-001-repository-foundation/README.md) |
| `close-task` | Kończenie taska | Uruchom kontrole wymagane przez zmianę według [CONTRIBUTING.md](../../../../../CONTRIBUTING.md#sprawdzenia-przed-zmianą-i-przed-publikacją); zapisz wynik każdego kryterium akceptacji, wersję kodu albo buildu i środowisko jako dowody ([zasady.md](../../../zasady.md)); zaktualizuj status w dokumencie i indeksie rodzica razem; odmów `done`, gdy wymagana kontrola nie przeszła albo została pominięta, a gdy brakuje wyniku z telefonu, PostgreSQL albo Play, zaproponuj `verification_required` | `scripts/ci_check.py`, kontrole Gradle |
| `ui-string` | Dodanie lub zmiana tekstu interfejsu | Dodaj klucz we wszystkich 17 plikach `strings.xml`; tłumaczenia pisze Claude w sesji; uruchom kontrolę tekstów (hook z F-002 robi to też po każdej edycji). `translate_ui_strings.py` woła płatną usługę AI, więc skill uruchamia go tylko na wyraźną prośbę właściciela | `scripts/check_ui_strings.py`, `scripts/i18n_pack.json` i `scripts/i18n_apply.py` |
| `tester-apk` | Tylko na polecenie `/tester-apk` (`disable-model-invocation`) | Zbuduj podpisaną alfę przez `build-alpha.ps1` z nowym `versionCode`; skrypt sam sprawdza pakiet, wersję i certyfikat; w `dist/` zostaje tylko `Vocabulario.apk`. Skill nie czyta plików podpisu: robi to sam skrypt | `build-alpha.ps1` i `scripts/check_alpha_apk.py`: jedyna ścieżka APK dla testerów ([D-020](../../README.md#decyzje)), opis w [wydaniu Androida](../../../../setup/wydanie-android.md#publiczna-alpha-przed-play) |
| `lsp-language` | Praca nad manifestem języka albo siatką odmian | Wczytaj zasady manifestu, skrypt walidacji i konwencje siatek z E-006; uruchom synchronizację i walidację LSP | `backend/app/lsp/`, `scripts/lsp_sync.py`, skrypty walidacji E-006 po ich scaleniu (etap c) |

Każdy skill ma zwięzły `SKILL.md` (cel, kiedy używać, kroki, definicja ukończenia), poniżej 500 linii zalecanych w dokumentacji, a dłuższe materiały referencyjne trzyma w plikach pomocniczych obok.

## Zasady skilli

Fakty o skillach pochodzą z [dokumentacji Claude Code](https://code.claude.com/docs/en/skills.md) z 18 grudnia 2026.

- **Wywołanie.** Domyślnie skill wywołuje właściciel przez `/nazwa` albo Claude, gdy zadanie pasuje do opisu. `disable-model-invocation: true` dostaje tylko skill, którego nie wolno uruchomić bez prośby (`tester-apk`). Skill, który robi coś na zewnątrz (issue, advisory), może się uruchomić sam, ale przed tą akcją pokazuje szkic i czeka na zgodę.
- **Bez wstrzykiwanych poleceń.** Polecenia `` !`…` `` w `SKILL.md` są wykonywane przy wczytaniu skilla i nie przechodzą przez hooki `PreToolUse`, czyli przez strażników z [F-002](../F-002-guardrails-and-hooks/README.md); obowiązują je tylko reguły uprawnień. Skille projektu ich nie używają: każda komenda idzie zwykłym narzędziem powłoki, które strażnicy widzą.
- **Wąskie `allowed-tools`.** Pole zdejmuje pytanie o zgodę tylko w turze wywołania skilla i nie uchyla zakazów z `.claude/settings.json` (zakaz wygrywa z pozwoleniem). Skille dopuszczają w nim tylko komendy odczytu i kontrole; akcje zewnętrzne (`gh issue create`, advisory, build podpisanej alfy) zostają przy pytaniu o zgodę.
- **Frontmatter sprawdzany testem.** Claude Code bez błędu pomija nieznane pole i wczytuje skill bez pól, gdy YAML jest błędny, więc literówka w `disable-model-invocation` po cichu zmieniłaby zachowanie. Test w `scripts/tests` (uruchamiany przez `ci_check.py`) sprawdza pola frontmattera, opis i brak wstrzykiwanych poleceń.
- **Wartości zależne od komputera** (porty, ścieżki, nazwa emulatora, komenda venv) skill bierze z `CLAUDE.local.md`; komendy kontrolne z [CONTRIBUTING.md](../../../../../CONTRIBUTING.md).

## Skille specyfikacji

Trzy skille dzielą jedną procedurę i różnią się tylko poziomem i szablonem. Procedura jest jednym plikiem pomocniczym w katalogu `new-feature`, a `new-epic` i `new-task` odsyłają do niego ścieżką od katalogu głównego repozytorium. Dokumentacja nie opisuje odwołań między skillami, więc to zwykły odczyt pliku, sprawdzany w kryterium 3. Z krótkiego opisu skille tworzą kompletny dokument, a nie szkielet:

1. **Rozpoznanie.** W trybie plan przeczytaj kod, nadrzędny epic lub feature, powiązane epiki i ich decyzje. Zapisz aktualny stan kodu, punkty integracji i zależności z pełnymi ID.
2. **Pytaj tylko o sprawy właściciela.** Zachowanie produktu, koszty i zobowiązania to decyzje właściciela ([zasady.md](../../../zasady.md)); skill pyta o nie krótkimi pytaniami wielokrotnego wyboru. Wybory techniczne skill proponuje, a nie o nie pyta.
3. **Pisanie.** Tryb plan nie edytuje plików, a skill nie zmienia trybu sam: przedstawia plan dokumentu z odpowiedziami właściciela, a zatwierdzenie planu przez właściciela przełącza sesję w tryb edycji. Potem znajdź następne wolne ID, utwórz katalog i plik z szablonu, wypełnij każdą sekcję wymaganą przez [zasady.md](../../../zasady.md) (albo oznacz ją jako „nie dotyczy” z powodem), dodaj wiersz do indeksu rodzica i ustaw `draft`. Nierozstrzygnięte pytania są wypisane z właścicielem i blokowanym taskiem.
4. **Review.** Uruchom `check_docs.py`. Gdy istnieje subagent `docs-steward` z [F-004](../F-004-specialised-subagents/README.md), uruchom go na nowym dokumencie i popraw jego ustalenia; do tego czasu skill sam przechodzi listę wymagań z [zasady.md](../../../zasady.md). Krok z `docs-steward` dopisuje do skilla PR, który dostarcza tego subagenta.
5. **Przekazanie.** Otwórz PR z dokumentem. Właściciel robi review i ustawia `ready` (decyzja D-017); skill nigdy sam nie ustawia `ready` na swojej specyfikacji.

`new-epic` proponuje też podział na feature'y; każdy feature jest potem pisany przez `new-feature` w tej samej albo późniejszej sesji.

## Zgłoszenia błędów

**Najpierw bezpieczeństwo.** Repozytorium jest publiczne. Błąd istotny dla bezpieczeństwa (uwierzytelnianie, konta i usuwanie kont, ujawnienie danych, sekrety, `public_web`, `admin_ui`) nigdy nie jest zgłaszany jako publiczne issue: `report-bug` kieruje go do prywatnego GitHub security advisory (prywatne zgłaszanie podatności, [F-001](../F-001-repository-foundation/README.md)). Neutralny opis PR nie ukrywa diffu ani testu regresji, więc droga poprawki zależy od wagi błędu, o której właściciel decyduje w advisory:

| Waga | Droga poprawki |
|---|---|
| Możliwy do wykorzystania we wdrożonej wersji | Poprawka powstaje i przechodzi review w tymczasowym prywatnym forku advisory. Właściciel ją scala i wdraża, a potem publikuje advisory; nic o błędzie nie jest publiczne, zanim nie działa poprawiona wersja |
| Ukryty albo o niskim ryzyku (niemożliwy do wykorzystania we wdrożonej konfiguracji, jak ustalenie audytu 1.2 po sprawdzeniu Railway) | Zwykły PR z neutralnym opisem; advisory jest zamykane z linkiem |

Dla pozostałych błędów `report-bug` zamienia opis w GitHub issue z szablonu błędu: kroki odtworzenia, oczekiwane i faktyczne zachowanie, środowisko i wersja aplikacji oraz dowody (fragment logu bez danych osobowych, zrzut ekranu). Przed zgłoszeniem przeszukuje kod i istniejące issues, a potem dopisuje podejrzewane miejsce i ewentualny duplikat. Issue w publicznym repozytorium jest publikacją, więc skill pokazuje gotowy szkic i zgłasza go dopiero po zgodzie właściciela; to samo dotyczy szkicu advisory.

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
3. Z opisu w jednym zdaniu `new-feature` tworzy dokument, który przechodzi `check_docs.py` i listę wymagań [zasady.md](../../../zasady.md) (ID, status, wiersz w indeksie rodzica, linki względne, każda wymagana sekcja wypełniona albo oznaczona jako nie dotyczy), a po dostarczeniu `docs-steward` także jego review; każde zadane pytanie było decyzją właściciela. Sprawdzone na dwóch prawdziwych prośbach; `new-epic` i `new-task` wczytują wspólną procedurę.
4. Żaden skill specyfikacji nie ustawia `ready`; PR zostawia status `draft`.
5. `report-bug` przygotowuje issue z szablonu z krokami odtworzenia i podejrzewanym miejscem w kodzie i zgłasza je dopiero po zgodzie; podstawiony duplikat zostaje wykryty; podstawiony błąd bezpieczeństwa trafia do szkicu prywatnego advisory, a nie do publicznego issue, a skill proponuje drogę poprawki odpowiednią do jego wagi. Próby z duplikatem i błędem bezpieczeństwa kończą się na szkicu, a testowe advisory jest zamykane.
6. `close-task` odmawia oznaczenia `done`, gdy wymagana kontrola nie przeszła albo została pominięta, i mówi, która.
7. Żaden skill nie zawiera sekretów ani wartości zależnych od komputera; te pochodzą z `CLAUDE.local.md`.
8. Żaden `SKILL.md` nie zawiera wstrzykiwanych poleceń `` !`…` ``, frontmatter ma tylko pola z dokumentacji, a `allowed-tools` nie dopuszcza akcji zewnętrznych; pilnuje tego test w `ci_check.py`.
9. `tester-apk` nie uruchamia się bez polecenia `/tester-apk`, a `ui-string` nie uruchamia `translate_ui_strings.py` bez prośby właściciela.

## Weryfikacja

Kryteria 7 i 8 sprawdza deterministycznie test skilli. Każdy skill jest użyty co najmniej raz przy prawdziwej pracy w repozytorium, najlepiej nad E-006 (pilotaż, D-004); `report-bug` i `tester-apk` przy pierwszej prawdziwej okazji. Wymaganie dla implementacji: każdy etap zapisuje prompt, przebieg i wynik sesji w datowanym zapisie w [`sources/`](../../sources/) epica i dodaje link do niego w swoim wierszu tabeli etapów; bez tego linku etap nie jest zaliczony.

## Zależności

- **Start:** [E-007/F-001](../F-001-repository-foundation/README.md) i [E-007/F-002](../F-002-guardrails-and-hooks/README.md) (strażnicy działają, zanim skille zaczną uruchamiać komendy).
- **Integracja:** skille nie poszerzają uprawnień z [E-007/F-002](../F-002-guardrails-and-hooks/README.md). Brakujące pozwolenie na komendę odczytu albo kontrolę dodaje się w `.claude/settings.json` w PR etapu; akcje zewnętrzne zostają przy pytaniu o zgodę.
- **Wejścia:** [E-007/F-004](../F-004-specialised-subagents/README.md) `docs-steward` dla kroku review skilli specyfikacji (nie blokuje etapu a); [E-007/F-009](../F-009-repository-cleanup/README.md) etap 2 (jedna ścieżka APK dla testerów, D-020) dla `tester-apk`; etap 5 (jeden skrypt startowy backendu) zmienia komendę startu w `local-api`, ale go nie blokuje; scalone skrypty walidacji [E-006](../../../E-006-odmiany-z-darmowych-zrodel/README.md) dla `lsp-language`.

## Etapy

Każdy etap to jeden PR z własnymi kontrolami.

| Etap | Zakres | Kryteria | Rozmiar |
|---|---|---|---|
| a · Specyfikacje, błędy, zamknięcie | `new-epic`, `new-feature`, `new-task` ze wspólną procedurą, `report-bug`, `close-task`; test skilli w `scripts/tests` | 1, 3–8 (dla tych skilli) | M |
| b · Narzędzia lokalne | `local-api`, `ui-string`, `tester-apk`; uwagi z użycia skilli etapu a | 1, 2, 7–9 | S–M |
| c · Manifesty języków | `lsp-language`, po scaleniu skryptów walidacji E-006 | 1, 7, 8 | S |

Etap c zależy od E-006, a kryterium 1 obejmuje `lsp-language`, więc bez etapu c F-003 nie przechodzi do `done`. Jeśli po etapach a i b skrypty walidacji E-006 nie są scalone, właściciel może zdecydować o wyłączeniu `lsp-language` do osobnego taska; wtedy ta sama zmiana usuwa go z zakresu, z tabeli skilli i z kryteriów, wpisuje uzasadnienie i link do nowego taska ([zasady.md](../../../zasady.md#statusy)), a dopiero potem F-003 może dostać `done`.

## Przegląd przed `ready`

Przegląd z 18 grudnia 2026 porównał projekt z [dokumentacją skilli](https://code.claude.com/docs/en/skills.md), [uprawnień](https://code.claude.com/docs/en/permissions.md), [trybów uprawnień](https://code.claude.com/docs/en/permission-modes.md) i [worktree](https://code.claude.com/docs/en/worktrees.md) oraz z repozytorium na `main`; zmiany i ich uzasadnienie są w [PR #39](https://github.com/stepienov/vocabulario/pull/39).

- Potwierdzone w podlinkowanej dokumentacji: skille w `.claude/skills/<nazwa>/SKILL.md` pojawiają się w menu `/` i są wczytywane także w sesji worktree; `disable-model-invocation` blokuje samodzielne uruchomienie przez Claude; zmiany w `SKILL.md` są widoczne w trwającej sesji; reguły zakazu są sprawdzane przed pozwoleniami i pozwolenie nie robi wyjątku od zakazu, więc `allowed-tools` nie uchyla zakazów z ustawień (wniosek z kolejności reguł, do potwierdzenia w działającej sesji w etapie a); zalecany limit `SKILL.md` to 500 linii.
- Poprawione w tym przeglądzie: zakaz wstrzykiwanych poleceń `` !`…` ``, które omijają strażników z F-002; wąskie `allowed-tools` i zgoda przed akcjami zewnętrznymi (`report-bug`, `tester-apk`); test frontmattera, bo Claude Code po cichu pomija nieznane pola; skill nie zmienia trybu plan sam, przejście daje zatwierdzenie planu; `docs-steward` z F-004 jako niezadeklarowana zależność, zastąpiona do czasu jego dostarczenia przez `check_docs.py` i listę wymagań; `local-api` używa dzisiejszego `start-backend.ps1` zamiast czekać na F-009 etap 5; `ui-string` nie woła płatnego `translate_ui_strings.py` bez prośby; `close-task` zgodny z wymaganiami dowodów i statusem `verification_required` z zasady.md; weryfikacja przy prawdziwej pracy w repozytorium z zapisem w `sources/`; podział na etapy.
