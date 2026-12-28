# How it works

anyface reads a function once and builds every interface from the same description. No interface parses values, runs functions or writes schemas on its own.

```text
function ── build_spec() ──> FunctionSpec ── Param tree
                                  │
              ┌───────────┬───────┴───┬───────────┐
             CLI       web form    REST API      MCP        read and show
              └───────────┴─────┬─────┴───────────┘
                                │
                          Run and Runner                    run, time out, cancel
                                │
                           output.py                        results to JSON or text
```

## The parts

| Part | Files | Job |
| --- | --- | --- |
| Reading functions | `spec.py`, `params.py`, `docstrings.py` | Turn a signature, its type hints and its help text into a `FunctionSpec` with a tree of `Param` objects |
| Values | `convert.py`, `limits.py`, `registry.py`, `inputs.py`, `errors.py` | Convert single values, check limits, hold registered types and describe inputs |
| Schemas | `schema.py` | Write JSON Schema from the tree, and check JSON arguments against it |
| Running | `execution.py`, `progress.py` | Run one call in its own thread, with a timeout, cancellation, progress and cleanup |
| Results | `output.py` | Turn any result into plain JSON or text |
| Command line | `cli.py`, `commands.py`, `completion.py` | Parse words, suggest commands and complete them |
| Web form | `web.py`, `forms.py`, `results.py`, `uploads.py`, `templates/` | The form, its results, and the streaming upload parser |
| REST API | `rest.py` | Endpoints and OpenAPI on top of FastAPI |
| MCP | `mcp_server.py` | Tools for MCP SDK 1.x and 2.x |
| Both servers | `combined.py`, `server.py`, `network.py`, `options.py`, `security.py` | Shared ports, options, host and origin checks |
| Starting | `app.py`, `launcher.py`, `reload.py`, `browser.py` | The decorator, the `anyface` command and `--reload` |

## Rules the design keeps

**The core has no dependencies.** The command line and the web form use the standard library. FastAPI and the MCP SDK are imported only by the module that needs them, and only when that interface starts.

**One tree decides what a value means.** `Param.read()` checks JSON, `Param.parse()` reads text, and `json_schema()` describes the same rules. `tests/test_conformance.py` sends the same input through all four interfaces and fails if any outcome differs.

**The source of a value matters.** Only the command line may open a file that a value names for a `bytes` parameter. Text from a form or a request never does.

**A run always ends for the caller.** Every call goes through a `Runner`, which limits how many runs are active, and a `Run`, which reports exactly one outcome: done, failed, cancelled or timed out. Python can't stop a plain function from outside, so a timed-out function keeps its slot and its uploaded files until it returns.

**A function is never exposed by accident.** Only decorated functions, or the ones named on the `anyface` command line, are served. `interfaces=` narrows that further for one function.

## Limits of the design

- Functions run in the server's own process with its full rights. anyface is not a sandbox.
- Runs share one process, so a function that holds the interpreter lock slows the others down. Start several processes behind a proxy for heavy work.
- The web form keeps its results in memory and a temporary folder. They are gone after a restart.
- MCP runs on its own, over stdio or HTTP, and not on the same port as the web form and REST API.

## Adding an interface

A new interface reads `FunctionSpec`, turns its input into JSON-like values for `read_arguments()`, starts a `Run`, and shows the outcome. `mcp_server.py` is the shortest example to copy. Add the interface to `tests/test_conformance.py`, so it can't drift from the others.
