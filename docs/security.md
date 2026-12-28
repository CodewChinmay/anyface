# Security

anyface is built for running your own functions on your own machine, and the defaults reflect that.

| Protection | What it prevents |
| --- | --- |
| Listens on `127.0.0.1` only | Other machines on the network reaching your functions |
| Rejects requests not addressed to localhost | DNS rebinding, where a malicious site points its domain at your machine |
| Same-origin check on every `POST`, to the form and the API | Cross-site request forgery from other websites |
| Optional token with `--token-env` | Strangers running your functions on a shared network |
| Uploads only for `Path` parameters on a public address | Callers reading files of their choice from the server |
| Private upload folder, deleted with its run | Uploads escaping their folder, and leftover files |
| 200 MB request limit, written to disk as it arrives | A single request exhausting memory |
| At most 64 runs at once, and an optional `--timeout` | A burst of slow calls taking over the machine |
| Download-only files, strict CSP, `nosniff`, no framing | Returned HTML or SVG files running scripts, and clickjacking |

## Requiring a token

On a local address no login is needed. Before you listen on another address, put a token in an environment variable and pass `--token-env`:

```bash
export ANYFACE_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe())')"
python app.py --web --host 0.0.0.0 --token-env
python app.py --api --host 0.0.0.0 --token-env ANYFACE_TOKEN
```

- The web form shows a login page and keeps you logged in with an `HttpOnly`, `SameSite=Strict` cookie that never contains the token itself. The cookie is marked `Secure` when you log in over HTTPS, and **Log out** removes it.
- The REST API wants `Authorization: Bearer <token>` on every call. The **Authorize** button in `/docs` fills it in for you.
- The token is read only from the environment, never from the command line, where it would show up in shell history and process lists. Tokens shorter than 16 characters are refused, and comparisons run in constant time.

!!! warning
    Without `--token-env`, anyone who can reach a server on `--host 0.0.0.0` can run your functions, and anyface prints a warning when you do this. anyface serves plain HTTP, so on an untrusted network put a TLS proxy such as Caddy in front, or the token can be read in transit.

[Docker and Caddy](deploy.md) walks through a full setup with a token and HTTPS.

## Naming the public address

A server on `0.0.0.0` can't know which names lead to it, so it answers all of them. Name yours, and every other name is refused, which brings the DNS rebinding protection back:

```bash
python app.py --web --host 0.0.0.0 --token-env --allow-host tools.example.com
```

Requests addressed to `localhost` still work, for health checks.

## Files on the server

A `Path` parameter is a file your function opens, so whoever chooses the path chooses the file.

- The web form takes uploads. The path your function gets is always a fresh temporary file.
- The REST API takes uploads everywhere. A path in a JSON request works on `127.0.0.1` only, unless you pass `--allow-server-paths`.
- An MCP client over stdio runs on your machine as you, and may name any file you can open. With `--mcp --http`, that holds on `127.0.0.1` only, unless you pass `--allow-server-paths`.

A `str` parameter that your function opens as a file isn't covered by any of this. Check it yourself.

## What anyface doesn't do

- **It is not a sandbox.** Functions run with all the rights of the process. Don't serve a function that runs shell commands or code from its input to people you don't trust.
- **There is one token, and no user accounts.** Everyone who has the token can run every function. For more than that, put a proxy with its own login in front.
- **It doesn't limit how often someone calls.** `--max-runs` caps runs at the same time, not per person or per minute.
- **A timeout can't stop a plain function.** It ends the wait. The function goes on until it returns.

## Behind a reverse proxy on a sub-path

When a proxy serves anyface under a sub-path such as `https://example.com/tools/`, pass the same path with `--root-path`, so every link, redirect and form action starts with it, and the API docs fetch their schema from the right place:

```bash
python app.py --web --api --root-path /tools
```

The proxy should strip the prefix before passing a request on, as Caddy's `handle_path /tools/*` and nginx's `proxy_pass http://127.0.0.1:8000/;` do. The web form also accepts requests that still carry it. In Git Bash on Windows, write `--root-path tools`, since Git Bash turns an argument like `/tools` into a Windows path.

## Reporting a vulnerability

The full policy, and how to report a vulnerability privately, are in [SECURITY.md](https://github.com/Tejo0507/anyface/blob/main/SECURITY.md).
