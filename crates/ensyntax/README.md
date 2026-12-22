# ensyntax

Fast English dependency parser written in Rust, the core of the
[enSyntax](https://github.com/SergeyShk/enSyntax) library for Python: the head and the
[Universal Dependencies](https://universaldependencies.org/) relation of every word of a sentence.

- The input is the words of a sentence with their UD part of speech, features and lemma, for example from the
  morphological analyzer [enMorph](https://crates.io/crates/enmorph); the output is the number of the head of every word
  (0 for the root) and its relation.
- The model is a BiLSTM over the words, their lemmas, endings and tags; the heads come from a biaffine score and the tree of the
  maximum weight with one root (non-projective trees too), the relations from the pair "dependent - head". A rule then
  corrects chains of possessives: in `John's mother's house` the second `'s` goes to `mother`, with a low `head_prob`. In degenerate
  sentences (more than 16 cycles or 8 root candidates among the best heads) and in sentences longer than 160 words the
  tree is assembled faster: the extra roots and the nodes of cycles are attached to the best root; in long sentences the
  head is looked for among 32 words on each side and the root, and the time grows linearly with the length.
- The part of speech is one of the 17 UD parts of speech in capitals (an unknown one is parsed as `X`), the features are
  in the CoNLL-U notation, the lemma is given by `Word::with_lemma` (a word without it is parsed as one with a lemma
  unknown to the model). A `Relation` has the head, the relation, its number in `Parser::relations` and the
  probabilities of the head and the relation by the model (`head_prob`, `deprel_prob`); `Parser::checksum` is the CRC32
  of the model.
- Sentences of close length are parsed four at once: `Parser::parse_many`.

## Installation

```toml
[dependencies]
ensyntax = "0.1"
```

The model is not part of the crate: the parser reads it from a file. The model of version 0.1 is the file
[`data/en-syntax.bin`](https://github.com/SergeyShk/enSyntax/raw/0.1.0/data/en-syntax.bin) of the repository at the tag
0.1.0, trained on the treebanks UD English EWT and GUM (CC BY-SA 4.0,
[LICENSE-MODEL.txt](https://github.com/SergeyShk/enSyntax/blob/0.1.0/LICENSE-MODEL.txt)) with the lemmas and tags of
enMorph 0.1.

## Example

```rust,no_run
use ensyntax::{Parser, Word};

fn main() -> Result<(), ensyntax::Error> {
    let parser = Parser::from_path("en-syntax.bin")?;
    let words = [
        Word::new("The", "DET", "Definite=Def|PronType=Art").with_lemma("the"),
        Word::new("girl", "NOUN", "Number=Sing").with_lemma("girl"),
        Word::new("reads", "VERB", "Mood=Ind|Number=Sing|Person=3|Tense=Pres|VerbForm=Fin").with_lemma("read"),
        Word::new("a", "DET", "Definite=Ind|PronType=Art").with_lemma("a"),
        Word::new("book", "NOUN", "Number=Sing").with_lemma("book"),
        Word::new(".", "PUNCT", "_").with_lemma("."),
    ];
    for (word, relation) in words.iter().zip(parser.parse(&words)) {
        println!("{} -> {} {}", word.form, relation.head, relation.deprel);
    }
    Ok(())
}
```

From text, the segmenter [anySeg](https://crates.io/crates/anyseg) and enMorph give the words, with the feature
`anyseg` of enMorph:

```toml
[dependencies]
enmorph = { version = "0.1", features = ["anyseg"] }
```

```rust,ignore
use enmorph::Dictionary;
use enmorph::anyseg::{Column, Segmenter};
use ensyntax::{Parser, Word};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let dictionary = Dictionary::bundled()?;
    let parser = Parser::from_path("en-syntax.bin")?;
    let mut document = Segmenter::new("en")?.segment("Cats don't bark. The girl reads a book.");
    dictionary.annotate(&mut document)?;
    let word = |at| {
        let column = |name| document.column(name, at);
        let upos = column(Column::Upos).unwrap_or("X");
        let feats = column(Column::Feats).unwrap_or("_");
        let word = Word::new(document.form(at), upos, feats);
        column(Column::Lemma).map_or(word, |lemma| word.with_lemma(lemma))
    };
    let sentences: Vec<Vec<Word<'_>>> = (0..document.sentence_count())
        .map(|number| document.sentence(number).words.map(word).collect())
        .collect();
    for (words, relations) in sentences.iter().zip(parser.parse_many(&sentences)) {
        for (word, relation) in words.iter().zip(relations) {
            println!("{} -> {} {}", word.form, relation.head, relation.deprel);
        }
    }
    Ok(())
}
```

The model is loaded and checked on every call of `Parser::from_path` and `Parser::from_bytes`: create the parser once
and parse all the text with it, from several threads too.

## Model file

The header is the signature `ENSYNTAX`, the format version and the CRC32 of the rest of the file; then come entries by
name: lists of strings, matrices of f32 or of int8 by rows with a scale per row, numbers. A file of another format
version, a damaged one or one with weights of disagreeing sizes is not loaded: `Error::Format`.

## License

The code is distributed under the [MIT](https://github.com/SergeyShk/enSyntax/blob/master/LICENSE.txt) license.
