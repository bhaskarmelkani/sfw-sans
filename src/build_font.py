#!/usr/bin/env python3
"""Compile the lexicon, the context classes and the tier table into a font.

    base/DMSans[opsz,wght].ttf  ->  build/SFWSans-Regular.ttf / .woff2 (and Bold)

Everything the font does at draw time is OpenType substitution. The lookups run
in this order (the same list is registered under ccmp, rclt and calt, so page
CSS that switches off optional features does not switch off the masking):

  REP, REP2   mark stretched letters:  fuuuck -> f u u.tri u.rep c k,  ass -> a s s.dbl
              (the marked copies look identical; rules skip them unless they ask to see them)
  CTX         tag the first / last letter of context words (you, madre, idiot ...)
  ALLOW       protect allowlisted text (spotted dick) so nothing later can match it
  PHRASE      words that are masked only inside a set phrase (hijo de [perra])
  LIT, WORD   whole-word forms, one lookup per group of forms that agree on which
              doubled letters must stay visible (see rules.py)
  SPACED      spelled-out forms: f u c k, f.u.c.k
  STEM        any word that starts with a stem (fuck..., mierd...)
  AFFIX       *suffix and *infix* forms: dogshit, absofuckinglutely
  SPREAD      carry the tag over the rest of the word, forwards and backwards
  TIER        decide mild or strong from the neighbour words (one rule per family, not per form)
  CASCADE     copy that decision onto the rest of the word
  CLEAN       turn every helper glyph back into the plain letter
  JOIN        mark every masked letter that is followed by another one, so that the bars of
              ss06 can be drawn wider and tracking leaves no gaps between them

A masked letter ends up as a separate glyph: `a.m` (mild) or `a.a` (strong).
Both draw an asterisk, so a hidden word reads ****. Stylistic sets change the
drawing or the word list: ss01 highlight, ss02 mild shown, ss03 symbols,
ss04 strict (also hide ambiguous words), ss05 off, ss06 solid bars as wide as
the letters they cover.
"""
import json
import os
import sys
import unicodedata

from fontTools import subset
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from fontTools.varLib import instancer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (ALIASES, BUILD, FAMILY_NAME, FILE_STEM, FIRST_SYM, FIXED_FAMILIES, LEET_DIG, LEET_MID, LEET_SYM,
                    LETTERS, ROOT, VERSION, WILDCARDS, Entry, letter_of, parse_allow, parse_context,
                    parse_lexicon, parse_phrases, rle, strip_accents)
from rules import Spec, add_dictionary_needs, assign_groups, first_digits, load_dictionary

BASE_FONT = os.path.join(ROOT, "base", "DMSans[opsz,wght].ttf")
STYLES = {"Regular": 400, "Bold": 700}
DETECT_FEATURES = ("ccmp", "rclt", "calt")
PALETTES = [  # mild, strong
    [(0.90, 0.62, 0.00, 1.0), (0.86, 0.15, 0.15, 1.0)],   # light backgrounds
    [(1.00, 0.78, 0.24, 1.0), (1.00, 0.42, 0.42, 1.0)],   # dark backgrounds (font-palette: dark)
]
GRAWLIX = ["numbersign", "at", "dollar", "percent", "ampersand", "exclam"]
BAR_OVERLAP, BAR_BOTTOM, BAR_TOP, BAR_JOIN = 14, -70, 600, 130   # font units at 1000 upm
# The default mask is the font's own asterisk, enlarged and lowered so it sits at letter height
# instead of floating like a footnote mark: scale, height of its centre (at 1000 upm), spacing factor.
STAR_SCALE, STAR_CENTRE, STAR_SPACING = 1.15, 340, 0.92
SETS = {  # stylistic sets: tag -> (lookup names, label shown by apps)
    "ss01": "Highlight flagged words instead of hiding them",
    "ss02": "Show mild words, hide only strong ones",
    "ss03": "Replace flagged words with comic-strip symbols",
    "ss04": "Strict: also hide words that are only sometimes vulgar",
    "ss05": "Off: hide nothing",
    "ss06": "Draw solid bars instead of asterisks",
}


def uniq(seq):
    return list(dict.fromkeys(seq))


def prepare_base(weight):
    vf = TTFont(BASE_FONT)
    font = instancer.instantiateVariableFont(vf, {"wght": weight, "opsz": 14})
    opts = subset.Options()
    opts.layout_features = ["kern", "mark", "mkmk"]
    opts.name_IDs = ["*"]
    opts.glyph_names = True
    opts.notdef_outline = True
    opts.hinting = False
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=list(font.getBestCmap()))        # everything the base font can spell
    sub.subset(font)
    for tag in ("GSUB", "STAT", "GDEF", "DSIG"):
        if tag in font:
            del font[tag]
    add_aliases(font)
    return font


