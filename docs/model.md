# Model

The package model is built into the extension module: no weights file is needed, and `Parser()` loads it in about 5 ms. Quality and speed compared with other parsers are on the [Comparison](comparison.md) page.

## Architecture { #architecture }

- **Word input** - the form and the lemma in lowercase, the endings of 1 to 4 letters, the UD part of speech and the features; the lemma, the part of speech and the features are those enMorph gives in context.
- **Encoder** - a bidirectional LSTM, two layers of 128 per direction: every word sees the whole sentence.
- **Heads** - a biaffine score of every pair "word - head candidate" and the tree with the highest sum of scores and one root (the Chu - Liu - Edmonds algorithm), so non-projective trees are possible too. The markers in chains of possessives (`John's mother's house`) are then corrected by a [rule](parser.md#tree).
- **Relations** - a linear score of the pair "dependent - head" for 51 UD relations with subtypes.
- **Treebank** - in training a word also has the marker of the treebank of its sentence, so the conventions of EWT and GUM do not mix. The package model parses every text as EWT.
- **Weights** - 2.5 million parameters in int8; the file is 3.0 MB with the vocabularies of forms, lemmas and endings.

![The model: the word input, the BiLSTM encoder, the head and relation scores and the tree, with the real sizes](img/model.svg)

## Choosing the head { #heads }

For every word the model gives a probability to each head candidate: the other words of the sentence and the root. In `I saw the girl with the telescope.` the head of `telescope` is not certain: `saw` - the telescope is the instrument of seeing, `obl` - gets 0.79, and `girl` - the girl has the telescope, `nmod` - gets 0.21; every other word has its head with a probability of 1.00. The tree takes the most probable heads unless they make a cycle or several roots; then the best tree with one root is found. The probabilities are returned with `probs=True` (see [Probabilities](parser.md#probs)).

![The probabilities of the head candidates of every word of “I saw the girl with the telescope.”](img/heads.svg)

## Training { #training }

The model is trained on the training parts of the treebanks [UD English EWT](https://github.com/UniversalDependencies/UD_English-EWT) and [UD English GUM](https://github.com/UniversalDependencies/UD_English-GUM) of the UD 2.19 release: 205 thousand words of web texts in EWT and 136 thousand words of the ten genres of GUM with open texts - academic articles, biographies, conversations, court hearings, interviews, news, speeches, textbooks, vlogs and travel guides. The words are those of the treebanks, and their lemmas, parts of speech and features are given by enMorph 0.1 in context, so the model learns on the tags the user has rather than on the gold ones. To make the parser robust to tagging errors, 5 % of the ambiguous words get another analysis of enMorph, and a part of the forms, lemmas and features is hidden.

The training point is chosen by LAS on EWT dev, and GUM dev, the same ten genres, is a control: the package model has 86.74 on EWT dev and 87.24 on these genres of GUM dev (`parser.sources["dev_las"]`).

`make model` reproduces the training: `scripts/export_ud.py` downloads the treebanks and checks their SHA-256, and `scripts/train.py` with pinned package versions trains the model and writes the weights to `data/en-syntax.bin`. On MPS and GPU training is non-deterministic: a rerun gives close but not the same weights.

## Quality { #quality }

LAS on the test parts of the UD 2.19 treebanks (the CoNLL 2018 evaluation script, punctuation included), %:

| Input | EWT | GUM | PUD | GENTLE |
| :---- | --: | --: | --: | -----: |
| Text through anySeg and enMorph | 84.42 | 85.87 | 84.57 | 73.26 |
| Gold words with enMorph tags | 86.75 | 86.55 | 84.63 | 77.66 |

The first line is what `parse_text` and the command give for raw text; the second leaves out the errors of the segmenter. EWT and GUM are the treebanks of the training, though five of the genres of GUM test - essays, fiction, letters, podcasts and how-to guides - are new to the model. PUD (sentences of news and Wikipedia) and GENTLE (eight unusual genres, from dictionary entries to poetry) are not in the training.

## Conventions { #conventions }

The relations follow the [Universal Dependencies](https://universaldependencies.org/u/dep/) guidelines and the conventions of EWT. The recipient without a preposition is `iobj` (`He told me a story.`), with one - `obl` (`I sent a letter to my mother.`). A particle of a phrasal verb is `compound:prt` (`She took off her shoes.`), an adverb of direction `advmod` (`He came out.`). A title before a name is `nmod:desc` (`Mr. Smith`), the second part of a name `flat` (`Angela Merkel`). An adverbial without a preposition is `obl:unmarked` (`He arrived last week.`).

Most errors are in the attachment of prepositional phrases: on EWT dev the model gives `nmod` for 9 % of the words with `obl`, and `obl` for 10 % of the words with `nmod`. The relations between loosely connected parts of web texts are found worst: on EWT dev the model finds 49 % of `parataxis`, 52 % of `appos` and 38 % of `list`. Garden-path sentences are parsed by their first reading: in `The man I met left.` the word `left` becomes an adverb.

## Custom model { #custom }

`Parser(path)` loads a model from a file of the enSyntax format - for example, one trained by `scripts/train.py` on other data. The file is checked on loading: the signature, the format version, the checksum and the sizes of all weights. How the model was trained is in `parser.sources`, its relations in `parser.relations`.

## License { #license }

The model is trained on EWT under the CC BY-SA 4.0 license and on the genres of GUM with open texts (CC BY, CC BY-SA and the public domain), and is distributed under the [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) license ([LICENSE-MODEL.txt](https://github.com/SergeyShk/enSyntax/blob/master/LICENSE-MODEL.txt)); the enSyntax code is under the MIT license.
