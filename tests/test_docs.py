"""The examples of the documentation pages and of the docstrings of the extension module give the shown
results"""

import ast
import contextlib
import doctest
import io
import re
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from ensyntax import _ensyntax

DOCS = Path(__file__).parents[1] / "docs"
PAGES = sorted(DOCS.rglob("*.md"))
EXAMPLES = re.compile(
    r'=== "Code"\n\n    ``` python\n(.*?)    ```\n\n=== "Result"\n\n    ```\n(.*?)    ```', re.S
)
# A command that takes its input from echo or printf, and what it writes
COMMANDS = re.compile(
    r"``` bash\n((?:echo|printf) [^\n]*\| ensyntax[^\n]*)\n```\n\n```\n(.*?)```", re.S
)


def run(code: str, namespace: dict) -> str:
    """What an example prints: the value of an expression as the interactive interpreter shows it"""
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        for node in ast.parse(code).body:
            if isinstance(node, ast.Expr):
                value = eval(compile(ast.Expression(node.value), "<example>", "eval"), namespace)
                if value is not None:
                    print(repr(value))
            else:
                exec(compile(ast.Module([node], []), "<example>", "exec"), namespace)
    return output.getvalue()


@pytest.mark.parametrize("page", PAGES, ids=[str(page.relative_to(DOCS)) for page in PAGES])
def test_examples(page):
    namespace: dict = {}
    for code, result in EXAMPLES.findall(page.read_text(encoding="utf-8")):
        code, result = textwrap.dedent(code), textwrap.dedent(result)
        # Long results are wrapped on the page
        assert re.sub(r"\s+", "", run(code, namespace)) == re.sub(r"\s+", "", result), code


def test_pages_have_examples():
    assert any(EXAMPLES.search(page.read_text(encoding="utf-8")) for page in PAGES)


@pytest.mark.skipif(sys.platform == "win32", reason="the examples are for a POSIX shell")
def test_command_examples():
    examples = COMMANDS.findall((DOCS / "cli.md").read_text(encoding="utf-8"))
    assert examples
    for command, result in examples:
        script = command.replace("| ensyntax", f"| '{sys.executable}' -m ensyntax")
        done = subprocess.run(
            [shutil.which("bash") or "sh", "-c", script], capture_output=True, encoding="utf-8"
        )
        # An example of an error shows the message
        assert (done.stderr or done.stdout).strip() == result.strip(), command


def test_readme_example():
    # The output of the example is in its last comments
    readme = (DOCS.parent / "README.md").read_text(encoding="utf-8")
    (example,) = re.findall(r"```python\n(.*?)```", readme, re.S)
    code, _, result = example.partition("\n# ")
    assert run(code, {}) == "".join(f"{line}\n" for line in result.rstrip().split("\n# "))


def docstrings():
    cls = _ensyntax.Parser
    yield pytest.param(cls.__doc__, id="Parser")
    for name, value in vars(cls).items():
        if not name.startswith("_") and value.__doc__:
            yield pytest.param(value.__doc__, id=f"Parser.{name}")


@pytest.mark.parametrize("text", list(docstrings()))
def test_docstring_examples(text):
    # The examples of the methods use the parser of the class
    test = doctest.DocTestParser().get_doctest(
        text, {"Parser": _ensyntax.Parser}, "Parser", None, 0
    )
    runner = doctest.DocTestRunner(optionflags=doctest.NORMALIZE_WHITESPACE)
    output = io.StringIO()
    runner.run(test, out=output.write)
    assert runner.summarize(verbose=False).failed == 0, output.getvalue()
