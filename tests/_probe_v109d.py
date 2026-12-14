#!/usr/bin/env python3
"""v109 · 관리자 카드 → 상세에서 어떤 구역이 열리는지 (settle·today)."""
import json
import os

os.environ.setdefault(
    "LD_LIBRARY_PATH",
    "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu",
)
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "file://" + os.path.join(ROOT, "index.html") + "?v=109&intro=0&skipTutorial=1"

JS = """() => {
  const d = document.getElementById('admDetail104');
  const g = (sel) => { const el = document.querySelector(sel); if (!el) return 'MISSING';
    const r = el.getBoundingClientRect(); return [Math.round(r.x), Math.round(r.width), Math.round(r.height), getComputedStyle(el).display]; };
  const cols = d.querySelector('.a104-body .tt46-cols, .a104-body > .tt46-cols');
  return {open: !d.hidden && getComputedStyle(d).display !== 'none',
    metrics: g('#adminMetricsSec'), ops: g('#adminOpsSec'), verify: g('#adminVerifySec'),
    settleMgr: g('#adminSettleSec'), cols: cols ? [Math.round(cols.getBoundingClientRect().width), getComputedStyle(cols).gridTemplateColumns,
      [...cols.children].map(c => [c.className.slice(0,24), Math.round(c.getBoundingClientRect().width)])] : null};
}"""


def main():
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
        ctx = br.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
        pg = ctx.new_page()
        pg.goto(URL, wait_until="load")
        pg.wait_for_timeout(900)
        pg.eval_on_selector('[data-login="admin"]', "el => el.click()")
        pg.wait_for_timeout(900)
        for tab in ("settle", "today"):
            pg.evaluate("""(t) => { const b = document.querySelector('#adminSeg88 [data-s88="admin:'+t+'"]'); if (b) b.click(); }""", tab)
            pg.wait_for_timeout(600)
            cards = pg.evaluate("""() => [...document.querySelectorAll('#screen-admin [data-a104-open]')].filter(e => e.offsetParent)
                 .map(e => [e.getAttribute('data-a104-open'), (e.getAttribute('aria-label') || '').slice(0, 30)])""")
            print("\n== tab", tab, cards)
            for key, _ in cards:
                pg.evaluate("(k) => { const b = document.querySelector('#screen-admin [data-a104-open=\"'+k+'\"]'); if (b) b.click(); }", key)
                pg.wait_for_timeout(600)
                print("  open", key, "->", json.dumps(pg.evaluate(JS), ensure_ascii=False))
                pg.evaluate("() => { const b = document.querySelector('#admDetail104 [data-a104-close], #admDetail104 .a104-back, #admDetail104 [data-a104back]'); if (b) b.click(); }")
                pg.wait_for_timeout(400)
        ctx.close()
        br.close()


if __name__ == "__main__":
    main()
