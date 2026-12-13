# E-006/F-003 · Wyszukanie i testy darmowych źródeł odmian

**Status:** `done` · **Epic:** [E-006](../../README.md).

## Problem i rezultat

Aby korzystać z bezpłatnych odmian, trzeba wiedzieć, jakie źródła istnieją, co rzeczywiście zwracają i czy wolno użyć ich danych w płatnej aplikacji. Wcześniejsze rozpoznanie opisuje [zestawienie z 27 XI](../../sources/odmiany-i-zrodla-2026-11-27.md); pojedyncze próby nie dowodzą pełnego pokrycia.

Rezultatem jest zestawienie znalezionych źródeł, ich licencji, dostępu, pokrycia i wyników prób dla języków oraz części mowy z F-002. Pokazuje źródła możliwe do wykorzystania i jawne braki lub niewyjaśnione warunki.

## Taski

| Pełne ID | Rezultat | Status |
|---|---|---|
| E-006/F-003/T-001 | [Wyszukanie i przetestowanie darmowych źródeł odmian](./tasks/T-001-wyszukanie-i-testy-zrodel.md) | `done` |
| E-006/F-003/T-002 | [Szerokie wyszukanie źródeł odmiany](./tasks/T-002-szerokie-wyszukanie-zrodel.md) | `done` — protokół, katalog, macierz i kolejka; jawne ograniczenia wyszukiwania |
| E-006/F-003/T-003 | [Sprawdzenie i próby każdego znalezionego źródła](./tasks/T-003-testy-znalezionych-zrodel.md) | `done` — 236/236 ID rozliczonych próbą, wykluczeniem albo konkretną blokadą |
| E-006/F-003/T-004 | [Wstępna kwalifikacja prawna źródeł przed implementacją](./tasks/T-004-wstepna-kwalifikacja-prawna.md) | `done` — konkretne artefakty i obowiązki przed integracją |

Kolejność: ukończone T-001 jest punktem wyjścia, następnie **T-002 → T-003 → T-004**. Wstępna kwalifikacja praw i kosztów konkretnego źródła poprzedza jego integrację. Nowe taski rozszerzają badanie na prośbę właściciela; nie unieważniają wykonanych prób ani nie dowodzą, że można znaleźć wszystkie istniejące źródła.

## Zakres / poza zakresem

**Zakres:** szerokie wyszukanie źródeł, sprawdzenie licencji i dostępu oraz próby każdego możliwego do przetestowania kandydata z jawnymi blokadami dla pozostałych. Szczegóły i zasady bezpieczeństwa są w taskach.

**Poza zakresem:** podłączenie źródeł do aplikacji, import i aktualizacja jej danych oraz mapowanie form — to [F-004](../F-004-mapowanie-form/README.md); uzupełnianie braków przez AI — F-005.

## Kryteria akceptacji

Odbiór feature'a wymaga wyników i dowodów wszystkich czterech tasków: protokołu szerokich poszukiwań, katalogu kandydatów, indywidualnych prób lub konkretnych blokad, informacji o dostępie i warunkach licencji, macierzy 16 języków × 7 kategorii oraz wstępnej kwalifikacji źródeł przed implementacją. Niezweryfikowane kwestie są oznaczone, a nie przedstawiane jako fakty; brak próby z powodu jawnej blokady nie jest wynikiem pozytywnym.

## Zależności i dowody

- **Start:** bez zależności od implementacji innych feature'ów.
- Wyniki T-002–T-004 służą wyborowi i podłączeniu źródeł w [F-004/T-002](../F-004-mapowanie-form/tasks/T-002-formy-wszystkich-jezykow.md). Prawa i bezpłatność kwalifikujemy przed integracją w T-004; [F-008](../F-008-atrybucja-zrodel/README.md) realizuje ustalone obowiązki wydania.
- **Dowody T-001:** [badanie z 28 XI 2026](../../sources/badanie-zrodel-2026-11-28.md) zawiera źródła, próbki, macierz, licencje i jawne blokady.
- **Dowody T-002:** [protokół i ograniczenia](../../sources/protokol-poszukiwan-2026-11-29.md), [katalog i macierz 16 × 7](../../sources/katalog-zrodel-2026-11-29.md), [kolejka wszystkich ID](../../sources/kolejka-zrodel-2026-11-29.md). Wyszukanie ukończono; nie jest to dowód znalezienia wszystkich istniejących źródeł.
- **Dowody T-003:** [raport indywidualnych prób](../../sources/raport-testow-zrodel-2026-11-29.md) rozlicza 236/236 ID; [wcześniejsze częściowe badanie](../../sources/szersze-badanie-zrodel-2026-11-29.md) pozostaje dowodem wcześniejszych prób, nie drugim backlogiem.
- **Dowody T-004:** [wstępna kwalifikacja praw i kosztów](../../sources/wstepna-kwalifikacja-prawna-2026-11-29.md) wskazuje dopuszczone wersje, licencje, obowiązki i pominięte źródła. `done` oznacza ukończenie badania, nie integrację wszystkich kandydatów, opinię prawną ani zgodę na wydanie bez notices.
