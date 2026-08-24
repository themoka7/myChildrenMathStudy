#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""quiz.json -> A4 인쇄용 수학 문제지 HTML (문제 2장 + 부모용 정답 1장)

    python3 tools/math_question.py data/unit01.quiz.json -o print/unit01.html --check

영어 쪽 `eng-make-question` 스킬의 골격을 그대로 옮겨 왔다 —
A4 3쪽, `.page` 높이 고정 + overflow:hidden, `--check` 로 실제 렌더링해
잘림을 잡는 방식까지. **바뀐 것은 문항 종류뿐이다.**

  ① 개념 연결      match     — 식·용어와 뜻을 선으로 잇기
  ② 곱셈 준비운동  warmup    — 매일 8문제. 분수를 배우는 날에도 곱셈은 계속한다
  ③ 그림에서 읽어내기 figure — 분수막대·원·수직선·배열에서 수를 읽어내기
  ④ O / X          tf        — 흔한 오개념을 정면으로
  ⑤ 빈칸 있는 식   eq        — □ 를 채워 식을 완성
  ⑥ 서술형         word      — 풀이를 쓰는 한 문제

이 빌더가 영어 쪽과 가장 크게 다른 점: **답을 직접 계산해서 검산한다.**
② 곱셈과 ⑤ 식은 파이썬이 실제로 풀어 보고 데이터의 정답과 대조한다.
③ 그림도 색칠한 칸 수와 정답 분수가 맞는지 본다. 수학은 답이 하나로
떨어지므로 이 검산이 가능하고, 가능하면 반드시 해야 한다 — 문제지의
오답은 아이가 그대로 베껴 외우는 숫자다.
"""
import argparse
import html
import json
import os
import re
import sys
from fractions import Fraction

# ---------------------------------------------------------------- CSS
# 분수 조판. 문제지와 배우기 화면이 반드시 같은 것을 써야 한다 —
# 한쪽에만 두었더니 화면에서 3/4 이 "34" 로 붙어 나왔다. M() 이 만드는
# 마크업과 짝을 이루는 규칙이므로 M() 옆에 두고 양쪽이 가져다 쓴다.
FRACTION_CSS = r"""
  /* 분수는 반드시 위아래로 쌓아 보여 준다. 3/4 처럼 빗금으로 쓰면 아이가
     분모·분자를 눈으로 구분하지 못한다 — 지금 배우는 게 그 구분이다.

     inline-flex 로 만들면 안 된다. 렌더러가 이걸 줄 안에 못 앉히고 앞뒤로
     줄바꿈을 넣어 버려서, 문장 중간에 분수가 하나 있을 때마다 한 문단이
     석 줄로 늘어난다 — 그 늘어난 만큼이 A4 밖으로 밀려 사라졌다.
     inline-block + 자식만 block. 이건 되돌리지 말 것. */
  .fr{
    display:inline-block; text-align:center; line-height:1.05;
    vertical-align:middle; margin:0 .7mm;
  }
  .fr b{ display:block; font-weight:700; padding:0 .9mm; font-size:.88em; }
  .fr i{
    display:block; font-style:normal; font-weight:700; padding:0 .9mm;
    font-size:.88em; border-top:.35mm solid currentColor; margin-top:.5mm;
  }
  .bx{
    display:inline-block; width:8.4mm; height:5mm; border:.4mm solid var(--base);
    border-radius:1mm; vertical-align:-1.1mm; margin:0 .7mm; background:#fcfdfe;
  }
  .fr .bx{ width:6.2mm; height:4mm; vertical-align:0; margin:0; }
