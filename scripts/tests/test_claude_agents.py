"""Test definicji subagentów projektu w `.claude/agents/` (E-007/F-004, kryterium 7).

Claude Code bez błędu pomija nieznane pola frontmattera, a plik bez `name`, bez
`description` albo z błędnym YAML pomija w całości. Pominięte `tools` daje agentowi
wszystkie narzędzia. Ten test zamienia te ciche błędy w błąd CI.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
AGENTS_DIR = ROOT / ".claude" / "agents"

# Pola z dokumentacji subagentów Claude Code (18 grudnia 2026).
DOCUMENTED_FIELDS = {
    "name",
    "description",
    "tools",
    "disallowedTools",
    "model",
    "permissionMode",
    "skills",
    "mcpServers",
    "hooks",
    "memory",
    "background",
    "isolation",
    "maxTurns",
    "effort",
    "color",
    "initialPrompt",
    "omitClaudeMd",
    "autoCompactWindow",
}
# Agenci projektu nie zmieniają uprawnień, hooków, serwerów MCP ani izolacji (F-004, „Zasady subagentów”).
# `memory` daje subagentowi także `Write` i `Edit` do plików pamięci, więc łamie zasadę tylko do odczytu.
FORBIDDEN_FIELDS = {"permissionMode", "hooks", "mcpServers", "isolation", "memory"}
REQUIRED_FIELDS = {"name", "description", "tools", "model"}
# Jedyne narzędzia agentów projektu (F-004, „Zasady subagentów”): tylko odczyt, bez powłoki,
# delegowania (`Agent`), skilli i MCP.
ALLOWED_TOOLS = {"Read", "Grep", "Glob"}
# Konwencja projektu: małe litery i cyfry rozdzielone pojedynczymi myślnikami.
NAME_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
BUILTIN_AGENTS = {
    "explore",
    "plan",
    "general-purpose",
    "claude",
    "statusline-setup",
    "claude-code-guide",
    "web-fetch",
}
MODEL_ALIASES = {"sonnet", "opus", "haiku", "fable"}
# Pełne ID modelu, np. `claude-opus-5-5`: po `claude-` co najmniej dwa segmenty.
MODEL_ID_PATTERN = re.compile(r"^claude-[a-z0-9]+(-[a-z0-9]+)+$")


def _agent_files() -> list[Path]:
    return sorted(AGENTS_DIR.rglob("*.md")) if AGENTS_DIR.is_dir() else []


def parse_frontmatter(text: str) -> dict:
    """Zwraca frontmatter jako słownik; zgłasza ValueError, gdy Claude Code pominąłby plik."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("frontmatter musi zaczynać się od `---` w pierwszej linii")
    try:
        end = next(i for i, line in enumerate(lines[1:], start=1) if line.strip() == "---")
    except StopIteration as exc:
        raise ValueError("brak zamykającego `---`") from exc
    data = yaml.safe_load("\n".join(lines[1:end]))
    if not isinstance(data, dict):
        raise ValueError("frontmatter nie jest mapą YAML")
    body = "\n".join(lines[end + 1 :]).strip()
    if not body:
        raise ValueError("brak promptu agenta pod frontmatterem")
    return data


def tool_names(tools: object) -> list[str]:
    """Nazwy narzędzi z `tools` jako tekstu z przecinkami albo listy YAML, bez specyfikatorów w nawiasach."""
    if isinstance(tools, str):
        items = [t.strip() for t in tools.split(",")]
    elif isinstance(tools, list):
        items = [str(t).strip() for t in tools]
    else:
        raise ValueError("`tools` musi być tekstem albo listą")
    return [t.split("(", 1)[0].strip() for t in items if t]


def problems(meta: dict) -> list[str]:
    """Lista naruszeń zasad z F-004 dla jednego frontmattera."""
    found: list[str] = []
    for field in sorted(REQUIRED_FIELDS - meta.keys()):
        found.append(f"brak wymaganego pola `{field}`")
    for field in sorted(meta.keys() - DOCUMENTED_FIELDS):
        found.append(f"nieznane pole `{field}` (Claude Code pominąłby je bez błędu)")
    for field in sorted(meta.keys() & FORBIDDEN_FIELDS):
        found.append(f"pole `{field}` jest zabronione dla agentów projektu")

    name = meta.get("name")
    if not isinstance(name, str) or not name.strip():
        found.append("`name` musi być niepustym tekstem")
    else:
        if not NAME_PATTERN.match(name) or len(name) > 256:
            found.append("`name` musi mieć postać `male-litery-i-cyfry` z pojedynczymi myślnikami (do 256 znaków)")
        if name.lower() in BUILTIN_AGENTS:
            found.append(f"`name` `{name}` pokrywa się z wbudowanym agentem")

    description = meta.get("description")
    if not isinstance(description, str) or len(description.strip()) < 40:
        found.append("`description` musi opisywać, kiedy delegować (co najmniej 40 znaków)")

    if "tools" in meta:
        try:
            names = tool_names(meta["tools"])
        except ValueError as exc:
            found.append(str(exc))
        else:
            if not names:
                found.append("`tools` jest puste")
            for tool in names:
                if tool not in ALLOWED_TOOLS:
                    found.append(
                        f"narzędzie `{tool}` jest zabronione: agenci projektu mają tylko {sorted(ALLOWED_TOOLS)}"
                    )
            missing = ALLOWED_TOOLS - set(names)
            if names and missing:
                found.append(f"brak narzędzi {sorted(missing)}: każdy agent ma pełne `tools: Read, Grep, Glob`")

    model = meta.get("model")
    if "model" in meta and (
        not isinstance(model, str) or not (model in MODEL_ALIASES or MODEL_ID_PATTERN.match(model))
    ):
        found.append("`model` musi być aliasem (`sonnet`, `opus`, `haiku`, `fable`) albo pełnym ID; nie `inherit`")
    return found


