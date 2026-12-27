//! The form of a word for the vocabulary of the model

/// Form for the vocabulary of the model: lowercase letters, as enMorph reads a word - without
/// invisible characters, with the hyphen-minus for a hyphen of Unicode, the letters of a ligature
/// (U+FB01 is `fi`), a combining mark joined to its letter (`e` + U+0301 is `é`, and so is the
/// dotless `ı` that a PDF of LaTeX gives an `i` with a mark) and the straight apostrophe for a
/// typographic one in a word (`don’t` is `don't`), while a quotation mark alone stays
pub(crate) fn normalize(form: &str) -> String {
    if form.is_ascii() || !form.chars().any(changes) {
        return form.to_lowercase();
    }
    let in_word = form.chars().any(char::is_alphanumeric);
    let mut out = String::with_capacity(form.len());
    for c in form.chars() {
        if is_invisible(c) {
            continue;
        }
        if is_hyphen(c) {
            out.push('-');
            continue;
        }
        if in_word && is_apostrophe(c) {
            out.push('\'');
            continue;
        }
        if let Some(letters) = ligature(c) {
            out.push_str(letters);
            continue;
        }
        match out.chars().next_back().and_then(|last| combined(last, c)) {
            Some(joined) => {
                out.pop();
                out.push(joined);
            }
            None => out.push(c),
        }
    }
    out.to_lowercase()
}

/// A character that the form loses or that changes: an invisible one, a hyphen of Unicode, a
/// typographic apostrophe, a ligature or a combining mark
fn changes(c: char) -> bool {
    is_invisible(c) || is_hyphen(c) || is_apostrophe(c) || ligature(c).is_some() || is_mark(c)
}

/// Soft hyphen, zero width characters, marks of the direction of text, invisible operators, the
/// combining grapheme joiner and the byte order mark
fn is_invisible(c: char) -> bool {
    matches!(
        c,
        '\u{AD}'
            | '\u{34F}'
            | '\u{200B}'..='\u{200F}'
            | '\u{202A}'..='\u{202E}'
            | '\u{2060}'..='\u{2064}'
            | '\u{2066}'..='\u{2069}'
            | '\u{FEFF}'
    )
}

/// The hyphen and the non-breaking hyphen of Unicode
fn is_hyphen(c: char) -> bool {
    matches!(c, '\u{2010}' | '\u{2011}')
}

/// The right and the left single quotation marks, which texts have for the apostrophe
fn is_apostrophe(c: char) -> bool {
    matches!(c, '\u{2019}' | '\u{2018}')
}

/// The letters of a Latin ligature of Unicode, which text taken from a PDF often has
fn ligature(c: char) -> Option<&'static str> {
    match c {
        '\u{FB00}' => Some("ff"),
        '\u{FB01}' => Some("fi"),
        '\u{FB02}' => Some("fl"),
        '\u{FB03}' => Some("ffi"),
        '\u{FB04}' => Some("ffl"),
        '\u{FB05}' | '\u{FB06}' => Some("st"),
        _ => None,
    }
}

/// Combining marks, the letters that take each and the letters they make in the same order: the
/// letters of Latin-1 with a mark
const MARKED: [(char, &str, &str); 7] = [
    ('\u{300}', "aeiouıAEIOU", "àèìòùìÀÈÌÒÙ"),
    ('\u{301}', "aeiouyıAEIOUY", "áéíóúýíÁÉÍÓÚÝ"),
    ('\u{302}', "aeiouıAEIOU", "âêîôûîÂÊÎÔÛ"),
    ('\u{303}', "anoANO", "ãñõÃÑÕ"),
    ('\u{308}', "aeiouyıAEIOUY", "äëïöüÿïÄËÏÖÜŸ"),
    ('\u{30A}', "aA", "åÅ"),
    ('\u{327}', "cC", "çÇ"),
];

/// Whether a character is a combining mark of `MARKED`
fn is_mark(c: char) -> bool {
    MARKED.iter().any(|&(mark, ..)| mark == c)
}

/// The letter of a base and a combining mark
fn combined(base: char, mark: char) -> Option<char> {
    let &(_, bases, letters) = MARKED.iter().find(|&&(known, ..)| known == mark)?;
    let at = bases.chars().position(|letter| letter == base)?;
    letters.chars().nth(at)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn normalize_lowercases() {
        assert_eq!(normalize("HOUSE"), "house");
        assert_eq!(normalize("Zoë"), "zoë");
    }

    #[test]
    fn normalize_reads_as_enmorph() {
        // Combining marks after the letter, also in capitals
        assert_eq!(normalize("cafe\u{301}"), "café");
        assert_eq!(normalize("CAFE\u{301}"), "café");
        assert_eq!(normalize("nai\u{308}ve"), "naïve");
        assert_eq!(normalize("fac\u{327}ade"), "façade");
        // Invisible characters, hyphens and ligatures
        assert_eq!(normalize("co\u{AD}operate"), "cooperate");
        assert_eq!(normalize("\u{FEFF}The\u{200B}"), "the");
        assert_eq!(normalize("x\u{2011}ray"), "x-ray");
        assert_eq!(normalize("\u{FB01}ne"), "fine");
        // The dotless i with a mark of a PDF of LaTeX
        assert_eq!(normalize("na\u{131}\u{308}ve"), "naïve");
        // A typographic apostrophe in a word is the straight one, a quotation mark alone stays
        assert_eq!(normalize("n\u{2019}t"), "n't");
        assert_eq!(normalize("\u{2018}90s"), "'90s");
        assert_eq!(normalize("\u{2019}"), "\u{2019}");
        // A mark on a letter that does not take it and a lone mark stay
        assert_eq!(normalize("hous\u{301}e"), "hous\u{301}e");
        assert_eq!(normalize("\u{301}a"), "\u{301}a");
        assert_eq!(normalize("\u{AD}"), "");
    }
}
