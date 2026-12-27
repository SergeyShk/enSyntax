import copy
import os
import pickle
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import weakref
import zlib
from pathlib import Path

import pytest
from anyseg import Document, Segmenter, read_conllu
from enmorph import Analyzer

from ensyntax import Parser

ROOT = Path(__file__).parents[1]
MODEL = ROOT / "data" / "en-syntax.bin"
WORDS = ["The", "girl", "reads", "a", "book", "."]
UPOS = ["DET", "NOUN", "VERB", "DET", "NOUN", "PUNCT"]
# Features as enMorph gives them: with cut features the model parses worse
FEATS = [
    "Definite=Def|PronType=Art",
    "Number=Sing",
    "Mood=Ind|Number=Sing|Person=3|Tense=Pres|VerbForm=Fin",
    "Definite=Ind|PronType=Art",
    "Number=Sing",
    None,
]
LEMMAS = ["the", "girl", "read", "a", "book", "."]


@pytest.fixture(scope="module")
def parser():
    return Parser()


def is_tree(relations):
    heads = [relation[0] for relation in relations]
    if heads.count(0) != 1 or any(not 0 <= head <= len(heads) for head in heads):
        return False
    for start in range(1, len(heads) + 1):
        node, steps = start, 0
        while node and steps <= len(heads):
            node, steps = heads[node - 1], steps + 1
        if node:
            return False
    return True


def sentence_relations(document):
    heads, deprels = document.column("head"), document.column("deprel")
    return [
        [(heads[word.index], deprels[word.index]) for word in sentence.words]
        for sentence in document.sentences
    ]


def test_parse(parser):
    relations = parser.parse(WORDS, UPOS, FEATS)
    assert relations == [
        (2, "det"),
        (3, "nsubj"),
        (0, "root"),
        (5, "det"),
        (3, "obj"),
        (3, "punct"),
    ]
    assert all(deprel in parser.relations for _, deprel in relations)
    assert len(parser.relations) == len(set(parser.relations)) == 51


def test_parse_empty_and_unknown_feats(parser):
    assert parser.parse([], [], []) == []
    relations = parser.parse(["Café", "", "zzz"], ["NOUN", "X", "X"], ["Bar=Baz", "", "_"])
    assert is_tree(relations)


def test_parse_feats_mapping(parser):
    expected = parser.parse(WORDS, UPOS, FEATS)
    # The same features as a mapping with the keys in reverse order: the notation is ordered
    feats = [
        dict(reversed([pair.split("=") for pair in text.split("|")])) if text else {}
        for text in FEATS
    ]
    assert list(feats[0]) == ["PronType", "Definite"]
    assert parser.parse(WORDS, UPOS, feats) == expected
    with pytest.raises(TypeError, match="the features of word 0 and their values must be strings"):
        parser.parse(["girl"], ["NOUN"], [{"Number": 1}])
    with pytest.raises(TypeError, match="item 0 must be a string, a mapping or None, not int"):
        parser.parse(["girl"], ["NOUN"], [5])


def test_parse_enmorph_analyses(parser):
    # Ready words: the lemmas and the tags of enMorph in context, the features as a mapping
    words = ["The", "cat", "sleeps", "on", "the", "sofa", "."]
    best = [analyses[0] for analyses in Analyzer().analyze_sentence(words)]
    relations = parser.parse(
        words, [a.pos for a in best], [a.feats for a in best], [a.lemma for a in best]
    )
    document = parser.parse_text("The cat sleeps on the sofa.")
    assert relations == list(zip(document.column("head"), document.column("deprel"), strict=True))


def test_parse_lemmas(parser):
    with_lemmas = parser.parse(WORDS, UPOS, FEATS, LEMMAS, probs=True)
    without = parser.parse(WORDS, UPOS, FEATS, probs=True)
    # The lemma reaches the model: the probabilities differ
    assert with_lemmas != without
    assert parser.parse(WORDS, UPOS, FEATS, lemmas=LEMMAS, probs=True) == with_lemmas
    assert parser.parse(WORDS, UPOS, FEATS, (x for x in LEMMAS), probs=True) == with_lemmas
    # None is no lemma, as a lemma unknown to the model
    assert parser.parse(WORDS, UPOS, FEATS, None, probs=True) == without
    assert parser.parse(WORDS, UPOS, FEATS, [None] * 6, probs=True) == without
    assert parser.parse(WORDS, UPOS, FEATS, ["zzzz"] * 6, probs=True) == without
    # The lemma is read as a form: case and invisible characters do not matter
    marked = ["THE", "gi\u00adrl", "read", "a", "book", "."]
    assert parser.parse(WORDS, UPOS, FEATS, marked, probs=True) == with_lemmas
    mixed = parser.parse(WORDS, UPOS, FEATS, ["the", None, "read", None, "book", "."], probs=True)
    assert mixed not in (with_lemmas, without)
    assert parser.parse([], [], [], []) == []


