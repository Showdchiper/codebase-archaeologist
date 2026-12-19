from types import SimpleNamespace

import pytest

from app.services import clone


def test_non_git_fixture_has_no_revision(tmp_path):
    assert clone.source_revision(tmp_path) is None


@pytest.mark.parametrize("revision,valid", [("a" * 40, True), ("unexpected", False)])
def test_revision_is_validated(monkeypatch, tmp_path, revision, valid):
    (tmp_path / ".git").mkdir()
    monkeypatch.setattr(
        clone.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(stdout=revision + "\n"),
    )
    if valid:
        assert clone.source_revision(tmp_path) == revision
    else:
        with pytest.raises(ValueError, match="revision"):
            clone.source_revision(tmp_path)
