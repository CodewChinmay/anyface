from __future__ import annotations

import os
import re
import shlex
import stat
import sys
from collections.abc import Iterator, Sequence

PLAIN_WORD = re.compile(r"[\w./:\\=+][\w./:\\=+-]*|-[\w-]*", re.ASCII)
CURLY_QUOTES = re.compile("[\u2018-\u201e]")
LAUNCHERS = {"py.exe", "uv.exe", "uvx.exe"}


def uses_powershell() -> bool:
    return sys.platform == "win32" and "MSYSTEM" not in os.environ


def shell_line(words: Sequence[str], powershell: bool) -> str | None:
    if not powershell:
        return shlex.join(words)
    quoted: list[str] = []
    for index, word in enumerate(words):
        text = powershell_word(word)
        if text is None:
            rest = words[index:]
            if any(character in word for word in rest for character in "|%\r\n"):
                return None
            return " ".join([*quoted, "--%", *map(raw_word, rest)])
        quoted.append(text)
    return " ".join(quoted)


def powershell_word(word: str) -> str | None:
    if PLAIN_WORD.fullmatch(word):
        return word
    if not word or '"' in word or word.endswith("\\") or CURLY_QUOTES.search(word):
        return None
    if "$" in word or "`" in word:
        return "'" + word.replace("'", "''") + "'"
    return f'"{word}"'


def raw_word(word: str) -> str:
    escaped = re.sub(r'(\\*)"', r'\1\1\\"', word)
    return '"' + re.sub(r"(\\+)$", r"\1\1", escaped) + '"'


def powershell_rewrites_output() -> bool:
    if not uses_powershell() or not stat.S_ISFIFO(os.fstat(sys.stdout.fileno()).st_mode):
        return False
    parents = parent_programs()
    program = next(parents, "")
    if program.startswith("python"):
        program = next(parents, "")
    if program in LAUNCHERS or program == os.path.basename(sys.argv[0]).lower().removesuffix(".exe") + ".exe":
        program = next(parents, "")
    return program == "powershell.exe"


def parent_programs() -> Iterator[str]:
    programs = running_programs()
    process = os.getpid()
    for _ in range(4):
        process = programs.get(process, (0, ""))[0]
        if process not in programs:
            return
        yield programs[process][1].lower()


def running_programs() -> dict[int, tuple[int, str]]:
    found: dict[int, tuple[int, str]] = {}
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class Entry(ctypes.Structure):
            _fields_ = [
                ("size", wintypes.DWORD),
                ("usage", wintypes.DWORD),
                ("process", wintypes.DWORD),
                ("heap", ctypes.c_size_t),
                ("module", wintypes.DWORD),
                ("threads", wintypes.DWORD),
                ("parent", wintypes.DWORD),
                ("priority", wintypes.LONG),
                ("flags", wintypes.DWORD),
                ("name", wintypes.WCHAR * 260),
            ]

        kernel = ctypes.WinDLL("kernel32")
        kernel.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        for step in (kernel.Process32FirstW, kernel.Process32NextW):
            step.argtypes = [wintypes.HANDLE, ctypes.POINTER(Entry)]
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        snapshot = kernel.CreateToolhelp32Snapshot(2, 0)
        entry = Entry()
        entry.size = ctypes.sizeof(Entry)
        more = kernel.Process32FirstW(snapshot, ctypes.byref(entry))
        while more:
            found[entry.process] = (entry.parent, entry.name)
            more = kernel.Process32NextW(snapshot, ctypes.byref(entry))
        kernel.CloseHandle(snapshot)
    return found