def test_root_relation_only_at_root(parser):
    for text in ["!!! ??? ... --- *** +++", "The girl reads a book."]:
        document = parser.parse_text(text)
        heads, deprels = document.column("head"), document.column("deprel")
        assert all(
            (head == 0) == (deprel == "root") for head, deprel in zip(heads, deprels, strict=True)
        )


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("John's mother's house is old.", [1, 3]),
        ("My sister's friend's car broke down.", [2, 4]),
        ("I met my boss's brother's wife's lawyer.", [4, 6, 8]),
        ("We talked about the owner's mother's doctor's house yesterday.", [5, 7, 9]),
        ("I saw Ms. Lee's friend's dog's house yesterday.", [4, 6, 8]),
        ("The dog's bone and the cat's toy are here.", [2, 7]),
    ],
)
def test_possessive_chain(parser, text, expected):
    document, probs = parser.parse_text(text, probs=True)
    markers = [word for word in document.words if word.form == "'s"]
    assert [word.head for word in markers] == expected
    assert {word.deprel for word in markers} == {"case"}
    assert all(0 < probs[word.index][0] <= 1 for word in markers)
    assert is_tree(sentence_relations(document)[0])


def test_long_sentence(parser):
    # A sentence longer than 160 words: the head is looked for in a window, the time grows linearly
    words = ["the", "girl", "reads", "a", "book", "and", "the", "boy", "eats", "bread"] * 400
    upos = ["DET", "NOUN", "VERB", "DET", "NOUN", "CCONJ", "DET", "NOUN", "VERB", "NOUN"] * 400
    relations = parser.parse(words, upos, [None] * 4000)
    assert len(relations) == 4000
    assert is_tree(relations)


def test_parse_accepts_tuples_and_generators(parser):
    expected = parser.parse(WORDS, UPOS, FEATS)
    assert parser.parse(tuple(WORDS), (u for u in UPOS), FEATS) == expected


def test_parse_probs(parser):
    plain = parser.parse(WORDS, UPOS, FEATS)
    scored = parser.parse(WORDS, UPOS, FEATS, probs=True)
    assert [(head, deprel) for head, deprel, _, _ in scored] == plain
    for head, _, head_prob, deprel_prob in scored:
        assert isinstance(head_prob, float) and isinstance(deprel_prob, float)
        assert 0 < head_prob <= 1 and 0 < deprel_prob <= 1
        # The relation root of the root comes from a rule
        assert head != 0 or deprel_prob == 1
    assert parser.parse_many([(WORDS, UPOS, FEATS)] * 2, probs=True) == [scored, scored]
    assert parser.parse([], [], [], probs=True) == []
    # A doubtful head: "on the table" goes with "found" or "letter"
    _, probs = parser.parse_text("She found the lawyer's letter on the table.", probs=True)
    assert probs[8][0] < 0.95


def test_forms_read_as_enmorph(parser):
    # Invisible characters, apostrophes, hyphens and ligatures of Unicode, which enMorph reads away,
    # do not change the parse
    written = ["\ufeffThe", "gi\u00adrl", "reads", "a", "book\u200b", "."]
    assert parser.parse(written, UPOS, FEATS, probs=True) == parser.parse(
        WORDS, UPOS, FEATS, probs=True
    )
    upos = ["PRON", "AUX", "PART", "VERB", "DET", "NOUN", "PUNCT"]
    feats = ["PronType=Prs", "VerbForm=Fin", "Polarity=Neg", "VerbForm=Inf", None, None, None]
    words = ["They", "do", "n't", "find", "the", "co-op", "."]
    expected = parser.parse(words, upos, feats, probs=True)
    written = ["They", "do", "n\u2019t", "\ufb01nd", "the", "co\u2011op", "."]
    assert parser.parse(written, upos, feats, probs=True) == expected


