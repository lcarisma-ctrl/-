#!/usr/bin/env python3
"""v100 · 마이페이지 캡처·실측 (로컬 index.html).

실행: python3 tests/_cap_v100.py [--live] [접두어]
 --live 이면 라이브(?v=100)를 본다. 기본은 로컬 file://.
결과: /workspace/downloads/ttokttok-v100/*.png
"""
import os
import sys
import json

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/workspace/downloads/ttokttok-v100/"
os.makedirs(OUT, exist_ok=True)
LIVE = "--live" in sys.argv
TAG = [a for a in sys.argv[1:] if not a.startswith("--")]
TAG = TAG[0] if TAG else "100"
URL = ("https://lcarisma-ctrl.github.io/-/?v=100" if LIVE else "file://" + os.path.join(ROOT, "index.html") + "?v=100")
URL += "&auth=demo&intro=0&skipTutorial=1"

MEASURE = """() => {
  const r = (s) => { const e = document.querySelector(s); if (!e) return null;
    const b = e.getBoundingClientRect(); return {t: Math.round(b.top), b: Math.round(b.bottom), h: Math.round(b.height), w: Math.round(b.width)}; };
  const tab = document.querySelector('nav.tabbar[data-mode="customer"]:not([style*="none"])');
  const tb = tab ? tab.getBoundingClientRect() : null;
  const fab = document.querySelector('#kakaoFab94');
  const cs = document.querySelector('#screen-mypage .cs-center');
  return {
    vh: window.innerHeight, sw: window.innerWidth, sy: Math.round(window.scrollY),
    scrollH: Math.round(document.body.scrollHeight),
    version: (document.querySelector('meta[name=app-version]') || {}).content,
    header: r('#appHeader'), top: r('#screen-mypage .mp-top'), seg: r('#mypageSeg88'),
    menu: r('#screen-mypage .mp-list'), links: r('#screen-mypage .mp97-links'),
    csCenter: r('#screen-mypage .cs-center'), callbook: r('#callBookingCard'),
    tabbar: tb ? {t: Math.round(tb.top), b: Math.round(tb.bottom), h: Math.round(tb.height)} : null,
    fab: fab ? {hidden: fab.hidden, t: Math.round(fab.getBoundingClientRect().top)} : null,
    csDisplay: cs ? getComputedStyle(cs).display : null,
    overflowBelowLinks: (() => { const l = document.querySelector('#screen-mypage .mp97-links');
      const lb = l ? l.getBoundingClientRect().bottom : 0; return Math.round(document.body.scrollHeight - (lb + window.scrollY)); })(),
    padApp: getComputedStyle(document.querySelector('.app')).paddingBottom
  };
}"""

errs = []
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    pg = ctx.new_page()
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append("console:" + m.text) if m.type == "error" else None)
    pg.goto(URL, wait_until="load")
    pg.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
    pg.wait_for_timeout(700)
    pg.eval_on_selector('[data-login="customer"]', "e=>e.click()")
    pg.wait_for_timeout(900)
    pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]', "e=>e.click()")
    pg.wait_for_timeout(700)
    print("INFO:", json.dumps(pg.evaluate(MEASURE), ensure_ascii=False))
    pg.screenshot(path=OUT + f"{TAG}-01-마이페이지-390.png")
    pg.evaluate("()=>window.scrollTo(0, document.body.scrollHeight)")
    pg.wait_for_timeout(500)
    print("BOTTOM:", json.dumps(pg.evaluate(MEASURE), ensure_ascii=False))
    pg.screenshot(path=OUT + f"{TAG}-03-마이페이지-하단-390.png")
    pg.evaluate("()=>window.scrollTo(0,0)")
    pg.wait_for_timeout(300)
    # 고객센터 탭
    ok = pg.evaluate("""()=>{const b=document.querySelector('#mypageSeg88 [data-s88="mypage:cs"]'); if(!b) return false; b.click(); return true;}""")
    pg.wait_for_timeout(500)
    print("CS:", json.dumps(pg.evaluate(MEASURE), ensure_ascii=False))
    pg.screenshot(path=OUT + f"{TAG}-02-고객센터-390.png")
    pg.evaluate("()=>window.scrollTo(0, document.body.scrollHeight)")
    pg.wait_for_timeout(400)
    pg.screenshot(path=OUT + f"{TAG}-02b-고객센터-하단-390.png")
    # 320 폭
    pg.set_viewport_size({"width": 320, "height": 700})
    pg.evaluate("()=>window.scrollTo(0,0)")
    pg.wait_for_timeout(500)
    print("CS320:", json.dumps(pg.evaluate(MEASURE), ensure_ascii=False))
    pg.screenshot(path=OUT + f"{TAG}-05-고객센터-320.png")
    pg.evaluate("""()=>{const b=document.querySelector('#mypageSeg88 [data-s88="mypage:info"]'); if(b) b.click();}""")
    pg.wait_for_timeout(400)
    print("INFO320:", json.dumps(pg.evaluate(MEASURE), ensure_ascii=False))
    pg.screenshot(path=OUT + f"{TAG}-04-마이페이지-320.png")
    print("errors:", errs[:5])
    b.close()
