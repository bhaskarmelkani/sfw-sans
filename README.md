# SFW Sans

A font that masks swear words in English and Spanish while the text is drawn.
No script and no server: set the font on an element and the masking happens inside
the browser's text shaper. The text in the page is never changed.

Version 0.2. Start with `demo/index.html`.

## Use it

```css
@font-face {
  font-family: "SFW Sans";
  src: url("SFWSans-Regular.woff2") format("woff2");
  font-weight: 400;
  font-display: block;
}
.reviews { font-family: "SFW Sans", system-ui, sans-serif; }
```

Add a second `@font-face` with `SFWSans-Bold.woff2` and `font-weight: 700` if the text can be bold.
Without it the browser fakes bold from Regular, which still masks.

| CSS | What flagged words look like |
|---|---|
| (default) | asterisks, one per letter: `****` |
| `font-feature-settings: "ss01"` | underlined, amber for mild and red for strong |
| `font-feature-settings: "ss02"` | only the strong tier is hidden |
| `font-feature-settings: "ss03"` | comic-strip symbols |
| `font-feature-settings: "ss04"` | strict: also hides words that are only sometimes rude (prick, bloody, pito, concha) |
| `font-feature-settings: "ss05"` | off: everything is drawn as typed |
| `font-feature-settings: "ss06"` | solid bars instead of asterisks, each as wide as the letter it covers |

The switches combine: `"ss01", "ss02"` underlines strong words and leaves mild ones alone.

