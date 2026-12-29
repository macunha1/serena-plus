"""Validate the server allowlist before SolidLSP loads any adapters."""
# SPDX-License-Identifier: MIT

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal


@dataclass(frozen=True, slots=True)
class ServerSpec:
    adapter: Literal["builtin", "generic"]
    command: tuple[str, ...]
    language_id: str
    priority: int | None
    extensions: tuple[str, ...] = ()
    filename_pattern: re.Pattern[str] | None = None


def _command(key: str, value: object) -> tuple[str, ...]:
    if (
        not isinstance(value, list)
        or not value
        or not all(isinstance(arg, str) and "\0" not in arg for arg in value)
        or not Path(value[0]).is_absolute()
        or not Path(value[0]).is_file()
        or not os.access(value[0], os.X_OK)
    ):
        raise ValueError(f"Managed server '{key}' requires an executable absolute command")
    return tuple(value)


def _server(key: str, spec: object) -> ServerSpec:
    if not isinstance(spec, dict):
        raise TypeError(f"Expected a server definition for '{key}'")
    language_id = spec.get("languageId")
    if not isinstance(language_id, str) or not language_id.strip():
        raise ValueError(f"Missing languageId for '{key}'")
    priority = spec.get("priority")
    if priority is not None and type(priority) is not int:
        raise ValueError(f"Expected an integer priority for '{key}'")
    command = _command(key, spec.get("command"))
    adapter = spec.get("adapter")
    if adapter == "builtin":
        return ServerSpec("builtin", command, language_id, priority)
    if adapter != "generic":
        raise ValueError(f"Unknown adapter for '{key}'")

    extensions = spec.get("extensions")
    if (
        not isinstance(extensions, list)
        or not extensions
        or not all(isinstance(ext, str) and ext for ext in extensions)
    ):
        raise ValueError(f"Generic server '{key}' requires file extensions")
    pattern: object = spec.get("filenamePattern")
    if pattern is not None and not isinstance(pattern, str):
        raise ValueError(f"Expected a string filenamePattern for '{key}'")
    try:
        compiled = re.compile(pattern) if pattern is not None else None
    except re.error as error:
        raise ValueError(f"Invalid filenamePattern for '{key}': {error.msg}") from error
    return ServerSpec("generic", command, language_id, priority, tuple(extensions), compiled)


def parse_manifest(value: object) -> dict[str, ServerSpec]:
    if not isinstance(value, dict):
        raise TypeError("Expected a JSON object keyed by language server name")
    servers = {}
    for key, spec in value.items():
        if not isinstance(key, str) or not key.strip():
            raise ValueError("A language server needs a nonempty key")
        servers[key] = _server(key, spec)
    return servers
