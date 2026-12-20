"""Run the SQL in sql/ with DuckDB, add the statistics, write reports/findings.md and outbox/analysis.json.

Every finding is checked against data/ground_truth.json at the end (the planted truth), so the
report says plainly which issues the analysis caught and how close the estimates are.
"""
import json, math, os
import duckdb
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(HERE)
con = duckdb.connect()
sql = lambda f: open(os.path.join("sql", f)).read()


def q(text):
    return con.execute(text).fetchdf()


def two_prop(x1, n1, x2, n2):
    p1, p2 = x1 / n1, x2 / n2
    p = (x1 + x2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    z = (p2 - p1) / se
    se_d = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    return dict(a=p1, b=p2, diff=p2 - p1, rel=p2 / p1 - 1, lo=p2 - p1 - 1.96 * se_d, hi=p2 - p1 + 1.96 * se_d,
                p=2 * (1 - stats.norm.cdf(abs(z))))


def main():
    out = {}
    # 1) data quality on raw file
    dq = [s for s in sql("01_data_quality.sql").split(";") if s.strip() and "SELECT" in s]
    dups = q(dq[0]); bots = q(dq[1])
    out["dq"] = {"duplicates": dups.to_dict("records"), "bots": bots.to_dict("records")}
    raw = q("SELECT count(*) n, count(DISTINCT session_id) s FROM read_csv_auto('data/events.csv.gz', header=true)").iloc[0]
    con.execute(sql("00_clean.sql"))
    clean = q("SELECT count(*) n FROM sessions").iloc[0]["n"]
    out["volume"] = {"raw_events": int(raw["n"]), "raw_sessions": int(raw["s"]), "clean_sessions": int(clean),
                     "bot_sessions": int(bots["sessions"].sum()), "duplicate_events": int(dups["duplicate_events"].sum())}
    # event-level search rate inflation for IN app_ios (why duplicates matter)
    infl = q("""SELECT (date >= DATE '2026-11-16') AS after, count(*) FILTER (WHERE event='search') * 1.0 / count(DISTINCT session_id) AS searches_per_session
                FROM read_csv_auto('data/events.csv.gz', header=true) WHERE market='IN' AND platform='app_ios' GROUP BY 1 ORDER BY 1""")
    out["dq"]["in_ios_search_per_session"] = infl.to_dict("records")

    # 2) baseline funnels
    f = {}
    for dim in ["'all'", "market", "platform"]:
        f[dim.strip("'")] = q(sql("02_funnel.sql").replace("{dim}", dim)).round(4).to_dict("records")
    out["funnel"] = f
    # bot effect on reported conversion (SG)
    sg = q("""SELECT referrer='dealsaggregator.example' AS bot, count(DISTINCT session_id) s,
                     count(DISTINCT session_id) FILTER (WHERE event='booking_confirmed') b
              FROM read_csv_auto('data/events.csv.gz', header=true) WHERE market='SG' AND date BETWEEN DATE '2026-12-07' AND DATE '2026-12-13' GROUP BY 1""")
    s_all, b_all = sg["s"].sum(), sg["b"].sum(); s_h = sg[~sg["bot"]]["s"].sum()
    out["dq"]["sg_bot_week"] = {"reported_conversion": b_all / s_all, "human_conversion": b_all / s_h, "bot_share": 1 - s_h / s_all}

    # 3) anomaly: payment -> booked by market x platform, weekly vs trailing baseline
    d = q(sql("03_daily_payment.sql"))
    d["week"] = (d["date"] - d["date"].min()).dt.days // 7
    wk = d.groupby(["market", "platform", "week"])[["at_payment", "booked"]].sum().reset_index()
    flags = []
    for (m, p), g in wk.groupby(["market", "platform"]):
        g = g.sort_values("week").reset_index(drop=True)
        for i in range(3, len(g)):
            base = g.iloc[:i]; cur = g.iloc[i]
            x0, n0 = base["booked"].sum(), base["at_payment"].sum()
            if n0 < 30 or cur["at_payment"] < 8:
                continue
            r0 = x0 / n0
            pv = stats.binomtest(int(cur["booked"]), int(cur["at_payment"]), r0, alternative="less").pvalue
            if pv < .01:
                flags.append(dict(market=m, platform=p, week=int(cur["week"]),
                                  week_start=str((d["date"].min() + pd.Timedelta(days=7 * int(cur["week"]))).date()),
                                  baseline=round(r0, 3), observed=round(cur["booked"] / cur["at_payment"], 3), p=float(pv), n=int(cur["at_payment"])))
    # rule: two weeks in a row below baseline (p < 0.01 each) = confirmed; one week = watch
    alerts = []
    for f in flags:
        nxt = any(x["market"] == f["market"] and x["platform"] == f["platform"] and x["week"] == f["week"] + 1 for x in flags)
        prev = any(x["market"] == f["market"] and x["platform"] == f["platform"] and x["week"] == f["week"] - 1 for x in flags)
        f["status"] = "confirmed" if nxt else ("continuing" if prev else "watch")
        alerts.append(f)
    out["anomalies"] = alerts

    # 4) localisation
    loc = q(sql("04_localisation.sql"))
    out["localisation"] = loc.round(4).to_dict("records")
    kr = loc[loc.market == "KR"].set_index("page")
    out["localisation_test"] = two_prop(int(kr.loc["own language", "to_rate_select"] * kr.loc["own language", "rooms_views"]), int(kr.loc["own language", "rooms_views"]),
                                        int(kr.loc["English only", "to_rate_select"] * kr.loc["English only", "rooms_views"]), int(kr.loc["English only", "rooms_views"]))

    # 5) experiment
    ab = q(sql("05_experiment.sql")).set_index("variant")
    srm = stats.chisquare([ab.loc["A", "sessions"], ab.loc["B", "sessions"]]).pvalue
    out["experiment"] = {
        "srm_p": srm,
        "primary_rooms_to_rate": two_prop(ab.loc["A", "rate_selects"], ab.loc["A", "rooms_views"], ab.loc["B", "rate_selects"], ab.loc["B", "rooms_views"]),
        "booking_conversion": two_prop(ab.loc["A", "bookings"], ab.loc["A", "sessions"], ab.loc["B", "bookings"], ab.loc["B", "sessions"]),
        "revenue_per_session": {"A": ab.loc["A", "revenue"] / ab.loc["A", "sessions"], "B": ab.loc["B", "revenue"] / ab.loc["B", "sessions"]},
        "counts": ab.reset_index().to_dict("records")}
    p0 = out["experiment"]["primary_rooms_to_rate"]["a"]; n_arm = int(ab["rooms_views"].mean())
    za, zb = 1.96, 0.84
    mde = (za + zb) * math.sqrt(2 * p0 * (1 - p0) / n_arm)
    need = lambda rel: math.ceil((za + zb) ** 2 * 2 * p0 * (1 - p0) / (p0 * rel) ** 2)
    days = (pd.to_datetime("2026-12-20") - pd.to_datetime("2026-11-23")).days + 1
    out["experiment"]["power"] = {"n_per_arm": n_arm, "mde_abs": mde, "mde_rel": mde / p0, "n_needed_6pct": need(.06), "n_needed_3pct": need(.03),
                                  "days_run": days, "days_needed_3pct": math.ceil(days * need(.03) / n_arm),
                                  "power_at_6pct": float(stats.norm.cdf(p0 * .06 / math.sqrt(2 * p0 * (1 - p0) / n_arm) - za))}

    # 6) chat
    ch = q(sql("06_chat.sql"))
    out["chat"] = ch.round(4).to_dict("records")
    fl = ch[ch.view.str.startswith("flag")].set_index("grp"); nv = ch[ch.view.str.startswith("naive")].set_index("grp")
    out["chat_flag_test"] = two_prop(int(fl.loc["0", "rate_to_details"] * fl.loc["0", "at_rate"]), int(fl.loc["0", "at_rate"]),
                                     int(fl.loc["1", "rate_to_details"] * fl.loc["1", "at_rate"]), int(fl.loc["1", "at_rate"]))
    out["chat_naive_booked_ratio"] = nv.loc["1", "booked"] / nv.loc["0", "booked"]

    # 7) check against planted truth
    t = json.load(open("data/ground_truth.json"))
    an = {(a["market"], a["platform"]) for a in alerts if a["status"] == "confirmed"}
    watch = sorted({f"{a['market']} {a['platform']}" for a in alerts if a["status"] == "watch"})
    first_jp = min([a["week_start"] for a in alerts if a["market"] == "JP" and a["platform"] == "app_android" and a["status"] == "confirmed"], default=None)
    out["validation"] = [
        {"issue": "JP Android payment bug (from 2026-11-30)", "caught": ("JP", "app_android") in an, "detail": f"first alert week starting {first_jp}",
         "false_alerts": sorted([f"{m} {p}" for m, p in an if (m, p) != ("JP", "app_android")]), "watch": watch},
        {"issue": "IN iOS duplicate search events (from 2026-11-16)", "caught": any(r["market"] == "IN" and r["platform"] == "app_ios" for r in out["dq"]["duplicates"]),
         "detail": f"{out['volume']['duplicate_events']} duplicates found, {t['dup_events']} planted"},
        {"issue": "SG bot referral spike (2026-12-07..13)", "caught": out["volume"]["bot_sessions"] == t["bot_sessions"],
         "detail": f"{out['volume']['bot_sessions']} bot sessions removed, {t['bot_sessions']} planted"},
        {"issue": "KR English-only room pages", "caught": out["localisation_test"]["p"] < .05,
         "detail": f"estimated x{(1 + out['localisation_test']['rel']):.2f} vs true x{t['true_effects']['kr_english_page_multiplier']}"},
        {"issue": "A/B: total price up front", "caught": out["experiment"]["primary_rooms_to_rate"]["p"] < .05,
         "detail": f"estimated +{out['experiment']['primary_rooms_to_rate']['rel']*100:.1f}% vs true +{(t['true_effects']['ab_lift_rooms_to_rate']-1)*100:.0f}%. Missed: at this sample a true +6% is caught {out['experiment']['power']['power_at_6pct']*100:.0f}% of the time, and this run landed low. The report does not claim 'no effect'; it asks to keep running"},
        {"issue": "AI chat effect (randomised flag)", "caught": out["chat_flag_test"]["p"] < .05,
         "detail": f"estimated +{out['chat_flag_test']['rel']*100:.1f}% vs true +{(t['true_effects']['chat_lift_rate_to_details']-1)*100:.0f}%; naive booked ratio x{out['chat_naive_booked_ratio']:.1f}"},
    ]
    os.makedirs("outbox", exist_ok=True)
    json.dump(out, open("outbox/analysis.json", "w"), indent=1, default=lambda x: str(x)[:10] if hasattr(x, "isoformat") else float(x))
    write_report(out)
    for v in out["validation"]:
        print(("✔" if v["caught"] else "✘"), v["issue"], "-", v["detail"], v.get("false_alerts", ""), v.get("watch", ""))


def pct(x, d=1):
    return f"{x*100:.{d}f}%"


def write_report(o):
    f0 = o["funnel"]["all"][0]; e = o["experiment"]; pr = e["primary_rooms_to_rate"]; bk = e["booking_conversion"]
    lt = o["localisation_test"]; cf = o["chat_flag_test"]; v = o["volume"]
    L = []
    L += ["# Findings: Harbour & Pine Hotels booking funnel (synthetic)", "",
          "> All data is synthetic. Built to practise the work of a hotel digital product & data role: explore unfamiliar data, validate it, find what is broken, read experiments, and decide what to do next.", "",
          "## 1. Baseline (clean data)", "",
          f"{v['clean_sessions']:,} sessions over 8 weeks (26 Oct – 20 Dec 2026) after removing {v['bot_sessions']:,} bot sessions and {v['duplicate_events']:,} duplicate events.", "",
          "| Step | Share of sessions |", "|---|---|"]
    for k in ["search", "rooms_view", "rate_select", "guest_details", "payment", "booked"]:
        L.append(f"| {k} | {pct(f0[k])} |")
    L += ["", "By market (booked / sessions):", "", "| Market | Sessions | Booked | Revenue (USD) |", "|---|---|---|---|"]
    for r in o["funnel"]["market"]:
        L.append(f"| {r['segment']} | {r['sessions']:,} | {pct(r['booked'],2)} | {r['revenue']:,.0f} |")
    L += ["", "## 2. Data quality — fix before trusting any number", "",
          f"- **Duplicate events:** IN iOS app sends every `search` twice from {str(o['dq']['duplicates'][0]['first_seen'])[:10]} ({v['duplicate_events']} extra events). Searches per session jumped from {o['dq']['in_ios_search_per_session'][0]['searches_per_session']:.2f} to {o['dq']['in_ios_search_per_session'][1]['searches_per_session']:.2f}; an event-count funnel would show more searches than landings. Likely cause: app SDK update. Fix: de-duplicate on (session, event, timestamp) and raise with the app team.",
          f"- **Bot traffic:** {v['bot_sessions']:,} sessions from `dealsaggregator.example` with a script user agent, 7–13 Dec, SG only, landing page only. Bots were {pct(o['dq']['sg_bot_week']['bot_share'],0)} of SG sessions that week and cut reported SG conversion from {pct(o['dq']['sg_bot_week']['human_conversion'],2)} to {pct(o['dq']['sg_bot_week']['reported_conversion'],2)}. Fix: filter by user agent, block the referrer.", "",
          "## 3. Anomaly — something broke", ""]
    jp = [a for a in o["anomalies"] if a["market"] == "JP" and a["platform"] == "app_android" and a["status"] == "confirmed"]
    if jp:
        a = jp[0]
        L.append(f"- **JP Android app, payment step:** from the week starting {a['week_start']}, payment → booking fell from {pct(a['baseline'],0)} to {pct(a['observed'],0)} and stayed down every week after (exact binomial p < 0.01 each week). No other market or platform stayed down, which points at a release, not demand. Recommendation: roll back or hotfix the Android payment flow for the `ja` locale; estimate lost bookings and tell the JP market team.")
    others = [a for a in o["anomalies"] if a["status"] == "watch"]
    L.append("- Rule: a cell is **confirmed** when it is below its own baseline two weeks in a row (p < 0.01 each); one week alone is **watch**, because with ~30 payments a week per cell, single bad weeks happen by chance.")
    L.append(f"- On watch only (one week, then back to normal): {', '.join(f"{a['market']} {a['platform']} (week of {a['week_start']})" for a in others) or 'none'}. No action beyond a look at release notes.")
    L += ["", "## 4. Localisation — a product opportunity", "",
          f"- Korean visitors who land on an **English-only** room page move on to a rate {pct(lt['b'])} of the time, vs {pct(lt['a'])} on a Korean page ({pct(lt['rel'])} relative, p {'< 0.001' if lt['p']<.001 else f'= {lt['p']:.3f}'}). Osaka and Bangkok have no Korean room pages.",
          "- Caveat: page language is not randomised (it depends on the hotel), so part of the gap could be the hotels themselves. Next step: translate the two hotels' room pages and test it, rather than assume the full gap.", "",
          "## 5. Experiment — total price up front (B) vs nightly rate (A)", "",
          f"- Sample ratio check: p = {e['srm_p']:.2f} (no imbalance).",
          f"- **Primary metric, room view → rate select:** A {pct(pr['a'])}, B {pct(pr['b'])}, **{'+' if pr['rel']>0 else ''}{pct(pr['rel'])} relative** (95% CI {pr['lo']*100:+.1f} to {pr['hi']*100:+.1f} pts, p {'< 0.001' if pr['p']<.001 else f'= {pr['p']:.3f}'}).",
          f"- Booking conversion: A {pct(bk['a'],2)}, B {pct(bk['b'],2)} (p = {bk['p']:.2f}). Revenue per session: A ${e['revenue_per_session']['A']:.2f}, B ${e['revenue_per_session']['B']:.2f}.",
          f"- **Power:** with ~{e['power']['n_per_arm']:,} room views per arm the test can only detect a lift of about {pct(e['power']['mde_rel'],0)} relative (80% power). A 3% lift needs ~{e['power']['n_needed_3pct']:,} per arm, about {e['power']['days_needed_3pct']} days at this traffic; it has run {e['power']['days_run']}.",
          f"- **Recommendation: keep running, don't call it.** The interval still allows anything from about {pr['lo']/pr['a']*100:+.0f}% to {pr['hi']/pr['a']*100:+.0f}%, and a 3% lift on this step is worth having. Calling it 'no effect' now would be the wrong decision. Run to the planned length, then decide on the primary metric with booking conversion as a guardrail.", "",
          "## 6. AI chat concierge — don't trust the naive number", "",
          f"- Naive view: sessions that **opened** chat booked x{o['chat_naive_booked_ratio']:.1f} as often. That is mostly selection — people only see chat on a room page, so they were already further down the funnel.",
          f"- Fair view (chat was switched on at random for half of web sessions): rate select → guest details {pct(cf['a'])} without vs {pct(cf['b'])} with chat, **{pct(cf['rel'])} relative** (p {'< 0.001' if cf['p']<.001 else f'= {cf['p']:.3f}'}).",
          "- Recommendation: keep chat; report the randomised effect, not the naive one; next test what chat answers (price, cancellation, location) to see where the lift comes from.", "",
          "## 7. Did the analysis find what was planted?", "",
          "The generator plants six issues and writes the truth to `data/ground_truth.json`. This check runs every time.", "", "| Issue | Caught | Detail |", "|---|---|---|"]
    for x in o["validation"]:
        fa = (f" · false confirmed alerts: {', '.join(x['false_alerts'])}" if x.get("false_alerts") else (" · no false confirmed alerts" if "false_alerts" in x else "")) + (f" · watch only: {', '.join(x['watch'])}" if x.get("watch") else "")
        L.append(f"| {x['issue']} | {'yes' if x['caught'] else 'no'} | {x['detail']}{fa} |")
    L += ["", "---", "All data is public or synthetic. Built and tested without any guest, hotel or company data.",
          "모든 데이터는 공공 데이터 및 가상 데이터로 만들고 테스트했습니다."]
    open("reports/findings.md", "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
