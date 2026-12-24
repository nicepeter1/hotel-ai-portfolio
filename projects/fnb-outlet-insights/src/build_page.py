"""Daily report (F&B and Sales & Marketing heads), weekly GM brief and the dashboard page."""
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
perf = pd.read_csv(ROOT / "data" / "daily_fnb.csv", parse_dates=["date"])
rev = pd.read_csv(ROOT / "data" / "reviews.csv", parse_dates=["date"])
an = json.loads((ROOT / "outbox" / "analysis.json").read_text())
sim = json.loads((ROOT / "outbox" / "resimulation.json").read_text())
NAME = {"PK_BF": "파인 키친 조식", "PK_LU": "파인 키친 런치", "PK_DI": "파인 키친 디너", "RL": "리버 라운지", "CB": "코르크 바", "RS": "룸서비스"}
ORDER = list(NAME)
DAY = pd.Timestamp("2026-11-30")
WEEK = (pd.Timestamp("2026-11-23"), pd.Timestamp("2026-11-29"))
LY = pd.Timedelta(days=364)  # same weekday last year

def agg(df):
    g = df.groupby("unit").agg(covers=("covers", "sum"), revenue=("revenue", "sum"), budget=("budget_revenue", "sum"))
    g["avg_check"] = g.revenue / g.covers
    return g.reindex(ORDER)

def block(start, end):
    cur = agg(perf[(perf.date >= start) & (perf.date <= end)])
    ly = agg(perf[(perf.date >= start - LY) & (perf.date <= end - LY)])
    out = []
    for u in ORDER:
        c, l = cur.loc[u], ly.loc[u]
        out.append(dict(unit=u, name=NAME[u], covers=int(c.covers), avg_check=int(round(c.avg_check, -2)), revenue=int(c.revenue),
                        budget=int(c.budget), vs_budget=round(c.revenue / c.budget - 1, 3), vs_ly=round(c.revenue / l.revenue - 1, 3),
                        covers_vs_ly=round(c.covers / l.covers - 1, 3), check_vs_ly=round(c.avg_check / l.avg_check - 1, 3)))
    t, tl = cur.sum(), ly.sum()
    total = dict(covers=int(t.covers), revenue=int(t.revenue), budget=int(t.budget), vs_budget=round(t.revenue / t.budget - 1, 3),
                 vs_ly=round(t.revenue / tl.revenue - 1, 3), avg_check=int(round(t.revenue / t.covers, -2)))
    return dict(rows=out, total=total)

daily = block(DAY, DAY)
mtd = block(DAY.replace(day=1), DAY)
week = block(*WEEK)

# monthly revenue per unit (analysis year) with budget and LY
months = pd.period_range("2025-12", "2026-11", freq="M")
monthly = {"labels": [f"{m.year % 100}.{m.month:02d}" for m in months], "revenue": [], "budget": [], "ly": []}
pm = perf.assign(m=perf.date.dt.to_period("M"))
for m in months:
    cur = pm[pm.m == m]; prev = pm[pm.m == m - 12]
    monthly["revenue"].append(round(cur.revenue.sum() / 1e6)); monthly["budget"].append(round(cur.budget_revenue.sum() / 1e6))
    monthly["ly"].append(round(prev.revenue.sum() / 1e6))

# reviews this week by channel
wr = rev[(rev.date >= WEEK[0]) & (rev.date <= WEEK[1])]
channels = []
for ch, g in wr.groupby("channel"):
    channels.append(dict(channel=ch, n=int(len(g)), rating=None if g.rating.isna().all() else round(float(g.rating.mean()), 2),
                         neg_share=round(float((g.polarity == "neg").mean()), 2),
                         top_pos=g[g.polarity == "pos"].topic.value_counts().index[0] if (g.polarity == "pos").any() else "-",
                         top_neg=g[g.polarity == "neg"].topic.value_counts().index[0] if (g.polarity == "neg").any() else "-"))
channels.sort(key=lambda x: -x["n"])

# weekly complaint rate of the planted-issue topic (for the chart)
rev["week"] = rev.date.dt.to_period("W-SUN").dt.start_time
bf = rev[(rev.unit == "PK_BF") & (rev.date >= "2026-05-01")]
wk = bf.groupby("week").size()
wait = bf[(bf.polarity == "neg") & (bf.topic == "대기")].groupby("week").size().reindex(wk.index, fill_value=0)
wait_series = {"labels": [d.strftime("%m/%d") for d in wk.index], "rate": [round(float(x) * 100, 1) for x in (wait / wk)]}

# actions table
actions = [dict(**a, verdict_text=a["model_verdict"]) for a in an["actions"]]

# English labels for the KO/EN toggle
NAME_EN = {"PK_BF": "Pine Kitchen breakfast", "PK_LU": "Pine Kitchen lunch", "PK_DI": "Pine Kitchen dinner",
           "RL": "River Lounge", "CB": "Cork Bar", "RS": "Room service"}
