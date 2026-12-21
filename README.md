<h1 align="center">enSyntax</h1>

<p align="center">
  A fast English dependency parser written in Rust with a Python API
</p>

<p align="center">
  <a href="https://github.com/SergeyShk/enSyntax/actions/workflows/ci.yml"><img src="https://github.com/SergeyShk/enSyntax/actions/workflows/ci.yml/badge.svg" alt="Build"></a>
  <a href="https://github.com/astral-sh/ruff"><img src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json" alt="Ruff"></a>
  <a href="https://github.com/SergeyShk/enSyntax/blob/master/LICENSE.txt"><img src="https://img.shields.io/github/license/sergeyshk/ensyntax.svg" alt="License"></a>
</p>

---

**enSyntax** is a dependency parser of English: a Rust core with a Python API. For every word of a sentence it finds the head and the relation between them in the [Universal Dependencies](https://universaldependencies.org/) annotation, over the sentences and words of the [anySeg](https://sergeyshk.github.io/anySeg/) segmenter and the lemmas, parts of speech and features of the [enMorph](https://sergeyshk.github.io/enMorph/) morphological analyzer.

> [!WARNING]
> Work in progress: versions `0.1.0.devN` are published on TestPyPI, and the documentation site appears with the first release.

## Installation

Python 3.11 or newer is required. Pre-release versions are published only on TestPyPI:

```bash
pip install --index-url https://test.pypi.org/simple/ --pre ensyntax
```

Wheels are built for Linux (Alpine included), macOS and Windows and for the free-threaded Python 3.14t and 3.15t; on other platforms building from source requires [Rust](https://www.rust-lang.org/tools/install) 1.88 or newer. See the [Installation](https://github.com/SergeyShk/enSyntax/blob/master/docs/installation.md) page.

## Usage

```python
from ensyntax import Parser

document = Parser().parse_text("She doesn't like the dog's bone.")
for word in document.words:
    head = document.words[word.head - 1].form if word.head else "-"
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

`parse_text` returns the [document](https://sergeyshk.github.io/anySeg/document/) of the segmenter with the columns `lemma`, `upos`, `feats`, `head` and `deprel` filled; `document.to_conllu()` writes it in CoNLL-U. A document that has its morphology is parsed by `annotate`, and ready words with their tags by `parse` and `parse_many`; with `probs=True` they also give the probabilities of the heads and the relations.

The same from the command line, with CoNLL-U on the output:

```bash
ensyntax text.txt
echo "The girl reads a book." | ensyntax --probs
ensyntax --input conllu tagged.conllu --output parsed.conllu
```

The full list of options is `ensyntax --help`.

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
*   **python/ensyntax** - the Python package
*   **data** - the model and the check of its forward pass in Rust against PyTorch
*   **scripts** - exporting the UD treebanks and training the model, checking the installed package before publishing and the licenses of the crates of the module
*   **docs** - MkDocs documentation
*   **tests** - tests of the Python package

</details>

## Authors

*   Sergey Shkarin (kouki.sergey@gmail.com)

## License

The code is distributed under the [MIT](https://github.com/SergeyShk/enSyntax/blob/master/LICENSE.txt) license. The model is trained on the treebanks [UD English EWT](https://github.com/UniversalDependencies/UD_English-EWT) and [UD English GUM](https://github.com/UniversalDependencies/UD_English-GUM) (the genres with open texts) and is distributed under the [CC BY-SA 4.0](https://github.com/SergeyShk/enSyntax/blob/master/LICENSE-MODEL.txt) license.
