"""Test both release wheels with dependencies resolved from the public index."""

import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]


def check_archive(directory: Path, version: str) -> Path:
    stem = f"{directory.name.replace('-', '_')}-{version}"
    wheel = directory / f"{stem}-py3-none-any.whl"
    source = directory / f"{stem}.tar.gz"
    if set(directory.iterdir()) != {wheel, source}:
        raise SystemExit(f"Expected only {wheel.name} and {source.name} in {directory}")

    with tarfile.open(source) as archive, ZipFile(wheel) as package:
        for path in archive.getnames() + package.namelist():
            if path.endswith((".orig", ".rej", ".pyc")):
                raise SystemExit(f"Unexpected build output in {directory.name}: {path}")
        bundled = directory.name == "serena-plus"
        for path in ("serena/__init__.py", "solidlsp/ls.py", "serena_plus/storage.py"):
            if (path in package.namelist()) != bundled:
                raise SystemExit(f"Unexpected contents for {wheel.name} at {path}")
        if package.read("serena_plus/servers.py") != (ROOT / "src/serena_plus/servers.py").read_bytes():
            raise SystemExit(f"Plugin source mismatch in {wheel.name}")
    return wheel


def test_installation(wheel: Path, home: Path) -> None:
    environment = {key: os.environ[key] for key in ("PATH", "SSL_CERT_FILE", "NIX_SSL_CERT_FILE") if key in os.environ}
    environment.update(
        HOME=str(home),
        SERENA_USAGE_REPORTING="false",
        UV_NO_CONFIG="1",
        UV_KEYRING_PROVIDER="disabled",
        UV_PYTHON_DOWNLOADS="never",
        ZUBAN_BIN=shutil.which("zuban") or "",
    )
    if not environment["ZUBAN_BIN"]:
        raise SystemExit("Run the release checks in the development shell to provide Zuban")

    def run(*command: str | Path) -> None:
        subprocess.run(command, cwd=home, env=environment, check=True)

    python = home / "venv/bin/python"
    run("uv", "venv", "--no-project", "--python", sys.executable, home / "venv")
    run("uv", "pip", "install", "--python", python, wheel)
    run("uv", "pip", "check", "--python", python)
    tests = [str(ROOT / "tests/test_servers.py")]
    if wheel.parent.name == "serena-plus":
        environment["SERENA_BIN"] = str(python.with_name("serena-plus"))
        tests.append(str(ROOT / "tests/test_storage.py"))
    else:
        tests.extend(["-m", "not application"])
    run("uv", "pip", "install", "--python", python, "pytest")
    run(python, "-I", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--strict-markers", *tests)


def main() -> None:
    version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    tag = os.environ.get("RELEASE_TAG")
    if tag and tag != f"v{version}":
        raise SystemExit(f"Release tag {tag!r} does not match v{version}")
    dist = ROOT / "result-dist"
    for name in ("serena-plus", "serena-plus-plugin"):
        wheel = check_archive(dist / name, version)
        with tempfile.TemporaryDirectory() as home:
            test_installation(wheel, Path(home))


if __name__ == "__main__":
    main()
