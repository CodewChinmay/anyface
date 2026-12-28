import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

import pytest

from anyface import App
from anyface.app import parse_server_options
from anyface.options import ServerOptions
from anyface.server import bind_socket, start_uvicorn

httpx = pytest.importorskip("httpx")
pytest.importorskip("mcp")

from anyface.mcp_server import create_mcp_http  # noqa: E402


@asynccontextmanager
async def connect(url, **headers):
    from mcp import ClientSession
    from mcp.client import streamable_http

    if hasattr(streamable_http, "streamable_http_client"):
        async with (
            httpx.AsyncClient(headers=headers) as http,
            streamable_http.streamable_http_client(url, http_client=http) as streams,
            ClientSession(streams[0], streams[1]) as session,
        ):
            await session.initialize()
            yield session
        return
    async with (
        streamable_http.streamablehttp_client(url, headers=headers) as streams,
        ClientSession(streams[0], streams[1]) as session,
    ):
        await session.initialize()
        yield session


def exchange(app, options, work):
    asgi = create_mcp_http(list(app.specs.values()), "Tools", options)
    sock = bind_socket("127.0.0.1", 0)
    url = f"http://127.0.0.1:{sock.getsockname()[1]}/mcp"
    with start_uvicorn(asgi, "127.0.0.1", sock, url):
        return asyncio.run(work(url))


def outcome(result):
    failed = getattr(result, "is_error", None)
    return bool(result.isError if failed is None else failed), result.content[0].text


def test_mcp_http_options():
    options = parse_server_options(["--mcp", "--http", "--token-env", "TOKEN", "--allow-host", "a.example"], "app")
    assert options.http and options.token_env == "TOKEN" and options.allow_host == ["a.example"]
    for args in (
        ["--http"],
        ["--api", "--http"],
        ["--mcp", "--token-env"],
        ["--mcp", "--allow-host", "a.example"],
        ["--mcp", "--http", "--open"],
        ["--mcp", "--http", "--reload"],
    ):
        with pytest.raises(SystemExit):
            parse_server_options(args, "app")


def test_mcp_http_auth_and_tool_call():
    calls = []
    app = App()

    @app
    def count() -> int:
        calls.append(1)
        return len(calls)

    token = "fixture-token-for-mcp"

    async def exercise(url):
        async with httpx.AsyncClient() as http:
            payload = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "count", "arguments": {}}}
            for headers in ({}, {"Authorization": "Bearer wrong"}):
                response = await http.post(url, json=payload, headers=headers)
                assert response.status_code == 401 and response.headers["www-authenticate"] == "Bearer"
            assert (await http.post(url, headers={"Host": "foreign.example"})).status_code == 400
            known = {"Authorization": f"Bearer {token}", "Origin": "https://evil.example"}
            assert (await http.post(url, json=payload, headers=known)).status_code == 403
            assert not calls

        async with connect(url, Authorization=f"Bearer {token}") as session:
            assert [tool.name for tool in (await session.list_tools()).tools] == ["count"]
            await session.call_tool("count", {})
            assert calls == [1]

    exchange(app, ServerOptions(token=token), exercise)


def test_mcp_http_answers_to_an_allowed_host():
    app = App()

    @app
    def ping() -> str:
        return "pong"

    async def exercise(url):
        async with connect(url, Host="tools.example") as session:
            assert outcome(await session.call_tool("ping", {}))[1] == "pong"
        async with httpx.AsyncClient() as http:
            assert (await http.post(url, headers={"Host": "other.example"})).status_code == 400

    exchange(app, ServerOptions(allowed_hosts=("tools.example",)), exercise)


@pytest.mark.parametrize("public", [True, False])
def test_mcp_http_on_a_public_address_keeps_files_and_errors_private(tmp_path, public):
    secret = tmp_path / "secret.txt"
    secret.write_text("private")
    app = App()

    @app
    def read(file: Path) -> str:
        return file.read_text()

    @app
    def fail() -> str:
        raise ValueError("password is hunter2")

    async def exercise(url):
        async with connect(url) as session:
            return [
                outcome(await session.call_tool("read", {"file": str(secret)})),
                outcome(await session.call_tool("fail", {})),
            ]

    host = "0.0.0.0" if public else "127.0.0.1"
    (read_failed, text), (failed, message) = exchange(app, ServerOptions(host=host), exercise)
    assert failed and ("hunter2" in message) is not public
    assert read_failed is public and ("private" in text) is not public

    if public:
        allowed = exchange(app, ServerOptions(host=host, allow_server_paths=True), exercise)
        assert allowed[0] == (False, "private")


def test_mcp_http_uses_the_timeout_and_run_limit():
    app = App()

    @app
    async def wait() -> str:
        await asyncio.sleep(5)
        return "late"

    async def exercise(url):
        async with connect(url) as session:
            return await asyncio.gather(*(session.call_tool("wait", {}) for _ in range(2)))

    results = [outcome(result) for result in exchange(app, ServerOptions(timeout=0.5, max_runs=1), exercise)]
    assert all(failed for failed, _ in results)
    messages = sorted(message for _, message in results)
    assert any("0.5 seconds" in message for message in messages)
    assert any("already in progress" in message for message in messages)
