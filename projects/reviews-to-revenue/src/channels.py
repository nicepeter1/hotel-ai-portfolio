"""Sales channels: names, groups, rating scales and per-channel highlights.

Every channel rates on its own scale (Yanolja 5, Yeogi Eottae 10, Naver none),
so ratings are converted to a 5-point scale before any average or ranking.
Reviews without a rating (Naver) still count for mentions, but are left out of
rating averages and the impact score.
"""

GROUPS = {
    "domestic_ota": {"ko": "국내 OTA", "en": "Domestic OTAs"},
    "global_ota": {"ko": "글로벌 OTA", "en": "Global OTAs"},
    "search_maps": {"ko": "검색·지도", "en": "Search & maps"},
}

# id: (Korean name, English name, group, rating scale or None)
CHANNELS = {
    "yanolja": ("야놀자", "Yanolja", "domestic_ota", 5),
    "yeogi": ("여기어때", "Yeogi Eottae", "domestic_ota", 10),
    "agoda": ("아고다", "Agoda", "global_ota", 10),
    "trip": ("트립닷컴", "Trip.com", "global_ota", 5),
    "booking": ("부킹닷컴", "Booking.com", "global_ota", 10),
    "expedia": ("익스피디아", "Expedia", "global_ota", 10),
    "google": ("구글", "Google", "search_maps", 5),
    "naver": ("네이버", "Naver", "search_maps", None),
}

ALIASES = {
    "야놀자": "yanolja", "yanolja": "yanolja", "nol": "yanolja",
    "여기어때": "yeogi", "yeogi": "yeogi", "yeogieottae": "yeogi", "yeogi eottae": "yeogi", "goodchoice": "yeogi",
    "아고다": "agoda", "agoda": "agoda",
    "트립닷컴": "trip", "trip.com": "trip", "trip": "trip", "tripcom": "trip", "ctrip": "trip",
    "부킹닷컴": "booking", "booking.com": "booking", "booking": "booking", "부킹": "booking",
    "익스피디아": "expedia", "expedia": "expedia", "hotels.com": "expedia",
    "구글": "google", "google": "google", "google maps": "google", "구글맵": "google",
    "네이버": "naver", "naver": "naver", "naver place": "naver", "네이버 플레이스": "naver",
}


def channel_id(name):
    """'아고다', 'Agoda', 'agoda' -> 'agoda'. Unknown names -> 'other'."""
    return ALIASES.get(str(name or "").strip().lower(), "other")


def name(cid, lang="ko"):
    if cid not in CHANNELS:
        return "기타" if lang == "ko" else "Other"
    return CHANNELS[cid][0] if lang == "ko" else CHANNELS[cid][1]


def group(cid):
    return CHANNELS[cid][2] if cid in CHANNELS else None


def scale(cid, override=None):
    """The channel's rating scale; a 'scale' column in the CSV overrides it."""
    if override not in (None, ""):
        return float(override)
    return CHANNELS[cid][3] if cid in CHANNELS else 5


def normalize(rating, cid, scale_override=None):
    """Native rating -> 5-point scale. Blank, out-of-range or unrated -> None."""
    s = scale(cid, scale_override)
    try:
        r = float(rating)
    except (TypeError, ValueError):
        return None
    if not s or r <= 0 or r > s:
        return None
    return round(r / s * 5, 2)


def in_scope(row, scope):
    """scope: None (all), a group id or a channel id."""
    if not scope:
        return True
    return row["channel_id"] == scope or group(row["channel_id"]) == scope


def channel_summary(rows):
    """Per channel: count, native and 5-point averages, top praise and top complaint
    (aspect, count, first evidence text). rows need channel_id, rating, norm, tags."""
    out = {}
    for r in rows:
        c = out.setdefault(r["channel_id"], {"n": 0, "native": [], "norm": [], "pos": {}, "neg": {}})
        c["n"] += 1
        if r["norm"] is not None:
            c["native"].append(float(r["rating"]))
            c["norm"].append(r["norm"])
        for asp, pol in r["tags"].items():
            bucket = c["pos"] if pol == "+" else c["neg"]
            bucket.setdefault(asp, []).append(r["text"])
    for cid, c in out.items():
        c["avg_native"] = round(sum(c["native"]) / len(c["native"]), 2) if c["native"] else None
        c["avg_norm"] = round(sum(c["norm"]) / len(c["norm"]), 2) if c["norm"] else None
        c["top_praise"] = _top(c["pos"])
        c["top_complaint"] = _top(c["neg"])
    return out


def _top(d):
    if not d:
        return None
    asp, texts = max(d.items(), key=lambda kv: len(kv[1]))
    return {"aspect": asp, "count": len(texts), "example": texts[0]}


def net_matrix(rows, aspects):
    """{aspect: {channel_id: positive mentions - negative mentions}}"""
    m = {a: {} for a in aspects}
    for r in rows:
        for asp, pol in r["tags"].items():
            if asp in m:
                m[asp][r["channel_id"]] = m[asp].get(r["channel_id"], 0) + (1 if pol == "+" else -1)
    return m


def ordered(channel_ids):
    """Channel ids in group order (domestic OTA, global OTA, search & maps), then others."""
    order = list(CHANNELS)
    return sorted(channel_ids, key=lambda c: order.index(c) if c in order else len(order))
