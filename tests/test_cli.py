"""Check the installed command's public invocation contract."""

import subprocess
import sys
from pathlib import Path


def test_module_help() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "evalgate", "--help"],
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    assert result.returncode == 0
    assert "regression gates" in result.stdout


def test_unknown_argument_fails() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "evalgate", "--unknown"],
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    assert result.returncode == 2
    assert "unrecognized arguments" in result.stderr


def test_baseline_missing_dataset_is_actionable(tmp_path: Path) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "evalgate", "baseline", "--dataset", str(tmp_path / "missing")],
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    assert result.returncode == 2
    assert "error:" in result.stderr
    assert "Traceback" not in result.stderr


def test_baseline_requires_dataset_option() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "evalgate", "baseline"],
        capture_output=True,
        text=True,
        check=False,
        timeout=10,
    )
    assert result.returncode == 2
    assert "--dataset" in result.stderr
