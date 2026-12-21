# Comparison

From raw text enSyntax parses more accurately than UDPipe 1 and the spaCy models without a transformer on all four test sets, by 4.0-12.4 LAS points, and than spaCy `en_core_web_trf` by 1.1-5.7 points. A part of the gap to spaCy is the difference of its annotation: on the relations that both annotations have, enSyntax and `en_core_web_trf` are close, from 2.0 points ahead to 0.8 behind. The models of Stanza are more accurate: Stanza ewt, trained on EWT alone, by 1.0-3.3 points, the default one by 3.3-4.9 and Stanza accurate, with a transformer, by 6.8-11.3 (without PUD, which these two have in their training data). At the same time enSyntax parses 30 thousand words per second in one thread together with the enMorph tags - 8-14 % faster than the spaCy models without a transformer, 5.6 times faster than UDPipe 1, 27 times faster than Stanza and 34 times faster than spaCy `en_core_web_trf` - loads in 0.04 s and needs 103 MB of memory, 4.6 times less than the smallest spaCy model.

## Quality { #quality }

The gold standard is the test parts of the [UD English EWT](https://github.com/UniversalDependencies/UD_English-EWT), [GUM](https://github.com/UniversalDependencies/UD_English-GUM), [PUD](https://github.com/UniversalDependencies/UD_English-PUD) and [GENTLE](https://github.com/UniversalDependencies/UD_English-GENTLE) treebanks from the UD 2.19 release: web texts, texts of many genres, sentences of news and Wikipedia, and eight unusual genres, from dictionary entries to poetry. The scores are those of the official [CoNLL 2018](https://universaldependencies.org/conll18/evaluation.html) evaluation script: UAS is the share of words with the right head, LAS - with the right head and relation (without its subtype); punctuation is counted. The treebanks follow different conventions, so systems should be compared on the same set rather than sets against each other.

What the models are trained on:

- enSyntax - the training parts of EWT and of the ten genres of GUM with open texts, and it parses in the conventions of EWT;
- Stanza (the `default` package) and Stanza accurate (`default_accurate`, with the electra-large transformer) - the training parts of EWT and of the whole GUM, and the test part of PUD;
- Stanza ewt (the `ewt` package) - EWT;
- UDPipe 1 - EWT of UD 2.5;
- spaCy `en_core_web_sm`, `en_core_web_md`, `en_core_web_lg` and the transformer model `en_core_web_trf` - OntoNotes 5 rather than UD treebanks, in the ClearNLP annotation.

The default models of Stanza have seen the sentences of PUD, so their scores on it, marked with an asterisk, are not a test; the best LAS of the other systems is in bold. GENTLE is new to all systems. UDPipe 2, a web service, and trankit are not compared.

The trees of spaCy are converted into UD before scoring: prepositions, copulas and conjunctions are attached as in UD and the relations are renamed. What its annotation does not mark cannot be restored, so the tables of this section give the lower bound of its quality; [Shared relations](#shared) compare only what both annotations have.

### Raw text { #raw }

Every system splits the text into sentences, tokens and words itself, as it works for the user; enSyntax does it with `parse_text` (anySeg and enMorph). UAS / LAS, %:

| System | EWT | GUM | PUD | GENTLE |
| :----- | --: | --: | --: | -----: |
| enSyntax | 86.89 / 84.42 | 88.46 / 85.87 | 87.05 / 84.57 | 77.99 / 73.27 |
| spaCy en_core_web_sm | 78.12 / 74.45 | 82.59 / 78.70 | 83.34 / 80.15 | 72.88 / 67.22 |
| spaCy en_core_web_md | 78.34 / 74.82 | 82.60 / 78.92 | 83.66 / 80.48 | 72.82 / 67.31 |
| spaCy en_core_web_lg | 78.63 / 75.22 | 82.92 / 79.25 | 83.56 / 80.57 | 72.48 / 67.22 |
| spaCy en_core_web_trf | 82.29 / 78.77 | 85.69 / 82.26 | 86.38 / 83.40 | 77.55 / 72.21 |
| Stanza | 89.71 / 87.69 | 91.49 / 89.65 | 92.61 / 91.35\* | 82.29 / 78.13 |
| Stanza ewt | 89.89 / 87.70 | 89.24 / 86.90 | 89.58 / **87.55** | 79.72 / 75.23 |
| Stanza accurate | 93.01 / **91.23** | 94.43 / **93.07** | 93.11 / 91.73\* | 87.98 / **84.59** |
| UDPipe 1 | 79.74 / 76.01 | 77.76 / 73.49 | 82.65 / 78.72 | 68.91 / 63.23 |

An error in the words or sentences carries over to the parse: from the gold words to raw text the systems lose 2.1-3.0 LAS points on EWT, 2.5-4.4 on GENTLE and no more than 1.1 on GUM and PUD. enSyntax loses the most on GENTLE, 4.4 points.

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
| spaCy en_core_web_sm | 81.47 / 77.43 | 82.96 / 78.81 | 83.57 / 80.30 | 77.05 / 70.13 |
| spaCy en_core_web_md | 81.63 / 77.78 | 82.90 / 79.02 | 83.79 / 80.55 | 76.80 / 70.13 |
| spaCy en_core_web_lg | 81.84 / 78.17 | 83.48 / 79.60 | 83.87 / 80.75 | 76.30 / 69.93 |
| spaCy en_core_web_trf | 85.32 / 81.53 | 86.55 / 82.90 | 86.85 / 83.72 | 82.34 / 75.46 |
| Stanza | 92.03 / 89.91 | 92.20 / 90.30 | 92.80 / 91.54\* | 85.61 / 81.07 |
| Stanza ewt | 92.31 / 90.05 | 90.44 / 87.98 | 90.03 / **87.98** | 83.43 / 78.28 |
| Stanza accurate | 95.26 / **93.40** | 95.22 / **93.82** | 93.23 / 91.84\* | 91.50 / **87.88** |
| UDPipe 1 | 81.92 / 78.09 | 78.89 / 74.48 | 83.31 / 79.37 | 72.84 / 65.70 |

### Shared relations { #shared }

The same parses of the gold words without punctuation, whose heads follow different rules, and without the relations the trees of spaCy do not have: `flat` of names, `list`, `fixed`, `vocative` and a few rare ones, together 1.5-3 % of the words. UAS / LAS, %:

| System | EWT | GUM | PUD | GENTLE |
| :----- | --: | --: | --: | -----: |
| enSyntax | 90.18 / 87.40 | 89.88 / 86.94 | 90.42 / 87.58 | 83.39 / 77.68 |
| spaCy en_core_web_sm | 85.18 / 80.83 | 86.07 / 81.60 | 88.33 / 84.67 | 79.30 / 71.78 |
| spaCy en_core_web_md | 85.43 / 81.21 | 85.94 / 81.78 | 88.52 / 84.87 | 79.02 / 71.79 |
| spaCy en_core_web_lg | 85.74 / 81.72 | 86.56 / 82.44 | 88.70 / 85.18 | 78.65 / 71.70 |
| spaCy en_core_web_trf | 89.49 / 85.43 | 89.74 / 85.92 | 91.81 / 88.33 | 84.83 / 77.62 |
| Stanza | 92.68 / 90.37 | 92.76 / 90.68 | 96.27 / 94.85\* | 86.33 / 81.11 |
| Stanza ewt | 92.91 / 90.55 | 91.50 / 88.85 | 93.50 / **91.18** | 84.09 / 78.28 |
| Stanza accurate | 95.86 / **93.97** | 95.83 / **94.30** | 96.87 / 95.31\* | 92.18 / **88.06** |
| UDPipe 1 | 85.82 / 81.63 | 83.50 / 78.69 | 85.58 / 81.13 | 76.86 / 68.97 |

Here spaCy `en_core_web_trf` is close to enSyntax: 2.0 LAS points behind on EWT and 1.0 on GUM, level on GENTLE and 0.8 ahead on PUD, and its heads are right more often on PUD and GENTLE. The spaCy models without a transformer are 2.4-6.6 points behind enSyntax.

## Speed { #speed }

Parsing the gold words of EWT test (25,094 words) in one thread without loading; enSyntax together with the enMorph tags. Loading is the import and the creation of the parser with the parse of the first sentence; memory is the peak of the process.

| System | Words/s | Loading, s | Memory, MB |
| :----- | ------: | ---------: | ---------: |
| enSyntax | **29,717** | **0.04** | **103** |
| spaCy en_core_web_sm | 27,557 | 1.51 | 480 |
| spaCy en_core_web_md | 26,109 | 1.61 | 720 |
| spaCy en_core_web_lg | 26,375 | 1.73 | 1,090 |
| spaCy en_core_web_trf | 866 | 2.15 | 3,858 |
| Stanza | 1,083 | 2.24 | 8,001 |
| Stanza ewt | 1,093 | 2.14 | 6,680 |
| Stanza accurate | 127 | 4.43 | 8,962 |
| UDPipe 1 | 5,317 | 0.66 | 198 |

spaCy gets the words as a ready `Doc`, enSyntax as an anySeg document, and both tag them before parsing. The systems were measured in turn in three rounds, and the table has the fastest one and the shortest loading; the speeds of the rounds of a system differ by no more than 6 %. The computer is an Apple M3 Pro with macOS 26 and other applications running: the 1-minute load average was below 4 before every measurement. Stanza accurate was measured on the first 5,003 words, so its memory does not compare with the others, which got the whole set in one call.

Models with a transformer are slower on EWT, where the sentences are shorter and vary more in length: on the gold words of PUD spaCy `en_core_web_trf` parses 1,761 words per second and Stanza accurate 256 (the first 5,021 words), while the speed of enSyntax is almost the same, 30,713.

## How to reproduce { #reproduce }

The script [`scripts/compare.py`](https://github.com/SergeyShk/enSyntax/blob/master/scripts/compare.py) downloads the test parts of the treebanks, the CoNLL 2018 evaluation script and the models of the other systems with their SHA-256 checked (the Stanza models with its own downloader, then the checksums of their files), parses the sets with every system and computes the scores, measures speed, loading and memory in a separate process for every system, and writes the tables. The raw text of a set is the text of its sentences by paragraphs. The trees of spaCy are converted by [`scripts/clearnlp.py`](https://github.com/SergeyShk/enSyntax/blob/master/scripts/clearnlp.py). The versions of the packages are pinned in `scripts/compare.py.lock`; enSyntax comes from a wheel built from the repository, and enMorph and anySeg are pinned in the command (their versions go into the results):

``` bash
rm -rf target/compare/wheels
uvx maturin@1.15.0 build --release --locked -o target/compare/wheels
uvx uv@0.13.5 run --with target/compare/wheels/ensyntax-*.whl --with enmorph==0.1.0 --with anyseg==0.7.0 \
    scripts/compare.py target/compare
```

Versions: Python 3.11, enMorph 0.1.0, anySeg 0.7.0, spaCy 3.8.21 with the models 3.8.0 without NER, Stanza 1.15.1 with its models 1.15.0 on the CPU (torch 2.15.0, transformers 5.27.1), UDPipe 1.4.0.1 with the `english-ewt-ud-2.5-191206` model.
