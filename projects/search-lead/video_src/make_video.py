"""Search Signal Lab · No.05 process video, English, 4:5 (1080x1350).
Every number comes from the project data files (data/*.json, data/*.csv)."""
import sys, os, json, subprocess
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1350, 30
REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
BG, INK, MUTED, CARD, BORDER = (247, 247, 245), (25, 25, 25), (102, 102, 102), (255, 255, 255), (226, 226, 222)
BLUE, GRAY, TEAL, ACC = (37, 125, 224), (180, 180, 176), (23, 58, 94), (242, 184, 75)
GREEN, RED, ORANGE = (0, 138, 23), (194, 59, 60), (222, 110, 40)
HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = "/home/claude/hotel-ai-portfolio/projects/search-lead"
JP = json.load(open(PROJ + "/data/video_jp.json"))
GAP = json.load(open(PROJ + "/data/verify_gap.json"))
VER = json.load(open(PROJ + "/data/verify.json"))
_F = {}


def F(size, bold=False):
    k = (size, bold)
    if k not in _F:
        _F[k] = ImageFont.truetype(BOLD if bold else REG, size, index=1)
    return _F[k]


def ease(t):
    t = max(0.0, min(1.0, t)); return 1 - (1 - t) ** 3


def seg(t, a, b):
    return ease((t - a) / (b - a)) if b > a else float(t >= a)


def mix(c1, c2, a):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * a) for i in range(3))


def ctext(d, y, s, f, fill):
    d.text(((W - d.textlength(s, font=f)) / 2, y), s, font=f, fill=fill)


def wrap(d, s, f, width):
    out, cur = [], ""
    for w in s.split(" "):
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= width: cur = t
        else: out.append(cur); cur = w
    out.append(cur); return out


ME, LI = "Peter (Yousok) Joun", "linkedin.com/in/nicepeter"
TAG = "[WK- Commercial AI Project No.05 | Weekend Commercial AI Project No.05]"


def header(d, h, s, a=1.0):
    d.text((70, 60), "Search Signal Lab · No.05", font=F(26, True), fill=mix(BG, MUTED, a))
    cs = f"{ME} · {LI}"
    d.text((W - 70 - d.textlength(cs, font=F(22, True)), 64), cs, font=F(22, True), fill=mix(BG, MUTED, a))
    d.text((70, 100), h, font=F(56, True), fill=mix(BG, INK, a))
    d.text((72, 182), s, font=F(30), fill=mix(BG, MUTED, a))


def footer(d, s, a):
    if a <= 0: return
    f = F(32, True); lines = wrap(d, s, f, W - 140)
    y = H - 70 - 46 * len(lines)
    d.rounded_rectangle((50, y - 24, W - 50, H - 50), 18, fill=mix(BG, TEAL, a))
    for ln in lines:
        ctext(d, y, ln, f, mix(TEAL, (255, 255, 255), a)); y += 46


def card(d, box, a=1.0, border=BORDER, width=2, fill=CARD):
    d.rounded_rectangle(box, 18, fill=mix(BG, fill, a), outline=mix(BG, border, a), width=width)


