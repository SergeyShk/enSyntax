# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = [
#     "spacy==3.8.21",
#     "spacy-curated-transformers==0.3.1",
#     "stanza==1.15.1",
#     # torch 2.16 does not load the Stanza checkpoints saved in the legacy format
#     "torch==2.15.0",
#     "transformers==5.27.1",
#     "ufal.udpipe==1.4.0.1",
# ]
# ///
"""
Comparison of enSyntax with other dependency parsers: UAS and LAS on UD treebanks and speed

Description:
    Systems: enSyntax, spaCy (en_core_web_sm, en_core_web_md, en_core_web_lg and en_core_web_trf),
    Stanza (the packages default, ewt and default_accurate) and UDPipe 1 (the EWT model of UD 2.5).

    Downloads the test parts of UD_English-EWT, UD_English-GUM, UD_English-PUD and
    UD_English-GENTLE of a pinned UD 2.19 release, the official CoNLL 2018 evaluation script and
    the models of the systems with their SHA-256 checked into the data directory. Stanza downloads
    its models itself from pinned commits, and the script checks their SHA-256 (`STANZA_FILES`);
    the transformer of default_accurate is a pinned Hugging Face commit (`ELECTRA`).

    Every system parses the sets in two modes. tok - the gold words and sentences (`don't` as `do`
    and `n't`) with the own morphology of the system; enSyntax annotates an anySeg document of the
    gold tokens, a multiword token with its gold words, with enMorph tags in context. raw - the
    raw text: `# text` of the sentences joined by spaces, paragraphs (`# newpar`, `# newdoc`) apart;
    the system gets the text paragraph by paragraph and splits it itself (enSyntax - parse_text:
    anySeg and enMorph). The trees of spaCy are converted from the ClearNLP annotation into UD
    (clearnlp.py), and as some relations are lost there, the gold words are also scored without
    punctuation, these relations and the words whose head they change (`shared`). Heads that do not make a tree with one root are
    repaired (`repair`), the number of repairs goes into the results; the multiword tokens of the
    gold words or of the system are written with the parse. Scores - evaluate of the CoNLL 2018
    script: UAS and LAS, for raw text also the F1 of words and sentences. Quality is measured in the
    main process with the number of threads the library chooses.

    Speed is measured after quality, every system in its own process in one thread, once the
    1-minute load average is below `--max-load`, in three rounds of all the systems in turn, and the
    fastest is taken: words per second on the gold words of EWT test without loading, the best of
    two runs (enSyntax together with enMorph lemmas and tags; slow systems - the first sentences,
    `SPEED_WORDS`), the time of import and loading (together with the parse of the first sentence:
    some systems load at the first parse), the peak memory of the process (RSS) and the load average
    before and after.

    Writes results.json (a run of some systems, `--systems`, updates only their results),
    environment.json, the tables tables.md and the parses in pred/ into the data directory;
    `--skip quality` or `--skip speed` skips a measurement, `--report` makes the tables from
    results.json. The versions of the packages are pinned in compare.py.lock. enSyntax is measured
    from a wheel built from the repository: it is given with `--with`, and enmorph and anyseg are
    pinned there too (their versions go into results.json). A `--with-editable` build is a debug
    one, its speed is not representative.

Example:
    rm -rf target/compare/wheels
    uvx maturin@1.15.0 build --release --locked -o target/compare/wheels
    uvx uv@0.13.5 run --with target/compare/wheels/ensyntax-*.whl --with enmorph==0.1.0 \\
        --with anyseg==0.7.0 scripts/compare.py target/compare
"""

import argparse
import functools
import hashlib
import importlib.util
import json
import os
import platform
import subprocess
import sys
import time
import urllib.request
import zipfile
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from importlib import metadata
from pathlib import Path
from types import ModuleType
from typing import Any, NamedTuple

from clearnlp import MISSING, PHRASES, Node, convert

