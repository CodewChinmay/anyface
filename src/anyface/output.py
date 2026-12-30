from __future__ import annotations

import base64
import collections.abc
import dataclasses
import datetime
import enum
import json
import math
from pathlib import Path
from typing import Any

from anyface.convert import duration_text
from anyface.errors import well_formed
from anyface.registry import CUSTOM_TYPES, format_custom

FILE_SIGNATURES = (
    (b"\x89PNG\r\n\x1a\n", ".png"),
    (b"\xff\xd8\xff", ".jpg"),
    (b"GIF87a", ".gif"),
    (b"GIF89a", ".gif"),
    (b"%PDF-", ".pdf"),
    (b"PK\x03\x04", ".zip"),
    (b"ID3", ".mp3"),
    (b"\xff\xe2", ".mp3"),
    (b"\xff\xe3", ".mp3"),
    (b"\xff\xf2", ".mp3"),
    (b"\xff\xf3", ".mp3"),
    (b"\xff\xfa", ".mp3"),
    (b"\xff\xfb", ".mp3"),
    (b"OggS", ".ogg"),
    (b"fLaC", ".flac"),
)
PLAIN_TYPES = (int, bool, type(None))
LISTED_TYPES = (
    collections.abc.Sequence,
    collections.abc.Set,
    collections.abc.Iterator,
    collections.abc.ValuesView,
)


def to_jsonable(value: Any, parents: frozenset[int] = frozenset()) -> Any:
    if type(value) in PLAIN_TYPES:
        return value
    if type(value) is str:
        return well_formed(value)
    if isinstance(value, enum.Enum):
        return value.name
    if CUSTOM_TYPES:
        known, formatted = format_custom(value)
        if known:
            return to_jsonable(formatted, parents)
    if isinstance(value, float):
        return float(value) if math.isfinite(value) else None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        return well_formed(value)
    if isinstance(value, Path):
        return well_formed(str(value))
    if isinstance(value, (bytes, bytearray, memoryview)):
        return base64.b64encode(value).decode("ascii")
    if isinstance(value, (datetime.date, datetime.time)):
        return value.isoformat() if value == value else None
    if isinstance(value, datetime.timedelta):
        return duration_text(value) if value == value else None

    if id(value) in parents:
        raise ValueError("the result contains itself, so it can't be written as JSON")
    parents = parents | {id(value)}
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {field.name: to_jsonable(getattr(value, field.name), parents) for field in dataclasses.fields(value)}
    if hasattr(value, "model_dump") and not isinstance(value, type):
        return to_jsonable(value.model_dump(), parents)
    if isinstance(value, collections.abc.Mapping):
        return {key_text(key): to_jsonable(item, parents) for key, item in value.items()}
    if isinstance(value, tuple) and hasattr(value, "_asdict"):
        return to_jsonable(value._asdict(), parents)
    if isinstance(value, LISTED_TYPES):
        return [to_jsonable(item, parents) for item in in_order(value)]
    known, plain = plain_data(value)
    return to_jsonable(plain, parents) if known else well_formed(str(value))


def guess_suffix(content: bytes) -> str:
    for signature, suffix in FILE_SIGNATURES:
        if content.startswith(signature):
            return suffix
    if len(content) >= 22 and content.startswith(b"PK\x05\x06"):
        return ".zip"
    if content[:4] == b"RIFF" and content[8:12] == b"WAVE":
        return ".wav"
    if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return ".webp"
    if content[4:8] == b"ftyp" and content[8:12].strip().lower() not in (b"heic", b"avif", b"m4a"):
        return ".mp4"
    return ".bin"


def in_order(value: Any) -> Any:
    if not isinstance(value, (set, frozenset)):
        return value
    try:
        return sorted(value)
    except TypeError:
        return sorted(value, key=str)


def key_text(key: Any) -> str:
    return well_formed(str(key if isinstance(key, (str, tuple)) or key is None else to_jsonable(key)))


def plain_data(value: Any) -> tuple[bool, Any]:
    if isinstance(value, type):
        return False, None
    rows = frame_rows(value)
    if rows is not None:
        return True, rows
    if hasattr(value, "dtype"):
        if hasattr(value, "to_dict") and type(getattr(value, "index", None)).__name__ != "RangeIndex":
            return True, value.to_dict()
        for method in ("tolist", "to_list"):
            if callable(getattr(value, method, None)):
                return True, getattr(value, method)()
    if type(value).__name__ == "NAType":
        return True, None
    return False, None


def frame_rows(value: Any) -> list[Any] | None:
    if isinstance(value, (list, tuple, dict, type)) or hasattr(value, "dtype"):
        return None
    try:
        if callable(getattr(value, "to_dicts", None)):
            return list(value.to_dicts())
        if callable(getattr(value, "to_dict", None)):
            rows = value.to_dict(orient="records")
            return rows if isinstance(rows, list) else None
    except (TypeError, ValueError):
        return None
    return None


def to_line(value: Any) -> str:
    if isinstance(value, str):
        return value
    return to_json(value)


def to_json(value: Any, compact: bool = False) -> str:
    separators = (",", ":") if compact else None
    return json.dumps(to_jsonable(value), ensure_ascii=False, allow_nan=False, separators=separators)


def to_text(value: Any) -> str | None:
    if value is None or type(value) is str:
        return value
    if isinstance(value, float):
        return str(value)
    data = to_jsonable(value)
    if isinstance(data, (dict, list)):
        return json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False)
    return str(data)
