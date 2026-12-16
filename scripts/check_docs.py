#!/usr/bin/env python3
"""Kontrola dokumentacji: linki i kotwice w Markdown, statusy epików i język.

E-007/F-009 etap 1b i E-007/F-012 etap 1. Sprawdza tylko pliki śledzone przez Git, bez sieci:
- link względny prowadzi do śledzonego pliku albo katalogu, a kotwica do istniejącego
  nagłówka (lub `<a id>`) docelowego pliku Markdown;
- każdy README epica i feature'a oraz każdy task ma w nagłówku `**Status:** `...``
  z listy w docs/epics/zasady.md i jest w indeksie rodzica: w tabeli z kolumną
  „Status” albo, gdy feature ma jeden task, w linii z linkiem i statusem (np. `**Task:**`);
  status w indeksie zgadza się z nagłówkiem;
- utrzymywany dokument jest po polsku (D-019). Poza kontrolą są `sources/`, archiwum
  i wersje językowe tekstów prawnych.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections.abc import Iterable, Iterator
from pathlib import PurePosixPath
from urllib.parse import unquote

STATUSES = (
    "draft",
    "ready",
    "in_progress",
    "blocked",
    "verification_required",
    "done",
    "parked",
    "cancelled",
)
_STATUS_TOKEN = re.compile(r"`(" + "|".join(STATUSES) + r")`")
# Etap 3 F-009 ujednolici nagłówki; na razie status może stać po `**ID:**` w tej samej linii.
_HEADER_STATUS = re.compile(r"\*\*Status:\*\*\s*`([^`]+)`")
# Status ma być na początku dokumentu, nie gdzieś w treści.
_HEADER_MAX_LINE = 10

_INLINE_LINK = re.compile(r"!?\[(?:[^\[\]]|\[[^\[\]]*\])*\]\(\s*(<[^>]*>|[^)\s]+)(?:\s+[\"'][^\"']*[\"'])?\s*\)")
_REFERENCE_DEF = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*(<[^>]*>|\S+)")
_INLINE_CODE = re.compile(r"(`+).*?\1")
# Link zewnętrzny: ze schematem (`https:`, `mailto:`) albo bez niego (`//example.com`).
_EXTERNAL = re.compile(r"^(?:[a-zA-Z][a-zA-Z0-9+.-]*:|//)")
# `_kursywa_` i `__pogrubienie__`; podkreślenie wewnątrz słowa (`snake_case`) to zwykły znak.
_UNDERSCORE_EMPHASIS = re.compile(r"(?<!\w)(_{1,3})(?=\S)(.+?)(?<=\S)\1(?!\w)")
_FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
_LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d{1,9}[.)])\s+\S")
_CODE_INDENT = re.compile(r"^(?: {4}| {0,3}\t)")
_HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(.*?)\s*#*\s*$")
_HTML_ANCHOR = re.compile(r"<a\s+[^>]*(?:name|id)=[\"']([^\"']+)[\"']", re.I)

_EPIC_DOC = re.compile(r"^docs/epics/E-\d{3,}[^/]*/README\.md$")
_FEATURE_DOC = re.compile(r"^docs/epics/E-\d{3,}[^/]*/features/F-\d{3,}[^/]*/README\.md$")
_TASK_DOC = re.compile(r"^docs/epics/E-\d{3,}[^/]*/features/F-\d{3,}[^/]*/tasks/T-\d{3,}[^/]*\.md$")
EPICS_INDEX = "docs/epics/README.md"

# Datowane dowody i teksty prawne dla użytkowników; cała reszta Markdown jest utrzymywana.
_LANGUAGE_EXEMPT = re.compile(
    r"^docs/archive/|^docs/epics/E-\d{3,}[^/]*/(?:.*/)?sources/"
    r"|^docs/reference/dokumenty-prawne/[^/]+\.(?:en|es|pl)\.md$"
)
_E007 = "docs/epics/E-007-claude-code-workflow/"
# Dokumenty do przetłumaczenia w F-012 etap 2. Przetłumaczony plik trzeba stąd usunąć
# (kontrola tego pilnuje); nowych plików nie dopisujemy.
PENDING_TRANSLATION = frozenset({
    ".github/copilot-instructions.md",
    "e2e/README.md",
    _E007 + "README.md",
    _E007 + "features/F-001-repository-foundation/README.md",
    _E007 + "features/F-002-guardrails-and-hooks/README.md",
    _E007 + "features/F-003-project-skills/README.md",
    _E007 + "features/F-004-specialised-subagents/README.md",
    _E007 + "features/F-005-delivery-workflow/README.md",
    _E007 + "features/F-006-project-mcp-server/README.md",
    _E007 + "features/F-007-agent-sdk-tooling/README.md",
    _E007 + "features/F-008-adoption-and-measurement/README.md",
    _E007 + "features/F-009-repository-cleanup/README.md",
    _E007 + "features/F-010-repository-steward/README.md",
    _E007 + "features/F-011-multi-agent-workflows/README.md",
})
# Polskie słowa funkcyjne, których nie ma w angielskim ani hiszpańskim (dlatego bez „a”, „do”, „to”, „no”).
_POLISH_WORDS = frozenset(
    "się nie jest są oraz dla przez które który która że jako albo lub tylko gdy przed przy już "
    "jeśli jego jej od ze z na po bez tym tego czy być może żeby także tej te jak".split()
)
_POLISH_LETTERS = frozenset("ąćęłńśźż")  # bez „ó”, które jest też w hiszpańskim
# 13.12.2026: dokumenty polskie miały co najmniej 15% takich słów, obcojęzyczne najwyżej 2%.
_MIN_POLISH_SHARE = 0.10
_MIN_WORDS = 20  # krótszego tekstu nie da się wiarygodnie ocenić


class Repo:
    """Śledzone pliki repozytorium; ścieżki POSIX względem katalogu głównego."""

    def __init__(self, files: dict[str, str]):
        self.files = files
        self.dirs = {str(p) for f in files for p in PurePosixPath(f).parents if str(p) != "."}
        self._anchors: dict[str, set[str]] = {}

    @classmethod
    def from_git(cls, root: str) -> Repo:
        names = subprocess.check_output(
            ["git", "ls-files", "-z"], cwd=root, text=True, encoding="utf-8"
        ).split("\0")
        files = {}
        for name in filter(None, names):
            if name.endswith(".md"):
                try:
                    with open(f"{root}/{name}", encoding="utf-8") as handle:
                        files[name] = handle.read()
                except FileNotFoundError:
                    continue  # usunięty w drzewie roboczym, jeszcze nie w indeksie
            else:
                files[name] = ""
        return cls(files)

    def markdown(self) -> list[str]:
        return sorted(name for name in self.files if name.endswith(".md"))

    def anchors(self, name: str) -> set[str]:
        if name not in self._anchors:
            self._anchors[name] = heading_anchors(self.files[name])
        return self._anchors[name]


def _strip_underscore_emphasis(text: str) -> str:
    """Usuwa `_` użyte jako wyróżnienie; zostawia je w kodzie i po `\\`."""
    literal = "\0"
    text = _INLINE_CODE.sub(lambda match: match.group().replace("_", literal), text)
    text = text.replace("\\_", literal)
    previous = None
    while previous != text:  # wyróżnienia mogą być zagnieżdżone
        previous = text
        text = _UNDERSCORE_EMPHASIS.sub(r"\2", text)
    return text.replace(literal, "_")


def github_slug(heading: str) -> str:
    """Kotwica nagłówka liczona jak na GitHubie (bez sufiksu duplikatu)."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading)  # link → jego tekst
    text = re.sub(r"<[^>]+>", "", text)  # znaczniki HTML
    text = _strip_underscore_emphasis(text)
    text = text.replace("`", "").replace("*", "")
    text = text.strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def _prose_lines(text: str) -> Iterator[tuple[int, str]]:
    """Linie poza blokami kodu: ogrodzonymi (także w listach) i wciętymi.

    Wcięcie wewnątrz listy to zwykle dalszy tekst punktu, więc blok wcięty rozpoznajemy
    tylko poza listą i po pustej linii.
    """
    fence: str | None = None
    in_list = False
    in_indented = False
    after_blank = True
    for number, line in enumerate(text.splitlines(), 1):
        match = _FENCE.match(line)
        if fence is not None:
            if match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence):
                fence = None
                after_blank = False
            continue
        if not line.strip():
            after_blank = True
            yield number, line
            continue
        if not in_list and (after_blank or in_indented) and _CODE_INDENT.match(line):
            in_indented = True
            after_blank = False
            continue
        in_indented = False
        if _LIST_ITEM.match(line):
            in_list = True
        elif not line[0].isspace() and (after_blank or match or _HEADING.match(line)):
            in_list = False  # tekst bez wcięcia po pustej linii, blok kodu albo nagłówek kończy listę
        after_blank = False
        if match and (in_list or not _CODE_INDENT.match(line)):
            fence = match.group(1)
            continue
        yield number, line


