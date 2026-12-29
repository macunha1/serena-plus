"""Exercise the installed Serena configuration path with disposable worktrees."""

import json
import os
import select
import stat
import subprocess
import sys
from pathlib import Path

import pytest
from serena.config.serena_config import SerenaConfig

from serena_plus.storage import ManagedState, project_cache, runtime_home


@pytest.fixture(autouse=True)
def managed_config(monkeypatch, tmp_path):
    monkeypatch.setenv("SERENA_CONFIG_FILE", str(tmp_path / "managed.yml"))


def settings(path, timeout=30, projects=()):
    contents = {"projects": list(map(str, projects)), "tool_timeout": timeout, "web_dashboard_open_on_launch": False}
    path.write_text(json.dumps(contents))
    path.chmod(0o444)
    return path


def project(root):
    folder = root / ".serena"
    folder.mkdir(parents=True)
    (folder / "project.yml").write_text(f"project_name: {root.name}\nlanguage_servers: [python]\n")
    return str(root.resolve())


def load(path):
    os.environ["SERENA_CONFIG_FILE"] = str(path)
    return SerenaConfig.from_config_file()


def test_rollback_keeps_projects_and_secret(tmp_path):
    original = settings(tmp_path / "first.yml")
    upgrade = settings(tmp_path / "second.yml", 60)
    snapshots = {path: path.read_bytes() for path in (original, upgrade)}
    root = project(tmp_path / "repo")
    first = load(original)
    first.get_registered_project(root, autoregister=True)
    first.save_web_dashboard_open_on_launch(True)
    second = load(upgrade)
    rollback = load(original)

    assert [c.tool_timeout for c in (first, second, rollback)] == [30, 60, 30]
    assert second.project_paths == rollback.project_paths == [root]
    assert rollback.web_dashboard_open_on_launch is False
    assert not rollback.is_trusted_project_path(root)
    assert len({c.auth_secret for c in (first, second, rollback)}) == 1
    for path, contents in snapshots.items():
        assert path.read_bytes() == contents
        assert stat.S_IMODE(path.stat().st_mode) == 0o444

    state = runtime_home() / "managed"
    assert stat.S_IMODE(state.stat().st_mode) == 0o700
    for entry in ("auth_secret", "projects.json"):
        assert stat.S_IMODE((state / entry).stat().st_mode) == 0o600
    assert json.loads((state / "projects.json").read_text()) == [root]
    assert not (runtime_home() / "serena_config.yml").exists()


def test_declarations_do_not_leak_into_local_state(tmp_path):
    declared = project(tmp_path / "versioned")
    local = project(tmp_path / "local")
    first = settings(tmp_path / "first.yml", projects=[declared, declared])
    second = settings(tmp_path / "second.yml")
    config = load(first)
    config.get_registered_project(local, autoregister=True)
    with pytest.raises(ValueError, match="declared project"):
        config.remove_project("versioned")
    with pytest.raises(ValueError, match="declared project"):
        config.remove_registered_project(config.get_registered_project(declared))
    assert config.project_paths == sorted([declared, local])
    assert load(second).project_paths == [local]
    load(second).remove_project("local")
    assert load(first).project_paths == [declared]


def test_stale_sessions_merge_adds_and_removals(tmp_path):
    path = settings(tmp_path / "managed.yml")
    first = project(tmp_path / "first")
    second = project(tmp_path / "second")
    load(path).get_registered_project(first, autoregister=True)
    stale = load(path)
    load(path).remove_project("first")
    stale.get_registered_project(second, autoregister=True)
    assert load(path).project_paths == [second]


def test_independent_processes_share_credential_and_merge_writes(tmp_path):
    config = settings(tmp_path / "managed.yml")
    roots = [project(tmp_path / f"repo-{i}") for i in range(3)]
    worker = """
import sys
from pathlib import Path
from serena.config.serena_config import SerenaConfig

config = SerenaConfig.from_config_file()
print('ready', flush=True)
input()
config.get_registered_project(sys.argv[1], autoregister=True)
if config.auth_secret != SerenaConfig.from_config_file().auth_secret:
    sys.exit(2)
"""
    processes = [
        subprocess.Popen(
            [sys.executable, "-I", "-c", worker, root],
            cwd=tmp_path,
            env=os.environ | {"SERENA_CONFIG_FILE": str(config)},
            text=True,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        )
        for root in roots
    ]
    try:
        for child in processes:
            assert select.select([child.stdout], [], [], 30)[0], "Timed out waiting for configuration load"
            assert child.stdout.readline().strip() == "ready"
        for child in processes:
            child.stdin.write("\n")
            child.stdin.flush()
        for child in processes:
            assert child.wait(timeout=30) == 0
    finally:
        for child in processes:
            if child.poll() is None:
                child.kill()
            child.communicate()
    assert sorted(load(config).project_paths) == sorted(roots)


@pytest.mark.parametrize("content", ["not: [valid", "projects: relative", "projects: []\nauth_secret: prohibited"])
def test_invalid_settings_are_never_repaired(tmp_path, content):
    path = tmp_path / "invalid.yml"
    path.write_text(content)
    with pytest.raises(ValueError):
        load(path)
    assert path.read_text() == content
    assert not (runtime_home() / "serena_config.yml").exists()


def test_corrupt_state_is_not_replaced(tmp_path):
    path = settings(tmp_path / "managed.yml")
    load(path)
    state = runtime_home() / "managed"
    registry = state / "projects.json"
    registry.write_text("invalid")
    with pytest.raises(ValueError):
        load(path)
    assert registry.read_text() == "invalid"
    registry.unlink()
    credential = state / "auth_secret"
    credential.write_text("")
    with pytest.raises(ValueError, match="Invalid Serena"):
        load(path)
    credential.chmod(0o644)
    with pytest.raises(PermissionError):
        load(path)


def test_private_directory_cannot_be_a_link(tmp_path):
    root = runtime_home()
    root.mkdir()
    (root / "managed").symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(PermissionError):
        ManagedState({"projects": []})


def test_xdg_paths_are_scoped_to_the_worktree(tmp_path, monkeypatch):
    monkeypatch.delenv("SERENA_HOME")
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "user-state"))
    assert runtime_home() == tmp_path / "user-state/serena"
    first = project_cache(str(tmp_path / "one/repo"))
    assert Path(first).parent == tmp_path / "cache/serena"
    assert first != project_cache(str(tmp_path / "two/repo"))
    monkeypatch.setenv("XDG_STATE_HOME", "relative")
    assert runtime_home() == Path.home() / ".local/state/serena"


def test_trust_only_follows_the_declaration(tmp_path):
    trusted = project(tmp_path / "trusted")
    other = project(tmp_path / "other")
    path = tmp_path / "declared.yml"
    path.write_text(json.dumps({"projects": [other], "trusted_project_path_patterns": [trusted]}))
    config = load(path)
    assert config.is_trusted_project_path(trusted)
    assert not config.is_trusted_project_path(other)
    config.get_registered_project(trusted, autoregister=True)
    assert not load(settings(tmp_path / "new.yml")).is_trusted_project_path(trusted)
