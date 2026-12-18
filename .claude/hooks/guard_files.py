"""Strażnik plików (E-007/F-002): odrzuca odczyt, zapis i wyszukiwanie chronionych plików.

Hook `PreToolUse` dla Read, Edit, Write, NotebookEdit, Grep i Glob. Wzorce są w `guard_patterns.json`.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from guard_common import is_allowed_template, is_protected, normalize, patterns, relative, run  # noqa: E402

PATH_FIELDS = {
    "Read": ("file_path",),
    "Edit": ("file_path",),
    "Write": ("file_path",),
    "MultiEdit": ("file_path",),
    "NotebookEdit": ("notebook_path",),
}


def glob_to_regex(glob: str) -> re.Pattern:
    """Tłumaczy wzorzec glob (`**`, `*`, `?`, `{a,b}`, `[...]`) na wyrażenie regularne."""
    out, i = "", 0
    while i < len(glob):
        ch = glob[i]
        if glob.startswith("**/", i):
            out += "(?:.*/)?"
            i += 3
            continue
        if glob.startswith("**", i):
            out += ".*"
            i += 2
            continue
        if ch == "*":
            out += "[^/]*"
        elif ch == "?":
            out += "[^/]"
        elif ch == "{":
            end = glob.find("}", i)
            if end == -1:
                out += re.escape(ch)
            else:
                out += "(?:" + "|".join(re.escape(p) for p in glob[i + 1 : end].split(",")) + ")"
                i = end
        elif ch == "[":
            end = glob.find("]", i)
            if end == -1:
                out += re.escape(ch)
            else:
                body = glob[i + 1 : end].replace("\\", "\\\\")
                if body.startswith("!"):
                    body = "^" + body[1:]
                out += "[" + body + "]"
                i = end
        else:
            out += re.escape(ch)
        i += 1
    return re.compile(out + "$")


def glob_hits_protected(glob: str, base: str, require_literal: bool = True) -> bool:
    """Czy filtr glob w katalogu `base` może wybrać chroniony plik.

    Przy `require_literal` wzorzec musi też nazywać chroniony plik wprost: ogólny wzorzec
    (np. `**/*.py`) poza kontenerem chronionych katalogów nie jest odrzucany, bo `Grep`
    pomija pliki z `.gitignore`, a `Glob` zwraca tylko nazwy.
    """
    pattern = normalize(glob)
    if not pattern or is_allowed_template(pattern):
        return False
    if require_literal and not any(lit in pattern for lit in patterns()["protected_name_literals"]):
        return False
    rx = glob_to_regex(pattern)
    for candidate in patterns()["glob_candidates"]:
        if base:
            if not candidate.startswith(base + "/"):
                continue
            candidate = candidate[len(base) + 1 :]
        if rx.match(candidate) or ("/" not in pattern and rx.match(candidate.rsplit("/", 1)[-1])):
            return True
    return False


def decide(payload: dict):
    tool = payload.get("tool_name", "")
    data = payload.get("tool_input") or {}

    if tool in PATH_FIELDS:
        for field in PATH_FIELDS[tool]:
            value = data.get(field)
            if value and is_protected(relative(value, payload)):
                return "deny", f"{tool} na chronionym pliku `{value}` jest zabroniony (sekrety, podpis lub dane z produkcji)"
        return None

    if tool in ("Grep", "Glob"):
        base = relative(data.get("path") or "", payload)
        if is_protected(base):
            return "deny", f"{tool} w chronionym katalogu `{data.get('path')}` jest zabroniony"
        container = tool == "Grep" and any(re.search(rx, base) for rx in patterns()["grep_containers"])
        filters = [data.get("glob")] if tool == "Grep" else [data.get("pattern")]
        filters = [f for f in filters if f]
        for flt in filters:
            if is_protected(relative(flt, payload)) or glob_hits_protected(flt, base, require_literal=not container):
                return "deny", f"{tool} z filtrem `{flt}` może wybrać chroniony plik"
        file_type = (data.get("type") or "").lower()
        if file_type and any(lit.strip(".") in file_type for lit in patterns()["protected_name_literals"]):
            return "deny", f"{tool} z typem `{file_type}` może wybrać chroniony plik"
        if container and not filters:
            return "deny", (
                f"Grep w `{data.get('path')}` bez filtra przeszukałby chronione podkatalogi; "
                "wskaż konkretny podkatalog albo podaj `glob`"
            )
        return None
    return None


if __name__ == "__main__":
    raise SystemExit(run(decide))
