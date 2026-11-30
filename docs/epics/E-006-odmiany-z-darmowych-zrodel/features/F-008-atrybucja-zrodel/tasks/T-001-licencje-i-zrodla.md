# E-006/F-008/T-001 · Licencje i informacje o źródłach

**Status:** `ready` · **Priorytet:** zgodnie z kolejnością epiku · **Feature:** [E-006/F-008](../README.md).

## Cel

Przed wydaniem z darmowymi danymi spełnić i sprawdzić obowiązki ustalone **przed implementacją** w [F-003/T-004](../../F-003-darmowe-zrodla/tasks/T-004-wstepna-kwalifikacja-prawna.md), w tym informacje o źródłach w aplikacji.

## Zakres i kontrakt

- Na podstawie wyników [F-003](../../F-003-darmowe-zrodla/README.md) i faktycznych źródeł oraz narzędzi użytych w [F-004](../../F-004-mapowanie-form/README.md) prowadzić rejestr: nazwa, właściciel, wersja, licencja, odnośnik, sposób użycia i wymagane informacje dla użytkownika. Osobno uwzględnić licencje danych i oprogramowania.
- Sprawdzić dla płatnej aplikacji i planowanego sposobu dystrybucji obowiązki atrybucji, ewentualnego share-alike, udostępniania danych pochodnych, aktualizacji oraz inne warunki. Nie zakładać, że sama lista źródeł lub zgoda na użycie komercyjne spełnia wszystkie obowiązki.
- Korzystać wyłącznie ze źródeł wstępnie zakwalifikowanych w F-003/T-004. Istotne nierozstrzygnięte prawa lub opłaty blokują już integrację danego źródła; nie odkładać ich na odbiór F-008. Jeśli pojawiła się nowa niejasność, wrócić do kwalifikacji i wyjaśnienia, konsultacji albo wyłączenia źródła. Nie przedstawiać wstępnej analizy jako opinii prawnej.
- Dodać dostępny z aplikacji ekran **„Źródła danych”** z nazwami, licencjami i odnośnikami oraz innymi informacjami wymaganymi dla faktycznie użytych źródeł. Zapewnić 17 lokalizacji, dostępność i czytelne działanie także bez sieci; otwarcie zewnętrznego linku może wymagać sieci.
- Jeżeli ustalone warunki wymagają udostępnienia danych pochodnych lub innych działań, wykonać je przed wydaniem i zapisać dowody. Jeśli potrzebna zmiana opublikowanego tekstu prawnego, użyć nowej wersji zgodnie z [`legal_docs.py`](../../../../../../backend/app/services/legal_docs.py) i [`legal_texts.py`](../../../../../../backend/app/public_web/legal_texts.py).
- Nie publikować poufnej treści porady, danych dostępowych, sekretów ani danych użytkowników. Dowód może wskazywać datę konsultacji, zakres decyzji i sposób spełnienia warunków bez danych poufnych.

Przed kodowaniem wykonawca zapisuje projekt ekranu, rejestru oraz sposób aktualizacji informacji o źródłach. Jeśli wymaganie prawne lub koszt wymaga decyzji produktu, przedstawia je właścicielowi; sama implementacja ekranu nie zastępuje kwalifikacji ani spełnienia warunków.

**Poza zakresem:** wybór i podłączenie źródeł, niepowiązane zmiany regulaminu, płatne słowniki i publikacja aplikacji.

## Kryteria i testy

1. Każde źródło i narzędzie użyte w wydawanej wersji ma w rejestrze wymienione wyżej dane i aktualne warunki. Rejestr wskazuje, jak spełniono każdy mający zastosowanie obowiązek.
2. Zapisano kwalifikację źródeł i wykonanie obowiązków; źródła z nierozstrzygniętymi warunkami nie znajdują się w wydawanych danych. Przy zmianie doboru źródeł warunki sprawdza się ponownie. Jeśli była potrzebna konsultacja, zapisano jej niepoufny wynik i decyzję właściciela.
3. Na telefonie lub emulatorze sprawdzono dostępność ekranu, czytelność, odnośniki oraz działanie bez sieci. Testy sprawdzają komplet informacji dla źródeł i jawny stan błędu, jeśli wymaganych danych brakuje.
4. Nowe napisy mają wszystkie 17 lokalizacji; `python scripts\check_ui_strings.py`, odpowiednie testy Androida i lint przechodzą. Jeśli zmieniono opublikowany tekst prawny, testy potwierdzają nową wersję i zgodność manifestu.
5. Wyniki testów, źródła licencji, wersje danych i dowody spełnienia obowiązków są zapisane bez sekretów i danych poufnych. Brak konsultacji albo brak sprawdzenia na urządzeniu nie jest dowodem ukończenia.

## Zależności i dowody

- **Przygotowanie:** projekt i obowiązki wynikające z [E-006/F-003/T-004](../../F-003-darmowe-zrodla/tasks/T-004-wstepna-kwalifikacja-prawna.md).
- **Odbiór:** lista rzeczywiście użytych źródeł z [E-006/F-004](../../F-004-mapowanie-form/README.md), spełnienie ustalonych obowiązków i wyniki testów; konsultacja tylko jeśli konkretna kwestia jej wymagała. Wstępne dopuszczenie źródła do implementacji nie jest dowodem gotowej atrybucji.
- **Dowody:** brak — realizacja obowiązków i ekran nie zostały wykonane.
