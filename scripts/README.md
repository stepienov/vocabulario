# Utrzymywane skrypty

Uruchamiaj z katalogu głównego repozytorium, w środowisku z odpowiednimi zależnościami. Bieżąca praca wynika z [planu bety](../docs/epics/E-001-google-play-beta/README.md), a nie z kolejności plików w tym katalogu.

## Kontrole i rozwój

| Plik | Zastosowanie / skutki |
|---|---|
| `ci_check.py` | Zbiorcza kontrola: ruff, napisy, LSP, dokumentacja, backend pytest |
| `check_docs.py` | Odczyt: linki i kotwice w śledzonych plikach Markdown, statusy epików, feature'ów i tasków oraz ich wpisy w indeksach, język utrzymywanych dokumentów (polski) |
| `check_ui_strings.py` | Odczyt i walidacja zasobów UI: 16 języków w 17 plikach `strings.xml` (domyślny `values/` jest po angielsku) |
| `check_alpha_apk.py` | Odczyt: pakiet, certyfikat, adres API i wersja opublikowanej alfy; używa go `build-alpha.ps1` i CI |
| `check_aab_16kb.py` | Odczyt: wyrównanie 16 KB bibliotek natywnych w AAB lub APK |
| `lsp_sync.py` | Odczyt i kontrola zgodności kluczy LSP/Android |
| `i18n_apply.py` | Zapis tłumaczeń z paczki do plików zasobów |
| `i18n_export_gaps.py` | Eksport braków do lokalnego raportu |
| `i18n_pack.json` | Utrzymywana paczka tłumaczeń, nie wynik jednorazowego testu |
| `translate_ui_strings.py` | Tłumaczenia przez usługę AI; możliwe koszty i zapis plików |
| `lsp_fill_ui_labels.py` | Uzupełnianie etykiet LSP; sprawdź opcje/konfigurację przed uruchomieniem, możliwe koszty i zapis |

## Lokalne środowisko i E2E

| Plik | Zastosowanie / skutki |
|---|---|
| `start-backend.ps1` | Wrapper głównego launchera backendu |
| `start-docker.ps1` | Uruchomienie lokalnego Postgresa/Redis z konfiguracji infra |
| `e2e-maestro.ps1` | Uruchomienie scenariuszy na urządzeniu/emulatorze |
| `e2e-prepare-backend.ps1` | Przygotowanie danych E2E; zapisuje dane testowe |
| `e2e_lang_pairs_test.py` | Scenariusze par językowych; wymaga przeglądu środowiska i może wywoływać API/AI |

Konfiguracja i ograniczenia: [E2E README](../e2e/README.md). Nie kieruj testów ani seedowania na produkcję.

## Utrzymanie danych — nie jest częścią CI

`backfill_word_families.py` służy do wyrównania rodzin słów. Domyślnie wykonuje dry-run; `--apply` zapisuje, `--prod` wybiera bazę produkcyjną. Uruchomienie wymaga osobnego zlecenia, sprawdzenia celu i kopii danych. Nie uruchamiaj „wszystkich skryptów” jako testu.

`compact_shared_card_content.py` usuwa z kart kopie treści identyczne ze wspólnym wpisem. Łączy się z bazą z `DATABASE_URL`. Domyślnie wykonuje dry-run; zapis wymaga `--apply` i podania dokładnej nazwy bazy. Obowiązują te same warunki: osobne zlecenie, sprawdzenie celu i kopia danych.

Nowy skrypt, który może zapisać do bazy albo sięgnąć do produkcji, dopisz też do `db_write_scripts` lub `production_markers` w [`.claude/hooks/guard_patterns.json`](../.claude/hooks/guard_patterns.json), żeby strażnik powłoki Claude Code pytał o potwierdzenie albo go blokował (E-007/F-002).

Jednorazowe probe/hammer/import/repair zostały wycofane z publikowanej zawartości. Lokalne kopie zachowano w ignorowanym `.local/legacy/`; to archiwum eksperymentów, nie wspierany interfejs narzędziowy. Nie są wymagane do budowania aplikacji ani uruchamiania CI.
