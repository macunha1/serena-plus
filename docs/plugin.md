# Serena+ plugin for SolidLSP

**Use a new language server in [Serena](https://github.com/oraios/serena)
without waiting for an upstream release.**

Point a built-in SolidLSP adapter at a binary you installed yourself, or
register a new server from JSON. Each machine supplies the executable and
arguments. Your team shares a project file with portable server names.

Install the plugin in Serena's tool environment.

```sh
uv tool install --python 3.14 serena-agent --with serena-plus-plugin
```

## Try Zuban for Python

Save this [server manifest](https://github.com/macunha1/serena-plus/blob/main/docs/language-servers.md)
as `servers.json`. Replace the example path with the absolute path to your
Zuban installation.

```json
{
  "python_zuban": {
    "adapter": "generic",
    "command": ["/opt/tools/bin/zuban", "server"],
    "languageId": "python",
    "extensions": [".py", ".pyi"]
  }
}
```

1. Set `SERENA_LANGUAGE_SERVERS` to the absolute path of `servers.json` in
   your MCP client.
2. Set `language_servers: [python_zuban]` in the project's `project.yml`.
3. Restart Serena and ask your client to find the definition of a Python function.

The manifest lists every enabled server. This example enables only Zuban.
Unset the variable and restore your project's original server selection
to return to Serena's defaults.

For immutable settings, Nix rollbacks and private XDG state, install
[Serena+](https://github.com/macunha1/serena-plus) in its own environment.
The full application includes this plugin and checks the registry at startup.
