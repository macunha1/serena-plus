# Roll back settings without rolling back registrations

Set `SERENA_CONFIG_FILE` to an existing YAML file when starting the patched
CLI. Use an absolute path so every client reads the same declaration.
A file in the Nix store works as well as one under the XDG configuration
directory.

```sh
export SERENA_CONFIG_FILE="${XDG_CONFIG_HOME:-${HOME}/.config}/serena/serena_config.yml"
```

Start with [the example settings](../examples/serena_config.yml). A minimal
declaration needs a `projects` list. Use absolute directory paths for projects
you always want registered.

```yaml
projects: []
tool_timeout: 30
trusted_project_path_patterns: []
```

Serena+ leaves the file contents and permissions alone. Missing files,
malformed YAML and invalid project lists fail to load. Change declared
preferences at the source. The CLI rejects `config edit` in managed mode
and a dashboard preference change lasts only for the running session.

## What survives a new deployment?

| Content | Location with managed settings |
| --- | --- |
| User-supplied settings | The file named by `SERENA_CONFIG_FILE` |
| Local registrations | `$SERENA_HOME/managed/projects.json` |
| Generated project server credential | `$SERENA_HOME/managed/auth_secret` |
| Logs and hook state | `$SERENA_HOME/logs` and `$SERENA_HOME/hook_data` |
| SolidLSP symbol caches | `$XDG_CACHE_HOME/serena/<worktree hash>/cache/<server>` |

An explicit `SERENA_HOME` selects the runtime directory. Otherwise, managed
mode uses `$XDG_STATE_HOME/serena`. The XDG defaults are `~/.local/state`
and `~/.cache`. The cache key uses the resolved worktree path so two
checkouts with the same name do not share symbols.

The project server and its clients need the same runtime directory. Keep
`managed/` private (0700). Serena+ generates the credential once and
writes both state files with mode 0600. It rejects an `auth_secret` in
the YAML. Never put a credential in a Nix expression, repository or
language server command.

If the credential file is damaged, stop the project server and its clients.
Restore the file from a private backup, or remove the damaged file to let
the next process generate a new credential. Restart clients and server
together. Removing the symbol cache does not affect the credential or
registrations.

## Registering a project does not grant trust

Serena+ merges declared project paths with local registrations on load.
Each writer holds a file lock while applying its additions and removals
to the latest local list. A client with an older timeout cannot overwrite
the current settings or discard another client's new registration.

Remove declared paths in the YAML. A path that was also registered locally
stays registered until its local entry is removed. Unregistering a local
project keeps its source and project files intact.

In managed mode an omitted trust list defaults to empty. Review the project
before adding a trusted path. Serena checks this list before applying
project-specific language server settings. Other projects keep the global
settings.

## Project files and rollback

The example sets `project_serena_folder_location` to
`$projectDir/.dev/serena`. Serena uses an existing `.serena/` if the
configured directory is absent. The configured directory wins when both
exist. The launcher checks the nearest project file or Git boundary when
started with `--project-from-cwd`.

Share `project.yml` with the team. Keep `project.local.yml` and memories
local. Serena can still create and migrate project files. Only the global
settings file is immutable.

Use a fresh runtime directory for a trial. Serena+ leaves an existing
writable global YAML in place and does not import its registrations or
credential. To return to upstream behavior, stop all related processes,
unset both Serena+ variables and restore your original `SERENA_HOME`.
The separate managed files can stay in place for a later rollout.
