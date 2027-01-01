"""Run the GEO A/B experiment: BEFORE vs each fix vs ALL fixes, repeated rounds.

Usage: python run.py [rounds]
Writes ../data/results.json and ../data/runs.csv
"""
import sys, json, random, csv, copy, os, statistics as st
from collections import defaultdict, Counter
from world import HOTELS, TARGETS, QUESTIONS, pages_before, fix_pages
from engine import answer

ROUNDS = int(sys.argv[1]) if len(sys.argv) > 1 else 10
OUT = os.path.join(os.path.dirname(__file__), "..", "data")
os.makedirs(OUT, exist_ok=True)


def build(fixes):
    pages = copy.deepcopy(pages_before())
    for k in fixes:
        add, rep = fix_pages(k)
        pages += add
        for p in pages:
            if p["id"] in rep:
                p["text"] = rep[p["id"]]
    return pages


CONDITIONS = {
    "before": [],
    "faq": ["faq"],
    "schema": ["schema"],
    "consistency": ["consistency"],
    "all": ["faq", "schema", "consistency"],
}


def eligible(h, needs):
    return set(needs) <= HOTELS[h]["truth"]


def run_condition(name, fixes, rounds):
    pages = build(fixes)
    rows = []
    for r in range(rounds):
        rng = random.Random(1000 * r + 7)
        for qid, city, lang, needs, variants in QUESTIONS:
            for vi, text in enumerate(variants):
                res = answer(pages, qid, city, needs, text, rng)
                rows.append(dict(condition=name, round=r, qid=qid, city=city, lang=lang, needs="|".join(needs),
                                 variant=vi, organic="|".join(res["organic"]), sponsor=res["sponsor"],
                                 ota_card=res["ota_card"] or "", claims=json.dumps(res["claims"]),
                                 diag=json.dumps(res["diag"])))
    return rows


def summarize(rows):
    out = {}
    by_t = defaultdict(lambda: dict(n=0, hit=0, elig_n=0, elig_hit=0, wrong=0, said=0, sponsor=0, ota=0,
                                    q_hits=defaultdict(list), diag=Counter()))
    for row in rows:
        city = row["city"]
        needs = row["needs"].split("|") if row["needs"] else []
        org = row["organic"].split("|") if row["organic"] else []
        claims = json.loads(row["claims"])
        diag = json.loads(row["diag"])
        for t in TARGETS:
            if HOTELS[t]["city"] != city:
                continue
            s = by_t[t]
            s["n"] += 1
            hit = t in org
            s["hit"] += hit
            s["q_hits"][row["qid"]].append(hit)
            if eligible(t, needs):
                s["elig_n"] += 1
                s["elig_hit"] += hit
            else:
                s["inelig_n"] = s.get("inelig_n", 0) + 1
                s["inelig_hit"] = s.get("inelig_hit", 0) + hit
            if hit and needs:
                s["said"] += 1
                s["wrong"] += bool(claims[t]["wrong"])
            if not hit and t in diag:
                # a correct exclusion is not a miss: the hotel really lacks what was asked
                s["diag"]["not_a_fit" if not eligible(t, needs) else diag[t]] += 1
            s["sponsor"] += row["sponsor"] == t
            s["ota"] += row["ota_card"] == t
    for t, s in by_t.items():
        qrate = {q: sum(v) / len(v) for q, v in s["q_hits"].items()}
        out[t] = dict(
            name=HOTELS[t]["name"], city=HOTELS[t]["city"],
            share_of_ai_voice=round(s["hit"] / s["n"], 3),
            questions_won=sum(1 for v in qrate.values() if v >= 0.5),
            questions_total=len(qrate),
            per_question=qrate,
            eligible_share=round(s["elig_hit"] / s["elig_n"], 3) if s["elig_n"] else None,
            wrong_recommend_rate=round(s.get("inelig_hit", 0) / s["inelig_n"], 3) if s.get("inelig_n") else None,
            accuracy=round(1 - s["wrong"] / s["said"], 3) if s["said"] else None,
            sponsored_share=round(s["sponsor"] / s["n"], 3),
            ota_card_share=round(s["ota"] / s["n"], 3),
            miss_reasons=dict(s["diag"]),
        )
    return out


def round_stability(rows):
    """Share of AI voice per round, to show the result is stable across repeated runs."""
    per = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    for row in rows:
        org = row["organic"].split("|") if row["organic"] else []
        for t in TARGETS:
            if HOTELS[t]["city"] == row["city"]:
                c = per[int(row["round"])][t]
                c[0] += t in org
                c[1] += 1
    vals = defaultdict(list)
    for r, d in per.items():
        tot_hit = sum(v[0] for v in d.values())
        tot_n = sum(v[1] for v in d.values())
        vals["all_targets"].append(tot_hit / tot_n)
    v = vals["all_targets"]
    return dict(mean=round(st.mean(v), 3), sd=round(st.pstdev(v), 3), min=round(min(v), 3), max=round(max(v), 3))


if __name__ == "__main__":
    all_rows, results = [], {}
    for name, fixes in CONDITIONS.items():
        rows = run_condition(name, fixes, ROUNDS)
        all_rows += rows
        summ = summarize(rows)
        hits = sum(1 for r in rows for t in TARGETS if HOTELS[t]["city"] == r["city"] and t in r["organic"].split("|"))
        n = sum(1 for r in rows for t in TARGETS if HOTELS[t]["city"] == r["city"])
        results[name] = dict(targets=summ, overall_share=round(hits / n, 3), stability=round_stability(rows),
                             questions_won=sum(s["questions_won"] for s in summ.values()))
        print(f"{name:12s} share={hits/n:.3f} won={results[name]['questions_won']}/30 stab={results[name]['stability']}")
        for t, s in summ.items():
            print(f"   {t:9s} SoAV={s['share_of_ai_voice']:.2f} elig={s['eligible_share']} wrongrec={s['wrong_recommend_rate']} won={s['questions_won']}/10 acc={s['accuracy']} "
                  f"ad={s['sponsored_share']} ota={s['ota_card_share']} miss={s['miss_reasons']}")
    meta = dict(rounds=ROUNDS, questions=len(QUESTIONS), paraphrases=3,
                answers_per_condition=ROUNDS * len(QUESTIONS) * 3, hotels=len(HOTELS))
    json.dump(dict(meta=meta, results=results), open(os.path.join(OUT, "results.json"), "w"), ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, "runs.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        w.writeheader()
        w.writerows(all_rows)
