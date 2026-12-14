#!/usr/bin/env python3
"""v109 · 320 아주 크게 스켈레톤/실제 카드 높이 실측."""
import json
import os

os.environ.setdefault(
    "LD_LIBRARY_PATH",
    "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu",
)
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"

M = """() => {
  const l = document.getElementById('teacherList');
  const sk = [...l.querySelectorAll('.teacher.is-skel')].map(c => Math.round(c.getBoundingClientRect().height));
  const real = [...l.querySelectorAll('.teacher:not(.is-skel)')].map(c => [Math.round(c.getBoundingClientRect().height), c.hasAttribute('hidden'), Math.round(c.getBoundingClientRect().width)]);
  return {skelN: sk.length, skel: sk.slice(0,3), listH: Math.round(l.getBoundingClientRect().height),
    var: l.style.getPropertyValue('--tt-skel-h'), hook: window.__ttokttokSkeleton && window.__ttokttokSkeleton.cardHeight,
    real, textsize: document.documentElement.getAttribute('data-textsize'),
    fs: getComputedStyle(document.documentElement).getPropertyValue('--fs-scale'),
    display: getComputedStyle(l).display, gap: getComputedStyle(l).gap};
}"""


def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
        for scale in ("md", "lg", "xl"):
            ctx = b.new_context(viewport={"width": 320, "height": 568}, device_scale_factor=1,
                                is_mobile=True, has_touch=True, locale="ko-KR")
            ctx.add_init_script(
                "try{localStorage.setItem('ttokttok_theme_v1','light');"
                "localStorage.setItem('ttokttok_textsize_v1','%s');"
                "localStorage.setItem('ttokttok_skel_v1','1');"
                "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % scale)
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.goto(URL + "&skelms=2200")
            page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
            page.wait_for_timeout(150)
            page.eval_on_selector('[data-login="customer"]', "el => el.click()")
            page.wait_for_timeout(400)
            page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
            page.wait_for_timeout(250)
            sk = page.evaluate(M)
            page.wait_for_timeout(2500)
            real = page.evaluate(M)
            print(scale, "\n skel:", json.dumps(sk, ensure_ascii=False), "\n real:", json.dumps(real, ensure_ascii=False), "\n errs:", errs[:2])
            page.screenshot(path="/workspace/downloads/ttokttok-v109/probe/skel-320-%s.png" % scale)
            ctx.close()
        b.close()


if __name__ == "__main__":
    main()
