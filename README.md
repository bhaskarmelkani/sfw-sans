# Sans Tacos

A font that masks swear words in English and Spanish while the text is drawn.
No script and no server: set the font on an element and the masking happens inside
the browser's text shaper. In Spain, *tacos* are swear words.

Version 0.1, built 24 Dec 2026. Start with `demo/index.html`.

## Use it

```css
@font-face {
  font-family: "Sans Tacos";
  src: url("SansTacos-Regular.woff2") format("woff2");
}
.reviews { font-family: "Sans Tacos", sans-serif; }
```

| CSS | What flagged words look like |
|---|---|
| (default) | a solid bar |
| `font-feature-settings: "ss01"` | underlined, amber for mild and red for strong |
| `font-feature-settings: "ss02"` | only the strong tier is hidden |
| `font-feature-settings: "ss03"` | comic-strip symbols |
| `font-feature-settings: "calt" 0` | nothing happens |

For dark backgrounds add
`@font-palette-values --dark { font-family: "Sans Tacos"; base-palette: 1; }` and `font-palette: --dark`.

## What is in the folder

| Path | What it is |
|---|---|
| `lexicon/profanity.txt` | 333 word forms with family, tier and language. Edit this to add or remove words. |
| `lexicon/context.txt` | 229 neighbour words in 12 classes (you, madre, idiot, good ...). |
| `lexicon/allow.txt` | Phrases that must stay readable (spotted dick, Dick + surname). |
| `data/train.txt` | 232 seed sentences with 232 labelled swear words. 185 of them fall in the families the tier model decides. |
| `data/test.txt` | 142 held-out sentences: plain, evasive spellings and clean text, per language. |
| `src/train_tiers.py` | Trains the tier model and writes it out as a rule table. |
| `src/build_font.py` | The compiler: glyphs, OpenType rules, colour layers, feature switches. |
| `src/shape.py` | Runs text through the font with HarfBuzz. `python3 src/shape.py "some text"` |
| `src/evaluate.py`, `src/scan_wordlists.py` | The two tests. |
| `src/make_demo.py`, `demo/` | The try-it page. |
| `build/` | Fonts (`.ttf`, `.woff2`), `features.fea` (the generated rules), `tier_table.json`, reports. |
| `base/` | DM Sans, the typeface this is built on. |

Rebuild everything with `pip install -r requirements.txt` and `./build.sh`.

## How it works

Every step is an OpenType substitution inside the `calt` feature.

1. **REP** marks stretched letters. `fuuuck` becomes `f u u.dbl u.rep c k`. The marked glyphs look
   the same and are flagged as marks, so later steps can skip them.
2. **CTX** tags the first or last letter of context words, so the next step can ask
   "is the word before this one *you*?" by looking at a single glyph.
3. **DETECT** matches each word form as a sequence of glyph classes. A class holds every way to
   write one letter: both cases, accents, digits and symbols (`a`, `A`, `á`, `4`, `@`) and, inside a
   word, wildcards such as `*`. A match swaps each letter for a tagged copy: `.m` (mild) or `.a` (strong).
4. **PREFIX** and **SPREAD** handle stems (`fuck...`, `mierd...`) and carry the tag across the rest of the word.
5. **CLEAN** turns every helper glyph back into the plain letter. Clean text ends up glyph-for-glyph
   identical to the base font.

Tagged glyphs draw a bar. The `ss01`, `ss02` and `ss03` switches swap them for other drawings.
The compiled font has 4,896 contextual rules and 2,083 glyphs. The web font is 102 KB.

## What is trained and what is not

Deciding **whether** a word is masked is rules: the lexicon plus the allowlist. That part is
auditable and nothing learned can switch a mask off.

Deciding the **tier** (mild or strong) is a small trained model, for the six families where
context matters. It is a logistic regression with 558 weights over three inputs: the word's
family, the class of the word before it and the class of the word after it. Because every
input is discrete, `train_tiers.py` evaluates the model on all 432 combinations and writes the
answers to `build/tier_table.json`. The compiler turns that table into rules. That is the whole
"model in a font" loop: label, train, enumerate, compile.

The training sentences were written and labelled by Claude. They are a seed. The model is only as
good as those 185 examples, so the next step is real, labelled text.

## Test results

`build/test_report.md`: on the 142 held-out sentences the font caught 93 of 94 swear words with no
false alarms, and got the tier right on 92 of the 93. `build/scan_report.md`: across the 100,000 most
common words in each language it masked nothing outside the lexicon.

Read those numbers with care. The same author wrote the lexicon and the test sentences, so they show
that the compiler does what the lexicon says. They do not show how it does on real reviews.

## Known gaps

- Only checked with HarfBuzz (Chrome, Firefox, Android). Safari and iOS shape text with CoreText,
  Word with DirectWrite. Neither has been tested.
- It changes pixels only. Copy, search and screen readers get the original text.
- Context is one word on each side, on the same line. "what a load of crap" comes out strong
  because the model only sees "of". "eres un puto inútil" comes out mild.
- Swearing inside a word ("absofuckinglutely") and respellings ("mothafucka") are missed.
- Names are handled by one rule: "Dick" followed by a capitalised word. "Dick, come here" is masked.
- Some words depend on the country. "polla" is masked (Spain). "concha", "pinche", "huevos", "pollo",
  "cono" are left alone because they are food or everyday words.
- A self-censored blank such as "m____a" can match a listed word of that shape.
- English and Spanish only. No Catalan, no other scripts.

## Licence

The fonts are a modified version of DM Sans and stay under the SIL Open Font License 1.1 (`OFL.txt`).
