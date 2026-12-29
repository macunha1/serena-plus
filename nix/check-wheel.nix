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
  .venv/bin/python -I ${../scripts/check_installation.py} serena-plus-plugin --host-prefix ${host}
  touch "$out"
''
