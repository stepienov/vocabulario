"""Strażnik powłoki (E-007/F-002): odrzuca niebezpieczne komendy Bash i PowerShell.

Hook `PreToolUse` dla Bash i PowerShell. Reguły prefiksowe w uprawnieniach nie widzą flag w
dowolnym miejscu komendy, więc strażnik dzieli komendę na części i sprawdza każdą z nich:
chronione pliki, Git po normalizacji, scalanie, sekrety GitHub, Railway, produkcja, zmienne
środowiska z sekretami i `adb`. Wzorce są w `guard_patterns.json`.
"""

from __future__ import annotations

import os
import re
import shlex
import subprocess
import sys
from fnmatch import fnmatch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from guard_common import is_allowed_template, is_protected, normalize, patterns, relative, run  # noqa: E402
from guard_plan import PROTECTED_BRANCHES, check_branch, repo_state  # noqa: E402

WRAPPERS = {
    "sudo", "env", "command", "exec", "time", "nohup", "nice", "timeout", "xargs", "npx", "bunx", "pnpx", "&", "call", ".",
}
# Opcje wrapperów, które biorą argument; bez nich `sudo -u root git push --force` ukryłby właściwe polecenie.
WRAPPER_OPTS_WITH_ARG = {
    "sudo": {"-u", "-g", "-h", "-p", "-C", "-D", "-r", "-t", "-U", "-T", "--user", "--group", "--host", "--prompt",
             "--chdir", "--role", "--type", "--other-user", "--command-timeout", "--close-from"},
    "env": {"-u", "-C", "--unset", "--chdir"},
    "exec": {"-a"},
    "nice": {"-n", "--adjustment"},
    "timeout": {"-s", "-k", "--signal", "--kill-after"},
    "xargs": {"-n", "-I", "-i", "-P", "-d", "-L", "-l", "-s", "-E", "-e", "-a", "--max-args", "--replace",
              "--max-procs", "--delimiter", "--max-lines", "--max-chars", "--eof", "--arg-file"},
}
# Słowa kluczowe przed właściwym poleceniem (`if x; then git push --force; fi`, `f() { ...; }`).
SHELL_KEYWORDS = {"{", "}", "!", "if", "then", "else", "elif", "do", "while", "until", "begin", "process", "end"}
# Dynamiczne wykonanie: argumenty są komendą.
EVALUATORS = {"eval", "iex", "invoke-expression"}
START_PROCESS = {"start-process", "saps", "start"}
START_PROCESS_FLAGS_WITH_ARG = {"-workingdirectory", "-verb", "-windowstyle", "-redirectstandardoutput",
                                "-redirectstandarderror", "-redirectstandardinput", "-credential"}
ALIAS_DEFINERS = {"set-alias", "new-alias", "sal", "nal"}
SHELL_INNER = {"bash", "sh", "zsh", "dash", "ksh", "powershell", "pwsh", "cmd"}
INNER_FLAGS = {"-c", "/c", "/k"}
# Opcje powershell.exe/pwsh z argumentem, które nie są komendą (przy komendzie podanej bez `-Command`).
PS_OPTS_WITH_ARG = {"-executionpolicy", "-ep", "-ex", "-windowstyle", "-w", "-version", "-v", "-outputformat", "-of",
                    "-inputformat", "-if", "-configurationname", "-workingdirectory", "-wd", "-psconsolefile"}