"""

CSS = r"""
  @page { size: A4 portrait; margin: 12mm 11mm; }
  :root{
    --ink:#1f2937; --sub:#6b7280; --line:#b9c7d6; --base:#8ba0b6;
    --blue:#2f6fb0; --bluebg:#e8f0f9; --purplebg:#efeaf7; --rule:#d6dee7;
    --fill:#f6c445; --fillln:#c99a12;
  }
  *{ box-sizing:border-box; }
  html,body{ margin:0; padding:0; }
  body{
    font-family:"Malgun Gothic","Apple SD Gothic Neo","Noto Sans KR",sans-serif;
    color:var(--ink); background:#f3f4f6;
    -webkit-print-color-adjust:exact; print-color-adjust:exact;
  }
  .num{ font-family:"Trebuchet MS","Segoe UI",Verdana,sans-serif; }

  .toolbar{
    position:sticky; top:0; z-index:50; background:#111827; color:#fff;
    padding:10px 16px; display:flex; gap:12px; align-items:center; font-size:14px;
  }
  .toolbar b{ font-size:15px; }
  .toolbar .sp{ flex:1; }
  .toolbar button{
    font:inherit; font-weight:700; cursor:pointer; background:#fbbf24;
    color:#111827; border:0; padding:8px 16px; border-radius:8px;
  }
  .toolbar label{ display:flex; gap:6px; align-items:center; cursor:pointer; }
  .toolbar a.sitenav{ color:#fbbf24; font-weight:700; text-decoration:none; font-size:14px; }

  .page{
    width:210mm; height:297mm; padding:12mm 11mm; margin:16px auto;
    background:#fff; box-shadow:0 2px 12px rgba(0,0,0,.15);
    display:flex; flex-direction:column; overflow:hidden;
  }
  .body{ flex:1 1 auto; }

  .head{
    display:flex; align-items:flex-end; gap:8mm;
    border-bottom:1mm solid var(--blue); padding-bottom:2.2mm; margin-bottom:4mm;
  }
  .head .tag{
    background:var(--blue); color:#fff; font-weight:700; font-size:3.1mm;
    padding:1mm 2.5mm; border-radius:1mm; letter-spacing:.3mm; white-space:nowrap;
  }
  .head h1{ margin:0; font-size:6.2mm; letter-spacing:-.2mm; }
  .head h1 small{ font-size:3.4mm; color:var(--sub); font-weight:600; margin-left:2mm; }
  .head .meta{ margin-left:auto; font-size:3.1mm; color:var(--sub); white-space:nowrap; }
  .head .meta span{ display:inline-block; border-bottom:.3mm solid var(--rule); width:22mm; }

__FRACTION_CSS__

  /* ---------- 오늘 배울 것 ---------- */
  .concept{
    border:.4mm solid #cfdcea; border-left:1.6mm solid var(--blue);
    background:#fafcff; border-radius:1.5mm; padding:3.2mm 4mm 3mm; margin-bottom:4.6mm;
  }
  .concept .plabel{ font-size:3.2mm; font-weight:800; color:var(--blue); margin-bottom:2.2mm; }
  .concept ul{ margin:0; padding-left:5mm; }
  .concept li{ font-size:__CFS__mm; line-height:1.55; margin-bottom:1mm; }
  .concept .ex{
    margin-top:2.6mm; background:#fff; border:.35mm dashed #bcd0e4;
    border-radius:1.5mm; padding:2.4mm 3mm;
  }
  .concept .ex .t{ font-size:3.1mm; font-weight:800; color:#b45309; margin-bottom:1.2mm; }
  .concept .ex .qq{ font-size:3.6mm; margin-bottom:1.4mm; }
  .concept .ex .st{ font-size:3.4mm; color:#374151; line-height:1.55; }
  .concept .ex .st i{ font-style:normal; color:var(--blue); font-weight:800; }
  .concept .ex .aa{ font-size:3.9mm; font-weight:800; margin-top:1.2mm; }
  .concept .ex .aa b{ color:#b45309; }

  .q{ margin-bottom:__QGAP__mm; }
  .q > h2{ display:flex; align-items:center; gap:2.5mm; margin:0 0 2.6mm; font-size:4.2mm; }
  .q > h2 .no{
    display:inline-flex; align-items:center; justify-content:center;
    width:6.2mm; height:6.2mm; flex:0 0 6.2mm; background:var(--blue); color:#fff;
    border-radius:1.4mm; font-size:3.7mm; font-weight:800;
  }
  .q > h2 .ko{ font-weight:800; }
  .q > h2 .hint{ font-weight:600; font-size:3.1mm; color:var(--sub); }

  /* ---------- ① 선 잇기 : 행 높이 고정이라야 좌우 점이 수평으로 맞는다 ---------- */
  .match{ display:flex; gap:10mm; padding:0 3mm; }
  .match .col{ flex:1; display:flex; flex-direction:column; gap:2.6mm; }
  .match .row{ display:flex; align-items:center; gap:2.5mm; height:10.6mm; }
  .match .col.right .row{ flex-direction:row-reverse; }
  .chip{
    flex:1; text-align:center; padding:1.4mm 2mm; border-radius:4.7mm; height:100%;
    display:flex; align-items:center; justify-content:center;
    font-size:3.8mm; font-weight:700; line-height:1.2;
  }
  .chip.l{ background:var(--bluebg); border:.3mm solid #b9d0e8; font-size:4.6mm; }
  .chip.r{ background:var(--purplebg); border:.3mm solid #cabfe3; }
  .dot{ font-size:2.6mm; color:#94a3b8; flex:0 0 auto; }

  /* ---------- ② 곱셈 준비운동 ---------- */
  .warm{ display:grid; grid-template-columns:repeat(4,1fr); gap:3mm 4mm; padding:0 1mm; }
  .warm .cell{
    border:.4mm dashed #c7d2de; border-radius:2mm; padding:2.8mm 1.5mm 2.6mm; text-align:center;
  }
  .warm .ex{ font-size:5.4mm; font-weight:700; letter-spacing:.2mm; line-height:1; }
  /* 답을 쓰는 줄. 4학년 연필 글씨가 들어가려면 4mm 는 떨어져 있어야 한다 */
  .warm .sl{ margin-top:4mm; border-bottom:.45mm solid var(--base); height:.1mm; }
  .timer{
    text-align:center; font-size:3.2mm; font-weight:700; color:var(--blue);
    background:#eef6ff; border:.4mm solid #bcd7f0; border-radius:1.5mm;
    padding:1.4mm; margin-bottom:2.8mm;
  }

  /* ---------- ③ 그림에서 읽어내기 ---------- */
  .figs{ display:flex; gap:4mm; flex-wrap:wrap; }
  .fig{
    flex:1 1 0; min-width:0; border:.4mm solid #d5dee8; border-radius:2mm;
    padding:2.6mm 3mm 2.4mm; background:#fcfdff;
  }
  .fig .draw{ display:flex; justify-content:center; align-items:center; margin-bottom:2.2mm; }
  .fig .ask{ font-size:3.5mm; line-height:1.45; font-weight:600; }
  .fig .ans{
    margin-top:2mm; display:flex; align-items:center; gap:2mm; font-size:3.2mm; color:var(--sub);
  }
  .fig .ans u{ text-decoration:none; flex:1; border-bottom:.45mm solid var(--base); height:5.6mm; }
  /* 수직선처럼 가로로 긴 그림은 반 칸에 넣으면 눈금 숫자가 읽을 수 없게 작아진다 */
  .fig.wide{ flex:0 0 100%; }

  /* 분수막대 : 칸을 나눈 띠. 칠한 칸과 빈 칸의 경계가 분명해야 한다 */
  .bar{ display:flex; border:.5mm solid var(--ink); border-radius:1mm; overflow:hidden; width:100%; }
  .bar span{ flex:1; height:11mm; border-right:.35mm solid var(--ink); }
  /* 띠를 두 줄로 쌓는 그림은 한 줄짜리만큼 높을 필요가 없다. 11mm 씩
     쌓으면 설명까지 합쳐 30mm 를 넘고, 그만큼 2쪽이 밀려난다. */
  .bar.slim span{ height:8mm; }
  .bar span:last-child{ border-right:0; }
  .bar span.on{ background:var(--fill); }
  .barwrap{ width:100%; }
  .barcap{ text-align:center; font-size:2.9mm; color:var(--sub); margin-top:1.2mm; font-weight:700; }

  /* 배열(곱셈의 뜻) : 점을 줄 맞춰 늘어놓는다 */
  .arr{ display:inline-grid; gap:1.6mm; }
  .arr i{
    display:block; width:3.2mm; height:3.2mm; border-radius:50%;
    background:var(--blue); font-style:normal;
  }

  table.tbl{ border-collapse:collapse; width:100%; font-size:3.4mm; }
  table.tbl th, table.tbl td{
    border:.35mm solid #b9c7d6; padding:1.6mm 1mm; text-align:center;
  }
  table.tbl th{ background:var(--bluebg); font-weight:800; }
  table.tbl td.blank{ background:#fffbeb; font-weight:800; color:#b45309; }

  /* ---------- ④ O/X ---------- */
  .tf li{ margin-bottom:__LGAP__mm; font-size:4mm; }
  .tf .r{ display:flex; align-items:center; gap:3mm; }
  .tf .gl{ font-size:2.9mm; color:var(--sub); font-weight:600; }
  .tf .box{ margin-left:auto; display:flex; gap:2mm; flex:0 0 auto; }
  .tf .box i{
    font-style:normal; width:7.4mm; height:7.4mm; border:.4mm solid #9aa8b6;
    border-radius:1.5mm; display:inline-flex; align-items:center; justify-content:center;
    font-size:3.8mm; font-weight:800; color:#9aa8b6;
  }
  ol{ margin:0; padding-left:7mm; }
  ol li::marker{ font-weight:700; color:var(--blue); }

  /* ---------- ⑤ 빈칸 있는 식 ---------- */
  .eq li{ margin-bottom:__LGAP__mm; font-size:4.4mm; font-weight:700; }
  .eq .ko{ font-size:3mm; color:var(--sub); font-weight:600; margin-left:3mm; }

  /* ---------- ⑥ 서술형 ---------- */
  .word .ask{ font-size:3.9mm; line-height:1.55; margin-bottom:2mm; }
  .word .pad{
    border:.4mm dashed #c7d2de; border-radius:2mm; background:#fcfdff;
    height:__PAD__mm; position:relative; margin-bottom:2.2mm;
  }
  .word .pad .lb{
    position:absolute; top:1.4mm; left:2.4mm; font-size:2.9mm; color:#9aa8b6; font-weight:700;
  }
  .word .fin{ display:flex; align-items:center; gap:2.5mm; font-size:3.8mm; font-weight:700; }
  .word .fin u{ text-decoration:none; flex:1; border-bottom:.5mm solid var(--base); height:6mm; }

  .foot{
    flex:0 0 auto; display:flex; align-items:center; gap:3mm;
    border-top:.3mm solid var(--rule); padding-top:2mm; font-size:3mm; color:var(--sub);
  }
  .foot .stars{ margin-left:auto; font-size:4.5mm; letter-spacing:1mm; color:#d1d5db; }

  /* ---------- 정답지 ---------- */
  .answer{ background:#fffdf5; }
  .answer .head{ border-bottom-color:#d97706; }
  .answer .head .tag{ background:#d97706; }
  .answer .q > h2 .no{ background:#d97706; }
  /* 정답지는 세 쪽 중 가장 빽빽하다. 부모용 노트를 덜어내는 대신 서식을
     조여서 담는다 — 노트가 이 자료에서 가장 값진 부분이기 때문이다.
     여기 숫자를 키우면 바로 3쪽이 넘치니 --check 없이 만지지 말 것. */
  .answer .q{ margin-bottom:2.4mm; }
  .answer .q > h2{ margin-bottom:1.2mm; font-size:3.6mm; }
  .answer .q > h2 .no{ width:5.4mm; height:5.4mm; flex:0 0 5.4mm; font-size:3.3mm; }
  .akey{ font-size:__AFS__mm; line-height:1.5; }
  .akey b{ color:#b45309; }
  .akey .note{ color:#6b7280; }
  .tips{ margin-top:2mm; background:#eef6ff; border:.4mm solid #bcd7f0; border-radius:2mm; padding:2.6mm 3mm; }
  .tips h3{ margin:0 0 1.6mm; font-size:3.5mm; color:var(--blue); }
  .tips ol{ padding-left:5.5mm; }
  .tips li{ font-size:__AFS__mm; line-height:1.5; }
  .tips .warn{ margin:1.8mm 0 0; font-size:__AFS__mm; color:#9a3412; line-height:1.5; }

  @media print{
    body{ background:#fff; }
    .toolbar{ display:none !important; }
    .page{ margin:0; box-shadow:none; width:auto; height:273mm; padding:0; }
    .page + .page{ page-break-before:always; }
    body.hideAnswer .answer{ display:none; }
  }
"""

CSS = CSS.replace("__FRACTION_CSS__", FRACTION_CSS)

E = lambda s: html.escape(str(s), quote=False)

# 분수 표기: 3/4 · □/7 · 1 3/4 (대분수는 정수 뒤에 띄어쓰기)
FRAC_RE = re.compile(r'(\d+|□)\s*/\s*(\d+|□)')
BOX = '<span class="bx"></span>'
BOX_IN_FR = '<span class="bx"></span>'


def M(s):
    """이스케이프한 뒤 분수와 빈칸(□)을 그림으로 바꾼다.

    반드시 이 순서여야 한다 — 이스케이프를 나중에 하면 방금 만든 태그가
    글자로 찍힌다. (영어 쪽에서 실제로 당했던 실수와 같은 종류다)
    """
    t = E(s)

    def one(m):
        a, b = m.group(1), m.group(2)
        a = BOX_IN_FR if a == '□' else a
        b = BOX_IN_FR if b == '□' else b
        return f'<span class="fr"><b>{a}</b><i>{b}</i></span>'

    t = FRAC_RE.sub(one, t)
    return t.replace('□', BOX)


def filled_eq(e, answers):
    """정답지용 — 빈칸에 답을 끼워 넣은 완성된 식.

    치환은 M() 을 거친 **뒤** HTML 위에서 한다. 문자열 단계에서 □ 를 답으로
    바꿔 버리면 `□/7` 이 분수로 안 그려진다 (FRAC_RE 가 □ 만 알아본다).
    """
    h = M(e)
    for a in answers:
        h = h.replace(BOX, f'<b>{E(a.strip())}</b>', 1)
    return h


def head(tag, title, sub, meta=True):
    m = ('<div class="meta">이름 <span></span> &nbsp; 날짜 <span></span></div>'
         if meta else '')
    s = f' <small>{E(sub)}</small>' if sub else ''
    return (f'<div class="head"><span class="tag">{E(tag)}</span>'
            f'<h1>{E(title)}{s}</h1>{m}</div>')


def foot(label, stars=True):
    s = '<span class="stars">☆ ☆ ☆ ☆ ☆</span>' if stars else ''
    return f'<div class="foot"><span>{E(label)}</span>{s}</div>'


def qblock(no, ko, hint, inner):
    h = f'<span class="hint">{E(hint)}</span>' if hint else ''
    return (f'<div class="q"><h2><span class="no">{no}</span>'
            f'<span class="ko">{E(ko)}</span>{h}</h2>{inner}</div>')


# ---------------------------------------------------------------- 오늘 배울 것
def r_concept(c):
    pts = ''.join(f'<li>{M(p)}</li>' for p in c['points'])
    ex = ''
    if c.get('example'):
        e = c['example']
        st = '<br>'.join(f'<i>{n}.</i> {M(s)}' for n, s in enumerate(e['steps'], 1))
        ex = ('<div class="ex"><div class="t">이렇게 풀어요</div>'
              f'<div class="qq">{M(e["q"])}</div>'
              f'<div class="st">{st}</div>'
              f'<div class="aa">답 <b>{M(e["a"])}</b></div></div>')
    return (f'<div class="concept"><div class="plabel">'
            f'{E(c.get("label", "📌 오늘 배울 것 — 소리 내어 한 번 읽어요"))}</div>'
            f'<ul>{pts}</ul>{ex}</div>')


# ---------------------------------------------------------------- ① 개념 연결
def r_match(items, right_order):
    left = ''.join(
        f'<div class="row"><span class="chip l num">{M(i["l"])}</span>'
        f'<span class="dot">●</span></div>' for i in items)
    right = ''.join(
        f'<div class="row"><span class="chip r">{M(r)}</span>'
        f'<span class="dot">●</span></div>' for r in right_order)
    return (f'<div class="match"><div class="col left">{left}</div>'
            f'<div class="col right">{right}</div></div>')


# ---------------------------------------------------------------- ② 곱셈 준비운동
def r_warmup(w):
    cells = ''.join(
        f'<div class="cell"><div class="ex num">{M(i["q"])} =</div>'
        f'<div class="sl"></div></div>' for i in w['items'])
    hint = w.get('hint') or '매일 같은 자리에 있습니다 — 분수를 배우는 날에도 곱셈은 계속해요'
    return f'<div class="timer">{E(hint)}</div><div class="warm">{cells}</div>'


# ---------------------------------------------------------------- ③ 그림
def fig_bar(f):
    parts, shade = f['parts'], f.get('shade', 0)
    cells = ''.join(f'<span class="{"on" if i < shade else ""}"></span>'
                    for i in range(parts))
    cap = f.get('cap') or f'똑같이 {parts}칸'
    return f'<div class="barwrap"><div class="bar">{cells}</div><div class="barcap">{M(cap)}</div></div>'


def fig_bars(f):
    """분수막대 두 줄 — 크기 비교와 덧셈의 뜻을 눈으로 보게 한다."""
    out = []
    for row in f['rows']:
        cells = ''.join(f'<span class="{"on" if i < row.get("shade", 0) else ""}"></span>'
                        for i in range(row['parts']))
        cap = row.get('cap', '')
        gap = '2.2mm' if cap else '1.4mm'
        out.append(f'<div class="bar slim" style="margin-bottom:1mm">{cells}</div>'
                   f'<div class="barcap" style="margin:0 0 {gap}">{M(cap)}</div>')
    return f'<div class="barwrap">{"".join(out)}</div>'


def fig_circle(f):
    """원 그림. 분수막대만 계속 보여 주면 '분수 = 띠'로 굳는다."""
    import math
    parts, shade = f['parts'], f.get('shade', 0)
    cx = cy = 50.0
    r = 44.0
    seg = []
    for i in range(parts):
        a0 = -math.pi / 2 + 2 * math.pi * i / parts
        a1 = -math.pi / 2 + 2 * math.pi * (i + 1) / parts
        x0, y0 = cx + r * math.cos(a0), cy + r * math.sin(a0)
        x1, y1 = cx + r * math.cos(a1), cy + r * math.sin(a1)
        big = 1 if (a1 - a0) > math.pi else 0
        fillc = '#f6c445' if i < shade else '#ffffff'
        seg.append(f'<path d="M{cx:.2f},{cy:.2f} L{x0:.2f},{y0:.2f} '
                   f'A{r},{r} 0 {big} 1 {x1:.2f},{y1:.2f} Z" '
                   f'fill="{fillc}" stroke="#1f2937" stroke-width="1.1"/>')
    return (f'<svg viewBox="0 0 100 100" width="26mm" height="26mm" '
            f'role="img">{"".join(seg)}</svg>')


def fig_line(f):
    """수직선. 분수가 '조각'이 아니라 '수'라는 걸 붙잡아 주는 그림이다.

    눈금이 많아지면 눈금 간격을 좁힌다. 간격을 고정해 두면 viewBox 가
    길어지고, 그러면 같은 폭에 욱여넣느라 **눈금 숫자가 읽을 수 없게
    작아진다** — 0과 1이 안 보이는 수직선은 그림이 아니다.
    한 줄을 다 쓰는 그림(wide)은 폭이 두 배 넘으니 넓게 둔다.
    """
    mx, parts = f['max'], f['parts']
    ticks = mx * parts
    step = 26.0 if f.get('wide') else max(11.0, min(26.0, 236.0 / ticks))
    w = ticks * step + 24
    y = 34.0
    out = [f'<line x1="10" y1="{y}" x2="{w - 10:.1f}" y2="{y}" stroke="#1f2937" stroke-width="1.6"/>']
    for i in range(ticks + 1):
        x = 12 + i * step
        whole = (i % parts == 0)
        h = 9 if whole else 5
        out.append(f'<line x1="{x:.1f}" y1="{y - h}" x2="{x:.1f}" y2="{y + h}" '
                   f'stroke="#1f2937" stroke-width="{1.4 if whole else .9}"/>')
        if whole:
            out.append(f'<text x="{x:.1f}" y="{y + 20}" font-size="11" text-anchor="middle" '
                       f'fill="#1f2937" font-weight="700">{i // parts}</text>')
    if f.get('mark') is not None:
        x = 12 + f['mark'] * step
        out.append(f'<path d="M{x:.1f},{y - 12} l-4.5,-8 l9,0 Z" fill="#e0384f"/>')
        out.append(f'<text x="{x:.1f}" y="{y - 23}" font-size="12" text-anchor="middle" '
                   f'fill="#e0384f" font-weight="700">?</text>')
    return (f'<svg viewBox="0 0 {w:.0f} 58" width="100%" height="18mm" '
            f'preserveAspectRatio="xMidYMid meet" role="img">{"".join(out)}</svg>')


def fig_array(f):
    """점 배열 — 곱셈이 '몇 묶음씩 몇 줄'이라는 뜻을 그림으로."""
    rows, cols = f['rows'], f['cols']
    dots = '<i></i>' * (rows * cols)
    return (f'<div class="arr" style="grid-template-columns:repeat({cols},auto)">{dots}</div>')


def fig_table(f):
    th = ''.join(f'<th>{M(h)}</th>' for h in f['head'])
    tr = []
    for row in f['rows']:
        tds = ''.join(
            f'<td class="blank">{M(c)}</td>' if str(c).strip() in ('?', '□') else f'<td>{M(c)}</td>'
            for c in row)
        tr.append(f'<tr>{tds}</tr>')
    return f'<table class="tbl"><tr>{th}</tr>{"".join(tr)}</table>'


DRAW = {'bar': fig_bar, 'bars': fig_bars, 'circle': fig_circle,
        'line': fig_line, 'array': fig_array, 'table': fig_table}


def r_figure(items):
    cards = []
    for f in items:
        unit = f.get('unit', '')
        u = f'<span>{E(unit)}</span>' if unit else ''
        w = ' wide' if f.get('wide') else ''
        cards.append(f'<div class="fig{w}"><div class="draw">{DRAW[f["kind"]](f)}</div>'
                     f'<div class="ask">{M(f["q"])}</div>'
                     f'<div class="ans"><u></u>{u}</div></div>')
    return f'<div class="figs">{"".join(cards)}</div>'


# ---------------------------------------------------------------- ④ O/X
def r_tf(items):
    li = []
    for i in items:
        gl = f'<span class="gl">{E(i["gloss"])}</span>' if i.get('gloss') else ''
        li.append(f'<li><span class="r"><span>{M(i["s"])}</span>{gl}'
                  f'<span class="box"><i>O</i><i>X</i></span></span></li>')
    return f'<ol class="tf">{"".join(li)}</ol>'


# ---------------------------------------------------------------- ⑤ 빈칸 식
def r_eq(items):
    li = []
    for i in items:
        ko = f'<span class="ko">{E(i["ko"])}</span>' if i.get('ko') else ''
        li.append(f'<li><span class="num">{M(i["e"])}</span>{ko}</li>')
    return f'<ol class="eq">{"".join(li)}</ol>'


# ---------------------------------------------------------------- ⑥ 서술형
def r_word(items, pad):
    out = []
    for i in items:
        out.append(f'<div class="word"><div class="ask">{M(i["q"])}</div>'
                   f'<div class="pad"><span class="lb">풀이를 여기에 쓰세요</span></div>'
                   f'<div class="fin"><span>답</span><u></u></div></div>')
    return ''.join(out)


# ---------------------------------------------------------------- 정답지
def answer_key(d):
    def blk(no, ko, inner):
        return (f'<div class="q"><h2><span class="no">{no}</span>'
                f'<span class="ko">{E(ko)}</span></h2><div class="akey">{inner}</div></div>')

    notes = d.get('notes', {})

    def note(k):
        return f'<br><span class="note">{notes[k]}</span>' if notes.get(k) else ''

    a1 = ' &nbsp;·&nbsp; '.join(f'{M(i["l"])} → {M(i["r"])}' for i in d['match'])

    a2 = ' &nbsp;·&nbsp; '.join(
        f'{M(i["q"])} = <b>{M(i["a"])}</b>' for i in d['warmup']['items'])

    a3 = ' &nbsp;&nbsp; '.join(
        f'{n}. <b>{M(i["a"])}</b>' for n, i in enumerate(d['figure'], 1))

    a4 = '<br>'.join(
        f'{n}. <b>{E(i["answer"])}</b> — {M(i["why"])}'
        for n, i in enumerate(d['tf'], 1))

    # 빈칸을 그대로 두고 답만 옆에 적으면 부모가 눈으로 다시 맞춰 봐야 한다.
    # 답을 끼워 넣은 **완성된 식**을 보여 준다 — 그대로 대조하면 채점이 끝나게.
    a5 = '<br>'.join(f'{n}. {filled_eq(i["e"], str(i["a"]).split(","))}'
                     for n, i in enumerate(d['eq'], 1))

    a6 = []
    for n, i in enumerate(d['word'], 1):
        st = ' → '.join(M(s) for s in i.get('steps', []))
        a6.append(f'{n}. <b>{M(i["a"])}</b>' + (f'<br><span class="note">{st}</span>' if st else ''))
    a6 = '<br>'.join(a6)

    parts = [
        blk(1, '개념 연결', a1 + note('match')),
        blk(2, '곱셈 준비운동', a2 + note('warmup')),
        blk(3, '그림에서 읽어내기', a3 + note('figure')),
        blk(4, 'O / X', a4 + note('tf')),
        blk(5, '빈칸 채워 식 완성하기', a5 + note('eq')),
        blk(6, '서술형', a6 + note('word')),
    ]

    steps = d.get('routine') or DEFAULT_ROUTINE
    warn = d.get('warn') or DEFAULT_WARN

    tips = ('<div class="tips"><h3>20분 진행 순서</h3><ol>'
            + ''.join(f'<li>{s}</li>' for s in steps)
            + f'</ol><p class="warn">{warn}</p></div>')

    return ('<section class="page answer">'
            + head('Answer Key · 부모용', d['title'], '정답 & 지도 노트', meta=False)
            + '<div class="body">' + ''.join(parts) + tips + '</div>'
            + foot(f'{d["title"]} · 정답 & 지도 노트', stars=False)
            + '</section>')


DEFAULT_ROUTINE = [
    '<b>0~3분</b> ②번 곱셈 준비운동만 먼저. 시계를 보고 재 주세요 — 오늘 몇 초 걸렸는지 적어 두면 다음 날 비교가 됩니다',
    '<b>3~6분</b> 1쪽 맨 위 「오늘 배울 것」을 아이가 소리 내어 읽기. 부모는 듣기만',
    '<b>6~16분</b> ①③④⑤ 순서대로 연필로 풀기',
    '<b>16~19분</b> ⑥번 서술형 — 답보다 <b>풀이 칸</b>을 먼저 봐 주세요',
    '<b>19~20분</b> 별점 색칠 + "오늘 뭐가 제일 헷갈렸어?" 한 마디',
]

DEFAULT_WARN = (
    '※ <b>②번 곱셈은 틀려도 지우지 마세요.</b> 틀린 자리가 어디인지(구구단인지, 올림인지, 0의 개수인지) '
    '보이는 게 더 중요합니다. 옆에 다시 쓰게 하고 원래 것은 남겨 두세요.')


# ---------------------------------------------------------------- 조립
# 크기 단계. 위에서부터 시도해 A4 에 들어가는 첫 단계를 쓴다.
# 아래로 더 못 내려가는 하한을 둔 것은 일부러다 — 4학년이 읽는 글씨이고
# 정답지는 부모가 읽는 글씨다. 4단계로도 안 들어가면 서식이 아니라
# 내용을 줄일 문제이고, 그때는 빌드를 실패시킨다.
LEVELS = [
    {'__CFS__': '3.9',  '__QGAP__': '4.6', '__LGAP__': '3.2', '__AFS__': '3.15', '_pad': 26},
    {'__CFS__': '3.65', '__QGAP__': '3.7', '__LGAP__': '2.6', '__AFS__': '2.95', '_pad': 22},
    {'__CFS__': '3.45', '__QGAP__': '3.0', '__LGAP__': '2.1', '__AFS__': '2.8',  '_pad': 19},
    {'__CFS__': '3.3',  '__QGAP__': '2.5', '__LGAP__': '1.7', '__AFS__': '2.7',  '_pad': 16},
]


def start_level(d):
    """내용 길이로 첫 시도 단계를 고른다. 맞히려는 게 아니라 헛돌이를 줄이려는 것."""
    c = d['concept']
    ex = c.get('example') or {}
    notes = d.get('notes') or {}
    n = (sum(len(p) for p in c['points'])
         + len(ex.get('q', '')) + sum(len(s) for s in ex.get('steps', []))
         + sum(len(f['q']) for f in d['figure'])
         + sum(len(t['s']) + len(t['why']) for t in d['tf'])
         + sum(len(e['e']) + len(e.get('ko', '')) for e in d['eq'])
         + sum(len(w['q']) for w in d['word'])
         + sum(len(v) for v in notes.values())
         + 26 * sum(e['e'].count('□') for e in d['eq']))
    return 0 if n <= 1500 else (1 if n <= 1900 else 2)


def build(d, level=0):
    sz = dict(LEVELS[level])
    # ⑥ 풀이 칸 — 서술형이 둘이면 자리를 반씩 나눠 쓴다
    pad = sz.pop('_pad') if len(d['word']) == 1 else 15
    css = CSS.replace('__PAD__', str(pad))
    for token, value in sz.items():
        css = css.replace(token, value)
    assert '__' not in css, '치환 안 된 CSS 자리표시자가 남았습니다'

    p1 = ('<section class="page">'
          + head('수학 워크시트 1', d['title'], d.get('title_sub', ''))
          + '<div class="body">'
          + r_concept(d['concept'])
          + qblock(1, '선으로 이으세요.', '왼쪽이 무슨 뜻인지 오른쪽에서 찾아요',
                   r_match(d['match'], d['match_r_order']))
          + qblock(2, '곱셈 준비운동', '매일 하는 자리 — 시간을 재 보세요',
                   r_warmup(d['warmup']))
          + '</div>' + foot(f'{d["title"]} · 1쪽') + '</section>')

    p2 = ('<section class="page">'
          + head('수학 워크시트 2', d['title'], d.get('title_sub', ''))
          + '<div class="body">'
          + qblock(3, '그림을 보고 답하세요.', '', r_figure(d['figure']))
          + qblock(4, '맞으면 O, 틀리면 X 하세요.', '', r_tf(d['tf']))
          + qblock(5, d.get('eq_label', '빈칸을 채워 식을 완성하세요.'), '',
                   r_eq(d['eq']))
          + qblock(6, '풀이를 쓰고 답을 구하세요.', '식을 먼저 쓰면 반은 맞은 거예요',
                   r_word(d['word'], pad))
          + '</div>' + foot(f'{d["title"]} · 2쪽') + '</section>')

    toolbar = (f'<div class="toolbar"><b>{E(d["title"])} 워크시트</b>'
               '<span style="color:#9ca3af">A4 · 문제 2장 + 정답 1장</span>'
               '<a class="sitenav" href="../index.html">← 지도</a>'
               f'<a class="sitenav" href="../learn/unit{d["n"]:02d}.html">📖 배우기</a>'
               '<span class="sp"></span>'
               '<label><input type="checkbox" id="hideAns"> 정답지 빼고 인쇄</label>'
               '<button onclick="window.print()">🖨 인쇄하기</button></div>')

    script = ("<script>var cb=document.getElementById('hideAns');"
              "if(cb){cb.addEventListener('change',function(e){"
              "document.body.classList.toggle('hideAnswer',e.target.checked);});}</script>")

    return ('<!DOCTYPE html>\n<html lang="ko">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
            f'<title>{E(d["title"])} 수학 워크시트 (A4 인쇄용)</title>\n'
            f'<style>{css}</style>\n</head>\n<body>\n'
            + toolbar + p1 + p2 + answer_key(d) + script + '\n</body>\n</html>\n')


# ---------------------------------------------------------------- 검산
TOKEN_OPS = {'+', '-', '×', '÷'}


def parse_expr(s):
    """'1 3/4 + 2/5' 를 Fraction 으로. 못 읽으면 None.

    띄어쓰기로 토큰을 나눈다. 정수 뒤에 바로 분수가 오면 대분수로 묶는다
    ('1 3/4' → 7/4). 그래서 연산자 양옆은 반드시 띄어 써야 한다.
    """
    toks = s.split()
    vals, ops, i = [], [], 0
    want_val = True
    while i < len(toks):
        t = toks[i]
        if want_val:
            if t in TOKEN_OPS:
                return None
            v = to_frac(t)
            if v is None:
                return None
            # 대분수: 정수 다음에 분수가 붙어 오면 합친다
            if '/' not in t and i + 1 < len(toks) and '/' in toks[i + 1]:
                nxt = to_frac(toks[i + 1])
                if nxt is None:
                    return None
                v = v + nxt if v >= 0 else v - nxt
                i += 1
            vals.append(v)
            want_val = False
        else:
            if t not in TOKEN_OPS:
                return None
            ops.append(t)
            want_val = True
        i += 1
    if want_val or not vals:
        return None
    # × ÷ 를 먼저
    k = 0
    while k < len(ops):
        if ops[k] in ('×', '÷'):
            b = vals.pop(k + 1)
            a = vals[k]
            if ops[k] == '÷' and b == 0:
                return None
            vals[k] = a * b if ops[k] == '×' else a / b
            ops.pop(k)
        else:
            k += 1
    out = vals[0]
    for k, op in enumerate(ops):
        out = out + vals[k + 1] if op == '+' else out - vals[k + 1]
    return out


def to_frac(t):
    try:
        if '/' in t:
            a, b = t.split('/')
            return Fraction(int(a), int(b))
        return Fraction(int(t))
    except (ValueError, ZeroDivisionError):
        return None


def check_eq(e, answers):
    """□ 에 정답을 차례로 끼워 넣고 = 양쪽이 같은지 실제로 계산해 본다.

    검산이 가능한데도 눈으로만 보고 넘기면, 틀린 식이 그대로 인쇄되어
    아이가 베껴 외운다. 읽을 수 없는 식이면 (None, 사유) 로 돌려보낸다.
    """
    filled = e
    for a in answers:
        filled = filled.replace('□', a.strip(), 1)
    if '□' in filled:
        return None, '빈칸이 정답 개수보다 많습니다'
    if filled.count('=') != 1:
        return None, "'=' 가 정확히 하나여야 검산할 수 있습니다"
    lhs, rhs = filled.split('=')
    a, b = parse_expr(lhs), parse_expr(rhs)
    if a is None or b is None:
        return None, f'식을 읽지 못했습니다 ({filled.strip()}) — 연산자 양옆을 띄어 쓰세요'
    return a == b, filled.strip()


def validate(d):
    errs, warns = [], []
    for k in ('title', 'concept', 'match', 'match_r_order', 'warmup',
              'figure', 'tf', 'eq', 'word'):
        if k not in d:
            errs.append(f'필수 키 누락: {k}')
    if errs:
        return errs, warns

    # ① 오른쪽 칸은 반드시 섞여 있어야 문제가 된다
    if sorted(i['r'] for i in d['match']) != sorted(d['match_r_order']):
        errs.append('match 의 r 집합과 match_r_order 가 다릅니다 (정답지가 어긋납니다)')
    if [i['r'] for i in d['match']] == d['match_r_order']:
        errs.append('match_r_order 가 원래 순서 그대로입니다 — 섞어야 문제가 됩니다')

    # ② 곱셈은 파이썬이 직접 풀어 본다
    w = d['warmup']['items']
    if len(w) != 8:
        warns.append(f'곱셈 준비운동이 {len(w)}문제입니다 — 4열 2행이라 8문제가 딱 맞습니다')
    for i in w:
        got = parse_expr(i['q'])
        want = to_frac(str(i['a']).strip())
        if got is None:
            errs.append(f'준비운동 "{i["q"]}" 를 계산할 수 없습니다 — 연산자 양옆을 띄어 쓰세요')
        elif want is None:
            errs.append(f'준비운동 "{i["q"]}" 의 정답 "{i["a"]}" 를 수로 읽을 수 없습니다')
        elif got != want:
            errs.append(f'준비운동 오답: {i["q"]} = {i["a"]} → 실제로는 {got}')

    # ③ 그림과 정답이 어긋나면 아이는 영영 확인할 수 없다
    for f in d['figure']:
        if f['kind'] not in DRAW:
            errs.append(f'figure kind "{f["kind"]}" 를 모릅니다 (가능: {", ".join(DRAW)})')
            continue
        if f['kind'] in ('bar', 'circle'):
            if f.get('shade', 0) > f['parts']:
                errs.append(f'figure: 색칠한 칸({f["shade"]})이 전체 칸({f["parts"]})보다 많습니다')
            got = FRAC_RE.search(f['a'])
            if f.get('shade') and got and '□' not in f['a'] and not f.get('why_differs'):
                n, m = got.group(1), got.group(2)
                if (n, m) != (str(f['shade']), str(f['parts'])):
                    warns.append(f'figure: 그림은 {f["parts"]}칸 중 {f["shade"]}칸인데 '
                                 f'정답은 {f["a"]} 입니다 — 색칠한 만큼을 그대로 묻는 문항이 '
                                 f'아니라면 "why_differs" 에 이유를 적어 주세요')
        if f['kind'] == 'line':
            if f.get('mark') is not None and f['mark'] > f['max'] * f['parts']:
                errs.append('figure: 수직선의 표시 위치가 눈금 밖입니다')
        if f['kind'] == 'array':
            got = re.search(r'(\d+)\s*×\s*(\d+)\s*=\s*(\d+)', f['a'])
            if got and int(got.group(3)) != f['rows'] * f['cols']:
                errs.append(f'figure: 배열은 {f["rows"]}×{f["cols"]}={f["rows"]*f["cols"]} 인데 '
                            f'정답이 {got.group(3)} 입니다')

    # ④ 한쪽으로 몰리면 읽지 않고도 만점이 나온다
    o = sum(1 for t in d['tf'] if t['answer'].upper() == 'O')
    if not 0 < o < len(d['tf']):
        errs.append(f'O/X 가 한쪽으로 몰렸습니다 (O {o}/{len(d["tf"])})')

    # ⑤ 빈칸 개수와 정답 개수, 그리고 식이 실제로 성립하는지
    for i in d['eq']:
        nblank = i['e'].count('□')
        answers = [a for a in str(i['a']).split(',')]
        if nblank == 0:
            errs.append(f'eq "{i["e"]}" 에 빈칸(□)이 없습니다')
            continue
        if nblank != len(answers):
            errs.append(f'eq "{i["e"]}" : 빈칸 {nblank}개인데 정답은 {len(answers)}개입니다 '
                        f'(여러 개면 쉼표로 구분)')
            continue
        # 크기 비교(＞ ＜)나 분수 표기 채우기처럼 '='이 없는 문항은 검산할 수
        # 없다. 그럴 때만 nocheck 를 단다 — 검산기가 조용히 통과하는 일이
        # 없도록, 넘어간 문항은 check_data.py 가 개수로 세어 보여 준다.
        if i.get('nocheck'):
            continue
        ok, why = check_eq(i['e'], answers)
        if ok is None:
            errs.append(f'eq "{i["e"]}" 를 검산하지 못했습니다 — {why}. '
                        f'검산할 수 없는 문항이면 "nocheck": true 를 붙이세요')
        elif not ok:
            errs.append(f'eq 오답: {why} 는 성립하지 않습니다')

    if len(d['word']) > 2:
        errs.append('서술형이 셋 이상이면 2쪽이 넘칩니다')

    # 이스케이프되는 필드에 태그를 쓰면 글자로 찍힌다 (notes 만 HTML 이 산다)
    for key in ('match', 'figure', 'tf', 'eq', 'word'):
        for item in d[key]:
            for f, v in item.items():
                if isinstance(v, str) and '<' in v:
                    errs.append(f'{key}.{f} 에 태그(<) — 이 필드는 이스케이프되어 그대로 찍힙니다')

    return errs, warns


# ---------------------------------------------------------------- 레이아웃 검사
LOOSE = ('@media print{ .page{ height:auto !important; '
         'overflow:visible !important; } }</style>')


def fits(html_text):
    """세 쪽이 A4 안에 다 들어가는가.

    `.page` 는 높이 고정 + overflow:hidden 이라 넘친 내용은 쪽수를 늘리지
    않고 **조용히 사라진다** — 눈으로는 안 보인다. 그래서 높이를 풀어 놓은
    사본을 렌더링해 쪽수가 3을 넘는지로 잘림을 잡는다.
    weasyprint 가 없으면 판정할 수 없으므로 None 을 돌려준다.
    """
    try:
        from weasyprint import HTML as WHTML
    except Exception:
        return None
    import logging
    logging.getLogger('weasyprint').setLevel(logging.ERROR)
    loose = html_text.replace('</style>', LOOSE)
    return len(WHTML(string=loose, base_url='.').render().pages) <= 3


def build_fitting(d, verbose=True):
    """A4 에 들어가는 첫 크기 단계로 만든다.

    유닛마다 개념 설명도 부모 노트도 길이가 제각각이라 크기를 고정해 두면
    긴 유닛에서 내용이 밖으로 밀려 사라진다. 사람이 유닛마다 mm 를 맞추는
    대신 **빌더가 직접 재 보고 한 단계씩 줄인다.** 못 맞추면 실패시킨다 —
    그때는 서식이 아니라 내용을 줄일 문제다.
    """
    start = start_level(d)
    for level in range(start, len(LEVELS)):
        html_text = build(d, level)
        ok = fits(html_text)
        if ok is None:
            if verbose:
                print('  (weasyprint 없음 → 레이아웃 검증 건너뜀, 단계 %d 로 만듭니다)' % level)
            return html_text, None
        if ok:
            if verbose:
                room = '' if level == start else f' (단계 {start} → {level} 로 줄임)'
                print(f'  레이아웃 OK — 크기 단계 {level}{room}')
            return html_text, level
    return None, -1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('data')
    ap.add_argument('-o', '--out')
    ap.add_argument('--check', action='store_true',
                    help='(기본 동작. 남겨 둔 것은 예전 명령을 그대로 쓰기 위해서다)')
    a = ap.parse_args()

    d = json.load(open(a.data, encoding='utf-8'))
    errs, warns = validate(d)
    for w in warns:
        print(f'  경고: {w}')
    if errs:
        for e in errs:
            print(f'  오류: {e}')
        sys.exit(1)

    html_text, level = build_fitting(d)
    out = a.out or os.path.splitext(a.data)[0] + '.html'
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)

    if html_text is None:
        # 실패해도 파일은 남긴다 — where_overflow.py 가 이걸 읽어야
        # 어느 쪽이 얼마나 넘치는지 짚어 줄 수 있다.
        open(out, 'w', encoding='utf-8').write(build(d, len(LEVELS) - 1))
        sys.exit(f'  오류: 가장 작은 크기로도 A4 3쪽에 들어가지 않습니다.\n'
                 f'  python3 tools/where_overflow.py {out}\n'
                 f'  로 어느 쪽이 몇 mm 넘치는지 보고 그만큼 내용을 줄이세요.')

    open(out, 'w', encoding='utf-8').write(html_text)
    print(f'생성: {out}')


if __name__ == '__main__':
    main()
