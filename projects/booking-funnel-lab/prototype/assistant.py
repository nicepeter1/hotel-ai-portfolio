"""Booking assistant prototype for a fictional hotel brand website (Harbour & Pine Hotels).

Design: the model only *understands* the message (structured output). Facts come from the
knowledge base and two tools, so the assistant can't invent a price or a policy.

  message ──► parse (rules or LLM, same JSON schema) ──► plan
          ──► tools: retrieve policy/facts · check_availability · quote_price
          ──► compose answer in the guest's language from tool results only
          ──► hand off to a person for complaints and changes to existing bookings

Run:  python prototype/assistant.py "Is there parking at the Osaka hotel?"
LLM parser (optional): set ANTHROPIC_API_KEY in your shell, add --llm. The key is never stored.
"""
import hashlib
import json
import os
import re
import sys
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
KB = json.load(open(os.path.join(HERE, "kb", "hotels.json"), encoding="utf-8"))
TODAY = date(2026, 12, 20)

INTENTS = ["availability", "price", "policy_question", "amenity_question", "booking_change", "complaint", "other"]
TOPICS = ["check_in", "check_out", "breakfast", "parking", "airport", "pets", "station", "cancellation", "children",
          "early_check_in", "late_check_out", "payment", "loyalty"]
SCHEMA = {
    "type": "object",
    "properties": {
        "intent": {"type": "string", "enum": INTENTS},
        "hotel": {"type": ["string", "null"], "enum": list(KB["hotels"]) + [None]},
        "check_in": {"type": ["string", "null"], "description": "YYYY-MM-DD"},
        "nights": {"type": ["integer", "null"]},
        "guests": {"type": ["integer", "null"]},
        "topic": {"type": ["string", "null"], "enum": TOPICS + [None]},
        "language": {"type": "string", "enum": ["en", "ko", "ja"]},
        "handoff": {"type": "boolean", "description": "true for complaints and changes to an existing booking"},
    },
    "required": ["intent", "hotel", "check_in", "nights", "guests", "topic", "language", "handoff"],
}

# ---------------------------------------------------------------- rule parser (baseline)
KW = {
    "check_in": ["check-in time", "check in time", "체크인 시간", "체크인은 몇", "チェックイン"],
    "check_out": ["check-out", "check out", "체크아웃", "チェックアウト"],
    "early_check_in": ["early check", "얼리 체크인", "일찍 체크인", "アーリーチェックイン", "早めにチェックイン"],
    "late_check_out": ["late check", "레이트 체크아웃", "늦게 체크아웃", "レイトチェックアウト"],
    "breakfast": ["breakfast", "조식", "아침", "朝食"],
    "parking": ["parking", "park", "주차", "駐車"],
    "airport": ["airport", "공항", "空港"],
    "pets": ["pet", "dog", "반려", "강아지", "ペット", "犬"],
    "station": ["station", "subway", "metro", "역", "駅", "地下鉄"],
    "cancellation": ["cancel", "refund", "취소", "환불", "キャンセル"],
    "children": ["child", "kid", "아이", "어린이", "아기", "子供", "子ども"],
    "payment": ["pay", "card", "결제", "카드", "支払", "カード"],
    "loyalty": ["member", "loyalty", "회원", "会員"],
}
AMENITY = {"breakfast", "parking", "airport", "pets", "station"}


def lang_of(t):
    if re.search(r"[\u3040-\u30ff]", t) or (re.search(r"[\u4e00-\u9fff]", t) and not re.search(r"[\uac00-\ud7a3]", t)):
        return "ja"
    return "ko" if re.search(r"[\uac00-\ud7a3]", t) else "en"


def find_hotel(t):
    low = t.lower()
    for code, h in KB["hotels"].items():
        if any(n in low for n in h["names"]):
            return code
    return None


MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def find_date(t):
    low = t.lower()
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", low)
    if m:
        return date(int(m[1]), int(m[2]), int(m[3]))
    m = re.search(r"(\d{1,2})\s*(?:월|月)\s*(\d{1,2})\s*(?:일|日)", t)
    if not m:
        m2 = re.search(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(\d{1,2})", low) or \
             re.search(r"\b(\d{1,2})\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)", low)
        if m2:
            a, b = m2.groups()
            mon, day = (MONTHS[a], int(b)) if a.isalpha() else (MONTHS[b], int(a))
            m = (None, mon, day)
    if m:
        mon, day = int(m[1]), int(m[2])
        y = TODAY.year if (mon, day) >= (TODAY.month, TODAY.day) else TODAY.year + 1
        return date(y, mon, day)
    if "tomorrow" in low or "내일" in t or "明日" in t:
        return TODAY + timedelta(days=1)
    return None


def find_int(t, words):
    for w in words:
        m = re.search(rf"(\d+)\s*{w}", t, re.I)
        if m:
            return int(m[1])
    return None