GIT_GLOBAL_WITH_ARG = {"-c", "-C", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env"}
TOKEN_SPLIT = re.compile(r"[=<>,:;()'\"]")
Decision = tuple[str, str] | None


def tool_name(token: str) -> str:
    base = normalize(token).rsplit("/", 1)[-1]
    return re.sub(r"\.(exe|cmd|bat|ps1)$", "", base)


def split_tokens(segment: str, powershell: bool = False) -> list[str]:
    """Dzieli część komendy na słowa; PowerShell nie traktuje `\\` jako znaku ucieczki."""
    try:
        tokens = shlex.split(segment, posix=not powershell)
    except ValueError:
        return segment.split()
    return [t[1:-1] if len(t) > 1 and t[0] == t[-1] and t[0] in "'\"" else t for t in tokens]


HEREDOC = re.compile(r"<<-?\s*(['\"])(\w+)\1[^\n]*\n.*?\n\s*\2\s*(?=\n|$)", re.S)
HERESTRING = re.compile(r"@'\r?\n.*?\r?\n'@", re.S)
# Program, który wykonuje swoje wejście jako kod: wtedy treść heredoca jest komendą, a nie danymi.
INTERPRETER = re.compile(
    r"(?i)(?:^|[\s|;&(])(?:bash|sh|zsh|dash|ksh|fish|pwsh|powershell|cmd|python[\d.]*|py|node|deno|bun|perl|ruby|php"
    r"|eval|source|xargs|exec|iex|invoke-expression|invoke-command|icm)(?:\.exe)?(?=$|[\s|;&)<])"
)
SCRIPT_RUNNERS = re.compile(r"(?i)\b(?:iex|invoke-expression|invoke-command|icm|scriptblock|powershell|pwsh)\b|&\s*\(")


def strip_literal_bodies(command: str) -> str:
    """Usuwa treść dosłownych heredoców (`<<'EOF'`) i here-stringów PowerShell (`@'...'@`).

    Zwykle to opis commita lub PR, który może wspominać `.env`. Treść zostaje do analizy, gdy
    trafia do interpretera (`bash <<'EOF'`, `Invoke-Expression @'...'@`), bo wtedy jest wykonywana.
    """

    def heredoc(m: re.Match) -> str:
        line_start = command.rfind("\n", 0, m.start()) + 1
        opening = command[line_start : m.start()] + m.group(0).split("\n", 1)[0]
        return m.group(0) if INTERPRETER.search(opening) else m.group(0).split("\n", 1)[0]

    command = HEREDOC.sub(heredoc, command)
    if SCRIPT_RUNNERS.search(command):
        return command
    return HERESTRING.sub("''", command)


def segments(command: str, powershell: bool = False) -> list[str]:
    """Dzieli komendę na części poza cudzysłowami pojedynczymi (operatory, podstawienia komend)."""
    command = strip_literal_bodies(command)
    # kontynuacja linii: `\` + nowa linia w Bash, backtick + nowa linia w PowerShell
    command = re.sub(r"`\r?\n" if powershell else r"\\\r?\n", "", command)
    parts, current, quote, i = [], [], None, 0
    while i < len(command):
        ch = command[i]
        if quote == "'":
            current.append(ch)
            if ch == "'":
                quote = None
        elif ch == "'" and quote is None:
            quote = "'"
            current.append(ch)
        elif ch == '"':
            quote = None if quote == '"' else '"'
            current.append(ch)
        elif command.startswith("$(", i) or (ch == "`" and not powershell):
            parts.append("".join(current))
            current = []
            i += 2 if ch == "$" else 1
            continue
        elif quote is None and ch in ";|&\n()":
            parts.append("".join(current))
            current = []
        else:
            current.append(ch)
        i += 1
    parts.append("".join(current))
    return [p.strip() for p in parts if p.strip()]


def skip_wrapper(tokens: list[str], i: int, name: str) -> tuple[list[str], int]:
    """Przechodzi przez wrapper i jego opcje (z argumentami, `--`, `env -S`); zwraca pozycję polecenia."""
    with_arg = WRAPPER_OPTS_WITH_ARG.get(name, set())
    i += 1
    while i < len(tokens):
        tok = tokens[i]
        if tok == "--":
            i += 1
            break
        if name == "env" and tok == "-":
            i += 1
            continue
        if not tok.startswith("-") or tok == "-":
            break
        flag, eq, value = tok.partition("=")
        if name == "env" and flag in ("-S", "--split-string"):
            consumed = 1 if eq else 2
            value = value if eq else (tokens[i + 1] if i + 1 < len(tokens) else "")
            tokens = tokens[:i] + split_tokens(value) + tokens[i + consumed :]
            continue
        i += 2 if flag in with_arg and not eq else 1
    if name == "timeout" and i < len(tokens):
        i += 1  # czas trwania
    return tokens, i


def is_assignment(token: str) -> bool:
    return bool(re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", token))


def command_words(tokens: list[str]) -> list[str]:
    """Usuwa przypisania zmiennych i wrappery z opcjami (`sudo`, `env`, `&`, `uv run`, `python -m uv run`).

    Samo `env` (z opcjami lub przypisaniami, bez polecenia) zostaje jako `["env"]`, bo wypisuje środowisko.
    """
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        name = tool_name(tok)
        if is_assignment(tok) or name in SHELL_KEYWORDS:
            i += 1
        elif name == "function":
            i += 2  # `function nazwa { ... }`: ciało funkcji to zwykła komenda
        elif name in WRAPPERS:
            tokens, j = skip_wrapper(tokens, i, name)
            while j < len(tokens) and is_assignment(tokens[j]):
                j += 1
            if name == "env" and j >= len(tokens):
                return ["env"]
            i = j
        elif name in ("uv", "uvx"):
            i += 1
            while i < len(tokens) and (tokens[i] == "run" or tokens[i].startswith("-")):
                i += 1 if tokens[i] in ("run",) or "=" in tokens[i] or tokens[i] in ("--frozen",) else 2
        elif name.startswith("python") and tokens[i + 1 : i + 3] == ["-m", "uv"]:
            # `python -m uv run ...` to to samo co `uv run ...`: przechodzimy dalej do opcji `uv`
            tokens = tokens[:i] + ["uv"] + tokens[i + 3 :]
        else:
            break
    return tokens[i:]


def flag_present(args: list[str], long_flags: set[str], short: str | None = None) -> bool:
    for arg in args:
        if arg in long_flags or any(arg.startswith(f + "=") for f in long_flags if f.startswith("--")):
            return True
        if short and re.fullmatch(r"-[A-Za-z]+", arg) and short in arg[1:]:
            return True
    return False


def expand_braces(word: str, limit: int = 64) -> list[str]:
    """Rozwija klamry jak Bash (`{,.env}`, `.{e,x}nv`), od najgłębszych, najwyżej `limit` wariantów."""
    match = re.search(r"\{([^{}]*,[^{}]*)\}", word)
    if not match:
        return [word]
    out: list[str] = []
    for alt in match.group(1).split(","):
        out.extend(expand_braces(word[: match.start()] + alt + word[match.end() :], limit))
        if len(out) >= limit:
            break
    return out[:limit]


def check_paths(tokens: list[str], payload: dict) -> Decision:
    variants = [v for tok in tokens for v in ([tok] + expand_braces(tok)[: 64 if "{" in tok else 0])]
    for tok in variants:
        for part in [tok, *TOKEN_SPLIT.split(tok)]:
            part = part.strip()
            if not part:
                continue
            rel = relative(part, payload)
            if is_protected(rel):
                return "deny", f"komenda odwołuje się do chronionego pliku `{part}`"
            if any(ch in part for ch in "*?[") and not is_allowed_template(normalize(part)):
                for candidate in patterns()["glob_candidates"]:
                    if fnmatch(candidate, normalize(part)) or fnmatch(candidate.rsplit("/", 1)[-1], normalize(part)):
                        return "deny", f"wzorzec `{part}` może wybrać chroniony plik `{candidate}`"
    return None


PUSH_FLAGS_WITH_ARG = {"-o", "--push-option", "--repo", "--receive-pack", "--exec"}


def check_push_plan(rest: list[str], cwd: str | None) -> Decision:
    """Push bez pytania tylko dla zatwierdzonej pracy z planu i nigdy na `main` (D-021)."""
    positional, i = [], 0
    while i < len(rest):
        arg = rest[i]
        if arg in PUSH_FLAGS_WITH_ARG:
            i += 2
            continue
        if not arg.startswith("-"):
            positional.append(arg)
        i += 1
    refspecs = positional[1:]
    for spec in refspecs:
        target = spec.rsplit(":", 1)[-1].removeprefix("refs/heads/")
        if target in PROTECTED_BRANCHES:
            return "deny", f"push na `{target}` (także usuwający) jest zabroniony; zmiany trafiają na main tylko przez PR"
    if flag_present(rest, {"--all", "--tags", "--delete", "--prune"}, "d"):
        return "ask", "push wielu gałęzi, tagów albo usuwający gałąź wymaga potwierdzenia"
    state = repo_state(cwd)
    if not state:
        return "ask", "nie można ustalić repozytorium i gałęzi dla `git push`"
    toplevel, current = state
    sources = set()
    for spec in refspecs:
        src, _, dst = spec.partition(":")
        if not src:
            return "ask", f"refspec `{spec}` usuwa gałąź zdalną; wymaga potwierdzenia"
        target = (dst or src).removeprefix("refs/heads/")
        if target in PROTECTED_BRANCHES or (target == "HEAD" and current in PROTECTED_BRANCHES):
            return "deny", f"push na `{target}` jest zabroniony; zmiany trafiają na main tylko przez PR"
        if src != "HEAD":
            sources.add(src.removeprefix("refs/heads/"))
    if not refspecs and current in PROTECTED_BRANCHES:
        return "deny", f"push z gałęzi `{current}` jest zabroniony; zmiany trafiają na main tylko przez PR"
    for branch in sources or {current}:
        ok, why = check_branch(toplevel, branch)
        if not ok:
            return "ask", f"push wymaga potwierdzenia: {why}"
    return None


GIT_COMMANDS = {
    "add", "am", "apply", "archive", "bisect", "blame", "branch", "bundle", "checkout", "cherry", "cherry-pick",
    "clean", "clone", "commit", "config", "describe", "diff", "difftool", "fetch", "format-patch", "fsck", "gc",
    "grep", "help", "init", "log", "ls-files", "ls-remote", "ls-tree", "merge", "merge-base", "mergetool", "mv",
    "notes", "pull", "push", "range-diff", "rebase", "reflog", "remote", "reset", "restore", "rev-list", "rev-parse",
    "revert", "rm", "shortlog", "show", "show-ref", "sparse-checkout", "stash", "status", "submodule", "switch",
    "tag", "worktree", "filter-branch", "filter-repo", "version", "var", "cat-file", "check-ignore", "count-objects",
}


def git_alias(sub: str, cwd: str | None) -> str | None:
    """Rozwinięcie aliasu Git z konfiguracji (`alias.<sub>`), albo None, gdy aliasu nie ma."""
    try:
        proc = subprocess.run(
            ["git", "config", "--get", f"alias.{sub}"], cwd=cwd or None, capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=2,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return proc.stdout.strip() if proc.returncode == 0 and proc.stdout.strip() else None


def check_git(args: list[str], cwd: str | None = None, depth: int = 0) -> Decision:
    i = 0
    while i < len(args) and args[i].startswith("-"):
        flag, _, value = args[i].partition("=")
        if flag in ("-c", "--config-env"):
            setting = value if value else (args[i + 1] if i + 1 < len(args) else "")
            if setting.lower().startswith("alias."):
                return "deny", "alias Git zdefiniowany w komendzie (`-c alias.…`) ukrywa operację przed strażnikiem"
        if flag == "-C" and i + 1 < len(args):
            cwd = str(Path(cwd or ".") / args[i + 1])
        i += 2 if flag in GIT_GLOBAL_WITH_ARG and "=" not in args[i] else 1
    if i >= len(args):
        return None
    sub, rest = args[i], args[i + 1 :]
    if sub not in GIT_COMMANDS:
        expansion = git_alias(sub, cwd)
        if expansion is not None:
            if expansion.startswith("!") or depth >= 3:
                return "ask", f"alias Git `{sub}` uruchamia `{expansion}`; wymaga potwierdzenia"
            return check_git(split_tokens(expansion) + rest, cwd, depth + 1)
    if sub == "push":
        if flag_present(rest, {"--force", "--force-with-lease", "--force-if-includes", "--mirror"}, "f"):
            return "deny", "force push jest zabroniony bez uzgodnienia (AGENTS.md: nie przepisuj historii)"
        if any(a.startswith("+") for a in rest):
            return "deny", "push z `+refspec` to force push; zabroniony bez uzgodnienia"
        return check_push_plan(rest, cwd)
    if sub == "reset" and "--hard" in rest:
        return "deny", "`git reset --hard` jest zabroniony bez uzgodnienia"
    if sub in ("filter-branch", "filter-repo"):
        return "deny", f"`git {sub}` przepisuje historię; zabronione"
    if sub == "add" and flag_present(rest, {"--force"}, "f"):
        return "deny", "`git add -f` dodaje ignorowane pliki; zabronione"
    return None


GH_GLOBAL_WITH_ARG = {"-R", "--repo", "--hostname"}


def check_gh(args: list[str], segment: str, cwd: str | None = None) -> Decision:
    words, skip = [], False
    for arg in args:
        if skip:
            skip = False
        elif arg in GH_GLOBAL_WITH_ARG:
            skip = True
        elif not arg.startswith("-"):
            words.append(arg)
    if words[:2] == ["pr", "merge"]:
        return "deny", "agenci nigdy nie scalają PR-ów (D-003)"
    if words[:1] == ["api"] and re.search(
        r"pulls/[^/\s]+/merge|/merges\b|mergePullRequest|enablePullRequestAutoMerge", segment, re.I
    ):
        return "deny", "scalanie przez `gh api` jest zabronione (D-003)"
    if words[:1] in (["secret"], ["variable"]) and words[1:2] != ["list"]:
        return "deny", f"`gh {words[0]}` zmienia sekrety lub zmienne CI; zmienia je tylko właściciel"
    if words[:2] == ["pr", "create"]:
        return check_pr_create(args, cwd)
    return None


PR_CREATE_OPTIONS = {
    "--title": "title", "-t": "title", "--base": "base", "-B": "base", "--head": "head", "-H": "head",
    "--repo": "repo", "-R": "repo",
}


def check_pr_create(args: list[str], cwd: str | None) -> Decision:
    """PR bez pytania tylko z gałęzi zatwierdzonej pracy, do `main`, z ID w tytule (D-021)."""
    opts: dict[str, str] = {}
    i = 0
    while i < len(args):
        arg = args[i]
        name, eq, value = arg.partition("=")
        if name in PR_CREATE_OPTIONS:
            if not eq:
                value = args[i + 1] if i + 1 < len(args) else ""
                i += 1
            opts[PR_CREATE_OPTIONS[name]] = value
        i += 1
    if opts.get("base", "main") != "main":
        return "ask", f"PR do gałęzi `{opts['base']}` zamiast `main` wymaga potwierdzenia"
    if "repo" in opts:
        return "ask", "PR w repozytorium wskazanym przez `--repo` wymaga potwierdzenia"
    state = repo_state(cwd)
    if not state:
        return "ask", "nie można ustalić repozytorium i gałęzi dla `gh pr create`"
    toplevel, current = state
    ok, why = check_branch(toplevel, opts.get("head", current))
    if not ok:
        return "ask", f"PR wymaga potwierdzenia: {why}"
    if why not in opts.get("title", ""):
        return "ask", f"tytuł PR musi zawierać ID `{why}` (konwencja z AGENTS.md); bez niego potrzebne potwierdzenie"
    return None


def check_railway(args: list[str]) -> Decision:
    words = [a for a in args if not a.startswith("-")]
    if not words:
        if all(a in ("--help", "-h", "--version", "-V") for a in args):
            return None
        return "deny", "nieznane wywołanie `railway`; dozwolone są tylko komendy odczytu"
    for allowed in patterns()["railway_read_only"]:
        if words[: len(allowed)] == allowed:
            return "ask", f"`railway {' '.join(allowed)}` czyta produkcję (logi mogą zawierać dane użytkowników)"
    return "deny", f"`railway {words[0]}` zmienia produkcję albo wypisuje sekrety; potrzebne osobne polecenie właściciela"


def adb_devices(adb: str) -> list[str] | None:
    try:
        proc = subprocess.run([adb, "devices"], capture_output=True, text=True, timeout=2)
    except (OSError, subprocess.SubprocessError):
        return None
    lines = proc.stdout.splitlines()[1:]
    return [ln.split()[0] for ln in lines if ln.strip() and len(ln.split()) > 1]


def check_adb(words: list[str], tokens: list[str]) -> Decision:
    allowed = {s.strip() for s in os.environ.get(patterns()["adb_serials_env"], "").split(",") if s.strip()}

    def serial_ok(serial: str) -> bool:
        return serial.startswith("emulator-") or serial in allowed

    args = words[1:]
    rest = [a for a in args if not a.startswith("-")]
    if rest[:1] and rest[0] in ("devices", "version", "start-server", "kill-server", "help", "keygen"):
        return None
    if "-e" in args:
        return None
    if "-s" in args:
        idx = args.index("-s")
        serial = args[idx + 1] if idx + 1 < len(args) else ""
        if serial_ok(serial):
            return None
        return "deny", f"urządzenie `{serial}` nie jest emulatorem ani nie ma go w {patterns()['adb_serials_env']}"
    for tok in tokens:
        if tok.startswith("ANDROID_SERIAL="):
            serial = tok.split("=", 1)[1]
            return None if serial_ok(serial) else ("deny", f"urządzenie `{serial}` nie jest na liście dozwolonych")
    if "-d" in args:
        return "deny", "`adb -d` celuje w fizyczne urządzenie; użyj `-s` z numerem z listy dozwolonych"
    devices = adb_devices(words[0])
    if devices is None:
        return "deny", "nie można ustalić urządzenia `adb`; użyj `-e` albo `-s <numer>`"
    bad = [d for d in devices if not serial_ok(d)]
    if bad:
        return "deny", f"podłączone urządzenia spoza listy dozwolonych ({', '.join(bad)}); użyj `-e` albo `-s <numer>`"
    return None


def check_production(segment: str, tokens: list[str]) -> Decision:
    for marker in patterns()["production_markers"]:
        if marker.startswith("--"):
            if any(t == marker or t.startswith(marker + "=") for t in tokens):
                return "deny", f"flaga `{marker}` kieruje skrypt na produkcję; zabronione bez osobnego polecenia"
        elif marker in segment:
            return "deny", f"`{marker}` to dostęp do produkcji; zabroniony"
    for rx in patterns()["production_url_regexes"]:
        if re.search(rx, segment, re.I):
            return "deny", "komenda zawiera adres bazy lub usługi spoza lokalnego komputera"
    return None


def check_db_scripts(tokens: list[str]) -> Decision:
    names = {normalize(t).rsplit("/", 1)[-1] for t in tokens}
    for entry in patterns()["db_write_scripts"]:
        if entry["script"] in names and any(f in tokens for f in entry["flags"]):
            return "ask", f"`{entry['script']}` z `{' '.join(entry['flags'])}` zapisuje do bazy; potwierdź, że cel to baza lokalna"
    return None


def check_secret_env(segment: str, tokens: list[str]) -> Decision:
    for rx in patterns()["secret_env_regexes"]:
        for match in re.finditer(rx, segment):
            if re.match(r"\s*=(?!=)", segment[match.end() :]):
                continue  # przypisanie lokalnej wartości, nie odczyt
            return "deny", "komenda może wypisać sekret ze zmiennych środowiska"
    words = command_words(tokens)  # przechodzi przez `sudo`, `env FOO=bar` i ich opcje
    if not words or tool_name(words[0]) not in patterns()["secret_env_commands"]:
        return None
    name, args = tool_name(words[0]), words[1:]
    flags = [a for a in args if a.startswith("-")]
    operands = [a for a in args if not a.startswith("-")]
    secret = [a for a in operands if re.fullmatch(patterns()["secret_env_name_regex"], a.split("=", 1)[0])]
    printing_flags = all(re.fullmatch(r"-[px]+", f) for f in flags)
    if name == "env":
        return "deny", "`env` bez polecenia wypisuje zmienne środowiska, w tym sekrety"
    if name == "printenv" and (not operands or secret):
        return "deny", "`printenv` wypisuje zmienne środowiska, w tym sekrety"
    if name in ("set", "compgen") and (not args or args in (["-p"], ["-x"])):
        return "deny", f"`{name}` wypisuje zmienne środowiska, w tym sekrety"
    if name in ("export", "declare", "typeset"):
        if not operands and printing_flags:
            return "deny", f"`{name}` wypisuje zmienne środowiska, w tym sekrety"
        if any("p" in f for f in flags) and any("=" not in a for a in secret):
            return "deny", f"`{name} -p` wypisuje wartość zmiennej z sekretem"
    return None


def inner_commands(name: str, words: list[str]) -> list[tuple[str | None, bool]]:
    """Komendy przekazane powłoce (`bash -c`, `cmd /c`, `powershell -Command` albo bez flagi).

    `None` oznacza `-EncodedCommand`, którego strażnik nie analizuje, więc go odrzuca.
    """
    powershell = name in ("powershell", "pwsh")
    args = words[1:]
    if not powershell:
        for idx, arg in enumerate(args[:-1]):
            if arg.lower() in INNER_FLAGS:
                # `cmd /c` bierze resztę linii; `bash -c` jeden argument
                return [(" ".join(args[idx + 1 :]) if name == "cmd" else args[idx + 1], False)]
        return []
    rest, idx = [], 0
    while idx < len(args):
        arg = args[idx]
        key = arg.lower().lstrip("-/") if arg[:1] in "-/" else ""
        if key and (key == "ec" or (key.startswith("e") and "encodedcommand".startswith(key))):
            return [(None, True)]
        if key and key.startswith("c") and "command".startswith(key):
            return [(" ".join(args[idx + 1 :]), True)]
        if key and "file".startswith(key) and key.startswith("f"):
            return []
        if key:
            idx += 2 if "-" + key in PS_OPTS_WITH_ARG else 1
            continue
        rest = args[idx:]
        break
    # Windows PowerShell traktuje argumenty bez flagi jako `-Command`.
    return [(" ".join(rest), True)] if rest else []


def dynamic_command(name: str, words: list[str]) -> str | None:
    """Komenda wykonywana dynamicznie: `eval`/`Invoke-Expression`, `Start-Process`, definicja `alias` w Bash."""
    args = words[1:]
    if name in EVALUATORS:
        return " ".join(a for a in args if not a.lower().startswith("-command"))
    if name in START_PROCESS:
        rest, i = [], 0
        while i < len(args):
            key = args[i].lower()
            if key in START_PROCESS_FLAGS_WITH_ARG:
                i += 2
                continue
            if not key.startswith("-"):
                rest.append(args[i].replace(",", " "))
            i += 1
        return " ".join(rest)
    if name == "alias":
        return " ".join(a.split("=", 1)[1] for a in args if "=" in a) or None
    return None


def check_segment(segment: str, payload: dict, depth: int = 0, powershell: bool = False) -> list[tuple[str, str]]:
    tokens = split_tokens(segment, powershell)
    found: list[tuple[str, str]] = []

    def add(decision: Decision) -> None:
        if decision:
            found.append(decision)

    add(check_paths(tokens, payload))
    add(check_production(segment, tokens))
    words = command_words(tokens)
    add(check_secret_env(segment, tokens))
    if not words:
        return found
    name = tool_name(words[0])
    if name in SHELL_INNER and depth < 3:
        for inner_command, inner_ps in inner_commands(name, words):
            if inner_command is None:
                found.append(("deny", "zakodowana komenda PowerShell (`-EncodedCommand`) jest nieczytelna dla strażnika"))
                continue
            for inner in segments(inner_command, powershell=inner_ps):
                found.extend(check_segment(inner, payload, depth + 1, inner_ps))
    dynamic = dynamic_command(name, words)
    if dynamic is not None and depth < 3:
        for inner in segments(dynamic, powershell=powershell):
            found.extend(check_segment(inner, payload, depth + 1, powershell))
    if name in ALIAS_DEFINERS:
        add(("ask", "alias PowerShell może ukryć polecenie przed strażnikiem; wymaga potwierdzenia"))
    if name == "git":
        add(check_git(words[1:], payload.get("cwd")))
    elif name == "gh":
        add(check_gh(words[1:], segment, payload.get("cwd")))
    elif name == "railway":
        add(check_railway(words[1:]))
    elif name == "adb":
        add(check_adb(words, tokens))
    add(check_db_scripts(tokens))
    return found


def decide(payload: dict):
    if payload.get("tool_name") not in ("Bash", "PowerShell"):
        return None
    command = (payload.get("tool_input") or {}).get("command") or ""
    found: list[tuple[str, str]] = []
    powershell = payload.get("tool_name") == "PowerShell"
    for segment in segments(command, powershell=powershell):
        found.extend(check_segment(segment, payload, powershell=powershell))
    for decision in ("deny", "ask"):
        reasons = [reason for d, reason in found if d == decision]
        if reasons:
            return decision, "; ".join(dict.fromkeys(reasons))
    return None


if __name__ == "__main__":
    raise SystemExit(run(decide))
