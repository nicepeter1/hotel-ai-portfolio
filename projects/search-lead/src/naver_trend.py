"""Naver DataLab search trend for Jeju (monthly, 2016-01 ~ 2026-11).
Keys are typed here and never saved or printed.
v3: finds what the API accepts, then fetches one topic per request (YoY analysis is scale-free),
splitting long periods into overlapping windows and stitching them when needed."""
import json, getpass, urllib.request, urllib.error, csv, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
LOG = os.path.join(HERE, "naver_log.txt")
TOPICS = [
    ("stay",    ["제주 숙소", "제주 호텔", "제주도 숙소", "제주도 호텔"]),
    ("flight",  ["제주 항공권", "제주도 항공권", "제주 비행기표"]),
    ("trip",    ["제주 여행", "제주도 여행"]),
    ("rentcar", ["제주 렌트카", "제주도 렌트카"]),
    ("anchor_weather", ["날씨"]),
]
START, END = (2016, 1), (2026, 11)

def log(msg):
    with open(LOG, "a", encoding="utf-8") as f: f.write(time.strftime("%H:%M:%S ") + msg + "\n")

print("네이버 키 종류를 고르세요:  1) API HUB (2026년 7월 이후 발급)   2) 개발자센터 (기존 키)")
kind = input("번호 입력 (1 또는 2): ").strip()
kid = getpass.getpass("Client ID (입력해도 화면에 안 보여요): ").strip()
sec = getpass.getpass("Client Secret (입력해도 화면에 안 보여요): ").strip()
if kind == "2":
    url = "https://openapi.naver.com/v1/datalab/search"
    headers = {"X-Naver-Client-Id": kid, "X-Naver-Client-Secret": sec}
else:
    url = "https://naverapihub.apigw.ntruss.com/search-trend/v1/search"
    headers = {"X-NCP-APIGW-API-KEY-ID": kid, "X-NCP-APIGW-API-KEY": sec}
headers["Content-Type"] = "application/json"

def ym(y, m): return f"{y:04d}-{m:02d}"
def last_day(y, m):
    import calendar; return calendar.monthrange(y, m)[1]
def add_m(y, m, k):
    t = y * 12 + (m - 1) + k; return t // 12, t % 12 + 1

def call(name, kws, s, e):
    body = {"startDate": f"{ym(*s)}-01", "endDate": f"{ym(*e)}-{last_day(*e):02d}", "timeUnit": "month",
            "keywordGroups": [{"groupName": name, "keywords": kws}]}
    req = urllib.request.Request(url, data=json.dumps(body, ensure_ascii=False).encode(), headers=headers, method="POST")
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                res = json.loads(r.read().decode())
            return {p["period"][:7]: p["ratio"] for p in res["results"][0]["data"]}
        except urllib.error.HTTPError as ex:
            err = f"{ex.code} {ex.read().decode()[:200]}"
            log(f"FAIL {name} kws={len(kws)} {ym(*s)}~{ym(*e)}: {err}")
            time.sleep(1.0)
        except Exception as ex:
            log(f"ERR {name}: {ex}"); time.sleep(1.0)
    return None

def windows(span):
    """overlapping windows of `span` months (overlap 6 months or half), covering START..END"""
    out, s, ov = [], START, max(2, min(6, span // 2))
    while True:
        e = add_m(*s, span - 1)
        if (e[0] * 12 + e[1]) >= (END[0] * 12 + END[1]):
            out.append((s, END)); break
        out.append((s, e)); s = add_m(*e, -(ov - 1))
    return out

def fetch(name, kws):
    for span in (131, 60, 36, 24, 12, 6):
        parts, ok = [], True
        for s, e in windows(span):
            d = call(name, kws, s, e)
            if d is None: ok = False; break
            parts.append(d); time.sleep(0.3)
        if not ok: continue
        data = dict(parts[0])
        for p in parts[1:]:
            ov = [m for m in p if m in data]
            a = sum(data[m] for m in ov); b = sum(p[m] for m in ov)
            k = a / b if b else 1.0
            for m in p:
                if m not in data: data[m] = p[m] * k
        return data, span
    return None, None

print("\n검색량을 받아 오는 중이에요 (1~2분 걸릴 수 있어요)...")
series, info = {}, {}
for name, kws in TOPICS:
    d, span = fetch(name, kws)
    used = kws
    if d is None and len(kws) > 1:              # fall back to the main keyword only
        d, span = fetch(name, kws[:1]); used = kws[:1]
    if d is None:
        print(f"  {name}: 실패 (naver_log.txt 참고)"); continue
    series[name] = d; info[name] = {"keywords": used, "window_months": span}
    print(f"  {name}: OK ({len(d)}개월, 구간 {span}개월{' 이어 붙임' if span < 131 else ''}, 검색어 {len(used)}개)")

if not series:
    print("\n모두 실패했어요. naver_log.txt 내용을 채팅에 보여 주세요 (키는 안 들어 있어요)."); sys.exit(1)

cols = [t[0] for t in TOPICS if t[0] in series]
months = sorted(set().union(*[set(series[c]) for c in cols]))
path = os.path.join(HERE, "naver_trend_jeju_monthly.csv")
with open(path, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["month"] + cols)
    for m in months: w.writerow([m] + [round(series[c].get(m, 0), 4) for c in cols])
json.dump({"topics": info, "endpoint": url.split("/")[2],
           "note": "one topic per request; each column has its own scale (max=100 within its window chain)"},
          open(os.path.join(HERE, "naver_request_info.json"), "w"), ensure_ascii=False, indent=1)
print(f"\n완료! {len(months)}개월 × {len(cols)}개 주제 저장")
print("채팅에 '끝났어'라고 알려 주세요.")
