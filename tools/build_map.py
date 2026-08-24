#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""units.json -> index.html — 「분수 마스터」 지도

아이가 보는 화면이다. 15권이 네 구역으로 길에 늘어서 있고, 한 권을 끝내면
그 칸에 도장을 찍는다. 구역을 다 채우면 색종이가 쏟아진다.

도장은 두 군데에서 온다.
  units.json 의 status:"done"  → 지도에 심어 두는 씨앗(SEED). 저장소의 기록.
  브라우저 localStorage         → 아이가 직접 찍은 도장. 그 기기에만 남는다.
씨앗이 늘어나면(내가 units.json 을 고치면) **새로 늘어난 것만** 더한다 —
아이가 일부러 빼 놓은 도장을 되살리지 않기 위해서다.

날짜·소요시간 같은 관리용 표는 여기에 넣지 않는다. 넣는 순간 아이 화면이
관리 화면이 된다. 그건 list.html 쪽 몫이다.

사용법:
    python3 tools/build_map.py
"""
import html
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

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

/* ---------- 머리 ---------- */
.top{max-width:920px;margin:0 auto;padding:24px 18px 6px;text-align:center;position:relative}
.top h1{
  margin:0;font-size:clamp(28px,7vw,44px);letter-spacing:-.5px;
  text-shadow:2px 2px 0 #fff, 4px 4px 0 var(--line);
}
.top h1 .em{color:var(--stamp)}
.top p{margin:8px 0 0;font-family:var(--f-hand);font-size:19px;color:var(--sub)}
.guidebtn{
  position:absolute;right:18px;top:24px;font-family:var(--f-display);font-size:14px;
  background:var(--card);border:2.5px solid var(--ink);border-radius:11px;
  padding:6px 12px;cursor:pointer;box-shadow:0 3px 0 rgba(42,63,85,.16);
}
.guidebtn:active{transform:translateY(2px);box-shadow:0 1px 0 rgba(42,63,85,.16)}

/* 진행 게이지 */
.gauge{max-width:520px;margin:18px auto 0}
.gauge .nums{display:flex;align-items:baseline;justify-content:center;gap:6px;margin-bottom:7px}
.gauge .big{font-size:34px;color:var(--stamp);line-height:1}
.gauge .of{font-size:17px;color:var(--sub)}
.bar{height:20px;border-radius:99px;background:#fff;border:2.5px solid var(--ink);
  overflow:hidden;box-shadow:var(--shadow)}
.bar i{display:block;height:100%;width:0;background:linear-gradient(90deg,var(--gold),var(--stamp));
  transition:width .5s ease}
#note{margin-top:9px;font-family:var(--f-hand);font-size:18px;color:var(--sub)}
#memwarn{margin-top:8px;font-size:14px;color:var(--stamp)}

/* ---------- 길 ---------- */
#trail{max-width:920px;margin:0 auto;padding:22px 18px 40px}
.zone{margin-bottom:26px;position:relative}
.sign{
  display:flex;align-items:center;gap:11px;background:var(--card);
  border:2.5px solid var(--ink);border-radius:15px;padding:9px 15px;
  box-shadow:var(--shadow);margin-bottom:14px;position:relative;
}
.sign .ico{font-size:26px}
.sign .nm{font-size:19px}
.sign .rng{font-family:var(--f-hand);font-size:16px;color:var(--sub)}
.sign .ribbon{
  display:none;position:absolute;right:13px;top:50%;transform:translateY(-50%);
  background:var(--leaf);color:#fff;font-size:14px;padding:4px 12px;border-radius:99px;
}
.zone.clear .sign{background:var(--leaf-soft);border-color:var(--leaf)}
.zone.clear .sign .ribbon{display:block}

.tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(148px,1fr));gap:13px}
.tile{
  position:relative;font-family:var(--f-display);cursor:pointer;text-align:center;
  background:var(--card);border:2.5px solid var(--ink);border-radius:16px;
  padding:13px 9px 11px;box-shadow:var(--shadow);color:var(--ink);
}
.tile:active{transform:translateY(2px);box-shadow:0 1px 0 rgba(42,63,85,.16)}
.tile .no{
  position:absolute;left:8px;top:7px;font-size:13px;color:var(--sub);
}
.tile .ico{display:block;font-size:32px;line-height:1.2;margin:6px 0 5px}
.tile .nm{display:block;font-size:15px;line-height:1.3;word-break:keep-all}
.tile .sub{display:block;font-family:var(--f-hand);font-size:14px;color:var(--sub);margin-top:3px}
.tile .stamp{
  display:none;position:absolute;right:-6px;top:-9px;transform:rotate(-14deg);
  background:var(--stamp);color:#fff;font-size:14px;padding:3px 10px;
  border:2.5px solid #fff;border-radius:99px;box-shadow:0 2px 0 rgba(42,63,85,.2);
}
.tile.done{background:#FDF0F2;border-color:var(--stamp)}
.tile.done .stamp{display:block}
.tile.here{border-color:var(--gold);box-shadow:0 0 0 4px rgba(242,182,50,.35),var(--shadow)}
.tile .me{position:absolute;left:-4px;bottom:-10px;font-size:24px}
.tile.pending{opacity:.5;border-style:dashed;cursor:default}
.tile.pressing{animation:pop .5s}
@keyframes pop{0%{transform:scale(1)}35%{transform:scale(1.09)}100%{transform:scale(1)}}

.goal{
  text-align:center;background:var(--leaf-soft);border:2.5px dashed var(--leaf);
  border-radius:18px;padding:20px;margin-top:8px;
}
.goal .f{font-size:38px}
.goal .t{font-size:21px;margin-top:5px}
.goal .s{font-family:var(--f-hand);font-size:17px;color:var(--sub);margin-top:4px}

/* ---------- 아래 단추 ---------- */
.tools{max-width:920px;margin:0 auto;padding:0 18px 60px;text-align:center}
.tools button{
  font-family:var(--f-display);font-size:15px;cursor:pointer;margin:0 5px 8px;
  background:var(--card);border:2.5px solid var(--ink);border-radius:11px;
  padding:7px 14px;box-shadow:0 3px 0 rgba(42,63,85,.16);
}
.tools button:active{transform:translateY(2px);box-shadow:0 1px 0 rgba(42,63,85,.16)}
#progress{
  margin-top:12px;font-family:var(--f-hand);font-size:16px;color:var(--sub);
  background:#fff;border:2px dashed var(--line);border-radius:11px;padding:11px;
  word-break:break-all;
}

/* ---------- 카드(칸을 눌렀을 때) ---------- */
#back{
  display:none;position:fixed;inset:0;background:rgba(42,63,85,.45);
  z-index:60;align-items:center;justify-content:center;padding:18px;
}
#back.on{display:flex}
.pop{
  background:var(--card);border:3px solid var(--ink);border-radius:22px;
  padding:24px 22px;max-width:340px;width:100%;text-align:center;
  box-shadow:0 6px 0 rgba(42,63,85,.25);
}
.pop .ico{font-size:52px;line-height:1}
.pop .no{font-size:14px;color:var(--sub);margin-top:6px}
.pop h3{margin:4px 0 2px;font-size:23px}
.pop .sub{font-family:var(--f-hand);font-size:17px;color:var(--sub);margin-bottom:16px}
.pop .btn{
  display:block;width:100%;font-family:var(--f-display);font-size:17px;cursor:pointer;
  text-decoration:none;color:var(--ink);background:var(--card);
  border:2.5px solid var(--ink);border-radius:13px;padding:11px;margin-bottom:9px;
  box-shadow:0 3px 0 rgba(42,63,85,.16);
}
.pop .btn:active{transform:translateY(2px);box-shadow:0 1px 0 rgba(42,63,85,.16)}
.pop .btn.go{background:var(--gold)}
.pop .btn.stamp{background:var(--stamp);color:#fff;border-color:var(--stamp)}
.pop .btn.undo{background:#fff;color:var(--sub)}
.pop .close{background:none;border:0;font-family:var(--f-hand);font-size:16px;
  color:var(--sub);cursor:pointer;margin-top:4px}

/* ---------- 안내 ---------- */
#guideback{display:none;position:fixed;inset:0;background:rgba(42,63,85,.45);z-index:70}
#guideback.on{display:block}
#guide{
  position:fixed;top:0;right:0;bottom:0;width:min(460px,100%);z-index:80;
  background:var(--paper);border-left:3px solid var(--ink);
  transform:translateX(101%);transition:transform .3s ease;overflow-y:auto;
}
#guide.on{transform:translateX(0)}
#guide .gin{padding:22px 20px 60px}
#guide h2{margin:0 0 4px;font-size:24px}
#guide .gsub{font-family:var(--f-hand);font-size:17px;color:var(--sub);margin:0 0 18px}
#guide h3{margin:22px 0 9px;font-size:18px;color:var(--sky)}
#guide p,#guide li{font-size:16px;line-height:1.7}
#guide ol,#guide ul{padding-left:20px;margin:0}
#guide .box{background:var(--card);border:2.5px solid var(--line);border-radius:14px;
  padding:14px 16px;margin-top:10px;box-shadow:var(--shadow)}
#guide .box.hi{background:#FFFBEB;border-color:#F1DFA8}
#guide .q6{display:grid;gap:8px;margin-top:10px}
#guide .q6 div{background:var(--card);border:2px solid var(--line);border-radius:11px;
  padding:9px 12px;font-size:15px;display:flex;gap:9px;align-items:baseline}
#guide .q6 b{color:var(--stamp);flex:0 0 auto}
#guideclose{
  position:sticky;top:0;float:right;font-family:var(--f-display);font-size:15px;
  background:var(--card);border:2.5px solid var(--ink);border-radius:11px;
  padding:6px 12px;cursor:pointer;box-shadow:0 3px 0 rgba(42,63,85,.16);
}

/* ---------- 색종이 ---------- */
.conf{position:fixed;inset:0;pointer-events:none;z-index:90;overflow:hidden}
.conf span{position:absolute;width:11px;height:16px;border-radius:2px;animation:fall linear forwards}
@keyframes fall{to{transform:translateY(118vh) rotate(720deg);opacity:.2}}

@media (max-width:520px){
  .guidebtn{position:static;display:inline-block;margin-top:12px}
  .tiles{grid-template-columns:repeat(auto-fill,minmax(132px,1fr));gap:10px}
}
"""

