"""Weekly demand alerts for three fictional hotels.

  python src/alerts.py                    # today = 2026-12-20, next 90 nights
  python src/alerts.py --today 2027-01-04

Writes:
  outbox/alerts.json        every night with score, pace and alert (feeds the dashboard)
  outbox/weekly_brief.md    the weekly summary a revenue manager would send
  reports/backtest.md       how well alerts matched the (synthetic) real spikes
"""
import argparse
import json
import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(__file__))
from demand import HERE, HOTELS, load_signals, score_region  # noqa: E402
from synth import build  # noqa: E402

HIGH = 1.5          # signal score that counts as a demand peak
PACE_AHEAD = 0.05   # on-the-books vs last year at the same lead time
PACE_SURGE = 0.15
PACE_BEHIND = -0.10
SPIKE = 0.08        # truth: +8 occupancy points over a normal night

ACTIONS = {
    "raise": ("가격 인상 검토", "Review rate up",
              "수요 신호와 예약 속도가 모두 높음 → BAR 인상·최소 숙박일수 검토, 할인 채널 닫기",
              "Signals and pace both high → raise BAR, consider min stay, close discount channels"),
    "sell": ("세일즈 집중", "Sales push",
             "행사가 있는데 예약이 아직 느림 → 주최측·참가사 대상 단체 블록·기업 요금 제안",
             "Event ahead but bookings lag → pitch group blocks and corporate rates to organisers and exhibitors"),
    "check": ("원인 확인", "Find the cause",
              "공개 신호는 없는데 예약이 빠름 → 단체·숨은 행사 확인 후 가격 조정",
              "No public signal but bookings are fast → find the group or unlisted event, then adjust rate"),
    "soft": ("약세 대응", "Soft demand",
             "수요 약세(공휴일·예약 부진) → 패키지·프로모션, 지역 고객 대상 판매",
             "Soft night (holiday or slow pickup) → packages, promotions, local market"),
}


def classify(n):
    pace = (n["otb"] / n["otb_ly"] - 1) if n["otb_ly"] else 0.0
    n["pace"] = round(pace, 3)
    if n["score"] >= HIGH:
        return "raise" if pace >= PACE_AHEAD else "sell"
    if pace >= PACE_SURGE and 3 <= n["lead"] <= 45:   # far-out pace is too noisy to act on
        return "check"
    if n["score"] <= -1.0 or (pace <= PACE_BEHIND and n["lead"] <= 30):
        return "soft"
    return None


def run(today, horizon=90):
    rows, cal = load_signals()
    end = today + timedelta(days=horizon - 1)
    synth = build(rows, cal, today, horizon)
    result = {}
    for region, nights in synth.items():
        sc = score_region(region, rows, cal, today, end)
        for n in nights:
            s = sc[n["date"]]
            n["score"] = round(s["score"], 2)
            n["why"] = s["why"]
            n["alert"] = classify(n)
        result[region] = nights
    return result


def backtest(result):
    """Precision / recall of alerts against the synthetic truth (spike nights)."""
    lines = ["# Backtest | 백테스트", "",
             "Truth = nights whose hidden (synthetic) demand uplift is ≥ +8 occupancy points.",
             "Compared: signals alone (score ≥ 1.5) vs signals + booking pace (raise / sell / check alerts).", "",
             "| Hotel | Spike nights | Signals only: precision | recall | Signals + pace: precision | recall |",
             "|---|---|---|---|---|---|"]
    tot = {"a": [0, 0, 0], "b": [0, 0, 0]}
    struct = []
    for region, nights in result.items():
        truth = {n["date"] for n in nights if n["truth_uplift"] >= SPIKE}
        pa = {n["date"] for n in nights if n["score"] >= HIGH}
        pb = {n["date"] for n in nights if n["alert"] in ("raise", "sell", "check")}
        row = [HOTELS[region]["name_en"], str(len(truth))]
        for key, pred in (("a", pa), ("b", pb)):
            tp = len(pred & truth)
            prec = tp / len(pred) if pred else 0
            rec = tp / len(truth) if truth else 0
            tot[key][0] += tp
            tot[key][1] += len(pred)
            tot[key][2] += len(truth)
            row += [f"{prec:.0%}", f"{rec:.0%}"]
        lines.append("| " + " | ".join(row) + " |")
        struct.append({"region": region, "spikes": len(truth), "a_p": row[2], "a_r": row[3], "b_p": row[4], "b_r": row[5]})
    agg = []
    for key in ("a", "b"):
        tp, npred, ntruth = tot[key]
        agg += [f"**{tp / npred:.0%}**" if npred else "–", f"**{tp / ntruth:.0%}**" if ntruth else "–"]
    lines.append(f"| **All** | {tot['a'][2]} | " + " | ".join(agg) + " |")
    missed = [(r, n) for r, ns in result.items() for n in ns
              if n["truth_uplift"] >= SPIKE and n["alert"] not in ("raise", "sell", "check")]
    hid = sum(1 for _, n in missed if n["hidden"])
    lines += ["", f"Missed spike nights: {len(missed)}, of which {hid} came from unlisted demand "
              "(group blocks or events no public calendar showed) and the rest mostly from nights too far out for bookings to show it yet.",
              "", "**Caveat:** the truth is synthetic and generated from the same event list, with noise, "
              "dropped events and unlisted demand added on purpose. These numbers show the method works as designed; "
              "they are not a forecast-accuracy claim for a real hotel."]
    tot["rows"] = struct
    tot["all"] = {"spikes": tot["a"][2], "a_p": agg[0].strip("*"), "a_r": agg[1].strip("*"),
                  "b_p": agg[2].strip("*"), "b_r": agg[3].strip("*")}
    return "\n".join(lines) + "\n", tot


