# E-007/F-007 · Narzędzia deweloperskie na Claude Agent SDK

**Status:** `parked` · **Epic:** [E-007](../../README.md)

> **Odłożony (decyzja D-016).** Zgodnie z D-015 osobne narzędzie na SDK nie jest jeszcze potrzebne: workflow `language-audit` z [F-011](../F-011-multi-agent-workflows/README.md) obsługuje główny przypadek użycia interaktywnie. **Warunek wznowienia:** F-006 zostaje wznowiony, a audyt odmian musi działać bez interakcji (np. w CI) albo powtarzalnie w sposób, którego workflow nie obsługuje. Poniższy projekt zostaje zachowany.

## Problem

Część pracy nad jakością jest powtarzalna, długotrwała i dobrze określona: audyt wyniku odmian dla wielu lematów i 16 języków, sprawdzenie, czy manifesty LSP zgadzają się z konwencjami siatek, albo wstępna ocena partii zgłoszeń dotyczących treści. Wykonywana interaktywnie kosztuje czas i kontekst opiekuna; wykonywana doraźnymi skryptami traci rozumowanie, które może dodać agent.

## Rezultat

Małe narzędzie deweloperskie zbudowane na Claude Agent SDK uruchamia określony audyt jako agent bez interakcji, korzysta z serwera MCP projektu i subagentów i zapisuje raport, który można sprawdzić. Spisana decyzja ustala, czy SDK warto zachować do dalszych narzędzi.

## Kandydackie przypadki użycia

| Przypadek użycia | Wejście | Wynik | Dopasowanie |
|---|---|---|---|
| Audyt jakości odmian (główny kandydat) | Próbka lematów dla każdego języka i części mowy | Raport brakujących, nadmiarowych lub podejrzanych form ze źródłem, do review w E-006 | Wysokie: pasuje do pracy audytowej E-006 i planowanego arbitrażu AI |
| Kontrola spójności manifestów LSP | Wszystkie manifesty | Różnice względem konwencji siatek | Średnie: częściowo pokryte przez istniejące skrypty |
| Wstępna ocena zgłoszeń dotyczących treści | Wyeksportowane syntetyczne zgłoszenia | Proponowana kategoria i działanie dla każdego zgłoszenia | Niskie, dopóki beta nie ma prawdziwej liczby zgłoszeń |

## Ograniczenia projektu

- Tylko narzędzie deweloperskie. Nie jest częścią produkcyjnego backendu i nie zmienia dostawcy LLM używanego w działaniu aplikacji (OpenAI).
- Działa lokalnie albo w CI na żądanie; nigdy według harmonogramu na danych produkcyjnych.
- Korzysta z [serwera MCP projektu](../F-006-project-mcp-server/README.md) działającego tylko do odczytu i z [subagentów](../F-004-specialised-subagents/README.md) tam, gdzie pasują.
- Wynikiem jest raport Markdown w ignorowanym katalogu wyników; ustalenia warte zachowania człowiek kopiuje do `sources/` właściwego epica.
- Koszt każdego uruchomienia jest zapisywany i ograniczony limitem.

## Zakres

- Jedno działające narzędzie dla głównego kandydata.
- Notatka decyzyjna: zachować, rozszerzyć albo porzucić SDK przy dalszych narzędziach, z dowodami kosztu i jakości.

## Poza zakresem

- Użycie produkcyjne, dane użytkowników, automatyczne zmiany manifestów lub treści kart.

## Kryteria akceptacji

1. Narzędzie przeprowadza audyt stałej syntetycznej próbki dla co najmniej trzech języków i tworzy raport, na podstawie którego człowiek może działać.
2. Uruchomienie mieści się w uzgodnionym limicie kosztu i zapisuje swój koszt.
3. Notatka decyzyjna jest zapisana w `sources/` tego epica razem z dowodami z uruchomienia.

## Zależności

- **Start:** [E-007/F-006](../F-006-project-mcp-server/README.md) (co najmniej narzędzia LSP).
- **Decyzje:** D-010 (Python, wykorzystuje moduły backendu) i D-016 (odłożony z powyższym warunkiem).
