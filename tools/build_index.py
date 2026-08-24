#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""units.json -> list.html — 부모용 목록

지도(index.html)는 **아이 화면**이다. 날짜·걸린 시간·상태 필터 같은 관리용
표를 거기 넣는 순간 아이 화면이 관리 화면이 된다. 그래서 따로 둔다.

여기에는 지도에 없는 것만 있다 — 언제 했는지, 몇 분 걸렸는지, 무엇을
배우는 권인지, 그리고 각 권의 오늘의 함정(정답지에서 뽑아 온 한 줄).

사용법:
    python3 tools/build_index.py
"""
import html
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = html.escape

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Jua&family=Gaegu:wght@400;700&display=swap');
:root{
  --paper:#E8F0F7; --grid:#D8E5F0; --ink:#2A3F55; --sub:#6B8299;
  --stamp:#E0384F; --gold:#F2B632; --card:#FFFFFF; --line:#B9CDDD;
  --leaf:#2F8F6B; --leaf-soft:#DEF0E8; --sky:#3F7FA8; --sky-soft:#E4EFF7;
  --shadow:0 3px 0 rgba(42,63,85,.13);
  --f-display:'Jua','Malgun Gothic','Apple SD Gothic Neo',sans-serif;
  --f-hand:'Gaegu','Malgun Gothic',cursive;
}
*{box-sizing:border-box}
html,body{margin:0;padding:0}
body{
  font-family:var(--f-display);color:var(--ink);
  background:
    linear-gradient(var(--grid) 1px,transparent 1px) 0 0/26px 26px,
    linear-gradient(90deg,var(--grid) 1px,transparent 1px) 0 0/26px 26px,
    var(--paper);
  -webkit-text-size-adjust:100%;
}
.wrap{max-width:1000px;margin:0 auto;padding:24px 18px 60px}
header{text-align:center;margin-bottom:20px}
header h1{margin:0;font-size:clamp(24px,5vw,34px);
  text-shadow:2px 2px 0 #fff,4px 4px 0 var(--line)}
header p{margin:8px 0 0;font-family:var(--f-hand);font-size:18px;color:var(--sub)}
.btn{
  font-family:var(--f-display);font-size:15px;cursor:pointer;text-decoration:none;
  color:var(--ink);background:var(--card);border:2.5px solid var(--ink);
  border-radius:11px;padding:6px 13px;box-shadow:0 3px 0 rgba(42,63,85,.16);
  display:inline-block;margin:2px;
}
.btn:active{transform:translateY(2px);box-shadow:0 1px 0 rgba(42,63,85,.16)}
.btn.on{background:var(--stamp);color:#fff;border-color:var(--stamp)}
.filters{text-align:center;margin-bottom:18px}
table{width:100%;border-collapse:separate;border-spacing:0 8px}
th{font-size:14px;color:var(--sub);text-align:left;padding:0 12px 4px;font-weight:400}
td{background:var(--card);border-top:2.5px solid var(--line);border-bottom:2.5px solid var(--line);
  padding:11px 12px;vertical-align:top}
tr td:first-child{border-left:2.5px solid var(--line);border-radius:14px 0 0 14px}
tr td:last-child{border-right:2.5px solid var(--line);border-radius:0 14px 14px 0}
tr.done td{background:#FDF0F2;border-color:var(--stamp)}
tr.doing td{background:#FFFBEB;border-color:var(--gold)}
.no{font-size:15px;color:var(--sub);white-space:nowrap}
.nm{font-size:17px;word-break:keep-all}
.sub{font-family:var(--f-hand);font-size:15px;color:var(--sub)}
.zone{font-size:13px;color:var(--sky);white-space:nowrap}
.trap{font-size:14px;line-height:1.55;color:#7a5b1f;max-width:420px}
.trap b{color:var(--stamp)}
.st{font-size:14px;white-space:nowrap}
.when{font-size:14px;color:var(--sub);white-space:nowrap}
.go{white-space:nowrap}
.go a{font-size:13px;padding:4px 9px;border-width:2px}
@media (max-width:760px){
  table,thead,tbody,tr,td,th{display:block}
  thead{display:none}
  tr{margin-bottom:10px}
  td{border:0 !important;border-radius:0 !important;padding:3px 14px}
  tr td:first-child{border-radius:14px 14px 0 0 !important;border-top:2.5px solid var(--line) !important;padding-top:11px}
  tr td:last-child{border-radius:0 0 14px 14px !important;border-bottom:2.5px solid var(--line) !important;padding-bottom:11px}
  tr td{border-left:2.5px solid var(--line) !important;border-right:2.5px solid var(--line) !important}
  .trap{max-width:none}
}
"""

