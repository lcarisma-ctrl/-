#!/usr/bin/env python3
"""v67 · 둘러보기(.guest-bar) 레이아웃 계측 — 글자 칸 폭·버튼 폭·줄 수·넘침.

사용자 제보(아이폰 Safari, v66): .guest-bar 문구가 1글자 폭으로 찌그러지고
'가입하기' 버튼이 가로를 독점. 원인 후보: 기본 .btn{width:100%}가
.guest-bar .btn 에서 width 를 되돌리지 않아 flex-basis auto 로 100% 를 차지.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1"

JS = """() => {
  const bar = document.getElementById('guestBar');
  const txt = bar.querySelector('.gb-text');
  const btn = bar.querySelector('.btn');
  const ico = bar.querySelector('.gb-ico');
  const r = (el) => { const b = el.getBoundingClientRect(); return {x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height)}; };
  const cs = (el, p) => getComputedStyle(el).getPropertyValue(p).trim();
  const lineH = parseFloat(cs(txt, 'line-height')) || 16;
  return {
    vw: window.innerWidth, vh: window.innerHeight,
    bar: r(bar), txt: r(txt), btn: r(btn), ico: r(ico),
    barH: Math.round(bar.getBoundingClientRect().height),
    txtLines: Math.round(txt.getBoundingClientRect().height / lineH),
    btnWidthCss: cs(btn, 'width'), btnFlex: cs(btn, 'flex'),
    overflowX: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    txtScrollW: txt.scrollWidth, txtClientW: txt.clientWidth,
    btnText: btn.textContent.trim(),
  };
}"""

cases = [(320, 568, True, "md"), (390, 844, True, "md"), (390, 844, True, "xl"), (1280, 900, False, "md")]
dark = "--dark" in sys.argv

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    for w, h, mob, scale in cases:
        ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1, is_mobile=mob,
                            has_touch=mob, locale="ko-KR", color_scheme="dark" if dark else "light")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','%s');}catch(e){}" % scale)
        page = ctx.new_page()
        page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(300)
        page.eval_on_selector('[data-login="demo"]', "el => el.click()")
        page.wait_for_timeout(700)
        m = page.evaluate(JS)
        tag = "%dx%d%s%s" % (w, h, ("-xl" if scale == "xl" else ""), ("-dark" if dark else ""))
        print(tag, json.dumps(m, ensure_ascii=False))
        page.screenshot(path=os.path.join(ROOT, "preview", "v67_probe_guest_%s.png" % tag))
        ctx.close()
    b.close()
