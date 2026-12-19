"""Sales 3-month target & action tracker — one run.

  python src/run.py                    # today = 2026-12-21 (Monday)
  python src/run.py --today 2027-01-04

Writes:
  outbox/sales.json          everything the dashboard shows
  outbox/weekly_brief.md     Monday brief for the sales team
  outbox/tracker_*.csv       team tracker tabs (actions, accounts, targets, log)
  reports/backtest.md        does ranking by expected value find the business?
  web/hotel.html             single-hotel view (synthetic); web/index.html is the regional market view (src/market.py)
"""
import argparse
import csv
import json
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(__file__))
from model import HOTEL, SEGMENTS, TEAM, accounts, history, months_ahead, on_the_books, targets  # noqa: E402
from engine import ACTION_TYPES, HERE, backtest, leads, learn, next_action, past_log, plan  # noqa: E402

SEG_OWNER = {"rooms_business": "S1", "rooms_group": "S2", "rooms_leisure": "S4", "catering": "S3", "fnb": "S3"}
SEG_TARGETS = {"rooms_business": "기업 거래처 상위 10곳", "rooms_group": "정부·연구기관·학회",
               "rooms_leisure": "여행사·OTA 프로모션", "catering": "기업 행사·웨딩·대행사", "fnb": "지역 고객·투숙객"}


def fmt_val(seg, v):
    if SEGMENTS[seg]["unit"] == "RN":
        return f"{v:,.0f}실박", f"{v:,.0f} room nights"
    return f"{v / 1e6:,.0f}백만원", f"KRW {v / 1e6:,.0f}m"


