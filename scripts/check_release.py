"""Test both release wheels with dependencies resolved from the public index."""

import argparse
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import tomllib
from itertools import product
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DISTRIBUTIONS = ("serena-plus", "serena-plus-plugin")


def check_archive(directory: Path, version: str) -> Path:
    stem = f"{directory.name.replace('-', '_')}-{version}"
    wheel = directory / f"{stem}-py3-none-any.whl"
    source = directory / f"{stem}.tar.gz"
    if set(directory.iterdir()) != {wheel, source}:
        raise SystemExit(f"Expected only {wheel.name} and {source.name} in {directory}")

    with tarfile.open(source) as archive, ZipFile(wheel) as package:
        source_files = set(archive.getnames())
        wheel_files = set(package.namelist())
        for path in source_files | wheel_files:
            if path.endswith((".orig", ".rej", ".pyc")):
                raise SystemExit(f"Unexpected build output in {directory.name}: {path}")
        bundled = directory.name == "serena-plus"
        for path in ("serena/__init__.py", "solidlsp/ls.py", "interprompt/__init__.py", "serena_plus/storage.py"):
            if (path in wheel_files) != bundled or (f"{stem}/src/{path}" in source_files) != bundled:
                raise SystemExit(f"Unexpected contents for {directory.name} at {path}")
        for module in (ROOT / "src/serena_plus").glob("*.py"):
            if module.name == "storage.py" and not bundled:
                continue
            path = f"serena_plus/{module.name}"
            source_path = f"{stem}/src/{path}"
            if path not in wheel_files or source_path not in source_files:
                raise SystemExit(f"Missing {path} in {directory.name}")
            member = archive.extractfile(source_path)
            expected = module.read_bytes()
            if member is None or member.read() != expected or package.read(path) != expected:
                raise SystemExit(f"Source mismatch for {directory.name} at {path}")
    return wheel


def test_installation(wheel: Path, interpreter: Path, constraints: Path, home: Path, cache: Path) -> None:
    environment = {key: os.environ[key] for key in ("PATH", "SSL_CERT_FILE", "NIX_SSL_CERT_FILE") if key in os.environ}
    environment.update(
        HOME=str(home),
        SERENA_USAGE_REPORTING="false",
        UV_CACHE_DIR=str(cache),
        UV_NO_CONFIG="1",
        UV_KEYRING_PROVIDER="disabled",
        UV_PYTHON_DOWNLOADS="never",
        ZUBAN_BIN=shutil.which("zuban") or "",
    )
    if not environment["ZUBAN_BIN"]:
        raise SystemExit("Run the release checks in the development shell to provide Zuban")

    def run(*command: str | Path) -> None:
        subprocess.run(command, cwd=home, env=environment, check=True)

    print(f"Testing {wheel.name} with {interpreter.name}", flush=True)
    python = home / "venv/bin/python"
    run("uv", "venv", "--quiet", "--no-project", "--python", interpreter, home / "venv")
    run("uv", "pip", "install", "--quiet", "--python", python, wheel)
    run("uv", "pip", "check", "--python", python)
    run(python, "-I", ROOT / "scripts/check_installation.py", wheel.parent.name)
    tests = [str(ROOT / "tests/test_servers.py")]
    if wheel.parent.name == "serena-plus":
        environment["SERENA_BIN"] = str(python.with_name("serena-plus"))
        tests.append(str(ROOT / "tests/test_storage.py"))
    else:
        tests.extend(["-m", "not application"])
    run("uv", "pip", "install", "--quiet", "--python", python, "--constraints", constraints, "pytest")
    run("uv", "pip", "check", "--python", python)
    run(python, "-I", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--strict-markers", *tests)


def main() -> None:
    version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    tag = os.environ.get("RELEASE_TAG")
    if tag and tag != f"v{version}":
        raise SystemExit(f"Release tag {tag!r} does not match v{version}")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test-constraints", type=Path, required=True)
    parser.add_argument("interpreters", type=Path, nargs="*", default=[Path(sys.executable)])
    args = parser.parse_args()

    dist = ROOT / "result-dist"
    if {path.name for path in dist.iterdir()} != set(DISTRIBUTIONS):
        raise SystemExit(f"Expected only the application and plugin directories in {dist}")
    wheels = [check_archive(dist / name, version) for name in DISTRIBUTIONS]
    constraints = args.test_constraints.resolve(strict=True)
    with tempfile.TemporaryDirectory() as cache:
        for interpreter, wheel in product(args.interpreters, wheels):
            with tempfile.TemporaryDirectory() as home:
                test_installation(wheel, interpreter, constraints, Path(home), Path(cache))


if __name__ == "__main__":
    main()
