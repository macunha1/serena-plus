{
  description = "Serena+ with immutable Nix settings, private XDG state and custom language servers for SolidLSP";

  nixConfig = {
    extra-substituters = [ "https://devenv.cachix.org" ];
    extra-trusted-public-keys = [
      "devenv.cachix.org-1:w1cLUi8dv3hnoSPGAuibQv+f9TZLr6cv/Hm9XgU50cw="
    ];
  };

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  inputs.devenv = {
    url = "github:cachix/devenv/v2.4.0";
    inputs.nixpkgs.follows = "nixpkgs";
  };
  inputs.serena = {
    url = "github:oraios/serena/4ae5e870e05804d7c05f296f199848061670bbcf";
    inputs.nixpkgs.follows = "nixpkgs";
  };

  outputs =
    { nixpkgs, devenv, ... }@inputs:
    let
      forSystems = nixpkgs.lib.genAttrs [
        "x86_64-linux"
        "aarch64-linux"
        "aarch64-darwin"
      ];
      packages = forSystems (
        system:
        let
          pkgs = nixpkgs.legacyPackages.${system};
          serena-plus = pkgs.callPackage ./nix/package.nix { inherit inputs; };
        in
        {
          inherit serena-plus;
          default = serena-plus;
          inherit (serena-plus) runtime wheel dist;
          patched-source = serena-plus.patchedSource;
          example = pkgs.callPackage ./examples/launcher.nix { inherit serena-plus; };
        }
      );
    in
    {
      inherit packages;
      checks = forSystems (system: {
        integration = packages.${system}.default.tests.integration;
        plugin = import ./nix/check-wheel.nix {
          pkgs = nixpkgs.legacyPackages.${system};
          host = inputs.serena.packages.${system}.serena-env;
          inherit (packages.${system}) wheel;
        };
      });
      devShells = forSystems (system: {
        default = devenv.lib.mkShell {
          inherit inputs;
          pkgs = nixpkgs.legacyPackages.${system};
          modules = [ ./devenv.nix ];
        };
      });

      formatter = forSystems (system: nixpkgs.legacyPackages.${system}.nixfmt);
    };
}
