#!/usr/bin/env python3
"""v112 라이브 확인 — 결제 3단계에서 위젯·안내가 실제로 보이는지 캡처."""
import os
import pathlib
import sys

LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

URL = sys.argv[1] if len(sys.argv) > 1 else "https://lcarisma-ctrl.github.io/-/?v=112&auth=demo&intro=0&skipTutorial=1"
OUT = "/workspace/downloads/ttokttok-v112"
pathlib.Path(OUT).mkdir(parents=True, exist_ok=True)

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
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
      const a=document.querySelector('#bookAddress'); a.value='대치동 123-4, 101동 1203호'; a.dispatchEvent(new Event('input',{bubbles:true})); }""")
    pg.evaluate("""() => { const y=document.querySelector('#bookSyms [data-val]'); if(y) y.click();
      const d=document.querySelector('#bookDates [data-date]'); if(d) d.click();
      const t=document.querySelector('#bookSlots [data-time]:not([disabled])'); if(t) t.click(); }""")
    pg.wait_for_timeout(300)
    pg.evaluate("() => { const b=document.getElementById('bookNextFoot103'); if(b) b.click(); }")
    pg.wait_for_timeout(500)
    pg.evaluate("() => { const b=document.getElementById('bookNextFoot103'); if(b) b.click(); }")
    pg.wait_for_timeout(600)
    pg.screenshot(path=os.path.join(OUT, "live-112-booking3-before.png"))
    pg.evaluate("() => { const c=document.querySelector('#passList [data-pass=\"p1\"]'); if(c) c.click(); }")
    pg.wait_for_timeout(2500)
    state = pg.evaluate("() => window.__ttokttokBook86.state()")
    hint = pg.evaluate("""() => { const h=document.getElementById('tossHint112'); const r=h.getBoundingClientRect();
      return {hidden:h.hidden, visible:!!h.getClientRects().length, text:h.textContent.replace(/\\s+/g,' ').trim(), y:Math.round(r.y), h:Math.round(r.height)}; }""")
    btn = pg.evaluate("() => document.getElementById('payBtn').textContent.trim()")
    print("state", state)
    print("hint", hint)
    print("payBtn", btn, "errors", errs[:2])
    pg.evaluate("() => { const h=document.getElementById('payBtn'); if(h) h.scrollIntoView({block:'center'}); }")
    pg.wait_for_timeout(500)
    pg.screenshot(path=os.path.join(OUT, "live-112-booking3-hint.png"))
    card = pg.query_selector("#tossPayCard")
    if card:
        card.screenshot(path=os.path.join(OUT, "live-112-toss-widget.png"))
    info = pg.evaluate("""() => { const c=document.getElementById('tossPayCard');
      const sel=[...c.querySelectorAll('select')].map(s=>[...s.options].slice(0,3).map(o=>o.textContent.trim()));
      const txt=c.innerText.replace(/\s+/g,' ').slice(0,300);
      return {hidden:c.hidden, selects:sel, text:txt}; }""")
    print("widget", info)
    print("saved", OUT)
    b.close()