def add_aliases(font):
    """Point the styled copies of letters and digits (common.ALIASES) at the plain glyphs."""
    best = dict(font.getBestCmap())
    extra = {ord(ch): best[ord(plain)] for ch, plain in ALIASES.items() if ord(ch) not in best and ord(plain) in best}
    cmap = font["cmap"]
    for table in cmap.tables:
        if table.isUnicode() and table.format == 4:
            table.cmap.update({cp: g for cp, g in extra.items() if cp <= 0xFFFF})
    full = CmapSubtable.newSubtable(12)            # the mathematical letters live above U+FFFF
    full.platformID, full.platEncID, full.language = 3, 10, 0
    full.cmap = {**best, **extra}
    cmap.tables = [t for t in cmap.tables if not (t.platformID == 3 and t.platEncID == 10)] + [full]


class Item:
    """One rule to emit: a class sequence plus its context."""
    def __init__(self, seq, tags, left=(), right=(), end_check=False, start_check=False):
        self.seq, self.tags, self.left, self.right = seq, tags, list(left), list(right)
        self.end_check, self.start_check = end_check, start_check
        self.edge_checks = False

    @property
    def size(self):
        return len(self.left) + len(self.seq) + len(self.right)


class PhraseSpec:
    """A phrase or allowlist line seen as something to group: which letters it uses and doubles."""
    def __init__(self, phrase):
        self.phrase = phrase
        text = strip_accents(phrase.left.replace("@Upper", "") + phrase.target + phrase.right)
        self.relevant = {c for c in text if c in LETTERS}
        self.need = {c: "D" for c, n in rle(text) if n >= 2 and c in LETTERS}
        self.group = None


