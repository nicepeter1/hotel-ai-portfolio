"""Score a tagger against the hand-labelled eval set.

Usage:
  python src/evaluate.py --tagger rules --split dev
  python src/evaluate.py --tagger rules --split test --report reports/eval_rules_test.md
  python src/evaluate.py --tagger llm   --split test      # needs ANTHROPIC_API_KEY
"""
import argparse
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from tagger_rules import ASPECTS  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def parse_gold(s):
    return dict(p.split(":") for p in s.split(";") if p)


def load(split):
    with open(os.path.join(HERE, "data", "eval_set.csv"), encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return [r for r in rows if split == "all" or r["split"] == split]


def run(tagger, rows, preds=None):
    tp = fp = fn = pol_ok = pol_n = exact = 0
    per = {a: [0, 0, 0] for a in ASPECTS}  # tp, fp, fn
    errors = []
    for r in rows:
        gold = parse_gold(r["gold"])
        pred = tagger(r["text"], int(r["rating"]))
        if preds is not None:
            preds[r["id"]] = pred
        g, p = set(gold), set(pred)
        for a in g & p:
            tp += 1; per[a][0] += 1
            pol_n += 1; pol_ok += gold[a] == pred[a]
        for a in p - g:
            fp += 1; per[a][1] += 1
        for a in g - p:
            fn += 1; per[a][2] += 1
        if gold == pred:
            exact += 1
        else:
            errors.append((r["id"], r["text"], gold, pred))
    prec = tp / (tp + fp) if tp + fp else 0
    rec = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0
    return dict(n=len(rows), precision=prec, recall=rec, f1=f1,
                polarity=pol_ok / pol_n if pol_n else 0,
                exact=exact / len(rows), per=per, errors=errors)


def fmt(d):
    return "".join(f"{k}{v} " for k, v in sorted(d.items())) or "(none)"


def report(name, split, m):
    lines = [f"# Eval: {name} tagger · {split} split ({m['n']} reviews)", "",
             "| Metric | Score |", "|---|---|",
             f"| Aspect precision | {m['precision']:.0%} |",
             f"| Aspect recall | {m['recall']:.0%} |",
             f"| Aspect F1 | {m['f1']:.0%} |",
             f"| Polarity accuracy (on correctly found aspects) | {m['polarity']:.0%} |",
             f"| Review fully correct (all aspects + polarity) | {m['exact']:.0%} |", "",
             "## Per aspect (TP / FP / FN)", "", "| Aspect | TP | FP | FN |", "|---|---|---|---|"]
    lines += [f"| {a} | {v[0]} | {v[1]} | {v[2]} |" for a, v in m["per"].items()]
    lines += ["", "## Reviews not fully correct", "", "| id | review | gold | predicted |", "|---|---|---|---|"]
    lines += [f"| {i} | {t} | {fmt(g)} | {fmt(p)} |" for i, t, g, p in m["errors"]]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tagger", choices=["rules", "llm"], default="rules")
    ap.add_argument("--split", choices=["dev", "test", "all"], default="dev")
    ap.add_argument("--report")
    ap.add_argument("--dump", help="write raw predictions as JSON")
    a = ap.parse_args()
    if a.tagger == "rules":
        from tagger_rules import tag
    else:
        from tagger_llm import tag
    preds = {}
    m = run(tag, load(a.split), preds)
    if a.dump:
        import json
        with open(os.path.join(HERE, a.dump), "w", encoding="utf-8") as f:
            json.dump(preds, f, ensure_ascii=False, indent=1)
    text = report(a.tagger, a.split, m)
    if a.report:
        with open(os.path.join(HERE, a.report), "w", encoding="utf-8") as f:
            f.write(text)
    print(text if not a.report else text.split("## Per aspect")[0])
