# Troubleshooting

## A function can't be registered

**"has type X, which anyface can't turn into an input yet"**: use one of the [supported types](types.md), or teach anyface yours with [`register_type()`](types.md#your-own-types).

**"the type hint of 'x' could not be resolved"**: a hint names something that isn't imported when the program runs. An import under `if TYPE_CHECKING:` is the usual cause. Move it to a normal import.

**"uses \*\*options"**: anyface needs a name for every input. Take a `dict[str, str]` parameter instead.

**"two inputs would both use the option --size-width"**: a model's field and another parameter end up with the same name on the command line. Rename one of them.

## The server doesn't start

**"can't use port 8000"**: another program uses the port, or Windows has reserved it. Choose another one with `--port 8080`.

**"--token-env needs the ANYFACE_TOKEN environment variable"**: set the variable in the same terminal, or in the service that starts the server.

**"The REST API needs extra packages"**: install them with `pip install "anyface-py[api]"`, in the same environment that runs the script.

## A request is refused

**"This server only answers requests addressed to localhost"**: the request used another host name. Behind a proxy or in a container, listen with `--host 0.0.0.0` and `--token-env`, and name the public address with `--allow-host tools.example.com`.

**"Another website sent this request"**: a browser app on another origin called the API. Allow it by name with `--cors-origin`.

**"this server doesn't open files by path"**: on a public address, send the file itself as a [multipart upload](rest-api.md#uploading-files).

**415 from the REST API**: add `Content-Type: application/json`.

## A run takes too long or never ends

Give it a limit with `--timeout 30`, or `@anyface(timeout=30)` for one function. An `async def` function is cancelled. A plain function can't be stopped from outside in Python, so anyface stops waiting and reports the timeout, while the function goes on in the background until it returns, calls its `Progress` parameter or yields its next item.

**"runs are already in progress"**: too many runs are active, including ones that timed out but haven't returned. Raise the limit with `--max-runs`, or make the function check `progress.cancelled`.

## An MCP client doesn't show the tools

- Use absolute paths in the client's configuration, and give the full path of the `anyface` command if the client can't find it.
- Run the same command in a terminal. It should wait without printing anything. An import error shows up there at once.
- Restart the client after changing a function. A stdio server is started by the client and doesn't reload.
- **"the installed MCP SDK can't be used"**: upgrade it with `pip install --upgrade "anyface-py[mcp]"`.

## The result isn't what I expected

**"unsupported operand type(s)" or another `TypeError` about `str`**: the function expects a number, but has no type hint that says so, and text from the command line or the web form stays text. Write `weight: float` instead of `weight`, and `prices: list[float]` instead of `prices: list`.

**"doesn't match its return type hint"** in MCP: the function returned something other than its hint says. MCP clients rely on the published schema, so anyface reports the mismatch instead of sending a wrong result. Fix the hint, or remove it.

**A number shows as `null`**: it was `NaN` or infinite, which JSON can't express.

**The page stays blank inside another site**: anyface refuses to be framed, to protect against clickjacking. Open its own address instead.
