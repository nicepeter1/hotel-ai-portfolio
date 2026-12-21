"""Which actions moved F&B results, and which review signals hurt them.

1. Review signals: weekly complaint rate per outlet x topic vs the trailing 8 weeks (exact binomial);
   two consecutive weeks at p<0.01 = confirmed.
2. Action effects: per outlet, log(covers / check / revenue) ~ weekday + month + holiday + rain + year
   + one dummy per action (+ confirmed review-signal windows). Effects = exp(b)-1 with robust 95% CI.
   Compared with two naive readings: before/after and vs last year.
3. Every verdict is scored against data/ground_truth.json.
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

import os
ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("FNB_DATA", ROOT / "data"))
QUIET = bool(os.environ.get("FNB_QUIET"))
perf = pd.read_csv(DATA / "daily_fnb.csv", parse_dates=["date"])
rev = pd.read_csv(DATA / "reviews.csv", parse_dates=["date"])
acts = pd.read_csv(DATA / "actions.csv", parse_dates=["start", "end"])
hol = set(pd.read_csv(ROOT / "data" / "holidays_kr.csv", parse_dates=["date"])["date"])
wx = pd.read_csv(DATA / "weather.csv", parse_dates=["date"])
truth = json.loads((DATA / "ground_truth.json").read_text())
perf = perf.merge(wx, on="date")
NAME = {u: f'{v["outlet"]} {v["period"]}' if v["outlet"] != v["period"] else v["outlet"] for u, v in truth["units"].items()}
NAME = {"PK_BF": "파인 키친 조식", "PK_LU": "파인 키친 런치", "PK_DI": "파인 키친 디너", "RL": "리버 라운지", "CB": "코르크 바", "RS": "룸서비스"}

# ---------------- 1. review signals ----------------
rev["week"] = rev["date"].dt.to_period("W-SUN").dt.start_time
tot = rev.groupby(["unit", "week"]).size().rename("n")
neg = rev[rev.polarity == "neg"].groupby(["unit", "topic", "week"]).size().rename("k")
signals = []
for (u, t), s in neg.groupby(level=[0, 1]):
    n = tot.loc[u]
    k = s.droplevel([0, 1]).reindex(n.index, fill_value=0)
    i, first = 12, None
    while i < len(n):
        base = max(k.iloc[:i - 1].sum() / n.iloc[:i - 1].sum(), 0.005)      # all history before the 2-week window
        kk, nn = int(k.iloc[i - 1:i + 1].sum()), int(n.iloc[i - 1:i + 1].sum())
        # strict: ~1,500 outlet-topic-week tests, so p<0.001 on 2 weeks and the 3rd week still at 2x baseline
        if (kk >= 4 and i + 1 < len(n) and stats.binomtest(kk, nn, base, alternative="greater").pvalue < 0.001
                and k.iloc[i + 1] / max(n.iloc[i + 1], 1) >= 2 * base):
            first = n.index[i - 1]; break
        i += 1
    if first is None:
        continue
    rate = k / n
    after = rate[rate.index >= first]
    end = after.index[-1] + pd.Timedelta(weeks=1)
    for j in range(1, len(after)):                                          # ends after 2 weeks back near baseline
        if after.iloc[j] < base * 1.5 and after.iloc[j - 1] < base * 1.5:
            end = after.index[j - 1]; break
    sub = rev[(rev.unit == u) & (rev.topic == t) & (rev.polarity == "neg") & (rev.date >= first) & (rev.date < end)]
    signals.append(dict(unit=u, topic=t, start=str(first.date()), end=str((end - pd.Timedelta(days=1)).date()),
                        base_rate=round(float(base), 3), peak_rate=round(float(after[after.index < end].max()), 3),
                        weekend_share=round(float((sub.date.dt.dayofweek >= 5).mean()), 2), complaints=int(len(sub))))

# ---------------- 2. action effects ----------------
def design(df, extra):
    X = pd.DataFrame({"const": 1.0}, index=df.index)
    for d in range(1, 7): X[f"dow{d}"] = (df.date.dt.dayofweek == d).astype(float)
    for m in range(2, 13): X[f"m{m}"] = (df.date.dt.month == m).astype(float)
    X["holiday"] = df.date.isin(hol).astype(float)
    X["rain"] = (df.rain_mm > 3).astype(float)
    X["year2"] = (df.date >= "2025-12-01").astype(float)
    for k, v in extra.items(): X[k] = v.astype(float)
    return X

def ols(y, X):
    Xv, yv = X.values, y.values
    XtX_inv = np.linalg.pinv(Xv.T @ Xv)
    b = XtX_inv @ Xv.T @ yv
    e = yv - Xv @ b
    n, k = Xv.shape
    meat = Xv.T @ (Xv * (e ** 2)[:, None]) * n / (n - k)       # HC1
    se = np.sqrt(np.diag(XtX_inv @ meat @ XtX_inv))
    return pd.Series(b, X.columns), pd.Series(se, X.columns)

results = []
for u, df in perf.groupby("unit"):
    df = df.sort_values("date").reset_index(drop=True)
    extra = {}
    for a in acts[acts.unit == u].itertuples():
        extra[a.id] = (df.date >= a.start) & (df.date <= a.end)
    for s in [s for s in signals if s["unit"] == u]:
        m = (df.date >= s["start"]) & (df.date <= s["end"])
        if s["weekend_share"] >= 0.7:
            m &= df.date.dt.dayofweek >= 5
        extra[f'SIG_{s["topic"]}'] = m
    X = design(df, extra)
    est = {}
    for y in ("covers", "avg_check", "revenue"):
        b, se = ols(np.log(df[y].clip(lower=1)), X)
        est[y] = {k: (float(np.expm1(b[k])), float(np.expm1(b[k] - 1.96 * se[k])), float(np.expm1(b[k] + 1.96 * se[k]))) for k in extra}
    for k in extra:
        row = dict(unit=u, key=k, **{f"{y}_{p}": est[y][k][i] for y in est for i, p in enumerate(("eff", "lo", "hi"))})
        if k.startswith("A"):
            a = acts[acts.id == k].iloc[0]
            w = (df.date >= a.start) & (df.date <= a.end)
            L = int(w.sum())
            before = df[(df.date < a.start)].tail(L)
            ly = df[(df.date >= a.start - pd.Timedelta(days=364)) & (df.date <= a.end - pd.Timedelta(days=364))]
            row.update(naive_before_after=float(df[w].revenue.mean() / before.revenue.mean() - 1),
                       naive_vs_ly=float(df[w].revenue.mean() / ly.revenue.mean() - 1),
                       name=a["name"], type=a["type"], start=str(a.start.date()), end=str(a.end.date()))
        results.append(row)
res = pd.DataFrame(results)

def verdict(r):
    if r.revenue_lo > 0: return "효과 있음"
    if r.revenue_hi < 0: return "매출 감소"
    return "효과 불분명"
res["verdict"] = res.apply(verdict, axis=1)
res["note"] = ""
res.loc[(res.covers_lo > 0) & (res.revenue_hi < 0), "note"] = "커버는 늘었지만 객단가 하락으로 매출 감소"
res.loc[(res.covers_lo > 0) & (res.revenue_lo <= 0) & (res.revenue_hi >= 0), "note"] = "커버는 늘었지만 매출 효과는 불분명"

# ---------------- 3. score against truth ----------------
score = []
for a in truth["actions"]:
    r = res[res.key == a["id"]].iloc[0]
    days_n = (pd.Timestamp(a["end"]) - pd.Timestamp(a["start"])).days + 1
    cov = a["covers"] * (np.exp(-np.arange(days_n) / 14).mean() if a.get("decay") else 1)
    true_rev = (1 + cov) * (1 + a["check"]) - 1
    true_v = "효과 있음" if true_rev > 0.02 else ("매출 감소" if true_rev < -0.02 else "효과 불분명")
    naive_v = "효과 있음" if r.naive_before_after > 0.03 else ("매출 감소" if r.naive_before_after < -0.03 else "효과 불분명")
    score.append(dict(id=a["id"], unit=NAME[a["unit"]], name=a["name"], true_revenue=round(true_rev, 3),
                      est_revenue=round(r.revenue_eff, 3), ci=[round(r.revenue_lo, 3), round(r.revenue_hi, 3)],
                      true_verdict=true_v, model_verdict=r.verdict, model_ok=r.verdict == true_v,
                      naive_before_after=round(r.naive_before_after, 3), naive_verdict=naive_v, naive_ok=naive_v == true_v,
                      naive_vs_ly=round(r.naive_vs_ly, 3)))
iss = truth["issue"]
found = [s for s in signals if s["unit"] == iss["unit"] and s["topic"] == iss["topic"]]
sig_row = res[(res.unit == iss["unit"]) & (res.key == f'SIG_{iss["topic"]}')]
false_signals = [s for s in signals if not (s["unit"] == iss["unit"] and s["topic"] == iss["topic"])]

out = dict(
    signals=signals, false_signals=false_signals,
    issue_check=dict(found=bool(found), detected_start=found[0]["start"] if found else None, true_start=iss["start"],
                     weekend_cover_effect=round(float(sig_row.covers_eff.iloc[0]), 3) if len(sig_row) else None,
                     ci=[round(float(sig_row.covers_lo.iloc[0]), 3), round(float(sig_row.covers_hi.iloc[0]), 3)] if len(sig_row) else None,
                     true_effect=iss["weekend_cover_drop"]),
    actions=score,
    effects=res.round(4).to_dict(orient="records"),
)
OUTDIR = DATA if QUIET else ROOT / "outbox"
OUTDIR.mkdir(exist_ok=True)
(OUTDIR / "analysis.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str))

L = ["# Findings (synthetic data, scored against planted truth)", "", "## Actions", "",
     "| Action | Outlet | True revenue effect | Model estimate (95% CI) | Model verdict | Naive before/after | Naive verdict |", "|---|---|---|---|---|---|---|"]
for s in score:
    L.append(f'| {s["name"]} | {s["unit"]} | {s["true_revenue"]:+.1%} | {s["est_revenue"]:+.1%} ({s["ci"][0]:+.1%} ~ {s["ci"][1]:+.1%}) | '
             f'{s["model_verdict"]} {"✅" if s["model_ok"] else "❌"} | {s["naive_before_after"]:+.1%} | {s["naive_verdict"]} {"✅" if s["naive_ok"] else "❌"} |')
L += ["", f'Model verdicts correct: {sum(s["model_ok"] for s in score)}/{len(score)} · naive before/after correct: {sum(s["naive_ok"] for s in score)}/{len(score)}', "",
      "## Review signals", ""]
for s in signals:
    L.append(f'- {NAME[s["unit"]]} · {s["topic"]}: {s["start"]} ~ {s["end"]}, complaint rate {s["base_rate"]:.0%} → peak {s["peak_rate"]:.0%}, weekend share {s["weekend_share"]:.0%}')
ic = out["issue_check"]
L += ["", f'Planted issue found: {ic["found"]} (detected from week of {ic["detected_start"]}, true start {ic["true_start"]}); '
      f'weekend cover effect {ic["weekend_cover_effect"]:+.1%} (CI {ic["ci"][0]:+.1%} ~ {ic["ci"][1]:+.1%}), true {ic["true_effect"]:+.0%}' if ic["found"] else "Planted issue NOT found",
      f'False review signals: {len(false_signals)}']
if not QUIET:
    (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "reports" / "findings.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))
