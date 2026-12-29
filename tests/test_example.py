"""Run the public example with real Nix and Python language servers over stdio."""

import asyncio
import json
import os
import re

from mcp.client.session import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


async def _call(client, name, **arguments):
    reply = await client.call_tool(name, arguments)
    assert not reply.is_error, reply.content
    return reply.content[0].text


async def _query_example(command, repo, home):
    server = StdioServerParameters(
        command=command,
        args=["start-mcp-server", "--project-from-cwd", "--context", "ide"],
        cwd=repo / "src",
        env={
            "HOME": str(home),
            "XDG_CACHE_HOME": str(home / "cache"),
            "XDG_STATE_HOME": str(home / "state"),
            "SERENA_USAGE_REPORTING": "false",
        },
    )
    async with asyncio.timeout(60), stdio_client(server) as streams, ClientSession(*streams) as client:
        await client.initialize()
        instructions = await _call(client, "initial_instructions")
        match = re.search(r"session id is `([^`]+)`", instructions)
        assert match
        for path, symbol in [("src/main.py", "greet_user"), ("default.nix", "greeting")]:
            code = f's.lsp.get_symbols_overview("{path}")'
            result = await _call(client, "serena_repl", session=match[1], code=code)
            assert symbol in result, result


def test_example_uses_both_servers_and_xdg_storage(tmp_path):
    repo = tmp_path / "project"
    home = tmp_path / "home"
    folder = repo / ".dev/serena"
    folder.mkdir(parents=True)
    (repo / "src").mkdir()
    home.mkdir()
    (folder / "project.yml").write_text("project_name: sample\nlanguage_servers: [python, nix]\n")
    (repo / "src/main.py").write_text("def greet_user(name):\n    return 'Hello ' + name\n")
    (repo / "default.nix").write_text('{ greeting = "hello"; }\n')
    asyncio.run(_query_example(os.environ["SERENA_EXAMPLE_BIN"], repo, home))

    state = home / "state/serena"
    assert json.loads((state / "managed/projects.json").read_text()) == [str(repo.resolve())]
    assert (state / "managed/auth_secret").is_file()
    assert not (state / "serena_config.yml").exists()
    assert not (folder / "cache").exists()
    assert not (repo / ".serena").exists()
    for key in ("nix", "python"):
        assert list((home / "cache/serena").glob(f"*/cache/{key}"))
