"""Signal -> lead -> action plan -> outcome log -> next action.

Public signals become leads; each lead becomes an action with an owner,
a date (based on how far ahead that kind of business is decided) and an
expected value. Past actions and their outcomes are synthetic; they are used
to learn which actions pay off and to suggest the next step for each one.
"""
import csv
import os
import random
from datetime import date, timedelta

from model import TEAM, SEED

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(HERE, "data")
REGION = ("대전", "세종", "충북", "충남")

ACTION_TYPES = {
    "conf_pitch": {"ko": "학회 유치 제안", "en": "Pitch to host a conference", "owner": "S2", "lead_days": 90, "seg": "rooms_group"},
    "event_block": {"ko": "행사 참가사 숙박 블록", "en": "Room block for event attendees", "owner": "S2", "lead_days": 30, "seg": "rooms_group"},
    "tender_pitch": {"ko": "공공 입찰 행사 숙박·연회 제안", "en": "Rooms & catering for a public tender event", "owner": "S1", "lead_days": 0, "seg": "catering"},
    "route_package": {"ko": "신규 항공 노선 연계 패키지", "en": "Package for a new flight route", "owner": "S4", "lead_days": 21, "seg": "rooms_leisure"},
    "reactivate": {"ko": "휴면 거래처 재활성화", "en": "Re-activate a dormant account", "owner": None, "lead_days": 0, "seg": None},
    "gap_fill": {"ko": "목표 미달 세그먼트 집중 영업", "en": "Close a target gap", "owner": None, "lead_days": 0, "seg": None},
}
OWNER_BY_KIND = {"corporate": "S1", "government": "S1", "association": "S2", "organiser": "S2",
                 "catering": "S3", "travel": "S4"}
ADR = {"rooms_group": 128000, "rooms_business": 145000, "rooms_leisure": 162000}