def test_probs_type(parser):
    for value in (1, "yes"):
        name = type(value).__name__
        with pytest.raises(TypeError, match=f"probs must be a bool, not {name}"):
            parser.parse(WORDS, UPOS, FEATS, probs=value)
        with pytest.raises(TypeError, match="probs must be a bool"):
            parser.parse_many([(WORDS, UPOS, FEATS)], probs=value)
    assert parser.parse(WORDS, UPOS, FEATS, probs=False) == parser.parse(WORDS, UPOS, FEATS)
    document = parser.parse_text("The girl reads a book.")
    for value in (1, "yes"):
        with pytest.raises(TypeError, match="probs must be a bool"):
            parser.annotate(document, probs=value)
        with pytest.raises(TypeError, match="probs must be a bool"):
            parser.parse_text("The girl reads a book.", probs=value)


def test_parse_many_matches_parse(parser):
    sentences = [
        (WORDS, UPOS, FEATS),
        ([], [], []),
        (["Hello", "!"], ["INTJ", "PUNCT"], ["_", "_"], ["hello", "!"]),
        (["house"] * 40, ["NOUN"] * 40, ["Number=Sing"] * 40, None),
        (WORDS, UPOS, FEATS, LEMMAS),
    ]
    many = parser.parse_many(sentences, probs=True)
    assert many == [parser.parse(*sentence, probs=True) for sentence in sentences]
    assert many[0] != many[4]
    many = parser.parse_many(sentences)
    assert parser.parse_many([]) == []
    assert parser.parse_many(iter(sentences[:1])) == many[:1]


@pytest.mark.parametrize(
    ("args", "error", "message"),
    [
        (("The girl", ["NOUN"], ["_"]), TypeError, "not a string"),
        ((["girl"], ["NOUN", "VERB"], ["_"]), ValueError, "1 words, 2 parts of speech"),
        (([1], ["NOUN"], ["_"]), TypeError, "item 0 must be a string, not int"),
        ((["girl"], [None], ["_"]), TypeError, "must be a string, not NoneType"),
        ((5, [], []), TypeError, "expected a collection of strings, not int"),
        ((["girl"], ["noun"], ["_"]), ValueError, "unknown part of speech 'noun' of word 0"),
        (
            (["girl", "-"], ["NOUN", "PNCT"], ["_", "_"]),
            ValueError,
            "'PNCT' of word 1: expected one of the 17",
        ),
        ((["girl"], [""], ["_"]), ValueError, "unknown part of speech '' of word 0"),
        ((["girl"], ["NOUN"], ["_"], ["girl", "house"]), ValueError, "1 words, 2 lemmas"),
        ((["girl"], ["NOUN"], ["_"], "girl"), TypeError, "lemmas: .*not a string"),
        (
            (["girl"], ["NOUN"], ["_"], 5),
            TypeError,
            "lemmas: expected a collection of strings, not int",
        ),
        (
            (["girl"], ["NOUN"], ["_"], [5]),
            TypeError,
            "lemmas: item 0 must be a string or None, not int",
        ),
    ],
)
def test_parse_errors(parser, args, error, message):
    with pytest.raises(error, match=message):
        parser.parse(*args)


@pytest.mark.parametrize(
    ("sentences", "error", "message"),
    [
        (5, TypeError, "Expected a collection of sentences, not int"),
        (["abc"], TypeError, "Sentence 0 must be a triple or a quadruple, not str"),
        ([(WORDS, UPOS)], ValueError, "got 2 items"),
        ([(WORDS, UPOS, FEATS, LEMMAS, None)], ValueError, "got 5 items"),
        ([(WORDS, UPOS, FEATS, LEMMAS[:2])], ValueError, "of sentence 0 .*6 words, 2 lemmas"),
        ([(WORDS, UPOS, FEATS[:2])], ValueError, "Every word of sentence 0 .*2 features"),
        (
            [(WORDS, UPOS, FEATS), (["The", "girl"], ["DET", "noun"], ["_", "_"])],
            ValueError,
            "'noun' of word 1 of sentence 1:",
        ),
        (
            [(WORDS, UPOS, FEATS), (WORDS[:2], ["DET", None], FEATS[:2])],
            TypeError,
            "upos: item 1 of sentence 1 must be a string, not NoneType",
        ),
        (
            [(WORDS, UPOS, FEATS), (WORDS[:2], UPOS[:2], [None, 0.5])],
            TypeError,
            "feats: item 1 of sentence 1 must be a string, a mapping or None, not float",
        ),
        (
            [(WORDS[:1], UPOS[:1], [{"Number": 1}])],
            TypeError,
            "the features of word 0 of sentence 0 and their values",
        ),
        (
            [(WORDS[:2], UPOS[:2], FEATS[:2], ["the", 5])],
            TypeError,
            "lemmas: item 1 of sentence 0 must be a string or None, not int",
        ),
        ([("The", ["DET"], ["_"])], TypeError, "words of sentence 0: .* not a string"),
        ([(5, ["DET"], ["_"])], TypeError, "words of sentence 0: .* not int"),
    ],
)
def test_parse_many_errors(parser, sentences, error, message):
    with pytest.raises(error, match=message):
        parser.parse_many(sentences)


