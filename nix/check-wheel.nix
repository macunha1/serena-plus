{
  pkgs,
  host,
  wheel,
}:
# Install the wheel outside the checkout with the unmodified host's dependencies.
pkgs.runCommand "serena-plus-plugin-check" { nativeBuildInputs = [ pkgs.uv ]; } ''
  export HOME="$TMPDIR/home"
  export UV_OFFLINE=1
  mkdir -p "$HOME"
  uv venv --python ${pkgs.python311}/bin/python --no-project .venv
  site=".venv/${pkgs.python311.sitePackages}"
  printf '%s\n' "${host}/${pkgs.python311.sitePackages}" > "$site/serena.pth"
  uv pip install --no-deps --python .venv/bin/python ${wheel}/*.whl
  export SERENA_LANGUAGE_SERVERS="$TMPDIR/servers.json"
  .venv/bin/python -I - <<'PY'
  import importlib.metadata
  import json
  import os
  import sys
  from pathlib import Path

  import serena
  import serena_plus
  from solidlsp.ls_config import LanguageServerRegistry

  assert Path(serena_plus.__file__).is_relative_to(sys.prefix)
  assert Path(serena.__file__).is_relative_to("${host}")
  assert importlib.metadata.metadata("serena-plus-plugin")["License-Expression"] == "MIT"
  assert not Path(serena_plus.__file__).with_name("storage.py").exists()
  Path(os.environ["SERENA_LANGUAGE_SERVERS"]).write_text(json.dumps({
      "python_zuban": {
          "adapter": "generic",
          "languageId": "python",
          "extensions": [".py"],
          "command": [sys.executable, "server"],
      },
  }))
  server = LanguageServerRegistry.get_instance().resolve("python_zuban")
  assert server.get_ls_class().managed_command == (sys.executable, "server")
  PY
  touch "$out"
''
