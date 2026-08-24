#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""전수 검사 — 커밋 전에 반드시 돌린다.

    python3 tools/check_data.py

빌더도 유닛 하나씩 검사하지만, 여기서는 **저장소 전체**를 본다.
빌더가 못 보는 것들 —

  · units.json 과 data/ 와 만들어진 HTML 이 서로 맞는가
  · 지도·목록·배우기·문제지 사이의 링크가 실제 파일을 가리키는가
  · 정답지의 「20분 진행 순서」가 그 유닛의 ②번을 가리키는가
  · 검산을 건너뛴(nocheck) 문항이 몇 개인지 — 조용히 넘어가지 않게
  · 한 유닛 안에서 같은 식이 여러 문항에 재탕되지 않는가
  · 곱셈 준비운동이 유닛을 가로질러 얼마나 넓게 깔렸는가

**검사기가 아무것도 못 찾았을 때 통과시키지 말 것.** 이 규칙 때문에 아래
검사들은 전부 "몇 개를 봤는지"를 세고, 기대한 개수와 다르면 실패한다.
링크 검사가 정규식으로 0개를 찾아 놓고 "이상 없음"으로 통과한 적이 있다.

고친 뒤에는 **일부러 깨뜨려서 실패하는지** 확인할 것 (페이지 하나를 치워 보는 식으로).
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import math_question as mq  # noqa: E402

errors, warns, seen = [], [], {}


def err(m):
    errors.append(m)


def warn(m):
    warns.append(m)


def count(name, n):
    """검사기가 실제로 몇 개를 봤는지 기록한다. 0이면 검사가 죽은 것이다."""
    seen[name] = seen.get(name, 0) + n


