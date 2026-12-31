# Serena+

Version your [Serena](https://github.com/oraios/serena) setup down to the
exact build of each language server.

- **Roll back with Nix.** Pin the CLI, immutable settings and language
  servers in [one launcher](examples/launcher.nix). If an upgrade breaks
  Go to Definition, switch to the previous Nix generation and restart
  Serena+. You keep the projects you registered after the upgrade.
- **Keep secrets out of your dotfiles with XDG.** Point `SERENA_CONFIG_FILE`
  at a file in `$XDG_CONFIG_HOME` or the Nix store. In [managed mode](docs/settings.md),
  local registrations and the generated server credential default to separate
  private files under `$XDG_STATE_HOME`. Clear one worktree's symbol cache
  under `$XDG_CACHE_HOME` without touching either file.
- **Add a language server without waiting for a Serena release.** Point a
  built-in SolidLSP adapter at your own build of nixd, or register Zuban for
  Python with [a few lines of JSON](docs/language-servers.md). Your projects
  can use the same server names across machines.

Serena+ is an independent extension to Serena. The full application bundles
the [SolidLSP plugin](docs/plugin.md). You can also use the plugin on its
own with unmodified Serena.

## Install

Choose one setup. Both distributions support Python 3.11 through 3.14.
Keep them in separate Python environments because they share files.

### Serena+ with uv

Use the full application for [read-only settings and private state](docs/settings.md).

```sh
uv tool install --python 3.14 serena-plus
```

### Upstream Serena with the plugin

Install Serena and the plugin together with uv.

```sh
uv tool install --python 3.14 serena-agent --with serena-plus-plugin
```

If Serena already runs in a virtual environment, activate it and install
the plugin there instead. This can change the installed version of Serena
to match the [plugin dependency](pyproject.toml).

```sh
python -m pip install serena-plus-plugin
```

### Nix profile

With flakes enabled, install the application in your profile.

```sh
nix profile add git+https://github.com/macunha1/serena-plus
```

The Nix package also provides `serena` and `serena-hooks` as aliases for
`serena-plus` and `serena-plus-hooks`.

### NixOS and Home Manager

Add Serena+ to your flake inputs.

```nix
inputs.serena-plus.url = "git+https://github.com/macunha1/serena-plus";
```

With `inputs` and `pkgs` in scope, add
`inputs.serena-plus.packages.${pkgs.stdenv.hostPlatform.system}.default`
to `environment.systemPackages` on NixOS or `home.packages` in Home Manager.

The package alone uses Serena's writable settings. To include settings and
server binaries in each generation, follow the [Nix launcher example](examples/launcher.nix).

For a complete example, see the [Serena+ integration in
`macunha1/configuration.nix`][nixos-serena]. The [workstation configuration][nixos-host]
enables the module with `modules.agents.mcp.serena.enable = true;`.
The module [generates the YAML settings and JSON server manifest][nixos-files]
and [shares them between the CLI and MCP launcher][nixos-launcher].

[nixos-serena]: https://github.com/macunha1/configuration.nix/blob/2eedd5638c35747745c00dd0bce5a580148a511b/packages/serena/README.md?plain=1#L1-L15
[nixos-host]: https://github.com/macunha1/configuration.nix/blob/2eedd5638c35747745c00dd0bce5a580148a511b/hosts/workstations/subaru/modules.nix#L4-L15
[nixos-files]: https://github.com/macunha1/configuration.nix/blob/2eedd5638c35747745c00dd0bce5a580148a511b/modules/agents/mcp/serena.nix#L41-L73
[nixos-launcher]: https://github.com/macunha1/configuration.nix/blob/2eedd5638c35747745c00dd0bce5a580148a511b/modules/agents/mcp/serena.nix#L92-L125

## Connect an MCP client

Run the command for your client once. For upstream Serena with the plugin,
replace `serena-plus` with `serena`. Skip this step if your deployment
already registers Serena.

### Codex

```sh
codex mcp add serena -- \
  serena-plus start-mcp-server --project-from-cwd --context codex
```

### Claude Code

```sh
claude mcp add --scope user --transport stdio serena -- \
  serena-plus start-mcp-server --project-from-cwd --context claude-code
```

### Other stdio clients

Set the server command to the following and start the client in your project.

```sh
serena-plus start-mcp-server --project-from-cwd --context ide
```

The application and plugin use Serena's default language servers until you set
`SERENA_LANGUAGE_SERVERS` to the absolute path of a [server manifest](docs/language-servers.md).
Serena+ keeps its writable settings until you set [`SERENA_CONFIG_FILE`](docs/settings.md).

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

- [Install the plugin and add a language server](docs/language-servers.md)
- [Configure storage, project discovery and trust](docs/settings.md)
- [Build and test both Python releases](docs/releases.md)
- [Trace server registration, storage and packaging](docs/PROJECT_CONTEXT.md)
- [Run the checks and update the upstream revision](docs/development.md)

## Licensing

The standalone plugin is [MIT-licensed](LICENSE). The patched Serena
application is GPL-3.0-or-later. See [distribution and attribution](COPYING.md).
