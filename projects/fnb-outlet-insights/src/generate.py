"""Synthetic daily F&B results for a fictional hotel, with planted action effects and review signals.

Hotel: 하버앤파인 가람 (fictional). Two years: 2024-12-01 .. 2026-11-30.
Public input: Korean public holidays (data/holidays_kr.csv).
Weather is synthetic (seasonal rain probability for central Korea) because the weather
archive is not reachable from this environment; data/weather.csv can be replaced with real
KMA ASOS daily data (date, rain_mm) without changing anything else.

Truth for every planted effect is written to data/ground_truth.json so the analysis can be scored.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
import os
rng = np.random.default_rng(int(os.environ.get("FNB_SEED", 2027)))
DATA = Path(os.environ.get("FNB_DATA", ROOT / "data"))
DATA.mkdir(parents=True, exist_ok=True)
START, END = "2024-12-01", "2026-11-30"
days = pd.date_range(START, END, freq="D")

# ---------------- units: outlet x meal period ----------------
UNITS = {
    # id: (outlet, period, base covers/day, base check KRW, dow factors Mon..Sun, holiday factor, rain factor)
    "PK_BF": ("파인 키친", "조식", 140, 42000, [0.85, 0.82, 0.82, 0.85, 0.95, 1.35, 1.36], 1.25, 1.00),
    "PK_LU": ("파인 키친", "런치", 70, 55000, [1.05, 1.10, 1.10, 1.08, 1.12, 0.85, 0.70], 0.80, 0.94),
    "PK_DI": ("파인 키친", "디너", 90, 78000, [0.70, 0.72, 0.80, 0.90, 1.30, 1.45, 1.13], 1.20, 0.96),
    "RL":    ("리버 라운지", "카페", 110, 16000, [0.85, 0.85, 0.88, 0.90, 1.00, 1.30, 1.22], 1.20, 1.12),
    "CB":    ("코르크 바", "바", 35, 62000, [0.60, 0.70, 0.80, 0.95, 1.45, 1.60, 0.90], 1.05, 0.92),
    "RS":    ("룸서비스", "룸서비스", 18, 45000, [0.95, 0.95, 0.95, 0.95, 1.00, 1.10, 1.10], 1.10, 1.08),
}
# month seasonality per unit group (Jan..Dec)
SEASON = {
    "leisure": [0.85, 0.92, 0.95, 1.00, 1.08, 1.00, 1.12, 1.18, 1.02, 1.05, 0.95, 1.15],
    "business": [0.90, 0.95, 1.05, 1.05, 1.02, 1.00, 0.92, 0.88, 1.05, 1.06, 1.08, 1.02],
}
GROUP = {"PK_BF": "leisure", "PK_LU": "business", "PK_DI": "leisure", "RL": "leisure", "CB": "business", "RS": "leisure"}

hol = pd.read_csv(ROOT / "data" / "holidays_kr.csv", parse_dates=["date"])
is_hol = days.isin(hol["date"])

# synthetic weather: rain probability by month (central Korea climatology shape)
p_rain = np.array([0.18, 0.18, 0.25, 0.27, 0.28, 0.33, 0.52, 0.45, 0.30, 0.20, 0.25, 0.22])
rain = rng.random(len(days)) < p_rain[days.month - 1]
rain_mm = np.where(rain, np.round(rng.gamma(1.4, 8.0, len(days)), 1), 0.0)
pd.DataFrame({"date": days.date, "rain_mm": rain_mm}).to_csv(DATA / "weather.csv", index=False)

# ---------------- planted actions (analysis year Dec-2025..Nov-2026) ----------------
ACTIONS = [
    dict(id="A1", unit="PK_DI", type="시즌 메뉴 변경", name="봄 시즌 디너 메뉴 (디저트 코너 강화)", start="2026-03-02", end="2026-05-31",
         covers=0.03, check=0.07, note="worked: check up, small cover lift"),
    dict(id="A2", unit="CB", type="인플루언서 협업", name="와인 인플루언서 3인 방문·릴스", start="2026-04-06", end="2026-04-26",
         covers=0.25, check=0.0, decay=True, note="worked: strong but fading cover lift"),
    dict(id="A3", unit="RL", type="프로모션·할인", name="라운지 음료 20% 할인", start="2026-06-01", end="2026-06-30",
         covers=0.12, check=-0.18, note="covers up but revenue down"),
    dict(id="A4", unit="PK_BF", type="카드사 할인", name="카드사 조식 15% 청구할인 (주말)", start="2026-07-01", end="2026-07-31",
         covers=0.0, check=0.0, note="no effect; July peak makes before/after look good"),
    dict(id="A5", unit="PK_LU", type="홍보", name="직장인 런치 SNS 광고", start="2026-09-01", end="2026-09-30",
         covers=0.09, check=0.0, note="worked: covers up"),
    dict(id="A6", unit="PK_DI", type="시즌 메뉴 변경", name="가을 시즌 디너 메뉴", start="2026-10-05", end="2026-11-29",
         covers=0.0, check=0.0, note="no measurable effect"),
]
# review-driven issue: weekend breakfast wait complaints -> weekend breakfast covers drop until fix
ISSUE = dict(id="R1", unit="PK_BF", topic="대기", start="2026-08-01", drop_start="2026-08-15", fix="2026-09-21",
             weekend_cover_drop=-0.08, note="wait complaints rise from Aug; weekend covers -8% until the queue alert fix on 9/21")

rows = []
for u, (outlet, period, base_cov, base_chk, dowf, holf, rainf) in UNITS.items():
    season = np.array(SEASON[GROUP[u]])[days.month - 1]
    trend = np.where(days >= "2025-12-01", 1.04, 1.0)          # +4% year two
    cov_mu = base_cov * np.array(dowf)[days.dayofweek] * season * trend
    cov_mu = cov_mu * np.where(is_hol, holf, 1.0) * np.where(rain_mm > 3, rainf, 1.0)
    chk_mu = base_chk * np.where(days >= "2025-12-01", 1.03, 1.0) * np.where(days.dayofweek >= 4, 1.03, 1.0)
    budget_cov = cov_mu.copy()                                  # plan = expected level without actions
    a_cov = np.ones(len(days)); a_chk = np.ones(len(days))
    for a in [a for a in ACTIONS if a["unit"] == u]:
        m = (days >= a["start"]) & (days <= a["end"])
        if a.get("decay"):
            k = np.arange(m.sum()); lift = a["covers"] * np.exp(-k / 14)
            a_cov[m] *= 1 + lift
        else:
            a_cov[m] *= 1 + a["covers"]
        a_chk[m] *= 1 + a["check"]
    if u == ISSUE["unit"]:
        m = (days >= ISSUE["drop_start"]) & (days < ISSUE["fix"]) & (days.dayofweek >= 5)
        a_cov[m] *= 1 + ISSUE["weekend_cover_drop"]
    covers = rng.poisson(cov_mu * a_cov * rng.lognormal(0, 0.06, len(days)))
    check = np.round(chk_mu * a_chk * rng.lognormal(0, 0.04, len(days)), -2)
    budget_rev = budget_cov * 1.05 * chk_mu * 1.02             # plan: +5% covers, +2% check over expected
    for i, d in enumerate(days):
        rows.append((d.date(), u, outlet, period, int(covers[i]), int(check[i]), int(covers[i] * check[i]), int(round(budget_rev[i], -3))))

perf = pd.DataFrame(rows, columns=["date", "unit", "outlet", "period", "covers", "avg_check", "revenue", "budget_revenue"])
perf.to_csv(DATA / "daily_fnb.csv", index=False)
pd.DataFrame(ACTIONS).to_csv(DATA / "actions.csv", index=False)

# ---------------- reviews on 5 channels ----------------
CHANNELS = {"네이버 플레이스": 0.02, "네이버 블로그": 0.003, "구글": 0.004, "캐치테이블": 0.004, "인스타그램": 0.005}
RATED = {"네이버 플레이스", "구글", "캐치테이블"}
TOPICS_POS = {"맛": "음식이 맛있어요", "메뉴 구성": "메뉴 구성이 다양해요", "서비스": "직원분들이 친절해요", "분위기": "분위기가 좋아요", "디저트": "디저트가 훌륭해요"}
TOPICS_NEG = {"대기": "대기가 길었어요", "가격": "가격이 부담돼요", "서비스": "응대가 늦었어요", "맛": "음식이 식어 있었어요", "소음": "시끄러웠어요"}
rev = []
pv = perf.set_index(["date", "unit"])
for (d, u), r in pv.iterrows():
    d = pd.Timestamp(d)
    for ch, rate in CHANNELS.items():
        if ch == "캐치테이블" and u not in ("PK_DI", "PK_LU", "CB"):
            continue
        n = rng.poisson(r.covers * rate)
        for _ in range(n):
            p_neg = 0.18
            topic_w = {"대기": 0.15, "가격": 0.30, "서비스": 0.20, "맛": 0.20, "소음": 0.15}
            if u == "PK_BF" and pd.Timestamp(ISSUE["start"]) <= d < pd.Timestamp(ISSUE["fix"]) and d.dayofweek >= 5:
                p_neg = 0.40; topic_w = {"대기": 0.70, "가격": 0.10, "서비스": 0.10, "맛": 0.05, "소음": 0.05}
            if u == "PK_DI" and pd.Timestamp("2026-03-02") <= d <= pd.Timestamp("2026-05-31"):
                p_neg = 0.14
            neg = rng.random() < p_neg
            if neg:
                t = rng.choice(list(topic_w), p=np.array(list(topic_w.values())) / sum(topic_w.values())); text = TOPICS_NEG[t]
            else:
                pw = {"맛": 0.3, "메뉴 구성": 0.2, "서비스": 0.2, "분위기": 0.2, "디저트": 0.1}
                if u == "PK_DI" and pd.Timestamp("2026-03-02") <= d <= pd.Timestamp("2026-05-31"):
                    pw["디저트"] = 0.4
                t = rng.choice(list(pw), p=np.array(list(pw.values())) / sum(pw.values())); text = TOPICS_POS[t]
            rating = (int(rng.choice([1, 2, 3], p=[0.3, 0.4, 0.3])) if neg else int(rng.choice([4, 5], p=[0.35, 0.65]))) if ch in RATED else None
            rev.append((d.date(), u, ch, "neg" if neg else "pos", t, rating, text))
reviews = pd.DataFrame(rev, columns=["date", "unit", "channel", "polarity", "topic", "rating", "text"])
reviews.to_csv(DATA / "reviews.csv", index=False)

truth = {"actions": ACTIONS, "issue": ISSUE,
         "units": {u: {"outlet": v[0], "period": v[1]} for u, v in UNITS.items()},
         "note": "Effects are multiplicative on expected covers / average check. Weather is synthetic."}
(DATA / "ground_truth.json").write_text(json.dumps(truth, ensure_ascii=False, indent=1))
print(len(perf), "unit-days,", len(reviews), "reviews")
print(perf.groupby("unit").revenue.sum().div(1e8).round(2))