# Set: treebank, test file, commit of the UD 2.19 release and SHA-256
DATASETS = {
    "EWT": (
        "UD_English-EWT",
        "en_ewt-ud-test.conllu",
        "6b021622f3ab7902730f313fa5955a8b8cdd52b8",
        "5b5df91ca23677345b941dc58d81617753e0d2d8bee12094e2a25cead3c18973",
    ),
    "GUM": (
        "UD_English-GUM",
        "en_gum-ud-test.conllu",
        "e92f501b037ebd38387d7479b99aa2a0c45b779e",
        "40854b004a1475412c8cdd0ba9536d77e4876467238d8e035718dd33bd29c1e3",
    ),
    "PUD": (
        "UD_English-PUD",
        "en_pud-ud-test.conllu",
        "b476442618b0bd52c973bbc0235205397f765f03",
        "befc5e901b58732f2308b1aac5cdd804d938362ab31c9fe400c61c28e8e155d8",
    ),
    "GENTLE": (
        "UD_English-GENTLE",
        "en_gentle-ud-test.conllu",
        "b479c826f977e5951864b8a380e67904b43f6a67",
        "693064562e52dd4b724301706d0282f619bf0bd7ee9ede2d7ce0cffa9ca91dc8",
    ),
}
SPACY_URL = "https://github.com/explosion/spacy-models/releases/download/{0}/{0}-py3-none-any.whl"
# Models of spaCy by system: package and version
SPACY_MODELS = {
    "spacy-sm": "en_core_web_sm-3.8.0",
    "spacy-md": "en_core_web_md-3.8.0",
    "spacy-lg": "en_core_web_lg-3.8.0",
    "spacy-trf": "en_core_web_trf-3.8.0",
}
UDPIPE_MODEL = "english-ewt-ud-2.5-191206.udpipe"
# Files: address and SHA-256
DOWNLOADS = {
    "conll18_ud_eval.py": (
        "https://universaldependencies.org/conll18/conll18_ud_eval.py",
        "1072e02af00b1a56205b5e8216d51dee9b8944a104d80744afaccc78859fcb16",
    ),
    "en_core_web_sm-3.8.0-py3-none-any.whl": (
        SPACY_URL.format("en_core_web_sm-3.8.0"),
        "1932429db727d4bff3deed6b34cfc05df17794f4a52eeb26cf8928f7c1a0fb85",
    ),
    "en_core_web_md-3.8.0-py3-none-any.whl": (
        SPACY_URL.format("en_core_web_md-3.8.0"),
        "5e6329fe3fecedb1d1a02c3ea2172ee0fede6cea6e4aefb6a02d832dba78a310",
    ),
    "en_core_web_lg-3.8.0-py3-none-any.whl": (
        SPACY_URL.format("en_core_web_lg-3.8.0"),
        "293e9547a655b25499198ab15a525b05b9407a75f10255e405e8c3854329ab63",
    ),
    "en_core_web_trf-3.8.0-py3-none-any.whl": (
        SPACY_URL.format("en_core_web_trf-3.8.0"),
        "272a31e9d8530d1e075351d30a462d7e80e31da23574f1b274e200f3fff35bf5",
    ),
    # LINDAT, Universal Dependencies 2.5 Models for UDPipe (2019-12-06), hdl:11234/1-3131
    UDPIPE_MODEL: (
        "https://lindat.mff.cuni.cz/repository/server/api/core/bitstreams/"
        "8d51e3d3-1f87-47fe-8975-c197ddf7907b/content",
        "784bd0fa85e3d831fd02a55290d0acfd05c953159dc38cc33d52e1b28add9957",
    ),
}
# The list of the Stanza models and the models at the commits of the measurement: the files of a
# Stanza version are updated in place
STANZA_RESOURCES = (
    "https://raw.githubusercontent.com/stanfordnlp/stanza-resources/"
    "b6bd772ffbd386509d97c79af811672c564d7f84"
)
STANZA_MODELS = (
    "https://huggingface.co/stanfordnlp/stanza-{lang}/resolve/"
    "03960e981a2e7e86151a898a8e675d2026cecc73/models/{filename}"
)
# Vectors and character language models shared by the Stanza packages
STANZA_SHARED = {
    "en/pretrain/conll17.pt": "edde4c195f91ba45aab3f3a6254202011f284559da8a5ead5e62ce522f819c5e",
    "en/forward_charlm/1billion.pt": "8a32ac2226dda8ea5d30f2a15fe3f835639977f299cfda315ce1b8a656596fd2",
    "en/backward_charlm/1billion.pt": "5d8cb2306650e4fc2b4f7517cc0fb33b38269e05bbf8d05e712e481471052225",
}
# Files of the Stanza models by package and their SHA-256
STANZA_FILES = {
    "default": {
        "en/tokenize/combined_nocharlm.pt": "becae178f59cd8adba655a9dc8b3cac68311e1706da0a331706c7804f0d0c42d",
        "en/mwt/combined.pt": "daa12616ba687534ce00cca11835b0fb9c3e15a2d2d48586a50d8de14e02a997",
        "en/pos/combined_charlm.pt": "5e05528957de2470e36bcaa8250312970fb9ce069f368a13aca0a2dc5b829c66",
        "en/lemma/combined_nocharlm.pt": "02cd531592ff0ebca2d3334d935ae792d4d4ea7d1ba2699b6d2a1ab76ae10279",
        "en/depparse/combined_charlm.pt": "e2b22ebadcfd35998f64f2beec01faa6a3854d582ba55d60dc412a1db0010752",
    }
    | STANZA_SHARED,
    "ewt": {
        "en/tokenize/ewt_nocharlm.pt": "6ae118af27faac116dcd351b79b2a106d5ccfb56b59c835346347a328192981c",
        "en/mwt/ewt.pt": "731c21049ba6e5a1a4c3788ad029001c2a1dfa871dad61b7b3698a3b06a3d376",
        "en/pos/ewt_charlm.pt": "7acda1fefe2536c25a020fad35f4b1d41a8251487893e7577d604e82a55dfff9",
        "en/lemma/ewt_nocharlm.pt": "883ae9d88d190fd24ee3dc7e8c0b69e34dace68915cba95b8b1e0b252b45e3bc",
        "en/depparse/ewt_charlm.pt": "6daf60e89c22013f8404ed8b3cfc592b2c8c32bced1d470dda18276ca4767748",
    }
    | STANZA_SHARED,
    "default_accurate": {
        "en/tokenize/combined_charlm.pt": "4957d1a7722fbe8db7307bcaf3ae824e8b1d02f3444a4674290c2b70d225036b",
        "en/mwt/combined.pt": "daa12616ba687534ce00cca11835b0fb9c3e15a2d2d48586a50d8de14e02a997",
        "en/pos/combined_electra-large.pt": "02761967f5dac480d781c7265f9f82e2af35998003cf93fbe23af7251d0a2d7b",
        "en/lemma/combined_charlm.pt": "9b403b310334da74fc4bcfdfba2ed5223987b806bda3d5721c2ba34da5bb7fee",
        "en/depparse/combined_electra-large.pt": "1479e753e6c61a001ecaa71c11fc22270a2dfbd7d24e50a54ebfd98ec3b625ac",
    }
    | STANZA_SHARED,
}
# Stanza package by system
STANZA_PACKAGES = {
    "stanza": "default",
    "stanza-ewt": "ewt",
    "stanza-accurate": "default_accurate",
}
# Transformer of Stanza default_accurate: repository and commit on Hugging Face
ELECTRA = ("google/electra-large-discriminator", "c13c3df7efadc2162f42588bd28eb4e187d602a5")
# The combined English models of Stanza are also trained on PUD test
TRAINED_ON = {"stanza": {"PUD"}, "stanza-accurate": {"PUD"}}
STANZA_PROCESSORS = "tokenize,mwt,pos,lemma,depparse"
# Set of the speed measurement
SPEED_SET = "EWT"
# Speed is measured in rounds of all the systems in turn, so that a busy machine slows down all
SPEED_ROUNDS = 3
# Speed of slow systems - on the first sentences of EWT test, at least so many words
SPEED_WORDS = {"stanza-accurate": 5_000}
# Variables of the number of threads: set for the process of the speed measurement before its start
THREADS = {
    "OMP_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
    "OPENBLAS_NUM_THREADS": "1",
    "VECLIB_MAXIMUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1",
    "BLIS_NUM_THREADS": "1",
    "RAYON_NUM_THREADS": "1",
    "TOKENIZERS_PARALLELISM": "false",
}
MODES = ("tok", "raw")
METRICS = ("Tokens", "Sentences", "Words", "UAS", "LAS")


