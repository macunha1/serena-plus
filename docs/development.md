# Develop and test Serena+

Run the complete local check from the repository root.

```sh
nix develop --impure --no-update-lock-file --command devenv tasks run plus:ci
```

The development shell needs the working directory for devenv. The lock file
pins Nixpkgs, devenv and Serena. The Serena revision supplies its own
`uv.lock` and Python build inputs.

| Check | Scope |
| --- | --- |
| `plus:lint` | Ruff checks and formatting, nixfmt and actionlint |
| `checks.<system>.plugin` | Install the wheel in a fresh environment and load a new server key with unmodified Serena |
| `checks.<system>.integration` | Run the patched CLI, multi-process state tests, live Zuban requests and the stdio example |
| `plus:release` | Run `plus:ci`, then install both [release distributions](releases.md) in separate environments using public PyPI |

For a shorter feedback loop, build the relevant check directly. Substitute
your Nix system when running on another platform.

```sh
nix build --no-link --no-update-lock-file -L .#checks.x86_64-linux.integration
nix build --no-link --no-update-lock-file -L .#checks.x86_64-linux.plugin
```

The flake exposes packages for x86-64 Linux, ARM Linux and Apple Silicon.
Run the development shell on the target system. During evaluation, devenv
can require a native build to prepare the task runner's Nixpkgs source.

## Where should a change live?

- [Server registration](../src/serena_plus/servers.py) belongs to the
  installable plugin. Prepare and validate the complete manifest before
  mutating the registry. Add a real request to the server tests when
  introducing a new protocol or launch behavior.
- [Private storage](../src/serena_plus/storage.py) owns file permissions,
  locking and state updates. Use temporary homes in tests. Cover rollback,
  competing clients and the default writable configuration.
- [Patches](../patches/) connect those operations to the application.
  Keep each patch focused on a single behavior and mark modified upstream
  files. Preserve the unmodified host as a separate plugin test target.
- [The distribution builder](../nix/distributions.nix) bundles the plugin
  with patched Serena and builds a separate wheel for stock Serena.
  [The Nix package](../nix/package.nix) installs the application wheel.
  [The example](../examples/launcher.nix) supplies two language servers.

## Update Serena

1. Change the Serena revision in [flake.nix](../flake.nix) and run
   `nix flake lock`. Review the changes in `flake.lock`.
2. Check Serena's license, Python requirements, entry point signatures,
   config loader and save paths. Keep the plugin's [host dependency](../pyproject.toml)
   on a tested PyPI release. The application pin can advance independently.
   Two development revisions can report the same version and expose different APIs.
3. Rebase the patches against the selected source. Use
   `nix build .#patched-source` to inspect the resulting application tree.
4. Run the [release checks](releases.md) against both hosts. Review the
   launcher with `nix build .#example`.

The [original persistence proposal](https://github.com/oraios/serena/issues/2379)
explains the rollback scenario. This project maintains that behavior
downstream. Review [distribution requirements](../COPYING.md) before
sharing application builds.
