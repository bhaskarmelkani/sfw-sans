#!/usr/bin/env python3
"""Compile the lexicon, the context classes and the tier table into a font.

    base/DMSans[opsz,wght].ttf  ->  build/SansTacos-Regular.ttf / .woff2

Everything the font does at draw time is OpenType substitution inside `calt`:

  REP        mark stretched letters:  fuuuck -> f u u.dbl u.rep c k
             (.dbl / .rep look identical to the letter; later lookups skip them)
  CTX        tag the first / last letter of context words (you, madre, idiot ...)
  DETECT_B   words whose spelling has a double letter (ass, polla): .dbl is visible
  DETECT_A   all other words: .dbl and .rep are skipped, so stretching is free
  PREFIX_*   stems: any word that starts with fuck..., mierd...
  SPREAD     carry the tag over the rest of the word (suffixes, stretched letters)
  CLEAN      turn every helper glyph back into the plain letter

A tagged letter is a separate glyph: `a.m` (mild) or `a.a` (strong). By default
both draw a bar. ss01 swaps them for underlined letters, ss02 un-masks the mild
tier, ss03 draws comic-strip symbols.
"""
import json
import os
import sys

from fontTools import subset
from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (BUILD, FIRST_SYM, FIXED_FAMILIES, LEET_DIG, LEET_MID, LEET_SYM, ROOT, WILDCARDS,
                    Reference, collapse, parse_allow, parse_context, parse_lexicon, rle, strip_accents)

BASE_FONT = os.path.join(ROOT, "base", "DMSans[opsz,wght].ttf")
FAMILY_NAME = "Sans Tacos"
PS_NAME = "SansTacos-Regular"
VERSION = "0.1"

LOWER = "abcdefghijklmnopqrstuvwxyz"
ACCENTS = {"a": "áàâäã", "e": "éèêë", "i": "íìîï", "o": "óòôöõ", "u": "úùûü"}
KEEP = (list(range(0x20, 0x7F)) + list(range(0xA0, 0x100)) +
        [0x152, 0x153, 0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026, 0x2039, 0x203A, 0x20AC, 0x2122])
PALETTES = [  # mild, strong
    [(0.90, 0.62, 0.00, 1.0), (0.86, 0.15, 0.15, 1.0)],   # light backgrounds
    [(1.00, 0.78, 0.24, 1.0), (1.00, 0.42, 0.42, 1.0)],   # dark backgrounds (font-palette: dark)
]
GRAWLIX = ["numbersign", "at", "dollar", "percent", "ampersand", "exclam"]
# symbol index per maskable glyph, chosen so lexicon words rarely repeat a symbol side by side
GRAWLIX_ORDER = [4, 0, 2, 4, 4, 2, 0, 4, 2, 3, 3, 0, 0, 0, 3, 5, 1, 2, 0, 3, 2, 4, 4, 3, 5, 1, 3, 1, 1, 3, 3, 5, 5, 4, 4, 1, 4, 5, 3, 2, 2, 4, 1, 3, 3, 4, 1, 2, 2, 4, 5, 5, 3, 3, 4, 0, 5, 2, 1, 2, 1, 5, 2, 0, 4, 3, 1, 3, 5, 5, 3, 3, 2, 4, 5, 1, 2, 5, 5, 5, 5, 5, 5, 1, 5, 2, 0, 0, 3, 3, 4, 1, 3, 1, 2, 0, 0, 5, 0, 5, 2, 0, 0, 5, 4, 0, 0, 4, 0, 1, 1, 5, 3, 2, 1, 0, 0, 5, 1, 2, 3, 0, 1, 1, 0, 5, 1, 0]


def key(ch):
    """Class-name-safe key for a letter."""
    return "nt" if ch == "ñ" else ch


def prepare_base():
    vf = TTFont(BASE_FONT)
    font = instancer.instantiateVariableFont(vf, {"wght": 400, "opsz": 14})
    opts = subset.Options()
    opts.layout_features = ["kern"]
    opts.name_IDs = ["*"]
    opts.glyph_names = True
    opts.notdef_outline = True
    opts.hinting = False
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=KEEP)
    sub.subset(font)
    for tag in ("GSUB", "STAT", "GDEF", "DSIG"):
        if tag in font:
            del font[tag]
    return font


