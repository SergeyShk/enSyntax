# Parser

``` {.python .signature}
Parser(path=None)
```

A dependency parser of English: for every word of a sentence it finds the head - the word it depends on - and the [Universal Dependencies](https://universaldependencies.org/u/dep/) relation. The head is the number of a word in the sentence starting from 1; the root of the sentence has 0. Without `path` the package [model](model.md) is used: it is built into the module and loaded once per process, so a new parser is created at once. Parsers of one model file share the loaded model too.

Exceptions:

- `FileNotFoundError` - there is no model file;
- `OSError` - the model file cannot be read: no access, the path points to a directory;
- `ValueError` - the file is not an enSyntax model, the model has another format version or the file is damaged (the checksum does not match);
- `TypeError` - the path is neither a string nor `os.PathLike`.

=== "Code"

    ``` python
    from ensyntax import Parser

    parser = Parser()
    document = parser.parse_text("The cat that I saw was sleeping on the porch.")
    [(word.form, word.head, word.deprel) for word in document.words]
    ```

=== "Result"

    ```
    [('The', 2, 'det'), ('cat', 7, 'nsubj'), ('that', 5, 'obj'), ('I', 5, 'nsubj'), ('saw', 2, 'acl:relcl'), ('was', 7, 'aux'), ('sleeping', 0, 'root'), ('on', 10, 'case'), ('the', 10, 'det'), ('porch', 7, 'obl'), ('.', 7, 'punct')]
    ```

The parse of another sentence as arcs from the head to the dependent, with plain names of the relations next to the UD labels (the match is approximate: in UD a preposition and the possessive `'s` depend on their noun as `case`):

![The dependency arcs of “Yesterday the neighbor's daughter bought a new car.” with the names of the relations](img/arcs.svg)

## Parameters { #parameters }

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `path` | `str` / `PathLike` | `None` | An enSyntax model file; the package model by default |

Read-only properties:

| Property | Type | Description |
| :------- | :--- | :---------- |
| `path` | `Path` / `None` | The absolute path to the model file; `None` for the package model |
| `relations` | `list[str]` | The 51 relations of the model with subtypes: `nsubj`, `nmod:poss`, `root` and others |
| `sources` | `dict` | About the model: the checksum `crc32`, which tells one model from another, and how the model was trained - the UD release, the treebanks and their commits, the enMorph version of the tags, LAS on dev |

## Methods

<div class="metric-card" markdown>

### Parsing a text { #parse_text }

`parse_text` · `anyseg.Document`
{ .metric-meta }

``` {.python .signature}
parse_text(text, *, segmenter=None, analyzer=None, probs=False)
```

Splits the text into sentences, tokens and their words with the [anySeg](https://sergeyshk.github.io/anySeg/) segmenter (`don't` is `do` + `n't`), gives the words their lemma, part of speech and features in context with the [enMorph](https://sergeyshk.github.io/enMorph/) morphological analyzer and finds the head and the relation of every word. Returns an anySeg document (`anyseg.Document`) with the columns `lemma`, `upos`, `feats`, `head` and `deprel`: its words, sentences and CoNLL-U output are described in the [anySeg documentation](https://sergeyshk.github.io/anySeg/document/). The default segmenter and analyzer are created once per process and shared by all parsers; your own - a segmenter with your abbreviations or an analyzer with your words, for example - are passed as parameters. With `probs=True` it returns a pair: the document and the [probabilities](#probs) of its words, as `annotate` gives them.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `text` | `str` | - | The text |
| `segmenter` | `anyseg.Segmenter` | `None` | A segmenter or an object with the `segment` method; by default `Segmenter("en")` |
| `analyzer` | `enmorph.Analyzer` | `None` | A morphological analyzer or an object with the `annotate` method, which returns the annotated document or `None` if it filled the given one; by default `Analyzer()` |
| `probs` | `bool` | `False` | Return the probabilities of the words too |

Exceptions: `TypeError` - the text is not a string, the segmenter has no `segment` method, `segment` returned no document, the analyzer has no `annotate` method, `annotate` returned neither a document nor `None`, or `probs` is not a bool; `ValueError` - the analyzer did not give every word a part of speech.

=== "Code"

    ``` python
    document = parser.parse_text("She doesn't read the paper.")
    print(document.to_conllu())
    ```

=== "Result"

    ```
    # newdoc
    # newpar
    # sent_id = 1
    # text = She doesn't read the paper.
    1	She	she	PRON	_	Case=Nom|Gender=Fem|Number=Sing|Person=3|PronType=Prs	4	nsubj	_	_
    2-3	doesn't	_	_	_	_	_	_	_	_
    2	does	do	AUX	_	Mood=Ind|Number=Sing|Person=3|Tense=Pres|VerbForm=Fin	4	aux	_	_
    3	n't	not	PART	_	Polarity=Neg	4	advmod	_	_
    4	read	read	VERB	_	VerbForm=Inf	0	root	_	_
    5	the	the	DET	_	Definite=Def|PronType=Art	6	det	_	_
    6	paper	paper	NOUN	_	Number=Sing	4	obj	_	SpaceAfter=No
    7	.	.	PUNCT	_	_	4	punct	_	_
    ```

An abbreviation that the segmenter does not know ends the sentence; your own segmenter knows it:

=== "Code"

    ``` python
    from anyseg import Segmenter

    text = "She called Insp. Smith."
    len(parser.parse_text(text).sentences)
    document = parser.parse_text(text, segmenter=Segmenter("en", abbreviations=["insp."]))
    [(word.form, word.head, word.deprel) for word in document.words]
    ```

=== "Result"

    ```
    2
    [('She', 2, 'nsubj'), ('called', 0, 'root'), ('Insp.', 2, 'obj'), ('Smith', 3, 'flat'), ('.', 2, 'punct')]
    ```

A word that enMorph does not know gets a guessed analysis - here a name, as the word is capitalized; an analyzer with your words gives it the analyses of a sample word:

=== "Code"

    ``` python
    from enmorph import Analyzer

    text = "Doomspend less on weekends."
    [(word.form, word.upos, word.head, word.deprel) for word in parser.parse_text(text).words]
    analyzer = Analyzer(words={"doomspend": ("spend", "VERB")})
    document = parser.parse_text(text, analyzer=analyzer)
    [(word.form, word.upos, word.head, word.deprel) for word in document.words]
    ```

=== "Result"

    ```
    [('Doomspend', 'PROPN', 2, 'obl:unmarked'), ('less', 'ADJ', 0, 'root'), ('on', 'ADP', 4, 'case'), ('weekends', 'NOUN', 2, 'obl'), ('.', 'PUNCT', 2, 'punct')]
    [('Doomspend', 'VERB', 0, 'root'), ('less', 'ADJ', 1, 'advmod'), ('on', 'ADP', 4, 'case'), ('weekends', 'NOUN', 1, 'obl'), ('.', 'PUNCT', 1, 'punct')]
    ```

</div>

<div class="metric-card" markdown>

### Parsing a document { #annotate }

`annotate` · `None`
{ .metric-meta }

``` {.python .signature}
annotate(document, *, probs=False)
```

Fills the `head` and `deprel` columns of an anySeg document; the previous values are replaced. The lemmas, parts of speech and features come from the `lemma`, `upos` and `feats` columns, so the document gets its morphology first, usually with `enmorph.Analyzer().annotate(document)`. The words of multiword tokens are parsed as the other words. The document is an `anyseg.Document` or an object with the same interface: `column(name)`, `sentences` (a sentence has `words`, a word has `index`) and `set_columns`. With `probs=True` it returns the [probabilities](#probs) of the head and the relation of every word of the document in order - a list of pairs `(head_prob, deprel_prob)`, and `None` otherwise. Parsing runs without the GIL.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `document` | `anyseg.Document` | - | The document with lemmas, parts of speech and features |
| `probs` | `bool` | `False` | Return the probabilities of the head and the relation of the words |

Exceptions:

- `ValueError` - a word has no part of speech, a part of speech is not one of the 17 UD parts of speech, or the sentences of the document do not follow each other over all its words;
- `TypeError` - this is not a document (`parse_text` parses a text), a column of the document is not of strings (a lemma is a string or `None`), a word number is not an integer, or `probs` is not a bool.

=== "Code"

    ``` python
    from anyseg import Segmenter
    from enmorph import Analyzer

    document = Segmenter("en").segment("My mother washes the clothes.")
    document = Analyzer().annotate(document)
    parser.annotate(document)
    document.column("head"), document.column("deprel")
    ```

=== "Result"

    ```
    ([2, 3, 0, 5, 3, 3], ['nmod:poss', 'nsubj', 'root', 'det', 'obj', 'punct'])
    ```

</div>

<div class="metric-card" markdown>

### Parsing a sentence { #parse }

`parse` · `list[tuple[int, str]]`
{ .metric-meta }

``` {.python .signature}
parse(words, upos, feats, lemmas=None, *, probs=False)
```

The head and the relation of every word of the sentence in the same order; an empty sentence gives an empty list. The words come with their part of speech, features and lemma in the UD annotation, as enMorph gives them:

- the part of speech is one of the 17 UD parts of speech in capitals (`NOUN`, `VERB`, `X`); other tags, such as those of the Penn Treebank, are an error;
- the features are a CoNLL-U field (`Case=Nom|Number=Sing`) or a dictionary, like `feats` of an enMorph analysis; `_`, an empty string, an empty dictionary or `None` mean no features. Without any features LAS on EWT dev is 0.9 points lower;
- the lemma is like `lemma` of an enMorph analysis; without lemmas (`lemmas=None` or `None` for a word) LAS on EWT dev is 0.7 points lower.

Parsing runs without the GIL.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `words` | `Iterable[str]` | - | The word forms |
| `upos` | `Iterable[str]` | - | The UD parts of speech |
| `feats` | <code>Iterable[str &#124; Mapping[str, str] &#124; None]</code> | - | The UD features of every word |
| `lemmas` | <code>Iterable[str &#124; None]</code> / `None` | `None` | The lemmas of the words; no lemmas by default |
| `probs` | `bool` | `False` | Add the [probabilities](#probs) of the head and the relation: quadruples instead of pairs |

Exceptions:

- `ValueError` - the lengths of `words`, `upos`, `feats` and `lemmas` differ, or a part of speech is not one of the 17 UD parts of speech;
- `TypeError` - the input is not a collection of strings (a string instead of a list is an error too) or `probs` is not a bool.

=== "Code"

    ``` python
    parser.parse(
        ["She", "sings", "a", "song"],
        ["PRON", "VERB", "DET", "NOUN"],
        [
            "Case=Nom|Gender=Fem|Number=Sing|Person=3|PronType=Prs",
            "Mood=Ind|Number=Sing|Person=3|Tense=Pres|VerbForm=Fin",
            "Definite=Ind|PronType=Art",
            "Number=Sing",
        ],
        ["she", "sing", "a", "song"],
    )
    ```

=== "Result"

    ```
    [(2, 'nsubj'), (0, 'root'), (4, 'det'), (2, 'obj')]
    ```

If the text is already split into words as in UD, with `don't` as `do` and `n't` and `park's` as `park` and `'s`, enMorph gives them the lemma and morphology in context: the first analysis of every word is the one its context model chose. An item that is not a word for enMorph, such as `f/2` or an unsplit `park's`, has no analyses; its part of speech is `X`, as in `annotate`. For running text, `parse_text` is more accurate: `analyze_sentence` does not see which words are written together (`company's`) and may take a possessive `'s` for a verb.

=== "Code"

    ``` python
    from enmorph import Analyzer

    words = ["The", "children", "play", "in", "the", "park", "."]
    tags = [
        (analyses[0].pos, analyses[0].feats, analyses[0].lemma)
        if analyses
        else ("X", None, word.lower())
        for word, analyses in zip(words, Analyzer().analyze_sentence(words))
    ]
    upos, feats, lemmas = zip(*tags)
    parser.parse(words, upos, feats, lemmas)
    ```

=== "Result"

    ```
    [(2, 'det'), (3, 'nsubj'), (0, 'root'), (6, 'case'), (6, 'det'), (3, 'obl'), (3, 'punct')]
    ```

</div>

<div class="metric-card" markdown>

### Parsing many sentences { #parse_many }

`parse_many` · `list[list[tuple[int, str]]]`
{ .metric-meta }

``` {.python .signature}
parse_many(sentences, *, probs=False)
```

The same as `parse` for every sentence, but faster: sentences of close lengths are parsed four at a time. A sentence is a triple (forms, parts of speech, features) or a quadruple (forms, parts of speech, features, lemmas); `probs=True` adds the [probabilities](#probs), as in `parse`. Parsing runs without the GIL, and Ctrl+C stops it.

| Parameter | Type | Default | Description |
| :-------- | :--- | :------ | :---------- |
| `sentences` | `Iterable[tuple]` | - | The sentences, as `parse` takes them |
| `probs` | `bool` | `False` | Add the probabilities of the head and the relation |

Exceptions: `ValueError` - a sentence is not three or four collections, their lengths differ, or a part of speech is not one of the 17 UD parts of speech; `TypeError` - the input is not a collection of strings or `probs` is not a bool.

=== "Code"

    ``` python
    parser.parse_many(
        [
            (["Hello", "!"], ["INTJ", "PUNCT"], [None, None]),
            (
                ["It", "rained"],
                ["PRON", "VERB"],
                [{"Case": "Nom", "Person": "3"}, "_"],
                ["it", "rain"],
            ),
        ]
    )
    ```

=== "Result"

    ```
    [[(0, 'root'), (1, 'punct')], [(2, 'nsubj'), (0, 'root')]]
    ```

</div>

## Probabilities { #probs }

With `probs=True` (`parse`, `parse_many`, `annotate`, `parse_text`, and `--probs` of the command) every word has, besides its head and relation, two probabilities from the model: `head_prob` of the head among all the words of the sentence and the root, and `deprel_prob` of the relation given this head. The relation `root` follows from the head 0, and its probability is 1. The product of the two is the probability that both the head and the relation are right.

The probabilities tell reliable relations from doubtful ones: on EWT dev the head is right for 97 % of the words with `head_prob` from 0.99 (75 % of the words) and for 36 % of the words below 0.5 (2 %). They are higher than the share of right answers: the mean `head_prob` on EWT dev is 95.1 % with 89.4 % of the heads right, and the mean product is 93.3 % with 86.6 % of the relations right with their subtypes.

=== "Code"

    ``` python
    words = ["I", "saw", "the", "girl", "with", "the", "telescope", "."]
    best = [analyses[0] for analyses in Analyzer().analyze_sentence(words)]
    relations = parser.parse(
        words, [a.pos for a in best], [a.feats for a in best], [a.lemma for a in best], probs=True
    )
    [
        (word, head, deprel, round(p, 2), round(q, 2))
        for word, (head, deprel, p, q) in zip(words, relations)
    ]
    ```

=== "Result"

    ```
    [('I', 2, 'nsubj', 1.0, 1.0), ('saw', 0, 'root', 1.0, 1.0), ('the', 4, 'det', 1.0, 1.0), ('girl', 2, 'obj', 1.0, 1.0), ('with', 7, 'case', 1.0, 1.0), ('the', 7, 'det', 1.0, 1.0), ('telescope', 2, 'obl', 0.79, 1.0), ('.', 2, 'punct', 1.0, 1.0)]
    ```

The head of `telescope` is `saw` with probability 0.79: the telescope may still be the girl's.

## The parse tree { #tree }

Every word has one head, a sentence has one root, and there are no cycles; non-projective trees (crossing relations) are allowed. The parser picks the tree with the highest sum of head scores (the Chu - Liu - Edmonds algorithm). One rule corrects it: in a chain of possessives (`John's mother's house`) the second `'s` goes to `mother`, as `John` already has its own. The model gives such a head a low probability, so the `head_prob` of a corrected `'s` is low although the head is right. In a sentence longer than 160 words - a text without punctuation, for example, which the segmenter does not split - the head of a word is looked for among 32 words on each side and the root, and the parsing time and memory grow linearly with the length. The relations come with subtypes, as in the UD annotation of EWT (`nsubj:pass`, `nmod:poss`, `acl:relcl`).

## Threads and processes { #threads }

The parser does not change while parsing: one parser can be shared between threads, and parsing runs without the GIL, so the threads parse in parallel. On Python 3.14t and 3.15t without the GIL the module does not enable the GIL. The parser moves to another process with pickle: the absolute path to the model, or the mark of the package model, is saved. Parsers are equal if their model comes from the same unchanged file, or both use the package model.

=== "Code"

    ``` python
    from concurrent.futures import ThreadPoolExecutor

    texts = ["It is raining.", "My mother washes the clothes."]
    with ThreadPoolExecutor(2) as pool:
        documents = list(pool.map(parser.parse_text, texts))
    [document.column("deprel") for document in documents]
    ```

=== "Result"

    ```
    [['nsubj', 'aux', 'root', 'punct'], ['nmod:poss', 'nsubj', 'root', 'det', 'obj', 'punct']]
    ```
