# Distributing Serena+

Serena+ is an independent project. Matheus Cunha adapted the managed server
registration and Nix integration from his workstation configuration.

- The original Serena+ Python code, examples and documentation are available
  under the [MIT license](LICENSE). The `serena-plus-plugin` wheel contains
  the server registration code and its license.
- The patches and the Nix package recipe adapted from Serena are
  [GPL-3.0-or-later](LICENSES/GPL-3.0-or-later.txt). They change how the
  Serena application loads configuration, locates runtime data and verifies
  required language servers. They also identify the CLI and its upstream
  version. Each patch carries a modification notice.
- Oraios AI and contributors license the Serena application under
  GPL-3.0-or-later and SolidLSP under MIT. See the
  [upstream licensing overview](LICENSES/Serena.txt) and
  [upstream MIT notice](LICENSES/Serena-MIT.txt).

The combined, patched `serena-plus` application is distributed under
GPL-3.0-or-later. Each release pairs its wheel with a source archive
containing the patched sources, the plugin, the patches and build metadata.
Keep the notices and license texts with copies. If you distribute binaries,
provide the corresponding source under GPLv3 section 6. For a download,
offer equivalent access to the source alongside the binary. Include the
exact upstream source, changes, plugin source, build and installation
scripts, and required dependency sources. A link to a moving branch cannot
identify the build. Include notices and dates for your own modifications.
