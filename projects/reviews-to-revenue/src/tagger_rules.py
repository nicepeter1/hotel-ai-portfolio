"""Rule-based baseline tagger (no API key needed).

Splits a review into clauses, finds aspect keywords in each clause and
decides polarity from cue words in the same clause. If a clause has no
cue word, it falls back to the star rating.

This is a deliberately simple baseline: its job is to give the LLM tagger
a number to beat, and to make the evaluation harness runnable by anyone.
"""
import re

ASPECTS = ["cleanliness", "location", "room", "breakfast", "noise",
           "service", "value", "facilities", "view", "checkin"]

KEYWORDS = {
    "cleanliness": ["깨끗", "청소", "청결", "머리카락", "냄새", "곰팡이", "얼룩", "벌레",
                    "clean", "spotless", "smell", "dirty"],
    "location": ["위치", "해변까지", "역에서", "편의점", "주변", "산책",
                 "beach is", "location"],
    "room": ["넓은 방", "침구", "침대", "에어컨", "샤워", "온수", "bed"],
    "breakfast": ["조식", "breakfast", "coffee machine"],
    "noise": ["소리", "방음", "시끄", "조용", "발소리", "quiet", "noisy", "noise"],
    "service": ["직원", "사장님", "친절", "응대", "프런트", "사과", "host", "staff"],
    "value": ["가격", "가성비", "이 가격", "value", "overpriced", "price"],
    "facilities": ["주차", "바비큐장", "엘리베이터", "루프탑", "와이파이", "시설"],
    "view": ["뷰", "바다가 보", "풍경", "view"],
    "checkin": ["체크인", "체크아웃", "예약 내역", "check-in", "check in"],
}

POS = ["좋", "최고", "친절", "맛있", "편하", "편했", "빠르", "빨라", "뽀송", "푸짐", "넓은",
       "감동", "여유", "예술", "행복", "무료", "괜찮", "깨끗", "조용", "저렴", "쉬웠",
       "great", "good", "helpful", "friendly", "comfortable", "easy", "spotless",
       "clean", "quiet", "fine"]
NEG = ["좁", "아쉬", "고장", "불쾌", "퉁명", "곰팡이", "얼룩", "냄새", "머리카락", "벌레",
       "못 잤", "기다렸", "멀어", "낡", "오래된", "가려", "달라", "없", "안 돼", "안 나와",
       "안 고쳐", "별로", "긁혔", "들렸", "들려", "떠드", "더웠", "똑같",
       "다른 데", "rude", "smell", "overpriced", "small", "cold", "broken", "noisy"]
NEGATORS = ["않", "안 ", "not ", "n't"]

SPLIT = re.compile(r"[.!?]|,| 다만 | 그래도 |지만 | but |는데 |은데 |고 ")


def clauses(text):
    return [c.strip() for c in SPLIT.split(text) if c and c.strip()]


def polarity(clause, rating):
    low = clause.lower()
    pos = any(p in low for p in POS)
    neg = any(n in low for n in NEG)
    # "시끄럽지 않고" style: a negative word followed by a negator reads positive
    if neg and not pos and any(re.search(n_word + r"\S*\s*(않|안\b)", low)
                               for n_word in ["시끄"]):
        return "+"
    if pos and not neg:
        return "+"
    if neg and not pos:
        return "-"
    if rating is None:   # unrated (e.g. Naver) and no cue word: don't guess
        return None
    return "+" if rating >= 4 else "-"


# v2: words like "room"/"방" often just say WHERE something happened
# ("the room smelled", "방은 깨끗했지만"). Count them as the room aspect
# only when nothing more specific is mentioned in the same clause.
ROOM_GENERIC = ["방이", "방은", "객실", "room"]
# v2: a place named inside a noise complaint is the source of the noise,
# not a facilities complaint ("바비큐장에서 떠드는 소리").
SOURCE_OF_NOISE = {"facilities"}


def tag(text, rating):
    """Return {aspect: '+' or '-'} for one review. rating may be None (no star rating)."""
    out = {}
    for c in clauses(text):
        low = c.lower()
        found = [a for a in ASPECTS if any(k in low for k in KEYWORDS[a])]
        if "noise" in found:
            found = [a for a in found if a not in SOURCE_OF_NOISE]
        if not found and any(k in low for k in ROOM_GENERIC):
            found = ["room"]
        for asp in found:
            if asp not in out:
                pol = polarity(c, rating)
                if pol:
                    out[asp] = pol
    return out
