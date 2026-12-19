"""Reviews to Revenue agent: tag -> rank -> draft -> queue for human approval.

Nothing is ever posted. The agent only writes a queue file; a manager
approves, edits or rejects each item with approve.py.

Usage:
  python src/agent.py                                  # 8-channel sample, rule tagger
  python src/agent.py --input my.csv --tagger llm
  python src/agent.py --channel global_ota             # one group (domestic_ota, global_ota, search_maps)
  python src/agent.py --channel agoda                  # or one channel

Input CSV columns: channel, rating, date, text (+ optional scale).
Ratings stay on each channel's own scale in the file; the agent converts them
to a 5-point scale. Naver has no star rating: leave it blank.
"""
import argparse
import csv
import json
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(__file__))
from tagger_rules import ASPECTS  # noqa: E402
import channels as ch  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUEUE = os.path.join(HERE, "outbox", "review_queue.json")
REPORT = os.path.join(HERE, "outbox", "channel_report.md")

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
    """impact = share of reviews complaining × (overall avg − avg of complaining reviews).
    Ratings are on a 5-point scale; unrated reviews (Naver) count in the share
    but not in the averages."""
    rated = [r["norm"] for r in rows if r["norm"] is not None]
    overall = sum(rated) / len(rated) if rated else 0
    out = []
    for a in ASPECTS:
        neg_rows = [r for r in rows if r["tags"].get(a) == "-"]
        if not neg_rows:
            continue
        neg = [r["norm"] for r in neg_rows if r["norm"] is not None]
        share = len(neg_rows) / len(rows)
        gap = max(0.0, overall - sum(neg) / len(neg)) if neg else 0.0
        by_ch = {}
        for r in neg_rows:
            by_ch[r["channel_id"]] = by_ch.get(r["channel_id"], 0) + 1
        out.append({"aspect": a, "complaints": len(neg_rows), "share": round(share, 2),
                    "rating_gap": round(gap, 2), "impact": round(share * gap, 3),
                    "channels": dict(sorted(by_ch.items(), key=lambda kv: -kv[1])),
                    "action": ACTION[a]})
    return sorted(out, key=lambda x: (-x["impact"], -x["complaints"])), overall


