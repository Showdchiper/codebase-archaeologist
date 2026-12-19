"""Exercise clone limits without running Git or contacting a network."""

import pytest

from app.services import clone as service


class Process:
    pid = 12345

    def __init__(self, returncode=None):
        self.returncode = returncode
        self.waited = False

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def poll(self):
        return self.returncode

    def wait(self):
        self.waited = True


@pytest.mark.parametrize("reason", ["timeout", "size"])
def test_running_clone_is_killed_on_limit(monkeypatch, tmp_path, reason):
    process = Process()
    captured = {}

    def spawn(command, **kwargs):
        captured.update(command=command, **kwargs)
        return process

    def kill(pid, signal):
        assert pid == process.pid
        process.returncode = -9

    monkeypatch.setattr(service.subprocess, "Popen", spawn)
    monkeypatch.setattr(service.os, "killpg", kill)
    monkeypatch.setattr(service.settings, "clone_timeout", 1)
    ticks = iter([0, 2 if reason == "timeout" else 0])
    monkeypatch.setattr(service.time, "monotonic", lambda: next(ticks))
    monkeypatch.setattr(service, "size", lambda _: service.settings.max_repo_bytes + 1)
    with pytest.raises(
        ValueError, match="timed out" if reason == "timeout" else "size limit"
    ):
        service.clone("https://github.com/example/example", tmp_path / "clone")
    assert process.waited
    assert captured["env"]["GIT_TERMINAL_PROMPT"] == "0"
    assert "http.followRedirects=false" in captured["command"]
    assert captured["start_new_session"] is True


@pytest.mark.parametrize(
    "returncode,bytes_,message", [(1, 0, "Clone failed"), (0, 101, "size limit")]
)
def test_completed_clone_failure_and_final_size(
    monkeypatch, tmp_path, returncode, bytes_, message
):
    monkeypatch.setattr(
        service.subprocess, "Popen", lambda *a, **kw: Process(returncode)
    )
    monkeypatch.setattr(service.settings, "max_repo_bytes", 100)
    monkeypatch.setattr(service, "size", lambda _: bytes_)
    with pytest.raises(ValueError, match=message):
        service.clone("https://github.com/example/example", tmp_path / "clone")


def test_successful_clone(monkeypatch, tmp_path):
    monkeypatch.setattr(service.subprocess, "Popen", lambda *a, **kw: Process(0))
    monkeypatch.setattr(service, "size", lambda _: 0)
    service.clone("https://github.com/example/example", tmp_path / "clone")


def test_source_count_and_individual_size_limits(monkeypatch, tmp_path):
    monkeypatch.setattr(service.settings, "max_file_bytes", 4)
    monkeypatch.setattr(service.settings, "max_files", 1)
    (tmp_path / "a.py").write_text("pass")
    (tmp_path / "large.py").write_text("# too big")
    assert [p.name for p in service.sources(tmp_path)] == ["a.py"]
    (tmp_path / "b.js").write_text("x();")
    with pytest.raises(ValueError, match="file count"):
        service.sources(tmp_path)


def test_symlink_directory_is_not_traversed(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.py").write_text("pass")
    (root / "linked").symlink_to(outside, target_is_directory=True)
    assert service.sources(root) == []


@pytest.mark.parametrize(
    "url",
    [
        "https://github.com:443/a/b",
        "https://github.com/a/b#main",
        "git@github.com:a/b.git",
        "https://github.com/a/.git",
        "https://example.com/a/b",
    ],
)
def test_rejected_urls(url):
    with pytest.raises(ValueError):
        service.canonical_url(url)
