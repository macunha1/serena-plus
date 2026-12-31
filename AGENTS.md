# Serena+ development

Use the [implementation map](docs/PROJECT_CONTEXT.md) to trace server
registration, storage and packaging to their tests.

Keep the SolidLSP plugin usable with the unmodified host. Put application
changes in focused patches against the revision pinned by the flake.
Run the [development checks](docs/development.md) after changing either side.

Keep Nix inputs in `flake.lock` and the local and CI task graph in
[`devenv.nix`](devenv.nix). Put GitHub build steps under
[`.dev/ci/github`](.dev/ci/github/). Keep workflow discovery, job permissions
and publishing in `.github/workflows/release.yml`. Publishing jobs consume
the verified artifact without rebuilding it or checking out the repository.
Keep branch, pull request and manual runs build-only. A new version tag
creates the GitHub release and publishes to PyPI in the same workflow run.

Release both distributions from this checkout at the version in
`pyproject.toml`. Keep the application self-contained and test the standalone
plugin against its PyPI host. Run the [release checks](docs/releases.md)
after changing packaging. Both registries must receive the same tested files.

Keep provider commands and settings in the consuming deployment. Use
disposable homes, project files and credentials in tests. Never copy a real
runtime directory or generated credential into this repository or a Nix input.

Update the [language server guide](docs/language-servers.md) with changes to
the manifest or adapters. Keep the [storage contract](docs/settings.md)
and the [license notices](COPYING.md) in sync with the implementation.