JS = r"""
document.querySelectorAll('[data-f]').forEach(function(b){
  b.addEventListener('click', function(){
    document.querySelectorAll('[data-f]').forEach(function(x){ x.classList.remove('on'); });
    b.classList.add('on');
    var f = b.dataset.f;
    document.querySelectorAll('tbody tr').forEach(function(tr){
      tr.style.display = (f === 'all' || tr.className === f) ? '' : 'none';
    });
  });
});
"""

STATE = {'done': ('완료', 'done'), 'doing': ('학습 중', 'doing'), 'todo': ('아직', 'todo')}


def trap_of(n):
    """정답지의 ④번 지도 노트 첫 문장을 그 권의 '오늘의 함정'으로 뽑아 온다.

    부모가 목록만 훑어도 어느 권이 왜 어려운지 보이게 하려는 것이다.
    없으면 조용히 비운다 — 목록은 관리용이지 검사기가 아니다.
    """
    p = os.path.join(ROOT, 'data', f'unit{n:02d}.quiz.json')
    if not os.path.exists(p):
        return ''
    note = (json.load(open(p, encoding='utf-8')).get('notes') or {}).get('tf', '')
    # 문장 끝 바로 뒤에 </b> 가 붙어 있는 경우가 흔하다. 그걸 감안하지 않고
    # 자르면 문장 끝을 못 찾고 다음 문장 한가운데서 끊긴다.
    # 첫 문장은 "2번이 오늘의 핵심입니다." 처럼 짧고 알맹이가 없는 경우가
    # 많다. 알맹이는 그다음 문장에 있으니, 짧으면 한 문장 더 가져온다.
    rest, parts = note.strip(), []
    while rest and sum(len(x) for x in parts) < 46:
        m = re.match(r'(.*?[.요다](?:</b>)?)(?:\s+|$)', rest, re.S)
        if not m:
            parts.append(rest)
            break
        parts.append(m.group(1))
        rest = rest[m.end():]
    frag = ' '.join(parts)
    # 문장 단위로 잘라 오는 것이라 <b> 가 반쪽만 딸려 올 수 있다. 그대로 두면
    # 그 뒤 표 전체가 굵게 나온다 — 잘린 태그는 여기서 닫아 준다.
    return frag + '</b>' * (frag.count('<b>') - frag.count('</b>'))


def main():
    data = json.load(open(os.path.join(ROOT, 'units.json'), encoding='utf-8'))
    rows = []
    for g in data['groups']:
        for u in g['units']:
            n = u['n']
            label, cls = STATE.get(u.get('status', 'todo'), STATE['todo'])
            when = u.get('date') or '—'
            mins = f"{u['min']}분" if u.get('min') else ''
            go = (f'<a class="btn" href="learn/unit{n:02d}.html">📖</a>'
                  f'<a class="btn" href="print/unit{n:02d}.html">🖨</a>'
                  if u.get('ready') else '<span class="sub">준비 중</span>')
            rows.append(f"""    <tr class="{cls}">
      <td class="no">{n}권</td>
      <td><div class="nm">{E(u['nm'])}</div><div class="sub">{E(u.get('sub', ''))}</div></td>
      <td class="zone">{E(g.get('ico', ''))} {E(g['theme'])}</td>
      <td class="trap">{trap_of(n)}</td>
      <td class="st">{label}</td>
      <td class="when">{E(when)} {mins}</td>
      <td class="go">{go}</td>
    </tr>""")

    total = sum(len(g['units']) for g in data['groups'])
    out = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>부모용 목록 · {E(data['subtitle'])}</title>
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
<header>
  <h1>부모용 목록</h1>
  <p>{E(data['subtitle'])} · {total}권 — 언제 했고, 어디가 함정인지</p>
  <div style="margin-top:14px"><a class="btn" href="index.html">🗺 지도로</a></div>
</header>

<div class="filters">
  <button class="btn on" data-f="all">전체</button>
  <button class="btn" data-f="done">완료</button>
  <button class="btn" data-f="doing">학습 중</button>
  <button class="btn" data-f="todo">아직</button>
</div>

<table>
  <thead><tr>
    <th>권</th><th>제목</th><th>구역</th><th>오늘의 함정 (정답지에서)</th>
    <th>상태</th><th>학습일</th><th>열기</th>
  </tr></thead>
  <tbody>
{chr(10).join(rows)}
  </tbody>
</table>

<p class="sub" style="text-align:center;margin-top:26px">
  학습일과 걸린 시간은 <code>units.json</code> 에 적어 두면 여기에 나옵니다.<br>
  아이가 지도에서 찍은 도장은 그 기기에만 남으니, 지도 아래 「진도 복사하기」로 옮겨 적으세요.
</p>
</div>
<script>{JS}</script>
</body>
</html>
"""
    open(os.path.join(ROOT, 'list.html'), 'w', encoding='utf-8').write(out)
    print(f'생성: list.html ({total}권)')


if __name__ == '__main__':
    main()
