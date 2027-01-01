"""Build the one-page results dashboard (KO/EN) from data/results.json -> web/index.html"""
import json, os
from world import QUESTIONS, HOTELS, TARGETS

BASE = os.path.join(os.path.dirname(__file__), "..")
res = json.load(open(os.path.join(BASE, "data", "results.json")))
llm_path = os.path.join(BASE, "data", "llm_check_summary.json")
llm = json.load(open(llm_path)) if os.path.exists(llm_path) else None

R = res["results"]
miss = {}
for t, s in R["before"]["targets"].items():
    for k, n in s["miss_reasons"].items():
        if k != "not_a_fit":
            miss[k] = miss.get(k, 0) + n
qrows = []
for qid, city, lang, needs, variants in QUESTIONS:
    t = [k for k in TARGETS if HOTELS[k]["city"] == city][0]
    qrows.append(dict(qid=qid, city=city, q=variants[0], needs=needs, fit=set(needs) <= HOTELS[t]["truth"],
                      before=R["before"]["targets"][t]["per_question"][qid],
                      after=R["all"]["targets"][t]["per_question"][qid]))
data = dict(meta=res["meta"], cond={c: dict(share=v["overall_share"], won=v["questions_won"], sd=v["stability"]["sd"])
                                    for c, v in R.items()},
            hotels={t: dict(name=HOTELS[t]["name"], before=R["before"]["targets"][t]["share_of_ai_voice"],
                            after=R["all"]["targets"][t]["share_of_ai_voice"],
                            acc_before=R["before"]["targets"][t]["accuracy"],
                            ad=R["all"]["targets"][t]["sponsored_share"], ota=R["all"]["targets"][t]["ota_card_share"],
                            wrong=R["all"]["targets"][t]["wrong_recommend_rate"]) for t in TARGETS},
            miss=miss, questions=qrows, llm=llm)

tpl = open(os.path.join(os.path.dirname(__file__), "template.html"), encoding="utf-8").read()
os.makedirs(os.path.join(BASE, "web"), exist_ok=True)
open(os.path.join(BASE, "web", "index.html"), "w", encoding="utf-8").write(
    tpl.replace("/*DATA*/null", json.dumps(data, ensure_ascii=False)))
print("web/index.html written")
