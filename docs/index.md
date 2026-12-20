# enSyntax

**enSyntax** is a dependency parser of English: a Rust core with a Python API. For every word of a sentence it will find the head and the relation between them in the [Universal Dependencies](https://universaldependencies.org/) annotation, over the sentences and words of the [anySeg](https://sergeyshk.github.io/anySeg/) segmenter and the lemmas, parts of speech and features of the [enMorph](https://sergeyshk.github.io/enMorph/) morphological analyzer.

!!! warning "Work in progress"
    So far the package contains only the scaffolding; the parser comes in the next versions. Versions `0.1.0.devN` are published on TestPyPI.

## Installation

Python 3.11 or newer is required. Pre-release versions are published only on TestPyPI:

``` bash
pip install --index-url https://test.pypi.org/simple/ --pre ensyntax
```

Prebuilt wheels and building from source are described on the [Installation](installation.md) page.
