# Upgrading to 1.0

Most programs work unchanged: `@anyface`, `anyface.run()`, `App`, `serve()`, `Progress`, `build_spec()` and every command-line flag from 0.5 are still there. This page lists what behaves differently, and what to do about it.

## Command line

**A second required list is an option now.** In `def pair(names: list[str], scores: list[int])`, only `names` stays positional, because there was no way to tell where one list ended. Write `pair alice bob --scores 1 2`.

**`bytes` parameters read a file.** The argument is the path of the file to read.

## Values

**Numbers are no longer cut short.** `1.9` for an `int` was turned into `1`, and is now refused. `true` for a number is refused too.

**Unknown fields are refused.** The REST API and MCP ignored a field that the function doesn't have. They now answer with an error that names it, so a typing mistake is noticed.

**`NaN` and infinity become `null`** in JSON results. They were written as `NaN`, which isn't valid JSON.

**NumPy arrays and data frames are written as JSON** instead of as their printed form.

## REST API

**A cross-site `POST` is refused with 403** unless its origin is named with `--cors-origin`. Programs such as `curl` send no origin and aren't affected. 0.5 already does this.

**A body that isn't JSON gets status 415.** It was 422.

**On a public address, `Path` parameters take uploads only.** With `--host 0.0.0.0`, a JSON request could name any file on the server. Send the file as `multipart/form-data`, or pass `--allow-server-paths` to keep the old behaviour. Nothing changes on `127.0.0.1`.

**Validation errors have a stable shape:** `{"type": ..., "loc": ["body", "size", "width"], "msg": ...}`. The messages are anyface's own and no longer Pydantic's.

## MCP

**Results are structured.** A tool with a return type hint publishes an output schema and returns `{"result": ...}` as structured content, next to the text.

**A list is one text.** A tool that returns a list, a tuple or a generator's items sends them as one JSON text. 0.5 sent every item as a text of its own.

**A result has to match its hint.** A function hinted `-> int` that returns text is now a tool error. Fix the hint, or remove it.

**`--mcp --http` on a public address is stricter.** A client can't name files on the server for a `Path` parameter, unless you pass `--allow-server-paths`, and a function's error is printed in the server's terminal instead of being sent. Nothing changes on `127.0.0.1` or over stdio.

**The minimum SDK version is 1.22.** Older versions don't work with current releases of Pydantic. Uvicorn's minimum is 0.31.1.

## Web form

**Uploads and downloads go away with their run.** The server keeps the last 100 runs. It used to keep every file until it stopped.

## Python code

**`str(ConversionError)` is unchanged, but the wording is.** Errors now also have `.message` and `.path`.

**Internal functions moved.** `anyface.web.serve_web()`, `anyface.rest.serve_api()` and similar functions take a `ServerOptions` object. They were never documented. Use `app.run()` and `app.serve()`, whose arguments only gained new options.

**More functions are accepted.** Nested models, unions, positional-only parameters, `*args` and fixed-length tuples used to raise `UnsupportedTypeError`. A script served with `anyface tools.py` may therefore expose functions that were skipped before. Name the ones you want, as in `anyface tools.py:resize,crop`, or start a name with an underscore to keep it out.
