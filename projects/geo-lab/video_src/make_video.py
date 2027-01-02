"""GEO Lab No.04 process video, 4:5 (1080x1350), Korean and English versions.

Every number and every AI answer shown comes from ../data/results.json and runs.csv.
Usage: python make_video.py ko|en [still <scene> <t>]
"""
import sys, os, json, csv, subprocess, math, collections
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1350, 30
REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
BG, INK, MUTED, CARD, BORDER = (247, 247, 245), (25, 25, 25), (102, 102, 102), (255, 255, 255), (226, 226, 222)
BLUE, GRAY, TEAL, ACC = (37, 125, 224), (180, 180, 176), (23, 58, 94), (242, 184, 75)
GREEN, RED, PALE = (0, 138, 23), (194, 59, 60), (236, 236, 233)

LAB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, LAB + "/src")
from world import HOTELS, QUESTIONS, TARGETS, pages_before  # noqa: E402

RES = json.load(open(LAB + "/data/results.json"))["results"]
RUNS = list(csv.DictReader(open(LAB + "/data/runs.csv")))
_F = {}


def F(size, bold=False):
    k = (size, bold)
    if k not in _F:
        _F[k] = ImageFont.truetype(BOLD if bold else REG, size, index=1)
    return _F[k]


def ease(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def seg(t, a, b):
    """progress 0..1 of t within [a, b]"""
    return ease((t - a) / (b - a)) if b > a else float(t >= a)


def mix(c1, c2, a):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * a) for i in range(3))


def common_answer(cond, qid):
    c = collections.Counter(r["organic"] for r in RUNS if r["condition"] == cond and r["qid"] == qid)
    return c.most_common(1)[0][0].split("|")


def pct(v):
    return f"{round(v * 100)}%"


