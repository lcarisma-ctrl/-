import os
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 1280, 'height': 900})
    pg.goto('file://' + os.path.abspath('index.html'))
    pg.wait_for_timeout(800)
    pg.evaluate("""() => { const b = document.querySelector('[data-login="admin"]'); if (b) b.click(); }""")
    pg.wait_for_timeout(1000)
    print(pg.evaluate("""() => {
      const nav = document.getElementById('adminSeg88');
      const cs = getComputedStyle(nav);
      const r = nav.getBoundingClientRect();
      const scr = document.getElementById('screen-admin');
      const scs = getComputedStyle(scr);
      return { pos: cs.position, left: cs.left, right: cs.right, bottom: cs.bottom, width: cs.width, rect: [Math.round(r.x), Math.round(r.y), Math.round(r.width), Math.round(r.height)],
        screenPos: scs.position, screenTransform: scs.transform, screenFilter: scs.filter, screenContain: scs.contain, screenOverflow: scs.overflow,
        appTransform: getComputedStyle(document.getElementById('appRoot')).transform,
        innerW: window.innerWidth };
    }"""))
    b.close()
