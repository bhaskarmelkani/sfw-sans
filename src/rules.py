"""What the font is meant to match, written once and used twice.

Every lexicon form becomes a Spec: a list of positions, each a letter with a
role that says which characters may stand for it. build_font.py turns a Spec
into OpenType rules. Reference (below) matches the same Spec in plain Python,
so the tests can ask "should this token be masked?" without going through a
shaping engine, and compare the answer with what the engine did.

Stretched letters. The font first marks repeated letters: in "fuuuck" the
second u becomes u.tri and the third u.rep; in "ass" the second s becomes
s.dbl (a run of exactly two). Those marks are invisible to the matching rules
unless a rule group asks to see them:

  need 'D'  the form has a real double letter (ass, polla). .dbl and .tri are
            visible and required at that position; the letter cannot be
            stretched where the form has it only once.
  need 'd'  stretching this letter once would spell an ordinary word (the
            dictionary guard). Only .dbl is visible, so a run of exactly two
            blocks the match and a run of three or more still matches.
  no need   every repeat is invisible: the letter can be stretched freely.

Forms whose needs agree on the letters they share are put in the same group,
and a group becomes one OpenType lookup with one mark filtering set.
"""
import os
import sys
from collections import namedtuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (FIRST_SYM, LEET_DIG, LEET_MID, LEET_SYM, LETTERS, WILDCARDS, collapse, letter_of,
                    parse_context, parse_lexicon, rle, strip_accents)

Pos = namedtuple("Pos", "letter role double char")   # role: S F M E L(literal char);  double: a run of two in the form
SHORT = 3                                            # forms this short match letters only (no leet, no wildcards)
KIND_ORDER = ("literal", "word", "stem", "suffix", "infix")


class Spec:
    def __init__(self, entry):
        self.entry = entry
        self.kind = entry.kind
        self.positions = []
        if entry.kind == "literal":
            for ch, n in rle(entry.norm):
                if letter_of(ch) and n > 2:
                    raise SystemExit(f"literal with a letter repeated three times or more: {entry.form}")
                if letter_of(ch) and n == 2:
                    self.positions.append(Pos(letter_of(ch), "L", True, ch))
                else:
                    self.positions += [Pos(letter_of(ch), "L", False, ch)] * n
        else:
            runs = rle(entry.norm)
            short = len(entry.norm) <= SHORT
            for i, (ch, n) in enumerate(runs):
                if short:
                    role = "S"
                elif i == 0:
                    role = "F" if entry.kind in ("word", "stem") else "S"     # inside a word: no leet on the first letter
                elif i == len(runs) - 1 and entry.kind in ("word", "suffix"):
                    role = "E"
                else:
                    role = "M"
                self.positions.append(Pos(ch, role, n >= 2, None))
        self.short = entry.kind != "literal" and len(entry.norm) <= SHORT
        self.need = {p.letter: "D" for p in self.positions if p.double}
        self.relevant = set()
        for p in self.positions:
            if p.letter:
                self.relevant.add(p.letter)
                if p.role == "M":
                    self.relevant.update(LEET_MID.get(p.letter, ""))
        self.group = None

    @property
    def length(self):
        return sum(2 if p.double else 1 for p in self.positions)

    def variants(self):
        """Each variant is a list of steps (pos, how): how is 'one', 'dbl' (letter + its repeat mark)
        or 'two' (two characters that each stand for the letter, as in a$$)."""
        out = [[]]
        for p in self.positions:
            if not p.double:
                out = [v + [(p, "one")] for v in out]
            elif self.short or p.role == "L":
                out = [v + [(p, "dbl")] for v in out]
            else:
                out = [v + [(p, how)] for v in out for how in ("dbl", "two")]
        return out


def role_chars(letter, role):
    """Characters other than the letter's own family that may stand for it in this role."""
    if role == "F":
        return FIRST_SYM.get(letter, "")
    if role == "E":
        return LEET_SYM.get(letter, "") + LEET_DIG.get(letter, "")
    if role == "M":
        return LEET_SYM.get(letter, "") + LEET_DIG.get(letter, "") + WILDCARDS
    return ""


