<p align="center">
  <img src="https://raw.githubusercontent.com/SergeyShk/enSyntax/master/docs/img/ensyntax.png" alt="enSyntax" width="480">
</p>

<h1 align="center">enSyntax</h1>

<p align="center">
  A fast English dependency parser written in Rust with a Python API
</p>

<p align="center">
  <a href="https://sergeyshk.github.io/enSyntax/">Documentation</a> ·
  <a href="https://pypi.org/project/ensyntax/">PyPI</a> ·
  <a href="https://crates.io/crates/ensyntax">crates.io</a>
</p>

<p align="center">
  <a href="https://pypi.org/project/ensyntax/"><img src="https://img.shields.io/pypi/v/ensyntax?logo=pypi&logoColor=FFE873" alt="Version"></a>
  <a href="https://pypi.org/project/ensyntax/"><img src="https://img.shields.io/pypi/pyversions/ensyntax.svg?logo=python&logoColor=FFE873" alt="Supported Python versions"></a>
  <a href="https://crates.io/crates/ensyntax"><img src="https://img.shields.io/crates/v/ensyntax?logo=rust" alt="Crate"></a>
  <a href="https://github.com/SergeyShk/enSyntax/actions/workflows/ci.yml"><img src="https://github.com/SergeyShk/enSyntax/actions/workflows/ci.yml/badge.svg" alt="Build"></a>
  <a href="https://github.com/astral-sh/ruff"><img src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json" alt="Ruff"></a>
  <a href="https://github.com/SergeyShk/enSyntax/blob/master/LICENSE.txt"><img src="https://img.shields.io/github/license/sergeyshk/ensyntax.svg" alt="License"></a>
  <a href="https://doi.org/10.5281/zenodo.25526604"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.25526604.svg" alt="DOI"></a>
</p>

---