class Token(NamedTuple):
    form: str
    # Words of the token: more than one for a multiword token (`don't` - `do`, `n't`)
    words: list[str]
    # A space after the token: no SpaceAfter=No
    space: bool


@dataclass
class Sentence:
    tokens: list[Token] = field(default_factory=list)
    words: list[str] = field(default_factory=list)
    text: str = ""
    # The sentence starts a paragraph or a document
    paragraph: bool = False

    @property
    def multiword(self) -> list[tuple[int, int, str]]:
        """Multiword tokens: the numbers of the first and the last word (from 1) and the form"""
        result, count = [], 0
        for token in self.tokens:
            if len(token.words) > 1:
                result.append((count + 1, count + len(token.words), token.form))
            count += len(token.words)
        return result


# Word of a parse: form, head, relation
Word = tuple[str, int, str]


class Parsed(NamedTuple):
    """Parse of a sentence: the words and the multiword tokens (`Sentence.multiword`)"""

    words: list[Word]
    multiword: list[tuple[int, int, str]]


class System(NamedTuple):
    """Parse of the gold words with the own API of the system (its speed is measured), conversion
    of the answer into parses of the sentences and parse of raw text by paragraphs"""

    parse: Callable[[list[Sentence]], object]
    convert: Callable[[list[Sentence], object], list[Parsed]]
    text: Callable[[list[str]], list[Parsed]]


