"""Robustness checks for No.05: did search per traveler fall faster after 2023?
Model (monthly, COVID months 2020-02..2022-12 dropped):
  log(search/travelers) = month-of-year dummies + a*t + b*(t-2023.0)*post + c*post
b = change in yearly slope after 2023 (the 'break').  Uncertainty: block bootstrap by calendar year.
Placebo: same model on 2016-2019 only with a fake break at 2018-01 -> should be ~0."""
import json, numpy as np, pandas as pd
rng = np.random.default_rng(7)
def L(p):
    d = pd.read_csv(p); d["month"] = pd.to_datetime(d["month"]); return d.set_index("month")
a = L("data/cju_domestic_arrivals_monthly.csv"); n = L("data/naver_trend_jeju_monthly.csv")
k = L("data/kto_arrivals_by_country_monthly.csv")
G = {c: L(f"data/gt_inbound_{c}.csv") for c in ["JP", "TW"]}
SER = {
    "JP 韓国旅行 (Google)": (G["JP"]["trip"], k["JP"]), "JP 韓国 航空券 (Google)": (G["JP"]["flight"], k["JP"]),
    "JP ソウル ホテル (Google)": (G["JP"]["hotel"], k["JP"]),
    "TW 韓國旅遊 (Google)": (G["TW"]["trip"], k["TW"]), "TW 韓國 機票 (Google)": (G["TW"]["flight"], k["TW"]),
    "TW 首爾 住宿 (Google)": (G["TW"]["hotel"], k["TW"]),
    "KR 제주 여행 (Naver)": (n["trip"], a["cju_domestic_arrivals"]), "KR 제주 숙소 (Naver)": (n["stay"], a["cju_domestic_arrivals"]),
    "KR 제주 항공권 (Naver)": (n["flight"], a["cju_domestic_arrivals"]), "KR 제주 렌트카 (Naver)": (n["rentcar"], a["cju_domestic_arrivals"]),
}
def frame(s, t, start="2016-01", end="2026-11", brk=2023.0, drop_outliers=False):
    d = pd.DataFrame({"s": s, "t": t}).loc[start:end]
    d = d[~((d.index >= "2020-02-01") & (d.index <= "2022-12-01"))]
    d = d[(d.s > 0) & (d.t > 0)]
    y = np.log(d.s / d.t)
    if drop_outliers:   # drop months where search is >2.5x its 12-month rolling median (one-off spikes)
        med = d.s.rolling(12, center=True, min_periods=6).median()
        keep = d.s <= 2.5 * med; d, y = d[keep], y[keep]
    tt = d.index.year + (d.index.month - 1) / 12
    post = (tt >= brk).astype(float)
    X = np.column_stack([pd.get_dummies(d.index.month).values.astype(float), tt - 2016, (tt - brk) * post, post])
    return X, y.values, d.index.year.values
def fit(X, y):
    b, *_ = np.linalg.lstsq(X, y, rcond=None); return b
def test(s, t, **kw):
    X, y, yr = frame(s, t, **kw); b = fit(X, y)
    pre, chg = b[12], b[13]
    years = np.unique(yr); boots = []
    for _ in range(2000):
        pick = rng.choice(years, len(years), replace=True)
        idx = np.concatenate([np.where(yr == v)[0] for v in pick])
        # skip resamples that lack either side of the break (lstsq would silently return 0)
        if X[idx, 13].max() == 0 or (X[idx, 13] == 0).all() or X[idx, 14].min() == 1: continue
        boots.append(fit(X[idx], y[idx])[13])
    lo, hi = np.percentile(boots, [2.5, 97.5])
    pct = lambda v: (np.exp(v) - 1) * 100
    return dict(pre_slope_pct=round(pct(pre), 1), post_slope_pct=round(pct(pre + chg), 1),
                change_pct_pts=round(pct(pre + chg) - pct(pre), 1),
                ci_change_log=[round(lo, 3), round(hi, 3)], significant=bool(hi < 0 or lo > 0), n=len(y))
out = {}
for name, (s, t) in SER.items():
    base = test(s, t)
    out[name] = dict(base=base,
                     no_outliers=test(s, t, drop_outliers=True),
                     break_2024=test(s, t, brk=2024.0),
                     placebo_2018=test(s, t, start="2016-01", end="2019-12", brk=2018.0))
    b = out[name]
    print(f"{name:26s} pre {b['base']['pre_slope_pct']:+6.1f}%/yr -> post {b['base']['post_slope_pct']:+6.1f}%/yr "
          f"sig={b['base']['significant']} CI{b['base']['ci_change_log']} | noOut sig={b['no_outliers']['significant']} "
          f"post {b['no_outliers']['post_slope_pct']:+.1f} | brk2024 sig={b['break_2024']['significant']} | "
          f"placebo2018 sig={b['placebo_2018']['significant']} chg {b['placebo_2018']['change_pct_pts']:+.1f}")
anc = pd.read_csv("data/gt_anchor_yearly.csv").set_index("year")
out["_anchor_google_generic_hotel_2019_to_2026"] = {
    "JP ホテル": round(anc.loc[2026, "JP_hotel_generic"] / anc.loc[2019, "JP_hotel_generic"] - 1, 3),
    "TW 飯店": round(anc.loc[2026, "TW_hotel_generic"] / anc.loc[2019, "TW_hotel_generic"] - 1, 3)}
print("anchor", out["_anchor_google_generic_hotel_2019_to_2026"])
json.dump(out, open("data/verify.json", "w"), ensure_ascii=False, indent=1)
