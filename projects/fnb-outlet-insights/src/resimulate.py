"""Re-run generate + analyse on 30 fresh random datasets: one dataset can be lucky or unlucky,
so verdict accuracy, bias and CI coverage are reported across seeds."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]
N = int(sys.argv[1]) if len(sys.argv) > 1 else 30
rows, issue = [], []
for seed in range(1, N + 1):
    d = Path(tempfile.mkdtemp())
    env = {**os.environ, "FNB_SEED": str(seed), "FNB_DATA": str(d), "FNB_QUIET": "1"}
    subprocess.run([sys.executable, ROOT / "src" / "generate.py"], env=env, check=True, capture_output=True)
    subprocess.run([sys.executable, ROOT / "src" / "analyse.py"], env=env, check=True, capture_output=True)
    out = json.loads((d / "analysis.json").read_text())
    for a in out["actions"]:
        rows.append((a["id"], a["true_revenue"], a["est_revenue"], a["ci"][0] <= a["true_revenue"] <= a["ci"][1], a["model_ok"], a["naive_ok"]))
    issue.append((out["issue_check"]["found"], len(out["false_signals"])))
ids = sorted({r[0] for r in rows})
res = {"datasets": N, "per_action": {}}
for i in ids:
    r = [x for x in rows if x[0] == i]
    res["per_action"][i] = dict(true=r[0][1], mean_est=round(float(np.mean([x[2] for x in r])), 3),
                                ci_coverage=round(float(np.mean([x[3] for x in r])), 2),
                                model_correct=round(float(np.mean([x[4] for x in r])), 2), naive_correct=round(float(np.mean([x[5] for x in r])), 2))
res["model_correct"] = round(float(np.mean([x[4] for x in rows])), 3)
res["naive_correct"] = round(float(np.mean([x[5] for x in rows])), 3)
res["ci_coverage"] = round(float(np.mean([x[3] for x in rows])), 3)
res["issue_found"] = round(float(np.mean([x[0] for x in issue])), 2)
res["false_signals_per_dataset"] = round(float(np.mean([x[1] for x in issue])), 2)
(ROOT / "outbox" / "resimulation.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
print(json.dumps(res, ensure_ascii=False, indent=1))