def first_digits(letter):
    """Digits accepted as the first character (5hit). The rules require a real letter right after."""
    return LEET_DIG.get(letter, "")


def assign_groups(specs):
    """Put specs into groups whose needs agree on shared letters. Returns [{'need':..., 'relevant':...}]."""
    groups = []
    for s in specs:
        for gi, g in enumerate(groups):
            shared = s.relevant & g["relevant"]
            if all(s.need.get(L) == g["need"].get(L) for L in shared):
                break
        else:
            gi = len(groups)
            groups.append({"need": {}, "relevant": set()})
        g = groups[gi]
        g["relevant"] |= s.relevant
        g["need"].update(s.need)
        s.group = gi
    return groups


def load_dictionary(n=150000):
    """Ordinary English and Spanish words (accents removed). Empty if wordfreq is missing."""
    try:
        from wordfreq import top_n_list
    except ImportError:
        print("wordfreq not installed: the stretched-letter dictionary guard is off")
        return set()
    words = set()
    for lang in ("en", "es"):
        for w in top_n_list(lang, n):
            w = strip_accents(w)
            if w.isalpha() and all(c in LETTERS for c in w):
                words.add(w)
    return words


def add_dictionary_needs(specs, dictionary):
    """The dictionary guard: if doubling a letter of a form spells an ordinary word (puto -> putto,
    shit* -> shiitake), that letter's exact double must block the match. Returns the (form, word)
    pairs found. For a stem or infix the last letter is left alone: doubling it is how the word
    goes on (shit* -> shitty)."""
    exact = {s.entry.norm for s in specs if s.kind == "word"}
    by_collapse = {}
    for w in dictionary:
        if w not in exact:
            c = collapse(w, 1)
            if c != w:
                by_collapse.setdefault(c, []).append(w)
    found = []
    for s in specs:
        if s.kind == "literal":
            continue
        norm = s.entry.norm
        mine = rle(norm)
        key = collapse(norm, 1)
        if s.kind == "word":
            cands = [(w, 0) for w in by_collapse.get(key, [])]
        else:
            cands = []
            for c, words in by_collapse.items():
                if s.kind == "stem":
                    offs = [0] if c.startswith(key) else []
                elif s.kind == "suffix":
                    offs = [len(c) - len(key)] if c.endswith(key) else []
                else:
                    offs = [i for i in range(len(c) - len(key) + 1) if c.startswith(key, i)]
                cands += [(w, off) for w in words for off in offs]
        open_end = s.kind in ("stem", "infix")
        for w, off in cands:
            theirs = rle(w)[off:off + len(mine)]
            pairs = list(zip(mine, theirs))
            if open_end:
                pairs = pairs[:-1]
            hit = [c for (c, n), (_c, k) in pairs if n == 1 and k == 2]
            longer = any(k > 2 for (_c, _n), (_c2, k) in pairs)
            fewer = any(k < n for (_c, n), (_c2, k) in pairs)
            if hit and not longer and not fewer:
                for c in hit:
                    s.need.setdefault(c, "d")
                found.append((s.entry.form, w))
    return found