JS = r"""
const TOTAL = ZONES.reduce((n,z)=>n+z.u.length, 0);
const KEY = 'mathmap.done.v1';
let done = new Set(SEED), memOnly = false;

/* units.json 의 완료 기록(SEED)과 이 기기의 도장을 합친다.
   저장할 때 그때의 SEED 를 함께 남겨 두고, 다음에 열 때 그 사이 새로
   완료로 바뀐 것만 더한다 — 아이가 일부러 뺀 도장은 되살리지 않는다.
   localStorage 자체가 막힌 브라우저가 있으므로 전부 try/catch 로 감싸고,
   저장이 안 되면 화면에 알린다. */
function load(){
  try{
    const raw = localStorage.getItem(KEY);
    if(!raw){ save(); return; }
    const o = JSON.parse(raw);
    done = new Set(o.done || []);
    const seen = new Set(o.seed || []);
    SEED.forEach(n=>{ if(!seen.has(n)) done.add(n); });
    save();
  }catch(e){ memOnly = true; }
}
function save(){
  try{ localStorage.setItem(KEY, JSON.stringify({done:[...done], seed:SEED})); }
  catch(e){ memOnly = true; }
}

const pad = n => String(n).padStart(2,'0');
const all = ZONES.flatMap(z=>z.u);
const byNo = Object.fromEntries(all.map(u=>[u.n,u]));

function build(){
  const t = document.getElementById('trail');
  t.innerHTML = '';
  ZONES.forEach(z=>{
    const el = document.createElement('section');
    el.className = 'zone';
    el.dataset.zone = z.nm;
    el.innerHTML =
      '<div class="sign"><span class="ribbon">클리어!</span>' +
        '<div class="ico">' + z.ico + '</div>' +
        '<div><div class="nm">' + z.nm + '</div>' +
        '<div class="rng">' + z.u[0].n + '~' + z.u[z.u.length-1].n + '권</div></div>' +
      '</div><div class="tiles"></div>';
    const box = el.querySelector('.tiles');
    z.u.forEach(u=>{
      const b = document.createElement('button');
      b.className = 'tile' + (u.ready ? '' : ' pending');
      b.dataset.no = u.n;
      b.setAttribute('aria-label', u.n + '권 ' + u.nm + (u.ready ? '' : ' (자료 준비 중)'));
      b.innerHTML = '<span class="no">' + u.n + '</span>' +
        '<span class="ico">' + u.ico + '</span>' +
        '<span class="nm">' + u.nm + '</span>' +
        '<span class="sub">' + u.sub + '</span>' +
        '<span class="stamp">완료</span>';
      if(u.ready) b.addEventListener('click', ()=>open(u.n));
      else b.disabled = true;
      box.appendChild(b);
    });
    t.appendChild(el);
  });
  const g = document.createElement('div');
  g.className = 'goal';
  g.innerHTML = '<div class="f">👑</div><div class="t">' + TOTAL + '권 완주 — 분수 마스터!</div>' +
                '<div class="s">곱셈부터 대분수의 뺄셈까지, 여기까지 오면 진짜 다 한 거야</div>';
  t.appendChild(g);
}

function paint(){
  const n = done.size;
  document.getElementById('cnt').textContent = n;
  document.getElementById('bar').style.width = (n/TOTAL*100) + '%';

  let here = 0;
  for(const u of all){ if(!done.has(u.n)){ here = u.n; break; } }

  document.querySelectorAll('.tile').forEach(b=>{
    const no = +b.dataset.no, is = done.has(no);
    b.classList.toggle('done', is);
    b.classList.toggle('here', no === here);
    b.setAttribute('aria-pressed', is);
    const old = b.querySelector('.me'); if(old) old.remove();
    if(no === here){
      const m = document.createElement('span');
      m.className = 'me'; m.textContent = '🐣'; m.setAttribute('aria-hidden','true');
      b.appendChild(m);
    }
  });

  ZONES.forEach(z=>{
    document.querySelector('.zone[data-zone="' + z.nm + '"]')
      .classList.toggle('clear', z.u.every(u=>done.has(u.n)));
  });

  const note = document.getElementById('note');
  if(n === 0) note.textContent = '첫 도장을 찍어 보자!';
  else if(n === TOTAL) note.textContent = TOTAL + '권 전부 끝! 분수 마스터 👑';
  else note.textContent = here + '권 ' + byNo[here].nm + ' 차례 · ' + (TOTAL-n) + '권 남았어';

  document.getElementById('memwarn').hidden = !memOnly;
}

let cur = null;
function open(no){
  cur = no;
  const u = byNo[no];
  document.getElementById('popIco').textContent = u.ico;
  document.getElementById('popNo').textContent = no + '권';
  document.getElementById('popNm').textContent = u.nm;
  document.getElementById('popSub').textContent = u.sub;
  document.getElementById('popLearn').href = 'learn/unit' + pad(no) + '.html';
  document.getElementById('popPrint').href = 'print/unit' + pad(no) + '.html';
  const s = document.getElementById('popStamp'), is = done.has(no);
  s.textContent = is ? '도장 빼기' : '도장 쾅! 찍기';
  s.className = is ? 'btn undo' : 'btn stamp';
  document.getElementById('back').classList.add('on');
  s.focus();
}
function close(){ document.getElementById('back').classList.remove('on'); cur = null; }

function toggle(){
  if(cur == null) return;
  const no = cur, was = done.has(no);
  const zone = ZONES.find(z=>z.u.some(u=>u.n === no));
  const wasClear = zone.u.every(u=>done.has(u.n));

  was ? done.delete(no) : done.add(no);
  save(); close(); paint();

  if(!was){
    const b = document.querySelector('.tile[data-no="' + no + '"]');
    if(b){ b.classList.add('pressing'); setTimeout(()=>b.classList.remove('pressing'), 500); }
    if(!wasClear && zone.u.every(u=>done.has(u.n))) party();
  }
}

function party(){
  if(matchMedia('(prefers-reduced-motion:reduce)').matches) return;
  const c = document.createElement('div'); c.className = 'conf';
  const cols = ['#E0384F','#F2B632','#3F7FA8','#2F8F6B','#B47EE0'];
  for(let i=0;i<44;i++){
    const s = document.createElement('span');
    s.style.left = Math.random()*100 + 'vw';
    s.style.top = (-12 - Math.random()*22) + 'vh';
    s.style.background = cols[i%cols.length];
    s.style.animationDelay = (Math.random()*.5) + 's';
    s.style.animationDuration = (1.2 + Math.random()*.8) + 's';
    c.appendChild(s);
  }
  document.body.appendChild(c);
  setTimeout(()=>c.remove(), 2600);
}

/* 도장은 이 기기에만 남는다. 저장소(units.json)에 옮겨 적으려면
   이 줄을 복사해서 넘기면 된다 — 집·회사 어디서 열어도 같아진다. */
function copyProgress(){
  const txt = '완료 ' + done.size + '/' + TOTAL + ' — ' +
              [...done].sort((a,b)=>a-b).join(', ');
  const out = document.getElementById('progress');
  out.textContent = txt;
  out.hidden = false;
  try{ navigator.clipboard.writeText(txt); }catch(e){}
}

/* ---------- 안내 ---------- */
const guide = document.getElementById('guide');
const guideback = document.getElementById('guideback');
function showGuide(){
  guide.classList.add('on'); guideback.classList.add('on');
  guide.setAttribute('aria-hidden','false');
  document.body.style.overflow = 'hidden';
  document.getElementById('guideclose').focus();
}
function hideGuide(){
  guide.classList.remove('on'); guideback.classList.remove('on');
  guide.setAttribute('aria-hidden','true');
  document.body.style.overflow = '';
  document.getElementById('guideopen').focus();
}
document.getElementById('guideopen').addEventListener('click', showGuide);
document.getElementById('guideclose').addEventListener('click', hideGuide);
guideback.addEventListener('click', hideGuide);

document.getElementById('popStamp').addEventListener('click', toggle);
document.getElementById('popClose').addEventListener('click', close);
document.getElementById('back').addEventListener('click', e=>{
  if(e.target.id === 'back') close();
});
document.addEventListener('keydown', e=>{
  if(e.key !== 'Escape') return;
  if(cur != null) close();
  else if(guide.classList.contains('on')) hideGuide();
});
document.getElementById('copy').addEventListener('click', copyProgress);
document.getElementById('reset').addEventListener('click', ()=>{
  if(!confirm('도장을 전부 지울까요?')) return;
  done = new Set(); save(); paint();
});

load(); build(); paint();
"""