def parse_rules(text):
    t = text
    low = t.lower()
    topic = None
    for k in ["early_check_in", "late_check_out", "check_in", "check_out"] + [k for k in KW if k not in
              ("early_check_in", "late_check_out", "check_in", "check_out")]:
        if any(w in low for w in KW[k]):
            topic = k
            break
    complaint = any(w in low for w in ["dirty", "rude", "noisy", "disappointed", "terrible", "더러", "불친절", "시끄", "실망", "汚", "うるさ", "最悪"])
    change = any(w in low for w in ["change my booking", "modify", "my reservation", "예약 변경", "날짜 변경", "예약을 바꾸", "予約の変更", "予約を変更"])
    avail = any(w in low for w in ["available", "availability", "any rooms", "room for", "빈 방", "빈방", "방 있", "객실 있", "空室", "空いて"])
    price = any(w in low for w in ["price", "rate", "how much", "cost", "가격", "요금", "얼마", "料金", "いくら"])
    if complaint:
        intent = "complaint"
    elif change:
        intent = "booking_change"
    elif avail:
        intent = "availability"
    elif price and topic is None:
        intent = "price"
    elif topic in AMENITY:
        intent = "amenity_question"
    elif topic:
        intent = "policy_question"
    else:
        intent = "other"
    d = find_date(t)
    return {"intent": intent, "hotel": find_hotel(t), "check_in": d.isoformat() if d else None,
            "nights": find_int(t, ["night", "nights", "박", "泊"]),
            "guests": find_int(t, ["adults", "adult", "people", "guests", "persons", "명", "名", "人"]),
            "topic": topic if intent in ("policy_question", "amenity_question") else None,
            "language": lang_of(t), "handoff": intent in ("complaint", "booking_change")}


