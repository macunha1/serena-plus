{
  inputs,
  lib,
  pkgs,
  ...
}:
let
  host = inputs.serena.packages.${pkgs.stdenv.hostPlatform.system}.serena-env;
  python = pkgs.python311;
  releaseInterpreters = [
    python
    pkgs.python312
    pkgs.python313
    pkgs.python314
  ];
  # Only the test tools use these constraints. Resolve each wheel as a PyPI consumer would.
  testConstraints = pkgs.runCommand "serena-test-constraints.txt" { } ''
    export HOME="$TMPDIR"
    ${pkgs.uv}/bin/uv export --project ${inputs.serena} --python ${python.interpreter} \
      --locked --offline --no-emit-project --extra dev > "$out"
  '';
in
{
  dotenv.enable = false;
  languages.python = {
    enable = true;
    package = python;
    lsp.enable = false;
    uv.enable = true;
  };
  packages = [
    pkgs.action-validator
    pkgs.actionlint
    pkgs.nixfmt
    pkgs.ruff
    pkgs.ty
    pkgs.zuban
  ];
  tasks = {
    "plus:lint" = {
      description = "Check Nix, Python, GitHub workflows and local actions";
      wantedBy = [ ];
      exec = ''
        set -e
        nixfmt --check flake.nix devenv.nix nix/*.nix examples/*.nix
        ruff check src tests scripts
        ruff format --check src tests scripts
        actionlint .github/workflows/*.yml
        action-validator .dev/ci/github/*/action.yml
      '';
    };
    "plus:typecheck" = {
      description = "Check the plugin, storage and release scripts against the pinned host";
      wantedBy = [ ];
      exec = "ty check --python ${host}";
    };
    "plus:ci" = {
      description = "Build Serena+ and test the installed plugin and CLI";
      after = [
        "plus:lint"
        "plus:typecheck"
      ];
      before = [ "devenv:enterTest" ];
      wantedBy = [ "devenv:enterTest" ];
      exec = "nix flake check --impure --no-update-lock-file";
    };
    "plus:dist" = {
      description = "Collect the wheels and source archives and check their metadata";
      after = [ "plus:ci" ];
      wantedBy = [ ];
      exec = ''
        set -e
        nix build --no-update-lock-file --out-link result-dist .#dist
        ${pkgs.twine}/bin/twine check --strict result-dist/*/*.whl result-dist/*/*.tar.gz
      '';
    };
    "plus:release" = {
      description = "Verify both distributions on every supported Python with public PyPI";
      after = [ "plus:dist" ];
      wantedBy = [ ];
      showOutput = true;
      exec = ''
        ${python.interpreter} -I scripts/check_release.py --test-constraints ${testConstraints} \
          ${lib.escapeShellArgs (map (p: p.interpreter) releaseInterpreters)}
      '';
    };
  };
}
