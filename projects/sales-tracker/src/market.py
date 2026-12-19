"""Regional market view for hotel sales in Sejong · Daejeon · Cheongju.

No hotel data. Every row comes from a public signal; each signal becomes an
opportunity with an action window: when to start, the last good moment, who to
contact and what to offer. Lead times are working assumptions listed in RULES.
"""
import csv
import json
import os
from datetime import date, timedelta

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(HERE, "data")
VENUES = os.path.join(HERE, "..", "demand-alerts", "data")
TODAY = date(2026, 12, 19)
REGION = ["대전", "세종", "충남", "충북", "청주", "천안", "오송"]

# theme: (start days before, last days before, who, action ko, action en)
RULES = {
    "intl":   (150, 45, "조직위·PCO", "공식·추천 숙소 블록과 연회 제안", "Offer an official room block and banquet"),
    "conf_open": (180, 90, "학회 사무국", "개최지 유치 제안 (회의실·숙박·연회 패키지)", "Pitch to host (meeting, rooms, banquet)"),
    "conf_here": (120, 30, "학회 사무국·PCO", "참가자 숙박 블록 제안", "Offer a delegate room block"),
    "venue":  (45, 7, "주최사·참가사", "참가사·출장자 숙박 블록 제안", "Offer rooms to organisers and exhibitors"),
    "flight": (60, -30, "인바운드·아웃바운드 여행사", "노선 연계 숙박·관광 패키지", "Package rooms and tours with the route"),
    "mega":   (365, 120, "조직위·참가국 선수단·후원사", "선수단·관계자·후원사 숙박 블록", "Block rooms for teams, officials, sponsors"),
    "season": (45, 7, "가족·귀성객·지역 고객", "연휴·방학 숙박·식음 패키지", "Holiday and school-break packages"),
    "tender": (0, 0, "발주기관·행사 대행사", "입찰 참여 또는 낙찰 대행사에 숙박·연회 제안", "Bid, or offer rooms and catering to the winning agency"),
}
THEMES = {
    "intl": ("국제회의 (대전 유치 확정)", "International congresses won by Daejeon"),
    "conf_open": ("학회 — 장소 미정", "Conferences with no venue yet"),
    "conf_here": ("학회 — 충청권 개최", "Conferences held in the region"),
    "venue": ("컨벤션센터 행사 (DCC)", "Convention centre events (DCC)"),
    "flight": ("청주공항 노선", "Cheongju airport routes"),
    "mega": ("대형 국제 스포츠", "Major international sport"),
    "season": ("연휴·방학", "Holidays and school breaks"),
    "tender": ("공공 입찰 (나라장터)", "Public tenders (KONEPS)"),
}
TRENDS = {
    "intl": ("대전이 국제회의를 연달아 유치하고 있습니다. 2027년 5~6월 대전컨벤션센터에 국제회의 3건이 몰립니다.",
             "Daejeon keeps winning international congresses: three land at DCC in May–June 2027."),
    "conf_open": ("2027 의학 학회 112건 중 장소가 정해지지 않은 행사가 있습니다. 서울 밖 개최지로 제안할 여지가 있습니다.",
                  "Some 2027 medical-society meetings have no venue yet — room to pitch a venue outside Seoul."),
    "conf_here": ("충청권에서 열기로 한 학회는 숙박 블록 수요가 확실한 기회입니다.", "Meetings already set in the region bring certain room demand."),
    "venue": ("DCC 일정은 겨울에도 전시·총회·교육이 이어집니다. 2일 이상 행사가 숙박으로 이어집니다.",
              "DCC stays busy through winter; events of two days or more turn into overnight stays."),
    "flight": ("청주공항 국제선이 늘고 있습니다. 신규 노선은 여행사 패키지 수요로 이어집니다.",
               "Cheongju airport is adding international routes — new routes create tour-package demand."),
    "mega": ("2027 충청 세계대학경기대회는 지역 전체 숙박 수요가 가장 큰 행사입니다.", "The 2027 FISU Games are the largest room-demand event for the region."),
    "season": ("설 연휴와 겨울방학은 비즈니스 수요가 빠지고 가족 수요가 늘어나는 시기입니다.",
               "Lunar New Year and school breaks swap business demand for family demand."),
    "tender": ("공공기관의 행사·워크숍·연수·수학여행 숙박은 나라장터 공고로 미리 보입니다.",
               "Public bodies' events, workshops, training and school trips show up early as tenders."),
}