def test_agents_directory_has_definitions():
    assert _agent_files(), "brak definicji agentów w .claude/agents/"


@pytest.mark.parametrize("path", _agent_files(), ids=lambda p: p.name)
def test_agent_definition_follows_f004_rules(path: Path):
    meta = parse_frontmatter(path.read_text(encoding="utf-8"))
    assert problems(meta) == [], f"{path.relative_to(ROOT)}: {problems(meta)}"


def test_agent_names_are_unique():
    names = [parse_frontmatter(p.read_text(encoding="utf-8")).get("name") for p in _agent_files()]
    assert len(names) == len(set(names)), f"powtórzone nazwy agentów: {names}"


VALID = {
    "name": "przyklad",
    "description": "Recenzent przykładu tylko do odczytu; używaj przed PR ze zmianą przykładu.",
    "tools": "Read, Grep, Glob",
    "model": "sonnet",
}


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({"tools": None}, "brak wymaganego pola `tools`"),
        ({"model": None}, "brak wymaganego pola `model`"),
        ({"tools": "Read, Edit"}, "narzędzie `Edit`"),
        ({"tools": ["Read", "Bash(git diff *)"]}, "narzędzie `Bash`"),
        ({"tools": "Read, PowerShell"}, "narzędzie `PowerShell`"),
        ({"tools": "Read, mcp__github__create_issue"}, "narzędzie `mcp__github__create_issue`"),
        ({"model": "inherit"}, "`model` musi być aliasem"),
        ({"model": "claude-"}, "`model` musi być aliasem"),
        ({"model": "claude-opus"}, "`model` musi być aliasem"),
        ({"name": "Explore"}, "pokrywa się z wbudowanym agentem"),
        ({"name": "zly:agent"}, "`name` musi mieć postać"),
        ({"name": "docs_steward"}, "`name` musi mieć postać"),
        ({"name": "Docs Steward"}, "`name` musi mieć postać"),
        ({"name": "docs--steward"}, "`name` musi mieć postać"),
        ({"tools": "Read, Agent"}, "narzędzie `Agent`"),
        ({"tools": "Read, Skill"}, "narzędzie `Skill`"),
        ({"tools": "Read, WebFetch"}, "narzędzie `WebFetch`"),
        ({"tools": "*"}, "narzędzie `*`"),
        ({"tools": "Read, Grep"}, "brak narzędzi ['Glob']"),
        ({"tools": ["Read"]}, "brak narzędzi ['Glob', 'Grep']"),
        ({"experimental": True}, "nieznane pole `experimental`"),
        ({"disable-model-invocation": True}, "nieznane pole `disable-model-invocation`"),
        ({"permissionMode": "acceptEdits"}, "pole `permissionMode` jest zabronione"),
        ({"memory": "project"}, "pole `memory` jest zabronione"),
        ({"description": "Krótki."}, "`description` musi opisywać"),
    ],
)
def test_problems_detects_violation(change: dict, expected: str):
    meta = {**VALID, **change}
    meta = {k: v for k, v in meta.items() if v is not None}
    assert any(expected in p for p in problems(meta)), problems(meta)


def test_problems_accepts_valid_definition():
    assert problems(VALID) == []
    assert problems({**VALID, "tools": ["Glob", "Read", "Grep"], "model": "claude-opus-5-5"}) == []


@pytest.mark.parametrize(
    "text",
    [
        "name: x\n---\nprompt",
        "---\nname: x\nprompt bez zamknięcia",
        "---\n- lista\n---\nprompt",
        "---\nname: x\ndescription: a: b: c\n---\nprompt",
        "---\nname: x\n---\n",
    ],
)
def test_parse_frontmatter_rejects_files_claude_code_would_skip(text: str):
    with pytest.raises((ValueError, yaml.YAMLError)):
        parse_frontmatter(text)