def gaps_for(hist, today):
    otb, ly_same = on_the_books(hist, today)
    tgt = targets(hist, today)
    rows = []
    for (y, m) in months_ahead(today):
        for seg in SEGMENTS:
            ly_final = hist[(y - 1, m, seg)]
            fc = otb[(y, m, seg)] + (ly_final - ly_same[(y, m, seg)])   # on the books + last year's pickup
            gap = tgt[(y, m, seg)] - fc
            pace = otb[(y, m, seg)] / ly_same[(y, m, seg)] - 1
            unit_val = SEGMENTS[seg]["adr"] or 1
            g_ko, g_en = fmt_val(seg, max(gap, 0))
            rows.append({"month": f"{y}-{m:02d}", "month_start": date(y, m, 1), "segment": seg,
                         "label": SEGMENTS[seg]["ko"], "label_en": SEGMENTS[seg]["en"],
                         "ly": ly_final, "target": tgt[(y, m, seg)], "otb": otb[(y, m, seg)], "forecast": round(fc),
                         "gap": round(gap), "pace": round(pace, 3), "gap_text": g_ko, "gap_text_en": g_en,
                         "gap_value": round(max(gap, 0) * unit_val), "owner": SEG_OWNER[seg], "targets": SEG_TARGETS[seg]})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--today", default="2026-12-21")
    a = ap.parse_args()
    today = date.fromisoformat(a.today)

    hist = history()
    gaps = gaps_for(hist, today)
    accts = accounts(today)
    log = past_log(today)
    p_now = learn(log, today)
    acts = plan(leads(today), accts, [g for g in gaps if g["gap"] > 0], today, p_now)
    for x in log:
        x["next"], x["next_ko"], x["next_en"] = next_action(x, today)
    bt = backtest(log, today)

    out = os.path.join(HERE, "outbox")
    os.makedirs(out, exist_ok=True)
    os.makedirs(os.path.join(HERE, "reports"), exist_ok=True)
    team = {t["id"]: t for t in TEAM}

    # ---- team tracker tabs (CSV, also loaded into the shared Sheet)
    with open(os.path.join(out, "tracker_actions.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ID", "기한", "담당", "액션", "대상", "내용", "근거", "예상 가치(백만원)", "성사 확률", "기대값(백만원)", "상태", "결과 메모"])
        for x in acts:
            w.writerow([x["id"], x["due"].isoformat(), team[x["owner"]]["ko"], ACTION_TYPES[x["type"]]["ko"], x["who"], x["what"],
                        x["why"], round(x["value"] / 1e6, 1), f"{x['p']:.0%}", round(x["ev"] / 1e6, 1),
                        "지연" if x["overdue"] else "예정", ""])
    with open(os.path.join(out, "tracker_targets.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["월", "세그먼트", "전년 실적", "목표", "현재 예약", "예상(예약+전년 픽업)", "목표 대비 부족", "예약 속도(전년 대비)", "담당"])
        for g in gaps:
            w.writerow([g["month"], g["label"], g["ly"], g["target"], g["otb"], g["forecast"], max(g["gap"], 0), f"{g['pace']:+.0%}", team[g["owner"]]["ko"]])
    with open(os.path.join(out, "tracker_accounts.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ID", "거래처", "유형", "주 세그먼트", "전년 객실(실박)", "마지막 예약", "휴면"])
        for x in accts:
            w.writerow([x["id"], x["name"], x["kind"], SEGMENTS[x["segment"]]["ko"], x["rn_ly"], x["last_booking"], "예" if x["dormant"] else ""])
    with open(os.path.join(out, "tracker_log.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["ID", "시작", "마지막 연락", "담당", "액션", "후속 연락 횟수", "단계", "실패 사유", "가치(백만원)", "다음 액션"])
        stage_ko = {"lead": "리드", "proposal": "제안", "booked": "예약", "lost": "실패"}
        reason_ko = {"price": "가격", "date": "날짜", "size": "규모", "": ""}
        for x in sorted(log, key=lambda x: x["started"]):
            w.writerow([x["id"], x["started"].isoformat(), x["last_touch"].isoformat(), team[x["owner"]]["ko"], ACTION_TYPES[x["type"]]["ko"],
                        x["followups"], stage_ko[x["stage"]], reason_ko[x["lost_reason"]], round(x["value"] / 1e6, 1), x["next_ko"]])

    # ---- backtest report
    rep = ["# Backtest | 백테스트", "",
           "Question: if the team works the top 30% of actions first, ranked by expected value (chance to book × value), "
           "how much of the business that actually booked does it reach, compared with simple orders?", "",
           f"Learned booking rates from actions started more than 90 days ago; tested on the {bt['n']} newer actions that closed (booked or lost).", "",
           "| Order | Share of booked value reached by the top 30% |", "|---|---|",
           f"| Expected value (this tool) | **{bt['ev']:.0%}** |", f"| Largest deal first | {bt['value']:.0%} |",
           f"| Oldest first | {bt['date']:.0%} |", "",
           "Learned booking rate by action type:", "", "| Action | Rate |", "|---|---|"]
    rep += [f"| {ACTION_TYPES[k]['en']} | {v:.0%} |" for k, v in bt["p"].items()]
    rep += ["", "**Caveat:** the outcome log is synthetic. The numbers show the ranking works as designed; they are not results from a real sales team."]
    with open(os.path.join(HERE, "reports", "backtest.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(rep) + "\n")

    # ---- weekly brief
    soon = [x for x in acts if (x["due"] - today).days <= 7]
    nxt = [x for x in log if x["next"] in ("follow_up", "change_offer", "upsell")]
    br = [f"# 세일즈 주간 브리프 | Weekly sales brief — {today.isoformat()}", "",
          f"{HOTEL['name']} · 향후 3개월 ({', '.join(m for m in sorted({g['month'] for g in gaps}))}). 가상 호텔·가상 실적, 공공 데이터 신호.", "",
          "## 1. 목표 대비 부족한 곳 | Target gaps", ""]
    for g in sorted([g for g in gaps if g["gap"] > 0], key=lambda g: -g["gap_value"])[:6]:
        br.append(f"- **{g['month']} {g['label']}**: 목표까지 {g['gap_text']} · 예약 속도 {g['pace']:+.0%} → {team[g['owner']]['ko']}: {g['targets']}")
    br += ["", "## 2. 이번 주 할 일 (기대값 순) | This week's actions", ""]
    for t in TEAM:
        mine = [x for x in soon if x["owner"] == t["id"]][:5]
        if not mine:
            continue
        br.append(f"**{t['ko']}**")
        for x in mine:
            br.append(f"- {'⚠ 지연 ' if x['overdue'] else ''}{ACTION_TYPES[x['type']]['ko']} · {x['who']} — {x['what']} · {x['why']} · 기대값 {x['ev'] / 1e6:,.1f}백만원")
        br.append("")
    br += ["## 3. 진행 중인 건의 다음 액션 | Next steps on open work", ""]
    for x in sorted(nxt, key=lambda x: -x["value"])[:8]:
        br.append(f"- {x['id']} · {team[x['owner']]['ko']} · {ACTION_TYPES[x['type']]['ko']} → {x['next_ko']}")
    br += ["", "---", "All data is public or synthetic. No guest, hotel or company data is used.",
           "모든 데이터는 공공 데이터와 가상 데이터로 만들고 테스트했습니다."]
    with open(os.path.join(out, "weekly_brief.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(br) + "\n")

    # ---- dashboard payload
    stage_count = {s: sum(1 for x in log if x["stage"] == s) for s in ("lead", "proposal", "booked", "lost")}
    payload = {
        "today": today.isoformat(), "hotel": HOTEL,
        "team": TEAM, "segments": SEGMENTS, "types": ACTION_TYPES,
        "gaps": [{k: (v.isoformat() if isinstance(v, date) else v) for k, v in g.items()} for g in gaps],
        "actions": [{"id": x["id"], "type": x["type"], "owner": x["owner"], "due": x["due"].isoformat(), "date": x["date"].isoformat(),
                     "overdue": x["overdue"], "who": x["who"], "what": x["what"], "why": x["why"], "why_en": x["why_en"],
                     "value": x["value"], "p": round(x["p"], 3), "ev": x["ev"], "source": x["source"],
                     "segment": x.get("segment")} for x in acts],
        "funnel": stage_count,
        "log": [{"id": x["id"], "type": x["type"], "owner": x["owner"], "stage": x["stage"], "value": x["value"],
                 "next": x["next"], "next_ko": x["next_ko"], "next_en": x["next_en"], "last": x["last_touch"].isoformat()} for x in log],
        "won_by_type": {k: round(v, 3) for k, v in p_now.items()},
        "backtest": {k: (round(v, 3) if isinstance(v, float) else v) for k, v in bt.items() if k != "p"},
        "accounts": accts,
    }
    with open(os.path.join(out, "sales.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    tpl = os.path.join(HERE, "web", "template.html")
    if os.path.exists(tpl):
        with open(tpl, encoding="utf-8") as f:
            html = f.read().replace("__DATA__", json.dumps(payload, ensure_ascii=False))
        with open(os.path.join(HERE, "web", "hotel.html"), "w", encoding="utf-8") as f:
            f.write(html)

    print(f"Leads → actions: {len(acts)} ({sum(x['overdue'] for x in acts)} overdue), due this week: {len(soon)}")
    print(f"Target gaps: {sum(1 for g in gaps if g['gap'] > 0)} of {len(gaps)} month×segment cells")
    print(f"Backtest: top 30% by expected value reached {bt['ev']:.0%} of booked value "
          f"(largest-first {bt['value']:.0%}, oldest-first {bt['date']:.0%}); n={bt['n']}")
    print("Wrote outbox/, reports/backtest.md")


if __name__ == "__main__":
    main()
