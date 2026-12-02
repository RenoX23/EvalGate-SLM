"""Reusing published evidence must never read a key or issue another request."""

import runpy
import sys
from pathlib import Path

import pytest


def test_completed_experiment_never_resends(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def forbidden(*args: object, **kwargs: object) -> object:
        raise AssertionError("completed evidence must be reused without credentials or dispatch")

    monkeypatch.setattr("evalgate.config.groq_api_key", forbidden)
    monkeypatch.setattr("evalgate.groq._post", forbidden)
    monkeypatch.setattr("evalgate.runs.execute_to_file", forbidden)
    monkeypatch.setattr(sys, "argv", ["run_phase3.py", "--execute"])
    script = Path(__file__).resolve().parents[1] / "tools/run_phase3.py"
    runpy.run_path(str(script), run_name="__main__")
    assert "COMPLETE requests=788" in capsys.readouterr().out
