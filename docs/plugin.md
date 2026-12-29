# Serena+ plugin for SolidLSP

Choose the language servers that upstream Serena runs. Register a new server
or keep a built-in adapter and supply the exact executable and arguments.

Install the plugin in Serena's tool environment.

```sh
uv tool install serena-agent --with serena-plus-plugin
```

Set `SERENA_LANGUAGE_SERVERS` to the absolute path of a
[server manifest](https://github.com/macunha1/serena-plus/blob/main/docs/language-servers.md)
and restart Serena. The manifest lists all enabled servers. With the variable
unset, Serena keeps its default selection.

For read-only settings, private runtime state and startup validation, install
[Serena+](https://github.com/macunha1/serena-plus) in its own environment.
The full application already includes this plugin.