def sha256(path: Path) -> str:
    """
    SHA-256 of a file

    Arguments:
        path (Path): File

    Returns:
        str: Checksum in hexadecimal
    """
    digest = hashlib.sha256()
    with path.open("rb") as file:
        while chunk := file.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def download(url: str, path: Path, digest: str) -> Path:
    """
    Download of a file with its checksum checked; a file with the right checksum is not
    downloaded again

    Arguments:
        url (str): Address of the file
        path (Path): Where to write
        digest (str): SHA-256 of the file

    Returns:
        Path: Path of the file

    Raises:
        ValueError: If the checksum does not match
    """
    if path.exists() and sha256(path) == digest:
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_name(path.name + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": "ensyntax-compare"})
    with urllib.request.urlopen(request, timeout=300) as response, part.open("wb") as file:
        while chunk := response.read(1 << 20):
            file.write(chunk)
    if sha256(part) != digest:
        part.unlink()
        raise ValueError(f"{url}: the checksum does not match")
    part.replace(path)
    return path


def fetch(name: str, data: Path) -> Path:
    """File of `DOWNLOADS` in the data directory"""
    url, digest = DOWNLOADS[name]
    return download(url, data / name, digest)


def gold(dataset: str, data: Path) -> Path:
    """
    Test part of a set in the data directory

    Arguments:
        dataset (str): Set
        data (Path): Data directory

    Returns:
        Path: CoNLL-U file
    """
    treebank, name, commit, digest = DATASETS[dataset]
    url = f"https://raw.githubusercontent.com/UniversalDependencies/{treebank}/{commit}/{name}"
    return download(url, data / name, digest)


def sentences(path: Path) -> list[Sentence]:
    """
    Sentences of a CoNLL-U file: tokens and words without empty nodes

    Arguments:
        path (Path): CoNLL-U file

    Returns:
        list[Sentence]: Sentences
    """
    result: list[Sentence] = []
    current, last = Sentence(), 0
    with path.open(encoding="utf-8") as lines:
        for line in lines:
            line = line.rstrip("\n")
            if not line:
                if current.words:
                    result.append(current)
                current, last = Sentence(), 0
            elif line.startswith("#"):
                if line.startswith("# text = "):
                    current.text = line.removeprefix("# text = ")
                current.paragraph |= line.startswith(("# newpar", "# newdoc"))
            else:
                cols = line.split("\t")
                space = "SpaceAfter=No" not in cols[9]
                if "-" in cols[0]:
                    last = int(cols[0].split("-")[1])
                    current.tokens.append(Token(cols[1], [], space))
                elif cols[0].isdigit():
                    current.words.append(cols[1])
                    if int(cols[0]) <= last:
                        current.tokens[-1].words.append(cols[1])
                    else:
                        current.tokens.append(Token(cols[1], [cols[1]], space))
    if current.words:
        result.append(current)
    return result


def paragraphs(text: list[Sentence]) -> list[str]:
    """
    Raw text of a set by paragraphs: `# text` of the sentences joined by spaces, a new paragraph -
    at `# newpar` and `# newdoc`

    Arguments:
        text (list[Sentence]): Sentences

    Returns:
        list[str]: Paragraphs
    """
    result: list[list[str]] = []
    for sentence in text:
        if sentence.paragraph or not result:
            result.append([])
        result[-1].append(sentence.text)
    return [joined for part in result if (joined := " ".join(part).strip())]


def repair(heads: list[int], deprels: list[str]) -> int:
    """
    Tree with one root from the heads: loops and heads outside the sentence become roots, extra
    roots and nodes of cycles go to the first root labeled root (or to the first root)

    Arguments:
        heads (list[int]): Heads of the words, changed in place
        deprels (list[str]): Relations, changed in place

    Returns:
        int: Number of repairs
    """
    count = len(heads)
    fixes = 0
    for index, head in enumerate(heads):
        if head < 0 or head > count or head == index + 1:
            heads[index] = 0
            fixes += 1
    roots = [index for index, head in enumerate(heads) if head == 0]
    if not roots:
        root = next((i for i, deprel in enumerate(deprels) if deprel.lower() == "root"), 0)
        heads[root] = 0
        roots = [root]
        fixes += 1
    root = next((i for i in roots if deprels[i].lower() == "root"), roots[0])
    for index in roots:
        if index != root:
            heads[index] = root + 1
            deprels[index] = "dep" if deprels[index].lower() == "root" else deprels[index]
            fixes += 1
    for start in range(count):
        seen, node = set(), start
        while heads[node] != 0:
            if node in seen:
                heads[node] = root + 1
                fixes += 1
                break
            seen.add(node)
            node = heads[node] - 1
    deprels[root] = "root"
    return fixes


def write(path: Path, parsed: list[Parsed]) -> int:
    """
    Parses into a CoNLL-U file: the form, head and relation of the words and the lines of the
    multiword tokens; the heads are repaired into a tree

    Arguments:
        path (Path): File
        parsed (list[Parsed]): Sentences

    Returns:
        int: Number of tree repairs
    """
    lines = []
    fixes = 0
    for sentence in parsed:
        if not sentence.words:
            continue
        heads = [head for _, head, _ in sentence.words]
        deprels = [deprel or "_" for _, _, deprel in sentence.words]
        fixes += repair(heads, deprels)
        multiword = {first: (last, form) for first, last, form in sentence.multiword}
        for number, ((form, _, _), head, deprel) in enumerate(
            zip(sentence.words, heads, deprels, strict=True), 1
        ):
            if number in multiword:
                last, token = multiword[number]
                lines.append(f"{number}-{last}\t{token}" + "\t_" * 8)
            lines.append(f"{number}\t{form}\t_\t_\t_\t_\t{head}\t{deprel}\t_\t_")
        lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return fixes


def tok_parses(text: list[Sentence], arcs: Iterable[list[tuple[int, str]]]) -> list[Parsed]:
    """Gold words and multiword tokens with the heads and relations of the system; the number of
    words must match"""
    return [
        Parsed(
            [(form, head, deprel) for form, (head, deprel) in zip(s.words, a, strict=True)],
            s.multiword,
        )
        for s, a in zip(text, arcs, strict=True)
    ]


def token_parse(tokens: Iterable[tuple[str, list[Word]]]) -> Parsed:
    """Parse of a sentence from its tokens: the form and the words of every token"""
    words: list[Word] = []
    multiword = []
    for form, found in tokens:
        if len(found) > 1:
            multiword.append((len(words) + 1, len(words) + len(found), form))
        words += found
    return Parsed(words, multiword)


def gold_document(document: Any, text: list[Sentence]) -> Any:
    """
    anySeg document of the gold tokens: a sentence is a paragraph, a multiword token has its gold
    words

    Arguments:
        document (Any): The class anyseg.Document
        text (list[Sentence]): Sentences

    Returns:
        anyseg.Document: Document
    """
    chunks, starts, ends, sentence_starts = [], [], [], []
    words: dict[int, list[str]] = {}
    position = 0
    for sentence in text:
        sentence_starts.append(len(starts))
        for number, token in enumerate(sentence.tokens, 1):
            if len(token.words) > 1:
                words[len(starts)] = token.words
            starts.append(position)
            position += len(token.form)
            ends.append(position)
            chunks.append(token.form)
            if token.space and number < len(sentence.tokens):
                chunks.append(" ")
                position += 1
        chunks.append("\n\n")
        position += 2
    return document.from_tokens(
        "".join(chunks), starts, ends, sentence_starts=sentence_starts, words=words
    )


def ensyntax_system(data: Path, threads: int | None) -> System:
    """enSyntax: enMorph lemmas and tags in context of the document of the gold tokens and its
    parse (annotate); raw text - parse_text"""
    from anyseg import Document
    from enmorph import Analyzer

    from ensyntax import Parser

    morph = Analyzer()
    parser = Parser()

    def parse(text: list[Sentence]) -> object:
        document = morph.annotate(gold_document(Document, text))
        parser.annotate(document)
        return document

    def convert(text: list[Sentence], document: Any) -> list[Parsed]:
        arcs = ([(w.head, w.deprel) for w in s.words] for s in document.sentences)
        return tok_parses(text, arcs)

    def raw(paragraphs: list[str]) -> list[Parsed]:
        return [
            token_parse(
                (t.text, [(w.form, w.head, w.deprel) for w in t.words]) for t in sentence.tokens
            )
            for paragraph in paragraphs
            for sentence in parser.parse_text(paragraph).sentences
        ]

    return System(parse, convert, raw)


def spacy_model(data: Path, name: str) -> Path:
    """Directory of a spaCy model in its unpacked wheel"""
    model = SPACY_MODELS[name]
    return data / "spacy" / model.rsplit("-", 1)[0] / model


def spacy_words(span: Any) -> list[Word]:
    """Words of a spaCy sentence with its tree in UD, without whitespace tokens: their dependents
    go to the head of the whitespace"""
    tokens = [token for token in span if not token.is_space]
    index = {token.i: number + 1 for number, token in enumerate(tokens)}

    def head(token: Any) -> int:
        while token.head.i != token.i:
            if token.head.i in index:
                return index[token.head.i]
            token = token.head
        return 0

    heads = [head(token) for token in tokens]
    deprels = ["root" if token.dep_ == "ROOT" else token.dep_ for token in tokens]
    # The conversion needs a tree
    repair(heads, deprels)
    nodes = [
        Node(token.text, token.lemma_, token.pos_, token.tag_, head, deprel)
        for token, head, deprel in zip(tokens, heads, deprels, strict=True)
    ]
    convert(nodes)
    return [(node.form, node.head, node.deprel) for node in nodes]


def spacy_system(data: Path, threads: int | None, name: str) -> System:
    """spaCy without ner: one Doc per gold sentence; raw text - nlp.pipe, multiword tokens are not
    split"""
    import spacy
    from spacy.tokens import Doc

    if threads and name == "spacy-trf":
        import torch

        torch.set_num_threads(threads)
        torch.set_num_interop_threads(threads)
    nlp = spacy.load(spacy_model(data, name), exclude=["ner"])

    def parse(text: list[Sentence]) -> object:
        docs = []
        for s in text:
            spaces = [True] * len(s.words)
            last = 0
            for token in s.tokens:
                last += len(token.words)
                spaces[last - 1] = token.space
            starts = [True] + [False] * (len(s.words) - 1)
            docs.append(Doc(nlp.vocab, words=s.words, spaces=spaces, sent_starts=starts))
        return list(nlp.pipe(docs))

    def convert(text: list[Sentence], docs: Any) -> list[Parsed]:
        arcs = ([(head, deprel) for _, head, deprel in spacy_words(doc[:])] for doc in docs)
        return tok_parses(text, arcs)

    def raw(paragraphs: list[str]) -> list[Parsed]:
        nlp.max_length = max(len(paragraph) for paragraph in paragraphs) + 1
        found = [spacy_words(sent) for doc in nlp.pipe(paragraphs) for sent in doc.sents]
        return [Parsed(sentence, []) for sentence in found if sentence]

    return System(parse, convert, raw)


def stanza_system(data: Path, threads: int | None, name: str) -> System:
    """Stanza: tokenize, mwt, pos, lemma, depparse; gold words - tokenize_pretokenized without
    mwt, raw text - paragraphs as separate documents (bulk_process)"""
    import stanza
    import torch
    from stanza.models.common.doc import Document

    if threads:
        torch.set_num_threads(threads)
        torch.set_num_interop_threads(threads)
    options = {
        "lang": "en",
        "dir": str(data / "stanza"),
        "package": STANZA_PACKAGES[name],
        "download_method": None,
        "use_gpu": False,
        "verbose": False,
    }
    processors = STANZA_PROCESSORS.replace("mwt,", "")
    tagged = stanza.Pipeline(processors=processors, tokenize_pretokenized=True, **options)

    def convert(text: list[Sentence], doc: Any) -> list[Parsed]:
        arcs = ([(w.head, w.deprel) for w in s.words] for s in doc.sentences)
        return tok_parses(text, arcs)

    # The pipeline of raw text - at the first parse: the speed measurement does not load it
    @functools.cache
    def plain() -> Any:
        return stanza.Pipeline(processors=STANZA_PROCESSORS, **options)

    def raw(paragraphs: list[str]) -> list[Parsed]:
        docs = plain().bulk_process([Document([], text=paragraph) for paragraph in paragraphs])
        result = []
        for paragraph, doc in zip(paragraphs, docs, strict=True):
            for sentence in doc.sentences:
                tokens = []
                for token in sentence.tokens:
                    # The tokenizer writes <UNK> in place of some characters of the text
                    form = paragraph[token.start_char : token.end_char]
                    words = [(word.text, word.head, word.deprel) for word in token.words]
                    tokens.append((form, words if len(words) > 1 else [(form, *words[0][1:])]))
                result.append(token_parse(tokens))
        return result

    return System(lambda text: tagged([s.words for s in text]), convert, raw)


def conllu_parses(text: str) -> list[Parsed]:
    """Parses of the sentences of CoNLL-U output"""
    result = []
    words: list[Word] = []
    multiword: list[tuple[int, int, str]] = []
    for line in [*text.splitlines(), ""]:
        cols = line.split("\t")
        if not line:
            if words:
                result.append(Parsed(words, multiword))
            words, multiword = [], []
        elif line.startswith("#"):
            continue
        elif "-" in cols[0]:
            first, last = cols[0].split("-")
            multiword.append((int(first), int(last), cols[1]))
        elif cols[0].isdigit():
            words.append((cols[1], int(cols[6]), cols[7]))
    return result


def udpipe_system(data: Path, threads: int | None) -> System:
    """UDPipe 1, EWT model of UD 2.5: gold words - tag and parse, raw text - Pipeline with the
    tokenizer of the model"""
    from ufal.udpipe import Model, Pipeline, ProcessingError, Sentence as UDPipeSentence

    path = data / UDPIPE_MODEL
    model = Model.load(str(path))
    if model is None:
        raise ValueError(f"{path}: the model is not loaded")

    def parse(text: list[Sentence]) -> object:
        result = []
        for sentence in text:
            found = UDPipeSentence()
            for word in sentence.words:
                found.addWord(word)
            model.tag(found, Model.DEFAULT)
            model.parse(found, Model.DEFAULT)
            result.append(found)
        return result

    def convert(text: list[Sentence], found: Any) -> list[Parsed]:
        arcs = ([(w.head, w.deprel) for w in list(s.words)[1:]] for s in found)
        return tok_parses(text, arcs)

    def raw(paragraphs: list[str]) -> list[Parsed]:
        pipeline = Pipeline(model, "tokenize", Pipeline.DEFAULT, Pipeline.DEFAULT, "conllu")
        error = ProcessingError()
        result = []
        for paragraph in paragraphs:
            output = pipeline.process(paragraph, error)
            if error.occurred():
                raise RuntimeError(error.message)
            result += conllu_parses(output)
        return result

    return System(parse, convert, raw)


SYSTEMS: dict[str, Callable[[Path, int | None], System]] = {
    "ensyntax": ensyntax_system,
    **{name: functools.partial(spacy_system, name=name) for name in SPACY_MODELS},
    **{name: functools.partial(stanza_system, name=name) for name in STANZA_PACKAGES},
    "udpipe": udpipe_system,
}
TITLES = {
    "ensyntax": "enSyntax",
    "spacy-sm": "spaCy en_core_web_sm",
    "spacy-md": "spaCy en_core_web_md",
    "spacy-lg": "spaCy en_core_web_lg",
    "spacy-trf": "spaCy en_core_web_trf",
    "stanza": "Stanza",
    "stanza-ewt": "Stanza ewt",
    "stanza-accurate": "Stanza accurate",
    "udpipe": "UDPipe 1",
}
MODELS = {
    "ensyntax": "built-in model, enMorph tags, anySeg segmentation",
    "spacy-sm": "en_core_web_sm 3.8.0 without ner",
    "spacy-md": "en_core_web_md 3.8.0 without ner",
    "spacy-lg": "en_core_web_lg 3.8.0 without ner",
    "spacy-trf": "en_core_web_trf 3.8.0 without ner",
    "stanza": "default (EWT, GUM, GUMReddit, PUD and Pronouns, charlm), resources 1.15.0",
    "stanza-ewt": "ewt (charlm), resources 1.15.0",
    "stanza-accurate": f"default_accurate ({ELECTRA[0]} {ELECTRA[1][:7]}), resources 1.15.0",
    "udpipe": UDPIPE_MODEL.removesuffix(".udpipe"),
}
PACKAGES = {
    "ensyntax": ("ensyntax", "enmorph", "anyseg"),
    **dict.fromkeys(SPACY_MODELS, ("spacy", "thinc", "numpy")),
    "spacy-trf": ("spacy", "thinc", "numpy", "spacy-curated-transformers", "torch"),
    **dict.fromkeys(STANZA_PACKAGES, ("stanza", "torch", "numpy")),
    "stanza-accurate": ("stanza", "torch", "numpy", "transformers"),
    "udpipe": ("ufal.udpipe",),
}


def stanza_ready(data: Path, package: str) -> bool:
    """Files of a Stanza model in place and with the right checksums"""
    folder = data / "stanza"
    return (folder / "resources.json").exists() and all(
        (folder / name).exists() and sha256(folder / name) == digest
        for name, digest in STANZA_FILES[package].items()
    )


def prepare(name: str, data: Path) -> None:
    """
    Models of a system in the data directory - before the measurements

    Arguments:
        name (str): Name of the system
        data (Path): Data directory

    Raises:
        ValueError: If the checksum of a model does not match
    """
    if name in SPACY_MODELS and not (spacy_model(data, name) / "meta.json").exists():
        wheel = fetch(f"{SPACY_MODELS[name]}-py3-none-any.whl", data)
        with zipfile.ZipFile(wheel) as files:
            files.extractall(data / "spacy")
    if name in STANZA_PACKAGES:
        import stanza

        package = STANZA_PACKAGES[name]
        if not stanza_ready(data, package):
            stanza.download(
                "en",
                model_dir=str(data / "stanza"),
                package=package,
                processors=STANZA_PROCESSORS,
                resources_url=STANZA_RESOURCES,
                model_url=STANZA_MODELS,
                verbose=False,
            )
            if not stanza_ready(data, package):
                raise ValueError(f"Stanza {package}: the checksum of the model does not match")
        if package == "default_accurate":
            from huggingface_hub import snapshot_download

            snapshot = snapshot_download(
                ELECTRA[0],
                revision=ELECTRA[1],
                allow_patterns=[
                    "config.json",
                    "vocab.txt",
                    "tokenizer*",
                    "pytorch_model.bin",
                ],
            )
            # Without downloads transformers takes the model from the cache by the main reference
            refs = Path(snapshot).parents[1] / "refs"
            refs.mkdir(exist_ok=True)
            (refs / "main").write_text(ELECTRA[1], encoding="utf-8")
    if name == "udpipe":
        fetch(UDPIPE_MODEL, data)


def evaluator(data: Path) -> ModuleType:
    """
    Official CoNLL 2018 evaluation script as a module

    Arguments:
        data (Path): Data directory

    Returns:
        ModuleType: Module conll18_ud_eval
    """
    path = fetch("conll18_ud_eval.py", data)
    spec = importlib.util.spec_from_file_location("conll18_ud_eval", path)
    if spec is None or spec.loader is None:
        raise ImportError(path)
    module = importlib.util.module_from_spec(spec)
    # No __pycache__ in the data directory
    write_bytecode, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = write_bytecode
    return module


def shared(gold_words: list[Any], words: list[Any]) -> dict[str, float]:
    """
    UAS and LAS on the gold words without punctuation, the relations that the trees of spaCy do not
    have, and the words whose head they change: the first word of a name or another phrase of
    `PHRASES` and the words attached to it

    Arguments:
        gold_words (list[Any]): Words of the gold set, as the CoNLL 2018 script reads them
        words (list[Any]): The same words with the parse of a system

    Returns:
        dict[str, float]: SharedUAS and SharedLAS, %
    """
    phrases = {id(word.parent) for word in gold_words if word.columns[7] in PHRASES}
    count = heads = relations = 0
    for word, found in zip(gold_words, words, strict=True):
        head, deprel = word.columns[6:8]
        if deprel in MISSING | {"punct"} or phrases & {id(word), id(word.parent)}:
            continue
        count += 1
        heads += found.columns[6] == head
        relations += found.columns[6:8] == [head, deprel]
    return {
        "SharedUAS": round(100 * heads / count, 2),
        "SharedLAS": round(100 * relations / count, 2),
    }


def quality(name: str, data: Path, ud: ModuleType, cache: dict[str, Any]) -> dict:
    """
    UAS and LAS of a system on all the sets in the modes tok and raw

    Arguments:
        name (str): Name of the system
        data (Path): Data directory
        ud (ModuleType): CoNLL 2018 evaluation script
        cache (dict[str, Any]): Loaded gold sets, filled

    Returns:
        dict: Mode - set - scores, number of tree repairs and parse time in seconds
    """
    system = SYSTEMS[name](data, None)
    result: dict = {mode: {} for mode in MODES}
    for dataset in DATASETS:
        path = gold(dataset, data)
        text = sentences(path)
        if dataset not in cache:
            cache[dataset] = ud.load_conllu_file(str(path))
        for mode in MODES:
            start = time.perf_counter()
            if mode == "tok":
                parsed = system.convert(text, system.parse(text))
            else:
                parsed = system.text(paragraphs(text))
            seconds = time.perf_counter() - start
            pred = data / "pred" / name / mode / f"{dataset}.conllu"
            fixes = write(pred, parsed)
            found = ud.load_conllu_file(str(pred))
            scores = ud.evaluate(cache[dataset], found)
            result[mode][dataset] = {key: round(100 * scores[key].f1, 2) for key in METRICS}
            if mode == "tok":
                result[mode][dataset] |= shared(cache[dataset].words, found.words)
            result[mode][dataset] |= {"repaired": fixes, "seconds": round(seconds, 2)}
            values = result[mode][dataset]
            print(
                f"{TITLES[name]}, {mode}, {dataset}: UAS {values['UAS']}, LAS {values['LAS']}, "
                f"{seconds:.1f} s",
                file=sys.stderr,
                flush=True,
            )
    return result


def speed_run(name: str, data: Path) -> None:
    """
    Measurement in a clean process: the time of import and loading of a system, of the first parse
    of the gold words of EWT test and the best of two parses, the peak memory of the process

    Arguments:
        name (str): Name of the system
        data (Path): Data directory
    """
    text = sentences(data / DATASETS[SPEED_SET][1])
    if limit := SPEED_WORDS.get(name):
        count = 0
        for size, sentence in enumerate(text):
            count += len(sentence.words)
            if count >= limit:
                text = text[: size + 1]
                break
    base = peak_memory()
    start = time.perf_counter()
    system = SYSTEMS[name](data, 1)
    # Deferred loading (the dictionary and models of enMorph) is loading too
    system.parse(text[:1])
    loaded = time.perf_counter()
    system.parse(text)
    first = time.perf_counter()
    system.parse(text)
    best = min(first - loaded, time.perf_counter() - first)
    words = sum(len(sentence.words) for sentence in text)
    result = {
        "words": words,
        "sentences": len(text),
        "subset": name in SPEED_WORDS,
        "load": round(loaded - start, 3),
        "first": round(first - loaded, 3),
        "best": round(best, 3),
        "words_per_second": round(words / best),
        "memory": peak_memory(),
        "memory_before_load": base,
    }
    print(json.dumps(result))


def peak_memory() -> float | None:
    """Peak memory of the process (RSS), MB; None if the system does not give it"""
    try:
        import resource
    except ImportError:
        return None
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # macOS gives bytes, Linux - kilobytes
    return round(peak / 2**20 if sys.platform == "darwin" else peak / 2**10, 1)


def load_average() -> list[float] | None:
    """Load average over 1, 5 and 15 minutes; None if the system does not give it"""
    try:
        return [round(value, 2) for value in os.getloadavg()]
    except (AttributeError, OSError):
        return None


def measure(name: str, data: Path, max_load: float) -> dict:
    """
    Measurement `speed_run` in a separate process in one thread, once the 1-minute load average
    is below the limit

    Arguments:
        name (str): Name of the system
        data (Path): Data directory
        max_load (float): Limit of the 1-minute load average

    Returns:
        dict: Words, times in seconds, words per second, memory in MB and load average

    Raises:
        RuntimeError: If the process of the measurement failed
    """
    while (before := load_average()) and before[0] >= max_load:
        print(f"load average {before[0]}: waiting", file=sys.stderr, flush=True)
        time.sleep(30)
    run = subprocess.run(
        [sys.executable, __file__, str(data), "--speed-run", name],
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, **THREADS, "PYTHONWARNINGS": "ignore"},
    )
    if run.returncode:
        raise RuntimeError(f"{name}: the speed measurement failed\n{run.stderr[-3000:]}")
    result = json.loads(run.stdout.strip().splitlines()[-1])
    return result | {"threads": 1, "load_average": {"before": before, "after": load_average()}}


