"""Shared constants, parsing and text normalisation for SFW Sans."""
import itertools
import os
import re
import unicodedata
from collections import namedtuple

FAMILY_NAME = "SFW Sans"      # the one place the font's name lives
FILE_STEM = "SFWSans"         # build/SFWSans-Regular.ttf, .woff2
VERSION = "0.2"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEX = os.path.join(ROOT, "lexicon")
DATA = os.path.join(ROOT, "data")
BUILD = os.path.join(ROOT, "build")

FIXED_FAMILIES = {"STEM", "SLUR", "POS", "INSULT", "BODYA"}   # always their lexicon tier; the model never touches these
PREV_VALUES = ["NONE", "OTHER", "P2", "POSS", "ART", "OF", "COP", "INT"]
NEXT_VALUES = ["NONE", "OTHER", "P2", "OFF", "POS", "NEG", "THING", "PERSON", "MADRE"]

LOWER = "abcdefghijklmnopqrstuvwxyz"
LETTERS = LOWER + "ñ"

# characters people swap in for letters (used by the Python reference and the font classes)
LEET_SYM = {"a": "@", "s": "$", "i": "!¡|", "t": "+", "c": "¢", "e": "€", "l": "|", "y": "¥", "x": "×"}
LEET_DIG = {"a": "4", "e": "3", "i": "1", "l": "1", "o": "0", "s": "5", "t": "7", "b": "8", "g": "9", "z": "2"}
LEET_MID = {"u": "v"}                            # another letter, only inside a word: fvck
WILDCARDS = "*#_-"                               # only inside a word: f*ck, sh-t
FIRST_SYM = {"a": "@", "s": "$"}                 # symbols allowed as the first character: $hit, @sshole
SEPARATORS = " .-_"                              # for spaced-out spellings: f u c k, f.u.c.k
# letters that do not decompose to a-z but are drawn like one
LOOKALIKE = {"ø": "o", "đ": "d", "ł": "l", "ı": "i", "ȷ": "j", "ƒ": "f", "µ": "u"}



def _aliases():
    """Styled copies of a-z, A-Z and 0-9 that Unicode has for other purposes and that people use
    to dodge filters: fullwidth (ｆｕｃｋ), mathematical (𝐟𝐮𝐜𝐤, 𝓯𝓾𝓬𝓴, 𝕗𝕦𝕔𝕜), circled (ⓕⓤⓒⓚ) and
    small capitals (ꜰᴜᴄᴋ). The font draws each with the plain letter, so the rules see the word.
    Look-alikes from other scripts (Cyrillic с, Greek ο) are not here on purpose: browsers shape
    each script as a separate run, so a rule could never see the whole word."""
    out = {}
    ranges = [(0xFF10, 0xFF5B), (0x1D400, 0x1D800), (0x24B6, 0x24EA), (0x1F130, 0x1F14A)]
    for lo, hi in ranges:
        for cp in range(lo, hi):
            k = unicodedata.normalize("NFKD", chr(cp))
            if len(k) == 1 and k.isascii() and k.isalnum():
                out[chr(cp)] = k
    for small, plain in zip("ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘʀꜱᴛᴜᴠᴡʏᴢ", "abcdefghijklmnoprstuvwyz"):
        out[small] = plain
    return out


ALIASES = _aliases()

Entry = namedtuple("Entry", "form norm family tier lang kind spaced strict")
Phrase = namedtuple("Phrase", "left target right tier lang strict exact line")


def letter_of(ch):
    """The letter a-z or ñ that a character stands for (case and accents removed), or None."""
    if ch in ALIASES:
        ch = ALIASES[ch]
    low = ch.lower()
    if low == "ñ":
        return "ñ"
    if low in LOOKALIKE:
        return LOOKALIKE[low]
    d = unicodedata.normalize("NFD", low)
    base = "".join(c for c in d if not unicodedata.combining(c))
    return base if len(base) == 1 and base in LOWER and ch.isalpha() else None


def strip_accents(s):
    """Lowercase and remove accents, but keep the letter n-tilde."""
    out = []
    for ch in s.lower():
        if ch == "ñ":
            out.append(ch)
            continue
        d = unicodedata.normalize("NFD", ch)
        out.append("".join(c for c in d if not unicodedata.combining(c)))
    return "".join(out)


def rle(s):
    """Run-length encode: 'ass' -> [('a', 1), ('s', 2)]."""
    runs = []
    for ch in s:
        if runs and runs[-1][0] == ch:
            runs[-1][1] += 1
        else:
            runs.append([ch, 1])
    return [(c, n) for c, n in runs]


def collapse(s, keep=1):
    """Collapse letter runs longer than `keep` down to `keep`."""
    return "".join(c * min(n, keep) for c, n in rle(s))


def _lines(path):
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.split(" #")[0].strip() if not raw.lstrip().startswith("#") else ""
            if line:
                yield line


