"""Build web/index.html from outbox/*.json and the clean session table."""
import json, os
import duckdb

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(HERE)
con = duckdb.connect()
con.execute(open("sql/00_clean.sql").read())
a = json.load(open("outbox/analysis.json"))
dev = json.load(open("outbox/assistant_eval_rules_dev.json"))
held = json.load(open("outbox/assistant_eval_rules_heldout.json"))
llm = {}
for s in ("dev", "heldout"):
    p = f"outbox/assistant_eval_llm_{s}.json"
    if os.path.exists(p):
        llm[s] = json.load(open(p))

steps = ["search", "rooms_view", "rate_select", "guest_details", "payment", "booked"]
funnel = {r["segment"]: {k: r[k] for k in steps} | {"sessions": r["sessions"]} for r in a["funnel"]["market"] + a["funnel"]["platform"] + a["funnel"]["all"]}
wk = con.execute("""SELECT (date - DATE '2026-10-26') // 7 AS week,
       CASE WHEN market='JP' AND platform='app_android' THEN 'JP Android app' ELSE 'All other cells' END AS cell,
       count(*) FILTER (WHERE step>=7) * 1.0 / nullif(count(*) FILTER (WHERE step>=6),0) AS rate, count(*) FILTER (WHERE step>=6) AS n
       FROM sessions GROUP BY ALL ORDER BY 1""").fetchdf()
series = {c: [{"week": int(r.week), "rate": round(float(r.rate), 3), "n": int(r.n)} for r in g.itertuples()] for c, g in wk.groupby("cell")}
pick = [x for x in held["examples"]] + [m for m in held["misses"] if m["id"] in (108, 109, 101)]
seen, ex = set(), []
for x in pick:
    if x["id"] not in seen:
        seen.add(x["id"]); ex.append({k: x[k] for k in ("id", "message", "parsed", "expected", "reply", "ok", "wrong")})
payload = {"funnel": funnel, "series": series, "volume": a["volume"], "dq": {"sg": a["dq"]["sg_bot_week"], "in_ios": a["dq"]["in_ios_search_per_session"]},
           "anomalies": a["anomalies"], "localisation": a["localisation_test"], "experiment": a["experiment"], "chat": a["chat_flag_test"],
           "chat_naive": a["chat_naive_booked_ratio"], "validation": a["validation"],
           "assistant": {"rules": {"dev": {k: dev[k] for k in ("all_fields_correct", "field_accuracy", "handoff_recall", "handoff_needed", "replies_with_invented_numbers", "cases")},
                                   "heldout": {k: held[k] for k in ("all_fields_correct", "field_accuracy", "handoff_recall", "handoff_needed", "replies_with_invented_numbers", "cases")}},
                         "llm": {s: {k: v[k] for k in ("all_fields_correct", "handoff_recall", "replies_with_invented_numbers", "cases")} for s, v in llm.items()},
                         "examples": ex[:10]}}
tpl = open("web/template.html", encoding="utf-8").read()
open("web/index.html", "w", encoding="utf-8").write(tpl.replace("__DATA__", json.dumps(payload, ensure_ascii=False, default=str)))
print("web/index.html built")
