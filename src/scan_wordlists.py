#!/usr/bin/env python3
"""False-alarm scan: shape the most common English and Spanish words one by one
and list every word the font masks that the lexicon does not intend to mask.
Writes build/scan_report.md. Needs `pip install wordfreq`.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import BUILD, Reference
from shape import Shaper

N = 100000


def main():
    from wordfreq import top_n_list
    shaper, ref = Shaper(), Reference()
    lines = ["# Word-list scan", "",
             f"Each of the {N:,} most common words per language was shaped alone, "
             "then again in lower case inside a sentence.", ""]
    for lang in ("en", "es"):
        words = [w for w in top_n_list(lang, N) if " " not in w]
        t0 = time.time()
        masked, unexpected, leftovers = 0, [], 0
        for w in words:
            for text in (w, f"x {w} x"):
                if shaper.leftovers(text):
                    leftovers += 1
            if any(shaper.tags(w)):
                masked += 1
                if ref.lookup(w) is None:
                    unexpected.append(w)
        dt = time.time() - t0
        lines += [f"## {lang}", "",
                  f"- words scanned: {len(words):,}",
                  f"- masked: {masked:,} (all of them lexicon words or their variants unless listed below)",
                  f"- masked but not in the lexicon: {len(unexpected)}",
                  f"- words that left helper glyphs behind: {leftovers}",
                  f"- shaping speed: {3 * len(words) / dt:,.0f} strings per second", ""]
        lines += [f"  - {w}" for w in unexpected]
        lines.append("")
    report = "\n".join(lines)
    with open(os.path.join(BUILD, "scan_report.md"), "w") as fh:
        fh.write(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
