"""LLM classifier (structured output via forced tool use) scored on the same gold sets.

Usage: ANTHROPIC_API_KEY=... python3 src/classify_llm.py   (or double-click run_llm_eval.command)
"""
import json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import anthropic
from pipeline import run, sentences, mask_text, ORDER

ROOT = Path(__file__).resolve().parents[1]
MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")
TOOL = {"name": "label", "description": "Label one hotel blog sentence.",
        "input_schema": {"type": "object", "properties": {
            "category": {"type": "string", "enum": ORDER + ["none"]},
            "polarity": {"type": "string", "enum": ["pos", "neg", "none"]}},
            "required": ["category", "polarity"]}}
SYSTEM = ("You label sentences from Korean blog posts about one hotel. category: which part of the hotel the "
          "opinion is about (조식=breakfast incl. brunch, 런치=lunch, 디너=dinner, 객실=room incl. view, bed, bathroom, noise in room, "
          "카페·라운지, 와인바=wine bar or bar, 부대시설=pool, fitness, parking, 서비스=staff, check-in/out, requests). "
          "polarity: pos=praise, neg=something to improve. Use none/none if the sentence carries no opinion about the hotel.")
client = anthropic.Anthropic()

def label(text):
    r = client.messages.create(model=MODEL, max_tokens=200, system=SYSTEM, tools=[TOOL],
                               tool_choice={"type": "tool", "name": "label"},
                               messages=[{"role": "user", "content": text}])
    x = next(b.input for b in r.content if b.type == "tool_use")
    return None if x["category"] == "none" or x["polarity"] == "none" else (x["category"], x["polarity"])

def score(name, items):
    ok, rows = 0, []
    for t, gold in items:
        p = label(t); ok += p == gold
        if p != gold: rows.append(f"| {t} | {gold[0]}/{gold[1]} | " + (f"{p[0]}/{p[1]}" if p else "미분류") + " |")
    return f"- {name}: {ok}/{len(items)} ({ok/len(items):.0%})", rows

res = run()
win = [(g["text"], (g["category"], g["polarity"])) for p in res["kept"] for g in p["gold"]]
held = [(r["text"], (r["category"], r["polarity"])) for r in map(json.loads, (ROOT/"data"/"heldout.jsonl").read_text().splitlines())]
out = [f"# LLM evaluation ({MODEL})", ""]
for name, items in (("Week window (template sentences)", win), ("Held-out", held)):
    line, rows = score(name, items); out += [line]; print(line)
    if rows: out += ["", "| Sentence | Gold | Predicted |", "|---|---|---|"] + rows + [""]
(ROOT/"reports"/"eval_llm.md").write_text("\n".join(out) + "\n")
print("Saved reports/eval_llm.md")