def rows(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def d(s):
    return date.fromisoformat(s)


def opportunities():
    out = []
    for r in rows(os.path.join(DATA, "signals_intl_mice.csv")):
        out.append(dict(theme="intl", name=r["name"], start=d(r["start"]), end=d(r["end"]), where=r["venue"],
                        scale=3, note=r["detail"], source=r["source"]))
    for r in rows(os.path.join(DATA, "conferences_2027.csv")):
        if r["venue_status"] == "미정" or r["region"] == "미정":
            th, sc = "conf_open", 2 if r["type"] == "학술대회" else 1
        elif any(w in r["region"] for w in REGION):
            th, sc = "conf_here", 2
        else:
            continue
        days = (d(r["end"]) - d(r["start"])).days + 1
        out.append(dict(theme=th, name=f"{r['society']} · {r['event']}", start=d(r["start"]), end=d(r["end"]),
                        where=r["venue"], scale=sc, note=f"{r['type']} · {days}일", source=r["source"]))
    for r in rows(os.path.join(VENUES, "signals_venues.csv")):
        if r["venue"] != "DCC" or r["type"] == "Concert":
            continue
        days = (d(r["end"]) - d(r["start"])).days + 1
        if days < 2:
            continue
        out.append(dict(theme="venue", name=r["name"], start=d(r["start"]), end=d(r["end"]), where="대전컨벤션센터",
                        scale=2 if days >= 3 else 1, note=f"{'전시' if r['type'] == 'Exhibition' else '회의'} · {days}일", source=r["source"]))
    for r in rows(os.path.join(DATA, "signals_market.csv")):
        if r["kind"] == "flight":
            end = date(2027, 3, 27) if "동계" in r["title"] else d(r["date"])
            out.append(dict(theme="flight", name=r["title"], start=d(r["date"]), end=end, where="청주국제공항",
                            scale=2, note=r["detail"], source=r["source"]))
        elif "세계대학" in r["title"]:
            out.append(dict(theme="mega", name=r["title"], start=d(r["date"]), end=d(r["date"]) + timedelta(days=11),
                            where="충청권 4개 시·도", scale=3, note=r["detail"], source=r["source"]))
    for r in rows(os.path.join(VENUES, "signals_calendar.csv")):
        if d(r["end"]) < TODAY or r["name"] in ("신정", "성탄절", "삼일절"):
            continue
        out.append(dict(theme="season", name=r["name"], start=d(r["start"]), end=d(r["end"]), where="전국",
                        scale=2, note="", source=r["source"]))
    real = os.path.exists(os.path.join(DATA, "g2b_notices.csv"))
    for r in rows(os.path.join(DATA, "g2b_notices.csv" if real else "g2b_sample.csv")):
        dl = d(r.get("deadline") or r.get("posted"))
        out.append(dict(theme="tender", name=r["title"], start=dl, end=dl, where=r.get("demand_org") or r.get("org", ""),
                        scale=2, note=("" if real else "형식 예시 (가상)"), source=r.get("link") or "나라장터 형식 예시 (가상)",
                        example=not real))
    # action window
    keep = []
    for o in out:
        a, b, who, ko, en = RULES[o["theme"]]
        if o["theme"] == "tender":
            o["act_from"], o["act_by"] = TODAY, o["start"]
        else:
            o["act_from"], o["act_by"] = o["start"] - timedelta(days=a), o["start"] - timedelta(days=b)
        if o["end"] < TODAY:
            continue
        o["status"] = ("open" if o["act_from"] <= TODAY <= o["act_by"] else
                       "late" if o["act_by"] < TODAY else "soon" if o["act_from"] <= TODAY + timedelta(days=30) else "later")
        o.update(who=who, action=ko, action_en=en)
        keep.append(o)
    keep.sort(key=lambda o: ({"late": 0, "open": 1, "soon": 2, "later": 3}[o["status"]], o["act_by"], -o["scale"]))
    return keep


def payload():
    ops = opportunities()
    ser = lambda o: {k: (v.isoformat() if isinstance(v, date) else v) for k, v in o.items()}
    return {"today": TODAY.isoformat(), "themes": THEMES, "trends": TRENDS,
            "rules": {k: list(v) for k, v in RULES.items()}, "ops": [ser(o) for o in ops]}


def build_page():
    tpl = open(os.path.join(HERE, "web", "market_template.html"), encoding="utf-8").read()
    html = tpl.replace("__DATA__", json.dumps(payload(), ensure_ascii=False))
    open(os.path.join(HERE, "web", "index.html"), "w", encoding="utf-8").write(html)
    with open(os.path.join(HERE, "outbox", "market.json"), "w", encoding="utf-8") as f:
        json.dump(payload(), f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    p = payload()
    build_page()
    from collections import Counter
    print(len(p["ops"]), Counter(o["status"] for o in p["ops"]), Counter(o["theme"] for o in p["ops"]))
