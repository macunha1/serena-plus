# SPDX-License-Identifier: GPL-3.0-or-later
# Adapted from oraios/serena's flake.nix by Matheus Cunha on 2026-12-29.
# Install the release wheel with the dependencies from Serena's lock.
{
  lib,
  stdenv,
  inputs,
  callPackage,
  applyPatches,
  python311,
  makeWrapper,
  wrapGAppsHook3,
  gobject-introspection,
  gtk3,
  libayatana-appindicator,
  runCommand,
  zuban,
  serenaSource ? inputs.serena.outPath,
}:
let
  inherit (inputs.serena.inputs) uv2nix pyproject-nix pyproject-build-systems;
  workspace = uv2nix.lib.workspace.loadWorkspace { workspaceRoot = serenaSource; };
  pyprojectHacks = callPackage pyproject-nix.build.hacks { };
  patchedSource = applyPatches {
    name = "serena-managed-source";
    src = serenaSource;
    patchFlags = [
      "-p1"
      "--fuzz=0"
      "--no-backup-if-mismatch"
    ];
    patches = [
      ../patches/managed-settings.patch
      ../patches/runtime-paths.patch
      ../patches/required-registration.patch
      ../patches/cli-identity.patch
    ];
  };
  distributions = callPackage ./distributions.nix {
    inherit serenaSource patchedSource;
    serenaRevision = inputs.serena.rev;
  };
  pythonSet = (callPackage pyproject-nix.build.packages { python = python311; }).overrideScope (
    lib.composeManyExtensions [
      pyproject-build-systems.overlays.default
      (workspace.mkPyprojectOverlay { sourcePreference = "wheel"; })
      (final: prev: {
        serena-plus = stdenv.mkDerivation {
          pname = distributions.name;
          inherit (distributions) version;
          src = distributions.appDist;
          nativeBuildInputs = [ final.pyprojectWheelHook ];
          passthru.dependencies = prev.serena-agent.passthru.dependencies;
        };
        ruamel-yaml-clib = prev.ruamel-yaml-clib.overrideAttrs (previousAttrs: {
          nativeBuildInputs = (previousAttrs.nativeBuildInputs or [ ]) ++ [ final.setuptools ];
        });
        proxy-tools = prev.proxy-tools.overrideAttrs (previousAttrs: {
          nativeBuildInputs = (previousAttrs.nativeBuildInputs or [ ]) ++ [ final.setuptools ];
        });
        pywebview = prev.pywebview.overrideAttrs (previousAttrs: {
          nativeBuildInputs = (previousAttrs.nativeBuildInputs or [ ]) ++ [
            final.setuptools
            final.setuptools-scm
          ];
        });
      })
      (
        _final: prev:
        lib.optionalAttrs stdenv.hostPlatform.isLinux {
          pycairo = pyprojectHacks.nixpkgsPrebuilt {
            from = python311.pkgs.pycairo;
            prev.passthru = {
              dependencies = { };
              optional-dependencies = { };
              dependency-groups = { };
            };
          };
          pygobject3 = pyprojectHacks.nixpkgsPrebuilt {
            from = python311.pkgs.pygobject3;
            prev.passthru = {
              dependencies.pycairo = [ ];
              optional-dependencies = { };
              dependency-groups = { };
            };
          };
          # pystray discovers GI at runtime, outside its wheel metadata.
          pystray = prev.pystray.overrideAttrs (previousAttrs: {
            passthru = (previousAttrs.passthru or { }) // {
              dependencies = (previousAttrs.passthru.dependencies or { }) // {
                pygobject3 = [ ];
              };
            };
          });
        }
      )
    ]
  );
  runtime = pythonSet.mkVirtualEnv "serena-plus-env" { serena-plus = [ ]; };
  testEnvironment = pythonSet.mkVirtualEnv "serena-plus-test-env" {
    serena-plus = [ ];
    pytest = [ ];
  };
in
stdenv.mkDerivation (finalAttrs: {
  pname = distributions.name;
  inherit (distributions) version;
  src = serenaSource;
  dontUnpack = true;
  dontWrapGApps = true;
  nativeBuildInputs = [
    makeWrapper
  ]
  ++ lib.optionals stdenv.hostPlatform.isLinux [
    wrapGAppsHook3
    gobject-introspection
  ];
  buildInputs = lib.optionals stdenv.hostPlatform.isLinux [
    gtk3
    libayatana-appindicator
  ];
  installPhase = ''
    runHook preInstall
    mkdir -p "$out/bin"
    makeWrapper ${runtime}/bin/serena-plus "$out/bin/serena"
    ln -s serena "$out/bin/serena-plus"
    makeWrapper ${runtime}/bin/serena-plus-hooks "$out/bin/serena-hooks"
    ln -s serena-hooks "$out/bin/serena-plus-hooks"
    mkdir -p "$out/share/doc/serena-plus"
    cp -r ${../LICENSES} "$out/share/doc/serena-plus/LICENSES"
    cp ${../COPYING.md} "$out/share/doc/serena-plus/COPYING.md"
    cp ${../LICENSE} "$out/share/doc/serena-plus/LICENSE"
    runHook postInstall
  '';
  preFixup = lib.optionalString stdenv.hostPlatform.isLinux ''
    wrapProgram "$out/bin/serena" "''${gappsWrapperArgs[@]}"
  '';
  passthru = {
    inherit runtime patchedSource;
    inherit (distributions) wheel dist;
    tests.integration =
      runCommand "serena-plus-checks"
        {
          nativeBuildInputs = [ testEnvironment ];
          SERENA_BIN = "${finalAttrs.finalPackage}/bin/serena-plus";
          SERENA_EXAMPLE_BIN = lib.getExe (
            callPackage ../examples/launcher.nix { serena-plus = finalAttrs.finalPackage; }
          );
          ZUBAN_BIN = lib.getExe zuban;
        }
        ''
          export HOME="$TMPDIR/home"
          export UV_OFFLINE=1
          export SERENA_USAGE_REPORTING=false
          mkdir -p "$HOME"
          cp ${../pyproject.toml} pyproject.toml
          cp -R ${../tests} tests
          chmod -R u+w tests
          cd tests
          ${testEnvironment}/bin/python -m pytest -q -p no:cacheprovider --confcutdir=. .
          touch "$out"
        '';
  };
  meta = {
    description = "Serena with immutable settings and externally managed language servers";
    license = lib.licenses.gpl3Plus;
    mainProgram = "serena-plus";
    platforms = lib.platforms.linux ++ lib.platforms.darwin;
  };
})
