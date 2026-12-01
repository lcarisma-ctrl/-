#!/usr/bin/env python3
"""v65 · 선생님 카드 높이 실측 — 폭 × 글자 크기(보통/lg/xl) 표."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright

URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo"

MEASURE = """() => {
  const l = document.getElementById('teacherList');
  const cards = [...l.querySelectorAll('.teacher:not(.is-skel)')];
  const hs = cards.map(c => +c.getBoundingClientRect().height.toFixed(2));
  const lr = l.getBoundingClientRect();
  const cs = getComputedStyle(l);
  return {n: cards.length, listH: +lr.height.toFixed(2), hs,
    gap: cs.rowGap, cols: cs.gridTemplateColumns,
    pad: cs.padding};
}"""

WIDTHS = [(320, 568), (340, 640), (360, 640), (375, 812), (390, 844), (414, 896), (430, 932),
          (600, 900), (700, 900), (768, 1024), (900, 900), (1024, 900), (1100, 900), (1200, 900), (1280, 900), (1440, 900)]


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        for scale in ("", "lg", "xl"):
            print("=== textsize=%s ===" % (scale or "normal"))
            for w, h in WIDTHS:
                ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                    is_mobile=w < 700, has_touch=w < 700, locale="ko-KR")
                page = ctx.new_page()
                page.goto(URL + "&intro=0&skel=0")
                page.wait_for_function("window.__ttokttokBooted === true", timeout=15000)
                page.wait_for_timeout(150)
                page.eval_on_selector('[data-login="customer"]', "el => el.click()")
                page.wait_for_timeout(350)
                if scale:
                    page.evaluate("(s) => { document.documentElement.setAttribute('data-textsize', s); }", scale)
                    page.wait_for_timeout(200)
                page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
                page.wait_for_timeout(450)
                m = page.evaluate(MEASURE)
                rows = len(set(round(x) for x in [])) or None
                avg = round(sum(m["hs"]) / len(m["hs"]), 2) if m["hs"] else None
                print("%4d | avg %7s min %6s max %6s listH %7s gap %5s cols %s"
                      % (w, avg, min(m["hs"]) if m["hs"] else "-", max(m["hs"]) if m["hs"] else "-",
                         m["listH"], m["gap"], m["cols"]))
                if w in (375, 1280):
                    print("      hs:", m["hs"])
                ctx.close()
        b.close()


if __name__ == "__main__":
    main()