def _read(fn):
    with open(os.path.join(DATA, fn), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def conf_size(row):
    t = row["type"] + row["event"]
    if "국제" in t or "International" in t:
        return 120
    if "학술대회" in t:
        return 60
    if "심포지엄" in t:
        return 25
    return 18


def leads(today, horizon_days=200):
    """All signals within the horizon, turned into leads."""
    end = today + timedelta(days=horizon_days)
    out = []
    for r in _read("conferences_2027.csv"):
        d = date.fromisoformat(r["start"])
        if not (today <= d <= end):
            continue
        undecided = r["venue_status"].startswith("미정") or r["region"] == "미정"
        regional = r["region"] in REGION
        if not (undecided or regional):
            continue
        rn = conf_size(r) * max(1, (date.fromisoformat(r["end"]) - d).days)
        out.append({"type": "conf_pitch", "date": d, "who": r["society"], "what": r["event"],
                    "why": ("장소 미정 → 유치 기회" if undecided else f"{r['region']} 개최 확정 → 숙박 수요"),
                    "why_en": ("Venue not decided → chance to host" if undecided else f"Confirmed in {r['region']} → room demand"),
                    "value": rn * ADR["rooms_group"], "source": r["source"]})
    venues = os.path.join(HERE, "..", "demand-alerts", "data", "signals_venues.csv")
    with open(venues, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["region"] != "sejong_daejeon_cheongju" or r["type"] not in ("Exhibition", "Meeting"):
                continue
            d = date.fromisoformat(r["start"])
            days = (date.fromisoformat(r["end"]) - d).days + 1
            if not (today <= d <= end) or days < 2:
                continue
            out.append({"type": "event_block", "date": d, "who": r["name"] + " 주최측", "what": r["name"],
                        "why": f"DCC {days}일 행사 → 참가사·출장자 숙박", "why_en": f"{days}-day event at DCC → exhibitor and visitor stays",
                        "value": 15 * days * ADR["rooms_group"], "source": r["source"]})
    for r in _read("signals_market.csv"):
        d = date.fromisoformat(r["date"])
        if r["kind"] == "flight" and d >= today - timedelta(days=60):
            out.append({"type": "route_package", "date": max(d, today), "who": "인바운드·아웃바운드 여행사", "what": r["title"],
                        "why": "신규·증편 노선 → 여행사 연계 숙박 패키지", "why_en": "New or added route → package with travel agents",
                        "value": 60 * ADR["rooms_leisure"], "source": r["source"]})
        if r["kind"] == "event" and d <= today + timedelta(days=260):
            out.append({"type": "event_block", "date": d, "who": r["title"].split(" (")[0] + " 조직위·참가단", "what": r["title"],
                        "why": "대형 국제 행사 → 조기 블록 확보", "why_en": "Large international event → secure a block early",
                        "value": 400 * ADR["rooms_group"], "source": r["source"]})
    real = os.path.exists(os.path.join(DATA, "g2b_notices.csv"))
    for r in _read("g2b_notices.csv" if real else "g2b_sample.csv"):
        if real:
            r = {"deadline": r["deadline"] or r["posted"], "org": r["demand_org"] or r["org"], "title": r["title"],
                 "region": "충청권", "budget_krw": r["budget_krw"] or 0, "link": r["link"]}
        d = date.fromisoformat(r["deadline"])
        if d >= today - timedelta(days=3):
            out.append({"type": "tender_pitch", "date": d, "who": f"{r['org']} · 행사 대행사", "what": r["title"],
                        "why": f"나라장터 {r['region']} 공고 (예산 {int(float(r['budget_krw'] or 0)) // 1_000_000}백만원)",
                        "why_en": f"Public tender in {r['region']} (budget KRW {int(float(r['budget_krw'] or 0)) // 1_000_000}m)",
                        "value": int(float(r["budget_krw"] or 0) * 0.25),
                        "source": r.get("link") or "나라장터 형식 예시 (가상) — API 키 연결 시 실제 공고로 대체"})
    return out


def plan(leads_, accounts, gaps, today, p_by_type):
    """Turn leads, dormant accounts and target gaps into dated, owned actions,
    ranked by expected value = chance it books × value."""
    acts = []
    for l in leads_:
        t = ACTION_TYPES[l["type"]]
        due = l["date"] - timedelta(days=t["lead_days"])
        acts.append({**l, "owner": t["owner"], "due": max(due, today), "overdue": due < today,
                     "segment": t["seg"]})
    for a in accounts:
        if a["dormant"]:
            acts.append({"type": "reactivate", "date": today, "who": a["name"], "what": "거래 재개 미팅",
                         "why": f"마지막 예약 {a['last_booking']} (6개월 이상 없음)", "why_en": f"Last booking {a['last_booking']} (6+ months ago)",
                         "value": max(a["rn_ly"], 40) * 140000, "owner": OWNER_BY_KIND[a["kind"]],
                         "due": today, "overdue": False, "segment": a["segment"], "source": "가상 거래처"})
    for g in gaps:
        if g["gap"] <= 0:
            continue
        acts.append({"type": "gap_fill", "date": g["month_start"], "who": g["targets"], "what": f"{g['label']} {g['month']} 목표 미달",
                     "why": f"현재 예약이 전년 같은 시점보다 {g['pace']:+.0%}, 목표까지 {g['gap_text']} 부족",
                     "why_en": f"Pace {g['pace']:+.0%} vs last year; {g['gap_text_en']} short of target",
                     "value": g["gap_value"], "owner": g["owner"], "due": today, "overdue": False,
                     "segment": g["segment"], "source": "가상 예약 데이터"})
    for a in acts:
        a["p"] = p_by_type.get(a["type"], 0.2)
        a["ev"] = round(a["p"] * a["value"])
    acts.sort(key=lambda a: (a["due"] > today + timedelta(days=14), -a["ev"]))
    for i, a in enumerate(acts, 1):
        a["id"] = f"ACT-{i:03d}"
    return acts


# ---------- outcome log (synthetic) and learning ----------

TRUE_P = {"conf_pitch": 0.16, "event_block": 0.34, "tender_pitch": 0.24, "route_package": 0.30,
          "reactivate": 0.22, "gap_fill": 0.28}
LOST_REASONS = ["price", "date", "size", "no_response"]


def past_log(today, n=360):
    """Synthetic log of actions from the last ~8 months with outcomes."""
    rng = random.Random(SEED + 5)
    log = []
    for i in range(n):
        typ = rng.choice(list(TRUE_P))
        start = today - timedelta(days=rng.randint(8, 240))
        value = int(rng.lognormvariate(16.3, 0.7))
        followups = rng.choice([0, 0, 1, 1, 2, 3])
        p = TRUE_P[typ] * (1 + 0.25 * min(followups, 2)) * (1.3 if value < 8_000_000 else 0.9)
        r = rng.random()
        if r < p:
            stage, reason = "booked", ""
        elif r < p + 0.25:
            stage, reason = "lost", rng.choice(LOST_REASONS[:3])
        elif r < p + 0.45:
            stage, reason = "proposal", ""
        else:
            stage, reason = "lead", ""
        last_touch = start + timedelta(days=rng.randint(0, max(1, (today - start).days - 1)))
        log.append({"id": f"LOG-{i + 1:03d}", "type": typ, "owner": ACTION_TYPES[typ]["owner"] or rng.choice(["S1", "S3"]),
                    "started": start, "last_touch": last_touch, "followups": followups, "stage": stage,
                    "lost_reason": reason, "value": value, "booked_value": value if stage == "booked" else 0})
    return log


def learn(log, until):
    """Booking rate by action type, from actions started before `until`."""
    out = {}
    for typ in TRUE_P:
        done = [x for x in log if x["type"] == typ and x["started"] < until and x["stage"] in ("booked", "lost")]
        won = sum(1 for x in done if x["stage"] == "booked")
        out[typ] = (won + 1) / (len(done) + 4)        # smoothed toward 25%
    return out


def next_action(x, today):
    """Rule for the next step on a logged action."""
    idle = (today - x["last_touch"]).days
    if x["stage"] == "booked":
        if idle > 30:
            return "wait", "예약 완료 → 행사 후 만족도 확인", "Booked → check satisfaction after the stay"
        return "upsell", "연회·식음 추가 제안 + 다른 부서 소개 요청", "Offer catering/F&B add-ons and ask for a referral"
    if x["stage"] == "lost":
        if x["lost_reason"] == "price":
            return "change_offer", "가격 대신 가치로 재제안 (조식·주차·회의실 포함 패키지)", "Re-offer on value, not price (breakfast, parking, meeting room)"
        if x["lost_reason"] == "date":
            return "change_offer", "대체 날짜·비수기 요금으로 재제안", "Offer alternative dates or an off-peak rate"
        return "drop", "규모 불일치 → 리드 정리, 소규모 행사 때 재연락", "Size mismatch → close the lead; revisit for smaller events"
    if (x["followups"] >= 3 and idle >= 7) or idle > 60:
        return "drop", "장기 무응답 → 90일 보류 후 재연락", "No reply for too long → park for 90 days"
    if idle >= 7:
        return "follow_up", f"{idle}일째 무응답 → 후속 연락", f"No reply for {idle} days → follow up"
    return "wait", "진행 중 → 다음 주 확인", "In progress → check next week"


def backtest(log, today):
    """Learn on older actions, rank newer ones by expected value, and compare
    how much booked value the top 30% captured vs the 30% started first."""
    cut = today - timedelta(days=90)
    p = learn(log, cut)
    test = [x for x in log if x["started"] >= cut and x["stage"] in ("booked", "lost")]
    if not test:
        return None
    k = max(1, round(len(test) * 0.3))
    total = sum(x["booked_value"] for x in test)
    by_ev = sorted(test, key=lambda x: -p[x["type"]] * x["value"])[:k]
    by_date = sorted(test, key=lambda x: x["started"])[:k]
    by_value = sorted(test, key=lambda x: -x["value"])[:k]
    share = lambda xs: sum(x["booked_value"] for x in xs) / total if total else 0
    return {"n": len(test), "k": k, "ev": share(by_ev), "date": share(by_date), "value": share(by_value), "p": p}
