"""Tests for scripts/ci_docs_only.py, which lets CI skip the suite for a docs-only PR."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "ci_docs_only.py"


def _git(repo: Path, *args: str) -> str:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    identity = ("-c", "user.email=t@test", "-c", "user.name=t")
    result = subprocess.run(
        ["git", *identity, *args],
        cwd=repo,
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def _write(repo: Path, name: str, text: str = "x\n") -> None:
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def _answer(repo: Path, base: str, head: str) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(
        [sys.executable, str(SCRIPT), base, head],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-q", "-b", "main")
    _write(
        tmp_path,
        "custom_components/securitas/hub.py",
        "a long enough file to be seen as renamed\n" * 5,
    )
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "initial")
    _git(tmp_path, "switch", "-q", "-c", "branch")
    return tmp_path


@pytest.mark.parametrize(
    ("files", "expected"),
    [
        (["README.md"], "true"),
        (["docs/index.md", "docs/images/a.png", "LICENSE"], "true"),
        (["README.md", "custom_components/securitas/hub.py"], "false"),
        (["custom_components/securitas/strings.json"], "false"),
        (["requirements.txt"], "false"),
        ([".github/workflows/tests.yaml"], "false"),
    ],
)
def test_answer_for_changed_files(repo: Path, files: list[str], expected: str) -> None:
    for name in files:
        _write(repo, name)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "change")
    assert _answer(repo, "main", "branch").stdout.strip() == expected


def test_code_renamed_to_a_docs_file_is_not_docs_only(repo: Path) -> None:
    _git(repo, "mv", "custom_components/securitas/hub.py", "notes.md")
    _git(repo, "commit", "-q", "-m", "rename")
    assert _answer(repo, "main", "branch").stdout.strip() == "false"


def test_code_that_landed_on_main_since_does_not_count(repo: Path) -> None:
    _write(repo, "README.md")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "docs")
    _git(repo, "switch", "-q", "main")
    _write(repo, "custom_components/securitas/hub.py", "changed\n")
    _git(repo, "commit", "-q", "-a", "-m", "code")
    assert _answer(repo, "main", "branch").stdout.strip() == "true"


def test_no_changed_files_is_not_docs_only(repo: Path) -> None:
    assert _answer(repo, "main", "branch").stdout.strip() == "false"


def test_unknown_commit_gives_no_answer(repo: Path) -> None:
    """CI runs everything unless the answer is exactly `true`."""
    result = _answer(repo, "0" * 40, "branch")
    assert result.returncode != 0
    assert result.stdout == ""
