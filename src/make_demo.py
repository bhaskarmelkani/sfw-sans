#!/usr/bin/env python3
"""Write demo/index.html, the page for trying and sharing the font, next to copies of the web fonts.

demo/ is a complete static site: deploy that folder as it is (vercel.json at the repo root
points Vercel at it). The numbers on the page come from build/build_info.json and the two
reports, so run this after evaluate.py.
"""
import json
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import BUILD, FAMILY_NAME, FILE_STEM, ROOT, VERSION

DEMO = os.path.join(ROOT, "demo")
REPO_URL = "https://github.com/bhaskarmelkani/sans-tacos"

# Version 0.1 measured on the same sentences, before the rewrite (kept for the comparison table).
BEFORE = {"holdout_recall": 52, "holdout_precision": 88, "dev_recall": 56, "dev_precision": 92, "woff2_kb": 102}

SAMPLES = {
    "phrases": "The fries were fucking cold.\nUna hora esperando, joder.\n"
               "Sh1t service, f*ck this app.\nBest cocktail in Scunthorpe.",
    "en": "Forty minutes late and the fries were fucking cold. Damn good burger though. "
          "The driver was a total asshole about it and support is bullshit. Give me my money back, you fucking thieves.",
    "es": "La pizza estaba de puta madre, pero el reparto fue una mierda. Una hora esperando, joder. "
          "El hijo de puta del repartidor me ha cobrado dos veces y encima no contesta. No mames, qué pinche servicio.",
    "dodge": "f*ck  sh1t  fuuuuuck  a$$hole  f u c k  b!tch  mierdaaaa  p*ta  ｆｕｃｋ  𝓯𝓾𝓬𝓴  "
             "absofuckinglutely  c_a_b_r_o_n  kbron  5hit  gilipoyas  hijoeputa",
    "clean": "Scunthorpe, a cocktail, class, assess. Shiitake mushrooms. Harshit Dikshit. Dick Van Dyke. Spotted dick. "
             "Moby Dick. The cock crows at dawn. Dos huevos fritos. Una concha de vieira. El pinche de cocina. "
             "Mi perra Luna. Un forro polar. El pedido llegó retrasado. Gracias, Kike.",
}


def summary(report):
    """(recall, precision) from the last line of a report written by evaluate.py."""
    text = open(os.path.join(BUILD, report), encoding="utf-8").read()
    m = re.search(r"Recall ([\d.]+)%, precision ([\d.]+)%", text)
    if not m:
        raise SystemExit(f"no summary line in build/{report}: run src/evaluate.py first")
    return round(float(m.group(1))), round(float(m.group(2)))


def section_totals(report, name):
    """(texts, swear words, caught, false alarms) from one row of a report table."""
    for line in open(os.path.join(BUILD, report), encoding="utf-8"):
        cells = [c.strip(" *") for c in line.strip().strip("|").split("|")]
        if cells and cells[0] == name:
            return tuple(int(c) for c in cells[1:5])
    raise SystemExit(f"no '{name}' row in build/{report}")


def main():
    info = json.load(open(os.path.join(BUILD, "build_info.json")))
    for need in ("holdout_report.md", "test_report.md"):
        if not os.path.exists(os.path.join(BUILD, need)):
            raise SystemExit(f"build/{need} is missing: run src/evaluate.py and src/evaluate.py --holdout first")
    hold_r, hold_p = summary("holdout_report.md")
    hold_texts = section_totals("holdout_report.md", "total")[0]
    # the dev rows of the test report: everything except the original hand-written test set
    dev = [0, 0, 0, 0]
    for line in open(os.path.join(BUILD, "test_report.md"), encoding="utf-8"):
        cells = [c.strip(" *") for c in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and re.match(r"(es|en|evasion|neg)-[A-Za-z]+(-\w+)?$", cells[0]) and \
                not re.match(r"(en|es)-(plain|evasion|clean)$", cells[0]):
            dev = [a + int(b) for a, b in zip(dev, cells[1:5])]
    dev_r = round(100 * dev[2] / dev[1]) if dev[1] else 0
    kb = round(info["woff2_bytes"] / 1000)
    speed = os.environ.get("SFW_SPEED", "240,000")
    os.makedirs(DEMO, exist_ok=True)
    for style in info["styles"]:
        shutil.copy(os.path.join(BUILD, f"{FILE_STEM}-{style}.woff2"), os.path.join(DEMO, f"{FILE_STEM}-{style}.woff2"))
    repl = {
        "__NAME__": FAMILY_NAME, "__STEM__": FILE_STEM, "__VERSION__": VERSION, "__REPO__": REPO_URL,
        "__SAMPLE_EN__": SAMPLES["en"], "__SAMPLES__": json.dumps(SAMPLES, ensure_ascii=False),
        "__RULES__": f"{info['rules_total']:,}", "__FORMS__": f"{info['forms']:,}",
        "__HOLD_N__": f"{hold_texts:,}", "__HR__": str(hold_r), "__HP__": str(hold_p), "__DR__": str(dev_r),
        "__B_HR__": str(BEFORE["holdout_recall"]), "__B_HP__": str(BEFORE["holdout_precision"]),
        "__B_DR__": str(BEFORE["dev_recall"]), "__B_KB__": str(BEFORE["woff2_kb"]),
        "__KB__": str(kb), "__SPEED__": speed,
    }
    with open(os.path.join(ROOT, "src", "demo.html"), encoding="utf-8") as template:
        page = template.read()
    for key, value in repl.items():
        page = page.replace(key, value)
    left = re.findall(r"__[A-Z_]+__", page)
    if left:
        raise SystemExit(f"placeholders left in the page: {sorted(set(left))}")
    with open(os.path.join(DEMO, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(page)
    print(f"wrote demo/index.html ({len(page) // 1000} KB) and {len(info['styles'])} web fonts; "
          f"holdout recall {hold_r}%, precision {hold_p}%, dev recall {dev_r}%")


if __name__ == "__main__":
    main()
