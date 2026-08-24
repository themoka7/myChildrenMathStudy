#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""전부 다시 만든다 — 배우기 15장 + 문제지 15장 + 지도 + 목록.

    python3 tools/build_all.py          # 전부
    python3 tools/build_all.py 5 6 7    # 그 권만 (지도·목록은 늘 다시 만든다)

HTML 은 전부 생성물이다. 직접 고치지 말 것 — 다시 빌드하면 덮어쓴다.
원본은 units.json 과 data/unitNN.quiz.json 둘뿐이다.

문제지는 만들 때마다 weasyprint 로 실제 렌더링해 A4 3쪽에 들어가는지
검사하므로 한 권에 20~60초쯤 걸린다. 느린 게 아니라 **넘친 내용이 조용히
사라지는 것을 막는 값**이다.
"""
import glob
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable


def run(cmd):
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    out = (p.stdout + p.stderr).strip()
    return p.returncode, out


def main():
    want = [int(a) for a in sys.argv[1:]]
    nums = sorted(int(re.search(r'unit(\d+)', p).group(1))
                  for p in glob.glob(os.path.join(ROOT, 'data', 'unit*.quiz.json')))
    if want:
        nums = [n for n in nums if n in want]
    if not nums:
        sys.exit('만들 유닛이 없습니다.')

    failed = []
    for n in nums:
        src = f'data/unit{n:02d}.quiz.json'
        print(f'[{n:2d}권] ', end='', flush=True)

        rc, out = run([PY, 'tools/math_learn.py', src, '-o', f'learn/unit{n:02d}.html'])
        if rc:
            failed.append(n)
            print('배우기 실패\n' + out)
            continue

        rc, out = run([PY, 'tools/math_question.py', src, '-o', f'print/unit{n:02d}.html'])
        note = ''
        m = re.search(r'크기 단계 (\d+)', out)
        if m and m.group(1) != '0':
            note = f'  (문제지 크기 단계 {m.group(1)})'
        if rc:
            failed.append(n)
            print('문제지 실패\n' + out)
            continue
        print('배우기 · 문제지 OK' + note)

    for tool, what in (('tools/build_map.py', '지도'), ('tools/build_index.py', '목록')):
        rc, out = run([PY, tool])
        print(('  ' + out) if out else f'  {what} 실패')
        if rc:
            failed.append(tool)

    if failed:
        sys.exit(f'\n실패: {failed}')
    print(f'\n{len(nums)}권 완료. 이제 python3 tools/check_data.py 를 돌리세요.')


if __name__ == '__main__':
    main()