def channel_report(rows, lang):
    L = (lambda a: a) if lang == "en" else (lambda a: LABEL_KO[a])
    summ = ch.channel_summary(rows)
    lines = ["# Channel highlights | 채널별 하이라이트", "",
             "Ratings converted to a 5-point scale. Naver has no star rating. All data is fictional.", ""]
    for gid, g in ch.GROUPS.items():
        ids = [c for c in ch.ordered(summ) if ch.group(c) == gid]
        if not ids:
            continue
        lines += [f"## {g['ko']} | {g['en']}", "",
                  "| Channel | Reviews | Avg (native) | Avg /5 | Top praise | Top complaint |",
                  "|---|---|---|---|---|---|"]
        for c in ids:
            x = summ[c]
            sc = ch.scale(c)
            nat = f"{x['avg_native']}/{sc}" if x["avg_native"] is not None else "—"
            n5 = x["avg_norm"] if x["avg_norm"] is not None else "—"
            tp = f"{L(x['top_praise']['aspect'])} ({x['top_praise']['count']})" if x["top_praise"] else "—"
            tc = f"{L(x['top_complaint']['aspect'])} ({x['top_complaint']['count']})" if x["top_complaint"] else "—"
            lines.append(f"| {ch.name(c, lang)} | {x['n']} | {nat} | {n5} | {tp} | {tc} |")
        lines.append("")
    m = ch.net_matrix(rows, ASPECTS)
    cols = ch.ordered(summ)
    lines += ["## Channel × aspect (positive − negative mentions)", "",
              "| Aspect | " + " | ".join(ch.name(c, lang) for c in cols) + " |",
              "|---|" + "---|" * len(cols)]
    for a in ASPECTS:
        if not m[a]:
            continue
        cells = [(f"+{m[a][c]}" if m[a][c] > 0 else str(m[a][c])) if c in m[a] else "" for c in cols]
        lines.append(f"| {L(a)} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n", summ


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default=os.path.join(HERE, "data", "sample_reviews_multichannel.csv"))
    ap.add_argument("--channel", default=None, help="a channel id (agoda) or group (global_ota); default all")
    ap.add_argument("--tagger", choices=["rules", "llm"], default="rules")
    ap.add_argument("--lang", choices=["ko", "en"], default="ko", help="language of the console summary")
    a = ap.parse_args()
    if a.tagger == "rules":
        from tagger_rules import tag
    else:
        from tagger_llm import tag

    with open(a.input, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["channel_id"] = ch.channel_id(r.get("channel"))
        r["norm"] = ch.normalize(r.get("rating"), r["channel_id"], r.get("scale"))
    rows = [r for r in rows if ch.in_scope(r, a.channel)]
    if not rows:
        sys.exit(f"No reviews for channel '{a.channel}'.")
    for r in rows:
        # the rating is only a tie-breaker for the tagger; unrated reviews pass None (no guess)
        r["tags"] = tag(r["text"], round(r["norm"]) if r["norm"] is not None else None)

    priorities, overall = rank(rows)
    queue = []
    for i, r in enumerate(rows, 1):
        low = r["norm"] is not None and r["norm"] <= 3
        if not low and "-" not in r["tags"].values():
            continue
        f = flags(r["text"])
        if not r["tags"]:
            f.append("태그 미검출(분석기가 주제를 찾지 못함)")
        queue.append({
            "id": i, "date": r.get("date", ""), "channel": ch.name(r["channel_id"], "en"),
            "channel_id": r["channel_id"], "rating": r.get("rating") or None,
            "scale": ch.scale(r["channel_id"], r.get("scale")) if r["norm"] is not None else None,
            "rating_5": r["norm"], "review": r["text"], "tags": r["tags"],
            "flags": f,
            "draft": None if f else draft_reply(r["tags"]),
            "status": "escalated" if f else "pending",
            "note": ("매니저가 직접 작성해야 함: " + ", ".join(f)) if f else "",
        })

    os.makedirs(os.path.dirname(QUEUE), exist_ok=True)
    with open(QUEUE, "w", encoding="utf-8") as fp:
        json.dump({"created": str(date.today()), "tagger": a.tagger, "scope": a.channel or "all",
                   "average_rating": round(overall, 2), "priorities": priorities,
                   "items": queue}, fp, ensure_ascii=False, indent=2)

    report, summ = channel_report(rows, a.lang)
    with open(REPORT, "w", encoding="utf-8") as fp:
        fp.write(report)

    print(f"Reviews: {len(rows)} · {len(summ)} channels · average rating {overall:.2f}/5")
    print("\nBy channel (top praise / top complaint):")
    lab = (lambda x: x) if a.lang == "en" else (lambda x: LABEL_KO[x])
    for c in ch.ordered(summ):
        x = summ[c]
        avg = f"{x['avg_norm']:.1f}/5" if x["avg_norm"] is not None else "no rating"
        tp = lab(x["top_praise"]["aspect"]) if x["top_praise"] else "-"
        tc = lab(x["top_complaint"]["aspect"]) if x["top_complaint"] else "-"
        print(f"  {ch.name(c, a.lang):<12} {x['n']:>2} reviews  {avg:<9}  + {tp:<14} - {tc}")
    print("\nFix first (by revenue impact):")
    for p in priorities[:5]:
        name = p["aspect"] if a.lang == "en" else LABEL_KO[p["aspect"]]
        act = ACTION_EN[p["aspect"]] if a.lang == "en" else p["action"]
        src = ", ".join(f"{ch.name(c, a.lang)} {n}" for c, n in list(p["channels"].items())[:3])
        print(f"  {name:<12} complaints {p['complaints']}  impact {p['impact']:.3f}  [{src}]  → {act}")
    pend = sum(q["status"] == "pending" for q in queue)
    esc = sum(q["status"] == "escalated" for q in queue)
    print(f"\nQueue: {pend} reply drafts waiting for approval, {esc} escalated to a manager.")
    print(f"Channel report: {os.path.relpath(REPORT, HERE)}")
    print("Next: python src/approve.py list")


if __name__ == "__main__":
    main()
