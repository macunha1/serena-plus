"""Keep machine-owned data out of declarative Serena settings."""

import hashlib
import json
import os
import stat
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import UUID, uuid4

from filelock import FileLock


def _xdg_root(variable: str, default: str) -> Path:
    path = Path(os.environ.get(variable, ""))
    return path if path.is_absolute() else Path.home() / default


def runtime_home() -> Path:
    home = os.environ.get("SERENA_HOME", "").strip()
    return Path(home) if home else _xdg_root("XDG_STATE_HOME", ".local/state") / "serena"


def project_cache(root: str) -> str:
    """Worktrees with the same directory name need independent symbol caches."""
    key = hashlib.sha256(os.fsencode(Path(root).resolve())).hexdigest()
    return str(_xdg_root("XDG_CACHE_HOME", ".cache") / "serena" / key)


def _write_private(path: Path, content: str) -> None:
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as temporary:
        try:
            temporary.write(content)
            temporary.flush()
            os.fsync(temporary.fileno())
            os.replace(temporary.name, path)
        finally:
            Path(temporary.name).unlink(missing_ok=True)


def _project_paths(paths: object) -> list[str]:
    if not isinstance(paths, list) or not all(isinstance(p, str) and Path(p).is_absolute() for p in paths):
        raise ValueError("Serena+ projects must be a list of absolute directory paths")
    return list(dict.fromkeys(str(Path(p).resolve()) for p in paths))


class ManagedState:
    """Persist only local project registrations and the shared project server credential."""

    def __init__(self, settings: dict) -> None:
        if not isinstance(settings, dict) or "projects" not in settings:
            raise ValueError("Managed Serena settings require a projects list")
        if "auth_secret" in settings:
            raise ValueError("Remove auth_secret from managed settings. Serena+ stores it privately.")
        self.declared = _project_paths(settings["projects"])
        patterns = settings.get("trusted_project_path_patterns", [])
        if not isinstance(patterns, list) or not all(isinstance(item, str) for item in patterns):
            raise ValueError("trusted_project_path_patterns must be a list of patterns")
        self.directory = runtime_home() / "managed"
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        permissions = self.directory.lstat()
        if not stat.S_ISDIR(permissions.st_mode) or permissions.st_uid != os.getuid() or permissions.st_mode & 0o077:
            raise PermissionError(f"Serena+ requires a private directory owned by the current user: {self.directory}")
        self._lock = FileLock(self.directory / "state.lock", timeout=15)
        self._projects = self.directory / "projects.json"

    def auth_secret(self) -> str:
        path = self.directory / "auth_secret"
        with self._lock:
            try:
                permissions = path.lstat()
            except FileNotFoundError:
                secret = str(uuid4())
                _write_private(path, secret + "\n")
                return secret
            if (
                not stat.S_ISREG(permissions.st_mode)
                or permissions.st_mode & 0o077
                or permissions.st_uid != os.getuid()
            ):
                raise PermissionError(f"Unsafe Serena+ credential file: {path}")
            try:
                return str(UUID(path.read_text(encoding="utf-8").strip()))
            except ValueError:
                raise ValueError(f"Invalid Serena+ credential file: {path}") from None

    def _read_projects(self) -> list[str]:
        try:
            content = self._projects.read_text(encoding="utf-8")
        except FileNotFoundError:
            return []
        return _project_paths(json.loads(content))

    def project_paths(self) -> list[str]:
        with self._lock:
            return list(dict.fromkeys(self.declared + self._read_projects()))

    def require_local(self, path: str) -> None:
        if str(Path(path).resolve()) in self.declared:
            raise ValueError("Remove the declared project from the managed Serena settings")

    def update_projects(self, previous: set[str], current: set[str]) -> None:
        """Merge this session's changes with registrations made since it started."""
        removed = previous - current
        for path in removed:
            self.require_local(path)
        added = {str(Path(path).resolve()) for path in current - previous} - set(self.declared)
        with self._lock:
            projects = (set(self._read_projects()) - removed) | added
            _write_private(self._projects, json.dumps(sorted(projects), indent=2) + "\n")
