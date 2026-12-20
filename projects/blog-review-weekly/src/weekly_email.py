"""Build the weekly email in the same layout as the production report, from a fixture of
summarised points (data/week_points.json, the shape the weekly job's LLM step returns).
Fictional hotel, posts and bloggers; blogger names are masked."""
import html, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOW = "월화수목금토일"
TD = "border:1px solid #ddd;padding:6px 8px;vertical-align:top"
A = "color:#1a5fb4"


def md(iso):
    from datetime import date
    d = date.fromisoformat(iso)
    return f"{d.month}/{d.day}({DOW[d.weekday()]})"


def mask(n):
    return n[:2] + "*" * max(2, len(n) - 2)


def build(w):
    P = {p["id"]: p for p in w["posts"]}
    direct = [p for p in w["posts"] if p["type"] == "direct"]
    mention = [p for p in w["posts"] if p["type"] == "mention"]
    npos = sum(len(c["pos"]) for c in w["categories"])
    nneg = sum(len(c["neg"]) for c in w["categories"])
    excluded = w["collected"] - len(direct) - len(mention)

    def links(ids):
        out = []
        for i in ids:
            p = P[i]
            t = p["title"] if len(p["title"]) <= 34 else p["title"][:33] + ".."
            out.append(f'<a href="https://blog.example.com/{i}" style="{A}">{html.escape(t)}</a> '
                       f'<span style="color:#888">({p["date"].replace("-", "/")})</span>')
        return " · ".join(out)

    def items(lst):
        if not lst:
            return '<span style="color:#999">없음</span>'
        return "".join(f'<p style="margin:0 0 8px">• {html.escape(x["s"])}<br>'
                       f'<span style="font-size:12px">{links(x["src"])}</span></p>' for x in lst)

    icon = {"pos": "👍", "neg": "🔧"}
    h = [f'<div style="font-family:\'Malgun Gothic\',\'Apple SD Gothic Neo\',\'Noto Sans CJK KR\',sans-serif;font-size:14px;color:#222;max-width:860px;padding:8px 12px">',
         f'<p style="padding:6px 10px;border-radius:4px;background:#fff6e0">[가상 데이터 샘플] {html.escape(w["shift_note"])}</p>',
         f'<h2 style="margin:4px 0">{w["hotel"]} · 네이버 블로그 주간 후기</h2>',
         f'<p style="color:#666;margin-top:0">기간 {md(w["period"][0])} ~ {md(w["period"][1])} · 수집 {w["collected"]}건 → '
         f'직접 후기 {len(direct)}건 / 비교·행사 언급 {len(mention)}건 / 무관 {excluded}건 제외</p>',
         '<h3>① 한눈에 보기</h3>',
         f'<table style="border-collapse:collapse"><tr><td style="{TD}">직접 후기</td><td style="{TD}"><b>{len(direct)}건</b></td>'
         f'<td style="{TD}">👍 긍정 의견</td><td style="{TD}"><b>{npos}</b></td>'
         f'<td style="{TD}">🔧 개선 의견</td><td style="{TD}"><b>{nneg}</b></td></tr></table>',
         "<ul>" + "".join(f'<li>{icon[x["icon"]]} {x["html"]}</li>' for x in w["highlights"]) + "</ul>",
         '<h3>② 구분별 의견</h3>']
    for c in w["categories"]:
        h.append(f'<h4 style="margin:14px 0 4px;border-left:4px solid #1a5fb4;padding-left:6px">{c["name"]}</h4>')
        if not c["pos"] and not c["neg"]:
            h.append('<p style="color:#999;margin:2px 0">이번 주 언급 없음</p>'); continue
        h.append(f'<table style="border-collapse:collapse;width:100%"><tr><th style="{TD};width:50%">👍 긍정</th>'
                 f'<th style="{TD}">🔧 개선</th></tr><tr><td style="{TD}">{items(c["pos"])}</td>'
                 f'<td style="{TD}">{items(c["neg"])}</td></tr></table>')
    h.append('<h4 style="margin:14px 0 4px;border-left:4px solid #888;padding-left:6px">프로모션 노출</h4>')
    h += [f'<p style="margin:2px 0">• {html.escape(x["s"])} — {links(x["src"])}</p>' for x in w["promotions"]]
    h.append('<h3>③ 전체 링크</h3>')
    for label, lst in (("직접 후기·소개", direct), ("비교·행사 장소 언급", mention)):
        h.append(f'<p style="margin:8px 0 2px"><b>{label}</b> ({len(lst)}건)</p>')
        rows = "".join(f'<tr><td style="{TD}">{p["date"].replace("-", "/")}</td><td style="{TD}">'
                       f'<a href="https://blog.example.com/{p["id"]}" style="{A}">{html.escape(p["title"])}</a></td>'
                       f'<td style="{TD}">{mask(p["blogger"])}</td></tr>' for p in lst)
        h.append(f'<table style="border-collapse:collapse;width:100%;font-size:13px"><tr><th style="{TD}">작성일</th>'
                 f'<th style="{TD}">제목</th><th style="{TD}">블로거</th></tr>{rows}</table>')
    h.append(f'<p style="color:#888;font-size:12px;margin-top:14px">{html.escape(w["excluded_note"])}<br>'
             '블로거 닉네임은 가려서 표시합니다. 자동 수집: 블로그 검색 API · 매주 금 08:30 수집 / 09:00 발송<br>'
             '모든 호텔명·후기·블로거·링크는 가상 데이터입니다. All hotel names, reviews, bloggers and links are fictional.</p></div>')
    return ('<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>주간 블로그 후기 (가상 데이터)</title></head>'
            '<body style="margin:0;background:#fff">' + "".join(h) + "</body></html>")


if __name__ == "__main__":
    w = json.loads((ROOT / "data" / "week_points.json").read_text())
    out = ROOT / "outbox" / f"email_{w['send']}.html"
    out.write_text(build(w))
    print("wrote", out)
