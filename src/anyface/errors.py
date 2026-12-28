from __future__ import annotations

PathPart = str | int


def well_formed(text: str) -> str:
    return text if text.isascii() else text.encode("utf-8", "replace").decode("utf-8")


class Key(str):
    __slots__ = ()


class UnsupportedTypeError(TypeError):
    pass


class ConversionError(ValueError):
    def __init__(self, message: str, path: tuple[PathPart, ...] = ()) -> None:
        self.message = message
        self.path = path
        super().__init__(f"{path_text(path)}: {message}" if path else message)


def path_text(path: tuple[PathPart, ...]) -> str:
    shown = path[:-1] if len(path) > 1 and isinstance(path[-1], int) else path
    text = ""
    for part in shown:
        if isinstance(part, (int, Key)):
            text += f"[{part}]"
        else:
            text += f".{part}" if text else part
    return text
