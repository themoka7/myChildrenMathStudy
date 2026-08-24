#!/usr/bin/env python3
"""A4 문제지에서 어느 쪽이 얼마나 넘치는지 짚어 준다.

빌더는 "잘림 발생"만 알려 주고 어느 쪽인지도, 얼마나인지도 말해 주지 않는다.
`.page` 가 높이 고정 + `overflow:hidden` 이라 넘친 내용은 쪽수를 늘리지 않고
조용히 사라지므로, 각 쪽을 따로 떼어 높이를 풀고 렌더링해 본다.

**넘친 양을 mm 로 재서 알려 주는 것**이 이 도구의 핵심이다. "넘쳤다"만
알면 뭘 얼마나 덜어내야 할지 몰라 짐작으로 고치게 되고, 그 한 번이
렌더링 20초짜리 시행착오로 이어진다. 3mm 면 문장 하나를 줄이면 되고,
50mm 면 문항을 덜어내야 한다 — 둘은 전혀 다른 처방이다.

사용법:
    python3 tools/where_overflow.py math/print/unit05.html
"""
import logging
import re
import sys

logging.getLogger("weasyprint").setLevel(logging.ERROR)

# 쪽을 나누지 않고 한 장에 통째로 그린다. 넘친 양을 A4 두 장에 걸쳐
# 재려고 하면 '넘어간 잉크의 높이'만 재게 되어 실제 초과분보다 작게 나온다
# (마지막 한 줄만 넘어가면 3mm 로 보이지만 실제로는 10mm 가 모자란다).
TALL = 900  # mm
RELAX = (f'<style>@media print{{ @page{{ size:210mm {TALL}mm; margin:12mm 11mm; }}'
         '.page{ height:auto !important; overflow:visible !important; }'
         '.page + .page{ page-break-before:auto !important; } }</style>')
LIMIT = 273.0  # A4 297mm - 위아래 여백 12mm씩
NAMES = ["1쪽 (오늘 배울 것 + ①②)", "2쪽 (③④⑤⑥)", "3쪽 (정답지)"]


def ink_bottom_mm(page, scale=1.5):
    """렌더링한 장에서 잉크가 닿은 가장 아래 지점까지의 거리(mm, 위 여백 제외)."""
    im = page.render(scale=scale).to_pil().convert('L')
    w, h = im.size
    px = im.load()
    mm = h / float(TALL)
    for y in range(h - 1, -1, -1):
        for x in range(0, w, 3):
            if px[x, y] < 240:
                return y / mm - 12.0   # 위 여백 12mm 를 뺀 본문 높이
    return 0.0


def main():
    if len(sys.argv) != 2:
        raise SystemExit("사용법: python3 tools/where_overflow.py <math/print/unitNN.html>")
    try:
        from weasyprint import HTML as WHTML
    except ImportError:
        raise SystemExit("weasyprint 가 없습니다: "
                         "pip install weasyprint --break-system-packages -q")
    try:
        import pypdfium2  # noqa: F401
    except ImportError:
        raise SystemExit("pypdfium2 가 없습니다: "
                         "pip install pypdfium2 --break-system-packages -q")
    import pypdfium2 as pdfium
    import tempfile
    import os

    src = open(sys.argv[1], encoding="utf-8").read()
    head = src.split("<body>")[0] + "<body>" + RELAX
    pages = re.findall(r'<section class="page.*?</section>', src, re.S)
    if not pages:
        raise SystemExit("`.page` 구역을 못 찾았습니다 — 빌더 템플릿이 바뀐 것 같습니다.")
    if len(pages) != 3:
        raise SystemExit(f"`.page` 가 {len(pages)}개입니다 — 3개여야 합니다.")

    worst = 0.0
    for name, page in zip(NAMES, pages):
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as f:
            tmp = f.name
        WHTML(string=head + page + "</body></html>", base_url=".").write_pdf(tmp)
        doc = pdfium.PdfDocument(tmp)
        used = ink_bottom_mm(doc[0])
        doc.close()
        os.unlink(tmp)
        over = used - LIMIT
        if over <= 0:
            print(f"  {name}: OK — {used:.0f}mm / {LIMIT:.0f}mm (여유 {-over:.0f}mm)")
        else:
            worst = max(worst, over)
            print(f"  {name}: ← {over:.0f}mm 넘침 ({used:.0f}mm / {LIMIT:.0f}mm)")

    if worst:
        print()
        if worst < 8:
            print("  → 문장 한둘만 줄이면 됩니다 (긴 ⑤·⑥ 문장, notes 한 줄).")
        elif worst < 30:
            print("  → 한 문항의 항목을 하나 덜어내거나, 긴 문단 두셋을 줄이세요.")
        else:
            print("  → 문항 하나를 통째로 덜어낼 정도입니다. ③의 wide 를 떼거나 "
                  "④·⑤ 를 한 개씩 줄이세요.")
        print("  → 덜어낼 순서: ③(그림)은 이 문제지의 핵심이라 마지막까지 남기고, "
              "다른 문항과 내용이 겹치는 것부터 뺍니다.")


if __name__ == "__main__":
    main()
