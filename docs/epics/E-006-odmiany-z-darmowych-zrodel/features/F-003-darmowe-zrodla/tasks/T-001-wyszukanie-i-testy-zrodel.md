# E-006/F-003/T-001 · Wyszukanie i przetestowanie darmowych źródeł odmian

**Status:** `done` · **Priorytet:** zgodnie z kolejnością epiku · **Feature:** [E-006/F-003](../README.md).

## Cel

Wyszukać możliwie wszystkie dostępne źródła, które mogą dostarczyć odmian potrzebnych Vocabulario, sprawdzić możliwość ich bezpłatnego i legalnego użycia w aplikacji z płatnym abonamentem, przetestować je i zapisać wyniki. Wyniki mają pozwolić później wybrać źródła do wykorzystania w aplikacji.

To zadanie badawcze: **nie wdraża źródeł do aplikacji**.

## Zakres

- Przeszukać słowniki, zbiory danych do pobrania, API i narzędzia odmiany. Zacząć od kandydatów z [dotychczasowego zestawienia](../../../sources/odmiany-i-zrodla-2026-11-27.md), ale nie ograniczać się do nich. Zapisać, gdzie i jak szukano; nie przedstawiać listy jako dowodu, że inne źródła nie istnieją.
- Uwzględnić wszystkie 16 kodów języków nauki i wszystkie części mowy z [F-002](../../F-002-siatki-odmian/README.md), tam gdzie dana odmiana rzeczywiście istnieje. Osobno sprawdzić warianty `pt-br` i `pt-pt`. Gdzie nie znaleziono źródła, zapisać to wprost.
- Dla każdego kandydata sprawdzić w aktualnej dokumentacji dostawcy i treści licencji: pokrycie języków i części mowy, format, sposób pobierania lub zapytań, aktualizacje, limity, dostępność pełnego zbioru i ograniczenia jakościowe.
- Sprawdzić warunki bezpłatnego wykorzystania w płatnej aplikacji, w tym atrybucję, share-alike, redystrybucję, ograniczenia API, warunki aktualizacji i osobno licencje danych oraz narzędzi. Zapisać linki i datę sprawdzenia. Źródła z niejasnymi warunkami nie oznaczać jako legalnego do użycia: wskazać brak potwierdzenia lub potrzebę konsultacji prawnej w [F-008](../../F-008-atrybucja-zrodel/README.md).
- Ustalić, czy źródło wymaga klucza API, jak go uzyskać, jaki ma bezpłatny limit i czy użycie wymaga rejestracji, karty płatniczej lub zgody na warunki. Uzyskać klucze tam, gdzie jest to możliwe i uprawnione; jeśli wymaga to decyzji właściciela, zapisać blokadę. **Nie umieszczać wartości kluczy w repozytorium, raporcie ani logach.** Bezpiecznie przekazać je właścicielowi przez uzgodniony kanał lub użyć lokalnego mechanizmu sekretów; w wynikach zapisać tylko sposób konfiguracji i status dostępu.
- Dla każdego możliwego do przetestowania kandydata wykonać próbne zapytania API albo próby na pobranym zbiorze lub narzędziu. Użyć syntetycznej listy słów obejmującej deklarowane języki i części mowy, w tym formy regularne, nieregularne, słowo nieznane i — gdzie dotyczy — homografy różnych części mowy. Sprawdzić, jakie formy, etykiety i informacje o pochodzeniu rzeczywiście zwraca źródło.
- Zestawić wyniki z oczekiwanymi formami i dostępnymi siatkami F-002; jeśli szczegółowe siatki jeszcze nie powstały, podać punkt odniesienia i ograniczenie testu. Odnotować liczbę sprawdzonych słów, przypadki sukcesu i braku, błędy, ograniczenia oraz ocenę przydatności — bez traktowania małej próbki jako pomiaru pełnego pokrycia słownictwa.
- Dla kandydatów wskazać, czy można utrzymywać własną kopię danych i korzystać z niej bez zewnętrznego zapytania przy tworzeniu karty. Źródła dostępne wyłącznie przez zewnętrzne API można zbadać, ale ten fakt musi być jawny: planowane wdrożenie w F-004 zakłada lokalną kopię.

## Bezpieczeństwo i granice

- Testy wyłącznie na danych syntetycznych, bez produkcyjnej bazy i danych użytkowników. Nie wykonywać płatnych zapytań ani nie uruchamiać płatnych planów; jeśli test wymaga płatności, odnotować blokadę.
- Nie zakładać kont, nie akceptować zobowiązań ani nie podawać danych płatniczych bez osobnej zgody właściciela. Nie przekazywać dostawcom sekretów innych usług ani kodu aplikacji.
- Jednorazowe skrypty, surowe odpowiedzi i wyniki prób przechowywać w ignorowanym `.local/`, bez sekretów. W publicznej dokumentacji utrwalić opracowane ustalenia i odnośniki, nie surowe raporty ani dane dostępu, zgodnie z [CONTRIBUTING](../../../../../../CONTRIBUTING.md).
- Bez zmian kodu aplikacji, importu danych produkcyjnych, wdrożenia, mapowania form F-004 ani płatnych wywołań LLM.

## Wynik i kryteria akceptacji

1. W `sources/` epiku zapisano datowane zestawienie wyszukanych kandydatów, sposobu wyszukiwania i źródeł informacji. Dla każdego jest wynik: kwalifikuje się, nie kwalifikuje się albo wymaga wyjaśnienia — z uzasadnieniem i linkiem do warunków.
2. Zestawienie zawiera macierz język × część mowy ze wskazaniem znalezionych źródeł i jawnych braków; rozdziela deklarowane pokrycie od wyników prób. Każdy z 16 kodów został sprawdzony.
3. Dla każdego przetestowanego źródła zapisano datę, wersję danych lub narzędzia, użyty zestaw słów, sposób wykonania próby, wyniki i błędy oraz lokalizację surowych wyników w `.local/`. Nieprzetestowane źródła mają konkretny powód i warunek odblokowania.
4. Dla każdego API zapisano wymóg klucza, bezpłatne limity, sposób uzyskania i status dostępu; żaden klucz ani dane logowania nie znajdują się w udostępnianych wynikach.
5. Zapisano warunki licencyjne i linki do źródeł pierwotnych, w tym ewentualne kwestie do konsultacji prawnej. Niezweryfikowana licencja nie jest przedstawiana jako zgoda na komercyjne użycie.
6. Wskazano możliwe źródła podstawowe i dodatkowe dla każdego języka lub jawny brak oraz przydatność do lokalnej kopii. Wybór pozostaje ustaleniem opartym na wynikach, nie wdrożeniem.

## Zależności i dowody

- **Start:** bez zależności od implementacji innych tasków; stosować aktualny opis zakresu F-002.
- **Odbiór:** wyniki testów i źródła prawne z datą. Gdy dostęp lub licencja są niejasne, zapisać ograniczenie i nie twierdzić, że źródło zostało sprawdzone w niedostępnym zakresie.
- **Dowody, 28 XI 2026:** [datowany raport](../../../sources/badanie-zrodel-2026-11-28.md) zawiera metodę, zestaw 109 prób Kaikki, pozostałe próby i wersje, macierz 16 × 7, warunki dostępu i licencje. Surowe wyniki oraz skrypty są w ignorowanym `.local/e006-research/`. Wyniki nie dowodzą pełnego pokrycia; `done` nie znosi opisanych blokad ani nie stanowi zgody na wydanie.
