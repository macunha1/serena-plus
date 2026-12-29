# Serena+

Roll back a timeout without losing a project registration. Pick the exact
language server each project runs. Keep generated credentials out of the
settings you share.

Serena+ is an independent extension to [Serena](https://github.com/oraios/serena).
The application bundles a patched Serena and a SolidLSP plugin. You can also
use the plugin with upstream Serena. Both read the same language server manifest.

## Install a Python release

For read-only settings and private runtime state, install the full application.
Use the second command as the stdio command in your MCP client.

```sh
uv tool install serena-plus
serena-plus start-mcp-server --project-from-cwd --context ide
```

To keep upstream Serena and supply your own language servers, install
the plugin alongside its host in a separate tool environment.

```sh
uv tool install serena-agent --with serena-plus-plugin
serena start-mcp-server --project-from-cwd --context ide
```

The application already includes the plugin. Installing both distributions
in the same Python environment would give two packages ownership of the
same files. See the [language server guide](docs/language-servers.md) for
the manifest format and [release guide](docs/releases.md) for local builds.

## Try it on this checkout

With Nix flakes enabled, run these commands from the repository root.

```sh
nix build --no-update-lock-file .#example
./result/bin/serena-plus-example --version
```

Configure your MCP client to start the following command over stdio, with
the repository root as the working directory. Use the absolute path to the
launcher if the client resolves commands from a different directory.

```sh
./result/bin/serena-plus-example start-mcp-server --project-from-cwd --context ide
```

The [example launcher](examples/launcher.nix) supplies Zuban for Python and
nixd for Nix. It uses [read-only settings](examples/serena_config.yml) and
the [project's server selection](.dev/serena/project.yml). Ask the client
to find `register_servers` in `src/serena_plus/servers.py` and list its callers.

To run the same example against a disposable project, including symbol
queries for both languages, use the [development checks](docs/development.md).

## Nix packages

| You want to | Build | What you get |
| --- | --- | --- |
| Bring your own language servers to an existing Serena environment | `nix build .#wheel` | An installable SolidLSP plugin |
| Keep settings immutable and persist local registrations | `nix build` | The patched CLI, plugin and matching Serena runtime |
| Inspect both Python distributions | `nix build .#dist` | Two wheels and their matching source archives |
| Try the Python and Nix configuration above | `nix build .#example` | A launcher with the two server packages and settings |

The Nix package also provides `serena` and `serena-hooks` as aliases for
`serena-plus` and `serena-plus-hooks`.
Without `SERENA_CONFIG_FILE` or `SERENA_LANGUAGE_SERVERS`, it keeps
Serena's normal writable configuration and server selection.

- [Install the plugin and add a language server](docs/language-servers.md)
- [Configure storage, project discovery and trust](docs/settings.md)
- [Trace server registration, storage and packaging](docs/PROJECT_CONTEXT.md)
- [Run the checks and update the upstream revision](docs/development.md)

## Licensing

The standalone plugin is [MIT-licensed](LICENSE). The patched Serena
application is GPL-3.0-or-later. See [distribution and attribution](COPYING.md).
