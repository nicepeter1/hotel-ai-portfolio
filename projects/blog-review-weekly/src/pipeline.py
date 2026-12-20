"""Weekly blog review report: schedule -> relevance -> date window -> privacy mask -> classify -> email.

Runs on synthetic data only (see generate.py). The production version collects posts
with a search API on the user's own laptop; here the collection step is replaced by data/posts.json.
"""
import json, re, html
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRAND, PLACE = "하버앤파인", "가람"
HOLIDAYS = {date(2026, 12, 25): "성탄절", date(2027, 1, 1): "신정"}
DOW = "월화수목금토일"

# ---------- 1. schedule: Friday, moved earlier over holidays ----------
def send_day(friday):
    d = friday
    while d in HOLIDAYS or d.weekday() >= 5:
        d -= timedelta(days=1)
    return d

def window_for(friday):
    send = send_day(friday)
    prev = send_day(friday - timedelta(days=7))
    return send, prev + timedelta(days=1), send - timedelta(days=1)

# ---------- 2. relevance: brand and place close together ----------
NEAR = re.compile(rf"{BRAND}.{{0,6}}{PLACE}|{PLACE}.{{0,6}}{BRAND}")
def relevant(post):
    return bool(NEAR.search(post["body"]))

# ---------- 3. privacy: phone numbers and blogger nicknames ----------
PHONE = re.compile(r"01\d-?\d{3,4}-?\d{4}")
def mask_text(t):
    return PHONE.sub("010-****-****", t)
def mask_nick(n):
    return n[:2] + "*" * max(2, len(n) - 2)

# ---------- 4. classify each sentence ----------
CATS = [  # order matters: first match wins
    ("와인바", ["와인", "소믈리에", "코르크"]),
    ("조식", ["조식", "아침 뷔페", "뷔페", "오믈렛"]),
    ("런치", ["런치", "점심"]),
    ("디너", ["디너", "저녁"]),
    ("카페·라운지", ["라운지", "라떼", "카페"]),
    ("객실", ["객실", "침구", "욕실", "방음", "수압", "뷰"]),
    ("부대시설", ["피트니스", "주차", "수영장"]),
    ("서비스", ["직원", "체크인", "프런트", "친절"]),
]
NEG = ["아쉬", "불편", "비싸", "비쌌", "늦게", "시끄", "기다렸", "부족", "약해", "좁았", "어려웠", "별로", "안 왔", "커서"]
POS = ["맛있", "좋", "만족", "최고", "친절", "깔끔", "푹", "다양", "편했", "어울렸", "괜찮", "예뻐", "딱", "아깝지 않"]

def classify(sentence):
    cat = next((c for c, kws in CATS if any(k in sentence for k in kws)), None)
    if not cat:
        return None
    n, p = sum(k in sentence for k in NEG), sum(k in sentence for k in POS)
    if n == p == 0:
        return None
    return cat, ("neg" if n >= p else "pos")

def sentences(body):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", body) if s.strip()]

# ---------- run ----------
def run(friday=date(2026, 12, 25)):
    posts = json.loads((ROOT / "data" / "posts.json").read_text())
    send, start, end = window_for(friday)
    kept, dropped = [], Counter()
    for p in posts:
        d = date.fromisoformat(p["date"])
        if not relevant(p):
            dropped["무관한 글(다른 지점·다른 업체)"] += 1; continue
        if not (start <= d <= end):
            dropped["기간 밖"] += 1; continue
        kept.append(p)
    opinions = []
    for p in kept:
        for s in sentences(mask_text(p["body"])):
            r = classify(s)
            if r:
                opinions.append({"post": p["id"], "date": p["date"], "url": p["url"],
                                 "author": mask_nick(p["author"]), "category": r[0], "polarity": r[1], "text": s})
    return dict(send=send, start=start, end=end, posts=posts, kept=kept, dropped=dropped, opinions=opinions)

