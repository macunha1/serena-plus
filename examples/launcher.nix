{ pkgs, serena-plus }:
let
  servers = pkgs.writeText "serena-servers.json" (
    builtins.toJSON {
      python = {
        adapter = "generic";
        command = [
          (pkgs.lib.getExe pkgs.zuban)
          "server"
        ];
        languageId = "python";
        extensions = [
          ".py"
          ".pyi"
        ];
      };
      nix = {
        adapter = "builtin";
        command = [ (pkgs.lib.getExe pkgs.nixd) ];
        languageId = "nix";
      };
    }
  );
in
pkgs.writeShellApplication {
  name = "serena-plus-example";
  text = ''
    export SERENA_CONFIG_FILE=${./serena_config.yml}
    export SERENA_LANGUAGE_SERVERS=${servers}
    exec ${pkgs.lib.getExe serena-plus} "$@"
  '';
}