def main():
    os.chdir(ROOT)

    # ---------- 원본 ----------
    units = json.load(open('units.json', encoding='utf-8'))
    listed = [u for g in units['groups'] for u in g['units']]
    if not listed:
        sys.exit('units.json 에 유닛이 하나도 없습니다.')
    nums = [u['n'] for u in listed]
    if nums != sorted(nums) or len(set(nums)) != len(nums):
        err('units.json 의 유닛 번호가 이어지지 않거나 겹칩니다')

    files = sorted(int(re.search(r'unit(\d+)', p).group(1))
                   for p in glob.glob('data/unit*.quiz.json'))
    if not files:
        sys.exit('data/unitNN.quiz.json 이 하나도 없습니다.')

    ready = [u for u in listed if u.get('ready')]
    if not ready:
        sys.exit('units.json 에 ready:true 인 유닛이 하나도 없습니다 — 검사할 게 없습니다.')

    # ---------- 유닛별 ----------
    nocheck_total, warm_facts = 0, {}
    for u in ready:
        n = u['n']
        tag = f'unit{n:02d}'
        src = f'data/{tag}.quiz.json'
        if not os.path.exists(src):
            err(f'{tag}: units.json 에 ready:true 인데 {src} 가 없습니다')
            continue
        d = json.load(open(src, encoding='utf-8'))
        count('유닛', 1)

        if d.get('n') != n:
            err(f'{tag}: 파일 안의 n({d.get("n")})이 파일 이름과 다릅니다')

        # 빌더의 검사를 여기서도 전부 돌린다 — 한 명령으로 전수 검산이 되게
        e, w = mq.validate(d)
        for m in e:
            err(f'{tag}: {m}')
        for m in w:
            warn(f'{tag}: {m}')
        count('검산 대상 곱셈', len(d['warmup']['items']))
        count('검산 대상 식', len(d['eq']))

        nc = sum(1 for i in d['eq'] if i.get('nocheck'))
        nocheck_total += nc
        if nc == len(d['eq']):
            warn(f'{tag}: ⑤번 네 문항이 모두 검산 제외(nocheck)입니다 — '
                 f'한 문항이라도 검산되는 식을 두는 편이 좋습니다')

        for i in d['warmup']['items']:
            warm_facts[i['q']] = warm_facts.get(i['q'], 0) + 1

        # 한 유닛 안에서 같은 식을 여러 문항에 재탕하면, 문항 수는 여섯인데
        # 실질 학습량은 셋이 된다.
        used = [m['l'].strip() for m in d['match']] + \
               [i['q'].strip() for i in d['warmup']['items']]
        dup = {s for s in used if used.count(s) > 1}
        if dup:
            warn(f'{tag}: ①②에 같은 식이 중복됩니다 — {", ".join(sorted(dup))}')

        # ---------- 만들어진 페이지 ----------
        pp, lp = f'print/{tag}.html', f'learn/{tag}.html'
        for p in (pp, lp):
            if not os.path.exists(p):
                err(f'{tag}: {p} 가 없습니다 — build_all.py 를 돌리세요')
        if os.path.exists(pp):
            h = open(pp, encoding='utf-8').read()
            count('문제지', 1)
            if h.count('<section class="page') != 3:
                err(f'{tag}: 문제지가 3쪽이 아닙니다')
            # 정답지의 진행 순서 1번은 그 유닛의 ②번을 가리켜야 한다.
            # 영어 쪽에서 빌더 기본값이 52장 전부에 그대로 나간 적이 있다.
            m = re.search(r'<li>(<b>0~3분</b>[^<]*(?:<[^>]+>[^<]*)*?)</li>', h)
            if not m:
                err(f'{tag}: 정답지에 「0~3분」 진행 순서 줄이 없습니다')
            elif '곱셈 준비운동' not in m.group(1):
                err(f'{tag}: 진행 순서 1번이 ②번 곱셈을 가리키지 않습니다: {m.group(1)[:60]}')
            for href, want in (('../index.html', '지도'), (f'../learn/{tag}.html', '배우기')):
                if href not in h:
                    err(f'{tag}: 문제지에 {want} 링크({href})가 없습니다')
        if os.path.exists(lp):
            h = open(lp, encoding='utf-8').read()
            count('배우기', 1)
            for href, want in (('../index.html', '지도'), (f'../print/{tag}.html', '문제지')):
                if href not in h:
                    err(f'{tag}: 배우기 페이지에 {want} 링크({href})가 없습니다')
            # 분수가 "34" 처럼 붙어 나오면 아이가 읽을 수 없다. 화면 쪽에만
            # 조판 CSS 를 안 넣어 실제로 그랬다.
            if 'class="fr"' in h and 'display:inline-block; text-align:center' not in h:
                err(f'{tag}: 배우기 페이지에 분수 조판 CSS 가 없습니다 — 3/4 이 "34" 로 나옵니다')
            if h.count('class="item"') < 4:
                err(f'{tag}: 확인 퀴즈가 4문항 미만입니다')

    # ---------- 데이터는 있는데 목록에 없는 것 ----------
    for f in files:
        if f not in nums:
            warn(f'data/unit{f:02d}.quiz.json 이 units.json 에 없습니다')

    # ---------- 지도 ----------
    if not os.path.exists('index.html'):
        err('index.html 이 없습니다 — python3 tools/build_map.py')
    else:
        h = open('index.html', encoding='utf-8').read()
        # 지도는 링크를 자바스크립트가 만든다. href 를 훑으면 0개가 나오고
        # 검사기가 "이상 없음"으로 통과해 버린다. 심어 둔 데이터를 꺼내 본다.
        m = re.search(r'const ZONES=(\[.*?\]);\n', h, re.S)
        if not m:
            err('지도(index.html)에서 ZONES 데이터를 못 찾음 — 빌더가 바뀌었나요?')
        else:
            zoned = [u for z in json.loads(m.group(1)) for u in z['u']]
            count('지도 칸', len(zoned))
            if len(zoned) != len(listed):
                err(f'지도 칸 {len(zoned)}개 ≠ units.json 유닛 {len(listed)}개')
            for u in zoned:
                if not u['ready']:
                    continue
                for p in (f"learn/unit{u['n']:02d}.html", f"print/unit{u['n']:02d}.html"):
                    if not os.path.exists(p):
                        err(f'지도 링크 깨짐: {p}')

    # ---------- 목록 ----------
    if os.path.exists('list.html'):
        h = open('list.html', encoding='utf-8').read()
        links = re.findall(r'href="((?:learn|print)/[^"]+)"', h)
        count('목록 링크', len(links))
        if len(links) < len(ready):
            err(f'목록(list.html)의 링크가 {len(links)}개뿐입니다 — 준비된 유닛은 {len(ready)}개')
        for p in links:
            if not os.path.exists(p):
                err(f'list.html 링크 깨짐: {p}')

    # ---------- 검사기가 정말 무언가를 봤는가 ----------
    expect = {'유닛': len(ready), '문제지': len(ready), '배우기': len(ready),
              '지도 칸': len(listed)}
    for k, want in expect.items():
        got = seen.get(k, 0)
        if got != want:
            err(f'검사 자체가 새고 있습니다 — "{k}" 를 {got}개 봤는데 {want}개여야 합니다')

    # ---------- 요약 ----------
    print(f'검사 대상 — 유닛 {seen.get("유닛", 0)}개 · '
          f'곱셈 {seen.get("검산 대상 곱셈", 0)}문제 · 식 {seen.get("검산 대상 식", 0)}문제')
    print(f'곱셈 준비운동에 나온 서로 다른 식 {len(warm_facts)}가지 '
          f'(전체 {sum(warm_facts.values())}문제)')
    rep = [q for q, c in warm_facts.items() if c > 2]
    if rep:
        warn(f'곱셈 준비운동에서 3번 이상 되풀이된 식: {", ".join(sorted(rep))}')
    if nocheck_total:
        print(f'검산을 건너뛴 ⑤번 문항 {nocheck_total}개 — '
              f'크기 비교(＞ ＜)나 분수 표기처럼 "=" 가 없는 문항입니다')

    for w in warns:
        print(f'  ⚠ {w}')
    if errors:
        for e in errors:
            print(f'  ✗ {e}')
        sys.exit(f'\n검사 실패 — 오류 {len(errors)}건')
    print(f'\n통과 (경고 {len(warns)}건)')


if __name__ == '__main__':
    main()