def test_annotate(parser):
    document = Analyzer().annotate(Segmenter("en").segment("The girl reads a book. Thank you!"))
    parser.annotate(document)
    relations = sentence_relations(document)
    assert all(is_tree(sentence) for sentence in relations)
    upos, feats = document.column("upos"), document.column("feats")
    lemmas = document.column("lemma")
    expected = parser.parse_many(
        (
            [word.form for word in sentence.words],
            [upos[word.index] for word in sentence.words],
            [feats[word.index] for word in sentence.words],
            [lemmas[word.index] for word in sentence.words],
        )
        for sentence in document.sentences
    )
    assert relations == expected
    # Parsing again replaces the columns with the same values
    parser.annotate(document)
    assert sentence_relations(document) == expected


def test_annotate_multiword_tokens(parser):
    document = Analyzer().annotate(Segmenter("en").segment("Don't go. It's the dog's bone."))
    parser.annotate(document)
    assert [token.text for token in document.multiword_tokens] == ["Don't", "It's", "dog's"]
    assert all(is_tree(sentence) for sentence in sentence_relations(document))
    lines = document.to_conllu().splitlines()
    assert "1-2\tDon't\t_\t_\t_\t_\t_\t_\t_\t_" in lines
    assert [line.split("\t")[1] for line in lines if re.match(r"\d+\t", line)][:3] == [
        "Do",
        "n't",
        "go",
    ]


def test_annotate_empty_document(parser):
    document = Segmenter("en").segment("")
    parser.annotate(document)
    assert document.column("head") == []


def test_annotate_needs_morphology(parser):
    document = Segmenter("en").segment("The girl reads a book.")
    with pytest.raises(ValueError, match=r"enmorph\.Analyzer\(\)\.annotate"):
        parser.annotate(document)


@pytest.mark.parametrize(
    ("document", "message"),
    [
        ("The girl reads.", "not a string: parse_text parses text"),
        (5, "Expected an anySeg document or an object with column, sentences and set_columns"),
    ],
)
def test_annotate_not_document(parser, document, message):
    with pytest.raises(TypeError, match=message):
        parser.annotate(document)


class Word:
    def __init__(self, index):
        self.index = index


class Sentence:
    def __init__(self, indices):
        self.words = [Word(i) for i in indices]


class FakeDocument:
    """A document by the protocol of anySeg: the columns and the sentences are given"""

    def __init__(self, sentences, upos=None, lemmas=None):
        self.forms = WORDS[:4]
        self.upos = upos or UPOS[:4]
        self.lemmas = lemmas or LEMMAS[:4]
        self.sentences = sentences
        self.columns = {}

    def column(self, name):
        columns = {"form": self.forms, "lemma": self.lemmas, "upos": self.upos, "feats": FEATS[:4]}
        return columns[name]

    def set_columns(self, **columns):
        self.columns = columns


def test_annotate_protocol(parser):
    document = FakeDocument([Sentence([0, 1]), Sentence([2, 3])])
    parser.annotate(document)
    assert set(document.columns) == {"head", "deprel"}
    assert len(document.columns["head"]) == 4


def test_annotate_word_underscore(parser):
    # CoNLL-U writes the lemma of the word `_` as no lemma: the parse is that of the text
    document = parser.parse_text("Who are _they_?")
    assert document.column("lemma")[2] == "_"
    (read,) = read_conllu(document.to_conllu())
    assert read.column("lemma")[2] is None
    assert parser.annotate(read, probs=True) == parser.annotate(document, probs=True)