# ---------- evaluation against gold labels ----------
def evaluate(res):
    posts = res["posts"]
    tp = sum(relevant(p) and p["gold_relevant"] for p in posts)
    fp = sum(relevant(p) and not p["gold_relevant"] for p in posts)
    fn = sum((not relevant(p)) and p["gold_relevant"] for p in posts)
    gold = [(p["id"], g) for p in res["kept"] for g in p["gold"]]
    pred = {(o["post"], o["text"]): o for o in res["opinions"]}
    right, wrong_cat, wrong_pol, missed, rows = 0, 0, 0, 0, []
    for pid, g in gold:
        o = pred.get((pid, g["text"]))
        if not o:
            missed += 1; rows.append(("놓침", g, None)); continue
        if o["category"] != g["category"]:
            wrong_cat += 1; rows.append(("구분 틀림", g, o))
        elif o["polarity"] != g["polarity"]:
            wrong_pol += 1; rows.append(("긍·부정 틀림", g, o))
        else:
            right += 1
    gold_texts = {(pid, g["text"]) for pid, g in gold}
    extra = [o for k, o in pred.items() if k not in gold_texts]
    return dict(rel_tp=tp, rel_fp=fp, rel_fn=fn, n=len(gold), right=right, wrong_cat=wrong_cat,
                wrong_pol=wrong_pol, missed=missed, extra=extra, rows=rows)

# ---------- email ----------
ORDER = [c for c, _ in CATS]
ORDER = ["조식", "런치", "디너", "객실", "카페·라운지", "와인바", "부대시설", "서비스"]

def md(d):
    return f"{d.month}/{d.day}({DOW[d.weekday()]})"

def build_email(res):
    ops, send = res["opinions"], res["send"]
    by = defaultdict(lambda: {"pos": [], "neg": []})
    for o in ops:
        by[o["category"]][o["polarity"]].append(o)
    npos = sum(o["polarity"] == "pos" for o in ops); nneg = len(ops) - npos
    top_pos = max(by, key=lambda c: len(by[c]["pos"]))
    top_neg = max(by, key=lambda c: len(by[c]["neg"]))
    shifted = ""
    fri = send + timedelta(days=(4 - send.weekday()) % 7)
    if fri != send and fri in HOLIDAYS:
        shifted = f'<div class="shift">📅 {md(fri)} {HOLIDAYS[fri]}로 하루 앞당겨 발송합니다.</div>'
    drop = " · ".join(f"{k} {v}건" for k, v in res["dropped"].items())
    sec = []
    for c in ORDER:
        if c not in by:
            sec.append(f'<div class="cat"><h3>{c}</h3><p class="none">이번 주 언급 없음</p></div>'); continue
        items = ""
        for pol, icon in (("pos", "👍"), ("neg", "🔧")):
            groups = defaultdict(list)  # same point raised by several posts -> one line with a count
            for o in by[c][pol]:
                groups[o["text"]].append(o)
            for text, g in sorted(groups.items(), key=lambda kv: -len(kv[1])):
                cnt = f'<b class="cnt">{len(g)}건</b> ' if len(g) > 1 else ""
                links = " ".join(f'<a href="{o["url"]}">원문{i+1 if len(g) > 1 else ""}</a>' for i, o in enumerate(g))
                who = f'{g[0]["author"]} · {g[0]["date"][5:].replace("-", "/")}' + (f" 외 {len(g)-1}" if len(g) > 1 else "")
                items += f'<li class="{pol}"><span class="ic">{icon}</span>{cnt}{html.escape(text)} {links} <span class="by">{who}</span></li>'
        sec.append(f'<div class="cat"><h3>{c} <small>👍 {len(by[c]["pos"])} · 🔧 {len(by[c]["neg"])}</small></h3><ul>{items}</ul></div>')
    return f"""<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8">
<title>주간 블로그 후기 리포트 (가상 데이터)</title><style>
body{{margin:0;background:#eef0f3;font-family:'Malgun Gothic','Noto Sans CJK KR',sans-serif;color:#1f2430}}
.mail{{max-width:760px;margin:24px auto;background:#fff;border-radius:10px;overflow:hidden;box-shadow:0 1px 4px #0002}}
.hdr{{background:#173a5e;color:#fff;padding:18px 24px}} .hdr .sub{{opacity:.8;font-size:13px;margin-top:4px}}
.tag{{display:inline-block;background:#f2b84b;color:#1f2430;font-weight:700;font-size:12px;padding:2px 8px;border-radius:4px;margin-right:6px}}
h1{{font-size:19px;margin:6px 0 0}} .body{{padding:18px 24px}}
.shift{{background:#fff6e0;border-left:4px solid #f2b84b;padding:8px 12px;font-size:14px;margin-bottom:12px}}
.sum{{display:flex;gap:10px;margin-bottom:6px}} .k{{flex:1;background:#f5f7fa;border-radius:8px;padding:10px;text-align:center}}
.k b{{display:block;font-size:22px}} .k span{{font-size:12px;color:#5b6270}}
.key{{font-size:14px;margin:12px 0;line-height:1.6}} .drop{{font-size:12px;color:#6b7280;margin-bottom:8px}}
.cat{{border-top:1px solid #e5e7eb;padding:10px 0}} h3{{font-size:15px;margin:2px 0 6px}} h3 small{{font-weight:400;color:#6b7280;font-size:12px}}
ul{{list-style:none;margin:0;padding:0}} li{{font-size:13.5px;line-height:1.55;padding:3px 0 3px 26px;position:relative}}
.ic{{position:absolute;left:0}} li.neg{{color:#7a2e1f}} a{{color:#1d5fa8;font-size:12px}} .by{{color:#9ca3af;font-size:11.5px}}
b.cnt{{background:#eef2f7;color:#173a5e;border-radius:4px;padding:0 5px;font-size:12px}} .none{{color:#9ca3af;font-size:13px;margin:0}} .ft{{background:#f5f7fa;padding:12px 24px;font-size:11.5px;color:#6b7280;line-height:1.6}}
</style></head><body><div class="mail">
<div class="hdr"><span class="tag">가상 데이터</span><span class="tag" style="background:#9fd3c7">자동 발송</span>
<h1>[하버앤파인 가람] 네이버 블로그 주간 후기 {md(res['start'])}~{md(res['end'])}</h1>
<div class="sub">받는 사람: 세일즈·마케팅 팀 · 발송 {md(send)} 09:00</div></div>
<div class="body">{shifted}
<div class="sum"><div class="k"><b>{len(res['kept'])}</b><span>관련 후기</span></div>
<div class="k"><b>{npos}</b><span>👍 긍정 의견</span></div><div class="k"><b>{nneg}</b><span>🔧 개선 의견</span></div></div>
<div class="key">가장 많이 칭찬받은 곳: <b>{top_pos}</b> ({len(by[top_pos]['pos'])}건)<br>가장 많이 나온 개선점: <b>{top_neg}</b> ({len(by[top_neg]['neg'])}건)</div>
<div class="drop">자동 제외: {drop} · 전화번호·작성자 닉네임은 가려서 표시</div>
{''.join(sec)}</div>
<div class="ft">모든 호텔명·후기·링크는 가상 데이터입니다. All hotel names, reviews and links are fictional.</div>
</div></body></html>"""