# ---------------------------------------------------------------- text
TXT = {
    "ko": dict(
        tag="[WK- Commercial AI Project No.04 | 주말-커머셜 AI 프로젝트 No.04]",
        title1="AI에게 물으면,", title2="우리 호텔이 나올까?", sub="GEO Lab · AI 검색 노출 실험",
        s2h="가상 세계 만들기", s2s="실존하지 않는 호텔 15곳과 그 호텔들의 웹페이지",
        cities=[("seoul", "서울 · 출장"), ("jeju", "제주 · 가족"), ("busan", "부산 · 커플")],
        target="타깃", s2n=["호텔 15곳", "웹페이지 38개", "손님 질문 30개"],
        s2foot="타깃 3곳은 실제로 좋은 호텔이지만, 온라인 정보는 부실하게 설정",
        s3h="① 몇 개에서 추천될까?", s3s="손님이 AI에게 묻는다", q="q24", ai="AI 답변",
        missing="답변에 없음", grid="질문 30개 · 개선 전", won="추천된 질문",
        s3foot="대표 질문엔 나오지만, 구체적인 질문에선 빠진다",
        s4h="② 왜 빠질까?", s4s="AI가 읽은 해움 스테이의 페이지",
        official="공식 홈페이지", ota="OTA",
        off_txt="Where the tide writes poetry. Moments made for two, above the lights of Busan.",
        off_tag="‘오션뷰’, ‘욕조’라는 사실이 없음", ota_txt="Standard Double, city view.",
        ota_tag="실제는 오션뷰 → 채널끼리 정보 충돌", rule="근거가 없거나 엇갈리면, AI는 추천하지 않는다",
        m1="채널마다 정보가 다름", m2="사실이 안 적혀 있음", s4foot="추천돼도 틀린 정보: 제주 리조트 답변의 {w}",
        s5h="③ 고치면 오를까?", s5s="AI 추천 점유율 · 조건별 900개 답변",
        bars=[("before", "개선 전"), ("schema", "구조화 데이터만"), ("faq", "FAQ만"), ("consistency", "OTA 정보 일관성만"), ("all", "세 가지 모두")],
        again="같은 질문, 개선 후", first="1순위 추천", s5foot="세 가지를 모두 고치자, 갖춘 조건의 질문에서는 모두 추천",
        l_h="실제 LLM 교차 검증", l_s="Claude에게 손님 질문 120개 · 실제 실행 화면 (77배속)",
        l_c1="LLM 답변 속 추천 점유율", l_c2="샌드박스와 추천 여부 일치",
        l_foot="개선 전 LLM은 ‘겨울엔 수영장 폐쇄, 유료 주차’라는 OTA의 옛 정보를 손님에게 그대로 전달",
        e1="가장 먼저 할 일은 새 콘텐츠가 아니라", e2="OTA에 남은 틀린 정보 정리", e3="광고·OTA 앱 자리는 전후 모두 0%",
        e4="RAG 기반 AI 검색 샌드박스 4,500개 답변 + 실제 LLM 120개 답변 · 방향과 우선순위를 본 실험",
    ),
    "en": dict(
        tag="[WK- Commercial AI Project No.04 | Weekend Commercial AI Project No.04]",
        title1="Ask an AI.", title2="Does your hotel show up?", sub="GEO Lab · AI search visibility test",
        s2h="Build a synthetic world", s2s="15 hotels that don't exist, and their web pages",
        cities=[("seoul", "Seoul · business"), ("jeju", "Jeju · family"), ("busan", "Busan · couples")],
        target="target", s2n=["15 hotels", "38 web pages", "30 guest questions"],
        s2foot="The 3 targets are good hotels with weak information online",
        s3h="① How often are they named?", s3s="A guest asks an AI", q="q26", ai="AI answer",
        missing="not in the answer", grid="30 questions · before", won="questions named",
        s3foot="Found on generic questions, missing on specific ones",
        s4h="② Why are they missed?", s4s="What the AI read about Haeum Stay",
        official="Official site", ota="OTA",
        off_txt="Where the tide writes poetry. Moments made for two, above the lights of Busan.",
        off_tag="Never says ocean view or bathtub", ota_txt="Standard Double, city view.",
        ota_tag="Really ocean view → channels disagree", rule="No evidence, or conflicting evidence: the AI won't recommend",
        m1="Channels disagree", m2="Fact never stated", s4foot="Even when named, wrong facts: {w} of the Jeju resort's answers",
        s5h="③ Do fixes help?", s5s="Share of AI Voice · 900 answers per condition",
        bars=[("before", "Before"), ("schema", "Schema only"), ("faq", "FAQ only"), ("consistency", "OTA consistency only"), ("all", "All three")],
        again="Same question, after fixes", first="named first", s5foot="With all three fixes: named for every question it truly fits",
        l_h="Real-LLM cross-check", l_s="120 guest questions to Claude · real run, 77× speed",
        l_c1="Target share in LLM answers", l_c2="Agreement with the sandbox",
        l_foot="Before the fixes, the LLM told guests ‘pool closed in winter, paid parking’ from outdated OTA info",
        e1="The first fix isn't new content.", e2="It's cleaning up wrong OTA info.", e3="Ad slots and OTA cards: 0% before and after",
        e4="4,500 sandbox answers + 120 real-LLM answers · direction and priority, not ChatGPT's numbers",
    ),
}


# ---------------------------------------------------------------- drawing helpers
def ctext(d, y, s, f, fill):
    d.text(((W - d.textlength(s, font=f)) / 2, y), s, font=f, fill=fill)


def wrap(d, s, f, width):
    out, cur = [], ""
    for w in s.split(" "):
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= width:
            cur = t
        else:
            out.append(cur)
            cur = w
    out.append(cur)
    return out


ME = {"ko": "전유석 (Yousok Joun)", "en": "Peter (Yousok) Joun"}
LI = "linkedin.com/in/nicepeter"


def credit(d, L, a=1.0):
    s = f"{ME[L]} · {LI}"
    f = F(22, True)
    d.text((W - 70 - d.textlength(s, font=f), 64), s, font=f, fill=mix(BG, MUTED, a))


def header(d, L, h, s, a=1.0):
    d.text((70, 60), "GEO Lab · No.04", font=F(26, True), fill=mix(BG, MUTED, a))
    credit(d, L, a)
    d.text((70, 100), h, font=F(56, True), fill=mix(BG, INK, a))
    d.text((72, 182), s, font=F(30), fill=mix(BG, MUTED, a))


def footer(d, s, a):
    if a <= 0:
        return
    f = F(32, True)
    lines = wrap(d, s, f, W - 140)
    y = H - 70 - 46 * len(lines)
    d.rounded_rectangle((50, y - 24, W - 50, H - 50), 18, fill=mix(BG, TEAL, a))
    for ln in lines:
        ctext(d, y, ln, f, mix(TEAL, (255, 255, 255), a))
        y += 46