def test_annotate_lemmas(parser):
    # The lemmas come from the column lemma; a word without a lemma (None, as in anySeg) - as in parse
    document = FakeDocument([Sentence([0, 1, 2, 3])])
    assert parser.annotate(document, probs=True) == [
        (head, deprel)
        for _, _, head, deprel in parser.parse(
            WORDS[:4], UPOS[:4], FEATS[:4], LEMMAS[:4], probs=True
        )
    ]
    document = FakeDocument([Sentence([0, 1, 2, 3])], lemmas=[None] * 4)
    assert parser.annotate(document, probs=True) == [
        (head, deprel)
        for _, _, head, deprel in parser.parse(WORDS[:4], UPOS[:4], FEATS[:4], probs=True)
    ]


@pytest.mark.parametrize(
    "sentences",
    [
        [Sentence([0, 1]), Sentence([3])],
        [Sentence([0, 1])],
        [Sentence([1, 2, 3])],
        [Sentence([0, 1, 2, 3]), Sentence([4])],
    ],
)
def test_annotate_unordered(parser, sentences):
    with pytest.raises(ValueError, match="do not follow each other"):
        parser.annotate(FakeDocument(sentences))


def test_annotate_bad_types(parser):
    document = FakeDocument([Sentence([0, 1, 2, 3])])
    document.sentences[0].words[0].index = "0"
    with pytest.raises(TypeError, match="The index of a word must be an integer, not str"):
        parser.annotate(document)
    document = FakeDocument([Sentence([0, 1, 2, 3])], upos=["DET", 5, "VERB", "DET"])
    with pytest.raises(TypeError, match="upos: item 1"):
        parser.annotate(document)
    document = FakeDocument(5)
    with pytest.raises(
        TypeError, match="The sentences of the document must be a collection, not int"
    ):
        parser.annotate(document)
    document = FakeDocument([Sentence([0, 1, 2, 3])], lemmas=["the", 5, "read", "a"])
    with pytest.raises(TypeError, match="lemma: item 1 must be a string or None, not int"):
        parser.annotate(document)


def test_annotate_bad_columns(parser):
    document = FakeDocument([Sentence([0, 1, 2, 3])], upos=["DET", "noun", "VERB", "DET"])
    with pytest.raises(ValueError, match="unknown part of speech 'noun' of word 1"):
        parser.annotate(document)
    document = FakeDocument([Sentence([0, 1, 2, 3])], upos=["DET", "_", "VERB", "DET"])
    with pytest.raises(ValueError, match="word 1 has no part of speech, while other words"):
        parser.annotate(document)
    document = FakeDocument([Sentence([0, 1, 2])], upos=["DET", "NOUN", "VERB"])
    with pytest.raises(ValueError, match="different lengths: form 4, lemma 4, upos 3, feats 4"):
        parser.annotate(document)
    document = FakeDocument([Sentence([0, 1, 2, 3])], lemmas=["the"])
    with pytest.raises(ValueError, match="different lengths: form 4, lemma 1, upos 4, feats 4"):
        parser.annotate(document)


def test_surrogates(parser):
    # anySeg and enMorph pass a lone surrogate, and so does the parser
    document = parser.parse_text("The girl \ud800 reads.")
    assert len(document.column("head")) == len(document.column("form"))
    assert is_tree(parser.parse(["girl", "\ud800"], ["NOUN", "X"], ["_", "_"]))


def test_annotate_generator_columns(parser):
    document = FakeDocument([Sentence([0, 1, 2, 3])])
    columns = {"form": WORDS, "lemma": LEMMAS, "upos": UPOS, "feats": FEATS}
    document.column = lambda name: iter(columns[name][:4])
    parser.annotate(document)
    assert len(document.columns["head"]) == 4


class Index:
    """An integer by the protocol __index__, as numpy.int64"""

    def __init__(self, value):
        self.value = value

    def __index__(self):
        return self.value


def test_annotate_index_kinds(parser):
    document = FakeDocument([Sentence([0, 1, 2, 3])])
    document.sentences[0].words[0].index = Index(0)
    parser.annotate(document)
    assert len(document.columns["head"]) == 4
    for huge in (2**64, -(2**64), -1):
        document.sentences[0].words[0].index = huge
        with pytest.raises(ValueError, match="do not follow each other"):
            parser.annotate(document)


