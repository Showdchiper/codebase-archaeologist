import pytest
from app.services.clone import canonical_url, sources


def test_url():
    assert (
        canonical_url("https://github.com/pallets/flask/")
        == "https://github.com/pallets/flask.git"
    )
    for invalid in [
        "http://github.com/a/b",
        "https://github.com.evil/a/b",
        "https://github.com/a/b?x=1",
        "https://github.com/a/..",
        "https://user@github.com/a/b",
        "https://github.com/a/b/tree/main",
    ]:
        with pytest.raises(ValueError):
            canonical_url(invalid)


def test_sources(tmp_path):
    (tmp_path / "a.py").write_text("pass")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "b.js").write_text("ignored")
    (tmp_path / "link.py").symlink_to(tmp_path / "a.py")
    assert [p.name for p in sources(tmp_path)] == ["a.py"]
