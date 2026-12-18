---
paths:
  - "docs/**"
  - "*.md"
---

# Dokumentacja

- Epiki, feature'y i taski mają stałe ścieżki i ID według [zasady.md](../../docs/epics/zasady.md); nie zmieniamy numerów i nie przenosimy ukończonych do archiwum.
- Status zmieniamy razem w nagłówku dokumentu i w indeksie rodzica; `check_docs.py` sprawdza ich zgodność. Tylko właściciel ustawia `ready`.
- Każde twierdzenie o stanie („zrobione”, „zweryfikowane”) ma dowód: link do PR, komendę z wynikiem albo datowany wpis w `sources/`. Dokumenty w `sources/` i `docs/archive/` są datowanymi dowodami i nie opisują bieżącego kodu.
- Linki są względne wobec dokumentu; po zmianie nagłówka popraw kotwice, które do niego prowadzą.
- Dokumenty piszemy po polsku według [słownika terminów](../../docs/reference/slownik-terminow.md); `check_docs.py` sprawdza język.
