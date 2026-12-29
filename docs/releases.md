# Release Serena+ and its SolidLSP plugin

One version in [pyproject.toml](../pyproject.toml) identifies both distributions.
The [release workflow](../.github/workflows/release.yml) tests the four files once
and sends the same files to GitHub Releases and PyPI.

| Distribution | Contents | Host |
| --- | --- | --- |
| `serena-plus` | Patched application, plugin and storage code | Serena source pinned in [flake.lock](../flake.lock) |
| `serena-plus-plugin` | MIT-licensed server registration code | Released `serena-agent` declared in `pyproject.toml` |

## Build and test locally

Run the same task as the GitHub runner from the repository root.

```sh
nix develop --impure --no-update-lock-file --command devenv tasks run plus:release
```

The task runs [the Nix checks](development.md) and Twine's strict metadata
checks, then installs each wheel in its own temporary Python environment.
This last step needs network access
to resolve dependencies from PyPI as a user would. It exercises the CLI,
storage and server registration, including a live Zuban request. It cannot
publish a release.

The [builder](../nix/distributions.nix) runs `uv build` offline for each
distribution. It builds each wheel from its own source archive. The application
inherits its Python dependencies from pinned Serena and includes the plugin
source directly. The Nix launcher installs that application wheel using
Serena's lock file.

For the files alone, run `nix build --no-update-lock-file --out-link result-dist .#dist`.
The `serena-plus/` and `serena-plus-plugin/` directories under `result-dist/`
each contain a wheel and a source archive. Running `uv build` at the
repository root builds only the standalone plugin.

To try the wheels before uploading them, use separate uv tool environments.

```sh
uv tool install result-dist/serena-plus/*.whl
uv tool install serena-agent --with result-dist/serena-plus-plugin/*.whl
```

## Configure the first release

Create the following GitHub environments and restrict deployments to release
tags. Configure one [PyPI Trusted Publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)
per row. Use owner `macunha1`, repository `serena-plus` and workflow filename
`release.yml` for both.

| PyPI project | GitHub environment |
| --- | --- |
| `serena-plus` | `pypi-serena-plus` |
| `serena-plus-plugin` | `pypi-serena-plus-plugin` |

For a new project, register a pending publisher in the PyPI account.
Pending registrations do not reserve names. The two environments give each
publishing job access to its own project through OpenID Connect. Keep PyPI
credentials out of the repository and build jobs.

The workflow attaches assets after publication. It requires a repository
that allows uploads to published releases. With
[immutable releases](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases),
assets must be added to a draft before publication.

## Publish a version

1. Set the version in `pyproject.toml`. Review the application pin, plugin
   dependency, [license notices](../COPYING.md) and local release checks.
2. Run **Python distributions** manually on the release commit to inspect
   the `distributions` artifact. Manual runs and pull requests only build and test.
3. Publish a GitHub release on that commit with the exact tag `v<VERSION>`
   (for example, `v0.1.0` for `0.1.0`). Publishing a prerelease also triggers
   PyPI uploads. Use a prerelease version such as `0.1.0rc1` for that case.
4. The workflow checks the tag, attaches the four files to the GitHub release,
   then publishes each pair to its PyPI project. Verify both project pages
   and the GitHub release assets.

If one PyPI job fails, correct the publisher configuration and rerun only
the failed job with the original artifact. If the files need changes,
release a new version. Published PyPI filenames cannot be reused.
