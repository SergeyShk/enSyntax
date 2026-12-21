from pathlib import Path

from anyseg import read_conllu
from enmorph import Analyzer

ROOT = Path(__file__).parents[1]


def test_enmorph_tags_match_training():
    # The model is trained on the tags of the enMorph version of its sources: the installed enMorph
    # must give the same. The file has heads, so enMorph keeps its words and tags them by their tokens
    (document,) = read_conllu((ROOT / "data" / "check.conllu").read_text(encoding="utf-8"))
    upos, feats, lemmas = (document.column(name) for name in ("upos", "feats", "lemma"))
    tagged = Analyzer().annotate(document)
    columns = [tagged.column(name) for name in ("upos", "feats", "lemma")]
    total = len(upos)
    assert total > 4000
    for name, before, after in zip(
        ("parts of speech", "features", "lemmas"), (upos, feats, lemmas), columns, strict=True
    ):
        differ = sum(a != b for a, b in zip(before, after, strict=True))
        assert differ <= total * 0.005, f"{name} differ in {differ} of {total} words"