# ---------- Python reference ----------
class Reference:
    """Token-level mirror of the detection rules. Not a shaping engine: no context, no tiers by
    neighbour, no phrases. It answers: which lexicon entry, if any, masks this token?"""

    def __init__(self, entries=None, dictionary=None, strict=False):
        self.entries = entries if entries is not None else parse_lexicon()
        self.classes, self.word2class = parse_context()
        self.specs = [Spec(e) for e in self.entries]
        self.guard = add_dictionary_needs(self.specs, dictionary) if dictionary else []
        self.groups = assign_groups(self.specs)
        self.strict = strict
        self.by_kind = {k: sorted((s for s in self.specs if s.kind == k), key=lambda s: -s.length) for k in KIND_ORDER}

    # -- stretched-letter marks, as the font's REP lookups make them --
    @staticmethod
    def items(token):
        out = []
        for ch in token:
            L = letter_of(ch)
            kind = "b"
            if L and out and out[-1][1] == L:
                kind = "d" if out[-1][2] == "b" else "r"
            out.append([ch, L, kind])
        for i in range(len(out) - 1):
            if out[i][2] == "d" and out[i + 1][2] == "r":
                out[i][2] = "t"
        return out

    @staticmethod
    def _visible(item, need):
        _ch, L, kind = item
        if kind == "b":
            return True
        want = need.get(L)
        return (want == "D" and kind in "dt") or (want == "d" and kind == "d")

    @staticmethod
    def _accepts(pos, ch, first):
        if pos.role == "L":
            return ch.lower() == pos.char
        if letter_of(ch) == pos.letter:
            return True
        if ch in role_chars(pos.letter, pos.role):
            return True
        if pos.role == "M" and letter_of(ch) and letter_of(ch) in LEET_MID.get(pos.letter, ""):
            return True
        return first and pos.role == "F" and ch in first_digits(pos.letter)

    def _match(self, spec, items, start):
        """End index (exclusive, counting only consumed and skipped items) or None."""
        need = self.groups[spec.group]["need"]
        for variant in spec.variants():
            i, ok, first = start, True, True
            for pos, how in variant:
                steps = 2 if how == "two" else 1
                for _ in range(steps):
                    while i < len(items) and not self._visible(items[i], need):
                        i += 1
                    role = pos._replace(role="M") if how == "two" else pos
                    if how == "dbl" and pos.role != "L":
                        role = pos._replace(role="S")
                    if i >= len(items) or items[i][2] != "b" or not self._accepts(role, items[i][0], first and how != "two"):
                        ok = False
                        break
                    if first and items[i][0] in first_digits(pos.letter) and letter_of(items[i][0]) is None:
                        nxt = i + 1                       # a leading digit needs a real letter right after it
                        if nxt >= len(items) or letter_of(items[nxt][0]) is None:
                            ok = False
                            break
                    i += 1
                    first = False
                if not ok:
                    break
                if how == "dbl":
                    while i < len(items) and not self._visible(items[i], need):
                        i += 1
                    if i >= len(items) or items[i][1] != pos.letter or items[i][2] not in "dt":
                        ok = False
                        break
                    i += 1
            if ok:
                while i < len(items) and not self._visible(items[i], need):
                    i += 1
                return i
        return None

    def lookup(self, token):
        """The Entry that masks this token, or None. A token is one word with no spaces around it."""
        items = self.items(token)
        if not items:
            return None
        boundary_ok = items[0][2] == "b"
        for kind in KIND_ORDER:
            for spec in self.by_kind[kind]:
                if spec.entry.strict and not self.strict:
                    continue
                if kind in ("literal", "word"):
                    if boundary_ok and self._match(spec, items, 0) == len(items):
                        return spec.entry
                elif kind == "stem":
                    end = self._match(spec, items, 0) if boundary_ok else None
                    if end is not None and all(self._spreadable(it) for it in items[end:]):
                        return spec.entry
                else:
                    for start in range(len(items)):
                        if items[start][2] != "b":
                            continue
                        end = self._match(spec, items, start)
                        if end is None or (kind == "suffix" and end != len(items)):
                            continue
                        if all(self._spreadable(it) for it in items[:start] + items[end:]):
                            return spec.entry
        return None

    @staticmethod
    def _spreadable(item):
        return item[1] is not None or item[0].isdigit()

    def ctx_class(self, chunk, side):
        """Class of a neighbour word. side is 'prev' or 'next'."""
        if not chunk:
            return "NONE"
        w = collapse(strip_accents(chunk), 2)
        name = self.word2class.get(w)
        if name and self.classes[name][0] in (side, "both"):
            return name
        return "OTHER"