**enSyntax** is a dependency parser of English: a Rust core with a Python API. For every word of a sentence it finds the head and the relation between them in the [Universal Dependencies](https://universaldependencies.org/) annotation, over the sentences and words of the [anySeg](https://sergeyshk.github.io/anySeg/) segmenter and the lemmas, parts of speech and features of the [enMorph](https://sergeyshk.github.io/enMorph/) morphological analyzer. The model is trained on the treebanks UD English EWT and GUM and follows the UD guidelines and the conventions of EWT.

* **[Parser](https://sergeyshk.github.io/enSyntax/parser/)** - the head and the relation of every word of a text, of an anySeg document or of a sentence with its own parts of speech, features and lemmas; many sentences at once, without the GIL
* **[Probabilities](https://sergeyshk.github.io/enSyntax/parser/#probs)** - the probabilities of the head and the relation of every word, which tell reliable relations from doubtful ones
* **[The ensyntax command](https://sergeyshk.github.io/enSyntax/cli/)** - CoNLL-U from text or from CoNLL-U with lemmas, parts of speech and features, files and streams by paragraphs
* **[Model](https://sergeyshk.github.io/enSyntax/model/)** - a BiLSTM over the words and their enMorph lemmas and tags, biaffine heads and a tree with one root; 3.0 MB built into the package
* **[Comparison](https://sergeyshk.github.io/enSyntax/comparison/)** - quality, speed and memory compared with spaCy, Stanza and UDPipe

## Installation

Python 3.11 or newer is required:

```bash
pip install ensyntax
```

Wheels are built for Linux (Alpine included), macOS and Windows and for the free-threaded Python 3.14t and 3.15t; on other platforms building from source requires [Rust](https://www.rust-lang.org/tools/install) 1.88 or newer. See the [Installation](https://sergeyshk.github.io/enSyntax/installation/) page.

## Usage

```python
from ensyntax import Parser

document = Parser().parse_text("She doesn't like the dog's bone.")
for word in document.words:
    head = word.sentence.words[word.head - 1].form if word.head else "-"
    print(word.form, word.upos, word.deprel, head)
# She PRON nsubj like
# does AUX aux like
# n't PART advmod like
# like VERB root -
# the DET det dog
# dog NOUN nmod:poss bone
# 's PART case dog
# bone NOUN obj like
# . PUNCT punct like
```

`parse_text` returns the [document](https://sergeyshk.github.io/anySeg/document/) of the segmenter with the columns `lemma`, `upos`, `feats`, `head` and `deprel` filled: `head` is the number of a word in its sentence starting from 1, and 0 for the root. `document.to_conllu()` writes it in CoNLL-U. A document that has its morphology is parsed by `annotate`, and ready words with their tags by `parse` and `parse_many`; with `probs=True` they also give the probabilities of the heads and the relations.

The same from the command line, with CoNLL-U on the output:

```bash
ensyntax text.txt
echo "The girl reads a book." | ensyntax --probs
ensyntax --input conllu tagged.conllu --output parsed.conllu
```

The methods of the parser and the options of the command are on the [Parser](https://sergeyshk.github.io/enSyntax/parser/) and [ensyntax command](https://sergeyshk.github.io/enSyntax/cli/) pages.

## Quality and speed

LAS from raw text on the test parts of the UD 2.19 treebanks (official CoNLL 2018 script, punctuation included), %, and speed in one thread:

| System | EWT | GUM | PUD | GENTLE | Words/s |
| :----- | --: | --: | --: | -----: | ------: |
| enSyntax | 84.42 | 85.87 | 84.57 | 73.26 | **30,336** |
| spaCy en_core_web_sm | 76.07 | 80.16 | 81.20 | 68.31 | 27,847 |
| spaCy en_core_web_trf | 80.55 | 83.91 | 84.54 | 73.41 | 868 |
| Stanza | 87.69 | 89.65 | 91.35\* | 78.13 | 1,084 |
| Stanza ewt | 87.70 | 86.90 | **87.55** | 75.23 | 1,098 |
| Stanza accurate | **91.23** | **93.07** | 91.73\* | **84.59** | 128 |
| UDPipe 1 | 76.01 | 73.49 | 78.72 | 63.23 | 5,408 |

\* PUD is in the training data of these Stanza models. enSyntax is trained on EWT and a part of GUM, Stanza and Stanza accurate also on the rest of GUM, GUMReddit and Pronouns, Stanza ewt and UDPipe 1 on EWT. spaCy is trained on another annotation, and its trees are converted into UD, so its scores are a lower bound: on the relations both annotations have, `en_core_web_trf` is ahead of enSyntax. Speed is measured on the gold words of EWT test, together with the tagging (for enSyntax - by enMorph). The other systems, the metrics and the conditions of the measurement are on the [Comparison](https://sergeyshk.github.io/enSyntax/comparison/) page.

## Development

The project uses [uv](https://docs.astral.sh/uv/) to manage dependencies, [maturin](https://www.maturin.rs/) to build the Rust module and [ruff](https://docs.astral.sh/ruff/) for linting and formatting. Python 3.11 or newer and Rust 1.88 or newer are required.

```bash
git clone https://github.com/SergeyShk/enSyntax.git
cd enSyntax

make deps        # create the environment, install the dependencies and build the Rust module
make test        # run the Python tests, the docstring examples (doctest) and the Rust tests
make lint        # ruff, mypy, rustfmt and clippy
```

The full list of commands is `make help`. Before submitting changes, install the hooks that run the linters on commit and the tests on push:

```bash
uv run pre-commit install
```

## Contributing

Bug reports, ideas and pull requests are welcome - the [issues](https://github.com/SergeyShk/enSyntax/issues) are open. The workflow and the checks to run before submitting a pull request are in [CONTRIBUTING.md](https://github.com/SergeyShk/enSyntax/blob/master/CONTRIBUTING.md).

<details>
<summary><b>Project structure</b></summary>

<br>

*   **crates/ensyntax** - the parser core in Rust
*   **crates/ensyntax-py** - the Python module `ensyntax._ensyntax` built with PyO3
*   **python/ensyntax** - the Python package and the `ensyntax` command
*   **data** - the model and the check of its forward pass in Rust against PyTorch
*   **scripts** - exporting the UD treebanks and training the model, the comparison with other parsers, the figures of the documentation, checking the installed package before publishing and the licenses of the crates of the module
*   **docs** - MkDocs documentation
*   **tests** - tests of the Python package

</details>

## Authors

*   Sergey Shkarin (kouki.sergey@gmail.com)

## License

The code is distributed under the [MIT](https://github.com/SergeyShk/enSyntax/blob/master/LICENSE.txt) license. The model is trained on the treebanks [UD English EWT](https://github.com/UniversalDependencies/UD_English-EWT) and [UD English GUM](https://github.com/UniversalDependencies/UD_English-GUM) (the genres with open texts) and is distributed under the [CC BY-SA 4.0](https://github.com/SergeyShk/enSyntax/blob/master/LICENSE-MODEL.txt) license.

## Citation

If you use **enSyntax** in research or software, please cite it with the following BibTeX entry: this helps the project grow and be maintained. The same metadata is in [CITATION.cff](https://github.com/SergeyShk/enSyntax/blob/master/CITATION.cff) - GitHub shows it under "Cite this repository". The Concept DOI [10.5281/zenodo.25526604](https://doi.org/10.5281/zenodo.25526604) on Zenodo points to all versions of the library; every version also has its own DOI on its Zenodo page.

```bibtex
@software{enSyntax,
  author = {Sergey Shkarin},
  title = {{enSyntax, a fast dependency parser for English}},
  year = 2026,
  doi = {10.5281/zenodo.25526604},
  url = {https://github.com/SergeyShk/enSyntax}
}
```
