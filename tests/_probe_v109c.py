#!/usr/bin/env python3
"""v109 · 관리자 카드→상세(1280)와 일지 구역 탭 구조 확인."""
import json
import os

os.environ.setdefault(
    "LD_LIBRARY_PATH",
    "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu",
)
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "file://" + os.path.join(ROOT, "index.html") + "?v=109&intro=0&skipTutorial=1"


def main():
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])

        # journal structure
        ctx = br.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
        pg = ctx.new_page()
        pg.goto(URL, wait_until="load")
        pg.wait_for_timeout(900)
        pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
        pg.wait_for_timeout(700)
        pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]', "el => el.click()")
        pg.wait_for_timeout(600)
        print("JOURNAL:", json.dumps(pg.evaluate("""() => {
          const segs = [...document.querySelectorAll('#journalSeg82 button')].map(b => [b.getAttribute('data-jseg'), b.textContent.trim(), b.getAttribute('aria-selected'), b.className]);
          const panes = [...document.querySelectorAll('#journal .jp82')].map(x => [x.getAttribute('data-jp'), x.className, getComputedStyle(x).display, Math.round(x.getBoundingClientRect().height)]);
          const segAll = [...document.querySelectorAll('[data-js107]')].map(b => [b.getAttribute('data-js107'), b.textContent.trim(), b.className]);
          return {segs, panes, segAll};
        }"""), ensure_ascii=False, indent=1))
        for sel in ('#journalSeg82 [data-jseg="record"]', '[data-js107="record"]'):
            pg.evaluate("""(s) => { const b = document.querySelector(s); if (b) b.click(); }""", sel)
            pg.wait_for_timeout(500)
            print(sel, "->", json.dumps(pg.evaluate("""() => {
              const panes = [...document.querySelectorAll('#journal .jp82')].map(x => [x.getAttribute('data-jp'), x.className, Math.round(x.getBoundingClientRect().height)]);
              const s = document.getElementById('shareBtn'); const r = s.getBoundingClientRect();
              return {panes, share: [Math.round(r.width), Math.round(r.height)]};
            }"""), ensure_ascii=False))

        # admin detail
        pg.evaluate("() => document.getElementById('entryGate').classList.add('is-open')")
        pg.wait_for_timeout(150)
        pg.eval_on_selector('[data-login="admin"]', "el => el.click()")
        pg.wait_for_timeout(900)
        print("\nADMIN TAB CARDS:", json.dumps(pg.evaluate("""() => [...document.querySelectorAll('#screen-admin [data-a104-open], #screen-admin .a104-card, #screen-admin [data-a104]')].map(e => [e.tagName, e.className, (e.textContent||'').trim().slice(0,40), e.getAttribute('data-a104-open')])"""), ensure_ascii=False, indent=1))
        for tab, card in (("settle", None), ("today", None)):
            pg.evaluate("""(t) => { const b = document.querySelector('#adminSeg88 [data-s88="admin:'+t+'"]'); if (b) b.click(); }""", tab)
            pg.wait_for_timeout(600)
            print("\n-- tab", tab, json.dumps(pg.evaluate("""() => [...document.querySelectorAll('#screen-admin .a104-card, #screen-admin [data-admopen], #screen-admin [data-a104open]')].filter(e => e.offsetParent).map(e => [e.tagName, e.className, (e.textContent||'').trim().slice(0,50), e.outerHTML.slice(0, 160)])"""), ensure_ascii=False, indent=1)[:1500])
            # click first visible card
            pg.evaluate("""() => { const c = [...document.querySelectorAll('#screen-admin .a104-card, #screen-admin [data-admopen], #screen-admin [data-a104open]')].find(e => e.offsetParent); if (c) c.click(); }""")
            pg.wait_for_timeout(700)
            print("   after open:", json.dumps(pg.evaluate("""() => {
              const d = document.getElementById('admDetail104'); const r = d.getBoundingClientRect();
              const m = document.getElementById('adminMetricsSec'); const o = document.getElementById('adminOpsSec');
              const cols = d.querySelector('.tt46-cols');
              const g = (el) => el ? [Math.round(el.getBoundingClientRect().width), Math.round(el.getBoundingClientRect().height), getComputedStyle(el).display] : null;
              return {detail: [Math.round(r.width), Math.round(r.height), getComputedStyle(d).display], metrics: g(m), ops: g(o),
                      cols: cols ? [Math.round(cols.getBoundingClientRect().width), getComputedStyle(cols).gridTemplateColumns] : null,
                      kids: [...d.querySelectorAll('.a104-body > *')].map(e => [e.id, e.className.slice(0,30), Math.round(e.getBoundingClientRect().width)]).slice(0,12)};
            }"""), ensure_ascii=False, indent=1))
            pg.screenshot(path="/workspace/downloads/ttokttok-v109/probe/admin-detail-%s-1280.png" % tab)
            pg.evaluate("""() => { const b = document.querySelector('#admDetail104 [data-a104-close], #admDetail104 .a104-close'); if (b) b.click(); }""")
            pg.wait_for_timeout(400)
        ctx.close()
        br.close()


if __name__ == "__main__":
    main()
