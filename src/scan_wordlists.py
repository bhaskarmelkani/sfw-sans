#!/usr/bin/env python3
"""False-alarm scan: shape the most common English and Spanish words one by one
and list every word the font masks. Writes build/scan_report.md and
build/scan_masked.tsv. Needs `pip install wordfreq`.

A masked word is "unexpected" when the Python reference (rules.Reference), which
reads the same lexicon, says it should not be masked: that is a compiler bug.
Every masked word, expected or not, goes into scan_masked.tsv with its
frequency, because a word the lexicon masks on purpose can still be a word
people use innocently. That list is for a person to read.
"""
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import BUILD, parse_allow, strip_accents
from rules import Reference, load_dictionary
from shape import Shaper, tier_of

N = 100000


def shape(shaper, text, features=None):
    """(any character masked, helper glyphs left behind) from one shaping call."""
    hit = left = False
    for name, _ in shaper.glyphs(text, features):
        if tier_of(name):
            hit = True
        elif "." in name and name != ".notdef" and not name.startswith("<"):
            left = True
    return hit, left


def main():
    from wordfreq import top_n_list, zipf_frequency
    shaper = Shaper()
    dictionary = load_dictionary()
    ref = Reference(dictionary=dictionary)
    strict = Reference(entries=ref.entries, dictionary=dictionary, strict=True)
    never = {strip_accents(p.target) for p in parse_allow() if not p.left and not p.right and not p.exact}   # [word] lines in allow.txt

    def expected(reference, w):
        """The lexicon entry that should mask w (any of its parts: shit's), or None."""
        for part in re.split(r"[^\w]+", w):
            entry = reference.lookup(part) if part and strip_accents(part) not in never else None
            if entry:
                return entry
        return None

    lines = ["# Word-list scan", "",
             f"Each of the {N:,} most common words per language was shaped alone (lower case, Capitalised and "
             "UPPER CASE) and inside a sentence, with and without the strict set (ss04).", ""]
    rows = []
    for lang in ("en", "es"):
        words = [w for w in top_n_list(lang, N) if " " not in w]
        t0 = time.time()
        masked, unexpected, missing, leftovers, shaped = 0, [], [], 0, 0
        for w in words:
            results = [shape(shaper, t) for t in (w, w.capitalize(), w.upper(), f"x {w} x")]
            shaped += len(results) + 1
            leftovers += sum(left for _hit, left in results)
            hit = any(h for h, _left in results)
            entry = expected(ref, w)
            if hit:
                masked += 1
                rows.append((lang, w, f"{zipf_frequency(w, lang):.2f}", entry.form if entry else "?", entry.family if entry else "?"))
                if entry is None:
                    unexpected.append(w)
            elif entry is not None:
                missing.append(w)
            if shape(shaper, w, {"ss04": True})[0] and not hit and expected(strict, w) is None:
                unexpected.append(w + " (strict)")
        dt = time.time() - t0
        lines += [f"## {lang}", "",
                  f"- words scanned: {len(words):,}",
                  f"- masked: {masked:,} (see scan_masked.tsv)",
                  f"- masked although the reference says no (compiler bug): {len(unexpected)}",
                  f"- not masked although the reference says yes (compiler bug): {len(missing)}",
                  f"- strings that left helper glyphs behind: {leftovers}",
                  f"- scan speed, shaping plus the Python reference: {shaped / dt:,.0f} strings per second", ""]
        lines += [f"  - unexpected: {w}" for w in unexpected] + [f"  - missing: {w}" for w in missing]
        lines.append("")
    with open(os.path.join(BUILD, "scan_masked.tsv"), "w", encoding="utf-8") as fh:
        fh.write("lang\tword\tzipf\tform\tfamily\n")
        for r in sorted(rows, key=lambda r: (r[0], -float(r[2]))):
            fh.write("\t".join(r) + "\n")
    report = "\n".join(lines)
    with open(os.path.join(BUILD, "scan_report.md"), "w") as fh:
        fh.write(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
