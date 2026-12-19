"""Synthetic hotel numbers (no real hotel data is used anywhere).

For each fictional hotel:
- last year (LY): final occupancy per night, for the same weekday 364 days earlier
- this year: rooms on the books (OTB) today, for the next 90 nights

The truth behind the synthetic numbers is generated from the public event
list, but on purpose it is NOT the same as the signal score:
- each event's real pull varies (0.3x to 1.6x its expected weight)
- some listed events draw nobody extra
- unlisted demand (group blocks, events nobody published) adds spikes the
  signals cannot see
That gap is what the backtest measures.
"""
import random
from datetime import date, timedelta

from demand import HOTELS, HOLIDAY_EFFECT, SCHOOL_BREAK_EFFECT, days

UPLIFT_PER_POINT = 0.06   # +6 occupancy points per unit of event weight
SEED = 2027


def true_uplift(region, rows, cal, start, end, rng, shift=0):
    """Real (hidden) demand uplift per night. shift moves the event list in time
    (shift=-364 makes last year's version of the same events)."""
    kind = HOTELS[region]["kind"]
    up = {d: 0.0 for d in days(start.isoformat(), end.isoformat())}
    hidden = {}
    for r in rows:
        if r["region"] != region:
            continue
        pull = r["weight"] * rng.uniform(0.3, 1.6)
        if rng.random() < 0.15:          # listed but drew no extra guests
            pull = 0.0
        s = date.fromisoformat(r["start"]) + timedelta(days=shift)
        e = date.fromisoformat(r["end"]) + timedelta(days=shift)
        span = list(days(s.isoformat(), e.isoformat()))
        if r.get("type") in ("Exhibition", "Convention") and len(span) > 1:
            span = [s - timedelta(days=1)] + span[:-1]
        for d in span:
            if d in up:
                up[d] += pull * UPLIFT_PER_POINT
    for c in cal:
        eff = HOLIDAY_EFFECT[kind] if c["category"] == "holiday" else SCHOOL_BREAK_EFFECT[kind]
        for d in days(c["start"], c["end"]):
            d = d + timedelta(days=shift)
            if d in up:
                up[d] += eff * UPLIFT_PER_POINT * rng.uniform(0.7, 1.2)
    # unlisted demand: group blocks and events no public calendar shows
    for d in up:
        if rng.random() < 0.06:
            bump = rng.uniform(0.08, 0.2)
            up[d] += bump
            hidden[d] = round(bump, 2)
    return up, hidden


def occupancy(region, d, uplift, rng):
    base = HOTELS[region]["dow"][d.weekday()]
    return max(0.15, min(1.0, base + uplift + rng.gauss(0, 0.03)))


def pickup_share(lead):
    """Share of final rooms already booked `lead` days before arrival."""
    if lead <= 0:
        return 1.0
    return max(0.12, 1.0 - 0.55 * (min(lead, 90) / 90) ** 0.6 - 0.08 * (lead > 3))


def build(rows, cal, today, horizon=90):
    """Return per region: list of nights with LY occupancy, OTB today, LY OTB at
    the same lead time, and the hidden truth (for the backtest)."""
    rng = random.Random(SEED)
    start, end = today, today + timedelta(days=horizon - 1)
    out = {}
    for region in HOTELS:
        up_ty, hid_ty = true_uplift(region, rows, cal, start, end, rng)
        ly_start, ly_end = start - timedelta(days=364), end - timedelta(days=364)
        up_ly, hid_ly = true_uplift(region, rows, cal, ly_start, ly_end, rng, shift=-364)
        nights = []
        for i in range(horizon):
            d = start + timedelta(days=i)
            dly = d - timedelta(days=364)
            lead = (d - today).days
            occ_ly = occupancy(region, dly, up_ly[dly], rng)
            occ_ty_final = occupancy(region, d, up_ty[d], rng)
            # bookings for real events come in earlier than average
            early = 1.0 + min(0.25, up_ty[d] * 1.2)
            # far-out bookings are a noisy read of final demand
            noise = 0.04 + 0.16 * min(lead, 90) / 90
            otb = min(occ_ty_final, occ_ty_final * pickup_share(lead) * early * max(0.5, rng.gauss(1, noise)))
            otb_ly_same_lead = occ_ly * pickup_share(lead) * max(0.5, rng.gauss(1, noise / 2))
            nights.append({
                "date": d, "lead": lead, "occ_ly": round(occ_ly, 3),
                "otb": round(otb, 3), "otb_ly": round(otb_ly_same_lead, 3),
                "truth_final": round(occ_ty_final, 3), "truth_uplift": round(up_ty[d], 3),
                "hidden": hid_ty.get(d, 0.0),
                "ly_uplift": round(up_ly[dly], 3), "ly_hidden": hid_ly.get(dly, 0.0),
            })
        out[region] = nights
    return out
