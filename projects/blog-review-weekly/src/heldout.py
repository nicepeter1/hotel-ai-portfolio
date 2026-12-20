"""Score the keyword classifier on 20 sentences written after the rules were frozen."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from pipeline import classify
ROOT = Path(__file__).resolve().parents[1]
rows = [json.loads(l) for l in (ROOT / "data" / "heldout.jsonl").read_text().splitlines()]
ok = cat_ok = 0; out = ["", "## Held-out (20 sentences written after the rules were frozen)", "",
                       "| Sentence | Gold | Predicted |", "|---|---|---|"]
for r in rows:
    p = classify(r["text"])
    good = p == (r["category"], r["polarity"])
    ok += good; cat_ok += bool(p and p[0] == r["category"])
    if not good:
        out.append(f"| {r['text']} | {r['category']}/{r['polarity']} | " + (f"{p[0]}/{p[1]}" if p else "미분류") + " |")
head = f"\n- Held-out fully correct: {ok}/{len(rows)} ({ok/len(rows):.0%}) · category correct: {cat_ok}/{len(rows)}\n"
with open(ROOT / "reports" / "eval.md", "a") as f:
    f.write(head + "\n".join(out) + "\n")
print(head)