class Builder:
    def __init__(self):
        self.font = prepare_base()
        self.cmap = self.font.getBestCmap()
        self.glyf = self.font["glyf"]
        self.hmtx = self.font["hmtx"]
        self.upm = self.font["head"].unitsPerEm
        self.entries = parse_lexicon()
        self.ctx_classes, _ = parse_context()
        self.allow = parse_allow()
        table_path = os.path.join(BUILD, "tier_table.json")
        self.tiers = json.load(open(table_path))["families"] if os.path.exists(table_path) else {}
        self.fea = []
        self.stats = {}
        self.skipped_stretch = []
        self.load_dictionary()
        # single-letter context words (u, a): spaced-out spellings must still see through their tags
        self.single_ctx = {w: c for c, (_side, words) in self.ctx_classes.items() for w in words if len(w) == 1}

    def load_dictionary(self):
        """Ordinary English and Spanish words, used to stop 'stretched letter' matching
        from swallowing real words (asses + s = assess)."""
        self.dict, self.by_collapse = set(), {}
        try:
            from wordfreq import top_n_list
        except ImportError:
            print("wordfreq not installed: stretched-letter collision check skipped")
            return
        ref = Reference()
        for lang in ("en", "es"):
            for w in top_n_list(lang, 150000):
                n = strip_accents(w)
                if n.isalpha() and ref.lookup(n) is None:
                    self.dict.add(n)
        for w in self.dict:
            c = collapse(w, 1)
            if c != w:
                self.by_collapse.setdefault(c, []).append(w)

    # ---------- glyph helpers ----------
    def g(self, ch):
        return self.cmap[ord(ch)]

    def letters(self, L):
        """Plain glyphs for one letter: both cases plus accented forms."""
        if L == "ñ":
            return [self.g("ñ"), self.g("Ñ")]
        chars = L + L.upper() + ACCENTS.get(L, "") + ACCENTS.get(L, "").upper()
        return [self.g(c) for c in chars]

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

    def make_glyphs(self):
        u = self.upm / 1000
        letters = [l for L in LOWER for l in self.letters(L)] + self.letters("ñ")
        symbols = [self.g(c) for c in "".join(LEET_SYM.values()) + "".join(sorted(set(LEET_DIG.values()))) + WILDCARDS]
        self.maskable = list(dict.fromkeys(letters + symbols))
        self.repeatable = [self.g(c) for c in LOWER + LOWER.upper()]
        self.ctxable = letters
        bar, ul = {}, {}
        for name in self.maskable:
            adv = self.hmtx[name][0]
            if adv not in bar:
                bar[adv] = f"_bar{adv}"
                self.add_rect(bar[adv], round(-14 * u), round(-70 * u), adv + round(14 * u), round(600 * u), adv)   # overlap hides seams between letters
                ul[adv] = f"_ul{adv}"
                self.add_rect(ul[adv], 0, round(-175 * u), adv, round(-105 * u), adv)
            for t in "ma":
                self.add_composite(f"{name}.{t}", [bar[adv]], adv)
                self.add_composite(f"{name}.h{t}", [name, ul[adv]], adv)
        for name in self.repeatable:
            adv = self.hmtx[name][0]
            self.add_composite(f"{name}.dbl", [name], adv)
            self.add_composite(f"{name}.rep", [name], adv)
        for cls in self.ctx_classes:
            for name in self.ctxable:
                self.add_composite(f"{name}.c{cls}", [name], self.hmtx[name][0])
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

    # ---------- feature code ----------
    def cls(self, name, glyphs):
        self.fea.append(f"@{name} = [{' '.join(glyphs)}];")

    def define_classes(self):
        alpha = [n for cp, n in self.cmap.items() if chr(cp).isalpha()]
        digits = [self.g(c) for c in "0123456789"]
        tagged = [f"{n}.{t}" for n in self.maskable for t in "ma"]
        dbl = [f"{n}.dbl" for n in self.repeatable]
        rep = [f"{n}.rep" for n in self.repeatable]
        ctx = [f"{n}.c{c}" for c in self.ctx_classes for n in self.ctxable]
        self.cls("ALNUM", list(dict.fromkeys(alpha + digits)) + dbl + rep + ctx + tagged)
        self.cls("OTHERW", list(dict.fromkeys(alpha + digits)) + tagged)
        self.cls("UPPER", [n for cp, n in self.cmap.items() if chr(cp).isupper()])
        self.cls("SEP", [self.g(c) for c in " .-_"])
        self.cls("LEETSTART", [self.g(c) for c in sorted(set(FIRST_SYM.values()))])
        self.cls("W", [self.g(c) for c in WILDCARDS])
        self.cls("WORDCH", ["@ALNUM"] + [self.g(c) for c in "*#_-@$+"])   # for context words: symbols that glue leet words together
        self.cls("TAG_M", [f"{n}.m" for n in self.maskable])
        self.cls("TAG_A", [f"{n}.a" for n in self.maskable])
        self.cls("MARKS_DBL", dbl)
        self.cls("MARKS_REP", rep)
        self.cls("GDEFMARKS", dbl + rep)
        self.cls("SPREADABLE", [l for L in LOWER for l in self.letters(L)] + self.letters("ñ") + dbl + rep)
        for c in self.ctx_classes:
            self.cls(f"CTX_{c}", [f"{n}.c{c}" for n in self.ctxable])
        for L in LOWER + "ñ":
            k = key(L)
            base = self.letters(L)
            sym = [self.g(c) for c in LEET_SYM.get(L, "")]
            dig = [self.g(c) for c in LEET_DIG.get(L, "")]
            mid = [self.g(c) for c in LEET_MID.get(L, "") + LEET_MID.get(L, "").upper()]
            first = [self.g(c) for c in FIRST_SYM.get(L, "")]
            wild = [self.g(c) for c in WILDCARDS]
            self.cls(f"S_{k}", base)                               # short words and literals: letters only
            self.cls(f"F_{k}", base + first)                       # first letter of a word
            self.cls(f"M_{k}", list(dict.fromkeys(base + sym + dig + mid + wild)))   # inside a word
            self.cls(f"E_{k}", base + sym + dig)                   # last letter of a word
            if L != "ñ":
                self.cls(f"D_{k}", [f"{self.g(L)}.dbl", f"{self.g(L.upper())}.dbl"])
            if sym or dig:
                self.cls(f"Y_{k}", sym + dig)                      # leet pair for a double letter: a$$
            if L in self.single_ctx:                               # spaced spellings: also accept the context-tagged letter
                self.cls(f"X_{k}", base + [f"{n}.c{self.single_ctx[L]}" for n in base])
            else:
                self.cls(f"X_{k}", base)

    # ---------- sequences ----------
    def literal_seq(self, text, dbl_visible, exact=False):
        """Glyph-class sequence for literal text (context words, allowlist context)."""
        seq = []
        if exact:
            return [f"[{self.g(c)}]" for c in text]
        i = 0
        parts = text.split("@Upper")
        for pi, part in enumerate(parts):
            if pi:
                seq.append("@UPPER")
            for ch, n in rle(strip_accents(part)):
                if ch == " ":
                    seq += ["space"] * n
                elif ch in LOWER + "ñ":
                    seq.append(f"@S_{key(ch)}")
                    if n >= 2 and dbl_visible and ch != "ñ":
                        seq.append(f"@D_{key(ch)}")
                    elif n >= 2 and ch == "ñ":
                        seq += [f"@S_{key(ch)}"] * (n - 1)
                else:
                    seq += [f"[{self.g(ch)}]"] * n
        return seq

    def form_variants(self, entry):
        """All class sequences that match one lexicon form. Returns (uses_dbl, [seq])."""
        if entry.kind == "literal":
            seq = []
            for c in entry.norm:
                seq.append(f"@S_{key(c)}" if c in LOWER + "ñ" else f"[{self.g(c)}]")
            return False, [seq]
        runs = rle(entry.norm)
        short = len(entry.norm) <= 3
        has_dbl = any(n >= 2 for _, n in runs)
        base = []
        for i, (ch, n) in enumerate(runs):
            k = key(ch)
            if short:
                role = "S"
            elif i == 0:
                role = "F"
            elif i == len(runs) - 1 and entry.kind != "stem":
                role = "E"
            else:
                role = "M"
            if n == 1:
                base.append([f"@{role}_{k}"])
            else:
                base.append([f"@S_{k}", f"@D_{k}"])
        word = entry.norm

        def stretched(i):
            """The spelling with run i doubled, e.g. asses -> assess."""
            return "".join(c * (2 if j == i and n == 1 else n) for j, (c, n) in enumerate(runs))

        if entry.kind == "stem":
            return has_dbl, [[c for part in base for c in part]]
        if not has_dbl and not [w for w in self.by_collapse.get(word, []) if w != word]:
            return False, [[c for part in base for c in part]]      # lookup A: any stretching is fine
        variants = [base]
        for i, (ch, n) in enumerate(runs):
            if n == 1 and ch != "ñ":           # one stretched letter: assholeee
                if stretched(i) in self.dict:
                    self.skipped_stretch.append(f"{word}->{stretched(i)}")
                    continue
                v = [list(p) for p in base]
                v[i] = v[i] + [f"@D_{key(ch)}"]
                variants.append(v)
            if n >= 2 and not short and (ch in LEET_SYM or ch in LEET_DIG):   # a$$hole
                v = [list(p) for p in base]
                v[i] = [f"@Y_{key(ch)}", f"@Y_{key(ch)}"]
                variants.append(v)
            if n >= 2 and not short:                                           # a**hole, po*la
                for pair in (["@W", "@W"], ["@W", f"@S_{key(ch)}"], [f"@S_{key(ch)}", "@W"]):
                    v = [list(p) for p in base]
                    v[i] = pair
                    variants.append(v)
        return True, [[c for part in v for c in part] for v in variants]

    def spaced_variant(self, entry):
        if not entry.spaced or entry.kind != "word" or len(entry.norm) < 4:
            return None
        seq = []
        for i, ch in enumerate(entry.norm):
            if i:
                seq.append("@SEP")
            seq.append(f"@X_{key(ch)}")
        return seq

    def tier_rules(self, entry):
        """[(prev, next, tier)] in priority order, ending with the default."""
        fam = entry.family
        if fam in FIXED_FAMILIES or fam not in self.tiers:
            return [(None, None, entry.tier)]
        t = self.tiers[fam]
        return [(p, n, x) for p, n, x in t["rules"]] + [(None, None, t["default"])]

    @staticmethod
    def ctx_glyph(value):
        return "@OTHERW" if value == "OTHER" else f"@CTX_{value}"

    def rule_lines(self, seq, rules, end_check, tag_positions=None):
        marked = " ".join(f"{c}'" for c in seq)
        lines = [f"ignore sub {marked} @ALNUM;"] if end_check else []
        for prev, nxt, tier in rules:
            body = " ".join(
                f"{c}' lookup TAG_{tier.upper()}" if (tag_positions is None or i in tag_positions) else f"{c}'"
                for i, c in enumerate(seq))
            bt = f"{self.ctx_glyph(prev)} space " if prev else ""
            la = f" space {self.ctx_glyph(nxt)}" if nxt else ""
            lines.append(f"sub {bt}{body}{la};")
        return lines

    def allow_rules(self):
        """Allowlist -> ignore rules, split by which detection lookup the target lives in."""
        by_norm = {e.norm: e for e in self.entries if e.kind == "word"}
        out = {True: [], False: []}
        for phrase in self.allow:
            left, rest = phrase.split("[", 1)
            target, right = rest.split("]", 1)
            exact = target.startswith("=")
            word = target.lstrip("=")
            entry = by_norm[strip_accents(word)]
            uses_dbl, variants = self.form_variants(entry)
            if exact:
                variants = [self.literal_seq(word, uses_dbl, exact=True)]
            bt = " ".join(self.literal_seq(left, uses_dbl))
            la = " ".join(self.literal_seq(right, uses_dbl))
            for seq in variants:
                marked = " ".join(f"{c}'" for c in seq)
                out[uses_dbl].append(f"ignore sub {bt} {marked} {la};".replace("  ", " "))
        return out

    def detection_lookups(self):
        allow = self.allow_rules()
        groups = {("word", True): [], ("word", False): [], ("stem", True): [], ("stem", False): []}
        for e in self.entries:
            uses_dbl, variants = self.form_variants(e)
            kind = "stem" if e.kind == "stem" else "word"
            rules = self.tier_rules(e)
            for seq in variants:
                r = rules if kind == "word" else [(None, None, e.tier)]
                groups[(kind, uses_dbl)].append((len(seq), self.rule_lines(seq, r, end_check=(kind == "word"))))
            sp = self.spaced_variant(e)
            if sp:
                letters = set(range(0, len(sp), 2))
                default = [rules[-1]]
                groups[("word", False)].append((len(sp), self.rule_lines(sp, default, True, tag_positions=letters)))
        names = {("word", True): "DETECT_B", ("word", False): "DETECT_A",
                 ("stem", True): "PREFIX_B", ("stem", False): "PREFIX_A"}
        for (kind, uses_dbl), items in groups.items():
            name = names[(kind, uses_dbl)]
            flag = "MarkAttachmentType @MARKS_DBL" if uses_dbl else "IgnoreMarks"
            body = [f"lookup {name} useExtension {{", f"  lookupflag {flag};",
                    "  ignore sub @ALNUM @ALNUM';", "  ignore sub @ALNUM @LEETSTART';"]
            if kind == "word":
                body += ["  " + l for l in allow[uses_dbl]]
            n = 0
            for _len, lines in sorted(items, key=lambda it: -it[0]):   # longest first
                body += ["  " + l for l in lines]
                n += len(lines)
            body.append(f"}} {name};")
            self.fea += body
            self.stats[name] = n

    def context_lookup(self):
        items = []
        for cname, (side, words) in self.ctx_classes.items():
            for w in words:
                seq = self.literal_seq(w, dbl_visible=True)
                tag = set()
                if side in ("next", "both"):
                    tag.add(0)
                if side in ("prev", "both"):
                    if seq[-1].startswith("@D_"):
                        raise SystemExit(f"context word '{w}' ends in a double letter; not supported on the prev side")
                    tag.add(len(seq) - 1)
                marked = " ".join(f"{c}'" for c in seq)
                body = " ".join(f"{c}' lookup CTXTAG_{cname}" if i in tag else f"{c}'" for i, c in enumerate(seq))
                items.append((len(seq), [f"ignore sub {marked} @WORDCH;", f"sub {body};"]))
        body = ["lookup CTX useExtension {", "  lookupflag MarkAttachmentType @MARKS_DBL;", "  ignore sub @WORDCH @ALNUM';"]
        for _len, lines in sorted(items, key=lambda it: -it[0]):
            body += ["  " + l for l in lines]
        body.append("} CTX;")
        self.fea += body
        self.stats["CTX"] = 2 * len(items)

    def build_fea(self):
        f = self.fea
        f += ["languagesystem DFLT dflt;", "languagesystem latn dflt;"]
        self.define_classes()
        f.append("table GDEF { GlyphClassDef , , @GDEFMARKS, ; } GDEF;")
        # helper lookups, only ever called from contextual rules
        for t in "ma":
            f.append(f"lookup TAG_{t.upper()} {{")
            f += [f"  sub {n} by {n}.{t};" for n in self.maskable]
            f += [f"  sub {n}.{s} by {n}.{t};" for n in self.repeatable for s in ("dbl", "rep")]
            f += [f"  sub {n}.c{c} by {n}.{t};" for L, c in self.single_ctx.items() for n in self.letters(L)]
            f.append(f"}} TAG_{t.upper()};")
        for c in self.ctx_classes:
            f.append(f"lookup CTXTAG_{c} {{")
            f += [f"  sub {n} by {n}.c{c};" for n in self.ctxable]
            f.append(f"}} CTXTAG_{c};")
        # 1. stretched letters
        f.append("lookup REP {")
        for L in LOWER:
            lo, up = self.g(L), self.g(L.upper())
            for x in (lo, up):
                f.append(f"  sub [{lo}.dbl {up}.dbl {lo}.rep {up}.rep] {x}' by {x}.rep;")
                f.append(f"  sub [{lo} {up}] {x}' by {x}.dbl;")
        f.append("} REP;")
        self.context_lookup()
        self.detection_lookups()
        f += ["lookup SPREAD {",
              "  sub @TAG_M @SPREADABLE' lookup TAG_M;",
              "  sub @TAG_A @SPREADABLE' lookup TAG_A;",
              "} SPREAD;"]
        f.append("lookup CLEAN {")
        f += [f"  sub {n}.{s} by {n};" for n in self.repeatable for s in ("dbl", "rep")]
        f += [f"  sub {n}.c{c} by {n};" for c in self.ctx_classes for n in self.ctxable]
        f.append("} CLEAN;")
        f.append("lookup LENIENT {")
        f += [f"  sub {n}.m by {n};" for n in self.maskable]
        f.append("} LENIENT;")
        f.append("lookup HIGHLIGHT {")
        f += [f"  sub {n}.{t} by {n}.h{t};" for n in self.maskable for t in "ma"]
        f.append("} HIGHLIGHT;")
        f.append("lookup GRAWLIX {")
        f += [f"  sub {n}.{t} by {GRAWLIX[GRAWLIX_ORDER[i % len(GRAWLIX_ORDER)]]};" for i, n in enumerate(self.maskable) for t in "ma"]
        f.append("} GRAWLIX;")
        f += ["feature calt {", "  lookup REP;", "  lookup CTX;", "  lookup DETECT_B;", "  lookup DETECT_A;",
              "  lookup PREFIX_B;", "  lookup PREFIX_A;", "  lookup SPREAD;", "  lookup CLEAN;", "} calt;",
              "feature ss02 { lookup LENIENT; } ss02;",
              "feature ss01 { lookup HIGHLIGHT; } ss01;",
              "feature ss03 { lookup GRAWLIX; } ss03;"]
        return "\n".join(f) + "\n"

    def rename(self):
        name = self.font["name"]
        for rec in list(name.names):
            if rec.nameID in (1, 2, 3, 4, 6, 16, 17, 21, 22, 25):
                name.removeNames(nameID=rec.nameID)
        for nid, value in ((1, FAMILY_NAME), (2, "Regular"), (3, f"{PS_NAME};{VERSION}"),
                           (4, f"{FAMILY_NAME} Regular"), (5, f"Version {VERSION}"), (6, PS_NAME)):
            name.setName(value, nid, 3, 1, 0x409)
            name.setName(value, nid, 1, 0, 0)
        old = name.getDebugName(0) or ""
        note = f"{old}. Sans Tacos additions 2026: profanity-masking OpenType rules."
        name.setName(note, 0, 3, 1, 0x409)

    def build(self):
        os.makedirs(BUILD, exist_ok=True)
        self.make_glyphs()
        fea = self.build_fea()
        with open(os.path.join(BUILD, "features.fea"), "w") as fh:
            fh.write(fea)
        addOpenTypeFeaturesFromString(self.font, fea, tables={"GSUB", "GDEF"})
        self.rename()
        ttf = os.path.join(BUILD, f"{PS_NAME}.ttf")
        self.font.save(ttf)
        web = TTFont(ttf)
        web["post"].formatType = 3.0          # drop glyph names from the web font
        web.flavor = "woff2"
        woff2 = os.path.join(BUILD, f"{PS_NAME}.woff2")
        web.save(woff2)
        gsub = self.font["GSUB"].table
        info = {
            "forms": len(self.entries),
            "context_words": sum(len(w) for _, w in self.ctx_classes.values()),
            "rules_per_lookup": self.stats,
            "rules_total": sum(self.stats.values()),
            "gsub_lookups": len(gsub.LookupList.Lookup),
            "glyphs": len(self.font.getGlyphOrder()),
            "stretch_variants_dropped_for_real_words": sorted(set(self.skipped_stretch)),
            "ttf_bytes": os.path.getsize(ttf),
            "woff2_bytes": os.path.getsize(woff2),
        }
        with open(os.path.join(BUILD, "build_info.json"), "w") as fh:
            json.dump(info, fh, indent=1)
        print(json.dumps(info, indent=1))


if __name__ == "__main__":
    Builder().build()
