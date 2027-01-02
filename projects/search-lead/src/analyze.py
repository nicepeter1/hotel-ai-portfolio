"""Does Google search interest lead real Jeju travel demand?

Demand: monthly domestic air arrivals at Jeju (CJU), Airportal (public statistics).
Search: Google Trends, Korea, monthly interest for 4 queries (stay, flight, trip, rent-a-car).
Everything is measured as year-over-year change (log, 12 months) so seasonality drops out.

Tests (out-of-sample, rolling: each prediction only uses data known before it):
  A. nowcast  - estimate THIS month's demand before the official number is out
                (search for this month is known; demand is known only up to last month)
  B. forecast - predict NEXT month's demand from what is known at the end of this month
Baseline = same model without search. COVID months (2020-02 .. 2022-06) are left out of training.
"""
import json, numpy as np, pandas as pd

a = pd.read_csv("data/cju_domestic_arrivals_monthly.csv")
g = pd.read_csv("data/google_trends_jeju_kr_monthly.csv")
d = a.merge(g, on="month")
d["month"] = pd.to_datetime(d["month"])
d = d.set_index("month")
Q = ["stay", "flight", "trip", "rentcar"]
NAMES = {"stay": "제주 숙소", "flight": "제주 항공권", "trip": "제주 여행", "rentcar": "제주 렌트카"}

y = np.log(d["cju_domestic_arrivals"])
yy = y.diff(12)
S = {k: np.log(d[k].clip(lower=1)).diff(12) for k in Q}
z = pd.concat([(S[k] - S[k].mean()) / S[k].std() for k in Q], axis=1).mean(axis=1)  # composite
S["composite"] = z
covid = (d.index >= "2020-02-01") & (d.index <= "2022-06-01")

# 1) lead-lag correlation (pre-COVID and post-COVID separately, and all non-COVID)
lagtab = {}
for k in Q + ["composite"]:
    row = {}
    for lag in range(0, 4):
        c = pd.concat([S[k].shift(lag), yy], axis=1)
        c = c[~covid].dropna()
        row[lag] = round(float(c.corr().iloc[0, 1]), 2)
    lagtab[k] = row


def rolling_eval(use_search, key, mode, start="2023-01-01"):
    """mode 'now': predict yy[t] from yy[t-1] (+ search[t]); 'next': predict yy[t] from yy[t-1] (+ search[t-1])."""
    X_lag = yy.shift(1)
    s = S[key] if mode == "now" else S[key].shift(1)
    rows = []
    for t in d.index[d.index >= start]:
        train = d.index[(d.index < t) & ~covid]
        df = pd.DataFrame({"y": yy, "x1": X_lag, "s": s}).loc[train].dropna()
        cols = ["x1", "s"] if use_search else ["x1"]
        A = np.column_stack([np.ones(len(df))] + [df[c] for c in cols])
        beta, *_ = np.linalg.lstsq(A, df["y"], rcond=None)
        xt = [1.0] + [X_lag[t] if c == "x1" else s[t] for c in cols]
        pred_yy = float(np.dot(beta, xt))
        prev_year = d["cju_domestic_arrivals"].shift(12)[t]
        pred = prev_year * np.exp(pred_yy)
        actual = d["cju_domestic_arrivals"][t]
        rows.append(dict(month=t.strftime("%Y-%m"), actual=int(actual), pred=int(round(pred)),
                         ape=abs(pred - actual) / actual))
    r = pd.DataFrame(rows)
    return r, float(r["ape"].mean())


results = {}
for mode in ("now", "next"):
    base_rows, base = rolling_eval(False, "trip", mode)
    results[mode] = {"baseline_mape": round(base * 100, 2), "by_query": {}}
    for k in Q + ["composite"]:
        rows, m = rolling_eval(True, k, mode)
        results[mode]["by_query"][k] = dict(mape=round(m * 100, 2),
                                            error_cut_pct=round((base - m) / base * 100, 1),
                                            wins=int((rows["ape"] < base_rows["ape"]).sum()),
                                            n=len(rows))
    best = min(results[mode]["by_query"], key=lambda k: results[mode]["by_query"][k]["mape"])
    results[mode]["best"] = best
    best_rows, _ = rolling_eval(True, best, mode)
    results[mode]["series"] = dict(month=base_rows["month"].tolist(), actual=base_rows["actual"].tolist(),
                                   baseline=base_rows["pred"].tolist(), with_search=best_rows["pred"].tolist())

# seasonal-naive reference (same month last year), for context
sn = d["cju_domestic_arrivals"].shift(12)
m = d.index >= "2023-01-01"
sn_mape = float((abs(sn[m] - d["cju_domestic_arrivals"][m]) / d["cju_domestic_arrivals"][m]).mean() * 100)

out = dict(meta=dict(months=len(d), first=d.index[0].strftime("%Y-%m"), last=d.index[-1].strftime("%Y-%m"),
                     eval_from="2023-01", eval_n=int(m.sum()), names=NAMES),
           lag_corr=lagtab, tests=results, seasonal_naive_mape=round(sn_mape, 2),
           series=dict(month=[x.strftime("%Y-%m") for x in d.index],
                       arrivals=d["cju_domestic_arrivals"].tolist(),
                       **{k: d[k].tolist() for k in Q}))
json.dump(out, open("data/results.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: out[k] for k in ("lag_corr", "seasonal_naive_mape")}, ensure_ascii=False))
for mode in ("now", "next"):
    print(mode, "baseline", results[mode]["baseline_mape"], "best", results[mode]["best"],
          {k: (v["mape"], v["error_cut_pct"], f'{v["wins"]}/{v["n"]}') for k, v in results[mode]["by_query"].items()})
