# E-007/F-006 · Serwer MCP projektu

**Status:** `parked` · **Epic:** [E-007](../../README.md)

> **Odłożony (decyzja D-016).** Zgodnie z D-015 potrzeba nie jest jeszcze udowodniona przy jednym opiekunie, a narzędzia odmian zależą od nie scalonego kodu E-006. **Warunek wznowienia:** kod odmian E-006 ([F-004](../../../E-006-odmiany-z-darmowych-zrodel/features/F-004-darmowe-zrodla/README.md), [F-005](../../../E-006-odmiany-z-darmowych-zrodel/features/F-005-mapowanie-form/README.md)) jest scalony, a w co najmniej dwóch taskach E-006 agenci źle odczytali manifest lub rejestr źródeł albo zużyli na ich czytanie dużą część kontekstu. Poniższy projekt zostaje zachowany, żeby prace mogły ruszyć bez nowej analizy.

## Problem

Agenci odpowiadają na pytania specyficzne dla projektu, czytając duże manifesty YAML, rejestry źródeł i skrypty albo prosząc opiekuna o wklejenie danych. Typowe pytania podczas E-006: „jakich przypadków wymaga siatka polskiego rzeczownika?”, „które darmowe źródło obejmuje włoskie przymiotniki i na jakiej licencji?”, „co zwraca indeks odmian dla tego lematu?”. Czytanie surowych plików przy każdym pytaniu marnuje kontekst i sprzyja pomyłkom.

## Rezultat

Mały serwer MCP w repozytorium, działający tylko do odczytu, udostępnia wiedzę o projekcie jako typowane narzędzia. Agenci wywołują narzędzie i dostają precyzyjną odpowiedź zamiast czytać pliki.

## Proponowane narzędzia

| Narzędzie | Zwraca | Źródło |
|---|---|---|
| `lsp_manifest(lang)` | Części mowy, czasy, przypadki, liczby i rodzaje zadeklarowane dla języka | `backend/app/lsp/<lang>/manifest.yaml` przez istniejący loader |
| `inflection_grid(lang, pos)` | Wymagane pola siatki dla części mowy | Modele LSP i konwencje siatek E-006 |
| `inflection_sources(lang)` | Darmowe źródła, pokrycie i uwagi o licencji | Rejestr źródeł odmian dostarczony przez E-006 i jego katalog źródeł |
| `inflection_lookup(lang, lemma, pos)` | Formy znalezione w lokalnym indeksie odmian, ze źródłem | Lokalny indeks odmian dostarczony przez E-006 |

Zasady projektu:

- Python, z wykorzystaniem modułów backendu (`app.lsp` i modułów odmian dostarczonych przez E-006), żeby nie było drugiej implementacji reguł.
- Tylko do odczytu. Żadne narzędzie nie zapisuje plików ani danych.
- Tylko dane z repozytorium: żadne narzędzie nie łączy się z bazą danych (decyzja D-009). Joby importu zawierają treści użytkowników, więc narzędzie bazodanowe wymaga osobnej decyzji z jawną granicą danych.
- Zarejestrowany w commitowanym `.mcp.json` w zakresie projektu; konfiguracja bez sekretów.

## Zakres

- Serwer, jego rejestracja i testy każdego narzędzia.
- Krótka sekcja o użyciu w `CLAUDE.md`.

## Poza zakresem

- Jakiekolwiek połączenie z produkcją.
- Dostęp do bazy danych i danych użytkowników. Dane w testach są syntetyczne.

## Kryteria akceptacji

1. `/mcp` pokazuje połączony serwer w nowej sesji.
2. Zapytany „jakich przypadków wymaga siatka polskiego rzeczownika?” agent wywołuje `lsp_manifest` albo `inflection_grid` zamiast czytać YAML.
3. Każde narzędzie ma test jednostkowy na danych syntetycznych; `ci_check.py` je uruchamia.
4. Serwer startuje w mniej niż 3 sekundy na komputerze opiekuna.

## Weryfikacja

Testy w CI oraz zapisana sesja dla kryteriów 1 i 2.

## Zależności

- **Start:** [E-007/F-001](../F-001-repository-foundation/README.md).
- **Wejścia:** [E-006/F-004](../../../E-006-odmiany-z-darmowych-zrodel/features/F-004-darmowe-zrodla/README.md) i [E-006/F-005](../../../E-006-odmiany-z-darmowych-zrodel/features/F-005-mapowanie-form/README.md) dla indeksu odmian i źródeł. Narzędzia odmian powstają po scaleniu tego kodu; narzędzia LSP mogą powstać od razu.
- **Decyzje:** D-009 (tylko dane z repozytorium, bez dostępu do bazy danych) i D-016 (odłożony z powyższym warunkiem).
