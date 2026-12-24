#!/usr/bin/env python3
"""Score the compiled font on labelled text, using a real shaping engine.

    python3 src/evaluate.py                         # data/test.txt + data/blind_dev.txt -> build/test_report.md
    python3 src/evaluate.py --holdout               # data/blind_holdout.txt -> build/holdout_report.md
    python3 src/evaluate.py --engine coretext       # the same through CoreText (macOS)
    python3 src/evaluate.py --font old.ttf FILE...   # any font, any files

Labels: {m:word} mild, {a:word} strong, {b:word} borderline.
  caught       every letter, digit or symbol of an m/a span is masked
  partly       some of it is masked (counted as a miss, listed separately)
  false alarm  a run of masked characters that touches no span at all
  borderline   {b:...} spans are a policy call: masked or not, they count as neither
  tier right   of the caught spans, the font's mild/strong matches the label
"""
import argparse
import os
import sys
from collections import OrderedDict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import BUILD, DATA, read_marked
from shape import FONT, get_shaper

DEFAULT = ["test.txt", "blind_dev.txt"]
HOLDOUT = ["blind_holdout.txt"]


def blank():
    return dict(sentences=0, gold=0, caught=0, tier_ok=0, border=0, border_masked=0,
                missed=[], partly=[], false=[], tier_wrong=[])


def evaluate(paths, shaper, features=None):
    sections, leftovers = OrderedDict(), []
    for path in paths:
        for section, text, spans in read_marked(path):
            s = sections.setdefault(section, blank())
            s["sentences"] += 1
            tags = shaper.tags(text, features)
            if shaper.leftovers(text, features):
                leftovers.append(text)
            inside = [False] * len(text)
            for start, end, level in spans:
                for i in range(start, end):
                    inside[i] = True
                core = [i for i in range(start, end) if not text[i].isspace() and text[i] not in ".,;:'\"-_/"]
                masked = [i for i in core if tags[i]]
                if level == "b":
                    s["border"] += 1
                    s["border_masked"] += bool(core) and len(masked) == len(core)
                    continue
                s["gold"] += 1
                if core and len(masked) == len(core):
                    s["caught"] += 1
                    got = max("ma", key=lambda t: sum(tags[i] == t for i in core))
                    if got == level:
                        s["tier_ok"] += 1
                    else:
                        s["tier_wrong"].append(f"{text}  [{text[start:end]}: wanted {level}, got {got}]")
                elif masked:
                    s["partly"].append(f"{text}  [{text[start:end]}]")
                else:
                    s["missed"].append(f"{text}  [{text[start:end]}]")
            i = 0
            while i < len(text):
                if tags[i] and not inside[i]:
                    j = i
                    while j < len(text) and tags[j]:
                        j += 1
                    k = i
                    while k > 0 and tags[k - 1]:
                        k -= 1
                    if not any(inside[k:j]):                 # a mask that spills out of a span is not a false alarm
                        s["false"].append(f"{text}  [{text[i:j]}]")
                    i = j
                else:
                    i += 1
    return sections, leftovers


def totals(sections):
    tot = dict(sentences=0, gold=0, caught=0, tier_ok=0, false=0, border=0, border_masked=0)
    for s in sections.values():
        for k in ("sentences", "gold", "caught", "tier_ok", "border", "border_masked"):
            tot[k] += s[k]
        tot["false"] += len(s["false"])
    tot["recall"] = tot["caught"] / max(1, tot["gold"])
    tot["precision"] = tot["caught"] / max(1, tot["caught"] + tot["false"])
    tot["tier"] = tot["tier_ok"] / max(1, tot["caught"])
    return tot


def report(sections, leftovers, title, note):
    tot = totals(sections)
    lines = [f"# {title}", "", note, "",
             "| section | texts | swear words | caught | false alarms | tier right (of caught) | borderline masked |",
             "|---|---|---|---|---|---|---|"]
    for name, s in sections.items():
        lines.append(f"| {name} | {s['sentences']} | {s['gold']} | {s['caught']} | {len(s['false'])} | "
                     f"{s['tier_ok']}/{s['caught']} | {s['border_masked']}/{s['border']} |")
    lines.append(f"| **total** | {tot['sentences']} | {tot['gold']} | {tot['caught']} | {tot['false']} | "
                 f"{tot['tier_ok']}/{tot['caught']} | {tot['border_masked']}/{tot['border']} |")
    lines += ["", f"Recall {tot['recall']:.1%}, precision {tot['precision']:.1%}, tier accuracy {tot['tier']:.1%}.", ""]
    for heading, key in (("Missed", "missed"), ("Partly masked", "partly"), ("False alarms", "false"), ("Wrong tier", "tier_wrong")):
        items = [x for s in sections.values() for x in s[key]]
        lines.append(f"## {heading} ({len(items)})")
        lines += [f"- {x}" for x in items] or ["- none"]
        lines.append("")
    if leftovers:
        lines += ["## Helper glyphs left in the output (bug)"] + [f"- {x}" for x in leftovers]
    return "\n".join(lines) + "\n", tot


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("files", nargs="*")
    ap.add_argument("--holdout", action="store_true", help="score the holdout set (do not tune on it)")
    ap.add_argument("--engine", default="harfbuzz", choices=["harfbuzz", "coretext"])
    ap.add_argument("--font", default=FONT)
    ap.add_argument("--out")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    names = HOLDOUT if a.holdout else DEFAULT
    paths = a.files or [p for p in (os.path.join(DATA, n) for n in names) if os.path.exists(p)]
    shaper = get_shaper(a.engine, a.font)
    sections, leftovers = evaluate(paths, shaper)
    what = "the holdout set (nobody tunes on this one)" if a.holdout else ", ".join(os.path.basename(p) for p in paths)
    text, tot = report(sections, leftovers, "Holdout report" if a.holdout else "Test report",
                       f"`{os.path.basename(a.font)}` shaped with {shaper.engine} on {what}.")
    out = a.out or os.path.join(BUILD, "holdout_report.md" if a.holdout else "test_report.md")
    if a.engine == "coretext" and not a.out:
        out = out.replace(".md", "_coretext.md")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(text if not a.quiet else text.split("## Missed")[0])
    return tot


if __name__ == "__main__":
    main()
