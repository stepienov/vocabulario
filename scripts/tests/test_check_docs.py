from scripts.check_docs import Repo, check_epics, check_language, check_links, github_slug, heading_anchors

EPIC = "docs/epics/E-001-x/README.md"
FEATURE = "docs/epics/E-001-x/features/F-001-y/README.md"
TASK = "docs/epics/E-001-x/features/F-001-y/tasks/T-001-z.md"


def _epics(epic_status="in_progress", feature_index="`in_progress`", feature_status="in_progress"):
    return {
        "docs/epics/README.md": (
            "| ID | Epic | Status | Priorytet |\n|---|---|---|---|\n"
            f"| E-001 | [X](./E-001-x/README.md) | `{epic_status}` — opis | Teraz |\n"
        ),
        EPIC: (
            "# E-001 · X\n\n**Status:** `in_progress`\n\n"
            "| Feature | Rezultat | Status |\n|---|---|---|\n"
            f"| [F-001](./features/F-001-y/README.md) | r | {feature_index} |\n"
        ),
        FEATURE: (
            f"# F-001\n\n**ID:** `E-001/F-001` · **Status:** `{feature_status}`\n\n"
            "**Task:** [T-001](./tasks/T-001-z.md), `ready`.\n"
        ),
        TASK: "# T-001\n\n**Status:** `ready`\n",
    }


def test_github_slug_keeps_polish_letters_and_drops_punctuation():
    assert github_slug("Historyczna polityka konta — 17.11.2026") == "historyczna-polityka-konta--17112026"
    assert github_slug("Zażółć `gęślą` **jaźń**") == "zażółć-gęślą-jaźń"
    assert github_slug("Link [w tekście](./a.md)") == "link-w-tekście"


def test_github_slug_strips_underscore_emphasis_but_keeps_literal_underscores():
    assert github_slug("_Historia_") == "historia"
    assert github_slug("__Ważne__ i _bardzo __ważne__ rzeczy_") == "ważne-i-bardzo-ważne-rzeczy"
    assert github_slug("Pole snake_case i `_prywatne_`") == "pole-snake_case-i-_prywatne_"
    assert github_slug(r"\_dosłownie\_") == "_dosłownie_"


def test_heading_anchors_number_duplicates_and_skip_code_blocks():
    text = "# A\n## A\n```\n# B\n```\n<a id=\"własna\"></a>\n"
    assert heading_anchors(text) == {"a", "a-1", "własna"}


def test_links_report_missing_file_and_anchor():
    repo = Repo({
        "docs/a.md": "[ok](./b.md#sekcja) [plik](./brak.md) [kotwica](b.md#inna) [www](https://x.io/y)\n",
        "docs/b.md": "## Sekcja\n",
    })
    errors = check_links(repo)
    assert len(errors) == 2
    assert "docs/a.md:1: plik nie istnieje w repo: ./brak.md" in errors
    assert "docs/a.md:1: brak kotwicy #inna w docs/b.md" in errors


def test_links_resolve_directories_root_paths_and_ignore_code():
    repo = Repo({
        "docs/a.md": (
            "[katalog](../src/) [z korzenia](/src/main.py#L3) [ta sama](#tytuł)\n"
            "`[nie](./brak.md)`\n```\n[nie](./brak.md)\n```\n"
            "[ref]: ../src/main.py\n# Tytuł\n"
        ),
        "src/main.py": "",
    })
    assert check_links(repo) == []


def test_links_skip_external_targets_without_network():
    repo = Repo({"docs/a.md": "[a](//example.com/docs) [b](https://x.io) [c](mailto:a@b.c)\n[d]: //example.com/x\n"})
    assert check_links(repo) == []


def test_links_outside_repo_and_untracked_targets_fail():
    repo = Repo({"a.md": "[poza](../poza.md)\n"})
    assert check_links(repo) == ["a.md:1: plik nie istnieje w repo: ../poza.md"]


def test_epics_consistent_tree_passes():
    assert check_epics(Repo(_epics())) == []


def test_epics_report_index_mismatch():
    errors = check_epics(Repo(_epics(feature_index="`done`")))
    assert errors == [
        f"{EPIC}:7: status `done` w indeksie, a `in_progress` w nagłówku {FEATURE}"
    ]


def test_epics_report_missing_status_in_index_row():
    errors = check_epics(Repo(_epics(feature_index="w toku")))
    assert errors == [f"{EPIC}:7: brak statusu dla {FEATURE}"]


def test_epics_report_unknown_status_and_missing_header():
    files = _epics(feature_status="wip")
    files[TASK] = "# T-001\n\nbez statusu\n"
    errors = check_epics(Repo(files))
    assert f"{FEATURE}: nieznany status `wip` (dozwolone: draft, ready, in_progress, blocked, verification_required, done, parked, cancelled)" in errors
    assert any(e.startswith(f"{TASK}: brak `**Status:**") for e in errors)


