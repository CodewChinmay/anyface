import importlib.util
from pathlib import Path
from types import ModuleType

import pytest

from anyface import App, anyface

EXAMPLES = sorted((Path(__file__).parent.parent / "examples").glob("*.py"))
# Every example registers on the one shared anyface app, so each file loads only once.
LOADED: dict[Path, tuple[ModuleType, App]] = {}


def load_example(path: Path) -> tuple[ModuleType, App]:
    if path in LOADED:
        return LOADED[path]
    spec = importlib.util.spec_from_file_location(f"example_{path.stem}", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    registered_before = dict(anyface.specs)
    try:
        spec.loader.exec_module(module)
    except ModuleNotFoundError as error:
        anyface.specs = registered_before
        if error.name == "anyface":
            raise
        # An example that needs a package outside the dev dependencies, such as
        # qrcode or markdown, is skipped instead of failing the whole suite.
        pytest.importorskip(error.name or "")
    # Keep only the functions this example registered, so --help shows its own
    # commands and not the ones from examples loaded earlier.
    app = App()
    app.specs = {name: item for name, item in anyface.specs.items() if name not in registered_before}
    anyface.specs = registered_before
    LOADED[path] = (module, app)
    return module, app


def run_help(app: App, path: Path, argv: list[str], capsys) -> None:
    with pytest.raises(SystemExit) as exit_info:
        app.run([*argv, "--help"], prog=path.name)
    assert exit_info.value.code == 0
    assert "usage:" in capsys.readouterr().out


@pytest.mark.parametrize("path", EXAMPLES, ids=[path.name for path in EXAMPLES])
def test_every_example_answers_help(path, capsys):
    _, app = load_example(path)
    run_help(app, path, [], capsys)
    specs = list(app.specs.values())
    if len(specs) > 1:
        for spec in specs:
            run_help(app, path, [spec.cli_name], capsys)


def test_unit_converter_example_converts_kilometres_to_metres():
    module, _ = load_example(Path(__file__).parent.parent / "examples" / "unit_converter.py")
    assert module.convert_length(1, module.Length.kilometre, module.Length.metre) == "1 kilometre = 1000 metre"
