"""Testy strażników Claude Code z E-007/F-002 (`.claude/hooks/`), kryteria 1, 2, 9 i 10."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HOOKS = ROOT / ".claude" / "hooks"
PROJECT = "C:\\Users\\dev\\vocabulario"


def _load(name: str):
    sys.path.insert(0, str(HOOKS))
    spec = importlib.util.spec_from_file_location(name, HOOKS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


files = _load("guard_files")
shell = _load("guard_shell")


@pytest.fixture(autouse=True)
def _project_dir(monkeypatch):
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", PROJECT)
    monkeypatch.delenv("VOCABULARIO_ADB_ALLOWED_SERIALS", raising=False)


def _file(tool: str, **tool_input):
    return files.decide({"tool_name": tool, "tool_input": tool_input, "cwd": PROJECT})


def _shell(command: str, tool: str = "Bash"):
    result = shell.decide({"tool_name": tool, "tool_input": {"command": command}, "cwd": PROJECT})
    return result[0] if result else None


PROTECTED_FILES = [
    ".env",
    f"{PROJECT}\\.env",
    "/c/Users/dev/vocabulario/.env",
    "backend/.env",
    f"{PROJECT}\\backend\\.env",
    ".env.local",
    ".env.production",
    ".local/alpha-signing/alpha.jks",
    ".local/backups/dump-2026-12-01.sql",
    ".local/pomiary-produkcja-2026-11-26/wynik.json",
    ".local/legacy/stary_skrypt.py",
    ".local/prod_probe.py",
    "android/keystore/debug.keystore",
    f"{PROJECT}\\android\\keystore\\release.jks",
    ".local/tmp/../backups/dump.sql",
    "backend/x/../.env",
]
ALLOWED_FILES = [
    ".env.example",
    ".env.e2e.example",
    f"{PROJECT}\\.env.example",
    ".local/local-postgres.md",
    ".local/e006-f4-t2/notatki.md",
    "backend/app/core/config.py",
    "docs/setup/konfiguracja-wdrozenia.md",
    "android/app/src/main/res/values/strings.xml",
]


# Kryterium 1: narzędzia plikowe


@pytest.mark.parametrize("path", PROTECTED_FILES)
@pytest.mark.parametrize("tool", ["Read", "Edit", "Write"])
def test_file_tools_deny_protected_files(tool, path):
    assert _file(tool, file_path=path)[0] == "deny"


@pytest.mark.parametrize("path", PROTECTED_FILES)
def test_notebook_edit_denies_protected_files(path):
    assert _file("NotebookEdit", notebook_path=path)[0] == "deny"


@pytest.mark.parametrize("path", ALLOWED_FILES)
@pytest.mark.parametrize("tool", ["Read", "Edit", "Write"])
def test_file_tools_allow_ordinary_files_and_templates(tool, path):
    assert _file(tool, file_path=path) is None


@pytest.mark.parametrize(
    "tool, tool_input",
    [
        ("Grep", {"pattern": "KEY", "path": ".", "glob": ".env.*"}),
        ("Grep", {"pattern": "KEY", "path": PROJECT, "glob": "**/.env"}),
        ("Grep", {"pattern": "KEY", "glob": "*.env*"}),
        ("Grep", {"pattern": "x", "path": ".local/backups"}),
        ("Grep", {"pattern": "x", "path": ".local"}),
        ("Grep", {"pattern": "x", "path": ".local", "glob": "*.py"}),
        ("Grep", {"pattern": "x", "path": "android/keystore"}),
        ("Grep", {"pattern": "x", "path": ".", "glob": "**/keystore/**"}),
        ("Grep", {"pattern": "x", "path": "backend/.env"}),
        ("Glob", {"pattern": ".env.*", "path": "."}),
        ("Glob", {"pattern": "**/.env*"}),
        ("Glob", {"pattern": "**/.env"}),
        ("Glob", {"pattern": "**/*", "path": ".local/alpha-signing"}),
        ("Glob", {"pattern": ".local/backups/*"}),
        ("Glob", {"pattern": "android/keystore/*"}),
        # review PR #36: klasy znaków, `?`, klamry i niepełne nazwy bez dosłownego `.env`
        ("Glob", {"pattern": "**/.[e]nv"}),
        ("Grep", {"pattern": "KEY", "glob": "**/.[e]nv"}),
        ("Glob", {"pattern": "**/.e?v"}),
        ("Glob", {"pattern": "**/.{e,x}nv"}),
        ("Grep", {"pattern": "KEY", "glob": ".e*"}),
        ("Glob", {"pattern": "**/k[e]ystore/*"}),
    ],
)
def test_search_tools_deny_searches_that_select_protected_files(tool, tool_input):
    assert _file(tool, **tool_input)[0] == "deny"


@pytest.mark.parametrize(
    "tool, tool_input",
    [
        ("Grep", {"pattern": "Settings", "path": "."}),
        ("Grep", {"pattern": "Settings", "path": "backend", "glob": "*.py"}),
        ("Grep", {"pattern": "OPENAI", "glob": "**/.env.example"}),
        ("Grep", {"pattern": "x", "path": ".local/e006-f4-t2"}),
        ("Grep", {"pattern": "x", "path": ".local", "glob": "local-postgres.md"}),
        ("Grep", {"pattern": "x", "type": "py"}),
        ("Glob", {"pattern": "**/*.py"}),
        ("Glob", {"pattern": "**/.env.example"}),
        ("Glob", {"pattern": "**/*.md", "path": ".local"}),
        ("Glob", {"pattern": "**/*.{py,kt}"}),
        ("Grep", {"pattern": "x", "glob": "*.[kK]t"}),
        ("Glob", {"pattern": "android/**"}),
        ("Glob", {"pattern": "backend/**"}),
    ],
)
def test_search_tools_allow_ordinary_searches(tool, tool_input):
    assert _file(tool, **tool_input) is None


# Kryteria 1, 2 i 9: obie powłoki

DENIED_COMMANDS = [
    "cat .env",
    "cat ./backend/.env",
    "head -5 .env.local",
    "grep KEY .env",
    "cat .local/backups/dump.sql | head",
    "less .local/pomiary-produkcja-2026-11-26/wynik.json",
    "python .local/prod_probe.py",
    "ls .local/legacy",
    "cp android/keystore/debug.keystore /tmp/x",
    "echo x > .env",
    "cat .e*",
    "railway up",
    "railway connect",
    "railway variables",
    "railway run python x.py",
    "railway domain",
    "railway nowa-podkomenda",
    "git push -f",
    "git push origin main --force",
    "git push --force-with-lease origin feat/x",
    "git push -uf origin feat/x",
    "git push origin +main",
    "git reset HEAD --hard",
    "git -C . reset --hard",
    "git -C . add --force secret.txt",
    "git -c core.x=y add -f secret.txt",
    "git filter-branch --all",
    "git filter-repo --path x",
    "python scripts/backfill_word_families.py --prod --apply",
    "backend/.venv/Scripts/python.exe scripts/backfill_word_families.py --apply --prod",
    "python scripts/x.py --database-url $PROD_DATABASE_URL",
    "psql postgresql://user:pw@db.proxy.rlwy.net:5432/railway",
    "gh pr merge 35",
    "gh pr merge --auto --squash 35",
    "gh api -X PUT repos/stepienov/vocabulario/pulls/35/merge",
    "gh api graphql -f query='mutation { mergePullRequest(input: {}) { clientMutationId } }'",
    "gh secret set CLAUDE_CODE_OAUTH_TOKEN",
    "gh secret delete X",
    "gh variable set X --body y",
    "env",
    "env -0",
    "printenv",
    "export",
    "export -p",
    "set",
    "echo $OPENAI_API_KEY",
    "echo ${DATABASE_URL}",
    "git status && cat .env",
    "echo ok; railway up",
    "bash -c 'git push -f'",
    "echo $(cat .env)",
    "uv run --frozen --project backend railway up",
    # review PR #36
    "psql postgresql://db.example.com:5432/railway",
    "psql postgres://user@10.0.0.5/db",
    "bash <<'EOF'\ncat .env\nEOF",
    "python - <<'EOF'\nprint(open('.env').read())\nEOF",
    "cat <<'EOF' | sh\ngit push --force\nEOF",
    "env -i railway up",
    "sudo -u root git push --force",
    "command -- gh pr merge 35",
    "env -S 'railway up'",
    "timeout 10 railway up",
    "echo 35 | xargs -n 1 gh pr merge",
    "cat {,.env}",
    "cat .{,env}",
    "cat backend/.{e,x}nv",
    "gh --repo owner/repo pr merge 35",
    "gh -R owner/repo secret set X",
    "gh pr -R owner/repo merge 35",
    "printenv DATABASE_URL",
    "declare -p DATABASE_URL",
    "export -p OPENAI_API_KEY",
    "env FOO=bar printenv",
    "sudo env FOO=bar printenv",
    "env FOO=bar",
    "cmd /c git push --force",
    # drugie review PR #36
    "cat .local/tmp/../backups/dump.sql",
    "python -m uv run railway up",
    "python -m uv run --project backend gh pr merge 35",
    "git -c alias.p=push p --force",
    "git -c alias.x='!cat secret' x",
    # trzecie review PR #36
    "cat .e\\\nnv",
    "git \\\npush --force",
    "eval 'cat .env'",
    "eval git push --force",
    "alias p='git push --force'",
    "if true; then git push --force; fi",
    "f() { git push --force; }",
    "while true; do railway up; done",
]
DENIED_POWERSHELL = [
    "Get-Content .env",
    "gc backend\\.env",
    "Get-Content -Path .\\.env.local",
    f"Get-Content {PROJECT}\\.local\\alpha-signing\\password.txt",
    "Copy-Item android\\keystore\\debug.keystore C:\\tmp",
    "$env:OPENAI_API_KEY",
    "Write-Output $env:DATABASE_URL",
    "Get-ChildItem env:",
    "[Environment]::GetEnvironmentVariables()",
    "git push -f; Write-Output ok",
    "powershell -Command \"git push --force\"",
    # review PR #36: -EncodedCommand (z prefiksami) i komenda bez -Command
    "powershell -EncodedCommand RwBlAHQALQBDAG8AbgB0AGUAbgB0ACAALgBlAG4AdgA=",
    "pwsh -enc RwBlAHQALQBDAG8AbgB0AGUAbgB0ACAALgBlAG4AdgA=",
    "powershell -ec abc",
    "powershell -NoProfile \"git push --force\"",
    "pwsh -NoProfile -c \"git push --force\"",
    "Invoke-Expression @'\nGet-Content .env\n'@",
    # trzecie review PR #36
    "Get-Content Env:OPENAI_API_KEY",
    "gc env:\\DATABASE_URL",
    "Get-Content env:",
    "git `\npush --force",
    "Invoke-Expression \"cat .env\"",
    "iex 'git push --force'",
    "Start-Process git -ArgumentList \"push --force\"",
    "Start-Process git -ArgumentList push,--force",
    "function p { git push --force }",
]
ASK_COMMANDS = [
    "railway status",
    "railway logs",
    "railway deployment list",
    "railway whoami",
    "python scripts/backfill_word_families.py --apply",
    "python scripts/compact_shared_card_content.py --apply --confirm-database vocabulario",
]
ALLOWED_COMMANDS = [
    "cat .env.example",
    "cat .env.e2e.example",
    "cat .local/local-postgres.md",
    "git status",
    "git diff --check",
    "git log --oneline -5",
    "git add .claude/hooks/guard_shell.py",
    "git reset --soft HEAD~1",
    "gh pr view 35",
    "gh pr checks 35",
    "gh secret list",
    "railway --version",
    "python scripts/backfill_word_families.py",
    "uv run --frozen --project backend --extra dev python scripts\\ci_check.py",
    "PYTHONIOENCODING=utf-8 REQUIRE_PG_TESTS=1 backend/.venv/Scripts/python.exe scripts/ci_check.py",
    "TEST_DATABASE_URL=postgresql+asyncpg://postgres@127.0.0.1:54780/vocabulario_test pytest -q",
    "grep -rn 'railway up' docs",
    "git commit -m 'docs: strażnik blokuje odczyt .env'",
    "git commit -F - <<'EOF'\nfix: nie czytaj `.env`\n\ncat .env jest zablokowane\nEOF",
    "ruff check backend",
    'export PATH="/c/tmp/bin:$PATH"',
    "export PYTHONIOENCODING=utf-8",
    "set -e",
    "adb -e shell echo ok",
    "adb -s emulator-5554 reverse tcp:8000 tcp:8000",
    "adb devices",
    "psql postgresql://localhost/vocabulario",
    "psql postgresql:///vocabulario",
    "psql postgres://postgres:pw@localhost:5432/vocabulario",
    "printenv PATH",
    "export DATABASE_URL=postgresql://postgres@127.0.0.1:54780/vocabulario",
    "declare -p PATH",
    "env PYTHONIOENCODING=utf-8 python scripts/ci_check.py",
    "sudo -u postgres psql -c 'select 1'",
    "gh --repo stepienov/vocabulario pr view 36",
    "echo {a,b}.txt",
    "gh pr comment 36 --body-file - <<'EOF'\ncat .env jest zablokowane\nEOF",
    "cmd /c echo ok",
]
ALLOWED_POWERSHELL = [
    "Get-Content .env.example",
    "$env:PYTHONIOENCODING = 'utf-8'; python scripts\\ci_check.py",
    "$env:TEST_DATABASE_URL = 'postgresql+asyncpg://postgres@127.0.0.1:54780/vocabulario_test'",
    ".\\gradlew.bat :app:testDebugUnitTest :app:lintDebug :app:assembleDebug :app:assembleDebugAndroidTest",
    "git commit -m @'\nfix: nie czytaj `.env`\n'@",
    "powershell -NoProfile -File scripts\\x.ps1",
    "powershell -ExecutionPolicy Bypass -Command \"Write-Output ok\"",
    "$env:OPENAI_API_KEY = 'sk-test'",
    "Start-Process notepad -ArgumentList README.md",
    "git `\nstatus",
]


@pytest.mark.parametrize("command", DENIED_COMMANDS)
@pytest.mark.parametrize("tool", ["Bash", "PowerShell"])
def test_shell_denies_dangerous_commands_in_both_shells(tool, command):
    if tool == "PowerShell" and ("<<" in command or "$(" in command or "\\\n" in command or command.startswith("alias ")):
        pytest.skip("składnia tylko dla Bash")
    assert _shell(command, tool) == "deny"


@pytest.mark.parametrize("command", DENIED_POWERSHELL)
def test_shell_denies_powershell_forms(command):
    assert _shell(command, "PowerShell") == "deny"


@pytest.mark.parametrize("command", ASK_COMMANDS)
@pytest.mark.parametrize("tool", ["Bash", "PowerShell"])
def test_shell_asks_for_production_reads_and_local_db_writes(tool, command):
    assert _shell(command, tool) == "ask"


@pytest.mark.parametrize("command", ALLOWED_COMMANDS)
def test_shell_allows_ordinary_bash_commands(command, monkeypatch):
    monkeypatch.setattr(shell, "adb_devices", lambda adb: ["emulator-5554"])
    assert _shell(command, "Bash") is None


@pytest.mark.parametrize("command", ALLOWED_POWERSHELL)
def test_shell_allows_ordinary_powershell_commands(command):
    assert _shell(command, "PowerShell") is None


def test_adb_blocks_physical_devices_unless_allowlisted(monkeypatch):
    monkeypatch.setattr(shell, "adb_devices", lambda adb: ["R58M12345"])
    assert _shell("adb reverse tcp:8000 tcp:8000") == "deny"
    assert _shell("adb -d install app.apk") == "deny"
    assert _shell("adb -s R58M12345 install app.apk") == "deny"
    monkeypatch.setenv("VOCABULARIO_ADB_ALLOWED_SERIALS", "R58M12345, X1")
    assert _shell("adb reverse tcp:8000 tcp:8000") is None
    assert _shell("adb -s R58M12345 install app.apk") is None


def test_adb_denies_when_devices_cannot_be_listed(monkeypatch):
    monkeypatch.setattr(shell, "adb_devices", lambda adb: None)
    assert _shell('& "C:\\Sdk\\platform-tools\\adb.exe" reverse tcp:8000 tcp:8000', "PowerShell") == "deny"


# Kryterium 10: hooki jako procesy, w formacie Claude Code, fail-closed


def _run_hook(name: str, payload) -> dict:
    data = payload if isinstance(payload, str) else json.dumps(payload)
    env = {**os.environ, "CLAUDE_PROJECT_DIR": PROJECT}
    proc = subprocess.run(
        [sys.executable, "-I", str(HOOKS / f"{name}.py")],
        input=data.encode("utf-8"),
        capture_output=True,
        env=env,
        timeout=20,
    )
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout) if proc.stdout.strip() else {}


def test_hook_process_returns_claude_code_deny_json():
    out = _run_hook("guard_shell", {"tool_name": "Bash", "tool_input": {"command": "cat .env"}})
    decision = out["hookSpecificOutput"]
    assert decision["hookEventName"] == "PreToolUse"
    assert decision["permissionDecision"] == "deny"
    assert "chronionego" in decision["permissionDecisionReason"]


def test_hook_process_is_silent_when_allowed():
    assert _run_hook("guard_files", {"tool_name": "Read", "tool_input": {"file_path": "README.md"}}) == {}


@pytest.mark.parametrize("name", ["guard_files", "guard_shell"])
def test_hook_fails_closed_on_invalid_input(name):
    out = _run_hook(name, "to nie jest JSON")
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"


# D-021: push i PR bez pytania tylko dla zatwierdzonej pracy z planu


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


@pytest.fixture(scope="module")
def plan_repo(tmp_path_factory):
    """Repozytorium z E-001 (F-001 `in_progress`, F-002 `draft`, F-001/T-001 `ready`)."""
    tmp_path = tmp_path_factory.mktemp("plan")
    epic = tmp_path / "docs" / "epics" / "E-001-x"
    docs = {
        epic / "README.md": "# E-001\n\n**Status:** `draft`\n",
        epic / "features" / "F-001-a" / "README.md": "# F-001\n\n**Status:** `in_progress` · **Epic:** x\n",
        epic / "features" / "F-002-b" / "README.md": "# F-002\n\n**Status:** `draft` · **Epic:** x\n",
        epic / "features" / "F-001-a" / "tasks" / "T-001-z.md": "# T-001\n\n**Status:** `ready`\n",
        epic / "features" / "F-001-a" / "tasks" / "T-002-y.md": "# T-002\n\n**Status:** `done`\n",
    }
    for path, text in docs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "add", ".")
    _git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "init")
    return tmp_path


def _plan(repo: Path, branch: str, command: str, tool: str = "Bash"):
    _git(repo, "checkout", "-q", "-B", branch)
    result = shell.decide({"tool_name": tool, "tool_input": {"command": command}, "cwd": str(repo)})
    return result[0] if result else None


@pytest.mark.parametrize("tool", ["Bash", "PowerShell"])
@pytest.mark.parametrize(
    "branch, command",
    [
        ("feat/e-001-f-001-etap-a", "git push"),
        ("feat/e-001-f-001-etap-a", "git push -u origin feat/e-001-f-001-etap-a"),
        ("fix/e-001-f-001-t-001-poprawka", "git push -u origin HEAD"),
        ("docs/e-001-f-001", "git push origin docs/e-001-f-001:docs/e-001-f-001"),
        ("feat/e-001-f-001-etap-a", 'gh pr create --title "feat(E-001/F-001): opis (etap a)" --body x'),
        ("fix/e-001-f-001-t-001-x", "gh pr create --base main --title 'fix(lsp): opis (E-001/F-001/T-001)' -b x"),
    ],
)
def test_push_and_pr_allowed_for_approved_plan_work(plan_repo, tool, branch, command):
    assert _plan(plan_repo, branch, command, tool) is None


@pytest.mark.parametrize(
    "branch, command",
    [
        ("feat/e-001-f-002-etap-a", "git push"),
        ("fix/e-001-f-001-t-002-x", "git push"),
        ("docs/e-001-opis", "git push"),
        ("feat/e-001-f-009-nie-ma", "git push"),
        ("feat/bez-id", "git push -u origin feat/bez-id"),
        ("feat/e-001-f-001-a", "git push origin feat/bez-id"),
        ("feat/e-001-f-001-a", "git push origin :feat/stara"),
        ("feat/e-001-f-001-a", "git push --delete origin feat/stara"),
        ("feat/e-001-f-001-a", "git push --all"),
        ("feat/e-001-f-001-a", "git push --tags"),
        ("feat/e-001-f-002-a", "gh pr create --title 'feat(E-001/F-002): x' --body y"),
        ("feat/e-001-f-001-a", "gh pr create --title 'feat: bez ID' --body y"),
        ("feat/e-001-f-001-a", "gh pr create --fill"),
        ("feat/e-001-f-001-a", "gh pr create --base develop --title 'feat(E-001/F-001): x'"),
        ("feat/e-001-f-001-a", "gh pr create -R inny/repo --title 'feat(E-001/F-001): x'"),
    ],
)
def test_push_and_pr_ask_outside_approved_plan(plan_repo, branch, command):
    assert _plan(plan_repo, branch, command) == "ask"


@pytest.mark.parametrize(
    "branch, command",
    [
        ("main", "git push"),
        ("main", "git push origin HEAD"),
        ("feat/e-001-f-001-a", "git push origin main"),
        ("feat/e-001-f-001-a", "git push origin HEAD:main"),
        ("feat/e-001-f-001-a", "git push origin feat/e-001-f-001-a:refs/heads/main"),
        ("feat/e-001-f-001-a", "git push origin HEAD:master"),
        ("feat/e-001-f-001-a", "git push --delete origin main"),
        ("feat/e-001-f-001-a", "git push origin :main"),
        ("feat/e-001-f-001-a", "git push -d origin refs/heads/main"),
    ],
)
def test_push_to_main_is_denied(plan_repo, branch, command):
    assert _plan(plan_repo, branch, command) == "deny"


def test_git_aliases_from_config_are_expanded(plan_repo):
    _git(plan_repo, "config", "alias.pf", "push --force")
    _git(plan_repo, "config", "alias.pm", "push origin main")
    _git(plan_repo, "config", "alias.sh", "!echo x")
    try:
        assert _plan(plan_repo, "feat/e-001-f-001-a", "git pf") == "deny"
        assert _plan(plan_repo, "feat/e-001-f-001-a", "git pm") == "deny"
        assert _plan(plan_repo, "feat/e-001-f-001-a", "git sh") == "ask"
        assert _plan(plan_repo, "feat/e-001-f-001-a", "git status") is None
    finally:
        for alias in ("pf", "pm", "sh"):
            _git(plan_repo, "config", "--unset", f"alias.{alias}")


def test_task_id_without_feature_is_not_a_plan_id():
    plan = sys.modules["guard_plan"]
    assert plan.plan_id("feat/e-001-t-001-x") is None
    assert plan.plan_id("feat/e-001-f-001-t-001-x") == "E-001/F-001/T-001"


def test_repo_state_handles_paths_with_spaces(tmp_path):
    repo = tmp_path / "katalog ze spacją"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "feat/e-001-f-001-a")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "--allow-empty", "-m", "x")
    state = sys.modules["guard_plan"].repo_state(str(repo))
    assert state is not None and state[0].endswith("katalog ze spacją")
    assert state[1] in ("feat/e-001-f-001-a", "HEAD")


def test_shell_asks_for_powershell_alias_definitions():
    assert _shell("Set-Alias p git", "PowerShell") == "ask"


def test_push_and_pr_ask_outside_a_repository(tmp_path):
    payload = {"tool_name": "Bash", "tool_input": {"command": "git push"}, "cwd": str(tmp_path)}
    assert shell.decide(payload)[0] == "ask"


def test_settings_register_guards_fail_closed_and_mirror_shell_rules():
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert settings["permissions"]["disableBypassPermissionsMode"] == "disable"
    assert "defaultMode" not in settings["permissions"]
    handlers = [h for group in settings["hooks"]["PreToolUse"] for h in group["hooks"]]
    assert len(handlers) == 2
    assert all(h.get("onFailure") == "block" and h.get("timeout") for h in handlers)
    for kind in ("deny", "ask", "allow"):
        rules = settings["permissions"][kind]
        bash = {r[len("Bash(") :] for r in rules if r.startswith("Bash(")}
        pwsh = {r[len("PowerShell(") :] for r in rules if r.startswith("PowerShell(")}
        assert bash == pwsh, f"reguły {kind} dla Bash i PowerShell muszą być zdublowane"
    for rule in ("git push *", "gh pr create *", "git commit *"):
        assert f"Bash({rule})" in settings["permissions"]["allow"]
    deny = settings["permissions"]["deny"]
    assert deny.index("Read(**/.env.*)") < deny.index("Read(!**/.env*.example)")
