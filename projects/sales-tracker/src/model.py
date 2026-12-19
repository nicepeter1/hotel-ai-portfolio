"""Fictional hotel, sales team, accounts and two years of synthetic history.

Nothing here is real hotel data. The hotel, the team and the corporate
accounts are invented; public organisations (academic societies, event
organisers) appear only as they appear in public calendars.
"""
import random
from datetime import date

SEED = 7

HOTEL = {
    "name": "충청권 가상 비즈니스 호텔 A", "name_en": "Fictional business hotel A (Chungcheong)",
    "rooms": 180, "ballroom_pax": 300, "outlets": 2,
}

# Five revenue lines the sales module targets
SEGMENTS = {
    "rooms_business": {"ko": "객실 · 비즈니스", "en": "Rooms · business", "unit": "RN", "adr": 145000},
    "rooms_group": {"ko": "객실 · 그룹", "en": "Rooms · group", "unit": "RN", "adr": 128000},
    "rooms_leisure": {"ko": "객실 · 레저", "en": "Rooms · leisure", "unit": "RN", "adr": 162000},
    "catering": {"ko": "연회", "en": "Catering", "unit": "KRW", "adr": None},
    "fnb": {"ko": "식음", "en": "F&B", "unit": "KRW", "adr": None},
}

TEAM = [  # fictional sales team, one focus each
    {"id": "S1", "ko": "세일즈 1 (기업·정부)", "en": "Sales 1 (corporate & government)", "focus": ["corporate", "government"]},
    {"id": "S2", "ko": "세일즈 2 (MICE·학회)", "en": "Sales 2 (MICE & associations)", "focus": ["association", "organiser"]},
    {"id": "S3", "ko": "세일즈 3 (연회·웨딩·식음)", "en": "Sales 3 (catering & F&B)", "focus": ["catering"]},
    {"id": "S4", "ko": "세일즈 4 (여행사·레저)", "en": "Sales 4 (travel trade & leisure)", "focus": ["travel"]},
]

# Monthly baseline per segment (room nights, or KRW for catering/F&B),
# shaped by month: Jan–Dec
SEASON = {
    "rooms_business": [0.78, 0.82, 1.05, 1.08, 1.06, 1.02, 0.90, 0.86, 1.04, 1.10, 1.12, 0.95],
    "rooms_group": [0.55, 0.70, 0.95, 1.20, 1.25, 1.10, 0.85, 0.90, 1.15, 1.30, 1.20, 0.75],
    "rooms_leisure": [0.95, 1.10, 0.85, 0.95, 1.15, 0.95, 1.30, 1.40, 0.95, 1.05, 0.85, 1.05],
    "catering": [0.50, 0.65, 1.00, 1.15, 1.30, 1.10, 0.70, 0.60, 1.05, 1.30, 1.25, 1.40],
    "fnb": [0.90, 0.85, 0.95, 1.00, 1.08, 1.00, 1.02, 1.05, 0.98, 1.05, 1.02, 1.20],
}
BASE = {"rooms_business": 2100, "rooms_group": 900, "rooms_leisure": 1300,
        "catering": 180_000_000, "fnb": 210_000_000}
GROWTH_2026 = {"rooms_business": 0.04, "rooms_group": -0.03, "rooms_leisure": 0.07,
               "catering": 0.02, "fnb": 0.05}


def history():
    """Monthly actuals for 2025 and 2026: {(year, month, segment): value}."""
    rng = random.Random(SEED)
    h = {}
    for seg, base in BASE.items():
        for m in range(1, 13):
            v25 = base * SEASON[seg][m - 1] * rng.uniform(0.94, 1.06)
            h[(2025, m, seg)] = round(v25)
            h[(2026, m, seg)] = round(v25 * (1 + GROWTH_2026[seg]) * rng.uniform(0.95, 1.05))
    return h


def on_the_books(hist, today):
    """What is already booked today for the next 3 months (synthetic pace).
    Share booked depends on months out; group and catering book earlier."""
    rng = random.Random(SEED + 1)
    share = {1: {"rooms_business": 0.45, "rooms_group": 0.70, "rooms_leisure": 0.30, "catering": 0.65, "fnb": 0.20},
             2: {"rooms_business": 0.25, "rooms_group": 0.45, "rooms_leisure": 0.15, "catering": 0.45, "fnb": 0.10},
             3: {"rooms_business": 0.12, "rooms_group": 0.30, "rooms_leisure": 0.08, "catering": 0.30, "fnb": 0.05}}
    otb, ly_same = {}, {}
    for i, (y, m) in enumerate(months_ahead(today), start=1):
        for seg in BASE:
            ly = hist[(y - 1, m, seg)]
            ly_same[(y, m, seg)] = round(ly * share[i][seg])
            otb[(y, m, seg)] = round(ly * share[i][seg] * rng.uniform(0.82, 1.12))
    return otb, ly_same


def months_ahead(today, n=3):
    y, m = today.year, today.month
    out = []
    for _ in range(n):
        m += 1
        if m == 13:
            y, m = y + 1, 1
        out.append((y, m))
    return out


def targets(hist, today, uplift=0.06):
    """3-month targets: last year's actual + a stated growth goal (6%)."""
    return {(y, m, seg): round(hist[(y - 1, m, seg)] * (1 + uplift))
            for (y, m) in months_ahead(today) for seg in BASE}


# Fictional accounts: corporate, government, research, travel trade.
# Public organisations (societies, organisers) are added from signals.
ACCOUNTS = [
    ("A01", "가상 반도체 협력사 A", "corporate", "rooms_business", 2026, 410),
    ("A02", "가상 바이오 기업 B", "corporate", "rooms_business", 2026, 260),
    ("A03", "가상 배터리 소재사 C", "corporate", "rooms_business", 2026, 190),
    ("A04", "가상 제약사 D", "corporate", "rooms_business", 2025, 140),
    ("A05", "가상 IT 서비스사 E", "corporate", "rooms_business", 2025, 95),
    ("A06", "가상 중앙부처 A (세종)", "government", "rooms_group", 2026, 320),
    ("A07", "가상 국책연구기관 B (대전)", "government", "rooms_group", 2026, 210),
    ("A08", "가상 공공기관 C (충북)", "government", "catering", 2026, 0),
    ("A09", "가상 지자체 D", "government", "catering", 2025, 0),
    ("A10", "가상 대학 E", "government", "rooms_group", 2025, 120),
    ("A11", "가상 여행사 F (인바운드)", "travel", "rooms_leisure", 2026, 280),
    ("A12", "가상 여행사 G (국내 단체)", "travel", "rooms_leisure", 2025, 160),
    ("A13", "가상 웨딩 플래너 H", "catering", "catering", 2026, 0),
    ("A14", "가상 기업 행사 대행사 I", "organiser", "catering", 2026, 0),
    ("A15", "가상 스포츠 단체 J", "travel", "rooms_group", 2025, 0),
]


def accounts(today):
    """Account list with last production date and a dormant flag (no business in 6+ months)."""
    rng = random.Random(SEED + 2)
    out = []
    for aid, name, kind, seg, last_year, rn in ACCOUNTS:
        last = date(last_year, rng.randint(1, 12 if last_year == 2025 else 11), rng.randint(1, 28))
        out.append({"id": aid, "name": name, "kind": kind, "segment": seg, "rn_ly": rn,
                    "last_booking": last.isoformat(), "dormant": (today - last).days > 180})
    return out