def heading_anchors(text: str) -> set[str]:
    anchors: set[str] = set()
    seen: dict[str, int] = {}
    for _, line in _prose_lines(text):
        anchors.update(_HTML_ANCHOR.findall(line))
        match = _HEADING.match(line)
        if not match:
            continue
        slug = github_slug(match.group(1))
        count = seen.get(slug, 0)
        seen[slug] = count + 1
        anchors.add(slug if count == 0 else f"{slug}-{count}")
    return anchors


def iter_links(text: str) -> Iterator[tuple[int, str]]:
    for number, line in _prose_lines(text):
        line = _INLINE_CODE.sub("", line)
        for target in _INLINE_LINK.findall(line):
            yield number, target
        match = _REFERENCE_DEF.match(line)
        if match:
            yield number, match.group(1)


def resolve(source: str, path: str) -> str:
    """Ścieżka linku względem pliku źródłowego; `..` poza repo daje ścieżkę z `..`."""
    base = [] if path.startswith("/") else list(PurePosixPath(source).parent.parts)
    for part in PurePosixPath(path.lstrip("/")).parts:
        if part == "..":
            if base:
                base.pop()
            else:
                return "../" + path
        elif part != ".":
            base.append(part)
    return "/".join(base)


def check_links(repo: Repo) -> list[str]:
    errors = []
    for source in repo.markdown():
        for number, raw in iter_links(repo.files[source]):
            target = raw[1:-1] if raw.startswith("<") else raw
            if not target or _EXTERNAL.match(target):
                continue  # link zewnętrzny albo mailto: — bez sieci
            path, _, fragment = target.partition("#")
            path = unquote(path)
            name = resolve(source, path) if path else source
            where = f"{source}:{number}"
            if name not in repo.files and name.rstrip("/") not in repo.dirs:
                errors.append(f"{where}: plik nie istnieje w repo: {raw}")
                continue
            if fragment and name.endswith(".md"):
                if unquote(fragment).lower() not in repo.anchors(name):
                    errors.append(f"{where}: brak kotwicy #{fragment} w {name}")
    return errors


