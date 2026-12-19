"""Limity czasu w `.github/workflows/ci.yml` (issue #43).

Git domyślnie czeka bez końca na połączenie HTTPS, które przestało przesyłać dane, a
`actions/checkout` ponawia fetch tylko po błędzie, nie po zawieszeniu. Bez limitu niskiej
prędkości zawieszony checkout trwał do `timeout-minutes` joba (5 min w `changes`).
"""

from pathlib import Path

import yaml

WORKFLOW = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "ci.yml"


def _workflow():
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def _checkout_steps(job):
    return [step for step in job.get("steps", []) if str(step.get("uses", "")).startswith("actions/checkout@")]


def test_git_http_aborts_stalled_connection():
    env = _workflow().get("env", {})
    assert int(env.get("GIT_HTTP_LOW_SPEED_LIMIT", 0)) > 0
    # Krótki czas, żeby trzy próby actions/checkout zmieściły się w limicie kroku.
    assert 0 < int(env.get("GIT_HTTP_LOW_SPEED_TIME", 0)) <= 30


def test_every_job_has_timeout():
    jobs = _workflow()["jobs"]
    without_timeout = [name for name, job in jobs.items() if "timeout-minutes" not in job]
    assert without_timeout == []


def test_every_checkout_has_own_timeout():
    jobs = _workflow()["jobs"]
    steps = [(name, step) for name, job in jobs.items() for step in _checkout_steps(job)]
    assert steps, "ci.yml nie ma kroków actions/checkout"
    for name, step in steps:
        assert 0 < int(step.get("timeout-minutes", 0)) <= jobs[name]["timeout-minutes"], name
