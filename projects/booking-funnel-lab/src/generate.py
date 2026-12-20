"""Synthetic event log for a fictional APAC hotel brand website: "Harbour & Pine Hotels".

Nothing here is real. The log has the problems real product data has, planted on purpose so the
analysis has something to find:
  1. Release bug   : JP Android app payment step breaks from 2026-11-30.
  2. Tracking dup  : IN iOS app sends every 'search' event twice from 2026-11-16 (SDK update).
  3. Bot traffic   : SG referral spike from one aggregator site, 2026-12-07..13.
  4. Localisation  : KR visitors who land on English-only room pages convert less.
  5. Feature flag  : AI chat concierge randomly enabled for 50% of web sessions from 2026-11-09.
  6. A/B test      : room page shows total price incl. taxes up front (B) vs nightly rate (A), from 2026-11-23.
Ground truth for each is written to data/ground_truth.json so findings can be checked.
"""
import gzip, json, csv, os
from datetime import date, datetime, timedelta
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rng = np.random.default_rng(2027)
START, DAYS = date(2026, 10, 26), 56
HOTELS = {"SEL": ("Seoul", 210), "TYO": ("Tokyo", 260), "OSA": ("Osaka", 190), "BOM": ("Mumbai", 150),
          "SIN": ("Singapore", 280), "BKK": ("Bangkok", 130)}  # ADR in USD
MARKETS = {"KR": .24, "JP": .22, "IN": .16, "SG": .14, "AU": .12, "TH": .12}
LANG = {"KR": "ko", "JP": "ja", "IN": "en", "SG": "en", "AU": "en", "TH": "en"}
PLAT = ["web_desktop", "web_mobile", "app_ios", "app_android"]
PLAT_P = {"KR": [.25, .45, .15, .15], "JP": [.30, .35, .20, .15], "IN": [.20, .40, .15, .25],
          "SG": [.35, .35, .20, .10], "AU": [.40, .35, .15, .10], "TH": [.25, .45, .10, .20]}
CHAN = ["organic", "paid_search", "metasearch", "email", "social", "referral"]
CHAN_P = [.32, .24, .16, .10, .10, .08]
HOTEL_PREF = {"KR": ["TYO", "OSA", "SIN", "BKK"], "JP": ["SEL", "SIN", "BKK"], "IN": ["SIN", "BKK", "BOM"],
              "SG": ["TYO", "OSA", "SEL", "BKK"], "AU": ["TYO", "SIN", "BKK", "SEL"], "TH": ["SIN", "TYO", "SEL"]}
KO_PAGES = {"TYO", "SIN", "SEL"}  # hotels whose room pages exist in Korean; OSA, BKK are English-only
# base step-through probabilities: landing->search->rooms_view->rate_select->guest_details->payment->booking_confirmed
BASE = [.62, .78, .46, .63, .74, .86]
PLAT_ADJ = {"web_desktop": 1.06, "web_mobile": .93, "app_ios": 1.08, "app_android": 1.0}
STEPS = ["landing", "search", "rooms_view", "rate_select", "guest_details", "payment", "booking_confirmed"]

BUG_DAY = date(2026, 11, 30); DUP_DAY = date(2026, 11, 16); BOT = (date(2026, 12, 7), date(2026, 12, 13))
CHAT_DAY = date(2026, 11, 9); AB_DAY = date(2026, 11, 23)
CHAT_LIFT = 1.05   # true multiplicative lift on rate_select->guest_details for chat-enabled sessions
AB_LIFT = 1.06     # true lift on rooms_view->rate_select for variant B
KR_EN_PAGE = .78   # KR visitor on English-only room page: rooms_view->rate_select multiplier
BUG_PAY = .58      # JP android payment->confirmed after bug, relative


def day_sessions(d):
    dow = d.weekday()
    base = 1300 * (1.12 if dow in (0, 1) else .95 if dow in (5,) else 1.0)
    trend = 1 + (d - START).days * .004
    return int(rng.poisson(base * trend))


