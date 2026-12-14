#!/usr/bin/env python3
"""v109 · 잔여 실패 6건 현장 확인 — 시작 화면 수납·공유 버튼·관리자 지표/처리 열.

  python3 tests/_probe_v109b.py --out /workspace/downloads/ttokttok-v109/probe
"""
import argparse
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
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/workspace/downloads/ttokttok-v109/probe")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    with sync_playwright() as p:
        br = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])

        # --- 320×568 시작 화면
        ctx = br.new_context(viewport={"width": 320, "height": 568}, is_mobile=True, has_touch=True,
                             device_scale_factor=2, locale="ko-KR")
        pg = ctx.new_page()
        pg.goto(URL, wait_until="load")
        pg.wait_for_timeout(1200)
        fit = pg.evaluate("""() => {
          const g = document.getElementById('entryGate');
          const gs = getComputedStyle(g);
          const inner = g.querySelector('.gate-inner');
          const rows = {};
          [...inner.children].forEach((el) => { const r = el.getBoundingClientRect();
            rows[(el.className || el.tagName) + '#' + (el.id || '')] = [Math.round(r.y), Math.round(r.height)]; });
          const ir = inner.getBoundingClientRect();
          return {sh: g.scrollHeight, ch: g.clientHeight, innerH: Math.round(ir.height), innerY: Math.round(ir.y),
                  gateOverflow: gs.overflowY, padding: gs.padding, innerPad: getComputedStyle(inner).padding,
                  rows};
        }""")
        print(json.dumps(fit, ensure_ascii=False, indent=1))
        pg.screenshot(path=os.path.join(args.out, "gate-320x568.png"))
        pg.screenshot(path=os.path.join(args.out, "gate-320x568-full.png"), full_page=True)
        ctx.close()

        # --- 1280 고객: 일지 공유 버튼
        ctx = br.new_context(viewport={"width": 1280, "height": 900}, locale="ko-KR")
        pg = ctx.new_page()
        pg.goto(URL, wait_until="load")
        pg.wait_for_timeout(1000)
        pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
        pg.wait_for_timeout(800)
        pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]', "el => el.click()")
        pg.wait_for_timeout(600)
        pg.eval_on_selector('#journalSeg82 [data-jseg="record"]', "el => el.click()")
        pg.wait_for_timeout(400)
        share = pg.evaluate("""() => {
          const s = document.getElementById('shareBtn');
          const path = [];
          let el = s;
          while (el && el !== document.body) { const cs = getComputedStyle(el);
            path.push([el.tagName + '.' + (el.className||'') + '#' + (el.id||''), cs.display, cs.visibility, Math.round(el.getBoundingClientRect().width), Math.round(el.getBoundingClientRect().height)]);
            el = el.parentElement; }
          return {path, hidden: s ? s.hidden : null, offsets: s ? [s.offsetWidth, s.offsetHeight] : null};
        }""")
        print("\n#shareBtn:", json.dumps(share, ensure_ascii=False, indent=1))
        pg.screenshot(path=os.path.join(args.out, "journal-record-1280.png"))

        # --- 1280 관리자: 지표/처리 열
        pg.evaluate("() => document.getElementById('entryGate').classList.add('is-open')")
        pg.wait_for_timeout(150)
        pg.eval_on_selector('[data-login="admin"]', "el => el.click()")
        pg.wait_for_timeout(900)
        for tab in ("settle", "today"):
            pg.evaluate("""(t) => { const b = document.querySelector('#adminSeg88 [data-s88="admin:'+t+'"]'); if (b) b.click(); }""", tab)
            pg.wait_for_timeout(700)
            info = pg.evaluate("""() => {
              const one = (sel) => { const el = document.querySelector(sel); if (!el) return 'MISSING';
                const cs = getComputedStyle(el); const r = el.getBoundingClientRect();
                const chain = []; let n = el;
                while (n && n !== document.body) { const c = getComputedStyle(n);
                  if (c.display === 'none' || c.visibility === 'hidden' || n.hidden) chain.push(n.tagName + '#' + (n.id||'') + '.' + (n.className||'') + '|' + c.display + (n.hidden ? '|hidden' : ''));
                  n = n.parentElement; }
                return {w: Math.round(r.width), h: Math.round(r.height), display: cs.display, hiddenAttr: el.hidden, blockedBy: chain}; };
              return {body: document.body.className, metrics: one('#adminMetricsSec'), ops: one('#adminOpsSec'), verify: one('#adminVerifySec')};
            }""")
            print("\nadmin tab", tab, ":", json.dumps(info, ensure_ascii=False, indent=1))
            pg.screenshot(path=os.path.join(args.out, "admin-%s-1280.png" % tab))
        ctx.close()
        br.close()


if __name__ == "__main__":
    main()
