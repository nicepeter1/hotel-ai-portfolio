"""Check 2 (avoids the 2023 recovery-bounce problem): extrapolate each series' 2016-2019 trend
(with seasonality) to 2025-01..2026-11 and compare with what actually happened.
gap = actual / expected - 1. Uncertainty: block bootstrap over pre-period years (refit trend)."""
import json, numpy as np, pandas as pd
exec(open("src/verify.py").read().split("def frame")[0])   # reuse loaders + SER
rng = np.random.default_rng(11)
def design(idx):
    tt = idx.year + (idx.month - 1) / 12 - 2016
    return np.column_stack([pd.get_dummies(idx.month).reindex(columns=range(1, 13), fill_value=0).values.astype(float), tt])
res = {}
for name, (s, t) in SER.items():
    d = pd.DataFrame({"s": s, "t": t}); d = d[(d.s > 0) & (d.t > 0)]
    y = np.log(d.s / d.t)
    pre = d.loc["2016-01":"2019-12"]; recent = d.loc["2025-01":"2026-11"]
    Xp, yp = design(pre.index), y.loc[pre.index].values
    Xr, yr_ = design(recent.index), y.loc[recent.index].values
    def gap(Xp, yp):
        b, *_ = np.linalg.lstsq(Xp, yp, rcond=None)
        return float(np.exp(np.mean(yr_ - Xr @ b)) - 1)
    g = gap(Xp, yp)
    yrs = pre.index.year.values; boots = []
    for _ in range(2000):
        pick = rng.choice(np.unique(yrs), 4, replace=True)
        idx = np.concatenate([np.where(yrs == v)[0] for v in pick])
        if len(np.unique(yrs[idx])) < 2: continue
        boots.append(gap(Xp[idx], yp[idx]))
    lo, hi = np.percentile(boots, [2.5, 97.5])
    res[name] = dict(gap_pct=round(g * 100, 1), ci_pct=[round(lo * 100, 1), round(hi * 100, 1)], significant=bool(hi < 0 or lo > 0))
    print(f"{name:26s} actual vs pre-trend expected (2025-26): {g*100:+6.1f}%  95% CI [{lo*100:+.1f}, {hi*100:+.1f}]  sig={hi<0 or lo>0}")
json.dump(res, open("data/verify_gap.json", "w"), ensure_ascii=False, indent=1)
