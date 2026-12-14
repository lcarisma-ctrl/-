#!/usr/bin/env python3
"""v109 · 찾기 카드 한 장 높이 전수 실측 — 폭 × 글자 크기(보통/크게/아주 크게).

스켈레톤 표(SKEL_HEIGHTS)를 맞추기 위해, 390 이하에서 보이는 3장의 실제 높이 평균을 잰다.
"""
import json
import os

os.environ.setdefault(
    "LD_LIBRARY_PATH",
    "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu",
)
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1&v=109"

M = """() => {
  const l = document.getElementById('teacherList');
  const cards = [...l.querySelectorAll('.teacher')].filter(c => c.getBoundingClientRect().height > 1);
  const hs = cards.map(c => Math.round(c.getBoundingClientRect().height));
  return {n: hs.length, hs, avg: hs.length ? +(hs.reduce((a,b)=>a+b,0)/hs.length).toFixed(1) : null,
          listH: Math.round(l.getBoundingClientRect().height)};
}"""

WIDTHS = [(320, 568, True), (360, 640, True), (375, 812, True), (390, 844, True),
          (414, 896, True), (768, 1024, False), (1024, 900, False), (1280, 900, False)]


def main():
    out = {}
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        for scale in ("md", "lg", "xl"):
            row = []
            for w, h, mob in WIDTHS:
                ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                    is_mobile=mob, has_touch=mob, locale="ko-KR")
                ctx.add_init_script(
                    "try{localStorage.setItem('ttokttok_textsize_v1','%s');"
                    "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % scale)
                page = ctx.new_page()
                page.goto(URL)
                page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
                page.wait_for_timeout(150)
                page.eval_on_selector('[data-login="customer"]', "el => el.click()")
                page.wait_for_timeout(400)
                page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
                page.wait_for_timeout(700)
                m = page.evaluate(M)
                row.append(m["avg"])
                print(scale, w, json.dumps(m, ensure_ascii=False))
                ctx.close()
            out[scale] = row
        b.close()
    print("\nTABLE:")
    for scale, row in out.items():
        print(scale, row)


if __name__ == "__main__":
    main()
