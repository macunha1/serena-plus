# SPDX-License-Identifier: GPL-3.0-or-later
{
  formats,
  python311,
  runCommand,
  uv,
  serenaSource,
  serenaRevision,
  patchedSource,
}:
let
  plugin = builtins.fromTOML (builtins.readFile ../pyproject.toml);
  upstream = builtins.fromTOML (builtins.readFile (serenaSource + "/pyproject.toml"));
  releaseFiles = "${plugin.project.urls.Repository}/blob/v${plugin.project.version}";
  application = {
    inherit (plugin) build-system;
    project = {
      name = "serena-plus";
      description = "Serena with immutable settings for Nix, private XDG state and custom language servers";
      readme = "README.md";
      inherit (plugin.project) authors entry-points version;
      urls = plugin.project.urls // {
        Documentation = "${releaseFiles}/README.md";
        "Upstream source" = "https://github.com/oraios/serena/tree/${serenaRevision}";
      };
      inherit (upstream.project) dependencies requires-python license;
      license-files = [
        "LICENSE"
        "LICENSES/*"
        "COPYING.md"
      ];
      scripts = {
        serena-plus = upstream.project.scripts.serena;
        serena-plus-hooks = upstream.project.scripts.serena-hooks;
      };
    };
    tool.hatch.build.targets.wheel.packages =
      upstream.tool.hatch.build.targets.wheel.packages ++ plugin.tool.hatch.build.targets.wheel.packages;
  };
  appMetadata = (formats.toml { }).generate "pyproject.toml" application;
  python = python311.withPackages (packages: [ packages.hatchling ]);

  # uv builds each wheel from its own sdist, which must work outside this checkout.
  build =
    project: prepare:
    runCommand "${project.name}-${project.version}-dist" { nativeBuildInputs = [ uv ]; } ''
      export HOME="$TMPDIR/home"
      mkdir -p "$HOME" source
      cd source
      ${prepare}
      uv build --offline --no-build-isolation --python ${python}/bin/python
      mkdir -p "$out"
      cp dist/*.tar.gz dist/*.whl "$out/"
    '';
  pluginDist = build plugin.project ''
    mkdir -p docs src
    cp ${../pyproject.toml} pyproject.toml
    cp ${../LICENSE} LICENSE
    cp ${../docs/plugin.md} docs/plugin.md
    cp -R ${../src/serena_plus} src/serena_plus
  '';
  appDist = build application.project ''
    cp ${appMetadata} pyproject.toml
    cp -R ${patchedSource}/src src
    chmod u+w src
    cp -R ${../src/serena_plus} src/serena_plus
    # PyPI renders Markdown outside the checkout. Resolve relative links at the release tag.
    sed -E 's@\]\(([^):]+)\)@](${releaseFiles}/\1)@g' ${../README.md} > README.md
    cp ${../LICENSE} LICENSE
    cp -R ${../LICENSES} LICENSES
    cp ${../COPYING.md} COPYING.md
    cp -R ${../patches} patches
  '';
in
{
  inherit appDist;
  inherit (application.project) name version description;
  wheel = runCommand "serena-plus-plugin-wheel" { } ''
    mkdir -p "$out"
    cp ${pluginDist}/*.whl "$out/"
  '';
  dist = runCommand "serena-plus-distributions-${application.project.version}" { } ''
    mkdir -p "$out"
    cp -R ${appDist} "$out/${application.project.name}"
    cp -R ${pluginDist} "$out/${plugin.project.name}"
  '';
}
