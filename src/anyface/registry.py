from __future__ import annotations

import inspect
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

HTML_INPUTS = {"text", "email", "url", "tel", "color", "password", "search", "textarea"}


@dataclass(frozen=True)
class CustomType:
    parse: Callable[[Any], Any]
    format: Callable[[Any], Any] = str
    schema: Mapping[str, Any] = field(default_factory=lambda: {"type": "string"})
    html_input: str = "text"

    @property
    def takes_text(self) -> bool:
        return self.schema.get("type") == "string"


CUSTOM_TYPES: dict[type, CustomType] = {}


def register_type(
    python_type: type,
    *,
    parse: Callable[[Any], Any],
    format: Callable[[Any], Any] = str,
    schema: Mapping[str, Any] | None = None,
    html_input: str = "text",
) -> None:
    from anyface.params import SCALAR_KINDS

    if not inspect.isclass(python_type):
        raise TypeError(f"register_type() needs a class, not {python_type!r}.")
    if python_type in SCALAR_KINDS or python_type in (list, tuple, set, frozenset, dict, object):
        raise ValueError(f"{python_type.__name__} is built in, so it can't be registered again.")
    if html_input not in HTML_INPUTS:
        raise ValueError(f"html_input must be one of {', '.join(sorted(HTML_INPUTS))}, not {html_input!r}.")
    CUSTOM_TYPES[python_type] = CustomType(parse, format, dict(schema or {"type": "string"}), html_input)


def custom_type(annotation: Any) -> CustomType | None:
    if not inspect.isclass(annotation):
        return None
    return CUSTOM_TYPES.get(annotation) or pydantic_type(annotation)


def format_custom(value: Any) -> tuple[bool, Any]:
    for base in type(value).__mro__[:-1]:
        if base in CUSTOM_TYPES:
            return True, CUSTOM_TYPES[base].format(value)
    return False, None


def pydantic_type(annotation: type) -> CustomType | None:
    if "pydantic" not in sys.modules or not hasattr(annotation, "__get_pydantic_core_schema__"):
        return None
    if hasattr(annotation, "model_fields"):
        return None
    from pydantic import TypeAdapter
    from pydantic.errors import PydanticUserError

    try:
        adapter: Any = TypeAdapter(annotation)
        schema = adapter.json_schema()
    except (PydanticUserError, ImportError):
        return None
    if "$ref" in schema or "$defs" in schema:
        return None
    html = {"email": "email", "uri": "url", "password": "password"}.get(schema.get("format", ""), "text")
    return CustomType(adapter.validate_python, str, schema, html)


def pydantic_check(base: Any, metadata: list[Any]) -> Callable[[Any], Any] | None:
    if "pydantic" not in sys.modules:
        return None
    if not any(hasattr(item, "__get_pydantic_core_schema__") for item in metadata):
        return None
    from typing import Annotated

    from pydantic import TypeAdapter

    adapter: Any = TypeAdapter(Annotated[(base, *metadata)])
    validate: Callable[[Any], Any] = adapter.validate_python
    return validate
