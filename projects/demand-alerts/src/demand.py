"""Demand alerts: public demand signals -> daily demand score -> alerts.

Three fictional hotels, one per region. Signals come from public sources
(convention-centre calendars, the public-holiday calendar, festival listings).
Hotel numbers (last year, on-the-books) are synthetic: see synth.py.

Score per date = sum of signal weights that touch the date, adjusted for the
hotel type (a business hotel loses demand on public holidays; a resort gains).
"""
import csv
import os
from datetime import date, timedelta

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(HERE, "data")

HOTELS = {
    "sejong_daejeon_cheongju": {
        "name": "가상 비즈니스 호텔 A (세종·대전·청주권)", "name_en": "Fictional business hotel A (Sejong–Daejeon–Cheongju)",
        "kind": "business", "rooms": 180, "adr": 150000,
        # weekday-led demand: Mon..Sun base occupancy
        "dow": [0.78, 0.84, 0.86, 0.84, 0.70, 0.48, 0.42],
    },
    "seoul": {
        "name": "가상 시티 호텔 B (서울)", "name_en": "Fictional city hotel B (Seoul)",
        "kind": "city", "rooms": 300, "adr": 210000,
        "dow": [0.74, 0.80, 0.82, 0.82, 0.84, 0.88, 0.70],
    },
    "busan_jeju": {
        "name": "가상 리조트 호텔 C (부산·제주)", "name_en": "Fictional resort hotel C (Busan–Jeju)",
        "kind": "resort", "rooms": 240, "adr": 230000,
        "dow": [0.52, 0.50, 0.52, 0.56, 0.72, 0.92, 0.62],
    },
}

# How much a holiday or school break moves demand, by hotel type
HOLIDAY_EFFECT = {"business": -1.5, "city": 1.0, "resort": 2.0}
SCHOOL_BREAK_EFFECT = {"business": -0.3, "city": 0.3, "resort": 0.6}

BIG = ["전관", "국제", "코리아", "Korea", "KIMES", "세미콘", "인터배터리", "Quark", "드론쇼", "호텔페어", "교육박람회"]
NO_OVERNIGHT = ["입주박람회", "웨딩", "유학", "설명회", "면접", "산모교실", "결산", "주산", "의정보고회", "토지등소유자"]


def event_weight(row):
    """Rough expected overnight-demand weight of one public event (0 = none)."""
    name, typ = row["name"], row.get("type", "")
    if any(w in name for w in NO_OVERNIGHT):
        return 0.0
    if row["category"] == "festival":
        return 1.0
    if typ in ("Concert",):
        return 1.0          # mostly same-day local guests; some travel in
    if typ in ("Meeting",):
        w = 0.6
    else:                   # Exhibition, Convention, Event
        w = 1.0
    if any(b in name for b in BIG):
        w *= 2.5
    return w


def load_signals():
    rows = []
    for fn in ("signals_venues.csv", "signals_extra.csv"):
        with open(os.path.join(DATA, fn), encoding="utf-8") as f:
            rows += list(csv.DictReader(f))
    with open(os.path.join(DATA, "signals_calendar.csv"), encoding="utf-8") as f:
        cal = list(csv.DictReader(f))
    for r in rows:
        r["weight"] = event_weight(r)
    return rows, cal


def days(s, e):
    d0, d1 = date.fromisoformat(s), date.fromisoformat(e)
    while d0 <= d1:
        yield d0
        d0 += timedelta(days=1)


def score_region(region, rows, cal, start, end):
    """{date: {"score": float, "why": [(name, weight)]}} for one region."""
    kind = HOTELS[region]["kind"]
    out = {d: {"score": 0.0, "why": []} for d in days(start.isoformat(), end.isoformat())}
    for r in rows:
        if r["region"] != region or r["weight"] <= 0:
            continue
        # guests arrive the night before the first day of multi-day trade events
        s = date.fromisoformat(r["start"])
        span = list(days(r["start"], r["end"]))
        if r.get("type") in ("Exhibition", "Convention") and len(span) > 1:
            span = [s - timedelta(days=1)] + span[:-1]
        for d in span:
            if d in out:
                out[d]["score"] += r["weight"]
                out[d]["why"].append((r["name"], round(r["weight"], 1)))
    for c in cal:
        eff = HOLIDAY_EFFECT[kind] if c["category"] == "holiday" else SCHOOL_BREAK_EFFECT[kind]
        for d in days(c["start"], c["end"]):
            if d in out:
                out[d]["score"] += eff
                out[d]["why"].append((c["name"], eff))
    return out
