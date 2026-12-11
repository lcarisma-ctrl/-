#!/usr/bin/env python3
"""v77 · 선생님 카드 실측 높이표 — 폭 12구간 × 보통/크게/아주 크게.

스켈레톤 기본값(SKEL_HEIGHTS)을 지금 카드에 맞춘다.
실행: python3 tests/_skel_measure_v77.py
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
WIDTHS = [320, 340, 360, 375, 390, 414, 430, 768, 1024, 1100, 1200, 1280]
SCALES = ["md", "lg", "xl"]

MEAS = r"""
() => {
  const cards = [...document.querySelectorAll('#teacherList .teacher')].filter((c) => !c.classList.contains('is-skel'));
  if (!cards.length) return null;
  const hs = cards.map((c) => c.getBoundingClientRect().height).filter((h) => h > 1);
  const list = document.getElementById('teacherList');
  const listH = list.getBoundingClientRect().height;
  const gap = parseFloat(getComputedStyle(list).rowGap) || 0;
  const per = hs.length ? (listH - gap * (hs.length - 1)) / hs.length : 0;
  return { n: hs.length, avg: Math.round(per * 10) / 10, listH: Math.round(listH), gap,
           min: Math.round(Math.min(...hs)), max: Math.round(Math.max(...hs)) };
}
"""


def main():
    with sync_playwright() as pw:
        b = pw.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        table = {}
        for w in WIDTHS:
            row = []
            for sc in SCALES:
                ctx = b.new_context(viewport={"width": w, "height": 1000}, device_scale_factor=1,
                                    is_mobile=w < 1000, has_touch=w < 1000, locale="ko-KR")
                ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','light');"
                                    "localStorage.setItem('ttokttok_textsize_v1','%s');"
                                    "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % sc)
                page = ctx.new_page()
                page.goto(URL)
                page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
                page.wait_for_timeout(250)
                page.eval_on_selector('[data-login="customer"]', "el => el.click()")
                page.wait_for_timeout(1800)
                page.eval_on_selector('.tabbtn[data-tab="teachers"]', "el => el.click()")
                page.wait_for_timeout(2200)
                m = page.evaluate(MEAS)
                row.append(m["avg"] if m else 0)
                print(w, sc, m)
                ctx.close()
            table[w] = [int(round(x)) for x in row]
        b.close()
    print("\nSKEL_HEIGHTS = {")
    line = "      "
    for w, row in table.items():
        piece = "%d: %s, " % (w, row)
        if len(line) + len(piece) > 110:
            print(line.rstrip())
            line = "      "
        line += piece
    print(line.rstrip().rstrip(","))
    print("    };")


if __name__ == "__main__":
    main()
