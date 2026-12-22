# enSyntax

![enSyntax](img/ensyntax.svg)

**enSyntax** is a dependency parser of English: a Rust core with a Python API. For every word of a sentence the parser finds its head and the relation between them in the [Universal Dependencies](https://universaldependencies.org/) annotation. The [anySeg](https://sergeyshk.github.io/anySeg/) segmenter splits the text into sentences and words, and the [enMorph](https://sergeyshk.github.io/enMorph/) morphological analyzer gives the lemmas, parts of speech and features.

!!! warning "Work in progress"
    Versions `0.1.0.devN` are published on TestPyPI.

## Features

<div class="grid cards" markdown>

-   :material-file-tree:{ .lg .middle } __Parser__

    ---

    The head and the relation of every word of a text, of an anySeg document or of a sentence with its tags; many sentences at once, the probabilities of the heads and the relations, threads without the GIL

    [:octicons-arrow-right-24: Parser](parser.md)

-   :material-console:{ .lg .middle } __Command line__

    ---

    The `ensyntax` command: CoNLL-U from text or from CoNLL-U with lemmas, parts of speech and features, files and streams by paragraphs

    [:octicons-arrow-right-24: The ensyntax command](cli.md)

-   :material-graph-outline:{ .lg .middle } __Model__

    ---

    A BiLSTM over the words and their enMorph lemmas and tags, biaffine heads and a tree with one root, trained on UD English EWT and GUM; 3.0 MB built into the package

    [:octicons-arrow-right-24: Model](model.md)

-   :material-speedometer:{ .lg .middle } __Comparison__

    ---

    Quality, speed and memory compared with spaCy, Stanza and UDPipe

    [:octicons-arrow-right-24: Comparison](comparison.md)

</div>

## How it works { #how }

A sentence goes through three steps: the anySeg segmenter splits the text into tokens and their words (`neighbor's` is `neighbor` + `'s`), the enMorph morphological analyzer gives every word its lemma, part of speech and features - number, person, tense - and enSyntax uses them to find which word every word depends on and how: the subject depends on the verb, a determiner on its noun, a preposition on the word it introduces.

![How enSyntax parses a sentence: the text, the words, their lemmas, parts of speech and features, the dependency tree](img/pipeline.svg)

## Installation

Python 3.11 or newer is required. Pre-release versions are published only on TestPyPI:

``` bash
pip install --index-url https://test.pypi.org/simple/ --pre ensyntax
```

Prebuilt wheels, building from source and the Rust crate are described on the [Installation](installation.md) page.

## Quick start

=== "Code"

    ``` python
    from ensyntax import Parser

    parser = Parser()
    document = parser.parse_text("She doesn't like the dog's bone.")
    [(word.form, word.head, word.deprel) for word in document.words]
    ```

=== "Result"

    ```
    [('She', 4, 'nsubj'), ('does', 4, 'aux'), ("n't", 4, 'advmod'), ('like', 0, 'root'), ('the', 6, 'det'), ('dog', 8, 'nmod:poss'), ("'s", 6, 'case'), ('bone', 4, 'obj'), ('.', 4, 'punct')]
    ```

The head is the number of a word in the sentence starting from 1, and the root has 0; the word with this number is `word.sentence.words[word.head - 1]`. The methods of the parser are on the [Parser](parser.md) page, and the [ensyntax command](cli.md) parses files and streams into CoNLL-U:

``` bash
ensyntax text.txt > parsed.conllu
```