def parse_lexicon(path=None):
    """lexicon/profanity.txt -> [Entry]. See the header of that file for the syntax."""
    entries = []
    for line in _lines(path or os.path.join(LEX, "profanity.txt")):
        if ":" not in line:
            raise SystemExit(f"lexicon line without ':': {line}")
        head, forms = line.split(":", 1)
        try:
            family, tier, lang, flags = head.split()
        except ValueError:
            raise SystemExit(f"lexicon line needs FAMILY TIER LANG FLAGS before ':': {line}")
        flagset = set() if flags == "-" else set(flags.split(","))
        if tier not in ("m", "a") or flagset - {"sp", "x"}:
            raise SystemExit(f"bad tier or flags in lexicon line: {line}")
        for form in forms.split():
            kind, word = "word", form
            if form.startswith("="):
                kind, word = "literal", form[1:]
            elif form.startswith("*") and form.endswith("*") and len(form) > 2:
                kind, word = "infix", form[1:-1]
            elif form.startswith("*"):
                kind, word = "suffix", form[1:]
            elif form.endswith("*"):
                kind, word = "stem", form[:-1]
            norm = word.lower() if kind == "literal" else strip_accents(word)
            if kind != "literal" and not all(c in LETTERS for c in norm):
                raise SystemExit(f"lexicon form with a character that is not a letter: {form} (use =literal)")
            entries.append(Entry(form, norm, family, tier, lang, kind, "sp" in flagset, "x" in flagset))
    seen = {}
    for e in entries:
        key = (e.norm, e.kind)
        if key in seen:
            raise SystemExit(f"duplicate lexicon form: {e.form} ({seen[key].family} and {e.family})")
        seen[key] = e
    return entries


def parse_context(path=None):
    classes = {}
    for line in _lines(path or os.path.join(LEX, "context.txt")):
        head, words = line.split(":", 1)
        name, side = head.split()
        classes[name] = (side, [strip_accents(w) for w in words.split()])
    word2class = {}
    for name, (side, words) in classes.items():
        for w in words:
            if w in word2class:
                raise SystemExit(f"context word in two classes: {w}")
            word2class[w] = name
    return classes, word2class


def _expand(text):
    """'hijo|hija de [perra|zorra]' -> every combination, one string each."""
    parts = re.split(r"(\[[^\]]*\]|\s+)", text)
    choices = []
    for part in parts:
        if not part:
            continue
        if part.startswith("["):
            choices.append(["[" + alt + "]" for alt in part[1:-1].split("|")])
        elif part.isspace():
            choices.append([" "])
        else:
            choices.append(part.split("|"))
    return ["".join(combo) for combo in itertools.product(*choices)]


def _split_phrase(text, tier, lang, strict):
    out = []
    for variant in _expand(text):
        if variant.count("[") != 1 or variant.count("]") != 1:
            raise SystemExit(f"phrase needs exactly one [target]: {text}")
        left, rest = variant.split("[", 1)
        target, right = rest.split("]", 1)
        exact = target.startswith("=")
        out.append(Phrase(left, target.lstrip("="), right, tier, lang, strict, exact, text))
    return out


def parse_allow(path=None):
    """lexicon/allow.txt -> [Phrase] with tier None: text that must never be masked."""
    out = []
    for line in _lines(path or os.path.join(LEX, "allow.txt")):
        out += _split_phrase(line, None, None, False)
    return out


def parse_phrases(path=None):
    """lexicon/phrases.txt -> [Phrase]: a word that is masked only inside a set phrase."""
    path = path or os.path.join(LEX, "phrases.txt")
    out = []
    if not os.path.exists(path):
        return out
    for line in _lines(path):
        head, text = line.split(":", 1)
        tier, lang, flags = head.split()
        if tier not in ("m", "a"):
            raise SystemExit(f"bad tier in phrase line: {line}")
        out += _split_phrase(text.strip(), tier, lang, "x" in flags.split(","))
    return out


# ---------- labelled text ----------
MARK = re.compile(r"\{([mab]):([^}]*)\}")


def parse_marked(line):
    """'you {a:fucking} idiot' -> ('you fucking idiot', [(4, 11, 'a')])
    Levels: m mild, a strong, b borderline (a policy call: neither a miss nor a false alarm)."""
    text, spans, pos = "", [], 0
    for m in MARK.finditer(line):
        text += line[pos:m.start()]
        start = len(text)
        text += m.group(2)
        spans.append((start, len(text), m.group(1)))
        pos = m.end()
    text += line[pos:]
    return text, spans


def read_marked(path):
    """Yield (section, text, spans) for each sentence in a marked file."""
    section = "all"
    with open(path, encoding="utf-8") as fh:
        for raw in fh:
            line = raw.rstrip("\n")
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            if line.startswith("[") and line.endswith("]"):
                section = line[1:-1]
                continue
            text, spans = parse_marked(line)
            yield section, text, spans


def neighbours(text, start, end):
    """Alphanumeric chunk right before and right after a span, each separated by one space."""
    prev = nxt = ""
    if start >= 2 and text[start - 1] == " " and text[start - 2].isalnum():
        i = start - 2
        while i >= 0 and text[i].isalnum():
            i -= 1
        prev = text[i + 1:start - 1]
    if end + 1 < len(text) and text[end] == " " and text[end + 1].isalnum():
        j = end + 1
        while j < len(text) and text[j].isalnum():
            j += 1
        nxt = text[end + 1:j]
    return prev, nxt
