from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Input:
    label: str = ""
    placeholder: str = ""
    multiline: bool = False
    secret: bool = False


PLAIN = Input()


def read_input(metadata: Iterable[Any]) -> Input:
    found = [item for item in metadata if isinstance(item, Input)]
    return found[-1] if found else PLAIN