def test_annotate_probs(parser):
    # The probabilities of the words of a document are those of parse_many over its sentences
    document = Analyzer().annotate(Segmenter("en").segment("The girl reads a book. Hello!"))
    assert parser.annotate(document) is None
    probs = parser.annotate(document, probs=True)
    assert document.column("head") == [2, 3, 0, 5, 3, 3, 0, 1]
    sentences = [
        (
            [word.form for word in sentence.words],
            [word.upos for word in sentence.words],
            [word.feats for word in sentence.words],
            [word.lemma for word in sentence.words],
        )
        for sentence in document.sentences
    ]
    scored = parser.parse_many(sentences, probs=True)
    assert probs == [(head, deprel) for sentence in scored for _, _, head, deprel in sentence]
    assert all(isinstance(value, float) for pair in probs for value in pair)
    assert parser.annotate(Segmenter("en").segment(""), probs=True) == []


def test_parse_text(parser):
    document = parser.parse_text("The girl reads a book.")
    assert isinstance(document, Document)
    assert [(w.form, w.upos, w.head, w.deprel) for w in document.words] == [
        ("The", "DET", 2, "det"),
        ("girl", "NOUN", 3, "nsubj"),
        ("reads", "VERB", 0, "root"),
        ("a", "DET", 5, "det"),
        ("book", "NOUN", 3, "obj"),
        (".", "PUNCT", 3, "punct"),
    ]
    with pytest.raises(TypeError, match="The text must be a string, not bytes"):
        parser.parse_text(b"text")
    scored, probs = parser.parse_text("The girl reads a book.", probs=True)
    assert scored.to_conllu() == document.to_conllu()
    assert probs == parser.annotate(document, probs=True)
    assert parser.parse_text("The girl reads a book.", probs=False).to_conllu() == (
        document.to_conllu()
    )


def test_parse_text_multiword_tokens(parser):
    text = "Don't go.\n\nI'm gonna stay."
    document = parser.parse_text(text)
    expected = Analyzer().annotate(Segmenter("en").segment(text))
    parser.annotate(expected)
    assert document.to_conllu() == expected.to_conllu()
    assert [word.form for word in document.words][:3] == ["Do", "n't", "go"]
    assert [token.text for token in document.multiword_tokens] == ["Don't", "I'm", "gonna"]
    assert all(is_tree(sentence) for sentence in sentence_relations(document))


def test_parse_text_with_own_tools(parser):
    text = "Ask the asst. Smith today."
    assert len(parser.parse_text(text).sentences) == 2
    segmenter = Segmenter("en", abbreviations=["asst."])
    document = parser.parse_text(text, segmenter=segmenter)
    assert len(document.sentences) == 1
    assert [word.head for word in document.words].count(0) == 1

    class Recording:
        # An analyzer with the same annotate: parse_text calls this one
        def __init__(self):
            self.calls, self.analyzer = 0, Analyzer()

        def annotate(self, document):
            self.calls += 1
            return self.analyzer.annotate(document)

    analyzer = Recording()
    assert parser.parse_text(text, analyzer=analyzer).words[0].upos == "VERB"
    assert analyzer.calls == 1
    parser.parse_text(text, segmenter=segmenter, analyzer=analyzer)
    assert analyzer.calls == 2

    class InPlace:
        # annotate fills the given document and returns None
        def annotate(self, document):
            Analyzer().annotate(document)

    document = parser.parse_text("The cat sleeps.", analyzer=InPlace())
    assert document.column("head").count(0) == 1
    with pytest.raises(
        TypeError, match=r"segmenter: expected an anySeg segmenter .*, not Analyzer"
    ):
        parser.parse_text(text, segmenter=Analyzer())
    with pytest.raises(
        TypeError, match=r"analyzer: expected an enMorph analyzer .*, not Segmenter"
    ):
        parser.parse_text(text, analyzer=segmenter)

    class Wrong:
        def segment(self, text):
            return text

        def annotate(self, document):
            return "done"

    with pytest.raises(TypeError, match="segment must return an anySeg document, not str"):
        parser.parse_text(text, segmenter=Wrong())
    with pytest.raises(
        TypeError, match="annotate must return an anySeg document or None, not str"
    ):
        parser.parse_text(text, analyzer=Wrong())


def test_parse_text_makes_default_tools_once():
    # In a new process: with an own analyzer the default one is not made, nor the default segmenter
    # with an own one; a default tool is made once and serves the parsers made later too
    script = """
import anyseg, enmorph
from ensyntax import Parser
text = "The cat sleeps."
segmenter, analyzer = anyseg.Segmenter("en"), enmorph.Analyzer()
made = []
Segmenter, Analyzer = anyseg.Segmenter, enmorph.Analyzer
anyseg.Segmenter = lambda *args: made.append("segmenter") or Segmenter(*args)
enmorph.Analyzer = lambda *args: made.append("analyzer") or Analyzer(*args)
expected = Parser().parse_text(text, segmenter=segmenter, analyzer=analyzer).to_conllu()
assert Parser().parse_text(text, analyzer=analyzer).to_conllu() == expected
assert made == ["segmenter"], made
assert Parser().parse_text(text, segmenter=segmenter).to_conllu() == expected
assert made == ["segmenter", "analyzer"], made
for _ in range(3):
    assert Parser().parse_text(text).to_conllu() == expected
assert made == ["segmenter", "analyzer"], made
"""
    run = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, check=False
    )
    assert run.returncode == 0, run.stderr


