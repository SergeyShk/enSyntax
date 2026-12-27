# The ensyntax command

``` bash
ensyntax [options] [file ...]
```

The command parses text from files or the standard input and writes [CoNLL-U](https://universaldependencies.org/format.html): for every word its lemma, part of speech and features, its head and its [Universal Dependencies](https://universaldependencies.org/) relation. It is installed with the package (`pip install ensyntax`) and also runs as `python -m ensyntax`. The [anySeg](https://sergeyshk.github.io/anySeg/) segmenter splits the text into sentences, tokens and their words, and the [enMorph](https://sergeyshk.github.io/enMorph/) morphological analyzer gives the lemmas, parts of speech and features, so the result is that of [`parse_text`](parser.md#parse_text).

``` bash
echo "My mother washes the clothes." | ensyntax
```

```
# newdoc
# newpar
# sent_id = 1
# text = My mother washes the clothes.
1	My	my	PRON	_	Case=Gen|Number=Sing|Person=1|Poss=Yes|PronType=Prs	2	nmod:poss	_	_
2	mother	mother	NOUN	_	Number=Sing	3	nsubj	_	_
3	washes	wash	VERB	_	Mood=Ind|Number=Sing|Person=3|Tense=Pres|VerbForm=Fin	0	root	_	_
4	the	the	DET	_	Definite=Def|PronType=Art	5	det	_	_
5	clothes	clothes	NOUN	_	Number=Ptan	3	obj	_	SpaceAfter=No
6	.	.	PUNCT	_	_	3	punct	_	_
```

## Options { #options }

| Option | Default | Description |
| :----- | :------ | :---------- |
| `-i`, `--input` | `text` | [Input](#input): `text`, `conllu` |
| `-m`, `--model` | the package model | An enSyntax model file, as in [`Parser(path)`](parser.md#parameters) |
| `-o`, `--output` | the standard output | The result file; `-` is the standard output |
| `--probs` | | Add the [probabilities](parser.md#probs) of the head and the relation to the MISC of the words: `HeadProb` and `DeprelProb` |
| `-h`, `--help` | | Show the help |
| `-V`, `--version` | | Show the versions of enSyntax, anySeg and enMorph |

Files are read one after another; without files and in place of `-` the standard input is read. The input is in UTF-8. Invalid bytes before the first valid line with characters outside ASCII mean another encoding (Latin-1, cp1252, UTF-16): this is an error that stops parsing of the file. After such a line only the line with invalid bytes is damaged: it is parsed with U+FFFD in their place. An option value is written separately or attached: `-i conllu`, `-iconllu`, `--input=conllu`; a file name starting with a hyphen goes after `--`. The result is written as soon as a blank line or the end of the input closes a paragraph of text or a sentence of CoNLL-U, so the command can be kept open and fed text paragraph by paragraph.

In Windows PowerShell 5.1 the `>` redirection and a pipeline (`Get-Content text.txt | ensyntax`) corrupt characters outside ASCII, such as typographic quotes: pass the file as an argument and write the result with the `-o` option (in PowerShell 7 they work too). Text passed with `echo` in cmd comes in the console encoding: run `chcp 65001` first.

## Input { #input }

- `text` - text: a blank line ends a paragraph. The anySeg segmenter finds the tokens, their words and the sentences following the conventions of Universal Dependencies that the models are trained on: `don't` is `do` + `n't`, `dog's` is `dog` + `'s`. A sentence may go across a line break. A paragraph longer than 256 KiB is parsed in pieces that end at a sentence boundary, so memory does not grow with the length of the input; a sentence longer than 256 KiB is cut.
- `conllu` - [CoNLL-U](https://universaldependencies.org/format.html) with lemmas (LEMMA), parts of speech (UPOS) and features (FEATS): the HEAD and DEPREL columns are filled, and the other columns, the comments, multiword tokens and empty nodes stay as they are. A part of speech is one of the 17 UD parts of speech in capitals. A sentence where no word has a part of speech goes through enMorph first, and a word without a lemma (`_`) is parsed as by [`parse`](parser.md#parse) without a lemma. A wrong sentence is written as it is, unparsed, with a message that gives its line, and parsing goes on.

``` bash
printf '1\tShe\t_\tPRON\t_\tCase=Nom|Person=3\t_\t_\t_\t_\n2\tsleeps\t_\tVERB\t_\tMood=Ind|Person=3\t_\t_\t_\t_\n' | ensyntax -i conllu
```

```
1	She	_	PRON	_	Case=Nom|Person=3	2	nsubj	_	_
2	sleeps	_	VERB	_	Mood=Ind|Person=3	0	root	_	_
```

The better the tags, the better the parse: with the gold lemmas, parts of speech and features of the treebanks in place of those of enMorph LAS on the gold words of EWT dev is 89.65 instead of 86.74. To replace the morphology of a CoNLL-U file with that of enMorph and parse it, pipe the commands:

``` bash
enmorph -i conllu -f conllu gold.conllu | ensyntax -i conllu > parsed.conllu
```

## Output { #output }

CoNLL-U as anySeg writes it. For the `text` input a file starts with the comment `newdoc`, a paragraph with `newpar`, and a sentence has the comments `sent_id` (numbered across all the files) and `text`; MISC has `SpaceAfter=No` on a token with no space after it and `SpacesAfter` where the space is not a single one. A multiword token is a line with the range of its words (`2-3`) and its form, followed by the lines of its words, which have the heads and the relations. With `--probs` the MISC of every word ends with the probabilities, four digits after the point:

``` bash
echo "I saw the girl with the telescope." | ensyntax --probs
```

```
# newdoc
# newpar
# sent_id = 1
# text = I saw the girl with the telescope.
1	I	I	PRON	_	Case=Nom|Number=Sing|Person=1|PronType=Prs	2	nsubj	_	HeadProb=1.0000|DeprelProb=1.0000
2	saw	see	VERB	_	Mood=Ind|Number=Sing|Person=1|Tense=Past|VerbForm=Fin	0	root	_	HeadProb=1.0000|DeprelProb=1.0000
3	the	the	DET	_	Definite=Def|PronType=Art	4	det	_	HeadProb=1.0000|DeprelProb=1.0000
4	girl	girl	NOUN	_	Number=Sing	2	obj	_	HeadProb=1.0000|DeprelProb=0.9999
5	with	with	ADP	_	_	7	case	_	HeadProb=1.0000|DeprelProb=1.0000
6	the	the	DET	_	Definite=Def|PronType=Art	7	det	_	HeadProb=1.0000|DeprelProb=1.0000
7	telescope	telescope	NOUN	_	Number=Sing	2	obl	_	SpaceAfter=No|HeadProb=0.7900|DeprelProb=0.9999
8	.	.	PUNCT	_	_	2	punct	_	HeadProb=1.0000|DeprelProb=1.0000
```

## Exit codes { #exit-codes }

| Code | When |
| :--- | :--- |
| 0 | Success, including when the output is closed before the end (<code>ensyntax text.txt &#124; head</code>) |
| 1 | An input file is missing, cannot be read or is not in UTF-8, a line is not in UTF-8 (it is parsed with U+FFFD), a CoNLL-U sentence is wrong or a part of speech is unknown (the sentence is written as it is); the other sentences and files are parsed |
| 1 | The model cannot be read, the output file cannot be created, the standard output is closed, or the output goes to an input file or the model file; nothing is parsed |
| 1 | A write error; parsing stops |
| 2 | Invalid options |

Error messages go to the standard error with the file and the line:

``` bash
printf '1\tShe\t_\tPRON\t_\t_\t_\t_\t_\t_\n2\tsleeps\t_\t_\t_\t_\t_\t_\t_\t_\n' | ensyntax -i conllu
```

```
ensyntax: -: line 2: the word has no part of speech, while other words of the sentence do
```
