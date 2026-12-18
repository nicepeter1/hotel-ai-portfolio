"""Reviews to Revenue agent: tag -> rank -> draft -> queue for human approval.

Nothing is ever posted. The agent only writes a queue file; a manager
approves, edits or rejects each item with approve.py.

Usage:
  python src/agent.py                                  # data/sample_reviews.csv, rule tagger
  python src/agent.py --input my.csv --tagger llm
"""
import argparse
import csv
import json
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(__file__))
from tagger_rules import ASPECTS  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUEUE = os.path.join(HERE, "outbox", "review_queue.json")

LABEL_KO = {"cleanliness": "청결", "location": "위치", "room": "객실", "breakfast": "조식",
            "noise": "소음", "service": "서비스", "value": "가격 대비 만족", "facilities": "부대시설",
            "view": "전망", "checkin": "체크인"}

ACTION = {"cleanliness": "객실 점검 체크리스트에 욕실·침구 항목 추가, 하우스키핑 샘플 검수 주 2회",
          "location": "OTA 소개 문구에 교통·도보 안내 보강(역·정류장에서 오는 방법)",
          "room": "고장·노후 설비 목록화 후 수리 우선순위 지정",
          "breakfast": "조식 메뉴 요일별 로테이션, 마감 30분 전 보충 기준 설정",
          "noise": "소음 민원 객실 배정 기준 마련, 야간 바비큐장 이용 시간 안내",
          "service": "응대 스크립트 점검 및 불만 접수 후 처리 시간 기준 설정",
          "value": "가격 대비 포함 혜택을 OTA 소개 문구에 명확히 표기, 요금 재검토",
          "facilities": "주차·엘리베이터 등 시설 제약을 예약 전 안내 문구에 명시",
          "view": "객실 타입별 실제 전망 사진으로 OTA 사진 교체",
          "checkin": "체크인 전 객실 준비 완료 기준과 예약 확인 절차 점검"}

ACTION_EN = {"cleanliness": "Add bathroom and bedding checks to the room inspection list; spot-check housekeeping twice a week",
             "location": "Add clear directions from the nearest station and bus stop to the OTA listing",
             "room": "List broken or worn in-room items and set a repair order",
             "breakfast": "Rotate the breakfast menu by weekday; set a refill rule 30 minutes before closing",
             "noise": "Set a room-assignment rule for noise-sensitive guests; post quiet hours for the BBQ area",
             "service": "Review the response script and set a target time to resolve complaints",
             "value": "Show what is included in the rate on the OTA listing; review pricing",
             "facilities": "State parking and elevator limits before booking",
             "view": "Replace OTA photos with the real view for each room type",
             "checkin": "Check the room-ready standard before check-in and the booking confirmation steps"}

# Guardrails: these reviews need a manager to write the reply personally.
ESCALATE = {"보상·환불 요청": ["환불", "보상", "refund", "compensat"],
            "물적 피해": ["긁혔", "파손", "damage"],
            "개인정보": ["개인정보", "privacy"],
            "위생·안전": ["벌레", "곰팡이", "bug", "mold"]}


def flags(text):
    low = text.lower()
    return [name for name, words in ESCALATE.items() if any(w in low for w in words)]


def draft_reply(tags):
    neg = [LABEL_KO[a] for a, p in tags.items() if p == "-"]
    pos = [LABEL_KO[a] for a, p in tags.items() if p == "+"]
    parts = ["소중한 후기 남겨 주셔서 감사합니다."]
    if pos:
        parts.append(f"{', '.join(pos)} 부분을 좋게 봐 주셔서 기쁩니다.")
    if neg:
        parts.append(f"{', '.join(neg)} 부분에서 불편을 드려 죄송합니다. "
                     "말씀해 주신 내용은 담당 부서와 공유해 개선하겠습니다.")
    parts.append("다음 방문 때는 더 편안하게 머무르실 수 있도록 준비하겠습니다.")
    return " ".join(parts)


def rank(rows):
    """impact = share of reviews complaining × (overall avg − avg of complaining reviews)."""
    overall = sum(r["rating"] for r in rows) / len(rows)
    out = []
    for a in ASPECTS:
        neg = [r["rating"] for r in rows if r["tags"].get(a) == "-"]
        if neg:
            share = len(neg) / len(rows)
            gap = overall - sum(neg) / len(neg)
            out.append({"aspect": a, "complaints": len(neg), "share": round(share, 2),
                        "rating_gap": round(gap, 2), "impact": round(share * gap, 3),
                        "action": ACTION[a]})
    return sorted(out, key=lambda x: -x["impact"]), overall


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default=os.path.join(HERE, "data", "sample_reviews.csv"))
    ap.add_argument("--tagger", choices=["rules", "llm"], default="rules")
    ap.add_argument("--lang", choices=["ko", "en"], default="ko", help="language of the console summary")
    a = ap.parse_args()
    if a.tagger == "rules":
        from tagger_rules import tag
    else:
        from tagger_llm import tag

    with open(a.input, encoding="utf-8") as f:
        rows = [dict(r, rating=int(r["rating"])) for r in csv.DictReader(f)]
    for r in rows:
        r["tags"] = tag(r["text"], r["rating"])

    priorities, overall = rank(rows)
    queue = []
    for i, r in enumerate(rows, 1):
        if r["rating"] > 3 and "-" not in r["tags"].values():
            continue
        f = flags(r["text"])
        if not r["tags"]:
            f.append("태그 미검출(분석기가 주제를 찾지 못함)")
        queue.append({
            "id": i, "date": r.get("date", ""), "channel": r.get("channel", ""),
            "rating": r["rating"], "review": r["text"], "tags": r["tags"],
            "flags": f,
            "draft": None if f else draft_reply(r["tags"]),
            "status": "escalated" if f else "pending",
            "note": ("매니저가 직접 작성해야 함: " + ", ".join(f)) if f else "",
        })

    os.makedirs(os.path.dirname(QUEUE), exist_ok=True)
    with open(QUEUE, "w", encoding="utf-8") as fp:
        json.dump({"created": str(date.today()), "tagger": a.tagger,
                   "average_rating": round(overall, 2), "priorities": priorities,
                   "items": queue}, fp, ensure_ascii=False, indent=2)

    print(f"Reviews: {len(rows)} · average rating {overall:.2f}")
    print("\nFix first (by revenue impact):")
    for p in priorities[:5]:
        name = p["aspect"] if a.lang == "en" else LABEL_KO[p["aspect"]]
        act = ACTION_EN[p["aspect"]] if a.lang == "en" else p["action"]
        print(f"  {name:<12} complaints {p['complaints']}  impact {p['impact']:.3f}  → {act}")
    pend = sum(q["status"] == "pending" for q in queue)
    esc = sum(q["status"] == "escalated" for q in queue)
    print(f"\nQueue: {pend} reply drafts waiting for approval, {esc} escalated to a manager.")
    print("Next: python src/approve.py list")


if __name__ == "__main__":
    main()