Masking is on by default and survives the CSS that usually turns font features off:
`letter-spacing`, `font-variant-ligatures: none`, `font-variant: none`,
`text-rendering: optimizeSpeed` and `"calt" 0`. The rules are registered under the required
features `ccmp` and `rclt` as well as `calt`. Use `"ss05"` to turn masking off: in our test
CoreText (Safari's engine) kept masking even with all three features switched off.

The underline colours come from the font's colour palette. For dark backgrounds add
`@font-palette-values --dark { font-family: "SFW Sans"; base-palette: 1; }` and `font-palette: --dark`,
or set your own with `override-colors: 0 <mild>, 1 <strong>`.

Load the font before the text shows. Until the file arrives the fallback font draws everything.
`<link rel="preload" as="font" type="font/woff2" crossorigin>` plus `font-display: block` keeps that window short.

## Share the demo

`demo/` is a complete static site with both web fonts and local assets. `vercel.json` points Vercel at it:

```sh
npx vercel          # preview
npx vercel --prod   # publish
```

Edit the page template in `src/demo.html` and run `python3 src/make_demo.py` to refresh
`demo/index.html` from the build reports. The stylesheet and scripts live directly in `demo/`.

`og:image` in `src/demo.html` is the full URL of `og.png` on sfw-sans.vercel.app, because link
previews need an absolute address. Change it if you host the demo somewhere else.

## What is in the folder

| Path | What it is |
|---|---|
| `lexicon/profanity.txt` | 1,117 word forms (558 English, 559 Spanish; 95 of them strict-only) with family, tier and language. Edit this to add or remove words. The header explains the syntax. |
| `lexicon/phrases.txt` | Words masked only inside a phrase: `hasta los [huevos]`, `total [prick]`. |
| `lexicon/allow.txt` | Words and phrases that must stay readable: `[shitake]`, `spotted [dick]`, `[pinche] de cocina`. |
| `lexicon/context.txt` | 229 neighbour words in 12 classes (you, madre, idiot, good ...) for the mild/strong decision. |
| `data/train.txt` | 232 seed sentences for the tier model. |
| `data/test.txt` | 142 sentences written together with the first lexicon: plain, evasive spellings and clean text. |
| `data/blind_dev.txt` | 660 sentences written by authors who never saw the lexicon. Used for tuning. |
| `data/blind_holdout.txt` | 657 more from the same authors. **Never tune on this file and do not read its misses.** It is the only honest number. |
| `src/rules.py` | What a lexicon form matches, written once: used by the compiler and by a plain-Python reference matcher. |
| `src/build_font.py` | The compiler: glyphs, OpenType rules, colour layers, feature switches. |
| `src/train_tiers.py` | Trains the tier model and writes it out as a rule table. |
| `src/shape.py` | Runs text through the font. `python3 src/shape.py "some text"` (HarfBuzz) or `--coretext` (Safari's engine, macOS only). |
| `src/evaluate.py` | Scores labelled sentences. `--holdout` for the holdout set, `--engine coretext` for Safari's engine. |
| `src/scan_wordlists.py` | Shapes the 100,000 most common words per language and lists every one that gets masked. |
| `src/make_demo.py`, `demo/` | The page for trying and sharing the font. |
| `tests/render/modes.html` | A page to open in a real browser after a build: every mode, and the CSS that must not break masking. |
| `build/` | Fonts (`.ttf`, `.woff2`), `features.fea` (the generated rules), `tier_table.json`, reports. |
| `base/` | DM Sans, the typeface this is built on. |

Rebuild everything:

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
./build.sh            # ./build.sh quick skips the word-list scan, which takes about eight minutes
.venv/bin/python src/evaluate.py --holdout   # only when you want the honest number
```

## Adding words

1. Put the word in `lexicon/profanity.txt`. If it is an ordinary word somewhere (food, a name, an
   animal), do not add it there: add the unambiguous phrase to `lexicon/phrases.txt`, and put the
   bare word under the strict flag `x`.
2. Run `./build.sh`. Read `build/scan_masked.tsv`: it lists every common English and Spanish word
   the font now masks. Anything innocent in that list needs a line in `lexicon/allow.txt` or a
   narrower form.
3. Be careful with `*suffix` and `*infix*` forms. `*shit` looks safe and masks the names Harshit,
   Dikshit and Rakshit, so the lexicon lists `dogshit`, `batshit` and friends one by one instead.

## How it works

Every step is an OpenType substitution. The same list of lookups is registered under `ccmp`,
`rclt` and `calt`.

1. **REP** marks stretched letters. In `fuuuck` the second `u` becomes `u.tri` and the third `u.rep`;
   in `ass` the second `s` becomes `s.dbl`. The marked glyphs look the same and are flagged as
   marks, so a rule can skip them (`fuuuck` matches `fuck`) or insist on them (`ass` needs its double s).
2. **ALLOW** protects words and phrases from the allowlist. **PHRASE** tags words that are only
   rude inside a phrase.
3. **CTX** tags the first or last letter of context words, so a later step can ask
   "is the word before this one *you*?" by looking at a single glyph.
4. **WORD, STEM, AFFIX** match each lexicon form as a sequence of glyph classes. A class holds every
   way to write one letter: both cases, accents, digits and symbols (`a`, `A`, `á`, `4`, `@`) and,
   inside a word, wildcards such as `*`. Fullwidth, mathematical, circled and small-capital letters
   (`ｆ`, `𝓯`, `ⓕ`, `ꜰ`) are mapped to the plain glyph in the font's character map, so they match too.
5. **SPREAD** carries the tag across the rest of the word, forwards and backwards (a reverse
   chaining substitution), which is what makes `absofuckinglutely` and `shitstorm` work.
6. **TIER** decides mild or strong from the neighbour words, one rule per row of the tier table.
7. **CLEAN** turns every helper glyph back into the plain letter. Clean text ends up glyph-for-glyph
   identical to the base font. **JOIN** marks neighbouring masked letters so the bars of `"ss06"` meet even with letter-spacing.

A dictionary guard runs at build time: if stretching one letter of a form spells an ordinary word
(`shit*` and `shiitake`, `asses` and `assess`), that exact doubling blocks the match.

The compiled font has 5,556 contextual rules in 107 lookups and 4,869 glyphs. Each web font is 151 KB.

## What is trained and what is not

Deciding **whether** a word is masked is rules: the lexicon, the phrases and the allowlist. That
part is auditable and nothing learned can switch a mask off.

Deciding the **tier** (mild or strong) is a small trained model, for the six families where
context matters. It is a logistic regression over three inputs: the word's family, the class of
the word before it and the class of the word after it. Because every input is discrete,
`train_tiers.py` evaluates the model on every combination and writes the answers to
`build/tier_table.json`. The compiler turns that table into rules. It trains on `data/train.txt`
and `data/blind_dev.txt` (374 usable examples), never on the holdout.

## Test results

| | 0.1 | 0.2 |
|---|---|---|
| Holdout, swear words caught (441 in 657 texts, never tuned on) | 52.4% | **74.8%** |
| Holdout, masked words that were swearing | 88.5% | **90.9%** |
| Holdout, mild/strong right for caught words | 73.6% | 75.5% |
| Dev set, swear words caught (419 in 660 texts, tuned on) | 55.8% | 94.3% |
| Dev set, masked words that were swearing | 92.1% | 98.0% |
| `data/test.txt`, swear words caught (94) | 93 | 94, no false alarms |

The holdout rows are the ones to trust. The dev rows are optimistic because the lexicon was grown
by reading the dev misses. Both blind sets were written by language-model authors who were given
a region and a register and never saw the lexicon, then checked by a second pass; they are not
real user text. About a fifth of each set is innocent sentences written to trap a filter
("la hostia consagrada", "a bastard file", Swedish "slut"), which is why precision looks lower
than everyday text would give.

Other checks, all on the final build:

- HarfBuzz (Chrome, Firefox, Android) and CoreText (Safari, iOS, macOS) give the same result on the
  dev and holdout sets and on every lexicon form.
- `build/scan_report.md`: across the 100,000 most common words in each language the font and the
  Python reference agree on every word, and no helper glyph is left behind.
- `tests/render/modes.html` in Chrome: masking survives letter-spacing, ligatures off,
  `font-variant: none`, `optimizeSpeed`, `"calt" 0`, uppercase, small caps, justified text and inputs.

## Known gaps

- It changes pixels only. Copy, search, translation and screen readers get the original text.
  This is a way to soften what people see, not moderation.
- A quarter of the swear words in the holdout set still get through, mostly regional slang and
  inventive misspellings that are not in the lexicon.
- Rules that look at neighbouring words lose their context where the browser wraps a line. A phrase
  (`hijo de perra`), an allowlist exception (`pinche de cocina`, `Dick Van Dyke`) or the tier can come
  out differently when the line breaks in the middle of it.
- A word split across elements with different fonts or weights (`<b>fu</b>ck`) is not masked.
  A plain `<span>` is fine.
- Look-alike letters from other scripts (Cyrillic `с`, Greek `ο`) are not handled and cannot be:
  browsers shape each script as a separate run. Fold confusables before storing the text if that matters.
- Some words depend on the country. `polla`, `chucha`, `gonorrea` and `pinche` are masked;
  `concha`, `huevos`, `pico`, `perra`, `zorra`, `moro` and `coger` are left alone unless a phrase
  makes the meaning clear. English and Spanish only: Swedish `slut` (end), Danish `fag` (subject),
  Dutch `kunt` (can) and Portuguese `puto` (kid) get masked.
- Names are handled by a few rules ("Dick" before a capitalised word, `Kike` with a capital K).
  "Dick, come here" is masked.
- Context for the tier is one word on each side.
- Cost: 151 KB per weight, and shaping is about 30 times slower than plain DM Sans
  (roughly 240,000 glyphs a second in HarfBuzz on a laptop). Fine for reviews and comments, heavy
  for a whole long page.
- Not tested: DirectWrite (Word, older Windows apps) and Firefox. Chrome and Safari's engines are.

## Licence

The fonts are a modified version of DM Sans and stay under the SIL Open Font License 1.1 (`OFL.txt`).
