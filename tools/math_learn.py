#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""quiz.json -> 화면용 「배우기」 페이지 HTML

    python3 tools/math_learn.py data/unit01.quiz.json -o learn/unit01.html

**데이터를 따로 쓰지 않는다.** 문제지와 같은 `unitNN.quiz.json` 하나에서
화면 페이지까지 만들어 낸다. 영어 쪽은 read.json 과 quiz.json 을 따로
손으로 썼는데, 그러면 둘이 어긋난다 — 실제로 어긋났었다. 수학은 개념과
문항이 한 덩어리라 나눌 이유가 없다.

화면 페이지가 종이와 다르게 할 수 있는 것만 담는다.
  · 곱셈 준비운동에 **시계** 를 붙인다 (종이로는 부모가 재야 한다)
  · 풀이를 **한 단계씩 펼친다** (종이는 답이 다 보인다)
  · 분수막대를 **직접 칠하고 분모를 바꿔 본다** (종이는 그림이 고정이다)
  · 퀴즈를 틀리면 **그 자리에서 왜 틀렸는지** 말해 준다

영어 읽기 페이지에서 배운 것 하나 — 휴대폰에는 hover 가 없다.
여기서는 hover 로만 드러나는 것을 만들지 않았다. 전부 눌러서 쓴다.
"""
import argparse
import html
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from math_question import M, E, FRACTION_CSS  # noqa: E402

PALETTE = FRACTION_CSS + """
@import url('https://fonts.googleapis.com/css2?family=Jua&family=Gaegu:wght@400;700&display=swap');
:root{
  --paper:#E8F0F7; --grid:#D8E5F0; --ink:#2A3F55; --sub:#6B8299;
  --stamp:#E0384F; --gold:#F2B632; --card:#FFFFFF; --line:#B9CDDD;
  --leaf:#2F8F6B; --leaf-soft:#DEF0E8; --sky:#3F7FA8; --sky-soft:#E4EFF7;
  --fill:#F6C445;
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
.wrap{max-width:760px;margin:0 auto;padding:0 16px 60px}

/* 화면에서는 분수 가로선이 mm 단위로는 너무 얇게 나온다 (인쇄용 값이라).
   화면용으로만 덧칠한다 — FRACTION_CSS 원본은 건드리지 않는다. */
.fr i{border-top-width:2px}
.fr b,.fr i{padding:0 3px}

/* ---------- 툴바 ---------- */
.toolbar{
  position:sticky;top:0;z-index:40;
  background:rgba(232,240,247,.94);border-bottom:1px solid var(--line);
  display:flex;gap:8px;align-items:center;padding:9px 16px;flex-wrap:wrap;
}
.btn{
  font-family:var(--f-display);font-size:15px;cursor:pointer;
  background:var(--card);color:var(--ink);border:2.5px solid var(--ink);
  border-radius:11px;padding:6px 13px;box-shadow:0 3px 0 rgba(42,63,85,.16);
  text-decoration:none;display:inline-flex;align-items:center;gap:5px;
}
.btn:active{transform:translateY(2px);box-shadow:0 1px 0 rgba(42,63,85,.16)}
.btn.go{background:var(--gold)}
.btn.stamp{background:var(--stamp);color:#fff;border-color:var(--stamp)}
.toolbar .sp{flex:1}

/* ---------- 머리 ---------- */
header{text-align:center;padding:24px 0 6px}
header .no{
  display:inline-block;background:var(--stamp);color:#fff;font-size:14px;
  padding:3px 12px;border-radius:99px;letter-spacing:.5px;
}
header h1{margin:10px 0 4px;font-size:clamp(25px,6vw,36px);letter-spacing:-.5px;
  text-shadow:2px 2px 0 #fff,4px 4px 0 var(--line)}
header p{margin:0;font-family:var(--f-hand);font-size:19px;color:var(--sub)}

/* ---------- 구역 ---------- */
section{
  background:var(--card);border:2.5px solid var(--line);border-radius:18px;
  padding:18px 20px 20px;margin-top:18px;box-shadow:var(--shadow);
}
section > h2{
  margin:0 0 12px;font-size:20px;display:flex;align-items:center;gap:8px;
}
section > h2 .ic{font-size:22px}
section > h2 small{font-family:var(--f-hand);font-size:16px;color:var(--sub);font-weight:400}
.lead{margin:0 0 14px;font-family:var(--f-hand);font-size:17px;color:var(--sub)}

/* 오늘 배울 것 */
ul.pts{margin:0;padding-left:20px}
ul.pts li{font-size:17px;line-height:1.7;margin-bottom:7px}

/* ---------- 곱셈 준비운동 ---------- */
.timerbar{
  display:flex;align-items:center;gap:10px;flex-wrap:wrap;
  background:var(--sky-soft);border:2px solid #C6DDEC;border-radius:13px;
  padding:9px 13px;margin-bottom:13px;
}
.clock{font-size:26px;min-width:76px;text-align:center;color:var(--sky)}
.timerbar .note{font-family:var(--f-hand);font-size:16px;color:var(--sub);flex:1;min-width:150px}
.warm{display:grid;grid-template-columns:repeat(auto-fit,minmax(122px,1fr));gap:10px}
.wcell{
  border:2.5px dashed var(--line);border-radius:13px;padding:11px 6px 9px;
  text-align:center;cursor:pointer;background:#fff;
}
.wcell .ex{font-size:21px;white-space:nowrap}
.wcell .av{font-size:20px;color:var(--stamp);margin-top:6px;min-height:26px}
.wcell .av.hide{color:var(--line)}
.wcell.on{border-style:solid;border-color:var(--stamp);background:#FDF0F2}

/* ---------- 같이 풀어 보기 ---------- */
.ex{border:2px solid var(--line);border-radius:14px;padding:14px 16px;margin-bottom:13px;background:#FBFDFF}
.ex .q{font-size:18px;line-height:1.6;margin-bottom:11px}
.ex ol{margin:0;padding-left:22px}
.ex ol li{font-size:17px;line-height:1.65;margin-bottom:6px}
.ex ol li.hidden{display:none}
.ex .ans{
  margin-top:11px;font-size:20px;background:var(--leaf-soft);
  border:2px solid #BFDFD1;border-radius:11px;padding:9px 13px;
}
.ex .ans.hidden{display:none}

/* ---------- 직접 해 보기 ---------- */
.play{text-align:center}
.steppers{display:flex;gap:10px;justify-content:center;align-items:center;flex-wrap:wrap;margin-bottom:14px}
.steppers .lb{font-family:var(--f-hand);font-size:17px;color:var(--sub)}
.step{
  font-family:var(--f-display);font-size:20px;width:38px;height:38px;cursor:pointer;
  background:var(--card);border:2.5px solid var(--ink);border-radius:11px;
  box-shadow:0 3px 0 rgba(42,63,85,.16);
}
.step:active{transform:translateY(2px);box-shadow:0 1px 0 rgba(42,63,85,.16)}
.pbar{display:flex;border:3px solid var(--ink);border-radius:8px;overflow:hidden;margin:0 auto 12px;max-width:520px}
.pbar span{flex:1;height:62px;border-right:2px solid var(--ink);cursor:pointer;background:#fff}
.pbar span:last-child{border-right:0}
.pbar span.on{background:var(--fill)}
.readout{font-size:24px;margin-bottom:6px}
.readout .fr b,.readout .fr i{font-size:.9em}
.hintline{font-family:var(--f-hand);font-size:17px;color:var(--sub);min-height:24px}
.target{
  display:inline-block;background:var(--sky-soft);border:2px solid #C6DDEC;
  border-radius:11px;padding:7px 14px;font-size:18px;margin-bottom:12px;
}
.parr{display:inline-grid;gap:7px;margin-bottom:12px}
.parr i{display:block;width:15px;height:15px;border-radius:50%;background:var(--sky)}

/* ---------- 퀴즈 ---------- */
.qz .item{border-top:2px dashed var(--line);padding-top:14px;margin-top:14px}
.qz .item:first-child{border-top:0;padding-top:0;margin-top:0}
.qz .ask{font-size:18px;line-height:1.6;margin-bottom:10px}
.qz .ask b{color:var(--stamp)}
.opts{display:flex;flex-direction:column;gap:8px}
.opt{
  font-family:var(--f-display);font-size:17px;text-align:left;cursor:pointer;
  background:#fff;border:2.5px solid var(--line);border-radius:12px;padding:10px 14px;
}
.opt.ok{background:var(--leaf-soft);border-color:var(--leaf)}
.opt.no{background:#FDE8EC;border-color:var(--stamp)}
.opt[disabled]{cursor:default}
.why{
  margin-top:9px;font-size:16px;line-height:1.6;background:#FFFBEB;
  border:2px solid #F1DFA8;border-radius:11px;padding:10px 13px;
}
.why.hidden{display:none}
.score{
  margin-top:16px;text-align:center;font-size:21px;background:var(--sky-soft);
  border:2.5px solid #C6DDEC;border-radius:14px;padding:14px;
}
.score.hidden{display:none}
.score .big{font-size:30px;color:var(--stamp)}

/* ---------- 마무리 ---------- */
.close{background:var(--leaf-soft);border-color:#BFDFD1;text-align:center}
.close p{font-size:18px;line-height:1.7;margin:0 0 14px}

@media (max-width:520px){
  section{padding:15px 14px 17px;border-radius:14px}
  .pbar span{height:52px}
  ul.pts li,.ex ol li{font-size:16px}
}
"""


def rng(seed):
    """씨앗이 같으면 늘 같은 순서. 빌드할 때마다 보기 순서가 바뀌면
    아이가 어제 본 화면과 달라지고, 되돌려 볼 수도 없다."""
    s = seed * 2654435761 % 2147483647

    def nxt(n):
        nonlocal s
        s = (s * 1103515245 + 12345) % 2147483648
        return s % n
    return nxt


def shuffled(items, seed):
    out = list(items)
    nxt = rng(seed)
    for i in range(len(out) - 1, 0, -1):
        j = nxt(i + 1)
        out[i], out[j] = out[j], out[i]
    return out


def make_quiz(d):
    """문제지 데이터에서 4지선다·O/X 퀴즈를 뽑는다.

    오답 보기를 지어내지 않고 **같은 문항의 다른 정답들**을 쓴다. 지어낸
    오답은 검산할 수 없지만, 이미 검산을 통과한 값들끼리 섞는 것은 언제나
    안전하다. 게다가 ①번 보기들은 애초에 서로 헷갈리라고 고른 것이라
    오답 보기로 더 좋다.
    """
    out = []
    rights = [m['r'] for m in d['match']]
    for k, m in enumerate(d['match'][:3]):
        others = [r for r in rights if r != m['r']]
        opts = shuffled([m['r']] + others[:3], d['n'] * 10 + k)
        out.append({'ask': f'{m["l"]} 은(는) 무엇일까요?',
                    'opts': opts, 'a': opts.index(m['r']),
                    'why': f'{m["l"]} → {m["r"]}'})
    for k, t in enumerate(d['tf'][:3]):
        opts = ['O — 맞아요', 'X — 틀려요']
        out.append({'ask': t['s'], 'opts': opts,
                    'a': 0 if t['answer'].upper() == 'O' else 1,
                    'why': t['why']})
    return out


def r_warm(d):
    cells = ''.join(
        f'<button class="wcell" type="button" data-a="{E(i["a"])}">'
        f'<div class="ex">{M(i["q"])} =</div>'
        f'<div class="av hide">?</div></button>' for i in d['warmup']['items'])
    return (
        '<div class="timerbar">'
        '<span class="clock" id="clock">0.0초</span>'
        '<button class="btn go" type="button" id="tstart">시작</button>'
        '<button class="btn" type="button" id="tstop">멈춤</button>'
        '<span class="note">여덟 문제를 마음속으로 풀고 나서 눌러 답을 맞춰 보세요. '
        '어제보다 빨라졌으면 그걸로 충분해요</span>'
        f'</div><div class="warm">{cells}</div>')


def r_examples(d):
    exs = []
    c = d['concept'].get('example')
    if c:
        exs.append((c['q'], c['steps'], c['a']))
    for w in d['word']:
        if w.get('steps'):
            exs.append((w['q'], w['steps'], w['a']))

    out = []
    for k, (q, steps, a) in enumerate(exs):
        li = ''.join(f'<li class="hidden">{M(s)}</li>' for s in steps)
        out.append(
            f'<div class="ex" data-ex><div class="q">{M(q)}</div>'
            f'<ol>{li}</ol>'
            f'<div class="ans hidden">답 &nbsp;<b>{M(a)}</b></div>'
            f'<button class="btn go" type="button" data-next style="margin-top:12px">'
            f'한 단계 보기 →</button></div>')
    return ''.join(out)


def r_play(d):
    """직접 해 보기 — 곱셈 유닛은 배열, 분수 유닛은 분수막대."""
    if d['n'] <= 4:
        return (
            '<div class="play">'
            '<div class="steppers">'
            '<span class="lb">줄 수</span>'
            '<button class="step" type="button" data-arr="r-">−</button>'
            '<b id="arow" style="font-size:22px;min-width:26px;display:inline-block">4</b>'
            '<button class="step" type="button" data-arr="r+">+</button>'
            '<span class="lb" style="margin-left:12px">한 줄에</span>'
            '<button class="step" type="button" data-arr="c-">−</button>'
            '<b id="acol" style="font-size:22px;min-width:26px;display:inline-block">6</b>'
            '<button class="step" type="button" data-arr="c+">+</button>'
            '</div>'
            '<div class="parr" id="arr"></div>'
            '<div class="readout" id="aread"></div>'
            '<div class="hintline">줄 수와 한 줄의 개수를 바꿔 보세요. '
            '곱셈은 “몇 개씩 몇 줄”이에요</div></div>')
    return (
        '<div class="play">'
        '<div class="steppers">'
        '<span class="lb">몇 조각으로 나눌까요</span>'
        '<button class="step" type="button" data-frac="-">−</button>'
        '<b id="fparts" style="font-size:22px;min-width:26px;display:inline-block">8</b>'
        '<button class="step" type="button" data-frac="+">+</button>'
        '</div>'
        '<div class="target" id="ftarget"></div>'
        '<div class="pbar" id="pbar"></div>'
        '<div class="readout" id="fread"></div>'
        '<div class="hintline" id="fhint"></div>'
        '<button class="btn go" type="button" id="fnew" style="margin-top:12px">'
        '다른 문제 주세요</button></div>')


JS = r"""
/* ---------- 곱셈 준비운동 ---------- */
(function(){
  var t0=null, iv=null, cl=document.getElementById('clock');
  function tick(){ cl.textContent=((Date.now()-t0)/1000).toFixed(1)+'초'; }
  document.getElementById('tstart').addEventListener('click',function(){
    t0=Date.now(); clearInterval(iv); iv=setInterval(tick,100); tick();
    document.querySelectorAll('.wcell').forEach(function(c){
      c.classList.remove('on');
      var a=c.querySelector('.av'); a.textContent='?'; a.classList.add('hide');
    });
  });
  document.getElementById('tstop').addEventListener('click',function(){ clearInterval(iv); });
  document.querySelectorAll('.wcell').forEach(function(c){
    c.addEventListener('click',function(){
      var a=c.querySelector('.av');
      if(c.classList.toggle('on')){ a.textContent=c.dataset.a; a.classList.remove('hide'); }
      else { a.textContent='?'; a.classList.add('hide'); }
    });
  });
})();

/* ---------- 풀이 한 단계씩 ---------- */
document.querySelectorAll('[data-ex]').forEach(function(box){
  var btn=box.querySelector('[data-next]');
  btn.addEventListener('click',function(){
    var next=box.querySelector('ol li.hidden');
    if(next){ next.classList.remove('hidden');
      if(!box.querySelector('ol li.hidden')) btn.textContent='답 보기 →';
      return; }
    box.querySelector('.ans').classList.remove('hidden');
    btn.remove();
  });
});

/* ---------- 직접 해 보기 : 분수막대 ---------- */
(function(){
  var bar=document.getElementById('pbar'); if(!bar) return;
  var parts=8, on=[], want=0;
  var elParts=document.getElementById('fparts'), read=document.getElementById('fread'),
      hint=document.getElementById('fhint'), tgt=document.getElementById('ftarget');
  function frac(a,b){ return '<span class="fr"><b>'+a+'</b><i>'+b+'</i></span>'; }
  function newTarget(){ want = 1 + Math.floor(Math.random()*(parts-1)); paint(); }
  function draw(){
    bar.innerHTML='';
    for(var i=0;i<parts;i++){
      var s=document.createElement('span');
      if(on[i]) s.className='on';
      (function(k){ s.addEventListener('click',function(){ on[k]=!on[k]; draw(); paint(); }); })(i);
      bar.appendChild(s);
    }
  }
  function paint(){
    var c=on.filter(Boolean).length;
    elParts.textContent=parts;
    tgt.innerHTML='칠해 볼 만큼 &nbsp;'+frac(want,parts);
    read.innerHTML='지금 칠한 만큼 &nbsp;'+frac(c,parts);
    if(c===0) hint.textContent='칸을 눌러서 칠해 보세요';
    else if(c===want) hint.textContent='딱 맞았어요! 🎉';
    else if(c===parts) hint.textContent='다 칠하면 1이에요 — '+parts+'칸이 모두 모였어요';
    else hint.textContent = c<want ? (want-c)+'칸 더 칠하면 돼요' : (c-want)+'칸 지우면 돼요';
  }
  document.querySelectorAll('[data-frac]').forEach(function(b){
    b.addEventListener('click',function(){
      parts += (b.dataset.frac==='+' ? 1 : -1);
      if(parts<2) parts=2; if(parts>12) parts=12;
      on=new Array(parts).fill(false);
      if(want>parts) want=parts;
      draw(); paint();
    });
  });
  document.getElementById('fnew').addEventListener('click',newTarget);
  on=new Array(parts).fill(false); newTarget(); draw(); paint();
})();

/* ---------- 직접 해 보기 : 곱셈 배열 ---------- */
(function(){
  var box=document.getElementById('arr'); if(!box) return;
  var r=4,c=6, read=document.getElementById('aread');
  function draw(){
    box.style.gridTemplateColumns='repeat('+c+',auto)';
    box.innerHTML=new Array(r*c+1).join('<i></i>');
    document.getElementById('arow').textContent=r;
    document.getElementById('acol').textContent=c;
    read.textContent=r+' × '+c+' = '+(r*c);
  }
  document.querySelectorAll('[data-arr]').forEach(function(b){
    b.addEventListener('click',function(){
      var k=b.dataset.arr;
      if(k==='r+'&&r<10) r++; if(k==='r-'&&r>1) r--;
      if(k==='c+'&&c<12) c++; if(k==='c-'&&c>1) c--;
      draw();
    });
  });
  draw();
})();

/* ---------- 확인 퀴즈 ---------- */
(function(){
  var items=document.querySelectorAll('.qz .item'), done=0, good=0;
  items.forEach(function(it){
    var want=+it.dataset.a;
    it.querySelectorAll('.opt').forEach(function(b,i){
      b.addEventListener('click',function(){
        if(it.dataset.done) return;
        it.dataset.done='1'; done++;
        if(i===want){ b.classList.add('ok'); good++; }
        else { b.classList.add('no'); it.querySelectorAll('.opt')[want].classList.add('ok'); }
        it.querySelectorAll('.opt').forEach(function(x){ x.disabled=true; });
        it.querySelector('.why').classList.remove('hidden');
        if(done===items.length){
          var s=document.getElementById('score');
          s.classList.remove('hidden');
          s.innerHTML='<div><span class="big">'+good+'</span> / '+items.length+' 맞았어요</div>'+
            '<div style="font-family:var(--f-hand);font-size:18px;margin-top:8px;color:var(--sub)">'+
            (good===items.length ? '전부 맞았어요. 이제 종이로 가 볼까요?'
             : '틀린 건 위에 왜 그런지 적혀 있어요. 한 번 읽고 종이로 가요') + '</div>';
          s.scrollIntoView({behavior:'smooth',block:'nearest'});
        }
      });
    });
  });
})();
"""


def build(d):
    n = d['n']
    pts = ''.join(f'<li>{M(p)}</li>' for p in d['concept']['points'])

    qz = []
    for q in make_quiz(d):
        opts = ''.join(f'<button class="opt" type="button">{M(o)}</button>' for o in q['opts'])
        qz.append(f'<div class="item" data-a="{q["a"]}">'
                  f'<div class="ask">{M(q["ask"])}</div>'
                  f'<div class="opts">{opts}</div>'
                  f'<div class="why hidden">{M(q["why"])}</div></div>')

    play_title = ('곱셈은 몇 줄일까' if n <= 4 else '분수막대를 칠해 보기')
    play_sub = ('점을 늘렸다 줄였다 해 보세요' if n <= 4
                else '분모를 바꾸면 한 조각의 크기가 달라져요')

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(d['title'])} · 분수 마스터 {n}권</title>
<style>{PALETTE}</style>
</head>
<body>
<div class="toolbar">
  <a class="btn" href="../index.html">← 지도</a>
  <span class="sp"></span>
  <a class="btn go" href="../print/unit{n:02d}.html">🖨 A4 문제지</a>
</div>

<div class="wrap">
<header>
  <span class="no">{n}권</span>
  <h1>{E(d['title'])}</h1>
  <p>{E(d.get('title_sub', ''))}</p>
</header>

<section>
  <h2><span class="ic">📌</span>오늘 배울 것 <small>소리 내어 한 번 읽어요</small></h2>
  <ul class="pts">{pts}</ul>
</section>

<section>
  <h2><span class="ic">⏱</span>곱셈 준비운동 <small>매일 하는 자리</small></h2>
  {r_warm(d)}
</section>

<section>
  <h2><span class="ic">🪜</span>같이 풀어 보기 <small>한 단계씩 눌러서</small></h2>
  <p class="lead">답을 먼저 보지 말고, 다음 단계를 짐작해 보고 눌러요.</p>
  {r_examples(d)}
</section>

<section>
  <h2><span class="ic">✋</span>{play_title} <small>{play_sub}</small></h2>
  {r_play(d)}
</section>

<section class="qz">
  <h2><span class="ic">✅</span>확인 퀴즈 <small>틀려도 괜찮아요, 왜 그런지 알려줄게요</small></h2>
  {''.join(qz)}
  <div class="score hidden" id="score"></div>
</section>

<section class="close">
  <p>여기까지 했으면 이제 <b>연필</b>을 쥘 차례예요.<br>
  종이에 뽑아서 풀면 오늘 것이 진짜로 남아요.</p>
  <a class="btn stamp" href="../print/unit{n:02d}.html">🖨 A4 문제지 뽑으러 가기</a>
  &nbsp;
  <a class="btn" href="../index.html">🗺 지도로 돌아가기</a>
</section>
</div>

<script>{JS}</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('data')
    ap.add_argument('-o', '--out')
    a = ap.parse_args()

    d = json.load(open(a.data, encoding='utf-8'))
    out = a.out or f"learn/unit{d['n']:02d}.html"
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    open(out, 'w', encoding='utf-8').write(build(d))
    print(f'생성: {out}')


if __name__ == '__main__':
    main()
