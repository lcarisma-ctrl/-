#!/usr/bin/env python3
"""v112 확인 — 관리자 예약 큐 배지 전환 모션이 '보이는 카드'에 걸리는지."""
import os
import pathlib

LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB

from playwright.sync_api import sync_playwright  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = ROOT.joinpath("index.html").as_uri()
CLOCK = """(() => { const FIXED=Date.parse('2026-11-26T13:00:00.000Z'); const R=Date;
  function F(...a){return a.length?new R(...a):new R(FIXED);} F.prototype=R.prototype;
  F.now=()=>FIXED; F.parse=R.parse; F.UTC=R.UTC; window.Date=F; })();"""

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
    ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="ko-KR")
    ctx.add_init_script(CLOCK)
    pg = ctx.new_page()
    pg.goto(URL)
    pg.wait_for_function("window.__ttokttokBooted===true", timeout=15000)
    pg.wait_for_timeout(400)
    pg.eval_on_selector('[data-login="customer"]', "el=>el.click()")
    pg.wait_for_timeout(700)
    pg.evaluate("""() => { const pill=document.querySelector('#rolePill'); if(pill) pill.click();
      const b=document.querySelector('#roleSheet [data-role-switch="admin"]'); if(b) b.click(); }""")
    pg.wait_for_timeout(1200)
    pg.evaluate("()=>{const b=[...document.querySelectorAll('#a104First [data-a104-open]')]"
                ".find(e=>/예약/.test(e.textContent)); if(b) b.click();}")
    pg.wait_for_timeout(800)
    res = pg.evaluate("""async ()=>{
      const q=document.querySelector('#adminResvQueue'); const row=q.querySelector('[data-resv]');
      const btn=[...row.querySelectorAll('button')].find(x=>/방문 완료/.test(x.textContent));
      const r=btn.getBoundingClientRect(); const b0=window.__ttokttokGesture.badgeSwaps;
      document.elementFromPoint(r.x+r.width/2, r.y+r.height/2).click();
      await new Promise(z=>setTimeout(z,140));
      return {n:window.__ttokttokGesture.badgeSwaps-b0,
              all:[...document.querySelectorAll('.tt-badge-swap')].map(e=>e.textContent.trim()),
              inRow:!!document.querySelector('#adminResvQueue [data-resv] .tt-badge-swap')};
    }""")
    print(res)
    b.close()