def _parent_index(name: str) -> str:
    path = PurePosixPath(name)
    if _TASK_DOC.match(name):
        return str(path.parent.parent / "README.md")
    if _FEATURE_DOC.match(name):
        return str(path.parent.parent.parent / "README.md")
    return EPICS_INDEX


def _split_row(line: str) -> list[str]:
    cells = re.split(r"(?<!\\)\|", line.strip())
    if cells and cells[0] == "":
        cells = cells[1:]
    if cells and cells[-1] == "":
        cells = cells[:-1]
    return [cell.strip() for cell in cells]


def _line_targets(parent: str, line: str) -> Iterator[str]:
    """Cele linków do całych dokumentów; link z kotwicą wskazuje sekcję, nie wpis indeksu."""
    for _, target in iter_links(line):
        if target and "#" not in target and not _EXTERNAL.match(target):
            yield resolve(parent, unquote(target))


def _status_rows(repo: Repo, parent: str) -> Iterator[tuple[int, str, str | None, bool]]:
    """(linia, cel linku, status, czy z tabeli) dla wpisów indeksu.

    Wiersz tabeli z kolumną „Status” daje status z tej kolumny. Linia poza tabelą
    daje pierwszy status w linii i liczy się tylko, gdy dziecka nie ma w żadnej tabeli.
    """
    lines = repo.files[parent].splitlines()
    status_col: int | None = None
    for index, line in enumerate(lines):
        if not line.lstrip().startswith("|"):
            status_col = None
            token = _STATUS_TOKEN.search(line)
            if token:
                for target in _line_targets(parent, line):
                    yield index + 1, target, token.group(1), False
            continue
        nxt = lines[index + 1] if index + 1 < len(lines) else ""
        if re.fullmatch(r"\s*\|?(\s*:?-{3,}:?\s*\|)+\s*:?-*:?\s*\|?\s*", nxt):
            headers = [cell.lower() for cell in _split_row(line)]
            status_col = headers.index("status") if "status" in headers else None
            continue
        if status_col is None or re.fullmatch(r"[\s|:-]+", line):
            continue
        cells = _split_row(line)
        cell = cells[status_col] if status_col < len(cells) else ""
        token = _STATUS_TOKEN.search(cell)
        for target in _line_targets(parent, line):
            yield index + 1, target, token.group(1) if token else None, True