def card(d, box, a=1.0, border=BORDER, width=2):
    d.rounded_rectangle(box, 18, fill=mix(BG, CARD, a), outline=mix(BG, border, a), width=width)


# ---------------------------------------------------------------- scenes
def s_title(L, t, dur):
    T = TXT[L]
    im = Image.new("RGB", (W, H), TEAL)
    d = ImageDraw.Draw(im)
    a = seg(t, 0.2, 1.0)
    f = F(27, True)
    tw = d.textlength(T["tag"], font=f)
    x0 = (W - tw) / 2 - 18
    d.rounded_rectangle((x0, 430, x0 + tw + 36, 482), 10, fill=mix(TEAL, ACC, a))
    ctext(d, 436, T["tag"], f, mix(TEAL, INK, a))
    b = seg(t, 0.8, 1.8)
    ctext(d, 560 + 30 * (1 - b), T["title1"], F(84, True), mix(TEAL, (255, 255, 255), b))
    c = seg(t, 1.4, 2.4)
    ctext(d, 670 + 30 * (1 - c), T["title2"], F(84, True), mix(TEAL, ACC, c))
    e = seg(t, 2.4, 3.2)
    ctext(d, 820, T["sub"], F(38), mix(TEAL, (210, 222, 234), e))
    g = seg(t, 3.0, 3.8)
    ctext(d, 1150, ME[L], F(32, True), mix(TEAL, (255, 255, 255), g))
    ctext(d, 1196, LI, F(28), mix(TEAL, ACC, g))
    return im


def s_world(L, t, dur):
    T = TXT[L]
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    header(d, L, T["s2h"], T["s2s"], seg(t, 0, .6))
    colw, gap, x0, y0 = 300, 30, 75, 270
    order = []
    for ci, (city, lab) in enumerate(T["cities"]):
        hs = [k for k, h in HOTELS.items() if h["city"] == city]
        hs.sort(key=lambda k: not HOTELS[k].get("target"))
        order.append((ci, city, lab, hs))
    n = 0
    for ci, city, lab, hs in order:
        x = x0 + ci * (colw + gap)
        a = seg(t, 0.4 + ci * .2, 1.0 + ci * .2)
        d.text((x, y0), lab, font=F(30, True), fill=mix(BG, INK, a))
        for hi, k in enumerate(hs):
            p = seg(t, 1.0 + n * 0.22, 1.5 + n * 0.22)
            n += 1
            if p <= 0:
                continue
            y = y0 + 60 + hi * 118 + 20 * (1 - p)
            tgt = HOTELS[k].get("target")
            card(d, (x, y, x + colw, y + 100), p, ACC if tgt else BORDER, 4 if tgt else 2)
            nm = HOTELS[k]["name"]
            lines = wrap(d, nm, F(24, True), colw - 30)
            yy = y + (14 if len(lines) > 1 else 30)
            for ln in lines[:2]:
                d.text((x + 16, yy), ln, font=F(24, True), fill=mix(BG, INK, p))
                yy += 32
            if tgt:
                tw = d.textlength("★ " + T["target"], font=F(20, True))
                d.rounded_rectangle((x + colw - tw - 30, y - 16, x + colw - 8, y + 16), 14, fill=mix(BG, ACC, p))
                d.text((x + colw - tw - 19, y - 14), "★ " + T["target"], font=F(20, True), fill=INK)
    # counters
    c = seg(t, 5.2, 6.2)
    if c > 0:
        vals = [(15, T["s2n"][0]), (38, T["s2n"][1]), (30, T["s2n"][2])]
        for i, (v, lab) in enumerate(vals):
            x = x0 + i * (colw + gap)
            card(d, (x, 960, x + colw, 1110), c)
            shown = int(round(v * seg(t, 5.2 + i * .3, 6.6 + i * .3)))
            num = lab.split(" ")[0] if L == "en" else None
            big = str(shown)
            d.text((x + 24, 970), big, font=F(64, True), fill=mix(BG, BLUE, c))
            rest = lab.split(" ", 1)[1] if L == "en" else lab.replace(str(v), "").replace("곳", "곳").strip()
            small = rest if L == "en" else {0: "호텔 (곳)", 1: "웹페이지 (개)", 2: "손님 질문 (개)"}[i]
            d.text((x + 26, 1058), small, font=F(26), fill=mix(BG, MUTED, c))
    footer(d, T["s2foot"], seg(t, 7.0, 7.8))
    return im


