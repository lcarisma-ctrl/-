#!/usr/bin/env python3
"""v110 · 시작 화면(게이트) 높이 수납 실측 — 뷰포트별 스크롤 여부·법적 고지 위치.

  python3 tests/_probe_v110.py --sizes 320x568,375x667,390x844,768x1024,1024x768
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
LOCAL = "file://" + os.path.join(ROOT, "index.html") + "?v=110&intro=0&skipTutorial=1"

MEASURE = r"""
() => {
  const r = (el) => { if (!el) return null; const b = el.getBoundingClientRect();
    return {x:Math.round(b.x),y:Math.round(b.y),w:Math.round(b.width),h:Math.round(b.height),b:Math.round(b.bottom)}; };
  const g = document.querySelector('#entryGate');
  const inner = g && g.querySelector('.gate-inner');
  const out = {vh: window.innerHeight, vw: window.innerWidth};
  out.gateVisible = g ? (getComputedStyle(g).display !== 'none') : false;
  out.docScroll = document.documentElement.scrollHeight;
  out.bodyScroll = document.body.scrollHeight;
  out.inner = r(inner);
  out.innerScroll = inner ? inner.scrollHeight : null;
  out.innerClient = inner ? inner.clientHeight : null;
  const pick = (sel) => r(document.querySelector(sel));
  out.parts = {
    head: pick('#entryGate .g94-head'),
    hello: pick('#entryGate .g94-hello'),
    title: pick('#entryGate .g94-title'),
    sub: pick('#entryGate .g94-sub'),
    book: pick('#entryGate .g94-book'),
    cta: pick('#entryGate .g94-cta'),
    grid: pick('#entryGate .g94-grid'),
    trust: pick('#entryGate .gate-trust92'),
    bottom: pick('#entryGate .gate-bottom'),
    legal: pick('#entryGate .gate-legal'),
    product: pick('#entryGate .g94-product'),
    quiet: pick('#entryGate .g68-quiet'),
  };
  // 마지막으로 보이는 요소의 아래 끝
  let maxB = 0, maxSel = '';
  document.querySelectorAll('#entryGate *').forEach((el) => {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || cs.opacity === '0') return;
    const b = el.getBoundingClientRect();
    if (b.height < 1 || b.width < 1) return;
    if (b.bottom > maxB) { maxB = b.bottom; maxSel = el.className || el.tagName; }
  });
  out.maxBottom = Math.round(maxB);
  out.maxSel = String(maxSel).slice(0, 60);
  out.tscale = getComputedStyle(document.documentElement).getPropertyValue('--fs-scale').trim();
  return out;
}
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sizes", default="320x568,375x667,390x844,768x1024,1024x768,1280x800,1366x768")
    ap.add_argument("--url", default=LOCAL)
    ap.add_argument("--scale", default="")
    args = ap.parse_args()

    with sync_playwright() as p:
        br = p.chromium.launch()
        for spec in args.sizes.split(","):
            w, h = [int(x) for x in spec.split("x")]
            ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
            pg = ctx.new_page()
            if args.scale:
                pg.add_init_script(
                    "try{localStorage.setItem('ttokttok_fs_v1','" + args.scale + "')}catch(e){}"
                )
            pg.goto(args.url, wait_until="load")
            pg.wait_for_timeout(900)
            m = pg.evaluate(MEASURE)
            scroll = m["innerScroll"] and m["innerClient"] and m["innerScroll"] > m["innerClient"] + 1
            print(f"\n=== {w}x{h} ===")
            print(json.dumps({k: m[k] for k in ("vh", "gateVisible", "innerScroll", "innerClient", "maxBottom", "maxSel", "tscale")}, ensure_ascii=False))
            print("  scroll?", scroll, " overflowBy:", (m["innerScroll"] - m["innerClient"]) if scroll else 0)
            print("  parts:", json.dumps({k: (v["b"] if v else None) for k, v in m["parts"].items()}, ensure_ascii=False))
            ctx.close()
        br.close()


if __name__ == "__main__":
    main()
