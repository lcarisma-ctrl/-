#!/usr/bin/env python3
"""v112 확인 — 라이브(v111)·로컬에서 상품을 처음 고를 때 토스 위젯이 붙는지."""
import os
import sys

LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = sys.argv[1] if len(sys.argv) > 1 else "https://lcarisma-ctrl.github.io/-/?v=111&auth=demo&intro=0&skipTutorial=1"

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="ko-KR")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_function("window.__ttokttokBooted===true", timeout=30000)
    pg.wait_for_timeout(600)
    pg.eval_on_selector('[data-login="customer"]', "el=>el.click()")
    pg.wait_for_timeout(800)
    pg.eval_on_selector('.tabbar[data-mode=customer] .tabbtn[data-tab=booking]', "el=>el.click()")
    pg.wait_for_timeout(400)
    pg.evaluate("() => window.__ttokttokBook101 && window.__ttokttokBook101.open()")
    pg.wait_for_timeout(400)
    pg.evaluate("""() => { const s=document.querySelector('#bookProvince'); if(!s.value){s.value='서울'; s.dispatchEvent(new Event('change',{bubbles:true}));}
      const d=document.querySelector('#bookDistrict'); if(d){const o=[...d.options].find(x=>x.value); d.value=o.value; d.dispatchEvent(new Event('change',{bubbles:true}));}
      const a=document.querySelector('#bookAddress'); a.value='대치동 123-4'; a.dispatchEvent(new Event('input',{bubbles:true})); }""")
    pg.evaluate("""() => { const y=document.querySelector('#bookSyms [data-val]'); if(y) y.click();
      const d=document.querySelector('#bookDates [data-date]'); if(d) d.click();
      const t=document.querySelector('#bookSlots [data-time]:not([disabled])'); if(t) t.click(); }""")
    pg.wait_for_timeout(300)
    pg.evaluate("() => { const b=document.getElementById('bookNextFoot103'); if(b) b.click(); }")
    pg.wait_for_timeout(500)
    pg.evaluate("() => { const b=document.getElementById('bookNextFoot103'); if(b) b.click(); }")
    pg.wait_for_timeout(600)
    print("step3", pg.evaluate("() => window.__ttokttokBook86.state()"))
    print("passId before", pg.evaluate("() => window.__ttokttokBook86.state()"))
    pg.evaluate("() => { const c=document.querySelector('#passList [data-pass=\"p8\"]'); if(c) c.click(); }")
    pg.wait_for_timeout(1800)
    print("after pass pick", pg.evaluate("() => window.__ttokttokBook86.state()"))
    print("card hidden?", pg.evaluate("() => document.getElementById('tossPayCard').hidden"))
    print("payBtn", pg.evaluate("() => document.getElementById('payBtn').textContent.trim()"))
    print("money", pg.evaluate("() => document.getElementById('totalAmount').textContent"), "draft pass", pg.evaluate("() => (JSON.parse(localStorage.getItem('ttokttok_bookdraft_v1')||'{}').passId)||''"))
    print("errors", errs[:3])
    b.close()
