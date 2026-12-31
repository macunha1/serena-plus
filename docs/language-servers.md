# Choose the language servers Serena runs

The deployment owns the executables and their arguments. A project selects
servers by key. This keeps machine-specific paths out of shared project files.

## Install the plugin

The `serena-plus` application and the Nix example already include the plugin.
For upstream Serena, install the plugin in Serena's tool environment.

```sh
uv tool install --python 3.14 serena-agent --with serena-plus-plugin
```

To test a local build with the supported upstream release, use a fresh
environment. The wheel declares its host dependency.

```sh
nix build --no-update-lock-file .#wheel
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python ./result/*.whl
```

With Python and uv alone, run `uv build` in the checkout and use
`dist/serena_plus_plugin-*.whl` in place of `./result/*.whl`. Check
[pyproject.toml](../pyproject.toml) before adding the plugin to an existing
environment. Installing the plugin can change the installed Serena version.

Serena+ uses the
[SolidLSP registration entry point](https://oraios.github.io/serena/03-special-guides/external_language_server_registration.html).
Installing the wheel in another environment leaves the running server unchanged.
Restart the MCP process after changing the manifest or the installed plugin.

The wheel provides command selection. The [patched CLI](../patches/required-registration.patch)
also forces discovery before running a subcommand and checks the final registry.
This matters when an import fails or another plugin replaces a registration.
The upstream CLI can defer discovery and log an import error while continuing.

## Add a server

Start with the [Nix example](../examples/launcher.nix) or supply your own
JSON file through `SERENA_LANGUAGE_SERVERS`. Treat this file as executable
configuration. Keep it under the control of the person running Serena.

The NixOS configuration in `macunha1/configuration.nix` declares
[Zuban for Python](https://github.com/macunha1/configuration.nix/blob/2032658c71bb2b30b01f8f799a9a6dc748fe063e/modules/development/python.nix#L138-L150)
and [nixd for Nix](https://github.com/macunha1/configuration.nix/blob/2032658c71bb2b30b01f8f799a9a6dc748fe063e/modules/development/nix.nix#L23-L32)
in separate language modules.

The following manifest registers a new `python_zuban` key
and keeps Serena's built-in Nix adapter. Replace the sample paths with
absolute paths to your installed executables.

```json
{
  "python_zuban": {
    "adapter": "generic",
    "command": ["/opt/tools/bin/zuban", "server"],
    "languageId": "python",
    "extensions": [".py", ".pyi"]
  },
  "nix": {
    "adapter": "builtin",
    "command": ["/opt/tools/bin/nixd"],
    "languageId": "nix"
  }
}
```

The manifest is an allowlist. An omitted built-in gets a disabled adapter.
Requesting it fails instead of invoking its installer. An empty object
disables all built-ins. Unset the variable to restore upstream selection.

1. Use `builtin` with an existing key when the server supports that adapter's
   initialization and protocol. The adapter keeps its file matching rules.
2. Use `generic` for a new key or a different implementation. Supply the LSP
   language ID and the file suffixes it handles. The example launcher assigns
   Zuban to `python` so projects can keep their portable key.
3. Pass an argument array. The first element must be an absolute executable
   file. Each subsequent element is one argument. Serena+ performs no shell
   expansion. Supply any additional runtime dependencies through the launcher.
4. Select the keys in the project's `project.yml`. With the example settings
   that file lives in `.dev/serena/`.

```yaml
project_name: sample
language_servers: [python_zuban, nix]
```

For generic adapters, `filenamePattern` further restricts suffix matches with
a Python regular expression. For example, `"(^|/)templates/.*[.]yaml$"`
limits YAML files to template directories. An integer `priority` changes
auto-detection. Zero reserves the server for explicit selection.

Serena+ validates the whole manifest before changing the registry. A malformed
command, an unknown built-in key or an invalid regular expression stops
registration. Use a string for `filenamePattern` and an integer for `priority`.
Boolean values are invalid for both fields.

Set `ls_specific_settings.<key>.initializationOptions` in the global YAML for
generic initialization options. The generic adapter answers configuration
requests from `ls_specific_settings.<key>.workspace_settings`. Project-local
settings still go through Serena's [trust checks](settings.md).

## Verify the selection

In the same Python environment and with the same manifest as the launcher,
inspect the resolved executable. Substitute your server key.

```sh
export SERENA_LANGUAGE_SERVERS="${HOME}/.config/serena/servers.json"
.venv/bin/python - <<'PY'
from solidlsp.ls_config import LanguageServerRegistry

server = LanguageServerRegistry.get_instance().resolve("python_zuban")
print(server.get_ls_class().managed_command[0])
PY
```

Then query a definition and its references on a small project. Inspect the
rename edit before relying on that operation. A successful handshake alone
cannot establish that the server supports these requests. The
[Zuban test](../tests/test_servers.py) exercises a new server key against a
real executable. The [stdio test](../tests/test_example.py) exercises both
servers in the example launcher.
