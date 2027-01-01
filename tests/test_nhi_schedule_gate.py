"""Smoke-test the actual shell gate in the workflow without GitHub/network."""
import os
import pathlib
import subprocess

import pytest

BASE = pathlib.Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("event,count,expected", [
    ("schedule", "0", "true"),
    ("schedule", "1", "false"),
    ("workflow_dispatch", "error", "true"),
])
def test_schedule_gate(tmp_path, event, count, expected):
    workflow = (BASE / ".github/workflows/nhi-refresh.yml").read_text()
    shell = workflow.split("id: check", 1)[1].split("run: |\n", 1)[1].split("\n  refresh:", 1)[0]
    script = "\n".join(line[10:] for line in shell.splitlines())
    gh = tmp_path / "gh"
    gh.write_text('#!/bin/bash\nif [ "$MOCK_COUNT" = error ]; then exit 1; fi\nprintf "%s\\n" "$MOCK_COUNT"\n')
    gh.chmod(0o755)
    out = tmp_path / "output"
    env = dict(os.environ, PATH=f"{tmp_path}:{os.environ['PATH']}",
               EVENT=event, REPO="owner/repo", GITHUB_OUTPUT=str(out), MOCK_COUNT=count)
    subprocess.run(["bash", "-c", script], env=env, check=True)
    assert out.read_text().strip() == f"should_run={expected}"


def test_schedule_gate_fails_closed_on_unavailable_api(tmp_path):
    workflow = (BASE / ".github/workflows/nhi-refresh.yml").read_text()
    shell = workflow.split("id: check", 1)[1].split("run: |\n", 1)[1].split("\n  refresh:", 1)[0]
    gh = tmp_path / "gh"
    gh.write_text("#!/bin/sh\nexit 1\n")
    gh.chmod(0o755)
    out = tmp_path / "output"
    env = dict(os.environ, PATH=f"{tmp_path}:{os.environ['PATH']}", EVENT="schedule",
               REPO="owner/repo", GITHUB_OUTPUT=str(out))
    result = subprocess.run(["bash", "-c", "\n".join(line[10:] for line in shell.splitlines())], env=env)
    assert result.returncode != 0 and not out.exists()
