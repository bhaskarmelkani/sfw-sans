#!/usr/bin/env python3
"""Train the tier model (mild vs strong) and enumerate it into a rule table.

Input   data/train.txt, data/blind_dev.txt   sentences with {m:..} / {a:..} spans
Output  build/tier_table.json per family: default tier + ordered context rules

The model is a logistic regression over three discrete features of a swear word:
its family, the class of the word before it and the class of the word after it.
Because every input is discrete, the whole model can be evaluated on all
family x prev x next combinations and written out as a lookup table. The font
compiler then turns that table into OpenType substitution rules.
"""
import json
import os
import sys
from collections import Counter, defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import BUILD, DATA, FIXED_FAMILIES, NEXT_VALUES, PREV_VALUES, neighbours, read_marked
from rules import Reference

TRAIN_FILES = ["train.txt", "blind_dev.txt"]     # never the holdout

L2 = 0.01
L2_TRIPLE = 0.02
STEPS = 6000
LR = 0.5


def load(ref, path):
    rows, skipped = [], []
    for _sec, text, spans in read_marked(path):
        tagged = {(s, e) for s, e, _ in spans}
        for start, end, tier in spans:
            if tier == "b":
                continue
            entry = ref.lookup(text[start:end])
            if entry is None:
                skipped.append(text[start:end])
                continue
            if entry.family in FIXED_FAMILIES:
                continue
            prev, nxt = neighbours(text, start, end)
            rows.append((entry.family, ref.ctx_class(prev, "prev"), ref.ctx_class(nxt, "next"), tier, text))
    return rows, skipped


def featurise(fams, fam, prev, nxt):
    """One-hot family, prev, next, family x prev, family x next,
    family x prev x next, plus a bias. The triple term lets the model learn
    cases like "de puta madre" that the pairwise terms cannot separate; it is
    regularised harder, so unseen combinations fall back to the pairwise terms."""
    nf, npv, nn = len(fams), len(PREV_VALUES), len(NEXT_VALUES)
    x = np.zeros(1 + nf + npv + nn + nf * npv + nf * nn + nf * npv * nn)
    f, p, n = fams.index(fam), PREV_VALUES.index(prev), NEXT_VALUES.index(nxt)
    x[0] = 1
    x[1 + f] = 1
    x[1 + nf + p] = 1
    x[1 + nf + npv + n] = 1
    x[1 + nf + npv + nn + f * npv + p] = 1
    x[1 + nf + npv + nn + nf * npv + f * nn + n] = 1
    x[1 + nf + npv + nn + nf * npv + nf * nn + (f * npv + p) * nn + n] = 1
    return x


def penalties(fams):
    nf, npv, nn = len(fams), len(PREV_VALUES), len(NEXT_VALUES)
    pair = 1 + nf + npv + nn + nf * npv + nf * nn
    lam = np.full(pair + nf * npv * nn, L2)
    lam[0] = 0
    lam[pair:] = L2_TRIPLE
    return lam


def fit(X, y, lam):
    w = np.zeros(X.shape[1])
    for _ in range(STEPS):
        p = 1 / (1 + np.exp(-X @ w))
        grad = X.T @ (p - y) / len(y) + lam * w
        w -= LR * grad
    return w


def main():
    ref = Reference()
    rows, skipped = [], []
    for name in TRAIN_FILES:
        path = os.path.join(DATA, name)
        if os.path.exists(path):
            r, sk = load(ref, path)
            rows += r
            skipped += sk
    if skipped:
        print(f"{len(skipped)} labelled spans are not in the lexicon (no tier to learn from them)")
    fams = sorted({r[0] for r in rows})
    X = np.array([featurise(fams, f, p, n) for f, p, n, _t, _ in rows])
    y = np.array([1.0 if t == "a" else 0.0 for *_x, t, _ in rows])
    w = fit(X, y, penalties(fams))
    pred = (X @ w > 0)
    acc = float((pred == (y > 0.5)).mean())

    # label conflicts: identical features, different labels (the model cannot separate these)
    seen = defaultdict(set)
    for f, p, n, t, text in rows:
        seen[(f, p, n)].add(t)
    conflicts = [k for k, v in seen.items() if len(v) > 1]

    def tier(f, p, n):
        return "a" if featurise(fams, f, p, n) @ w > 0 else "m"

    table = {}
    for f in fams:
        default = tier(f, "NONE", "NONE")
        prev_only = {p: tier(f, p, "NONE") for p in PREV_VALUES[1:] if tier(f, p, "NONE") != default}
        next_only = {n: tier(f, "NONE", n) for n in NEXT_VALUES[1:] if tier(f, "NONE", n) != default}
        two = []
        for p in PREV_VALUES[1:]:
            for n in NEXT_VALUES[1:]:
                fallback = prev_only.get(p) or next_only.get(n) or default
                if tier(f, p, n) != fallback:
                    two.append([p, n, tier(f, p, n)])
        rules = two + [[p, None, t] for p, t in prev_only.items()] + [[None, n, t] for n, t in next_only.items()]
        table[f] = {"default": default, "rules": rules}

    os.makedirs(BUILD, exist_ok=True)
    out = {
        "about": "Tier model enumerated into rules. Rules are tried in order; first match wins.",
        "weights": int(len(w)),
        "train_examples": len(rows),
        "train_accuracy": round(acc, 4),
        "families": table,
    }
    with open(os.path.join(BUILD, "tier_table.json"), "w") as fh:
        json.dump(out, fh, indent=1)

    print(f"examples {len(rows)}  weights {len(w)}  train accuracy {acc:.3f}")
    print("examples per family:", dict(Counter(r[0] for r in rows)))
    if conflicts:
        print("label conflicts (same features, both labels):", conflicts)
    wrong = [(r[0], r[1], r[2], r[3], r[4]) for r, ok in zip(rows, pred == (y > 0.5)) if not ok]
    for item in wrong:
        print("  misfit:", item)
    for f, t in table.items():
        print(f"{f:7s} default {t['default']}  rules {len(t['rules'])}: " +
              " ".join(f"{p or '*'}>{n or '*'}={x}" for p, n, x in t["rules"]))


if __name__ == "__main__":
    main()
