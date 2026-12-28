import asyncio
import sys
import threading
import time

import pytest

from anyface import Progress, build_spec
from anyface.execution import Run, Runner, TooManyRuns, public_error


def finished(run: Run, seconds: float = 5) -> Run:
    assert run.finished.wait(seconds)
    return run


def test_a_run_reports_its_result_error_and_exit():
    def divide(by: int) -> float:
        if by == 9:
            sys.exit(3)
        return 1 / by

    spec, runner = build_spec(divide), Runner()
    assert finished(runner.start(Run(spec, {"by": 2}))).result == 0.5
    failed = finished(runner.start(Run(spec, {"by": 0})))
    assert (failed.state, failed.error) == ("failed", "ZeroDivisionError: division by zero")
    assert public_error(failed, show_errors=False) == "The function raised an error."
    assert "sys.exit(3)" in finished(runner.start(Run(spec, {"by": 9}))).error


def test_a_timeout_ends_the_wait_and_cancels_async_work():
    cancelled = threading.Event()

    async def wait_forever():
        try:
            await asyncio.sleep(60)
        finally:
            cancelled.set()

    run = finished(Runner(timeout=0.1).start(Run(build_spec(wait_forever), {})))
    assert run.state == "timed out" and "0.1 seconds" in run.error
    assert cancelled.wait(5)


def test_a_function_can_set_its_own_timeout():
    def slow():
        time.sleep(0.6)

    run = Runner(timeout=60).start(Run(build_spec(slow, timeout=0.1), {}))
    assert finished(run, 0.5).state == "timed out"


def test_stopping_a_run_reaches_progress_and_generators():
    steps = []

    def crunch(progress: Progress):
        while True:
            progress(len(steps))
            steps.append(1)
            time.sleep(0.01)

    def count():
        try:
            while True:
                time.sleep(0.01)
                yield 1
        finally:
            closed.set()

    closed, cleaned = threading.Event(), threading.Event()
    run = Runner().start(Run(build_spec(crunch), {}, cleanup=cleaned.set))
    time.sleep(0.05)
    run.stop()
    assert run.state == "cancelled" and cleaned.wait(5)
    seen = len(steps)
    time.sleep(0.05)
    assert len(steps) == seen

    Runner().start(Run(build_spec(count), {})).stop()
    assert closed.wait(5)


def test_only_so_many_runs_at_once():
    release = threading.Event()
    spec, runner = build_spec(release.wait, name="wait"), Runner(max_runs=2)
    runs = [runner.start(Run(spec, {})) for _ in range(2)]
    with pytest.raises(TooManyRuns, match="2 runs are already in progress"):
        runner.start(Run(spec, {}))
    release.set()
    for run in runs:
        finished(run)
    for _ in range(100):
        try:
            assert finished(runner.start(Run(spec, {}))).state == "done"
            return
        except TooManyRuns:
            time.sleep(0.01)
    pytest.fail("the slots were never freed")


def test_a_timed_out_run_keeps_its_slot_until_the_function_ends():
    release, cleaned = threading.Event(), threading.Event()
    spec = build_spec(release.wait, name="wait")
    runner = Runner(timeout=0.05, max_runs=1)
    assert finished(runner.start(Run(spec, {}, cleanup=cleaned.set))).state == "timed out"
    with pytest.raises(TooManyRuns):
        runner.start(Run(spec, {}))
    assert not cleaned.is_set()
    release.set()
    assert cleaned.wait(5)


def test_async_functions_work_inside_a_running_loop():
    async def double(number: int) -> int:
        await asyncio.sleep(0)
        return number * 2

    async def main() -> int:
        return build_spec(double).call({"number": 4})

    assert asyncio.run(main()) == 8


def test_async_generators_run_in_one_loop_and_are_closed():
    loops = []

    async def count(to: int):
        try:
            for number in range(to):
                loops.append(asyncio.get_running_loop())
                yield number
        finally:
            loops.append("closed")

    spec = build_spec(count)
    assert list(spec.iterate({"to": 3})) == [0, 1, 2]
    assert loops[-1] == "closed" and len(set(map(id, loops[:-1]))) == 1
