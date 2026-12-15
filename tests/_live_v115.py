#!/usr/bin/env python3
"""v115 라이브 실화면 검증 — 아주 크게 시작 화면(390·1280) 한 판, 320 아주 크게 위치 안내."""
import json
import os

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright

LIVE = "https://lcarisma-ctrl.github.io/-/?v=115&intro=0&skipTutorial=1"
OUT = "/workspace/downloads/ttokttok-v115"
os.makedirs(OUT, exist_ok=True)
res = []


def run(b, W, H, mob, tag, scale="xl", teachers=False):
    ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=2,
                        is_mobile=mob, has_touch=mob, locale="ko-KR")
    ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1');"
                        "localStorage.setItem('ttokttok_textsize_v1','%s');}catch(e){}" % scale)
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(LIVE, wait_until="load", timeout=45000)
    page.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
    page.wait_for_timeout(600)
    ver = page.evaluate("() => document.querySelector('meta[name=app-version]').content")
    info = {"tag": tag, "ver": ver}
    if teachers:
        page.eval_on_selector('[data-login="customer"]', "el => el.click()")
        page.wait_for_timeout(500)
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
        page.wait_for_timeout(600)
        info.update(page.evaluate("""() => {
          const b = document.getElementById('gpsBar'), t = b.querySelector('.gps-text'), btn = b.querySelector('.btn');
          const rb = b.getBoundingClientRect(), tb = t.getBoundingClientRect(), bb = btn.getBoundingClientRect();
          return {disp: getComputedStyle(b).display, barH: Math.round(rb.height), textW: Math.round(tb.width),
                  text: (t.innerText || '').replace(/\\s+/g, ' ').trim(), btnH: Math.round(bb.height),
                  overlap: !(bb.left >= tb.right - 2 || bb.top >= tb.bottom - 2),
                  docW: document.documentElement.scrollWidth}; }"""))
        page.locator("#gpsBar").scroll_into_view_if_needed()
        page.wait_for_timeout(400)
    else:
        info.update(page.evaluate("""() => { const g = document.getElementById('entryGate');
          const cta = document.getElementById('gateCta'), legal = document.querySelector('#entryGate .gate-legal');
          return {sh: g.scrollHeight, ch: g.clientHeight, ctaB: Math.round(cta.getBoundingClientRect().bottom),
                  legalText: (legal.innerText || '').replace(/\\s+/g, ' ').trim().slice(0, 40),
                  docW: document.documentElement.scrollWidth}; }"""))
    info["errs"] = errs[:2]
    page.screenshot(path=f"{OUT}/live-{tag}.png")
    res.append(info)
    print(json.dumps(info, ensure_ascii=False))
    ctx.close()


with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])
    run(b, 390, 844, True, "390-xl-gate")
    run(b, 1280, 900, False, "1280-xl-gate")
    run(b, 320, 568, True, "320-xl-teachers-gps", teachers=True)
    run(b, 390, 844, True, "390-md-gate", scale="md")
    b.close()
print("LIVE OK" if all(r["ver"] == "v115" and not r["errs"] for r in res) else "LIVE CHECK FAILED")
