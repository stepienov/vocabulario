# E-006/F-003/T-004 · Wstępna kwalifikacja prawna źródeł przed implementacją

**Status:** `done` · **Priorytet:** przed integracją źródeł w F-004/T-002 · **Feature:** [E-006/F-003](../README.md).

## Cel

Na podstawie wyników T-001–T-003 ustalić, które konkretne źródła wyglądają na możliwe do bezpłatnego, legalnego wykorzystania w komercyjnej aplikacji Vocabulario. To udokumentowana wstępna analiza, nie opinia prawna ani gwarancja pełnej zgodności. Nie odkładać podstawowego rozstrzygnięcia dostępu, licencji i opłat do czasu po implementacji.

## Zakres i kontrakt

1. Sprawdzić pierwotne warunki i pochodzenie konkretnych artefaktów rozważanych do integracji, także pięciu źródeł już obsługiwanych lokalnie w F-004/T-001. Rozdzielić prawa do danych, generatora, modeli i zależności.
2. Dla każdego kandydata wskazać wersję, adres danych i warunków, bezpłatne użycie komercyjne, pobranie i lokalne przechowywanie, modyfikowanie, udostępnianie form na kartach, wymagania atrybucji i share-alike oraz ewentualne konto, klucz, zgodę lub opłatę.
3. Rozróżnić: `qualified_with_obligations` (wstępnie dopuszczony przy opisanych obowiązkach), `clarification_required`, `excluded` oraz `not_selected`. Niejednoznaczna licencja, istotny konflikt pochodzenia lub niepotwierdzone prawo do zastosowania blokują integrację danego źródła, nie oznaczają automatycznie jego bezprawności.
4. Brak stuprocentowej pewności nie wymusza konsultacji każdej standardowej otwartej licencji. Jeśli pozostaje istotna nierozstrzygnięta kwestia, wyjaśnić ją przed integracją lub pominąć źródło. Nie zakładać, że sama licencja kodu obejmuje dane, albo że każda atrybucja wymaga udostępnienia kodu aplikacji.
5. Wybór musi służyć zmniejszeniu kosztów OpenAI, nie zastępować ich droższą usługą. Nie stosować płatnych API, okresu próbnego jako trwałego darmowego dostępu ani planu bez potwierdzonych warunków. Osobno oszacować koszt miejsca i aktualizacji; dodatkowy koszt infrastruktury wymaga porównania i akceptacji przed wdrożeniem.
6. Zapisać listę wstępnie dopuszczonych źródeł oraz przyczyny pominięcia pozostałych kandydatów. Katalog badawczy zachowuje także źródła niewybrane; obecność w nim i udana próba techniczna nie są zgodą na implementację.
7. F-004/T-002 korzysta wyłącznie ze źródeł dopuszczonych w tej analizie. F-008 realizuje ustalone obowiązki informacyjne i dystrybucyjne przed wydaniem; nie zastępuje kwalifikacji przed integracją.

**Poza zakresem:** opinia prawna, zakładanie kont, akceptacja indywidualnych umów, płatne usługi, podłączenie danych, mapowanie form i ekran atrybucji.

## Kryteria i dowody

1. Raport zawiera konkretne artefakty i pierwotne linki, datę analizy, oddzielne prawa do danych/kodu, wynik oraz obowiązki i ograniczenia.
2. Wszystkie źródła wybrane do F-004/T-002 mają wstępnie pozytywny wynik przed implementacją; pominięte i wymagające wyjaśnienia nie trafiają do tego przebiegu.
3. Wyraźnie rozróżniono darmowy dostęp, zgodę na użycie komercyjne, koszt infrastruktury i rzeczywiste spełnienie obowiązków przed wydaniem. Nie ma niepotwierdzonej obietnicy oszczędności.
4. Zależności i zakres F-004 oraz F-008 uwzględniają kwalifikację przed implementacją. Dokumenty nie wymagają opinii prawnika jako automatycznego warunku każdej lokalnej integracji.

## Zależności

- **Start:** katalog i wyniki [E-006/F-003/T-002](./T-002-szerokie-wyszukanie-zrodel.md) oraz [E-006/F-003/T-003](./T-003-testy-znalezionych-zrodel.md).
- **Następnie:** [E-006/F-004/T-002](../../F-004-mapowanie-form/tasks/T-002-formy-wszystkich-jezykow.md); realizacja ustalonych obowiązków w [E-006/F-008/T-001](../../F-008-atrybucja-zrodel/tasks/T-001-licencje-i-zrodla.md).
- **Wykonano 29 XI 2026:** [raport kwalifikacji](../../../sources/wstepna-kwalifikacja-prawna-2026-11-29.md) zawiera pierwotne warunki, przypięte artefakty, prawa do danych/kodu, obowiązki i blokady (AC1). UniMorph ES/JA, German-nouns, wskazane MorphyNet, PoliMorf, GLAWI i Morph-it UD mają wstępnie pozytywny wynik; UniMorph EN/PT i źródła z istotnymi nierozstrzygniętymi prawami nie są wybierane do nowego mapowania (AC2).
- Bezpłatne kopiowanie i komercyjne użycie rozdzielono od kosztu infrastruktury i obowiązków przed wydaniem; SPECIALIST pozostaje do decyzji o warunkach, a Wikidata do sprawdzenia pełnego pobrania. Nie wykazano jeszcze oszczędności produkcyjnej (AC3).
- F-004/T-002 wymaga tej kwalifikacji przed integracją; F-008 realizuje ustalone obowiązki, bez automatycznej konsultacji każdej standardowej otwartej licencji (AC4). Nie zakładano kont, nie akceptowano indywidualnych warunków i nie zmieniano produkcji.
