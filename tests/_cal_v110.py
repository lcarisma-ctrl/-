#!/usr/bin/env python3
"""v110 캘리브레이션 2 — 세 단계(800/760/660) 후보를 주입해 시작 화면 높이를 잰다."""
import os

os.environ.setdefault(
    "LD_LIBRARY_PATH",
    "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu",
)
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "file://" + os.path.join(ROOT, "index.html") + "?v=110&intro=0&skipTutorial=1"

T1 = """
@media (max-height:800px){
  #entryGate .gate-inner{padding:calc(6px + env(safe-area-inset-top)) 16px calc(8px + env(safe-area-inset-bottom))}
  #entryGate .g94-head{padding:4px 0 2px}
  #entryGate .g68-logo{width:36px;height:36px;border-radius:12px}
  #entryGate .g94-hello{margin-top:7px}
  #entryGate .g94-title{font-size:calc(25px * var(--fs-scale));line-height:1.16}
  #entryGate .g94-sub{margin-top:4px}
  #entryGate .g94-book{margin-top:8px;padding:8px}
  #entryGate .g94-cta{height:48px;min-height:48px;margin-top:5px}
  #entryGate .g94-grid{gap:6px;margin-top:6px}
  #entryGate .g94-q{padding:6px 10px}
  #entryGate .g94-q-ico{margin-bottom:4px}
  #entryGate .gate-trust92{margin-top:5px}
  #entryGate .gate-bottom{margin-top:6px;padding-top:4px}
  #entryGate .g94-product{min-height:44px}
  #entryGate .g68-quiet button{min-height:36px}
  #entryGate .gate-legal{margin-top:2px}
}
"""

T2 = """
@media (max-height:760px){
  #entryGate .gate-inner{padding:calc(6px + env(safe-area-inset-top)) 15px calc(8px + env(safe-area-inset-bottom))}
  #entryGate .g94-head{padding:4px 0 2px}
  #entryGate .g68-logo{width:34px;height:34px;border-radius:11px}
  #entryGate .g68-word{font-size:calc(17px * var(--fs-scale))}
  #entryGate .g94-hello{margin-top:10px}
  #entryGate .g94-eyebrow{padding:3px 9px;margin-bottom:4px;font-size:calc(11px * var(--fs-scale))}
  #entryGate .g94-title{font-size:calc(25px * var(--fs-scale));line-height:1.2}
  #entryGate .g94-sub{margin-top:4px;font-size:calc(12.5px * var(--fs-scale))}
  #entryGate .g94-book{margin-top:9px;padding:9px;border-radius:16px}
  #entryGate .g94-book-head{display:none}
  #entryGate .g94-cta{height:48px;min-height:48px;margin-top:0;font-size:calc(15.5px * var(--fs-scale))}
  #entryGate .g94-grid{gap:6px;margin-top:7px}
  #entryGate .g94-q{flex-direction:row;align-items:center;gap:8px;min-height:46px;padding:0 10px;border-radius:14px}
  #entryGate .g94-q-ico{width:26px;height:26px;border-radius:8px;margin:0}
  #entryGate .g94-q-ico .ic{width:15px;height:15px}
  #entryGate .g94-q b{font-size:calc(13px * var(--fs-scale));line-height:1.2}
  #entryGate .g94-q>span:last-child{display:none}
  #entryGate .gate-trust92{margin-top:8px;font-size:calc(10.5px * var(--fs-scale));line-height:1.4}
  #entryGate .gate-bottom{margin-top:auto;padding-top:8px}
  #entryGate .g94-product{min-height:46px}
  #entryGate .g68-quiet button{min-height:38px}
  #entryGate .gate-legal{margin-top:5px;font-size:calc(10px * var(--fs-scale));line-height:1.45}
}
"""

T3 = """
@media (max-height:660px){
  #entryGate .gate-inner{padding:calc(4px + env(safe-area-inset-top)) 14px calc(6px + env(safe-area-inset-bottom))}
  #entryGate .g68-logo{width:30px;height:30px;border-radius:9px}
  #entryGate .g94-hello{margin-top:6px}
  #entryGate .g94-eyebrow,#entryGate .g94-sub,#entryGate .g94-book-head{display:none}
  #entryGate .g94-title{font-size:calc(22px * var(--fs-scale));line-height:1.18;margin-top:0}
  #entryGate .g94-book{margin-top:6px;padding:6px;border-radius:16px}
  #entryGate .g94-cta{height:48px;min-height:48px;margin-top:0;font-size:calc(15px * var(--fs-scale))}
  #entryGate .g94-grid{margin-top:6px;gap:6px}
  #entryGate .g94-q{flex-direction:row;align-items:center;gap:8px;height:44px;min-height:44px;padding:0 8px;border-radius:13px}
  #entryGate .g94-q-ico{width:22px;height:22px;border-radius:7px;margin:0}
  #entryGate .g94-q-ico .ic{width:13px;height:13px}
  #entryGate .g94-q b{font-size:calc(12px * var(--fs-scale));line-height:1.2}
  #entryGate .g94-q>span:last-child{display:none}
  #entryGate .gate-trust92{margin-top:6px;font-size:calc(10px * var(--fs-scale));line-height:1.35}
  #entryGate .gate-bottom{margin-top:auto;padding-top:6px}
  #entryGate .gate-legal{margin-top:4px;font-size:calc(9.5px * var(--fs-scale));line-height:1.4}
}
"""

MEASURE = r"""
() => {
  const r = (el) => { if (!el) return null; const b = el.getBoundingClientRect();
    return {y:Math.round(b.y),h:Math.round(b.height),b:Math.round(b.bottom)}; };
  const g = document.querySelector('#entryGate');
  const inner = g.querySelector('.gate-inner');
  let maxB = 0, maxSel = '';
  g.querySelectorAll('*').forEach((el) => {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') return;
    const b = el.getBoundingClientRect();
    if (b.height < 1 || b.width < 1) return;
    if (b.bottom > maxB) { maxB = b.bottom; maxSel = (el.className||el.tagName); }
  });
  return {vh: innerHeight, gateScroll: g.scrollHeight, over: g.scrollHeight - innerHeight,
    maxBottom: Math.round(maxB), maxSel: String(maxSel).slice(0,32),
    inner: r(inner), head: r(g.querySelector('.g94-head')), hello: r(g.querySelector('.g94-hello')),
    book: r(g.querySelector('.g94-book')), grid: r(g.querySelector('.g94-grid')),
    trust: r(g.querySelector('.gate-trust92')), bottom: r(g.querySelector('.gate-bottom')),
    legal: r(g.querySelector('.gate-legal'))};
}
"""

with sync_playwright() as p:
    br = p.chromium.launch()
    for w, h in [(320, 568), (360, 640), (375, 667), (390, 700), (390, 740), (768, 720), (1024, 768), (1280, 768), (1280, 800), (1440, 900)]:
        ctx = br.new_context(viewport={"width": w, "height": h}, device_scale_factor=1)
        pg = ctx.new_page()
        pg.goto(URL, wait_until="load")
        pg.wait_for_timeout(700)
        pg.add_style_tag(content=T1 + T2 + T3)
        pg.wait_for_timeout(250)
        m = pg.evaluate(MEASURE)
        print(f"{w}x{h}: over={m['over']:+4} maxB={m['maxBottom']:4} vh={m['vh']:4} | book {m['book']['b']-m['book']['y']} grid {m['grid']['b']-m['grid']['y']} bottom {m['bottom']['y']}..{m['bottom']['b']} legal {m['legal']['y']}..{m['legal']['b']}")
        ctx.close()
    br.close()