def fastest(runs: list[dict]) -> dict:
    """
    The fastest measurement of a system with the shortest loading of all and the speeds of the
    others

    Arguments:
        runs (list[dict]): Measurements of the system

    Returns:
        dict: The measurement and `rounds`, words per second of every one
    """
    best = max(runs, key=lambda run: run["words_per_second"])
    return best | {
        "load": min(run["load"] for run in runs),
        "rounds": [run["words_per_second"] for run in runs],
    }


def tables(results: dict) -> str:
    """
    Markdown tables: UAS / LAS by mode, words and sentences of raw text, speed

    Arguments:
        results (dict): Results of the systems

    Returns:
        str: Tables
    """
    names = [name for name in SYSTEMS if name in results]
    captions = {
        "raw": (
            "Raw text",
            "UAS / LAS, %: the own segmentation of the system into sentences, tokens and words "
            "(anySeg and enMorph for enSyntax); * - the set is in the training data of the system",
        ),
        "segmentation": ("Raw text: words and sentences", "Words / Sentences F1, %"),
        "tok": (
            "Gold words",
            "UAS / LAS, %: the gold words and sentences, the own morphology of the system "
            "(enMorph tags for enSyntax); * - the set is in the training data of the system",
        ),
        "shared": (
            "Gold words: relations shared with spaCy",
            "UAS / LAS, %: without punctuation, the relations that the trees of spaCy do not have, "
            "and the words whose head they change",
        ),
    }
    # The measurement of a table and its scores
    sources = {
        "raw": ("raw", "UAS", "LAS"),
        "segmentation": ("raw", "Words", "Sentences"),
        "tok": ("tok", "UAS", "LAS"),
        "shared": ("tok", "SharedUAS", "SharedLAS"),
    }
    lines = []
    for key, (title, caption) in captions.items():
        mode, first, second = sources[key]
        rows = [name for name in names if mode in results[name]]
        if not rows:
            continue
        lines += [f"## {title}", "", caption, ""]
        lines.append("| System | " + " | ".join(DATASETS) + " |")
        lines.append("| :----- | " + " | ".join("--:" for _ in DATASETS) + " |")
        for name in rows:
            cells = []
            for dataset in DATASETS:
                values = results[name][mode][dataset]
                seen = "*" if dataset in TRAINED_ON.get(name, ()) else ""
                cells.append(f"{values[first]:.2f} / {values[second]:.2f}{seen}")
            lines.append(f"| {TITLES[name]} | " + " | ".join(cells) + " |")
        lines.append("")
    rows = [name for name in names if "speed" in results[name]]
    if rows:
        lines += [
            "## Speed",
            "",
            "One thread, the gold words of EWT test, the fastest of the rounds without loading "
            "(enSyntax together with enMorph tags); memory - the peak RSS of the process",
            "",
            "| System | words/s | import and loading, s | memory, MB | words measured | load average |",
            "| :----- | --: | --: | --: | --: | --: |",
        ]
        for name in rows:
            speed = results[name]["speed"]
            memory = "-" if speed["memory"] is None else f"{speed['memory']:,.0f}"
            load = " - ".join(
                "-" if value is None else f"{value[0]:.2f}"
                for value in (speed["load_average"]["before"], speed["load_average"]["after"])
            )
            lines.append(
                f"| {TITLES[name]} | {speed['words_per_second']:,} | {speed['load']:.2f} | "
                f"{memory} | {speed['words']:,} | {load} |"
            )
        lines.append("")
    return "\n".join(lines)


