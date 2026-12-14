#!/usr/bin/env python3
"""v110 · 1280 찾기 상세 열(#teacherPane) 높이·내부 스크롤 실측.

  python3 tests/_probe_v110_pane.py --sizes 1280x768,1366x768,1280x800,1440x900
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
URL = "file://" + os.path.join(ROOT, "index.html") + "?v=110&intro=0&skipTutorial=1"

JS = r"""
() => {
  const r = (el) => { if (!el) return null; const b = el.getBoundingClientRect();
    return {x:Math.round(b.x),y:Math.round(b.y),w:Math.round(b.width),h:Math.round(b.height),b:Math.round(b.bottom)}; };
  const pane = document.querySelector('#teacherPane');
  const cs = getComputedStyle(pane);
  const side = document.querySelector('#teacherSideCol');
  const out = {vh: innerHeight, pane: r(pane), paneStyle: {top: cs.top, height: cs.height, maxHeight: cs.maxHeight,
    padding: cs.padding, overflowY: cs.overflowY},
    paneScroll: pane.scrollHeight, paneClient: pane.clientHeight,
    side: r(side), navStop: getComputedStyle(document.documentElement).getPropertyValue('--nav109-stop').trim(),
    navTop: getComputedStyle(document.documentElement).getPropertyValue('--nav109-top').trim(),
    navH: getComputedStyle(document.documentElement).getPropertyValue('--nav109-h').trim(),
    hdr: r(document.querySelector('.app-header')), nav: r(document.querySelector('nav.tabbar[data-mode="customer"]')),
    rows: [...pane.children].map((el) => ({cls: String(el.className).slice(0, 40), rect: r(el)}))};
  return out;
}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sizes", default="1280x768,1366x768,1280x800,1440x900")
    args = ap.parse_args()
    with sync_playwright() as p:
        br = p.chromium.launch()
        for spec in args.sizes.split(","):
            w, h = [int(x) for x in spec.split("x")]
            ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
            pg = ctx.new_page()
            pg.goto(URL, wait_until="load")
            pg.wait_for_timeout(1000)
            pg.evaluate("""()=>{const b=document.querySelector('[data-login="customer"]'); if(b)b.click();}""")
            pg.wait_for_timeout(1200)
            pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
            pg.wait_for_timeout(700)
            pg.eval_on_selector("#teacherList .teacher", "el => el.click()")
            pg.wait_for_timeout(800)
            m = pg.evaluate(JS)
            print(f"\n=== {w}x{h} ===")
            print(json.dumps(m, ensure_ascii=False)[:1800])
            ctx.close()
        br.close()


if __name__ == "__main__":
    main()