def test_model_from_path(tmp_path, parser):
    custom = Parser(MODEL)
    assert custom.path == MODEL
    assert repr(custom) == f"Parser({str(MODEL)!r})"
    assert custom.parse(WORDS, UPOS, FEATS) == parser.parse(WORDS, UPOS, FEATS)
    assert repr(parser) == "Parser()"
    assert parser.path is None


def test_relative_model_path(tmp_path, monkeypatch):
    shutil.copyfile(MODEL, tmp_path / "model.bin")
    monkeypatch.chdir(tmp_path)
    custom = Parser("model.bin")
    assert custom.path == Path.cwd() / "model.bin"
    data = pickle.dumps(custom)
    monkeypatch.chdir(tmp_path.parent)
    assert pickle.loads(data).path == custom.path


def test_changed_model_file_is_reloaded(tmp_path):
    model = tmp_path / "model.bin"
    shutil.copyfile(MODEL, model)
    first = Parser(model)
    model.write_bytes(b"not a model")
    with pytest.raises(ValueError, match="no signature"):
        Parser(model)
    assert first.parse(WORDS, UPOS, FEATS)


def test_model_file_is_read_once(tmp_path):
    # Parsers of one unchanged file share the model, and the last model is kept without parsers too
    model = tmp_path / "model.bin"
    shutil.copyfile(MODEL, model)
    state = model.stat()
    expected = Parser(model).parse(WORDS, UPOS, FEATS)
    model.write_bytes(bytes(state.st_size))
    os.utime(model, ns=(state.st_atime_ns, state.st_mtime_ns))
    assert Parser(model).parse(WORDS, UPOS, FEATS) == expected


@pytest.mark.parametrize(
    ("path", "error", "message"),
    [
        (5, TypeError, "The path to the model must be a string or os.PathLike, not int"),
        (b"model.bin", TypeError, "not bytes"),
        ("model\0.bin", ValueError, "NUL character"),
    ],
)
def test_model_path_errors(path, error, message):
    with pytest.raises(error, match=message):
        Parser(path)


def test_model_errors(tmp_path):
    missing = tmp_path / "missing.bin"
    with pytest.raises(FileNotFoundError, match="No model file") as error:
        Parser(missing)
    assert error.value.errno == 2
    assert error.value.filename == str(missing)
    damaged = tmp_path / "damaged.bin"
    data = bytearray(MODEL.read_bytes())
    data[-1] ^= 1
    damaged.write_bytes(bytes(data))
    with pytest.raises(ValueError, match=f"{re.escape(str(damaged))}: .*checksum"):
        Parser(damaged)
    other = tmp_path / "other.bin"
    other.write_bytes(b"not a model")
    with pytest.raises(ValueError, match="no signature"):
        Parser(other)
    later = tmp_path / "later.bin"
    data = bytearray(MODEL.read_bytes())
    data[8:12] = (2).to_bytes(4, "little")
    later.write_bytes(bytes(data))
    with pytest.raises(ValueError, match="format version 2"):
        Parser(later)


def test_sources(parser):
    sources = parser.sources
    assert sources["ud"] == "r2.19"
    assert sources["licenses"] == {
        "UD_English-EWT": "CC BY-SA 4.0",
        "UD_English-GUM": "CC BY 4.0, open genres",
    }
    # The model parses every text by the conventions of EWT
    assert sources["treebank_marker"] == "EWT"
    assert sources["tags"].startswith("enmorph ")
    # The checksum is the CRC32 of the file after the header of 16 bytes
    assert sources["crc32"] == f"{zlib.crc32(MODEL.read_bytes()[16:]):08x}"


