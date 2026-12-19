from unittest.mock import MagicMock

import pytest

from app.jobs import analysis


def arrange(monkeypatch):
    updates, roots = [], []

    def clone(url, dest):
        roots.append(dest.parent)
        dest.mkdir()
        (dest / "a.py").write_text("def run(): pass")

    monkeypatch.setattr(analysis, "clone", clone)
    monkeypatch.setattr(
        analysis, "update", lambda repo, **fields: updates.append(fields)
    )
    monkeypatch.setattr(analysis, "Session", MagicMock())
    monkeypatch.setattr(analysis, "write_graph", MagicMock())
    monkeypatch.setattr(analysis, "cached_summary", MagicMock())
    return updates, roots


def test_job_progress_and_temporary_cleanup(monkeypatch):
    updates, roots = arrange(monkeypatch)
    analysis.run_analysis("test", "https://github.com/example/example")
    assert [u["progress"] for u in updates] == [10, 30, 60, 85, 100]
    assert updates[-1]["status"] == "completed"
    assert all(not root.exists() for root in roots)


@pytest.mark.parametrize("operation", ["clone", "write_graph", "cached_summary"])
def test_job_failure_is_sanitized_and_cleaned(monkeypatch, caplog, operation):
    updates, roots = arrange(monkeypatch)

    def fail(*args, **kwargs):
        raise RuntimeError("password=do-not-leak")

    monkeypatch.setattr(analysis, operation, fail)
    analysis.run_analysis("test", "https://github.com/example/example")
    assert updates[-1]["status"] == "failed"
    assert "do-not-leak" not in updates[-1]["error"]
    assert "do-not-leak" not in caplog.text
    assert all(not root.exists() for root in roots)


def test_clone_limit_reason_is_actionable(monkeypatch):
    updates, _ = arrange(monkeypatch)

    def fail(*args):
        raise ValueError("Repository clone timed out")

    monkeypatch.setattr(analysis, "clone", fail)
    analysis.run_analysis("test", "https://github.com/example/example")
    assert updates[-1]["error"] == "Repository clone timed out"
