#!/usr/bin/env python3
"""v73 · 선생님 내 정보 카드(이름·부제·상태 배지) 줄 수 실측."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
SHOT = os.path.join(ROOT, "preview", "v73_probe")
os.makedirs(SHOT, exist_ok=True)

WIDTHS = [(320, 568), (340, 700), (360, 700), (375, 700), (390, 844), (414, 844), (1280, 900)]
SCALES = ("md", "lg", "xl")

LINES = """() => {
  const n = document.querySelector('#tpProfile .pf-name');
  const ph = document.querySelector('#tpProfile .pf-phone');
  if (!n || !ph) return {missing: true};
  const lines = (el) => { const r = document.createRange(); r.selectNodeContents(el);
    return [...r.getClientRects()].filter(x => x.width > 0.5).map(x => Math.round(x.width)); };
  const av = document.querySelector('#tpProfile .avatar');
  const ar = av.getBoundingClientRect();
  const rng = document.createRange(); rng.selectNodeContents(av); const tr = rng.getBoundingClientRect();
  const mem = document.querySelector('#tpProfile .mem');
  const card = document.querySelector('#tpProfile .profile');
  return { name: lines(n), phone: lines(ph), cardH: Math.round(card.getBoundingClientRect().height),
           glyphCentreOff: Math.round((tr.left + tr.right) / 2 - (ar.left + ar.right) / 2),
           memRow: Math.round(mem.getBoundingClientRect().top - card.getBoundingClientRect().top),
           phoneText: ph.textContent.replace(/\\u00a0/g, ' ').trim() };
}"""


def main():
    which = "md" if "--md" in sys.argv else None
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        for w, h in WIDTHS:
            for ts in SCALES:
                if which and ts != which:
                    continue
                ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2 if w < 1000 else 1,
                                    is_mobile=w < 1000, has_touch=w < 1000, locale="ko-KR")
                ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','light');"
                                    "localStorage.setItem('ttokttok_textsize_v1','%s');"
                                    "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % ts)
                page = ctx.new_page()
                page.goto(URL)
                page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
                page.wait_for_timeout(180)
                page.eval_on_selector('[data-login="therapist"]', "el => el.click()")
                page.wait_for_timeout(1900)
                page.eval_on_selector('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-mypage"]', "el => el.click()")
                page.wait_for_timeout(600)
                print(w, ts, page.evaluate(LINES), flush=True)
                if "--shot" in sys.argv:
                    el = page.query_selector("#tpProfile .profile")
                    if el:
                        el.screenshot(path=os.path.join(SHOT, "pf_%d_%s.png" % (w, ts)))
                ctx.close()
        b.close()


main()