def test_equality_and_weakref(tmp_path, parser):
    assert Parser() == parser
    assert hash(Parser()) == hash(parser)
    model = tmp_path / "model.bin"
    shutil.copyfile(MODEL, model)
    assert Parser(model) == Parser(model)
    assert hash(Parser(model)) == hash(Parser(model))
    assert Parser(model) != parser
    assert parser != "Parser()"
    assert pickle.loads(pickle.dumps(parser)) == parser
    assert weakref.ref(parser)() is parser
    # Another path to the same file and a symbolic link are the same model
    (tmp_path / "x").mkdir()
    other = Parser(tmp_path / "x" / ".." / "model.bin")
    assert other == Parser(model) and hash(other) == hash(Parser(model))
    if sys.platform != "win32":
        (tmp_path / "link.bin").symlink_to(model)
        assert Parser(tmp_path / "link.bin") == Parser(model)
        os.link(model, tmp_path / "hard.bin")
        assert Parser(tmp_path / "hard.bin") == Parser(model)
    # A changed file is another model
    before = Parser(model)
    os.utime(model, (1, 1))
    assert Parser(model) != before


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


def test_pickle_and_copy(tmp_path, parser):
    assert copy.copy(parser) is parser
    assert copy.deepcopy(parser) is parser
    restored = pickle.loads(pickle.dumps(parser))
    assert restored.path is None
    assert restored.parse(WORDS, UPOS, FEATS) == parser.parse(WORDS, UPOS, FEATS)
    model = tmp_path / "model.bin"
    shutil.copyfile(MODEL, model)
    custom = pickle.loads(pickle.dumps(Parser(model)))
    assert custom.path == model
    # The path is saved as a string: Path of Python 3.13 is not read by earlier versions
    assert custom.__reduce__() == (Parser, (str(model),))


def test_threads(parser):
    expected = parser.parse(WORDS, UPOS, FEATS)
    results = []

    def work():
        results.extend(parser.parse(WORDS, UPOS, FEATS) == expected for _ in range(50))

    threads = [threading.Thread(target=work) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(results) == 400 and all(results)


@pytest.mark.skipif(sys.platform == "win32", reason="no SIGINT to the own process")
def test_parse_many_is_interrupted(parser):
    # Ctrl+C stops parsing between the chunks of sentences, long before all of them are parsed
    sentences = [(WORDS * 5, UPOS * 5, FEATS * 5)] * 20_000
    timer = threading.Timer(0.5, os.kill, (os.getpid(), signal.SIGINT))
    # A shell starts background processes with SIGINT ignored
    previous = signal.signal(signal.SIGINT, signal.default_int_handler)
    try:
        start = time.monotonic()
        timer.start()
        with pytest.raises(KeyboardInterrupt):
            parser.parse_many(sentences)
        assert time.monotonic() - start < 5
    finally:
        signal.signal(signal.SIGINT, previous)


FORK_AT_FIRST_USE = """
import os, pathlib, sys, threading, time, types  # pathlib: its first import takes a lock
import anyseg, enmorph, ensyntax

parser = ensyntax.Parser()
documents = [anyseg.Segmenter("en").segment("The girl reads.") for _ in range(51)]
analyzer = enmorph.Analyzer()
for document in documents:
    assert analyzer.annotate(document) is document

def parse():
    feats = ["_", types.MappingProxyType({"A": "B"})]
    parser.parse_many([(iter(["Thanks", "!"]), ["INTJ", "PUNCT"], feats)])

def annotate():
    parser.annotate(documents.pop())

work = globals()[sys.argv[1]]
sys.setswitchinterval(1e-6)
thread = threading.Thread(target=work)
thread.start()
children = []
while thread.is_alive() and len(children) < 50:
    pid = os.fork()
    if pid == 0:
        work()
        os._exit(0)
    children.append(pid)
failed = 0
deadline = time.monotonic() + 10
while children and time.monotonic() < deadline:
    for child in children[:]:
        pid, status = os.waitpid(child, os.WNOHANG)
        if pid:
            children.remove(child)
            failed += status != 0
    time.sleep(0.001)
for pid in children:
    os.kill(pid, 9)
sys.exit(f"{len(children)} hang, {failed} failed" if children or failed else 0)
"""


@pytest.mark.skipif(not hasattr(os, "fork"), reason="no fork")
@pytest.mark.parametrize("work", ["parse", "annotate"])
def test_fork_while_a_thread_works_for_the_first_time(work):
    # What a process makes once is made anew only in a new process
    command = [sys.executable, "-W", "ignore", "-c", FORK_AT_FIRST_USE, work]
    for _ in range(5):
        subprocess.run(command, check=True)
