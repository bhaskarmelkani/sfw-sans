#!/usr/bin/env python3
"""Score the compiled font on data/test.txt using the real shaping engine.

A labelled span counts as caught when every letter or digit in it is masked.
Any masked character outside a labelled span is a false alarm.
Writes build/test_report.md.
"""
import os
import sys
from collections import OrderedDict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import BUILD, DATA, read_marked
from shape import Shaper


def evaluate(path=os.path.join(DATA, "test.txt")):
    shaper = Shaper()
    sections = OrderedDict()
    leftovers = []
    for section, text, spans in read_marked(path):
        s = sections.setdefault(section, dict(sentences=0, gold=0, caught=0, tier_ok=0, missed=[], false=[], tier_wrong=[]))
        s["sentences"] += 1
        tags = shaper.tags(text)
        if shaper.leftovers(text):
            leftovers.append(text)
        inside = [False] * len(text)
        for start, end, tier in spans:
            s["gold"] += 1
            for i in range(start, end):
                inside[i] = True
            core = [i for i in range(start, end) if text[i].isalnum() or text[i] in "*#@$!+"]
            if core and all(tags[i] for i in core):
                s["caught"] += 1
                got = max("ma", key=lambda t: sum(tags[i] == t for i in core))
                if got == tier:
                    s["tier_ok"] += 1
                else:
                    s["tier_wrong"].append(f"{text}  [{text[start:end]}: wanted {tier}, got {got}]")
            else:
                s["missed"].append(f"{text}  [{text[start:end]}]")
        i = 0
        while i < len(text):
            if tags[i] and not inside[i]:
                j = i
                while j < len(text) and tags[j] and not inside[j]:
                    j += 1
                s["false"].append(f"{text}  [{text[i:j]}]")
                i = j
            else:
                i += 1
    return sections, leftovers


def main():
    sections, leftovers = evaluate()
    tot = dict(sentences=0, gold=0, caught=0, tier_ok=0, false=0)
    lines = ["# Test report", "",
             "Font shaped with HarfBuzz on `data/test.txt` (held out from training).", "",
             "| section | sentences | swear words | caught | false alarms | tier right (of caught) |",
             "|---|---|---|---|---|---|"]
    for name, s in sections.items():
        lines.append(f"| {name} | {s['sentences']} | {s['gold']} | {s['caught']} | {len(s['false'])} | "
                     f"{s['tier_ok']}/{s['caught']} |")
        for k in ("sentences", "gold", "caught", "tier_ok"):
            tot[k] += s[k]
        tot["false"] += len(s["false"])
    lines.append(f"| **total** | {tot['sentences']} | {tot['gold']} | {tot['caught']} | {tot['false']} | "
                 f"{tot['tier_ok']}/{tot['caught']} |")
    recall = tot["caught"] / max(1, tot["gold"])
    precision = tot["caught"] / max(1, tot["caught"] + tot["false"])
    lines += ["", f"Recall {recall:.1%}, precision {precision:.1%}, "
                  f"tier accuracy {tot['tier_ok'] / max(1, tot['caught']):.1%}.", ""]
    for title, key in (("Missed", "missed"), ("False alarms", "false"), ("Wrong tier", "tier_wrong")):
        items = [x for s in sections.values() for x in s[key]]
        lines.append(f"## {title} ({len(items)})")
        lines += [f"- {x}" for x in items] or ["- none"]
        lines.append("")
    if leftovers:
        lines += ["## Helper glyphs left in the output (bug)"] + [f"- {x}" for x in leftovers]
    report = "\n".join(lines)
    with open(os.path.join(BUILD, "test_report.md"), "w") as fh:
        fh.write(report + "\n")
    print(report)


if __name__ == "__main__":
    main()