GUIDE = """
<div id="guideback"></div>
<aside id="guide" aria-hidden="true" aria-label="이 자료 쓰는 법">
  <div class="gin">
  <button id="guideclose">닫기 ✕</button>
  <h2>하루 20분, 열다섯 번</h2>
  <p class="gsub">곱셈 네 권을 깔고, 분수 열한 권으로 갑니다.</p>

  <h3>왜 곱셈부터인가</h3>
  <div class="box">
    <p style="margin:0">분수는 곱셈 위에 서 있습니다. <b>대분수를 가분수로 바꾸는 것</b>도
    (자연수 × 분모 + 분자), <b>전체의 몇 분의 몇을 구하는 것</b>도 곱셈입니다.
    곱셈이 흔들리면 분수에서 반드시 다시 막힙니다.</p>
  </div>
  <div class="box hi">
    <p style="margin:0">그래서 <b>5권부터 분수로 넘어간 뒤에도 문제지 ②번은 계속 곱셈</b>입니다.
    매일 8문제, 열다섯 번. 분수 진도를 멈추지 않으면서 곱셈을 깔아 두는 자리예요.</p>
  </div>

  <h3>20분이 이렇게 흘러갑니다</h3>
  <div class="box">
  <ol>
    <li><b>0~3분</b> ②번 곱셈 준비운동만 먼저. 시계로 재 주세요</li>
    <li><b>3~6분</b> 1쪽 맨 위 「오늘 배울 것」을 아이가 소리 내어 읽기</li>
    <li><b>6~16분</b> ①③④⑤ 순서대로 연필로 풀기</li>
    <li><b>16~19분</b> ⑥번 서술형 — 답보다 <b>풀이 칸</b>을 먼저 봐 주세요</li>
    <li><b>19~20분</b> 별점 색칠 + "오늘 뭐가 제일 헷갈렸어?"</li>
  </ol>
  </div>

  <h3>여섯 문항이 매번 같은 순서로</h3>
  <p style="margin:0;color:var(--sub);font-size:15px">형식이 고정돼 있으면 아이가
  "뭘 하라는 거지"에 힘을 안 씁니다.</p>
  <div class="q6">
    <div><b>1</b><span>개념 연결 — 식·용어를 뜻과 선으로 잇기</span></div>
    <div><b>2</b><span>곱셈 준비운동 — 매일 8문제, 시간을 재요</span></div>
    <div><b>3</b><span>그림에서 읽어내기 — 분수막대·원·수직선</span></div>
    <div><b>4</b><span>O / X — 아이들이 실제로 하는 오해를 정면으로</span></div>
    <div><b>5</b><span>빈칸 있는 식 — □를 채워 식을 완성</span></div>
    <div><b>6</b><span>서술형 한 문제 — 답보다 풀이를 봅니다</span></div>
  </div>

  <h3>정답지에 「할 말」이 적혀 있습니다</h3>
  <div class="box">
    <p style="margin:0">A4 셋째 장은 부모용입니다. 정답만이 아니라
    <b>아이가 틀렸을 때 뭐라고 말해야 하는지</b>가 그대로 적혀 있어요.
    수학을 오래 놓으셨어도 그 문장을 읽어 주시면 됩니다.</p>
    <p style="margin:10px 0 0;color:var(--sub);font-size:15px">예: "4 × 5 = 20 에 0이 이미
    하나 있다는 걸 못 보는 아이가 아주 많아요. 틀려도 정상입니다 — 20을 손으로 가리키며
    '여기 0이 하나 있지?' 하고 물어 주세요."</p>
  </div>

  <h3>화면으로 익히고, 종이로 풉니다</h3>
  <div class="box">
    <p style="margin:0"><b>배우기</b> 화면에서는 준비운동에 시계가 붙고, 풀이가 한 단계씩
    펼쳐지고, 분수막대를 직접 칠해 볼 수 있습니다. 분모를 바꾸면 한 조각의 크기가 달라지는
    것도 손으로 만져 볼 수 있어요.</p>
    <p style="margin:10px 0 0"><b>문제지</b>는 A4 3장입니다 — 문제 2장 + 부모용 정답 1장.
    인쇄는 배율 100%, <b>「배경 그래픽」을 켜고</b> 뽑으세요.
    정답지를 빼고 뽑는 체크상자도 있습니다.</p>
  </div>

  <h3>도장은 어디에 남나</h3>
  <div class="box">
    <p style="margin:0">아이가 찍은 도장은 <b>그 기기의 브라우저에만</b> 남습니다.
    기기를 바꾸면 따라가지 않아요. 지도 아래 <b>「진도 복사하기」</b>로 목록을 뽑아
    저장소의 <code>units.json</code> 에 옮겨 적으면 그때부터 어디서 열어도 같아집니다.</p>
  </div>

  <button class="guidebtn" style="position:static;margin-top:22px" onclick="document.getElementById('guideclose').click()">
    🗺 지도로 돌아가기</button>
  </div>
</aside>
"""


