"""Keep test registrations and caches out of the caller's Serena home."""

import pytest


@pytest.fixture(autouse=True)
def private_runtime(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("SERENA_HOME", str(tmp_path / "state"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    monkeypatch.delenv("SERENA_LANGUAGE_SERVERS", raising=False)
    monkeypatch.delenv("SERENA_CONFIG_FILE", raising=False)