def check_epics(repo: Repo) -> list[str]:
    errors = []
    docs = [n for n in repo.markdown() if _EPIC_DOC.match(n) or _FEATURE_DOC.match(n) or _TASK_DOC.match(n)]
    rows: dict[str, list[tuple[int, str, str | None, bool]]] = {}
    for name in docs:
        text = repo.files[name]
        match = _HEADER_STATUS.search(text)
        if not match or text.count("\n", 0, match.start()) >= _HEADER_MAX_LINE:
            errors.append(f"{name}: brak `**Status:** `...`` w pierwszych {_HEADER_MAX_LINE} liniach")
            continue
        status = match.group(1)
        if status not in STATUSES:
            errors.append(f"{name}: nieznany status `{status}` (dozwolone: {', '.join(STATUSES)})")
            continue
        parent = _parent_index(name)
        if parent not in repo.files:
            errors.append(f"{name}: brak indeksu rodzica {parent}")
            continue
        if parent not in rows:
            rows[parent] = list(_status_rows(repo, parent))
        entries = [row for row in rows[parent] if row[1] == name]
        in_table = [row for row in entries if row[3]]
        listed = [(line, st) for line, _, st, _ in (in_table or entries)]
        if not listed:
            errors.append(f"{name}: brak wpisu ze statusem w indeksie {parent}")
            continue
        for line, indexed in listed:
            if indexed is None:
                errors.append(f"{parent}:{line}: brak statusu dla {name}")
            elif indexed != status:
                errors.append(
                    f"{parent}:{line}: status `{indexed}` w indeksie, a `{status}` w nagłówku {name}"
                )
    return errors


def _prose_words(text: str) -> list[str]:
    """Słowa z prozy: bez bloków kodu, kodu w linii, cytatów, celów linków i znaczników HTML."""
    lines = (line for _, line in _prose_lines(text) if not line.lstrip().startswith(">"))
    prose = _INLINE_CODE.sub(" ", "\n".join(lines))
    prose = re.sub(r"\]\([^)]*\)", "]", prose)
    prose = re.sub(r"https?://\S+|<[^>]+>", " ", prose)
    return [word.lower() for word in re.findall(r"[^\W\d_]+", prose)]


def is_polish(text: str) -> bool | None:
    """None, gdy tekst jest za krótki, żeby ocenić język."""
    words = _prose_words(text)
    if len(words) < _MIN_WORDS:
        return None
    polish = sum(word in _POLISH_WORDS or not _POLISH_LETTERS.isdisjoint(word) for word in words)
    return polish / len(words) >= _MIN_POLISH_SHARE


def check_language(repo: Repo, pending: frozenset[str] = PENDING_TRANSLATION) -> list[str]:
    errors = [
        f"{name}: nie ma takiego pliku; usuń go z PENDING_TRANSLATION"
        for name in sorted(pending)
        if name not in repo.files
    ]
    for name in repo.markdown():
        if _LANGUAGE_EXEMPT.search(name):
            continue
        polish = is_polish(repo.files[name])
        if name in pending:
            if polish:
                errors.append(f"{name}: dokument jest już po polsku; usuń go z PENDING_TRANSLATION")
        elif polish is False:
            errors.append(f"{name}: dokument nie jest po polsku (D-019, docs/epics/zasady.md)")
    return errors


def run_checks(repo: Repo) -> list[str]:
    return check_links(repo) + check_epics(repo) + check_language(repo)


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", default=".", help="katalog główny repozytorium")
    args = parser.parse_args(list(argv) if argv is not None else None)
    repo = Repo.from_git(args.root)
    errors = run_checks(repo)
    for error in errors:
        print(error)
    if errors:
        print(f"\n{len(errors)} problem(ów) w dokumentacji")
        return 1
    print(f"Dokumentacja OK: {len(repo.markdown())} plików Markdown")
    return 0


if __name__ == "__main__":
    sys.exit(main())