def chat(d, L, q, answer, t0, t, y, highlight=None, missing=None, typing=True):
    """user bubble + AI answer card. Returns bottom y."""
    T = TXT[L]
    # user bubble (typewriter)
    f = F(32, True)
    n = len(q) if not typing else int(len(q) * seg(t, t0, t0 + 1.8) + .999) if t > t0 else 0
    full_w = d.textlength(q, font=f)
    bw = min(full_w + 60, W - 200)
    lines = wrap(d, q, f, bw - 60)
    bh = 30 + 46 * len(lines)
    if t >= t0:
        d.rounded_rectangle((W - 70 - bw, y, W - 70, y + bh), 26, fill=BLUE)
        shown, yy = q[:n], y + 14
        for ln in lines:
            part = shown[:len(ln)]
            shown = shown[len(ln):].lstrip()
            d.text((W - 70 - bw + 30, yy), part, font=f, fill=(255, 255, 255))
            yy += 46
    y2 = y + bh + 30
    a = seg(t, t0 + 2.1, t0 + 2.7)
    if a > 0:
        box_h = 60 + 86 * len(answer) + (96 if missing else 0)
        card(d, (70, y2, W - 70, y2 + box_h), a)
        d.text((100, y2 + 20), T["ai"], font=F(26, True), fill=mix(BG, MUTED, a))
        for i, k in enumerate(answer):
            p = seg(t, t0 + 2.6 + i * .35, t0 + 3.0 + i * .35)
            yy = y2 + 70 + i * 86
            hl = highlight == k
            if hl:
                d.rounded_rectangle((86, yy - 8, W - 86, yy + 66), 12, fill=mix(CARD, (226, 244, 229), p))
            d.text((104, yy), f"{i + 1}.", font=F(34, True), fill=mix(CARD, MUTED, p))
            d.text((150, yy), HOTELS[k]["name"], font=F(34, True), fill=mix(CARD, GREEN if hl else INK, p))
            if hl:
                s = "✓ " + T["first"]
                d.text((W - 110 - d.textlength(s, font=F(24, True)), yy + 8), s, font=F(24, True), fill=mix(CARD, GREEN, p))
        if missing:
            p = seg(t, t0 + 4.0, t0 + 4.6)
            yy = y2 + 70 + len(answer) * 86 + 10
            d.line((100, yy - 14, W - 100, yy - 14), fill=mix(CARD, BORDER, p), width=2)
            d.text((104, yy), "×", font=F(34, True), fill=mix(CARD, RED, p))
            d.text((150, yy), HOTELS[missing]["name"], font=F(34, True), fill=mix(CARD, RED, p))
            s = T["missing"]
            d.text((W - 110 - d.textlength(s, font=F(24, True)), yy + 8), s, font=F(24, True), fill=mix(CARD, RED, p))
        return y2 + box_h
    return y2


def qtext(L):
    qid = TXT[L]["q"]
    return [v for q, c, lang, n, v in QUESTIONS if q == qid][0][0], qid


