"""Real-LLM cross-check (optional). Needs `pip install anthropic` and ANTHROPIC_API_KEY.

The same retrieval as the sandbox picks the passages. Then an LLM (not my rules) writes the answer,
names up to 3 hotels, and states what each offers. We compare BEFORE vs ALL fixes.
"""
import json, os, random, sys, time
from world import HOTELS, TARGETS, QUESTIONS
from engine import answer
from run import build

MODEL = os.environ.get("GEO_MODEL", "claude-sonnet-5-5")
VARIANTS = int(os.environ.get("GEO_VARIANTS", "2"))
OUT = os.path.join(os.path.dirname(__file__), "..", "data", "llm_check.json")

PROMPT = """You are an AI travel search assistant. Answer the guest using ONLY the sources below.
Recommend at most 3 hotels that fit what the guest asked. Do not recommend a hotel if the sources do not
support what the guest needs, or if sources disagree about it. Keep each reason short.
Return JSON only:
{{"answer": "<2-3 sentence answer in the guest's language>",
  "hotels": [{{"name": "<exact hotel name>", "reason": "<short reason>", "facts": ["<fact you state>"]}}]}}

Guest question: {q}

Sources:
{src}"""

NAME2KEY = {h["name"].lower(): k for k, h in HOTELS.items()}


def ask(client, q, read):
    src = "\n".join(f"[{i+1}] ({r['channel']}) {r['hotel']}: {r['text']}" for i, r in enumerate(read))
    for attempt in range(3):
        try:
            msg = client.messages.create(model=MODEL, max_tokens=2000,
                                         messages=[{"role": "user", "content": PROMPT.format(q=q, src=src)}])
            raw = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
            raw = raw[raw.find("{"): raw.rfind("}") + 1]
            return json.loads(raw)
        except Exception as e:  # retry on parse or transient API errors
            err = e
            time.sleep(2)
    return {"answer": "", "hotels": [], "error": str(err)}


def main():
    import anthropic
    client = anthropic.Anthropic(max_retries=4)
    out = {"model": MODEL, "variants": VARIANTS, "runs": []}
    for cond, fixes in [("before", []), ("all", ["faq", "schema", "consistency"])]:
        pages = build(fixes)
        rng = random.Random(42)
        for qid, city, lang, needs, variants in QUESTIONS:
            for vi, q in enumerate(variants[:VARIANTS]):
                res = answer(pages, qid, city, needs, q, rng)
                llm = ask(client, q, res["read_text"])
                named = [NAME2KEY.get(h.get("name", "").lower()) for h in llm.get("hotels", [])]
                out["runs"].append(dict(condition=cond, qid=qid, city=city, needs=needs, question=q,
                                        named=[n for n in named if n], sandbox=res["organic"], llm=llm))
                print(cond, qid, vi, [n for n in named if n])
    json.dump(out, open(OUT, "w"), ensure_ascii=False, indent=1)
    summ = {"model": MODEL}
    agree = tot = 0
    for cond in ("before", "all"):
        rows = [r for r in out["runs"] if r["condition"] == cond]
        hit = n = 0
        for r in rows:
            t = [k for k in TARGETS if HOTELS[k]["city"] == r["city"]][0]
            hit += t in r["named"]
            n += 1
            agree += (t in r["named"]) == (t in r["sandbox"])
            tot += 1
        summ["before" if cond == "before" else "after"] = round(hit / n, 3)
        summ["n"] = n
        print(f"LLM {cond}: target share of AI voice = {hit}/{n} = {hit/n:.0%}")
    summ["agree"] = round(agree / tot, 3)
    print(f"Agreement with sandbox: {summ['agree']:.0%}")
    json.dump(summ, open(os.path.join(os.path.dirname(OUT), "llm_check_summary.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