def versions(packages: tuple[str, ...]) -> dict[str, str | None]:
    """Versions of packages; None - the package is not installed"""
    found: dict[str, str | None] = {}
    for package in packages:
        try:
            found[package] = metadata.version(package)
        except metadata.PackageNotFoundError:
            found[package] = None
    return found


def main() -> None:
    parser = argparse.ArgumentParser(description=(__doc__ or "").strip().splitlines()[0])
    parser.add_argument("data", type=Path, help="data directory")
    parser.add_argument("--systems", nargs="+", default=list(SYSTEMS), choices=list(SYSTEMS))
    parser.add_argument(
        "--skip", choices=("quality", "speed"), help="do not measure quality or speed"
    )
    parser.add_argument(
        "--max-load",
        type=float,
        default=4.0,
        help="the 1-minute load average below which speed is measured (default 4)",
    )
    parser.add_argument(
        "--report", action="store_true", help="tables from results.json without measurements"
    )
    parser.add_argument("--speed-run", metavar="SYSTEM", help=argparse.SUPPRESS)
    args = parser.parse_args()
    data: Path = args.data.resolve()
    # Cache of Hugging Face (Stanza models and the transformer) - in the data directory
    os.environ["HF_HOME"] = str(data / "stanza" / "hf")
    if args.speed_run:
        speed_run(args.speed_run, data)
        return
    saved = data / "results.json"
    results = json.loads(saved.read_text(encoding="utf-8")) if saved.exists() else {}

    def save() -> None:
        saved.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

    if not args.report:
        data.mkdir(parents=True, exist_ok=True)
        for name in args.systems:
            prepare(name, data)
        # A run of some systems updates only their results
        if args.skip != "quality":
            ud = evaluator(data)
            cache: dict[str, Any] = {}
            for name in args.systems:
                entry = results.setdefault(name, {})
                entry |= quality(name, data, ud, cache)
                entry |= {"model": MODELS[name], "versions": versions(PACKAGES[name])}
                save()
        # Speed - after quality, when other measurements do not load the machine
        if args.skip != "speed":
            gold(SPEED_SET, data)
            runs: dict[str, list[dict]] = {name: [] for name in args.systems}
            for name in args.systems * SPEED_ROUNDS:
                speed = measure(name, data, args.max_load)
                runs[name].append(speed)
                results.setdefault(name, {})["speed"] = fastest(runs[name])
                print(
                    f"{TITLES[name]}: {speed['words_per_second']:,} words/s, "
                    f"load average {speed['load_average']['before']}",
                    file=sys.stderr,
                    flush=True,
                )
                save()
        environment = {"python": sys.version.split()[0], "platform": platform.platform()}
        environment |= {"machine": platform.machine(), "processor": platform.processor()}
        packages = sorted({package for name in SYSTEMS for package in PACKAGES[name]})
        environment |= versions(tuple(packages))
        (data / "environment.json").write_text(json.dumps(environment, indent=2), encoding="utf-8")
    (data / "tables.md").write_text(tables(results), encoding="utf-8")
    print(tables(results))


if __name__ == "__main__":
    main()