def main():
    rows, sid = [], 0
    truth = {"chat": {"enabled": 0, "disabled": 0}, "ab": {}, "bot_sessions": 0, "dup_events": 0,
             "jp_android_payment": {"before": [0, 0], "after": [0, 0]}}
    for k in range(DAYS):
        d = START + timedelta(days=k)
        n = day_sessions(d)
        for _ in range(n):
            sid += 1
            m = rng.choice(list(MARKETS), p=list(MARKETS.values()))
            p = rng.choice(PLAT, p=PLAT_P[m])
            ch = rng.choice(CHAN, p=CHAN_P)
            ref = {"organic": "google", "paid_search": "naver" if m == "KR" and rng.random() < .6 else "google",
                   "metasearch": rng.choice(["trivago", "google_hotel_ads", "kayak"]), "email": "newsletter",
                   "social": rng.choice(["instagram", "facebook", "line"]), "referral": "partner_blog"}[ch]
            hotel = rng.choice(HOTEL_PREF[m])
            ts = datetime(d.year, d.month, d.day) + timedelta(seconds=int(rng.integers(0, 86400)))
            web = p.startswith("web")
            chat = int(web and d >= CHAT_DAY and rng.random() < .5)
            var = ("B" if rng.random() < .5 else "A") if d >= AB_DAY else ""
            page_lang = LANG[m] if not (m == "KR" and hotel not in KO_PAGES) else "en"
            if m == "JP" and hotel not in ("TYO", "OSA"):
                page_lang = "en"
            nights = int(rng.choice([1, 2, 3, 4], p=[.35, .35, .2, .1]))
            ua = f"{p}/std"
            probs = [b * (PLAT_ADJ[p] if i in (0, 2, 3) else 1) for i, b in enumerate(BASE)]
            if page_lang == "en" and m == "KR":
                probs[2] *= KR_EN_PAGE
            if var == "B":
                probs[2] *= AB_LIFT
            if chat:
                probs[3] *= CHAT_LIFT
            bug = m == "JP" and p == "app_android" and d >= BUG_DAY
            if bug:
                probs[5] *= BUG_PAY
            probs = [min(x, .97) for x in probs]
            reached = 1
            for pr in probs:
                if rng.random() < pr:
                    reached += 1
                else:
                    break
            t = ts
            for i in range(reached):
                ev = STEPS[i]
                val = round(HOTELS[hotel][1] * nights * rng.uniform(.85, 1.2), 2) if ev == "booking_confirmed" else ""
                rows.append([sid, ts.date().isoformat(), t.isoformat(), ev, m, p, ch, ref, LANG[m], page_lang if i >= 2 else "",
                             hotel, nights, var, chat, ua, val])
                if ev == "search" and m == "IN" and p == "app_ios" and d >= DUP_DAY:
                    rows.append([sid, ts.date().isoformat(), t.isoformat(), ev, m, p, ch, ref, LANG[m], "", hotel, nights, var, chat, ua, ""])
                    truth["dup_events"] += 1
                if i == 2 and chat and rng.random() < .22:
                    rows.append([sid, ts.date().isoformat(), (t + timedelta(seconds=5)).isoformat(), "ai_chat_open", m, p, ch, ref,
                                 LANG[m], page_lang, hotel, nights, var, chat, ua, ""])
                t += timedelta(seconds=int(rng.integers(8, 120)))
            if web and d >= CHAT_DAY:
                truth["chat"]["enabled" if chat else "disabled"] += 1
            if m == "JP" and p == "app_android" and reached >= 6:
                k2 = "after" if bug else "before"
                truth["jp_android_payment"][k2][0] += 1
                truth["jp_android_payment"][k2][1] += int(reached == 7)
        # bot sessions
        if BOT[0] <= d <= BOT[1]:
            for _ in range(int(rng.integers(900, 1300))):
                sid += 1
                ts = datetime(d.year, d.month, d.day) + timedelta(seconds=int(rng.integers(0, 86400)))
                rows.append([sid, d.isoformat(), ts.isoformat(), "landing", "SG", "web_desktop", "referral", "dealsaggregator.example",
                             "en", "", rng.choice(list(HOTELS)), 1, "", 0, "python-requests/2.31", ""])
                truth["bot_sessions"] += 1
    path = os.path.join(HERE, "data", "events.csv.gz")
    with gzip.open(path, "wt", newline="") as f:
        w = csv.writer(f)
        w.writerow(["session_id", "date", "ts", "event", "market", "platform", "channel", "referrer", "user_lang", "page_lang",
                    "hotel", "nights", "variant", "chat_enabled", "user_agent", "booking_value_usd"])
        w.writerows(rows)
    truth.update(sessions=sid, events=len(rows), true_effects={"chat_lift_rate_to_details": CHAT_LIFT, "ab_lift_rooms_to_rate": AB_LIFT,
                 "kr_english_page_multiplier": KR_EN_PAGE, "jp_android_payment_multiplier": BUG_PAY},
                 dates={"bug": BUG_DAY.isoformat(), "dup": DUP_DAY.isoformat(), "bot": [BOT[0].isoformat(), BOT[1].isoformat()],
                        "chat": CHAT_DAY.isoformat(), "ab": AB_DAY.isoformat()})
    json.dump(truth, open(os.path.join(HERE, "data", "ground_truth.json"), "w"), indent=1)
    print(f"{sid:,} sessions, {len(rows):,} events → data/events.csv.gz")


if __name__ == "__main__":
    main()
