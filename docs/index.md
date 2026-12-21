# enSyntax

**enSyntax** is a dependency parser of English: a Rust core with a Python API. For every word of a sentence it finds the head and the relation between them in the [Universal Dependencies](https://universaldependencies.org/) annotation, over the sentences and words of the [anySeg](https://sergeyshk.github.io/anySeg/) segmenter and the lemmas, parts of speech and features of the [enMorph](https://sergeyshk.github.io/enMorph/) morphological analyzer.

!!! warning "Work in progress"
    Versions `0.1.0.devN` are published on TestPyPI.

``` python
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

## Installation

Python 3.11 or newer is required. Pre-release versions are published only on TestPyPI:

``` bash
pip install --index-url https://test.pypi.org/simple/ --pre ensyntax
```

Prebuilt wheels and building from source are described on the [Installation](installation.md) page.