def test_epics_report_child_missing_from_index():
    files = _epics()
    files[FEATURE] = files[FEATURE].replace("**Task:** [T-001](./tasks/T-001-z.md), `ready`.\n", "")
    assert check_epics(Repo(files)) == [f"{TASK}: brak wpisu ze statusem w indeksie {FEATURE}"]


def test_epics_ignore_section_links_and_prefer_table_rows():
    files = _epics()
    files[EPIC] += "\nZob. [sekcję](./features/F-001-y/README.md#zakres), `done`.\n"
    files[EPIC] += "W prozie [F-001](./features/F-001-y/README.md) bywa `draft`.\n"
    assert check_epics(Repo(files)) == []


ENGLISH = (
    "# Guide\n\nThis document describes how the application is started and which settings must be "
    "changed before the first release. Every rule here applies to all contributors.\n"
)
SPANISH = (
    "# Guía\n\nEste documento describe cómo se inicia la aplicación y qué ajustes deben cambiarse "
    "antes de la primera versión. Todas las reglas se aplican a los colaboradores del proyecto.\n"
)
POLISH = (
    "# Przewodnik\n\nDokument opisuje, jak uruchomić aplikację i które ustawienia trzeba zmienić "
    "przed pierwszym wydaniem. Każda reguła dotyczy wszystkich osób pracujących nad projektem.\n"
)


def test_language_reports_english_and_spanish_documents():
    repo = Repo({"docs/setup/a.md": ENGLISH, "docs/b.md": SPANISH, "docs/c.md": POLISH})
    assert check_language(repo, frozenset()) == [
        "docs/b.md: dokument nie jest po polsku (D-019, docs/epics/zasady.md)",
        "docs/setup/a.md: dokument nie jest po polsku (D-019, docs/epics/zasady.md)",
    ]


def test_language_skips_legal_texts_sources_and_archive():
    repo = Repo({
        "docs/reference/dokumenty-prawne/terms.en.md": ENGLISH,
        "docs/reference/dokumenty-prawne/terms.es.md": SPANISH,
        "docs/epics/E-001-x/sources/audit.md": ENGLISH,
        "docs/archive/audits/old.md": ENGLISH,
    })
    assert check_language(repo, frozenset()) == []
    repo = Repo({"docs/reference/dokumenty-prawne/README.md": ENGLISH})
    assert len(check_language(repo, frozenset())) == 1


def test_language_accepts_polish_with_code_identifiers_and_english_terms():
    text = (
        "# Wdrożenie backendu\n\n"
        "Worker pobiera job z kolejki i zapisuje wynik w cache; endpoint `GET /health/ready` "
        "zwraca status dopiero po seedzie. Feature flag, prompt i timeout ustawia się w Railway.\n\n"
        "> This quote from the official documentation is not translated and must be ignored here.\n\n"
        "```\n" + "the worker is started with the following command and all of the options\n" * 20 + "```\n"
    )
    assert check_language(Repo({"docs/setup/a.md": text}), frozenset()) == []


def test_language_ignores_indented_code_and_fences_inside_lists():
    command = "This document contains the command and all available options for the worker.\n"
    indented = POLISH + "\n" + ("    " + command) * 10 + "\n" + ("\t" + command) * 10
    fenced = POLISH + "\n1. Uruchom:\n\n    ```\n" + ("    " + command) * 20 + "    ```\n"
    assert check_language(Repo({"a.md": indented, "b.md": fenced}), frozenset()) == []


def test_language_still_counts_nested_list_text():
    text = "# Guide\n\n- Start\n\n" + "    - This rule applies to all contributors of the project.\n" * 4
    assert len(check_language(Repo({"a.md": text}), frozenset())) == 1


def test_links_skip_indented_code_but_check_list_text_and_text_after_code():
    text = (
        "Tekst\n\n    [kod](./brak1.md)\n\n    [kod](./brak2.md)\n\n"
        "- punkt\n\n    [lista](./brak3.md)\n\n    ```\n    [kod](./brak4.md)\n    ```\n\n"
        "Akapit\n    [dalszy ciąg](./brak5.md)\n"
    )
    assert check_links(Repo({"a.md": text})) == [
        "a.md:9: plik nie istnieje w repo: ./brak3.md",
        "a.md:16: plik nie istnieje w repo: ./brak5.md",
    ]


def test_language_does_not_judge_very_short_documents():
    assert check_language(Repo({"docs/a.md": "# Read me first\n"}), frozenset()) == []


def test_language_pending_list_must_shrink_after_translation():
    repo = Repo({"a.md": ENGLISH, "b.md": POLISH})
    assert check_language(repo, frozenset({"a.md", "b.md", "c.md"})) == [
        "c.md: nie ma takiego pliku; usuń go z PENDING_TRANSLATION",
        "b.md: dokument jest już po polsku; usuń go z PENDING_TRANSLATION",
    ]
