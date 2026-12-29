{ pkgs, ... }:
{
  dotenv.enable = false;
  packages = [
    pkgs.actionlint
    pkgs.python311
    pkgs.ruff
    pkgs.nixfmt
    pkgs.uv
    pkgs.zuban
  ];
  tasks = {
    "plus:lint" = {
      wantedBy = [ ];
      exec = ''
        set -e
        nixfmt --check flake.nix devenv.nix nix/*.nix examples/*.nix
        ruff check src tests scripts
        ruff format --check src tests scripts
        actionlint .github/workflows/*.yml
      '';
    };
    "plus:ci" = {
      description = "Build Serena+ and test the installed plugin and CLI";
      after = [ "plus:lint" ];
      before = [ "devenv:enterTest" ];
      wantedBy = [ "devenv:enterTest" ];
      exec = "nix flake check --impure --no-update-lock-file";
    };
    "plus:release" = {
      description = "Build both source archives and test their wheels against public PyPI";
      after = [ "plus:ci" ];
      wantedBy = [ ];
      exec = ''
        set -e
        nix build --no-update-lock-file --out-link result-dist .#dist
        ${pkgs.twine}/bin/twine check --strict result-dist/*/*.whl result-dist/*/*.tar.gz
        python3 scripts/check_release.py
      '';
    };
  };
}
