"""Collect public tender notices (나라장터) that can bring hotel business.

Uses the free data.go.kr Open API "조달청_나라장터 입찰공고정보서비스".
Since 2025 it also carries notices that agencies post on their own e-procurement
systems (국방전자조달, 한전 등), so one source covers most public tenders.

The API key is never stored in this repo. Give it as an environment variable:
  NARA_API_KEY=... python src/g2b.py --days 30
or run ./run_g2b.command on a Mac, which asks for it without showing it.

Output: data/g2b_notices.csv — only the public fields of each notice.
"""
import argparse
import csv
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://apis.data.go.kr/1230000/ad/BidPublicInfoService"
OPS = {"service": "getBidPblancListInfoServc"}     # 용역 (services): events, training, travel, lodging

# Region: the notice's agency or demand agency is in one of these
REGION_WORDS = ["세종", "대전", "충청북도", "충북", "청주", "충청남도", "충남", "천안", "아산", "공주", "오송"]
# Business a hotel can win or supply: rooms, meetings, catering, events
HOTEL_WORDS = ["숙박", "숙소", "호텔", "수련", "수학여행", "현장체험", "체험학습", "교육여행", "워크숍", "워크샵",
               "연수", "합숙", "세미나", "심포지엄", "학술", "컨퍼런스", "포럼", "회의", "행사", "대행",
               "연회", "만찬", "축제", "박람회", "캠프", "시상식", "총회", "설명회"]
EXCLUDE = ["공사", "청소", "경비", "시설관리", "유지보수", "소프트웨어", "시스템 구축", "인쇄", "급식", "폐기물"]


def fetch(key, op, start, end, page, rows=100):
    q = {"serviceKey": key, "pageNo": page, "numOfRows": rows, "inqryDiv": 1, "type": "json",
         "inqryBgnDt": start.strftime("%Y%m%d0000"), "inqryEndDt": end.strftime("%Y%m%d2359")}
    url = f"{BASE}/{OPS[op]}?" + urllib.parse.urlencode(q, safe="%")
    with urllib.request.urlopen(url, timeout=30) as r:
        body = json.loads(r.read().decode("utf-8"))
    b = body.get("response", {}).get("body", {})
    items = b.get("items") or []
    if isinstance(items, dict):
        items = items.get("item", [])
    return items, int(b.get("totalCount") or 0)


def relevant(it):
    title = it.get("bidNtceNm", "")
    orgs = (it.get("ntceInsttNm", "") or "") + " " + (it.get("dminsttNm", "") or "")
    if any(w in title for w in EXCLUDE):
        return None
    hit = [w for w in HOTEL_WORDS if w in title]
    if not hit or not any(w in orgs for w in REGION_WORDS):
        return None
    return hit


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=30, help="look back this many days")
    a = ap.parse_args()
    key = os.environ.get("NARA_API_KEY", "").strip()
    if not key:
        sys.exit("NARA_API_KEY is not set. Run ./run_g2b.command or set the variable.")

    end = datetime.now()
    begin = end - timedelta(days=a.days)
    out, seen = [], set()
    d = begin
    while d < end:                                 # the API caps each query at a short window
        d2 = min(d + timedelta(days=6), end)
        page, total = 1, None
        while True:
            try:
                items, total = fetch(key, "service", d, d2, page)
            except Exception as e:                 # noqa: BLE001
                print(f"  {d:%m/%d}-{d2:%m/%d} page {page}: {e}")
                break
            for it in items:
                k = (it.get("bidNtceNo"), it.get("bidNtceOrd"))
                hit = relevant(it)
                if hit and k not in seen:
                    seen.add(k)
                    out.append({
                        "posted": (it.get("bidNtceDt") or "")[:10], "notice_no": it.get("bidNtceNo"),
                        "org": it.get("ntceInsttNm"), "demand_org": it.get("dminsttNm"),
                        "title": it.get("bidNtceNm"), "deadline": (it.get("bidClseDt") or "")[:10],
                        "budget_krw": it.get("asignBdgtAmt") or it.get("presmptPrce") or "",
                        "keywords": "·".join(hit), "link": it.get("bidNtceDtlUrl") or "",
                    })
            if page * 100 >= (total or 0):
                break
            page += 1
            time.sleep(0.3)
        print(f"  {d:%m/%d}-{d2:%m/%d}: {total} notices scanned, {len(out)} kept so far")
        d = d2 + timedelta(days=1)

    path = os.path.join(HERE, "data", "g2b_notices.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["posted", "notice_no", "org", "demand_org", "title", "deadline",
                                          "budget_krw", "keywords", "link"])
        w.writeheader()
        w.writerows(sorted(out, key=lambda x: x["posted"], reverse=True))
    print(f"Saved {len(out)} hotel-relevant notices in the region → data/g2b_notices.csv")


if __name__ == "__main__":
    main()