class Builder:
    def __init__(self, style="Regular", dictionary=None):
        self.style = style
        self.font = prepare_base(STYLES[style])
        self.cmap = self.font.getBestCmap()
        self.glyf = self.font["glyf"]
        self.hmtx = self.font["hmtx"]
        self.upm = self.font["head"].unitsPerEm
        self.entries = parse_lexicon()
        self.ctx_classes, word2class = parse_context()
        self.allow = parse_allow()
        self.phrases = parse_phrases()
        table_path = os.path.join(BUILD, "tier_table.json")
        self.tiers = json.load(open(table_path))["families"] if os.path.exists(table_path) else {}
        clash = sorted(e.form for e in self.entries if e.norm in word2class)
        if clash:
            raise SystemExit(f"lexicon forms that are also context words (pick one): {clash}")
        self.specs = [Spec(e) for e in self.entries]
        self.guard = add_dictionary_needs(self.specs, dictionary if dictionary is not None else load_dictionary())
        self.groups = assign_groups(self.specs)
        self.single_ctx = {w: c for c, (_side, words) in self.ctx_classes.items() for w in words if len(w) == 1}
        self.fea, self.classes, self.stats, self.heads = [], {}, {}, {}
        self.define_sets()

    # ---------- glyph sets (names only; the glyphs are drawn later) ----------
    def g(self, ch):
        return self.cmap[ord(ch)]

    def has(self, ch):
        return ord(ch) in self.cmap

    def define_sets(self):
        self.fam = {L: [] for L in LETTERS}
        for cp in sorted(self.cmap):
            L = letter_of(chr(cp))
            if L:
                self.fam[L].append(self.cmap[cp])
        self.fam = {L: uniq(v) for L, v in self.fam.items()}
        self.letters = uniq(n for L in LETTERS for n in self.fam[L])
        leet = "".join(LEET_SYM.values()) + "0123456789" + WILDCARDS
        self.leet = [n for n in uniq(self.g(c) for c in leet if self.has(c)) if n not in self.letters]
        self.maskable = self.letters + self.leet
        self.marks = [f"{n}.{k}" for n in self.letters for k in ("dbl", "tri", "rep")]
        self.digits = [self.g(c) for c in "0123456789"]
        self.model_fams = sorted(f for f in self.tiers if f not in FIXED_FAMILIES)
        # context glyphs: only the letters that really start or end a context word
        self.ctx_glyphs = {}
        for cname, (side, words) in self.ctx_classes.items():
            need = set()
            for w in words:
                if side in ("next", "both"):
                    need.add(w[0])
                if side in ("prev", "both"):
                    need.add(w[-1])
            self.ctx_glyphs[cname] = uniq(n for L in sorted(need) for n in self.fam.get(L, []))

    def base_of(self, name):
        return name.rsplit(".", 1)[0] if "." in name and name.rsplit(".", 1)[1] in ("dbl", "tri", "rep") else name

    # ---------- classes ----------
    def cls(self, name, glyphs):
        self.classes[name] = uniq(glyphs)
        return "@" + name

    def chars(self, text):
        return [self.g(c) for c in text if self.has(c)]

    def define_classes(self):
        alpha = [n for cp, n in sorted(self.cmap.items()) if chr(cp).isalpha()]
        ctx = [f"{n}.c{c}" for c, names in self.ctx_glyphs.items() for n in names]
        prot = [f"{n}.p" for n in self.letters]
        final = [f"{n}.{t}" for n in self.maskable for t in "am"]
        heads = [f"{n}.h{f}" for f, names in self.heads.items() for n in names]
        self.cls("ALNUM", alpha + self.digits + self.marks + ctx + prot + final + heads + [f"{n}.t" for n in self.maskable])
        self.cls("OTHERW", alpha + self.digits + prot + final + heads)
        self.cls("UPPER", [n for cp, n in sorted(self.cmap.items()) if chr(cp).isupper()])
        self.cls("SEP", self.chars(" .-_"))
        self.cls("LEETSTART", self.chars("".join(sorted(set(FIRST_SYM.values())))))
        self.cls("DIGITS", self.digits)
        self.cls("NOTLETTER", self.leet)
        self.cls("WORDCH", ["@ALNUM"] + self.chars("*#_-@$+"))
        for t in "amt":
            self.cls(f"TAG_{t.upper()}", [f"{n}.{t}" for n in self.maskable])
        self.cls("FINAL", final)
        self.cls("ANYTAG", final + [f"{n}.t" for n in self.maskable] + heads)
        spread = self.letters + self.marks + self.digits
        self.cls("SPREADABLE", spread)
        self.cls_raw("SPREAD_T", [f"{self.base_of(n)}.t" for n in spread])
        self.cls("MARKS_DT", [f"{n}.{k}" for n in self.letters for k in ("dbl", "tri")])
        self.cls("MARKS_DBL", [f"{n}.dbl" for n in self.letters])
        self.cls("MARKS_REP", [f"{n}.rep" for n in self.letters])
        combining = [n for cp, n in sorted(self.cmap.items()) if unicodedata.combining(chr(cp))]
        self.cls("GDEFMARKS", self.marks + [f"{n}.t" for n in self.maskable] + combining)
        for c, names in self.ctx_glyphs.items():
            self.cls(f"CTX_{c}", [f"{n}.c{c}" for n in names])
        for f, names in self.heads.items():
            self.cls(f"HEAD_{f}", [f"{n}.h{f}" for n in names])

    def cls_raw(self, name, glyphs):
        """A class whose order and length matter (the right-hand side of a class-to-class rule)."""
        self.classes[name] = list(glyphs)
        return "@" + name

    def letter_class(self, L, role):
        """@S_x letters only; @F_x first letter; @M_x inside a word; @E_x last letter; @D2_x its repeat mark."""
        key = f"{role}_{'nt' if L == 'ñ' else L}"
        if key in self.classes:
            return "@" + key
        base = self.fam[L]
        sym, dig = self.chars(LEET_SYM.get(L, "")), self.chars(LEET_DIG.get(L, ""))
        if role == "S":
            members = base
        elif role == "F":
            members = base + self.chars(FIRST_SYM.get(L, "")) + self.chars(first_digits(L))
        elif role == "M":
            mid = [n for m in LEET_MID.get(L, "") for n in self.fam[m]]
            members = base + sym + dig + mid + self.chars(WILDCARDS)
        elif role == "E":
            members = base + sym + dig
        elif role == "D2":
            members = [f"{n}.{k}" for n in base for k in ("dbl", "tri")]
        elif role == "DB":
            members = [f"{n}.dbl" for n in base]
        elif role == "X":
            members = base + ([f"{n}.c{self.single_ctx[L]}" for n in base] if L in self.single_ctx else [])
        return self.cls(key, members)

    def members(self, ref):
        """Glyph names behind '@Class' or '[a b]'."""
        if ref.startswith("@"):
            out = []
            for n in self.classes[ref[1:]]:
                out += self.members(n) if n.startswith("@") else [n]
            return out
        return ref.strip("[]").split()

    # ---------- sequences ----------
    def spec_variants(self, spec):
        """[class sequence] for one lexicon form, one per variant."""
        out = []
        for variant in spec.variants():
            seq = []
            for pos, how in variant:
                if pos.role == "L":
                    names = uniq(self.g(c) for c in (pos.char, pos.char.upper()) if self.has(c))
                    seq.append("[" + " ".join(names) + "]")
                    if how == "dbl":
                        seq.append(self.letter_class(pos.letter, "D2"))
                elif how == "one":
                    seq.append(self.letter_class(pos.letter, pos.role))
                elif how == "dbl":
                    seq += [self.letter_class(pos.letter, "S"), self.letter_class(pos.letter, "D2")]
                else:
                    seq += [self.letter_class(pos.letter, "M")] * 2
            out.append(seq)
        return out

    def literal_seq(self, text, exact=False, double="D2"):
        """Class sequence for plain text: context words, allowlist and phrase context."""
        seq = []
        for pi, part in enumerate(text.split("@Upper")):
            if pi:
                seq.append("@UPPER")
            if exact:
                for ch, n in rle(part):
                    seq.append(f"[{self.g(ch)}]")
                    if n >= 2 and letter_of(ch):
                        seq += [f"[{self.g(ch)}.dbl {self.g(ch)}.tri]"] + [f"[{self.g(ch)}.rep]"] * (n - 2)
                    elif n >= 2:
                        seq += [f"[{self.g(ch)}]"] * (n - 1)
                continue
            for ch, n in rle(strip_accents(part)):
                if ch == " ":
                    seq += ["space"] * n
                elif ch in LETTERS:
                    seq.append(self.letter_class(ch, "S"))
                    if n >= 2:
                        seq.append(self.letter_class(ch, double))
                else:
                    seq += [f"[{self.g(ch)}]"] * n
        return seq

    def tags_for(self, entry, seq):
        """Which helper lookup tags each glyph: the head carries the family when the model decides the tier."""
        if entry.family in self.model_fams:
            self.heads.setdefault(entry.family, [])
            self.heads[entry.family] += [n for n in self.members(seq[0]) if n not in self.heads[entry.family]]
            return [f"HEAD_{entry.family}"] + ["TAG_T"] * (len(seq) - 1)
        return [f"TAG_{entry.tier.upper()}"] * len(seq)

    def default_tier(self, entry):
        if entry.family in self.model_fams:
            return self.tiers[entry.family]["default"]
        return entry.tier

    # ---------- emit ----------
    @staticmethod
    def rule_text(item):
        marked = " ".join(f"{c}'" for c in item.seq)
        body = " ".join(f"{c}' lookup {t}" if t else f"{c}'" for c, t in zip(item.seq, item.tags))
        bt = " ".join(item.left) + " " if item.left else ""
        la = " " + " ".join(item.right) if item.right else ""
        lines = []
        if item.start_check:
            lines.append(f"ignore sub @ALNUM {marked}{la};")
        if item.end_check:
            lines.append(f"ignore sub {bt}{marked} @ALNUM;")
        letter = ("@S_", "@D2_", "@DB_")
        if item.edge_checks and item.left and item.left[0].startswith(letter):       # context words must be whole words
            lines.append(f"ignore sub @ALNUM {bt}{marked}{la};")
        if item.edge_checks and item.right and item.right[-1].startswith(letter):
            lines.append(f"ignore sub {bt}{marked}{la} @ALNUM;")
        if any(item.tags):
            lines.append(f"sub {bt}{body}{la};")
        else:
            lines.append(f"ignore sub {bt}{marked}{la};")
        return lines

    def flag_for(self, need):
        if not need:
            return "IgnoreMarks"
        vis = []
        for L, how in sorted(need.items()):
            for n in self.fam[L]:
                vis.append(f"{n}.dbl")
                if how == "D":
                    vis.append(f"{n}.tri")
        name = "VIS_" + "_".join(f"{'nt' if L == 'ñ' else L}{how}" for L, how in sorted(need.items()))
        return f"UseMarkFilteringSet {self.cls(name, vis)}"

    def emit_lookup(self, name, flag, items, preamble=()):
        if not items:
            return None
        body = [f"lookup {name} useExtension {{", f"  lookupflag {flag};"] + ["  " + l for l in preamble]
        n = 0
        for item in sorted(items, key=lambda it: (-it.size, -len(it.left))):     # longest first
            lines = self.rule_text(item)
            body += ["  " + l for l in lines]
            n += len(lines)
        body.append(f"}} {name};")
        self.blocks.append(body)
        self.stats[name] = n
        return name

    # ---------- the detection lookups ----------
    def plan_phrases(self, phrases, prefix):
        """Allowlist (tier None: protect) and phrase rules (tier m/a: tag). Returns lookup names."""
        pspecs = [PhraseSpec(p) for p in phrases]
        groups = assign_groups(pspecs)
        names = []
        for gi, group in enumerate(groups):
            items = []
            for ps in (p for p in pspecs if p.group == gi):
                ph = ps.phrase
                left, right = self.literal_seq(ph.left), self.literal_seq(ph.right)
                if ph.tier is None:                       # allowlist: letters only, any case and accents
                    targets = [self.literal_seq(ph.target, exact=ph.exact)]
                    tag = "PROT"
                    targets = [(seq, [tag] * len(seq)) for seq in targets]
                else:                                     # phrase: each target word is matched like a lexicon word
                    tag = f"TAG_{ph.tier.upper()}"
                    targets = [([], [])]
                    for wi, word in enumerate(ph.target.split()):
                        entry = Entry(word, strip_accents(word), "PHRASE", ph.tier, ph.lang, "word", False, ph.strict)
                        gap = (["space"], [None]) if wi else ([], [])
                        targets = [(seq + gap[0] + v, tags + gap[1] + [tag] * len(v))
                                   for seq, tags in targets for v in self.spec_variants(Spec(entry))]
                for seq, tags in targets:
                    items.append(Item(seq, tags, left, right, end_check=not ph.right, start_check=not ph.left))
                    items[-1].edge_checks = True
            names.append(self.emit_lookup(f"{prefix}{gi}", self.flag_for(group["need"]), items))
        return [n for n in names if n]

    def plan_forms(self, strict):
        """Lookups for lexicon forms, by kind and group. Returns {kind: [lookup names]}."""
        out = {}
        start = ["ignore sub @ALNUM @ALNUM';", "ignore sub @ALNUM @LEETSTART';"]
        digit = ["ignore sub @DIGITS' @NOTLETTER;"]
        prefix = "X" if strict else ""
        for kind, label, pre in (("literal", "LIT", start), ("word", "WORD", start + digit),
                                 ("stem", "STEM", start + digit), ("affix", "AFFIX", [])):
            names = []
            for gi, group in enumerate(self.groups):
                items = []
                for spec in self.specs:
                    e = spec.entry
                    k = "affix" if spec.kind in ("suffix", "infix") else spec.kind
                    if k != kind or spec.group != gi or e.strict != strict:
                        continue
                    for seq in self.spec_variants(spec):
                        items.append(Item(seq, self.tags_for(e, seq), end_check=spec.kind in ("literal", "word", "suffix")))
                names.append(self.emit_lookup(f"{prefix}{label}{gi}", self.flag_for(group["need"]), items, pre))
            out[kind] = [n for n in names if n]
        return out

    def plan_spaced(self, strict):
        items = []
        for e in self.entries:
            if not e.spaced or e.kind != "word" or len(e.norm) < 4 or e.strict != strict:
                continue
            tag = f"TAG_{self.default_tier(e).upper()}"
            for gap in (["@SEP"], ["@SEP", "@SEP"]):
                seq, tags = [], []
                for i, ch in enumerate(e.norm):
                    if i:
                        seq += gap
                        tags += [None] * len(gap)
                    seq.append(self.letter_class(ch, "X"))
                    tags.append(tag)
                items.append(Item(seq, tags, end_check=True))
        pre = ["ignore sub @ALNUM @ALNUM';"]
        return self.emit_lookup("XSPACED" if strict else "SPACED", "UseMarkFilteringSet @MARKS_DT", items, pre)

    def plan_context(self):
        items = []
        for cname, (side, words) in self.ctx_classes.items():
            for w in words:
                seq = self.literal_seq(w, double="DB")
                tags = [None] * len(seq)
                if side in ("next", "both"):
                    tags[0] = f"CTXTAG_{cname}"
                if side in ("prev", "both"):
                    if seq[-1].startswith("@DB_"):
                        raise SystemExit(f"context word '{w}' ends in a double letter; not supported on the prev side")
                    tags[-1] = f"CTXTAG_{cname}"
                items.append(Item(seq, tags, right=["@WORDCH"], end_check=False))
                items[-1].wordch = True
        body = ["lookup CTX useExtension {", "  lookupflag UseMarkFilteringSet @MARKS_DT;", "  ignore sub @WORDCH @ALNUM';"]
        for item in sorted(items, key=lambda it: -len(it.seq)):
            marked = " ".join(f"{c}'" for c in item.seq)
            rule = " ".join(f"{c}' lookup {t}" if t else f"{c}'" for c, t in zip(item.seq, item.tags))
            body += [f"  ignore sub {marked} @WORDCH;", f"  sub {rule};"]
        body.append("} CTX;")
        self.blocks.append(body)
        self.stats["CTX"] = 2 * len(items)

    def plan_tier(self):
        """One rule per row of the tier table. Bodies are marks, so IgnoreMarks lets a rule look
        from the head of a word straight to the space after it."""
        def ctx(value):
            return "@OTHERW" if value == "OTHER" else f"@CTX_{value}"
        body = ["lookup TIER {", "  lookupflag IgnoreMarks;"]
        n = 0
        for fam in self.model_fams:
            if fam not in self.heads:
                continue
            table = self.tiers[fam]
            for prev, nxt, tier in list(table["rules"]) + [[None, None, table["default"]]]:
                bt = f"{ctx(prev)} space " if prev else ""
                la = f" space {ctx(nxt)}" if nxt else ""
                body.append(f"  sub {bt}@HEAD_{fam}' lookup H2{tier.upper()}{la};")
                n += 1
        body.append("} TIER;")
        self.stats["TIER"] = n
        return body if n else None

    # ---------- feature code ----------
    def single(self, name, pairs):
        pairs = list(dict(pairs).items())
        self.fea.append(f"lookup {name} {{")
        self.fea += [f"  sub {a} by {b};" for a, b in pairs]
        self.fea.append(f"}} {name};")

    def build_fea(self):
        self.blocks = []
        order = []                                   # lookup names in running order, with the feature that owns them
        self.plan_context()
        allow = self.plan_phrases(self.allow, "ALLOW")
        phrase = self.plan_phrases([p for p in self.phrases if not p.strict], "PHRASE")
        xphrase = self.plan_phrases([p for p in self.phrases if p.strict], "XPHRASE")
        forms, xforms = self.plan_forms(False), self.plan_forms(True)
        spaced, xspaced = self.plan_spaced(False), self.plan_spaced(True)
        tier = self.plan_tier()
        blocks = self.blocks

        def named(names):
            return [b for b in blocks if b[0].split()[1] in names]

        f = self.fea
        f += ["languagesystem DFLT dflt;", "languagesystem latn dflt;"]
        self.define_classes()
        for name, glyphs in self.classes.items():
            f.append(f"@{name} = [{' '.join(glyphs)}];")
        f.append("table GDEF { GlyphClassDef , , @GDEFMARKS, ; } GDEF;")

        # helper lookups, only ever called from contextual rules
        single_ctx = [(f"{n}.c{c}", n) for L, c in self.single_ctx.items() for n in self.fam[L] if n in self.ctx_glyphs[c]]
        for t in "amt":
            self.single(f"TAG_{t.upper()}", [(n, f"{n}.{t}") for n in self.maskable] +
                        [(m, f"{self.base_of(m)}.{t}") for m in self.marks] + [(c, f"{n}.{t}") for c, n in single_ctx])
        self.single("PROT", [(n, f"{n}.p") for n in self.letters] + [(m, f"{self.base_of(m)}.p") for m in self.marks])
        for fam, names in self.heads.items():
            self.single(f"HEAD_{fam}", [(n, f"{n}.h{fam}") for n in names])
        all_heads = [(f"{n}.h{fam}", n) for fam, names in self.heads.items() for n in names]
        for t in "am":
            self.single(f"H2{t.upper()}", [(h, f"{n}.{t}") for h, n in all_heads] or [("space", "space")])
            self.single(f"T2{t.upper()}", [(f"{n}.t", f"{n}.{t}") for n in self.maskable])
        for c, names in self.ctx_glyphs.items():
            self.single(f"CTXTAG_{c}", [(n, f"{n}.c{c}") for n in names])
        for k in ("dbl", "rep"):
            self.single(f"TO_{k.upper()}", [(n, f"{n}.{k}") for n in self.letters])
        self.single("TO_TRI", [(f"{n}.dbl", f"{n}.tri") for n in self.letters])
        self.single("WIDEN", [(f"{n}.{t}", f"{n}.{t}w") for n in self.maskable for t in "am"])

        # 1. stretched letters
        f.append("lookup REP {")
        for L in LETTERS:
            k = "nt" if L == "ñ" else L
            fam = " ".join(self.fam[L])
            marked = " ".join(f"{n}.{s}" for n in self.fam[L] for s in ("dbl", "rep"))
            f.append(f"  sub [{marked}] [{fam}]' lookup TO_REP;")
            f.append(f"  sub [{fam}] [{fam}]' lookup TO_DBL;")
        f.append("} REP;")
        f += ["lookup REP2 {", "  sub @MARKS_DBL' lookup TO_TRI @MARKS_REP;", "} REP2;"]
        order += ["REP", "REP2"]

        def add(block_names, owner=None):
            for b in named(block_names):
                f.extend(b)
                order.append((b[0].split()[1], owner))

        add(allow)                 # before CTX: their context words are still plain letters
        add(phrase)
        add(xphrase, "ss04")
        add(["CTX"])
        for kind in ("literal", "word"):
            add(forms[kind])
            add(xforms[kind], "ss04")
        add([spaced] if spaced else [])
        add([xspaced] if xspaced else [], "ss04")
        for kind in ("stem", "affix"):
            add(forms[kind])
            add(xforms[kind], "ss04")
        f += ["lookup SPREAD_F {", "  sub @ANYTAG @SPREADABLE' lookup TAG_T;", "} SPREAD_F;",
              "lookup SPREAD_R {", "  rsub @SPREADABLE' @ANYTAG by @SPREAD_T;", "} SPREAD_R;"]
        order += ["SPREAD_F", "SPREAD_R"]
        if tier:
            f += tier
            order.append("TIER")
        f += ["lookup CASCADE_F {",
              "  sub @TAG_A @TAG_T' lookup T2A;",
              "  sub @TAG_M @TAG_T' lookup T2M;",
              "} CASCADE_F;",
              "lookup CASCADE_R {",
              "  rsub @TAG_T' @TAG_A by @TAG_A;",
              "  rsub @TAG_T' @TAG_M by @TAG_M;",
              "} CASCADE_R;"]
        order += ["CASCADE_F", "CASCADE_R"]
        ctx_all = [(f"{n}.c{c}", n) for c, names in self.ctx_glyphs.items() for n in names]
        self.single("CLEAN", [(m, self.base_of(m)) for m in self.marks] + ctx_all + [(f"{n}.p", n) for n in self.letters] +
                    [(f"{n}.t", f"{n}.m") for n in self.maskable] + [(h, f"{n}.m") for h, n in all_heads])
        f += ["lookup JOIN {", "  sub @FINAL' lookup WIDEN @FINAL;", "} JOIN;"]
        order += ["CLEAN", "JOIN"]

        # switches
        shown = [(f"{n}.{t}{w}", n, t) for n in self.maskable for t in "am" for w in ("", "w")]
        self.single("OFF", [(g, n) for g, n, _t in shown])
        self.single("LENIENT", [(g, n) for g, n, t in shown if t == "m"])
        self.single("HIGHLIGHT", [(g, f"{n}.h{t}") for g, n, t in shown])
        self.single("GRAWLIX", [(g, GRAWLIX[(3 * i + (i // 6)) % len(GRAWLIX)])
                                for i, n in enumerate(self.maskable) for g in (f"{n}.a", f"{n}.aw", f"{n}.m", f"{n}.mw")])
        # last, so it only sees what the switches above left masked; the bar glyphs come from make_glyphs
        self.single("BARS", [(f"{n}.{t}{w}", f"_bar{w}{self.hmtx[n][0]}")
                             for n in self.maskable for t in "am" for w in ("", "w")])

        always = [n if isinstance(n, str) else n[0] for n in order if isinstance(n, str) or n[1] is None]
        strict = [n[0] for n in order if not isinstance(n, str) and n[1] == "ss04"]
        for tag in DETECT_FEATURES:
            f.append(f"feature {tag} {{")
            f += [f"  lookup {n};" for n in always]
            f.append(f"}} {tag};")
        sets = {"ss05": ["OFF"], "ss02": ["LENIENT"], "ss01": ["HIGHLIGHT"], "ss03": ["GRAWLIX"], "ss04": strict,
                "ss06": ["BARS"]}
        for tag in ("ss04", "ss05", "ss02", "ss01", "ss03", "ss06"):
            if not sets[tag]:
                continue
            f.append(f"feature {tag} {{")
            f.append(f'  featureNames {{ name "{SETS[tag]}"; }};')
            f += [f"  lookup {n};" for n in sets[tag]]
            f.append(f"}} {tag};")
        return "\n".join(f) + "\n"

    # ---------- glyphs ----------
    def add_rect(self, name, x0, y0, x1, y1, adv):
        pen = TTGlyphPen(None)
        pen.moveTo((x0, y0))
        pen.lineTo((x0, y1))
        pen.lineTo((x1, y1))
        pen.lineTo((x1, y0))
        pen.closePath()
        self.glyf[name] = pen.glyph()
        self.hmtx[name] = (adv, x0)

    def add_composite(self, name, parts, adv):
        pen = TTGlyphPen(self.glyf)
        for part in parts:
            pen.addComponent(part, (1, 0, 0, 1, 0, 0))
        self.glyf[name] = pen.glyph()
        self.hmtx[name] = (adv, 0)

    def add_star(self):
        """The glyph every masked letter is drawn with. Returns its advance."""
        src = self.glyf["asterisk"]
        adv = round(self.hmtx["asterisk"][0] * STAR_SCALE * STAR_SPACING)
        dx = adv / 2 - STAR_SCALE * (src.xMin + src.xMax) / 2
        dy = STAR_CENTRE * self.upm / 1000 - STAR_SCALE * (src.yMin + src.yMax) / 2
        pen = TTGlyphPen(None)
        self.font.getGlyphSet()["asterisk"].draw(TransformPen(pen, (STAR_SCALE, 0, 0, STAR_SCALE, dx, dy)))
        self.glyf["_star"] = pen.glyph()
        self.hmtx["_star"] = (adv, 0)
        return adv

    def make_glyphs(self):
        u = self.upm / 1000
        bar, wide, ul = {}, {}, {}
        star = self.add_star()
        for name in self.maskable:
            adv = self.hmtx[name][0]
            if adv not in bar:
                bar[adv], wide[adv], ul[adv] = f"_bar{adv}", f"_barw{adv}", f"_ul{adv}"
                lo, hi = round(BAR_BOTTOM * u), round(BAR_TOP * u)
                self.add_rect(bar[adv], round(-BAR_OVERLAP * u), lo, adv + round(BAR_OVERLAP * u), hi, adv)
                self.add_rect(wide[adv], round(-BAR_OVERLAP * u), lo, adv + round(BAR_JOIN * u), hi, adv)
                self.add_rect(ul[adv], 0, round(-175 * u), adv, round(-105 * u), adv)
            for t in "am":
                self.add_composite(f"{name}.{t}", ["_star"], star)
                self.add_composite(f"{name}.{t}w", ["_star"], star)
                self.add_composite(f"{name}.h{t}", [name, ul[adv]], adv)
            self.add_composite(f"{name}.t", ["_star"], star)
        for fam, names in self.heads.items():
            for name in names:
                self.add_composite(f"{name}.h{fam}", ["_star"], star)
        for name in self.letters:
            for k in ("dbl", "tri", "rep", "p"):
                self.add_composite(f"{name}.{k}", [name], self.hmtx[name][0])
        for c, names in self.ctx_glyphs.items():
            for name in names:
                self.add_composite(f"{name}.c{c}", [name], self.hmtx[name][0])
        for name in self.glyf.keys():
            glyph = self.glyf[name]
            if glyph.isComposite():
                glyph.recalcBounds(self.glyf)
                self.hmtx[name] = (self.hmtx[name][0], getattr(glyph, "xMin", 0))
        self.font.setGlyphOrder(self.glyf.glyphOrder)
        # colour layers for highlight mode: the letter in the text colour, the underline in a palette colour
        layers = {}
        for name in self.maskable:
            adv = self.hmtx[name][0]
            layers[f"{name}.hm"] = [(name, 0xFFFF), (ul[adv], 0)]
            layers[f"{name}.ha"] = [(name, 0xFFFF), (ul[adv], 1)]
        self.font["COLR"] = buildCOLR(layers)
        self.font["CPAL"] = buildCPAL(PALETTES)

    def rename(self):
        name = self.font["name"]
        ps = f"{FILE_STEM}-{self.style}"
        old = name.getDebugName(0) or ""
        for rec in list(name.names):
            if rec.nameID in (1, 2, 3, 4, 6, 16, 17, 21, 22, 25):
                name.removeNames(nameID=rec.nameID)
        for nid, value in ((1, FAMILY_NAME), (2, self.style), (3, f"{ps};{VERSION}"),
                           (4, f"{FAMILY_NAME} {self.style}"), (5, f"Version {VERSION}"), (6, ps)):
            name.setName(value, nid, 3, 1, 0x409)
            name.setName(value, nid, 1, 0, 0)
        if FAMILY_NAME not in old:
            old = f"{old}. {FAMILY_NAME} additions 2026: profanity-masking OpenType rules."
        name.setName(old, 0, 3, 1, 0x409)
        bold = self.style == "Bold"
        os2, head = self.font["OS/2"], self.font["head"]
        os2.usWeightClass = STYLES[self.style]
        os2.fsSelection = (os2.fsSelection & ~0b1100001) | (0b100000 if bold else 0b1000000)
        head.macStyle = 1 if bold else 0

    def build(self):
        os.makedirs(BUILD, exist_ok=True)
        fea = self.build_fea()
        self.make_glyphs()
        if self.style == "Regular":
            with open(os.path.join(BUILD, "features.fea"), "w") as fh:
                fh.write(fea)
        addOpenTypeFeaturesFromString(self.font, fea, tables={"GSUB", "GDEF"})
        self.rename()
        epoch = int(os.environ.get("SOURCE_DATE_EPOCH", "1798761600"))    # fixed, so the same input gives the same bytes
        self.font["head"].created = self.font["head"].modified = epoch - (-2082844800)
        self.font.recalcTimestamp = False
        ttf = os.path.join(BUILD, f"{FILE_STEM}-{self.style}.ttf")
        self.font.save(ttf)
        web = TTFont(ttf, recalcTimestamp=False)
        web["post"].formatType = 3.0          # drop glyph names from the web font
        web.flavor = "woff2"
        woff2 = os.path.join(BUILD, f"{FILE_STEM}-{self.style}.woff2")
        web.save(woff2)
        gsub = self.font["GSUB"].table
        return {
            "forms": len(self.entries),
            "forms_strict": sum(e.strict for e in self.entries),
            "phrases": len(self.phrases),
            "allow": len(self.allow),
            "context_words": sum(len(w) for _, w in self.ctx_classes.values()),
            "rule_groups": [{"need": g["need"], "letters": "".join(sorted(g["relevant"]))} for g in self.groups],
            "rules_per_lookup": self.stats,
            "rules_total": sum(self.stats.values()),
            "gsub_lookups": len(gsub.LookupList.Lookup),
            "glyphs": len(self.font.getGlyphOrder()),
            "dictionary_guard": sorted(f"{a}->{b}" for a, b in set(self.guard)),
            "ttf_bytes": os.path.getsize(ttf),
            "woff2_bytes": os.path.getsize(woff2),
        }


def main():
    dictionary = load_dictionary()
    info = {}
    for style in STYLES:
        info[style] = Builder(style, dictionary).build()
        print(style, json.dumps({k: v for k, v in info[style].items() if k not in ("rule_groups", "dictionary_guard")}))
    out = dict(info["Regular"], family=FAMILY_NAME, version=VERSION,
               styles={s: {"ttf_bytes": i["ttf_bytes"], "woff2_bytes": i["woff2_bytes"]} for s, i in info.items()})
    with open(os.path.join(BUILD, "build_info.json"), "w") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print("rule groups:", out["rule_groups"])
    print("dictionary guard:", out["dictionary_guard"])


if __name__ == "__main__":
    main()
