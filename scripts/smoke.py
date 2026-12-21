"""
Check of the installed package before publishing: parsing of text, the tags of enMorph and the
ensyntax command

Run as `python scripts/smoke.py [version]`; from the `scripts` directory the package is the installed
one, not the sources of the repository.
"""

import shutil
import subprocess
import sys
import sysconfig
import unicodedata
from pathlib import Path

import anyseg
import enmorph

import ensyntax

assert "site-packages" in ensyntax.__file__, ensyntax.__file__
# In Python without the GIL importing the module must not enable the GIL again
if sysconfig.get_config_var("Py_GIL_DISABLED"):
    assert not sys._is_gil_enabled()
if len(sys.argv) > 1:
    assert ensyntax.__version__ == sys.argv[1], (ensyntax.__version__, sys.argv[1])
# The model of the package and the way from text through the installed anyseg and enmorph
document = ensyntax.Parser().parse_text("Cats don't bark.")
parse = [(word.form, word.head, word.deprel) for word in document.words]
assert parse == [
    ("Cats", 4, "nsubj"),
    ("do", 4, "aux"),
    ("n't", 4, "advmod"),
    ("bark", 0, "root"),
    (".", 4, "punct"),
], parse
if sysconfig.get_config_var("Py_GIL_DISABLED"):
    assert not sys._is_gil_enabled()
# The tags of the installed enMorph are those the model is trained on: data/check.conllu has the
# training tags. The package takes any enMorph 0.1.x, and the tests of the repository see only the
# one pinned in uv.lock
check = Path(__file__).parents[1] / "data" / "check.conllu"
(document,) = anyseg.read_conllu(check.read_text(encoding="utf-8"))
names = ("upos", "feats", "lemma")
trained = [document.column(name) for name in names]
tagged = enmorph.Analyzer().annotate(document)


def key(value: str | None) -> str:
    """A value as the model reads it: the case and the Unicode form of a lemma do not matter"""
    return unicodedata.normalize("NFC", value or "_").lower()


for name, before in zip(names, trained, strict=True):
    after = tagged.column(name)
    differ = sum(key(a) != key(b) for a, b in zip(before, after, strict=True))
    assert len(before) > 4000 and differ <= len(before) * 0.005, (
        enmorph.__version__,
        name,
        len(before),
        differ,
    )
# The command: as a module and as the console script next to the interpreter
result = subprocess.run(
    [sys.executable, "-m", "ensyntax"],
    input="It's a café.\n",
    capture_output=True,
    encoding="utf-8",
    check=True,
)
assert "1-2\tIt's\t" in result.stdout and "\tcafé\tcafé\tNOUN\t" in result.stdout, result
assert "\t0\troot\t" in result.stdout, result
script = shutil.which("ensyntax", path=str(Path(sys.executable).parent))
assert script is not None, Path(sys.executable).parent
result = subprocess.run([script, "-V"], capture_output=True, encoding="utf-8", check=True)
assert result.stdout.startswith(f"ensyntax {ensyntax.__version__} ("), result
print(f"ensyntax {ensyntax.__version__}")
