import os
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={'width': 390, 'height': 844})
    pg.goto('file://' + os.path.abspath('index.html'))
    pg.wait_for_timeout(700)
    pg.evaluate("""() => { const b = document.querySelector('[data-login="admin"]'); if (b) b.click(); }""")
    pg.wait_for_timeout(900)
    res = pg.evaluate("""() => {
      const r = window.__ttokttokAdm104Api.open('verify');
      const el = document.getElementById('adminVerifySec');
      const c = getComputedStyle(el);
      const rc = el.getBoundingClientRect();
      const chain = [];
      let n = el;
      while (n && n !== document.body) {
        const s = getComputedStyle(n);
        chain.push([n.id || n.className, s.display, s.visibility, Math.round(n.getBoundingClientRect().height)]);
        n = n.parentElement;
      }
      return { res: r, display: c.display, cls: el.className, rect: [Math.round(rc.x), Math.round(rc.y), Math.round(rc.width), Math.round(rc.height)],
        tab: document.getElementById('adminSeg88').getAttribute('data-s88-tab'),
        open: document.getElementById('screen-admin').classList.contains('adm104-open'), chain };
    }""")
    print(res)
    b.close()