def reasons(n):
    """What to show as the reason: drivers in the alert's direction."""
    if n["alert"] == "soft":
        neg = {w for w, s in n["why"] if s < 0}
        return neg or {"예약 부진 (slow pickup)"}
    return {w for w, s in n["why"] if s > 0}


def brief(result, today, weeks=4):
    end = today + timedelta(days=7 * weeks - 1)
    out = [f"# Weekly demand brief | 주간 수요 알림 — {today.isoformat()}", "",
           f"Next {weeks} weeks ({today.isoformat()} – {end.isoformat()}). Fictional hotels, public signals, synthetic booking data.", ""]
    for region, nights in result.items():
        h = HOTELS[region]
        out += [f"## {h['name']} | {h['name_en']}", ""]
        items = [n for n in nights if n["date"] <= end and n["alert"]]
        if not items:
            out += ["- 특이사항 없음 | Nothing to flag", ""]
            continue
        # merge consecutive nights with the same alert
        groups = []
        for n in items:
            if groups and groups[-1]["alert"] == n["alert"] and (n["date"] - groups[-1]["end"]).days == 1:
                g = groups[-1]
                g["end"] = n["date"]
                g["why"] |= reasons(n)
                g["pace"].append(n["pace"])
            else:
                groups.append({"alert": n["alert"], "start": n["date"], "end": n["date"],
                               "why": reasons(n), "pace": [n["pace"]]})
        for g in groups:
            ko, en, act_ko, _ = ACTIONS[g["alert"]]
            span = g["start"].strftime("%m/%d") + ("" if g["end"] == g["start"] else "–" + g["end"].strftime("%m/%d"))
            pace = sum(g["pace"]) / len(g["pace"])
            why = ", ".join(sorted(g["why"]))[:140] or "공개 신호 없음"
            out.append(f"- **{span} · {ko} ({en})** · 예약 속도 {pace:+.0%} vs LY · 근거: {why}\n  → {act_ko}")
        out.append("")
    out += ["---", "All data is public or synthetic. No guest, hotel or company data is used.",
            "모든 데이터는 공공 데이터와 가상 데이터로 만들고 테스트했습니다."]
    return "\n".join(out) + "\n"


def build_page(payload, tot):
    import csv
    src = {}
    for fn in ("signals_venues.csv", "signals_extra.csv"):
        with open(os.path.join(HERE, "data", fn), encoding="utf-8") as f:
            for r in csv.DictReader(f):
                k = (r["region"], r["venue"], r["source"])
                src[k] = src.get(k, 0) + 1
    ko = {"seoul": "서울", "busan_jeju": "부산·제주", "sejong_daejeon_cheongju": "세종·대전·청주"}
    sources = [{"region": r, "region_ko": ko[r], "name": v, "url": u, "n": n} for (r, v, u), n in sorted(src.items())]
    sources.append({"region": "all", "region_ko": "전국", "name": "우주항공청 2027년 월력요항 (공휴일)",
                    "url": "https://www.segye.com/newsView/20260629506183", "n": 4})
    bt = {"rows": tot["rows"], "all": tot["all"]}
    with open(os.path.join(HERE, "web", "template.html"), encoding="utf-8") as f:
        html = f.read()
    html = (html.replace("__DATA__", json.dumps(payload, ensure_ascii=False))
                .replace("__BACKTEST__", json.dumps(bt, ensure_ascii=False))
                .replace("__SOURCES__", json.dumps(sources, ensure_ascii=False)))
    with open(os.path.join(HERE, "web", "index.html"), "w", encoding="utf-8") as f:
        f.write(html)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--today", default="2026-12-20")
    ap.add_argument("--horizon", type=int, default=90)
    a = ap.parse_args()
    today = date.fromisoformat(a.today)
    result = run(today, a.horizon)

    os.makedirs(os.path.join(HERE, "outbox"), exist_ok=True)
    os.makedirs(os.path.join(HERE, "reports"), exist_ok=True)
    payload = {"today": today.isoformat(), "hotels": {}}
    for region, nights in result.items():
        h = HOTELS[region]
        payload["hotels"][region] = {
            "name": h["name"], "name_en": h["name_en"], "kind": h["kind"], "rooms": h["rooms"],
            "nights": [{"date": n["date"].isoformat(), "score": n["score"], "otb": n["otb"], "otb_ly": n["otb_ly"],
                        "occ_ly": n["occ_ly"], "pace": n["pace"], "alert": n["alert"],
                        "why": [[w, s] for w, s in n["why"]]} for n in nights]}
    with open(os.path.join(HERE, "outbox", "alerts.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    with open(os.path.join(HERE, "outbox", "weekly_brief.md"), "w", encoding="utf-8") as f:
        f.write(brief(result, today))
    bt, tot = backtest(result)
    with open(os.path.join(HERE, "reports", "backtest.md"), "w", encoding="utf-8") as f:
        f.write(bt)

    for region, nights in result.items():
        c = {k: sum(1 for n in nights if n["alert"] == k) for k in ACTIONS}
        print(f"{HOTELS[region]['name_en']:<52} raise {c['raise']:>2}  sell {c['sell']:>2}  check {c['check']:>2}  soft {c['soft']:>2}")
    build_page(payload, tot)
    for key, label in (("a", "signals only"), ("b", "signals + pace")):
        tp, npred, ntruth = tot[key]
        print(f"Backtest {label:<15} precision {tp / max(npred, 1):.0%}  recall {tp / max(ntruth, 1):.0%}")
    print("Wrote outbox/alerts.json, outbox/weekly_brief.md, reports/backtest.md")


if __name__ == "__main__":
    main()
