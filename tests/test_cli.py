"""Check the installed command's public invocation contract."""

import subprocess
import sys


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
