#!/usr/bin/env python3
"""v109 · 데스크톱(1024·1280) 내비게이션 실측 — 헤더 높이·탭바 사각형·겹침.

  python3 tests/_probe_v109.py --widths 1024,1280
"""
import argparse
import json
import os
import sys

os.environ.setdefault(
    "LD_LIBRARY_PATH",
    "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu",
)
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCAL = "file://" + os.path.join(ROOT, "index.html") + "?v=109&auth=demo&intro=0&skipTutorial=1"

MEASURE = r"""
() => {
  const r = (el) => { if (!el) return null; const b = el.getBoundingClientRect();
    return {x:Math.round(b.x),y:Math.round(b.y),w:Math.round(b.width),h:Math.round(b.height)}; };
  const cs = (el, p) => el ? getComputedStyle(el)[p] : null;
  const out = {};
  out.role = document.body.className;
  const hdr = document.querySelector('.app-header');
  out.header = r(hdr);
  out.headerPos = cs(hdr, 'position');
  const bars = {};
  document.querySelectorAll('.tabbar').forEach((b) => {
    const mode = b.getAttribute('data-mode');
    const vis = getComputedStyle(b).display !== 'none' && b.getBoundingClientRect().height > 0;
    bars[mode] = {rect: r(b), display: cs(b, 'display'), position: cs(b, 'position'),
      visible: vis, btns: [...b.querySelectorAll('.tabbtn')].map((t) => ({
        label: (t.getAttribute('aria-label') || t.textContent).trim(),
        rect: r(t), sel: t.getAttribute('aria-selected'),
        legacy: t.classList.contains('is-legacy94')}))};
  });
  out.bars = bars;
  const app = document.querySelector('.app');
  out.app = Object.assign(r(app), {scrollTop: app.scrollTop, scrollHeight: app.scrollHeight,
    clientHeight: app.clientHeight, paddingTop: cs(app,'paddingTop'), paddingBottom: cs(app,'paddingBottom')});
  out.main = r(document.querySelector('.app > main'));
  // 겹침: 보이는 카드가 탭바 사각형과 겹치는가
  const visBar = [...document.querySelectorAll('.tabbar')].find((b) => getComputedStyle(b).display !== 'none' && b.getBoundingClientRect().height > 0 && b.getBoundingClientRect().bottom > 0);
  if (visBar) {
    const bb = visBar.getBoundingClientRect();
    let hits = 0, sample = null;
    document.querySelectorAll('.card, .teacher, .t-item, .d3-v, .admin-card, .sec, .list').forEach((el) => {
      const e = el.getBoundingClientRect();
      if (e.width < 40 || e.height < 20) return;
      const ox = Math.min(e.right, bb.right) - Math.max(e.left, bb.left);
      const oy = Math.min(e.bottom, bb.bottom) - Math.max(e.top, bb.top);
      if (ox > 4 && oy > 4) { hits++; if (!sample) sample = {cls: el.className, rect: r(el)}; }
    });
    out.overlap = {count: hits, sample};
  }
  return out;
}
"""

SCROLL = r"""
() => {
  const app = document.querySelector('.app');
  if (app.scrollHeight > app.clientHeight) app.scrollTop = 400;
  else window.scrollTo(0, 400);
  return app.scrollTop;
}
"""


def short(m):
    vis = {k: (v["rect"], v["position"], [b["label"] + ":" + str(b["rect"]["w"]) + "x" + str(b["rect"]["h"]) for b in v["btns"] if b["rect"]["w"]]) for k, v in m["bars"].items() if v["visible"]}
    return json.dumps({"role": m["role"], "hdr": m["header"], "hdrPos": m["headerPos"], "app": m["app"], "main": m["main"], "bars": vis, "overlap": m.get("overlap")}, ensure_ascii=False)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--widths", default="1024,1280")
    ap.add_argument("--url", default=LOCAL)
    args = ap.parse_args()

    with sync_playwright() as p:
        br = p.chromium.launch()
        for w in [int(x) for x in args.widths.split(",")]:
            ctx = br.new_context(viewport={"width": w, "height": 900}, device_scale_factor=1)
            pg = ctx.new_page()
            pg.goto(args.url, wait_until="load")
            pg.wait_for_timeout(1200)
            pg.evaluate("()=>{const b=document.querySelector('[data-login=\"customer\"]'); if(b) b.click();}")
            pg.wait_for_timeout(1200)
            for role, switch in (("customer", None), ("therapist", "therapist"), ("admin", "admin")):
                if switch:
                    pg.evaluate("()=>{const p=document.querySelector('#rolePill'); if(p) p.click();}")
                    pg.wait_for_timeout(400)
                    pg.evaluate("(r)=>{const b=document.querySelector('#roleSheet [data-role-switch=\"'+r+'\"]'); if(b) b.click();}", switch)
                    pg.wait_for_timeout(1000)
                pg.evaluate("()=>{const a=document.querySelector('.app'); a.scrollTop=0; window.scrollTo(0,0);}")
                pg.wait_for_timeout(200)
                m = pg.evaluate(MEASURE)
                print(f"\n=== {w}px · {role} ===")
                print(short(m))
                pg.evaluate(SCROLL)
                pg.wait_for_timeout(300)
                m2 = pg.evaluate(MEASURE)
                print("  -- after scroll:", short(m2))
            ctx.close()
        br.close()


if __name__ == "__main__":
    main()
