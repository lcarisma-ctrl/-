#!/usr/bin/env python3
"""v115 디버그: (1) 아주 크게 시작 화면 높이 구성 (2) 320 아주 크게 위치 안내 0폭 원인."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")

from playwright.sync_api import sync_playwright

URL = "file://" + os.path.join(ROOT, "index.html")


def make(browser, w, h, mob, scale="xl"):
    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                              is_mobile=mob, has_touch=mob, locale="ko-KR")
    ctx.add_init_script(
        "try{localStorage.setItem('ttokttok_theme_v1','light');"
        "localStorage.setItem('ttokttok_textsize_v1','%s');"
        "localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % scale)
    page = ctx.new_page()
    return ctx, page


GATE_JS = """() => {
  const g = document.getElementById('entryGate');
  const inner = g.querySelector('.gate-inner');
  const out = {gate: {sh: g.scrollHeight, ch: g.clientHeight, h: Math.round(g.getBoundingClientRect().height)},
               inner: {sh: inner.scrollHeight, ch: inner.clientHeight, h: Math.round(inner.getBoundingClientRect().height)},
               kids: []};
  const walk = (el, depth) => {
    for (const c of el.children) {
      const r = c.getBoundingClientRect();
      if (!r.height) continue;
      out.kids.push({d: depth, cls: (c.className||'').toString().slice(0,40), id: c.id,
                     h: Math.round(r.height), mt: getComputedStyle(c).marginTop, mb: getComputedStyle(c).marginBottom});
      if (depth < 2) walk(c, depth + 1);
    }
  };
  walk(inner, 0);
  return out;
}"""

GPS_JS = """() => {
  const b = document.getElementById('gpsBar');
  const t = b.querySelector('.gps-text');
  const cs = getComputedStyle(b);
  const active = [...document.querySelectorAll('.screen')].filter(s => s.classList.contains('is-active')).map(s => s.id);
  const tab = document.querySelector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]');
  const tb = tab ? tab.getBoundingClientRect() : null;
  const parentHidden = (el) => { let p = el; while (p) { const s = getComputedStyle(p); if (s.display === 'none') return p.id || p.className; p = p.parentElement; } return null; };
  return {disp: cs.display, vis: cs.visibility, barW: Math.round(b.getBoundingClientRect().width),
          barH: Math.round(b.getBoundingClientRect().height),
          textW: Math.round(t.getBoundingClientRect().width), textH: Math.round(t.getBoundingClientRect().height),
          hiddenBy: parentHidden(b), active, tabFound: !!tab,
          tabBox: tb ? {w: Math.round(tb.width), h: Math.round(tb.height), top: Math.round(tb.top)} : null,
          tabbar: (() => { const tb2 = document.querySelector('.tabbar[data-mode="customer"]'); if (!tb2) return null;
            const r = tb2.getBoundingClientRect(); return {w: Math.round(r.width), h: Math.round(r.height), top: Math.round(r.top), disp: getComputedStyle(tb2).display}; })()};
}"""

with sync_playwright() as p:
    browser = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files", "--font-render-hinting=none"])
    for w, h, mob in ((390, 844, True), (1280, 900, False)):
        ctx, page = make(browser, w, h, mob)
        page.goto(URL + "?intro=0&skipTutorial=1")
        page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        page.wait_for_timeout(320)
        print("=== GATE %dx%d xl" % (w, h))
        print(json.dumps(page.evaluate(GATE_JS), ensure_ascii=False, indent=1))
        ctx.close()

    ctx, page = make(browser, 320, 568, True)
    page.goto(URL + "?intro=0&skipTutorial=1")
    page.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    page.wait_for_timeout(200)
    page.eval_on_selector('[data-login="customer"]', "el => el.click()")
    page.wait_for_timeout(400)
    print("=== 320xl after login", json.dumps(page.evaluate("() => ({active: [...document.querySelectorAll('.screen')].filter(s=>s.classList.contains('is-active')).map(s=>s.id)})"), ensure_ascii=False))
    page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()")
    page.wait_for_timeout(500)
    print("=== 320xl after teachers tap")
    print(json.dumps(page.evaluate(GPS_JS), ensure_ascii=False, indent=1))
    page.screenshot(path=os.path.join(ROOT, "preview", "dbg_v115_320xl_teachers.png"))
    ctx.close()
    browser.close()