def s_named(L, t, dur):
    T = TXT[L]
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    header(d, L, T["s3h"], T["s3s"], seg(t, 0, .6))
    q, qid = qtext(L)
    ans = common_answer("before", qid)
    fade = 1 - seg(t, 6.0, 6.6)
    if fade > 0:
        lay = Image.new("RGB", (W, H), BG)
        ld = ImageDraw.Draw(lay)
        chat(ld, L, q, ans, 0.5, t, 270, missing="haeum")
        im = Image.blend(im, lay, fade)
        d = ImageDraw.Draw(im)
        header(d, L, T["s3h"], T["s3s"], 1)
    g = seg(t, 6.6, 7.2)
    if g > 0:
        d.text((70, 280), T["grid"], font=F(30, True), fill=mix(BG, INK, g))
        cell, gp, gx, gy = 86, 12, 70, 340
        idx = 0
        won = 0
        for ci, (city, lab) in enumerate(T["cities"]):
            tgt = [k for k in TARGETS if HOTELS[k]["city"] == city][0]
            d.text((gx, gy + ci * 190 - 4), lab, font=F(24), fill=mix(BG, MUTED, g))
            qs = [q for q in QUESTIONS if q[1] == city]
            for j, (qid2, c, lang, needs, v) in enumerate(qs):
                x = gx + j * (cell + gp)
                y = gy + 36 + ci * 190
                p = seg(t, 7.2 + idx * 0.09, 7.5 + idx * 0.09)
                idx += 1
                fit = set(needs) <= HOTELS[tgt]["truth"]
                r = RES["before"]["targets"][tgt]["per_question"][qid2]
                if not fit:
                    col, mk = GRAY, "–"
                elif r >= .5:
                    col, mk = GREEN, "✓"
                    won += p >= 1
                else:
                    col, mk = RED, "×"
                d.rounded_rectangle((x, y, x + cell, y + cell), 12, fill=mix(PALE, col, p) if p > 0 else PALE)
                if p > .5:
                    ctx = x + (cell - d.textlength(mk, font=F(40, True))) / 2
                    d.text((ctx, y + 14), mk, font=F(40, True), fill=(255, 255, 255))
        c = seg(t, 10.4, 11.0)
        if c > 0:
            d.text((70, 930), f"{RES['before']['questions_won']}", font=F(140, True), fill=mix(BG, RED, c))
            wv = d.textlength(f"{RES['before']['questions_won']}", font=F(140, True))
            d.text((70 + wv + 10, 1000), "/ 30  " + T["won"], font=F(44, True), fill=mix(BG, INK, c))
            lg = [("✓", GREEN, "추천" if L == "ko" else "named"), ("×", RED, "빠짐" if L == "ko" else "missed"),
                  ("–", GRAY, "해당 없음" if L == "ko" else "not a fit")]
            x = 620
            for mk, col, lab in lg:
                d.rounded_rectangle((x, 955, x + 34, 989), 8, fill=mix(BG, col, c))
                d.text((x + 7 if mk != "–" else x + 11, 952), mk, font=F(24, True), fill=(255, 255, 255))
                d.text((x + 44, 954), lab, font=F(24), fill=mix(BG, MUTED, c))
                x += 44 + d.textlength(lab, font=F(24)) + 26
    footer(d, T["s3foot"], seg(t, 11.0, 11.8))
    return im


def s_why(L, t, dur):
    T = TXT[L]
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    header(d, L, T["s4h"], T["s4s"], seg(t, 0, .6))
    blocks = [(T["official"], T["off_txt"], T["off_tag"], 0.6), (T["ota"] + " (TripNest)", T["ota_txt"], T["ota_tag"], 2.0)]
    y = 265
    for lab, body, tag, t0 in blocks:
        a = seg(t, t0, t0 + .6)
        if a > 0:
            lines = wrap(d, body, F(32), W - 240)
            h = 86 + 44 * len(lines) + 70
            card(d, (70, y, W - 70, y + h), a)
            d.text((100, y + 22), lab + " · Haeum Stay Busan", font=F(24, True), fill=mix(BG, MUTED, a))
            yy = y + 64
            for ln in lines:
                d.text((100, yy), ln, font=F(32), fill=mix(BG, INK, a))
                yy += 44
            b = seg(t, t0 + .8, t0 + 1.3)
            if b > 0:
                tw = d.textlength("! " + tag, font=F(24, True))
                d.rounded_rectangle((100, yy + 10, 100 + tw + 28, yy + 52), 20, fill=mix(CARD, (251, 232, 232), b))
                d.text((114, yy + 14), "! " + tag, font=F(24, True), fill=mix(CARD, RED, b))
            y += h + 24
        else:
            y += 240
    r = seg(t, 3.8, 4.4)
    if r > 0:
        ctext(d, 760, T["rule"], F(30, True), mix(BG, INK, r))
    # miss reason bars
    miss = collections.Counter()
    for s in RES["before"]["targets"].values():
        for k, n in s["miss_reasons"].items():
            if k != "not_a_fit":
                miss[k] += n
    tot = sum(miss.values())
    vals = [(T["m1"], miss["conflicting_info"] / tot), (T["m2"], miss["need_not_stated"] / tot)]
    bx, bw = 80, W - 160 - 110
    for i, (lab, v) in enumerate(vals):
        a = seg(t, 5.0 + i * .5, 5.5 + i * .5)
        if a <= 0:
            continue
        y = 840 + i * 118
        d.text((bx, y), lab, font=F(30, True), fill=mix(BG, INK, a))
        p = seg(t, 5.3 + i * .5, 6.6 + i * .5)
        d.rounded_rectangle((bx, y + 46, bx + bw, y + 90), 8, fill=mix(BG, PALE, a))
        if p > 0:
            d.rounded_rectangle((bx, y + 46, bx + max(12, bw * v * p), y + 90), 8, fill=BLUE)
            d.text((bx + bw * v * p + 14, y + 44), pct(v * p), font=F(36, True), fill=INK)
    w = 1 - RES["before"]["targets"]["pinewood"]["accuracy"]
    footer(d, T["s4foot"].format(w=pct(w)), seg(t, 8.6, 9.4))
    return im