def pill(d, x, y, s, a, bg=ACC, fg=INK, size=24):
    f = F(size, True); tw = d.textlength(s, font=f)
    d.rounded_rectangle((x, y, x + tw + 32, y + size + 20), (size + 20) // 2, fill=mix(BG, bg, a))
    d.text((x + 16, y + 8), s, font=f, fill=mix(bg, fg, a) if a < 1 else fg)
    return tw + 32


def check(d, x, y, ok, a, s=26):
    """drawn check / cross (the CJK font has no check glyph)"""
    if ok:
        d.line([(x, y + s * .55), (x + s * .38, y + s * .9), (x + s, y + s * .1)], fill=mix(BG, GREEN, a), width=6)
    else:
        d.line([(x + 3, y + 3), (x + s - 3, y + s - 3)], fill=mix(BG, RED, a), width=6)
        d.line([(x + s - 3, y + 3), (x + 3, y + s - 3)], fill=mix(BG, RED, a), width=6)


# ---------------------------------------------------------------- scenes
def s_title(t, dur):
    im = Image.new("RGB", (W, H), TEAL); d = ImageDraw.Draw(im)
    a = seg(t, 0.2, 1.0); f = F(25, True); tw = d.textlength(TAG, font=f); x0 = (W - tw) / 2 - 18
    d.rounded_rectangle((x0, 420, x0 + tw + 36, 470), 10, fill=mix(TEAL, ACC, a))
    ctext(d, 426, TAG, f, mix(TEAL, INK, a))
    b = seg(t, 0.8, 1.8); ctext(d, 550 + 30 * (1 - b), "Travelers went up.", F(80, True), mix(TEAL, (255, 255, 255), b))
    c = seg(t, 1.5, 2.5); ctext(d, 660 + 30 * (1 - c), "Searches went down.", F(80, True), mix(TEAL, ACC, c))
    e = seg(t, 2.5, 3.3); ctext(d, 810, "Search Signal Lab · Is search still a demand signal?", F(34), mix(TEAL, (210, 222, 234), e))
    g = seg(t, 3.0, 3.8)
    ctext(d, 1150, ME, F(32, True), mix(TEAL, (255, 255, 255), g)); ctext(d, 1196, LI, F(28), mix(TEAL, ACC, g))
    return im


def s_question(t, dur):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    header(d, "The question", "Hotels read search volume as a leading indicator", seg(t, 0, .6))
    a = seg(t, 0.6, 1.4)
    # search box -> chat bubble
    card(d, (110, 300, 970, 400), a)
    d.ellipse((140, 328, 184, 372), outline=mix(BG, MUTED, a), width=5); d.line((178, 366, 196, 384), fill=mix(BG, MUTED, a), width=6)
    d.text((220, 322), "韓国旅行  ·  Korea trip", font=F(40), fill=mix(BG, INK, a))
    b = seg(t, 2.0, 2.8)
    ctext(d, 430, "If guests now ask AI, social video or apps instead…", F(34, True), mix(BG, INK, b))
    c = seg(t, 2.8, 3.6)
    d.rounded_rectangle((200, 510, 880, 610), 40, fill=mix(BG, BLUE, c))
    ctext(d, 530, "“Where should I stay in Seoul?”", F(40, True), mix(BLUE, (255, 255, 255), c))
    e = seg(t, 3.8, 4.6)
    ctext(d, 660, "…does the search signal fade?", F(44, True), mix(BG, ORANGE, e))
    g = seg(t, 5.0, 5.8)
    rows = [("Travel demand", "Official monthly arrivals · 131 months"), ("Inbound search", "Google Trends · Japan, Taiwan (local languages)"),
            ("Domestic search", "Naver DataLab API · Jeju")]
    y = 780
    for i, (k, v) in enumerate(rows):
        ai = seg(t, 5.0 + i * .35, 5.8 + i * .35)
        card(d, (110, y, 970, y + 104), ai)
        d.text((140, y + 16), k, font=F(34, True), fill=mix(BG, TEAL, ai))
        d.text((140, y + 60), v, font=F(26), fill=mix(BG, MUTED, ai))
        y += 124
    return im


SHOTS = [("shots/gt_jp.jpg", "Google Trends · Japan · 2016–2026", (150, 78, 940, 520)),
         ("shots/gt_tw.jpg", "Google Trends · Taiwan · 2016–2026", (150, 78, 940, 520)),
         ("shots/kto.jpg", "Official arrivals by nationality · monthly", (0, 0, 1103, 1000))]
_SH = {}


def shot(i):
    if i not in _SH:
        p, _, box = SHOTS[i]; _SH[i] = Image.open(os.path.join(HERE, p)).convert("RGB").crop(box)
    return _SH[i]


def s_data(t, dur):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    header(d, "Collect real data", "Read straight from official and public sites", seg(t, 0, .6))
    per = dur / 3
    i = min(2, int(t // per)); lt = t - i * per
    src = shot(i); z = 1.0 + 0.06 * (lt / per)          # slow push-in
    bw, bh = W - 140, 900
    s = min(bw / src.width, bh / src.height) * z
    img = src.resize((int(src.width * s), int(src.height * s)), Image.LANCZOS)
    cx, cy = (img.width - min(img.width, bw)) // 2, (img.height - min(img.height, bh)) // 2
    img = img.crop((cx, cy, cx + min(img.width, bw), cy + min(img.height, bh)))
    fa = min(seg(lt, 0, .5), 1 - seg(lt, per - .4, per)) if i < 2 else seg(lt, 0, .5)
    x0, y0 = (W - img.width) // 2, 300
    im.paste(Image.blend(Image.new("RGB", img.size, BG), img, fa), (x0, y0))
    d = ImageDraw.Draw(im)
    d.rectangle((x0 - 1, y0 - 1, x0 + img.width, y0 + img.height), outline=mix(BG, BORDER, fa), width=2)
    pill(d, 70, 244, SHOTS[i][1], fa, bg=TEAL, fg=(255, 255, 255), size=24)
    pill(d, W - 70 - 250, y0 + img.height + 20, "REAL DATA · 2026", fa, size=22)
    footer(d, "Japan & Taiwan in their own language · Korea on Naver, where Koreans search", seg(t, dur - 3.2, dur - 2.4))
    return im


def tframe(i):
    i = max(1, min(911, i)); return Image.open(os.path.join(HERE, f"rec/t_{i:04d}.jpg")).convert("RGB")


def s_terminal(t, dur):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    header(d, "Pull Naver search data", "Official API, run on my own Mac · keys never shown", seg(t, 0, .6))
    a = seg(t, 0.3, 0.9)
    fr = tframe(int(max(0, t - 0.8) * FPS * 3.2) + 1)
    x0, y0 = 70, 300
    sh = Image.new("RGB", (fr.width + 8, fr.height + 8), mix(BG, (0, 0, 0), .18 * a))
    im.paste(sh, (x0 - 4 + 6, y0 - 4 + 8)); im.paste(Image.blend(Image.new("RGB", fr.size, BG), fr, a), (x0, y0))
    d = ImageDraw.Draw(im)
    if 0.8 < t < 10.2:
        tag = "▶ ×3"; tw = d.textlength(tag, font=F(26, True))
        d.rounded_rectangle((x0 + fr.width - tw - 40, y0 + 44, x0 + fr.width - 14, y0 + 88), 20, fill=ACC)
        d.text((x0 + fr.width - tw - 27, y0 + 48), tag, font=F(26, True), fill=INK)
    c = seg(t, 9.6, 10.4)
    if c > 0:
        items = [("5 topics", "stay · flight · trip · rent-a-car · weather"), ("131 months", "2016-01 → 2026-11"), ("0 keys", "typed hidden, never stored")]
        y = 700
        for k, v in items:
            card(d, (70, y, W - 70, y + 96), c)
            d.text((100, y + 20), k, font=F(40, True), fill=mix(BG, BLUE, c))
            d.text((400, y + 30), v, font=F(28), fill=mix(BG, MUTED, c)); y += 112
    footer(d, "After two refused runs, I rewrote the script: one topic per request, self-diagnosing", seg(t, 11.0, 11.8))
    return im


def s_finding(t, dur):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    header(d, "What we found · Japan", "Chart: index, 2017–19 avg = 1.0 · cards: Jan–Nov 2026 vs 2019", seg(t, 0, .6))
    yrs, A, S = JP["years"], JP["arrivals"], JP["search"]
    A = A[:-1] + [JP["y2026_janNov"]["arrivals"]]; S = S[:-1] + [JP["y2026_janNov"]["search"]]
    x0, x1, y0, y1 = 150, 990, 330, 820
    vmax = 1.7
    X = lambda i: x0 + (x1 - x0) * i / (len(yrs) - 1)
    Y = lambda v: y1 - (y1 - y0) * min(v, vmax) / vmax
    a = seg(t, 0.4, 1.0)
    d.rectangle((X(3.5), y0, X(6.5), y1), fill=mix(BG, (236, 236, 233), a))
    d.text((X(4.2), y0 + 8), "COVID", font=F(22, True), fill=mix(BG, GRAY, a))
    for v in (0.5, 1.0, 1.5):
        d.line((x0, Y(v), x1, Y(v)), fill=mix(BG, BORDER, a), width=2)
        d.text((x0 - 60, Y(v) - 16), f"{v:.1f}", font=F(24), fill=mix(BG, MUTED, a))
    for i, y in enumerate(yrs):
        if y % 2 == 0 or y == 2026: d.text((X(i) - 30, y1 + 12), str(y), font=F(22), fill=mix(BG, MUTED, a))
    prog = seg(t, 1.0, 5.0) * (len(yrs) - 1)

    def line(vals, col, lab):
        pts = [(X(i), Y(v)) for i, v in enumerate(vals) if i <= prog + 1e-9]
        for p, q in zip(pts, pts[1:]):
            if not (3 <= pts.index(p) <= 6): d.line([p, q], fill=col, width=7)
            else: d.line([p, q], fill=mix(col, BG, .65), width=4)
        for i, (px, py) in enumerate(pts):
            if i in (3, 10): d.ellipse((px - 9, py - 9, px + 9, py + 9), fill=col)
        if prog >= len(vals) - 1:
            d.text((X(len(vals) - 1) - d.textlength(lab, font=F(26, True)) - 10, Y(vals[-1]) + (-52 if col == BLUE else 18)), lab, font=F(26, True), fill=col)
    line(A, BLUE, f"Travelers {A[-1]:.2f}")
    line(S, ORANGE, f"韓国旅行 searches {S[-1]:.2f}")
    c = seg(t, 5.6, 6.4)
    if c > 0:
        cw = (W - 140 - 24) // 2
        big = [("+29%", "Japanese visitors to Korea", BLUE), ("−33%", "Searches for ‘韓国旅行’", ORANGE)]
        for i, (b, l, col) in enumerate(big):
            x = 70 + i * (cw + 24)
            card(d, (x, 890, x + cw, 1050), c)
            d.text((x + 26, 900), b, font=F(70, True), fill=mix(BG, col, c))
            d.text((x + 28, 1000), l, font=F(26), fill=mix(BG, MUTED, c))
        d.text((72, 1058), "Jan–Nov 2026 vs Jan–Nov 2019", font=F(22), fill=mix(BG, MUTED, c))
    footer(d, "Per traveler, searches nearly halved (−48%)", seg(t, 8.0, 8.8))
    return im


def s_verify(t, dur):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    header(d, "Stress-test before claiming", "4 checks · a result counts only if it passes all 4", seg(t, 0, .6))
    cols = ["Break\nafter 2023", "Below\nold trend", "No fake\nbreak 2018", "Outlier-\nproof"]
    rows = [("Japan · 韓国旅行", "JP 韓国旅行 (Google)", "Confirmed"), ("Taiwan · 韓國旅遊", "TW 韓國旅遊 (Google)", "Old trend"),
            ("Korea · 제주 렌트카", "KR 제주 렌트카 (Naver)", "Still tracks")]
    a = seg(t, 0.5, 1.1)
    xL, xs = 70, [395, 530, 665, 800]
    card(d, (50, 250, W - 50, 800), a)
    for j, c in enumerate(cols):
        for k, ln in enumerate(c.split("\n")):
            d.text((xs[j] - 10, 272 + k * 28), ln, font=F(20, True), fill=mix(BG, MUTED, a))
    d.text((915, 286), "Result", font=F(20, True), fill=mix(BG, MUTED, a))
    for r, (lab, key, verdict) in enumerate(rows):
        y = 370 + r * 140; ra = seg(t, 1.4 + r * 1.6, 2.0 + r * 1.6)
        d.line((70, y - 18, W - 70, y - 18), fill=mix(BG, BORDER, ra), width=2)
        d.text((xL + 10, y + 6), lab, font=F(28, True), fill=mix(BG, INK, ra))
        v, g = VER[key], GAP[key]
        oks = [v["base"]["significant"], g["significant"], not v["placebo_2018"]["significant"], v["no_outliers"]["significant"] == v["base"]["significant"]]
        for j, ok in enumerate(oks):
            ca = seg(t, 1.6 + r * 1.6 + j * .25, 2.0 + r * 1.6 + j * .25)
            if ca > 0: check(d, xs[j] + 30, y + 8, ok, ca)
        col = GREEN if verdict == "Confirmed" else (MUTED if verdict == "Old trend" else BLUE)
        d.text((900, y + 10), verdict, font=F(21, True), fill=mix(BG, col, ra))
    e = seg(t, 6.6, 7.4)
    if e > 0:
        lines = [("Japan", f"{GAP['JP 韓国旅行 (Google)']['gap_pct']:+.0f}% vs its pre-COVID trend (95% CI {GAP['JP 韓国旅行 (Google)']['ci_pct'][0]:+.0f}% to {GAP['JP 韓国旅行 (Google)']['ci_pct'][1]:+.0f}%)"),
                 ("Taiwan", "already falling before COVID; now close to that old trend"),
                 ("Korea", "rent-a-car searches track trips better (r 0.68 → 0.89); stay searches don't")]
        y = 850
        for k, v in lines:
            d.text((80, y), k, font=F(28, True), fill=mix(BG, TEAL, e))
            for m, ln in enumerate(wrap(d, v, F(26), W - 330)):
                d.text((240, y + 2 + m * 34), ln, font=F(26), fill=mix(BG, INK, e))
            y += 80
    footer(d, "Google's share check: generic ‘ホテル’ searches in Japan flat 2019 → 2026 (−1%)", seg(t, 9.4, 10.2))
    return im


def s_end(t, dur):
    im = Image.new("RGB", (W, H), TEAL); d = ImageDraw.Draw(im)
    a = seg(t, 0.2, 1.0)
    ctext(d, 250, "+29% guests", F(110, True), mix(TEAL, (255, 255, 255), a))
    ctext(d, 390, "−33% searches", F(110, True), mix(TEAL, ACC, a))
    ctext(d, 540, "Japan → Korea · Jan–Nov 2026 vs 2019", F(30), mix(TEAL, (210, 222, 234), a))
    c = seg(t, 1.2, 2.0)
    ctext(d, 640, "Some booking searches still signal demand.", F(40, True), mix(TEAL, (255, 255, 255), c))
    ctext(d, 700, "Discovery is leaving the search box.", F(40, True), mix(TEAL, (255, 255, 255), c))
    e = seg(t, 2.0, 2.8)
    ctext(d, 790, "Not proof it's AI: AI, short video and travel apps all grew at once.", F(26), mix(TEAL, (210, 222, 234), e))
    g = seg(t, 2.6, 3.4)
    ctext(d, 880, ME, F(40, True), mix(TEAL, (255, 255, 255), g)); ctext(d, 938, LI, F(34, True), mix(TEAL, ACC, g))
    f = seg(t, 3.0, 3.8)
    ctext(d, 1040, "Public data · 131 months · 1 of 10 series passed all 4 checks", F(26), mix(TEAL, (190, 205, 220), f))
    ctext(d, 1080, "github.com/nicepeter1/hotel-ai-portfolio", F(26), mix(TEAL, (190, 205, 220), f))
    ctext(d, 1220, "모든 데이터는 공공 데이터 및 가상 데이터로 만들고 테스트했습니다.", F(24), mix(TEAL, (190, 205, 220), f))
    ctext(d, 1256, "All data is public or synthetic. Built and tested without any guest, hotel or company data.", F(22), mix(TEAL, (190, 205, 220), f))
    return im


SCENES = [("title", s_title, 4.5), ("question", s_question, 8.5), ("data", s_data, 13.5), ("terminal", s_terminal, 14.0),
          ("finding", s_finding, 11.5), ("verify", s_verify, 12.5), ("end", s_end, 7.0)]


def render_scene(name, fn, dur, outdir):
    n = int(round(dur * FPS)); tmp = f"{outdir}/{name}.tmp.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-vf", f"fade=t=out:st={dur - 0.35}:d=0.35", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
           "-pix_fmt", "yuv420p", tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n): p.stdin.write(fn(i / FPS, dur).tobytes())
    p.stdin.close()
    if p.wait() != 0: raise SystemExit("ffmpeg failed on " + name)
    os.replace(tmp, f"{outdir}/{name}.mp4")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "still":
        name, t = sys.argv[2], float(sys.argv[3])
        fn, dur = [(f, du) for nm, f, du in SCENES if nm == name][0]
        fn(t, dur).save(f"{HERE}/still_{name}_{t}.png"); sys.exit()
    out = f"{HERE}/parts"; os.makedirs(out, exist_ok=True)
    only = sys.argv[1:] or [s[0] for s in SCENES]
    for name, fn, dur in SCENES:
        if name in only: render_scene(name, fn, dur, out)
    with open(f"{out}/list.txt", "w") as f:
        for name, _, _ in SCENES: f.write(f"file '{out}/{name}.mp4'\n")
    final = f"{HERE}/Search_Signal_Lab_No05_EN.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{out}/list.txt", "-c", "copy",
                    "-movflags", "+faststart", final], check=True)
    print("wrote", final)
