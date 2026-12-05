#!/usr/bin/env python3
"""v73 · 선생님 내 정보 프로필 아바타 글자 클리핑 실측."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"

P = r"""
() => {
  const av = document.querySelector('#tpProfile .avatar');
  if (!av) return {missing: true};
  const r = av.getBoundingClientRect();
  const cs = getComputedStyle(av);
  const range = document.createRange();
  range.selectNodeContents(av);
  const tr = range.getBoundingClientRect();
  const pf = document.querySelector('#tpProfile .pf-phone');
  const pr = pf ? pf.getBoundingClientRect() : null;
  return {box: {x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height)},
          text: {x: Math.round(tr.left), y: Math.round(tr.top), w: Math.round(tr.width), h: Math.round(tr.height)},
          fs: cs.fontSize, lh: cs.lineHeight, pad: cs.padding, ov: cs.overflow, ff: cs.fontFamily.slice(0, 40),
          align: cs.textAlign, disp: cs.display,
          clipLeft: Math.round(r.left - tr.left), clipRight: Math.round(tr.right - r.right),
          phone: pr ? {w: Math.round(pr.width), h: Math.round(pr.height), text: pf.textContent.trim()} : null};
}
"""


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        for w, h in ((320, 568), (390, 844), (1280, 900)):
            for ts in ("md", "xl"):
                ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2,
                                    is_mobile=w < 1000, has_touch=w < 1000, locale="ko-KR")
                ctx.add_init_script("try{localStorage.setItem('ttokttok_theme_v1','light');"
                                    "localStorage.setItem('ttokttok_textsize_v1','%s');"
                                    "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % ts)
                page = ctx.new_page()
                page.goto(URL)
                page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
                page.wait_for_timeout(220)
                page.eval_on_selector('[data-login="therapist"]', "el => el.click()")
                page.wait_for_timeout(2200)
                page.eval_on_selector('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-mypage"]', "el => el.click()")
                page.wait_for_timeout(800)
                print(w, ts, page.evaluate(P))
                ctx.close()
        b.close()


main()
