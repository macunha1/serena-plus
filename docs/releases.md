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

The task runs the [development checks](development.md) and Twine's strict
metadata checks. It verifies the plugin sources in both archive formats,
then installs each wheel in a fresh environment for each supported Python
version. The [installation check](../scripts/check_installation.py) exercises
imports, resources and SolidLSP discovery before pytest is installed.
The behavior tests cover the CLI, storage and a live Zuban request.
Running the task locally cannot publish a release.

The [builder](../nix/distributions.nix) runs `uv build` offline for each
distribution. It builds each wheel from its own source archive. The application
inherits its Python dependencies from pinned Serena and includes the plugin
source directly. The Nix launcher installs that application wheel using
Serena's lock file. The public installation checks need network access.
They resolve each wheel's runtime dependencies from PyPI as a user would.
Only the pytest install uses constraints exported from Serena's locked
development dependencies. The public resolution can change between runs.

For the files alone, run `nix build --no-update-lock-file --out-link result-dist .#dist`.
The `serena-plus/` and `serena-plus-plugin/` directories under `result-dist/`
each contain a wheel and a source archive. Running `uv build` at the
repository root builds only the standalone plugin.

To try the wheels before uploading them, use separate uv tool environments.

```sh
uv tool install --python 3.14 result-dist/serena-plus/*.whl
uv tool install --python 3.14 serena-agent --with result-dist/serena-plus-plugin/*.whl
```

## GitHub Actions

[GitHub discovers workflows](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)
in `.github/workflows`. Keep triggers, permissions, job ordering and the
two Trusted Publisher identities in [release.yml](../.github/workflows/release.yml).
The [build action](../.dev/ci/github/build/action.yml) runs after checkout.
It installs Nix, restores the Nix store, runs `plus:release` and uploads
the complete `result-dist` directory as one `distributions` artifact.
Publishing jobs download it without checking out or building source.

Update the install action, Nix installer URL and checksum together in the
build action. Pin external actions to full commit hashes. The store cache
key includes the runner platform, build action, Nix lock and environment
files. The runner keeps a profile for the shell and task runner through
cache cleanup. A cache hit still runs the checks. Hosted runner images
and PyPI remain external inputs.

## Configure the first release

Create both [GitHub environments](https://github.com/macunha1/serena-plus/settings/environments).
For each one, choose **Selected branches and tags** and add a **Tag** rule
for `v*`. Configure one [PyPI Trusted Publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)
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
2. Push the release commit and its signed `v<VERSION>` tag. Pushing the tag
   does not publish the packages. Run [Python distributions](https://github.com/macunha1/serena-plus/actions/workflows/release.yml)
   manually on the release commit and inspect the `distributions` artifact.
3. Publish a GitHub release using that tag (for example, `v0.1.1` for `0.1.1`).
   Publishing a prerelease also triggers PyPI uploads. Use a prerelease
   version such as `0.1.1rc1` for that case.
4. The workflow checks the tag, attaches the four files to the GitHub release,
   then publishes each pair to its PyPI project. Verify both project pages
   and the GitHub release assets.

If one PyPI job fails, correct the publisher configuration and rerun only
the failed job with the original artifact. If the files need changes,
release a new version. Published PyPI filenames cannot be reused.