def write_eval(ev):
    L = ["# Evaluation (synthetic gold labels)", "",
         f"- Relevance filter: {ev['rel_tp']} kept correctly, {ev['rel_fp']} off-topic kept, {ev['rel_fn']} relevant dropped",
         f"- Opinions in the window: {ev['n']}",
         f"- Fully correct (category + positive/improvement): {ev['right']}/{ev['n']} ({ev['right']/ev['n']:.0%})",
         f"- Wrong category: {ev['wrong_cat']} · wrong polarity: {ev['wrong_pol']} · missed: {ev['missed']}",
         f"- Extra opinions not in gold: {len(ev['extra'])}", "", "## Errors", "",
         "| Type | Sentence | Gold | Predicted |", "|---|---|---|---|"]
    for t, g, o in ev["rows"]:
        L.append(f"| {t} | {g['text']} | {g['category']}/{g['polarity']} | " + (f"{o['category']}/{o['polarity']}" if o else "-") + " |")
    for o in ev["extra"]:
        L.append(f"| 추가 | {o['text']} | - | {o['category']}/{o['polarity']} |")
    return "\n".join(L) + "\n"

if __name__ == "__main__":
    res = run()
    ev = evaluate(res)
    (ROOT / "outbox").mkdir(exist_ok=True); (ROOT / "reports").mkdir(exist_ok=True)
    (ROOT / "outbox" / "email_keyword_baseline.html").write_text(build_email(res))
    (ROOT / "reports" / "eval.md").write_text(write_eval(ev))
    print("send", res["send"], "window", res["start"], res["end"], "kept", len(res["kept"]), "dropped", dict(res["dropped"]))
    print({k: v for k, v in ev.items() if k not in ("rows", "extra")}, "extra", len(ev["extra"]))
    for t, g, o in ev["rows"]:
        print(t, g["text"], g["category"], g["polarity"], o and (o["category"], o["polarity"]))
    for o in ev["extra"]:
        print("extra", o["text"], o["category"], o["polarity"])
