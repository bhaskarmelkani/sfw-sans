"""Shared parsing and text normalisation for Sans Tacos."""
import os
import re
import unicodedata
from collections import namedtuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEX = os.path.join(ROOT, "lexicon")
DATA = os.path.join(ROOT, "data")
BUILD = os.path.join(ROOT, "build")

FIXED_FAMILIES = {"STEM", "SLUR", "POS", "INSULT", "BODYA"}   # always their lexicon tier; the model never touches these
PREV_VALUES = ["NONE", "OTHER", "P2", "POSS", "ART", "OF", "COP", "INT"]
NEXT_VALUES = ["NONE", "OTHER", "P2", "OFF", "POS", "NEG", "THING", "PERSON", "MADRE"]

# characters people swap in for letters (used by the Python reference and the font classes)
LEET_SYM = {"a": "@", "s": "$", "i": "!", "t": "+"}
LEET_DIG = {"a": "4", "e": "3", "i": "1", "l": "1", "o": "0", "s": "5", "t": "7", "b": "8", "g": "9", "z": "2"}
LEET_MID = {"u": "v"}                            # only inside a word: fvck
WILDCARDS = "*#_-"                               # only inside a word: f*ck, sh-t
FIRST_SYM = {"a": "@", "s": "$"}                 # allowed as the first character: $hit, @sshole
SEPARATORS = " .-_"                              # for spaced-out spellings: f u c k, f.u.c.k

Entry = namedtuple("Entry", "form norm family tier lang kind spaced")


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
            line = raw.split("#")[0].strip() if not raw.lstrip().startswith("#") else ""
            if line:
                yield line


def parse_lexicon(path=None):
    entries = []
    with open(path or os.path.join(LEX, "profanity.txt"), encoding="utf-8") as fh:
        for raw in fh:
            if raw.lstrip().startswith("#") or ":" not in raw:
                continue
            head, forms = raw.split(":", 1)
            family, tier, lang, flags = head.split()
            for form in forms.split():
                kind, word = "word", form
                if form.endswith("*"):
                    kind, word = "stem", form[:-1]
                elif form.startswith("="):
                    kind, word = "literal", form[1:]
                norm = word.lower() if kind == "literal" else strip_accents(word)
                entries.append(Entry(form, norm, family, tier, lang, kind, flags == "sp"))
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


def parse_allow(path=None):
    return list(_lines(path or os.path.join(LEX, "allow.txt")))


# ---------- Python reference: which lexicon entry does a token belong to? ----------
class Reference:
    def __init__(self):
        self.entries = parse_lexicon()
        self.classes, self.word2class = parse_context()
        self.words = {e.norm: e for e in self.entries if e.kind == "word"}
        self.literals = {e.norm: e for e in self.entries if e.kind == "literal"}
        self.stems = sorted((e for e in self.entries if e.kind == "stem"), key=lambda e: -len(e.norm))
        self.collapsed = {}
        for e in self.entries:
            if e.kind == "word" and all(n == 1 for _, n in rle(e.norm)):
                self.collapsed[e.norm] = e

    @staticmethod
    def deleet(tok):
        rev = {}
        for table in (LEET_SYM, LEET_DIG, LEET_MID):
            for letter, ch in table.items():
                rev.setdefault(ch, letter)
        return "".join(rev.get(c, c) for c in tok)

    def lookup(self, token):
        """Return the lexicon Entry for a token, or None. Mirrors the font loosely."""
        t = strip_accents(token)
        if t in self.literals:
            return self.literals[t]
        for cand in (t, re.sub(r"[ .\-_]", "", t)):
            c2 = collapse(cand, 2)
            if c2 in self.words:
                return self.words[c2]
            c1 = collapse(cand, 1)
            if c1 in self.collapsed:
                return self.collapsed[c1]
            d = self.deleet(cand)
            for v in (collapse(d, 2), collapse(d, 1)):
                if v in self.words and (v == collapse(d, 2) or v in self.collapsed):
                    return self.words[v]
        for e in self.stems:
            if collapse(t, 2).startswith(e.norm) or collapse(self.deleet(t), 2).startswith(e.norm):
                return e
        return None

    def ctx_class(self, chunk, side):
        """Class of a neighbour word. side is 'prev' or 'next'."""
        if not chunk:
            return "NONE"
        w = collapse(strip_accents(chunk), 2)
        name = self.word2class.get(w)
        if name and self.classes[name][0] in (side, "both"):
            return name
        return "OTHER"


MARK = re.compile(r"\{([ma]):([^}]*)\}")


def parse_marked(line):
    """'you {a:fucking} idiot' -> ('you fucking idiot', [(4, 11, 'a')])"""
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
