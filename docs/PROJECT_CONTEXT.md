# Serena+ implementation map

Serena+ exposes two independent controls. `SERENA_LANGUAGE_SERVERS`
selects the commands SolidLSP can launch. `SERENA_CONFIG_FILE` tells the
patched application to read immutable settings and persist local state
separately. With both variables unset, Serena retains its writable global
configuration and default server selection.

See the [README](../README.md) for installation and
[development checks](development.md) for the test commands.

## From a project key to a running server

1. The deployment supplies the executables, environment and
   [server manifest](language-servers.md). The [example launcher](../examples/launcher.nix)
   selects Zuban and nixd. The shared [project file](../.dev/serena/project.yml)
   selects the portable keys `python` and `nix`.
2. SolidLSP discovers the `solidlsp.language_server_registration` entry
   point in [package metadata](../pyproject.toml). It calls `register` in
   [servers.py](../src/serena_plus/servers.py), which reads the JSON file.
3. `register_servers` calls [parse_manifest](../src/serena_plus/manifest.py)
   to validate the commands and compile the filename patterns. It prepares
   every adapter before changing the registry. Built-in adapters keep
   their language-specific behavior. Generic adapters provide standard
   LSP initialization. Both launch the
   supplied argument vector. Omitted built-ins cannot invoke an installer.
   An empty object disables all built-ins.
4. When a manifest is set, the [patched CLI](../patches/required-registration.patch)
   calls `require_registration` in the same process after discovery. A
   missing plugin or a later replacement of a registered class stops
   startup. The standalone plugin runs on an unmodified host without
   this additional check.

To trace a change, scope CodeGraphContext to the absolute checkout path
and look up callers of `register_servers`. Check the results against Serena
references in `servers.py` and [test_servers.py](../tests/test_servers.py).
The call from `register` is visible in Python. The link from the host to
`register` is in package metadata. The [wheel check](../nix/check-wheel.nix)
and the [installed package check](../scripts/check_installation.py) exercise
that link on an unmodified host. CodeGraphContext is a development
tool and runs independently of Serena+.

## From global settings to worktree data

The [settings patch](../patches/managed-settings.patch) loads the selected
YAML without rewriting it or changing its permissions. It merges declared
projects with local registrations. Registration grants no trust. An omitted
trust list defaults to empty in managed mode.

| Data | Owner and location |
| --- | --- |
| Settings and trust policy | The deployment supplies `SERENA_CONFIG_FILE`, which can point into the Nix store or the XDG configuration directory |
| Local registrations and project server credential | [ManagedState](../src/serena_plus/storage.py) keeps `managed/projects.json` and `managed/auth_secret` under the runtime home |
| Logs and hook data | The [runtime paths patch](../patches/runtime-paths.patch) uses `SERENA_HOME` when set and otherwise `$XDG_STATE_HOME/serena` |
| Rebuildable symbols | `project_cache` hashes the resolved worktree path under `$XDG_CACHE_HOME/serena` |
| Project selection | The example prefers `.dev/serena/project.yml` and recognizes the legacy `.serena/` directory when the configured directory is absent |

Clients and the project server share a runtime home. Each writer applies
its own additions and removals to the latest local registrations under a
file lock. Private files are replaced atomically. Rolling a timeout from
30 seconds to 60 and back to 30 preserves both registrations and the
credential. Clearing a symbol cache leaves both intact.

The [storage contract](settings.md) covers permissions, local overrides
and rollback. [Storage tests](../tests/test_storage.py) exercise stale
clients, concurrent processes and unchanged YAML. The
[stdio test](../tests/test_example.py) queries both example servers
with disposable state.

## Building the two distributions

[pyproject.toml](../pyproject.toml) owns the version and plugin entry point.
[distributions.nix](../nix/distributions.nix) builds both distributions
from the same registration code.

- `serena-plus-plugin` supplies the plugin for upstream Serena. Its wheel
  excludes the application storage module.
- `serena-plus` bundles the plugin and patched host. [package.nix](../nix/package.nix)
  applies the patches to the [pinned Serena source](../flake.nix) and uses
  the application wheel in the Nix runtime. The [CLI patch](../patches/cli-identity.patch)
  reports both the distribution version and the upstream version.

Install the two distributions in separate environments. Both supply the
same Python module and entry point. The [GitHub build action](../.dev/ci/github/build/action.yml)
runs `plus:release` from [devenv.nix](../devenv.nix). The
[release workflow](../.github/workflows/release.yml) uses the same tested
wheels and source archives for GitHub Releases and PyPI. See the
[release checks](releases.md), [distribution notices](../COPYING.md) and
[upstream update steps](development.md#update-serena) when changing the pin.