# ---------------------------------------------------------------- LLM parser (structured output)
def parse_llm(text, model=os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")):
    import anthropic  # pip install anthropic; key from ANTHROPIC_API_KEY
    client = anthropic.Anthropic()
    sys_prompt = (f"You read messages sent to a hotel website chat. Today is {TODAY.isoformat()}. "
                  f"Hotels: " + "; ".join(f"{c} = {h['name']}" for c, h in KB["hotels"].items()) +
                  ". Return only the structured fields. If a date has no year, use the next future date. "
                  "Set handoff true for complaints and for changes to an existing booking.")
    r = client.messages.create(model=model, max_tokens=400, system=sys_prompt,
                               tools=[{"name": "record", "description": "Record the parsed message", "input_schema": SCHEMA}],
                               tool_choice={"type": "tool", "name": "record"},
                               messages=[{"role": "user", "content": text}])
    out = next(b.input for b in r.content if b.type == "tool_use")
    return {k: out.get(k) for k in SCHEMA["required"]}


# ---------------------------------------------------------------- tools
def retrieve(hotel, topic):
    pol = KB["policies"]
    if topic in pol:
        return {"source": f"policies.{topic}", "text": pol[topic]}
    if hotel and topic:
        h = KB["hotels"][hotel]
        key = {"check_in": "check_in", "check_out": "check_out", "early_check_in": None}.get(topic, topic)
        if key in h:
            return {"source": f"{hotel}.{key}", "text": h[key]}
    return None


def check_availability(hotel, check_in, nights, guests):
    h = KB["hotels"][hotel]
    rooms = []
    for room, cap in h["rooms"].items():
        if guests and guests > cap:
            continue
        seed = int(hashlib.md5(f"{hotel}{check_in}{room}".encode()).hexdigest(), 16)
        left = seed % 6  # 0..5 rooms left; deterministic, fictional
        if left:
            rooms.append({"room": room, "left": left})
    return rooms


def quote_price(hotel, check_in, nights):
    base = KB["hotels"][hotel]["base_rate"]
    d = date.fromisoformat(check_in)
    peak = 1.25 if (d.month == 12 and d.day >= 24) or (d.month == 1 and d.day <= 3) else 1.0
    weekend = 1.1 if d.weekday() in (4, 5) else 1.0
    flex = round(base * peak * weekend)
    return {"flexible_per_night_usd": flex, "advance_per_night_usd": round(flex * 0.85), "nights": nights,
            "flexible_total_usd": flex * nights, "advance_total_usd": round(flex * 0.85) * nights}


# ---------------------------------------------------------------- compose
T = {
    "en": {"need_hotel": "Which hotel are you asking about? We have Seoul, Tokyo, Osaka, Mumbai, Singapore and Bangkok.",
           "need_dates": "Which date would you arrive, and for how many nights?",
           "avail": "{name}, {d} for {n} night(s): {rooms}.", "none": "{name} has no rooms that fit on {d}. Would another date work?",
           "price": "Flexible rate USD {f}/night (free cancellation until 18:00 the day before), advance purchase USD {a}/night (non-refundable). Total for {n} night(s): USD {ft} or USD {at}.",
           "handoff": "I'm sorry about this. I've passed your message to our guest relations team, who will reply by email within 2 hours.",
           "fact": "{name}: {text}", "policy": "{text}", "unknown": "I can't answer that reliably. I've passed it to our team, who will reply by email."},
    "ko": {"need_hotel": "어느 호텔 문의이신가요? 서울, 도쿄, 오사카, 뭄바이, 싱가포르, 방콕 호텔이 있습니다.",
           "need_dates": "도착 날짜와 숙박 일수를 알려 주세요.",
           "avail": "{name}, {d}부터 {n}박: {rooms}.", "none": "{name}은 {d}에 조건에 맞는 객실이 없습니다. 다른 날짜는 어떠세요?",
           "price": "자유 취소 요금 1박 USD {f}(전날 18시까지 무료 취소), 사전 결제 요금 1박 USD {a}(환불 불가). {n}박 합계 USD {ft} 또는 USD {at}입니다.",
           "handoff": "불편을 드려 죄송합니다. 고객 담당 팀에 전달했고, 2시간 안에 이메일로 답변드리겠습니다.",
           "fact": "{name}: {text}", "policy": "{text}", "unknown": "정확히 답하기 어려운 질문이라 담당 팀에 전달했습니다. 이메일로 답변드리겠습니다."},
    "ja": {"need_hotel": "どちらのホテルについてのお問い合わせですか？ソウル、東京、大阪、ムンバイ、シンガポール、バンコクがございます。",
           "need_dates": "ご到着日と宿泊数をお知らせください。",
           "avail": "{name}、{d}から{n}泊：{rooms}。", "none": "{name}は{d}に条件に合うお部屋がございません。別の日程はいかがでしょうか。",
           "price": "フレキシブル料金 1泊 USD {f}（前日18時まで無料キャンセル）、事前決済料金 1泊 USD {a}（返金不可）。{n}泊の合計は USD {ft} または USD {at} です。",
           "handoff": "ご不便をおかけし申し訳ございません。担当チームに転送しました。2時間以内にメールでご連絡いたします。",
           "fact": "{name}：{text}", "policy": "{text}", "unknown": "正確にお答えできないため、担当チームに転送しました。メールでご連絡いたします。"},
}
ROOMS_LEFT = {"en": "{room} ({left} left)", "ko": "{room} ({left}실 남음)", "ja": "{room}（残り{left}室）"}


def answer(p):
    L = T[p["language"]]
    trace = []
    if p["handoff"]:
        return L["handoff"], trace
    if p["intent"] in ("availability", "price"):
        if not p["hotel"]:
            return L["need_hotel"], trace
        if not p["check_in"]:
            return L["need_dates"], trace
        n = p["nights"] or 1
        name = KB["hotels"][p["hotel"]]["name"]
        rooms = check_availability(p["hotel"], p["check_in"], n, p["guests"])
        trace.append({"tool": "check_availability", "args": [p["hotel"], p["check_in"], n, p["guests"]], "result": rooms})
        if not rooms:
            return L["none"].format(name=name, d=p["check_in"]), trace
        q = quote_price(p["hotel"], p["check_in"], n)
        trace.append({"tool": "quote_price", "args": [p["hotel"], p["check_in"], n], "result": q})
        rl = ", ".join(ROOMS_LEFT[p["language"]].format(**r) for r in rooms)
        return L["avail"].format(name=name, d=p["check_in"], n=n, rooms=rl) + " " + L["price"].format(
            f=q["flexible_per_night_usd"], a=q["advance_per_night_usd"], n=n, ft=q["flexible_total_usd"], at=q["advance_total_usd"]), trace
    if p["intent"] in ("policy_question", "amenity_question") and p["topic"]:
        ev = retrieve(p["hotel"], p["topic"])
        trace.append({"tool": "retrieve", "args": [p["hotel"], p["topic"]], "result": ev})
        if ev is None:
            return (L["need_hotel"] if not p["hotel"] else L["unknown"]), trace
        if ev["source"].startswith("policies."):
            return L["policy"].format(text=ev["text"]), trace
        return L["fact"].format(name=KB["hotels"][p["hotel"]]["name"], text=ev["text"]), trace
    return L["unknown"], trace


def run(text, use_llm=False):
    p = parse_llm(text) if use_llm else parse_rules(text)
    reply, trace = answer(p)
    return {"message": text, "parsed": p, "trace": trace, "reply": reply}


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--llm"]
    print(json.dumps(run(" ".join(args) or "Is there parking at the Osaka hotel?", "--llm" in sys.argv), ensure_ascii=False, indent=1))
