# REST API

```bash
pip install "anyface-py[api]"
python app.py --api
```

Each function becomes `POST /<function>` with a JSON body, and interactive docs are at `/docs`. The OpenAPI document comes from the type hints and help text, so it shows every parameter with its type, limits, default and description, and the shape of the result when the function has a return type hint.

```bash
curl -X POST http://127.0.0.1:8000/resize \
     -H "Content-Type: application/json" \
     -d '{"image": "photo.jpg", "width": 400}'
# {"result": "photo-400px.jpg"}
```

- `bytes` results are sent as base64. `Path`, dates, durations, `Decimal`, `UUID` and `Enum` values travel as strings.
- A model parameter takes a nested object, such as `{"size": {"width": 800}}`.
- A field the function doesn't have is refused, so a typing mistake can't be ignored silently.
- With `--web --api`, the API lives under `/api`, with its docs at `/api/docs`.

## Uploading files

A function with a `Path` or `bytes` parameter also takes `multipart/form-data`, and `/docs` shows a file picker for it:

```bash
curl -X POST http://127.0.0.1:8000/resize -F image=@photo.jpg -F width=400
```

The file is written to a private temporary folder while it arrives, the function gets its path, and it is deleted when the call ends. Copy the file inside your function if you need it later. A `list[Path]` takes the same field several times.

On `127.0.0.1` a JSON request can also name a file that is already on the machine. On any other address that is refused, because it would let callers read files of their choice. Turn it on with `--allow-server-paths` if you mean it.

## Getting a file back

Send `Accept: application/octet-stream` to receive a returned `Path` or `bytes` as the file itself instead of a path or base64 text:

```bash
curl -X POST http://127.0.0.1:8000/qr_code -H "Accept: application/octet-stream" \
     -H "Content-Type: application/json" -d '{"text": "hello"}' --output code.png
```

## Status codes

| Status | Meaning |
| --- | --- |
| 200 | The result, as `{"result": ...}` |
| 400 | The request is malformed, or addressed to another host |
| 401 | The token is missing or wrong |
| 403 | Another website sent the request |
| 413 | The request is larger than `--max-upload-mb` |
| 415 | The body is neither JSON nor a multipart form |
| 422 | An argument is missing or invalid. `detail` lists each problem with its place |
| 500 | The function raised an error |
| 503 | `--max-runs` runs are already in progress |
| 504 | The function took longer than `--timeout` |

On `127.0.0.1`, a 500 answer names the error. On any other address it only says that the function raised an error, and the details are printed in the server's terminal.

## Streaming

A generator function streams newline-delimited JSON (`application/x-ndjson`), one `{"result": ...}` object per item, sent as each item is produced. If the function raises halfway through, the stream ends with an `{"error": ...}` line. When the client stops reading, the generator is stopped too.

## Calling it from a browser app

A browser app on another origin, such as a React app on `localhost:5173`, can call the API when you name its origin:

```bash
python app.py --api --cors-origin http://localhost:5173 --cors-origin https://myapp.example
```

Only the named origins get CORS headers, and a `POST` from any other website is refused before the function runs. `Authorization` and `Content-Type` are allowed, so `--token-env` keeps working from the browser. A wildcard `*` is accepted only when no token is set.

## Tokens

With `--token-env`, every call needs `Authorization: Bearer <token>`. The **Authorize** button in `/docs` fills it in for you. See [Security](security.md).

## Health check

`GET /health` returns `{"status": "ok"}`, with or without a token, and never calls one of your functions.
