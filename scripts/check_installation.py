"""Exercise installed SolidLSP discovery before installing any test tools."""

import argparse
import json
import os
import sys
from importlib import metadata, resources
from pathlib import Path
from tempfile import TemporaryDirectory

import serena
from solidlsp.ls_config import LanguageServerRegistry

import serena_plus
from serena_plus.servers import ManagedCommand


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("distribution", choices=["serena-plus", "serena-plus-plugin"])
    parser.add_argument("--host-prefix", type=Path, default=Path(sys.prefix))
    args = parser.parse_args()

    assert Path(serena_plus.__file__).is_relative_to(sys.prefix)
    assert Path(serena.__file__).is_relative_to(args.host_prefix)
    bundled = args.distribution == "serena-plus"
    license_id = "GPL-3.0-or-later" if bundled else "MIT"
    assert metadata.metadata(args.distribution)["License-Expression"] == license_id
    assert resources.files(serena_plus).joinpath("storage.py").is_file() == bundled
    assert resources.files(serena).joinpath("resources/serena_config.template.yml").is_file()

    with TemporaryDirectory() as directory:
        manifest = Path(directory) / "servers.json"
        server = {
            "adapter": "generic",
            "languageId": "python",
            "extensions": [".py"],
            "command": [sys.executable, "server"],
        }
        manifest.write_text(json.dumps({"python_zuban": server}), encoding="utf-8")
        os.environ["SERENA_LANGUAGE_SERVERS"] = str(manifest)
        implementation = LanguageServerRegistry.get_instance().resolve("python_zuban").get_ls_class()
        assert issubclass(implementation, ManagedCommand)
        assert implementation.managed_command == (sys.executable, "server")


if __name__ == "__main__":
    main()
