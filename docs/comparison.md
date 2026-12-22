# Comparison

From raw text enSyntax parses more accurately than UDPipe 1 and the spaCy models without a transformer on all four test sets, by 3.0-12.4 LAS points. spaCy `en_core_web_trf`, with a transformer, is 2.0-3.9 points behind on EWT and GUM and level on PUD and GENTLE, but this gap comes from the difference of its annotation: on the relations that both annotations have, it is 0.9-3.3 points ahead of enSyntax on all four sets. The models of Stanza are more accurate: Stanza ewt, trained on EWT alone, by 1.0-3.3 points, the default one by 3.3-4.9 and Stanza accurate, with a transformer, by 6.8-11.3 (without PUD, which these two have in their training data). At the same time enSyntax parses 30 thousand words per second in one thread together with the enMorph tags - 9-14 % faster than the spaCy models without a transformer, 5.6 times faster than UDPipe 1, 28 times faster than Stanza and 35 times faster than spaCy `en_core_web_trf` - loads in 0.01 s and needs 104 MB of memory, 4.6 times less than the smallest spaCy model.

## Quality { #quality }

The gold standard is the test parts of the [UD English EWT](https://github.com/UniversalDependencies/UD_English-EWT), [GUM](https://github.com/UniversalDependencies/UD_English-GUM), [PUD](https://github.com/UniversalDependencies/UD_English-PUD) and [GENTLE](https://github.com/UniversalDependencies/UD_English-GENTLE) treebanks from the UD 2.19 release: web texts, texts of many genres, sentences of news and Wikipedia, and eight unusual genres, from dictionary entries to poetry. The scores are those of the official [CoNLL 2018](https://universaldependencies.org/conll18/evaluation.html) evaluation script: UAS is the share of words with the right head, LAS - with the right head and relation (without its subtype); punctuation is counted. The treebanks follow different conventions, so systems should be compared on the same set rather than sets against each other.

What the models are trained on:

- enSyntax - the training parts of EWT and of the ten genres of GUM with open texts, and it parses in the conventions of EWT;
- Stanza (the `default` package) and Stanza accurate (`default_accurate`, with the electra-large transformer) - the training parts of EWT, of the whole GUM and of GUMReddit, and the test parts of PUD and Pronouns;
- Stanza ewt (the `ewt` package) - EWT;
- UDPipe 1 - EWT of UD 2.5;
- spaCy `en_core_web_sm`, `en_core_web_md`, `en_core_web_lg` and the transformer model `en_core_web_trf` - OntoNotes 5 rather than UD treebanks, in the ClearNLP annotation.

The default models of Stanza have seen the sentences of PUD, so their scores on it, marked with an asterisk, are not a test; the best LAS of the other systems is in bold. GENTLE is new to all systems. UDPipe 2, a web service, and trankit are not compared.

The trees of spaCy are converted into UD before scoring: prepositions, copulas, conjunctions and clauses side by side are attached as in UD and the relations are renamed. What its annotation does not mark cannot be restored, so the tables of this section give the lower bound of its quality; [Shared relations](#shared) compare only what both annotations have.

### Raw text { #raw }

Every system splits the text into sentences, tokens and words itself, as it works for the user; enSyntax does it with `parse_text` (anySeg and enMorph). UAS / LAS, %:

| System | EWT | GUM | PUD | GENTLE |
| :----- | --: | --: | --: | -----: |
| enSyntax | 86.89 / 84.42 | 88.46 / 85.87 | 87.05 / 84.57 | 77.98 / 73.26 |
| spaCy en_core_web_sm | 79.76 / 76.07 | 84.03 / 80.16 | 84.37 / 81.20 | 74.00 / 68.31 |
| spaCy en_core_web_md | 79.92 / 76.37 | 83.92 / 80.24 | 84.58 / 81.39 | 73.84 / 68.31 |
| spaCy en_core_web_lg | 80.33 / 76.86 | 84.36 / 80.69 | 84.59 / 81.60 | 73.70 / 68.41 |
| spaCy en_core_web_trf | 84.14 / 80.55 | 87.31 / 83.91 | 87.51 / 84.54 | 78.77 / 73.41 |
| Stanza | 89.71 / 87.69 | 91.49 / 89.65 | 92.61 / 91.35\* | 82.29 / 78.13 |
| Stanza ewt | 89.89 / 87.70 | 89.24 / 86.90 | 89.58 / **87.55** | 79.72 / 75.23 |
| Stanza accurate | 93.01 / **91.23** | 94.43 / **93.07** | 93.11 / 91.73\* | 87.98 / **84.59** |
| UDPipe 1 | 79.74 / 76.01 | 77.76 / 73.49 | 82.65 / 78.72 | 68.91 / 63.23 |

An error in the words or sentences carries over to the parse: from the gold words to raw text the systems lose 2.1-3.1 LAS points on EWT, 2.5-4.4 on GENTLE and no more than 1.1 on GUM and PUD. enSyntax loses the most on GENTLE, 4.4 points.

??? note "Words and sentences"

    Words / sentences F1, %:

    | System | EWT | GUM | PUD | GENTLE |
    | :----- | --: | --: | --: | -----: |
    | enSyntax | 99.26 / 85.40 | 99.57 / 96.06 | 99.93 / 99.70 | 97.03 / 82.57 |
    | spaCy en_core_web_sm | 97.48 / 83.80 | 99.47 / 92.57 | 99.70 / 98.75 | 96.71 / 67.01 |
    | spaCy en_core_web_md | 97.48 / 80.87 | 99.47 / 92.97 | 99.70 / 99.00 | 96.71 / 66.37 |
    | spaCy en_core_web_lg | 97.48 / 83.61 | 99.47 / 93.06 | 99.70 / 99.10 | 96.71 / 62.09 |
    | spaCy en_core_web_trf | 97.48 / 85.68 | 99.47 / 94.13 | 99.70 / 99.40 | 96.71 / 85.04 |
    | Stanza | 99.10 / 89.04 | 99.69 / 95.88 | 99.89 / 99.40\* | 98.22 / 83.04 |
    | Stanza ewt | 99.02 / 88.89 | 99.45 / 93.25 | 99.76 / 98.21 | 96.99 / 82.86 |
    | Stanza accurate | 99.15 / 89.56 | 99.67 / 96.46 | 99.92 / 99.40\* | 98.23 / 83.71 |
    | UDPipe 1 | 98.91 / 88.83 | 99.28 / 90.74 | 99.67 / 96.30 | 97.04 / 58.96 |

### Gold words { #words }

The systems get the gold words and sentences, with `don't` as `do` and `n't`, and tag them themselves (enSyntax with the enMorph tags in context): this shows the parse without the errors of splitting. UAS / LAS, %:

| System | EWT | GUM | PUD | GENTLE |
| :----- | --: | --: | --: | -----: |
| enSyntax | 89.32 / 86.75 | 89.24 / 86.55 | 87.12 / 84.63 | 82.70 / 77.66 |
| spaCy en_core_web_sm | 83.24 / 79.16 | 84.48 / 80.36 | 84.66 / 81.41 | 78.36 / 71.41 |
| spaCy en_core_web_md | 83.27 / 79.39 | 84.30 / 80.42 | 84.75 / 81.51 | 78.03 / 71.31 |
| spaCy en_core_web_lg | 83.67 / 79.92 | 85.02 / 81.14 | 84.95 / 81.83 | 77.78 / 71.36 |
| spaCy en_core_web_trf | 87.28 / 83.45 | 88.23 / 84.59 | 87.97 / 84.86 | 83.51 / 76.63 |
| Stanza | 92.03 / 89.91 | 92.20 / 90.30 | 92.80 / 91.54\* | 85.61 / 81.07 |
| Stanza ewt | 92.31 / 90.05 | 90.44 / 87.98 | 90.03 / **87.98** | 83.43 / 78.28 |
| Stanza accurate | 95.26 / **93.40** | 95.22 / **93.82** | 93.23 / 91.84\* | 91.50 / **87.88** |
| UDPipe 1 | 81.92 / 78.09 | 78.89 / 74.48 | 83.31 / 79.37 | 72.84 / 65.70 |

### Shared relations { #shared }

The same parses of the gold words without punctuation, whose heads follow different rules, and without the relations the trees of spaCy do not have: `flat` of names, `list`, `fixed`, `vocative` and a few rare ones. The words whose head these relations change - the first word of a name or a fixed expression and the words attached to it - are left out too; 81-85 % of the words remain. UAS / LAS, %:

| System | EWT | GUM | PUD | GENTLE |
| :----- | --: | --: | --: | -----: |
| enSyntax | 90.54 / 87.82 | 90.29 / 87.36 | 90.81 / 87.98 | 83.73 / 77.97 |
| spaCy en_core_web_sm | 88.44 / 84.01 | 88.70 / 84.29 | 91.02 / 87.44 | 81.78 / 74.26 |
| spaCy en_core_web_md | 88.63 / 84.35 | 88.46 / 84.32 | 91.15 / 87.56 | 81.45 / 74.12 |
| spaCy en_core_web_lg | 89.08 / 84.96 | 89.19 / 85.09 | 91.40 / 87.94 | 81.36 / 74.33 |
| spaCy en_core_web_trf | 92.85 / 88.75 | 92.49 / 88.77 | 94.64 / 91.25 | 86.82 / 79.62 |
| Stanza | 93.04 / 90.72 | 93.12 / 91.05 | 96.40 / 94.96\* | 86.99 / 81.76 |
| Stanza ewt | 93.24 / 90.89 | 91.99 / 89.35 | 93.85 / **91.50** | 84.68 / 78.85 |
| Stanza accurate | 96.13 / **94.27** | 96.08 / **94.57** | 97.02 / 95.46\* | 92.44 / **88.35** |
| UDPipe 1 | 86.65 / 82.46 | 84.23 / 79.46 | 86.18 / 81.72 | 77.94 / 70.07 |

Here spaCy `en_core_web_trf` is ahead of enSyntax on all four sets, by 0.9-3.3 LAS points and 2.2-3.8 UAS points. The spaCy models without a transformer are 0.4-3.9 LAS points behind, only `en_core_web_lg` is level on PUD.

## Speed { #speed }

Parsing the gold words of EWT test (25,094 words) in one thread without loading; enSyntax together with the enMorph tags. Loading is the import and the creation of the parser with the parse of the first sentence; memory is the peak of the process.

| System | Words/s | Loading, s | Memory, MB |
| :----- | ------: | ---------: | ---------: |
| enSyntax | **30,336** | **0.01** | **104** |
| spaCy en_core_web_sm | 27,847 | 1.87 | 478 |
| spaCy en_core_web_md | 26,720 | 1.66 | 720 |
| spaCy en_core_web_lg | 26,600 | 1.76 | 1,090 |
| spaCy en_core_web_trf | 868 | 2.16 | 3,860 |
| Stanza | 1,084 | 2.33 | 8,036 |
| Stanza ewt | 1,098 | 2.59 | 6,661 |
| Stanza accurate | 128 | 4.41 | 8,815 |
| UDPipe 1 | 5,408 | 0.65 | 198 |

spaCy gets the words as a ready `Doc`, enSyntax as an anySeg document, and both tag them before parsing. The systems were measured in turn in three rounds, and the table has the fastest one and the shortest loading. The speeds of the rounds differ by 3 % for enSyntax, by up to 18 % for the spaCy models without a transformer and by no more than 9 % for the others; enSyntax loads in 0.04 s on the first start after a pause. The computer is an Apple M3 Pro with macOS 26 and other applications running: the 1-minute load average was below 4 before every measurement. Stanza accurate was measured on the first 5,003 words, so its memory does not compare with the others, which got the whole set in one call.

Models with a transformer are slower on EWT, where the sentences are shorter and vary more in length: on the gold words of PUD, measured apart with the same code, spaCy `en_core_web_trf` parses 1,761 words per second and Stanza accurate 256 (the first 5,021 words), while the speed of enSyntax is almost the same, 31,315.

## How to reproduce { #reproduce }

The script [`scripts/compare.py`](https://github.com/SergeyShk/enSyntax/blob/master/scripts/compare.py) downloads the test parts of the treebanks, the CoNLL 2018 evaluation script and the models of the other systems with their SHA-256 checked (the Stanza models with its own downloader, then the checksums of their files), parses the sets with every system and computes the scores, measures speed, loading and memory in a separate process for every system, and writes the tables. The raw text of a set is the text of its sentences by paragraphs. The trees of spaCy are converted by [`scripts/clearnlp.py`](https://github.com/SergeyShk/enSyntax/blob/master/scripts/clearnlp.py). The versions of the packages are pinned in `scripts/compare.py.lock`; enSyntax comes from a wheel built from the repository, and enMorph and anySeg are pinned in the command (their versions go into the results):

``` bash
rm -rf target/compare/wheels
uvx maturin@1.15.0 build --release --locked -o target/compare/wheels
uvx uv@0.13.5 run --with target/compare/wheels/ensyntax-*.whl --with enmorph==0.1.0 --with anyseg==0.7.0 \
    scripts/compare.py target/compare
```

Versions: Python 3.11, enMorph 0.1.0, anySeg 0.7.0, spaCy 3.8.21 with the models 3.8.0 without NER, Stanza 1.15.1 with its models 1.15.0 on the CPU (torch 2.15.0, transformers 5.27.1), UDPipe 1.4.0.1 with the `english-ewt-ud-2.5-191206` model.