UNIT_EN = {NAME[k]: v for k, v in NAME_EN.items()}
ACT_EN = {"A1": "Spring dinner menu (bigger dessert station)", "A2": "Wine influencers: 3 visits + reels",
          "A3": "Lounge drinks 20% off", "A4": "Card-company breakfast 15% cashback (weekends)",
          "A5": "Office-worker lunch social ads", "A6": "Autumn dinner menu"}
CH_EN = {"네이버 플레이스": "Naver Place", "네이버 블로그": "Naver Blog", "구글": "Google", "캐치테이블": "CatchTable", "인스타그램": "Instagram"}
TOPIC_EN = {"맛": "taste", "메뉴 구성": "menu variety", "서비스": "service", "분위기": "ambience", "디저트": "desserts",
            "대기": "waiting", "가격": "price", "소음": "noise", "-": "-"}
VERDICT_EN = {"효과 있음": "Worked", "매출 감소": "Revenue down", "효과 불분명": "Unclear"}

# next actions for the GM brief (rules, not a model), Korean and English
nxt = []
for r in week["rows"]:
    if r["vs_budget"] < -0.05:
        weak_cov = r["covers_vs_ly"] < r["check_vs_ly"]
        drv, drv_en = ("커버", "covers") if weak_cov else ("객단가", "average check")
        nxt.append(dict(ko=f'{r["name"]}: 주간 매출이 목표 대비 {r["vs_budget"]:+.0%}. 작년 대비 {drv} 쪽이 약하므로 {drv} 회복 액션을 우선 검토',
                        en=f'{NAME_EN[r["unit"]]}: week revenue {r["vs_budget"]:+.0%} vs target. {drv_en.capitalize()} are the weak side vs last year, so start with actions that win back {drv_en}'))
sig_items, act_items = [], []
for a in an["actions"]:
    u_en = UNIT_EN[a["unit"]]
    if a["model_verdict"] == "효과 있음":
        act_items.append(dict(ko=f'{a["unit"]} · {a["name"]}: 매출 {a["est_revenue"]:+.0%} 효과 확인 → 내년 같은 시즌 반복 편성 검토',
                              en=f'{u_en} · {ACT_EN[a["id"]]}: revenue {a["est_revenue"]:+.0%} confirmed → plan it again for the same season next year'))
    elif a["model_verdict"] == "매출 감소":
        act_items.append(dict(ko=f'{a["unit"]} · {a["name"]}: 커버는 늘었지만 매출 {a["est_revenue"]:+.0%} → 할인 대신 세트·업셀 방식으로 재설계',
                              en=f'{u_en} · {ACT_EN[a["id"]]}: more covers but revenue {a["est_revenue"]:+.0%} → redesign as a set or upsell instead of a discount'))
sig = an["issue_check"]
if sig["found"]:
    sig_items.append(dict(ko=f'파인 키친 조식 · 주말 대기 불만: {sig["detected_start"]} 주부터 신호, 주말 커버 {sig["weekend_cover_effect"]:+.0%} 영향 추정 → 대기 알림 이후 불만률 추이 계속 확인',
                          en=f'Pine Kitchen breakfast · weekend waiting complaints: signal from the week of {sig["detected_start"]}, about {sig["weekend_cover_effect"]:+.0%} weekend covers → keep watching the complaint rate after the queue alert'))
for c in channels:
    if c["neg_share"] >= 0.25:
        sig_items.append(dict(ko=f'{c["channel"]}: 이번 주 불만 비중 {c["neg_share"]:.0%} (주요 불만: {c["top_neg"]}) → 답글·원인 확인',
                              en=f'{CH_EN[c["channel"]]}: {c["neg_share"]:.0%} complaints this week (mostly {TOPIC_EN[c["top_neg"]]}) → reply and find the cause'))
for c in channels:
    c.update(channel_en=CH_EN[c["channel"]], top_pos_en=TOPIC_EN[c["top_pos"]], top_neg_en=TOPIC_EN[c["top_neg"]])
for a in actions:
    a.update(name_en=ACT_EN[a["id"]], unit_en=UNIT_EN[a["unit"]], model_verdict_en=VERDICT_EN[a["model_verdict"]], naive_verdict_en=VERDICT_EN[a["naive_verdict"]])
for b in (daily, mtd, week):
    for r in b["rows"]:
        r["name_en"] = NAME_EN[r["unit"]]
signals_out = [dict(s, topic_en=TOPIC_EN[s["topic"]]) for s in an["signals"]]

data = dict(day=DAY.strftime("%Y-%m-%d"), week=[WEEK[0].strftime("%m/%d"), WEEK[1].strftime("%m/%d")], daily=daily, mtd=mtd, weekly=week,
            monthly=monthly, channels=channels, wait=wait_series, actions=actions, issue=an["issue_check"],
            signals=signals_out, false_signals=len(an["false_signals"]), sim=sim, next=(nxt[:3] + sig_items + act_items)[:7], names=NAME, names_en=NAME_EN)
(ROOT / "outbox" / "page_data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1))
tpl = (ROOT / "web" / "template.html").read_text()
(ROOT / "web" / "index.html").write_text(tpl.replace("/*DATA*/null", json.dumps(data, ensure_ascii=False)))
print("ok", len(nxt), "next actions;", daily["total"], week["total"])
