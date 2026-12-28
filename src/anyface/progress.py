from __future__ import annotations

from collections.abc import Callable

Reporter = Callable[[float, "float | None", str], None]


class RunCancelled(BaseException):
    pass


class Progress:
    def __init__(self, reporter: Reporter | None = None, stopped: Callable[[], bool] | None = None) -> None:
        self.reporter = reporter
        self.stopped = stopped

    @property
    def cancelled(self) -> bool:
        return self.stopped is not None and self.stopped()

    def __call__(self, done: float, total: float | None = None, message: str = "") -> None:
        if self.cancelled:
            raise RunCancelled("this run was stopped")
        if self.reporter is not None:
            self.reporter(done, total, message)


def progress_text(done: float, total: float | None, message: str = "") -> str:
    count = f"{done:g}/{total:g} ({max(0.0, min(done / total, 1)):.0%})" if total else f"{done:g}"
    return f"{count} {message}".strip()