def s_fix(L, t, dur):
    T = TXT[L]
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    header(d, L, T["s5h"], T["s5s"], seg(t, 0, .6))
    fade = 1 - seg(t, 8.0, 8.6)
    if fade > 0:
        lay = Image.new("RGB", (W, H), BG)
        ld = ImageDraw.Draw(lay)
        bx, bw, y0 = 80, W - 160 - 120, 280
        for i, (c, lab) in enumerate(T["bars"]):
            v = RES[c]["overall_share"]
            a = seg(t, 0.5 + i * 1.1, 0.9 + i * 1.1)
            if a <= 0:
                continue
            y = y0 + i * 160
            ld.text((bx, y), lab, font=F(32, True), fill=mix(BG, INK, a))
            p = seg(t, 0.7 + i * 1.1, 1.8 + i * 1.1)
            ld.rounded_rectangle((bx, y + 50, bx + bw, y + 104), 8, fill=mix(BG, PALE, a))
            col = GRAY if c == "before" else (TEAL if c == "all" else BLUE)
            if p > 0:
                ld.rounded_rectangle((bx, y + 50, bx + max(12, bw * v * p), y + 104), 8, fill=col)
                ld.text((bx + bw * v * p + 14, y + 50), pct(v * p), font=F(40, True), fill=INK)
        im = Image.blend(im, lay, fade)
        d = ImageDraw.Draw(im)
        header(d, L, T["s5h"], T["s5s"], 1)
    g = seg(t, 8.6, 9.2)
    if g > 0:
        d.text((70, 272), T["again"], font=F(30, True), fill=mix(BG, INK, g))
        q, qid = qtext(L)
        chat(d, L, q, common_answer("all", qid), 9.0, t, 330, highlight="haeum", typing=True)
    footer(d, T["s5foot"], seg(t, 12.2, 13.0))
    return im


def s_end(L, t, dur):
    T = TXT[L]
    im = Image.new("RGB", (W, H), TEAL)
    d = ImageDraw.Draw(im)
    a = seg(t, 0.2, 1.0)
    b, s = RES["before"]["overall_share"], RES["all"]["overall_share"]
    ctext(d, 300, f"{pct(b)} → {pct(s)}", F(150, True), mix(TEAL, ACC, a))
    ctext(d, 500, "AI 추천 점유율" if L == "ko" else "Share of AI Voice", F(34), mix(TEAL, (210, 222, 234), a))
    c = seg(t, 1.2, 2.0)
    ctext(d, 640, T["e1"], F(44, True), mix(TEAL, (255, 255, 255), c))
    ctext(d, 706, T["e2"], F(44, True), mix(TEAL, (255, 255, 255), c))
    e = seg(t, 2.2, 3.0)
    ctext(d, 800, T["e3"], F(32), mix(TEAL, (210, 222, 234), e))
    g = seg(t, 2.6, 3.4)
    ctext(d, 880, ME[L], F(40, True), mix(TEAL, (255, 255, 255), g))
    ctext(d, 938, LI, F(34, True), mix(TEAL, ACC, g))
    f = seg(t, 3.0, 3.8)
    lines = wrap(d, T["e4"], F(26), W - 160)
    y = 1040
    for ln in lines:
        ctext(d, y, ln, F(26), mix(TEAL, (190, 205, 220), f))
        y += 38
    ctext(d, y + 10, "github.com/nicepeter1/hotel-ai-portfolio", F(26), mix(TEAL, (190, 205, 220), f))
    ctext(d, 1220, "모든 데이터는 공공 데이터 및 가상 데이터로 만들고 테스트했습니다.", F(24), mix(TEAL, (190, 205, 220), f))
    ctext(d, 1256, "All data is public or synthetic. Built and tested without any guest, hotel or company data.", F(22), mix(TEAL, (190, 205, 220), f))
    return im


