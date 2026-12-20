"""Score the parser on eval/cases.jsonl (45 messages, EN/KO/JA) and check every reply for invented numbers.

python prototype/evaluate.py [--heldout]   # rule baseline (no key needed); dev = cases written with the rules, heldout = written after, never tuned on
python prototype/evaluate.py --llm    # LLM parser; needs ANTHROPIC_API_KEY in your shell
"""
import json, os, re, sys
from collections import Counter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import assistant as A

HERE = os.path.dirname(os.path.abspath(__file__))
FIELDS = ["intent", "hotel", "check_in", "nights", "guests", "topic", "handoff"]


def numbers(s):
    return set(re.findall(r"\d+", s.replace(",", "")))


def main():
    llm = "--llm" in sys.argv
    split = "heldout" if "--heldout" in sys.argv else "dev"
    cases = [json.loads(l) for l in open(os.path.join(HERE, "eval", f"{split}.jsonl"), encoding="utf-8")]
    hit = Counter(); full = 0; invented = []; rows = []; by_lang = Counter(); n_lang = Counter()
    for c in cases:
        r = A.run(c["message"], use_llm=llm)
        p, e = r["parsed"], c["expected"]
        ok = {f: p.get(f) == e[f] for f in FIELDS}
        for f in FIELDS:
            hit[f] += ok[f]
        allok = all(ok.values()); full += allok
        lang = A.lang_of(c["message"]); n_lang[lang] += 1; by_lang[lang] += allok
        # grounding: every number in the reply must come from the message, the KB, or a tool result
        allowed = numbers(json.dumps(A.T, ensure_ascii=False)) | numbers(c["message"]) | numbers(json.dumps(A.KB, ensure_ascii=False)) | numbers(json.dumps(r["trace"], ensure_ascii=False))
        extra = numbers(r["reply"]) - allowed
        if extra:
            invented.append({"id": c["id"], "numbers": sorted(extra)})
        rows.append({"id": c["id"], "message": c["message"], "ok": allok, "wrong": [f for f in FIELDS if not ok[f]],
                     "parsed": p, "expected": e, "reply": r["reply"]})
    n = len(cases)
    need = [x for x in rows if x["expected"]["handoff"]]
    recall = sum(x["parsed"]["handoff"] for x in need) / len(need) if need else None
    false_ho = sum(1 for x in rows if x["parsed"]["handoff"] and not x["expected"]["handoff"])
    res = {"parser": "llm" if llm else "rules", "split": split, "cases": n, "all_fields_correct": full / n,
           "field_accuracy": {f: hit[f] / n for f in FIELDS}, "by_language": {k: by_lang[k] / n_lang[k] for k in n_lang},
           "handoff_accuracy": hit["handoff"] / n, "handoff_recall": recall, "handoff_needed": len(need), "false_handoffs": false_ho, "replies_with_invented_numbers": len(invented), "invented": invented,
           "misses": [x for x in rows if not x["ok"]], "examples": rows[:6] + rows[15:18] + rows[30:33]}
    out = os.path.join(HERE, "..", "outbox", f"assistant_eval_{res['parser']}_{split}.json")
    json.dump(res, open(out, "w"), ensure_ascii=False, indent=1)
    print(f"{res['parser']} on {split}: all fields correct {full}/{n} ({full/n:.0%}) · " + " · ".join(f"{k} {v:.0%}" for k, v in res["field_accuracy"].items()))
    print(f"handoff: {sum(x['parsed']['handoff'] for x in need)}/{len(need)} messages that needed a person were handed over; {false_ho} handed over without need")
    print("by language:", {k: f"{v:.0%}" for k, v in res["by_language"].items()}, "· invented numbers in replies:", len(invented))
    for m in res["misses"]:
        print(f"  ✘ #{m['id']} {m['message'][:50]} → wrong {m['wrong']}")


if __name__ == "__main__":
    main()