def main():
    data = json.load(open(os.path.join(ROOT, "units.json"), encoding="utf-8"))
    units = [u for g in data["groups"] for u in g["units"]]
    seed = [u["n"] for u in units if u.get("status") == "done"]

    def unit(u):
        return {"n": u["n"], "nm": u["nm"], "sub": u.get("sub", ""),
                "ico": u.get("ico", "📘"), "ready": bool(u.get("ready"))}

    zones = [{"nm": g["theme"], "ico": g.get("ico", "📍"),
              "u": [unit(u) for u in g["units"]]} for g in data["groups"]]

    data_js = (f"const ZONES={json.dumps(zones, ensure_ascii=False)};\n"
               f"const SEED={json.dumps(seed)};")

    E = html.escape
    out = f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(data['subtitle'])} · {E(data['course'])}</title>
<meta name="description" content="초등 4학년 수학 「분수 마스터」 — 하루 20분, 곱셈 4권 + 분수 11권. 화면으로 익히고 A4로 뽑아 풉니다.">
<style>{CSS}</style>
</head>
<body>

<div class="top">
  <button class="guidebtn" id="guideopen">📋 안내 보기</button>
  <h1>분수 <span class="em">마스터</span></h1>
  <p>{E(data['course'])} · 하루 20분, {len(units)}권</p>

  <div class="gauge">
    <div class="nums"><span class="big" id="cnt">0</span><span class="of">/ {len(units)}권</span></div>
    <div class="bar"><i id="bar"></i></div>
    <div id="note"></div>
    <div id="memwarn" hidden>⚠ 이 브라우저에서는 도장이 저장되지 않아요 (시크릿 모드일 수 있어요)</div>
  </div>
</div>

<div id="trail"></div>

<div class="tools">
  <button id="copy">📋 진도 복사하기</button>
  <button id="reset">🧹 도장 전부 지우기</button>
  <div id="progress" hidden></div>
</div>

<div id="back">
  <div class="pop" role="dialog" aria-modal="true">
    <div class="ico" id="popIco"></div>
    <div class="no" id="popNo"></div>
    <h3 id="popNm"></h3>
    <div class="sub" id="popSub"></div>
    <a class="btn go" id="popLearn">📖 배우러 가기</a>
    <a class="btn" id="popPrint">🖨 문제지 뽑기</a>
    <button class="btn stamp" id="popStamp"></button>
    <button class="close" id="popClose">닫기</button>
  </div>
</div>

{GUIDE}

<script>
{data_js}
{JS}
</script>
</body>
</html>
"""
    path = os.path.join(ROOT, "index.html")
    open(path, "w", encoding="utf-8").write(out)
    print(f"생성: index.html ({len(units)}권 / {len(zones)}구역)")


if __name__ == "__main__":
    main()
