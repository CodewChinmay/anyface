# Benchmarks

`run.py` measures the parts of anyface that users wait for: starting up, answering a request and receiving an upload. It needs the `api` extra and no other setup.

```bash
python benchmarks/run.py
python benchmarks/run.py --json
```

Each number is the median of repeated runs on one machine, so compare two versions on the same machine and ignore differences of a few percent. To measure an older version, put its source first on the path:

```bash
git archive v0.4.0 src | tar -x -C /tmp/anyface-0.4.0
PYTHONPATH=/tmp/anyface-0.4.0/src python benchmarks/run.py
```

## Results

Measured on Windows 11 with Python 3.14.0 on 27 December 2026.

| Measurement | 0.4.0 | 1.0.0 |
| --- | ---: | ---: |
| `import anyface`, on top of starting Python | 256 ms | 81 ms |
| Run a function from the shell, on top of starting Python | 276 ms | 127 ms |
| Upload 50 MB to the web form | 49 MB/s | 625 MB/s |
| Peak memory for that upload | 565 MB | 0.6 MB |
| One REST request | 1.7 ms | 1.6 ms |
| One web form request | 1.3 ms | 2.0 ms |
| Register 100 functions | 7 ms | 24 ms |

Two things got slower. A web form request now runs in its own thread with a timeout and its own upload folder, which costs under a millisecond. Registering a function reads its return type and builds the full parameter tree, which costs about 0.2 ms per function.