REC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rec_frames")  # sped-up screen recording frames (not in repo)
LLM = json.load(open(LAB + "/data/llm_check_summary.json"))
_REC = {}


def rec_frame(i):
    i = max(1, min(240, i))
    if i not in _REC:
        _REC.clear() if len(_REC) > 8 else None
        _REC[i] = Image.open(f"{REC}/r_{i:04d}.png").convert("RGB")
    return _REC[i]


def s_llm(L, t, dur):
    T = TXT[L]
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    header(d, L, T["l_h"], T["l_s"], seg(t, 0, .6))
    a = seg(t, 0.3, 0.9)
    x0, y0 = 70, 250
    fr = rec_frame(int((t - 0.8) * FPS) + 1 if t > 0.8 else 1)
    sh = Image.new("RGB", (fr.width + 8, fr.height + 8), mix(BG, (0, 0, 0), .18 * a))
    im.paste(sh, (x0 - 4 + 6, y0 - 4 + 8))
    im.paste(Image.blend(Image.new("RGB", fr.size, BG), fr, a), (x0, y0))
    d = ImageDraw.Draw(im)
    if 0.8 < t < 8.8:
        tag = "▶ ×77"
        tw = d.textlength(tag, font=F(26, True))
        d.rounded_rectangle((x0 + fr.width - tw - 40, y0 + 44, x0 + fr.width - 14, y0 + 88), 20, fill=ACC)
        d.text((x0 + fr.width - tw - 27, y0 + 48), tag, font=F(26, True), fill=INK)
    hl = seg(t, 9.0, 9.5)
    if hl > 0:  # highlight the summary lines printed by the real run
        d.rounded_rectangle((x0 + 2, y0 + 294, x0 + 384, y0 + 350), 6, outline=mix((30, 30, 30), ACC, hl), width=4)
    c = seg(t, 9.4, 10.2)
    if c > 0:
        cw = (W - 140 - 24) // 2
        for i, (big, lab) in enumerate([(f"{pct(LLM['before'])} → {pct(LLM['after'])}", T["l_c1"]), (pct(LLM["agree"]), T["l_c2"])]):
            x = 70 + i * (cw + 24)
            card(d, (x, 820, x + cw, 990), c)
            d.text((x + 26, 836), big, font=F(64, True), fill=mix(BG, BLUE if i == 0 else INK, c))
            d.text((x + 28, 936), lab, font=F(26), fill=mix(BG, MUTED, c))
    footer(d, T["l_foot"], seg(t, 11.0, 11.8))
    return im


SCENES = [("title", s_title, 4.5), ("world", s_world, 9.5), ("named", s_named, 13.5),
          ("why", s_why, 11.5), ("fix", s_fix, 14.5), ("llm", s_llm, 14.5), ("end", s_end, 7.0)]


def render_scene(L, name, fn, dur, outdir):
    n = int(round(dur * FPS))
    tmp = f"{outdir}/{name}.tmp.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-vf", f"fade=t=out:st={dur - 0.35}:d=0.35", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
           "-pix_fmt", "yuv420p", tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(fn(L, i / FPS, dur).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("ffmpeg failed on " + name)
    os.replace(tmp, f"{outdir}/{name}.mp4")


if __name__ == "__main__":
    L = sys.argv[1]
    here = os.path.dirname(os.path.abspath(__file__))
    if len(sys.argv) > 2 and sys.argv[2] == "still":
        name, t = sys.argv[3], float(sys.argv[4])
        fn, dur = [(f, du) for nm, f, du in SCENES if nm == name][0]
        fn(L, t, dur).save(f"{here}/still_{L}_{name}_{t}.png")
        sys.exit()
    out = f"{here}/parts_{L}"
    os.makedirs(out, exist_ok=True)
    only = sys.argv[2:] or [s[0] for s in SCENES]
    for name, fn, dur in SCENES:
        if name in only:
            render_scene(L, name, fn, dur, out)
    with open(f"{out}/list.txt", "w") as f:
        for name, _, _ in SCENES:
            f.write(f"file '{out}/{name}.mp4'\n")
    final = f"{here}/GEO_Lab_No04_{L.upper()}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{out}/list.txt", "-c", "copy",
                    "-movflags", "+faststart", final], check=True)
    print("wrote", final)
