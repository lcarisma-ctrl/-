#!/usr/bin/env python3
"""v121 · 기록 탭(최근 회차·주간 리포트) 실제 상태 계측 — 빈 상태·접기 버튼 중복 확인."""
import os
import json
import threading
import functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8792
HOST = "http://127.0.0.1:%d" % PORT
DEMO = HOST + "/index.html?auth=demo&intro=0&skipTutorial=1"

J = """() => {
  const box = (el) => { if (!el) return null; const r = el.getBoundingClientRect();
    return {l: Math.round(r.left), t: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height)}; };
  const rail = document.getElementById('journalRail89');
  const dots = document.getElementById('journalDots89');
  const wk = document.getElementById('weeklyCard');
  const folds = [...document.querySelectorAll('#screen-journal .f106-t')].map(b => ({id: b.getAttribute('data-f106-t'), txt: b.textContent.trim(), box: box(b)}));
  const heads = [...document.querySelectorAll('#screen-journal .jr89-head, #screen-journal #weeklyCard .card-head')].map(h => h.innerText.replace(/\\s+/g,' ').trim());
  return {rail: {n: rail ? rail.children.length : null, box: box(rail), html: rail ? rail.innerHTML.slice(0, 160) : null},
          dots: {n: dots ? dots.children.length : null, box: box(dots), html: dots ? dots.innerHTML.slice(0,120) : null},
          count: (document.getElementById('jr89Count')||{}).textContent,
          weekly: {hidden: wk ? wk.hidden : null, box: box(wk), body: (document.getElementById('weeklyBody')||{}).innerText},
          folds, heads, over: document.documentElement.scrollWidth - document.documentElement.clientWidth};
}"""


def serve():
    h = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def run(b, W, H, mob, role, tag):
    ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=1, is_mobile=mob, has_touch=mob, locale="ko-KR")
    ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
    pg = ctx.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(DEMO)
    pg.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    pg.wait_for_timeout(300)
    pg.eval_on_selector('[data-login="%s"]' % role, "el => el.click()")
    pg.wait_for_timeout(1500)
    pg.evaluate("() => { const t = document.querySelector('.tabbtn[data-tab=\"journal\"], .tabbtn[data-tab=\"tp-journal\"]'); if (t) t.click(); }")
    pg.wait_for_timeout(900)
    print("\n[%s] %s" % (tag, json.dumps(pg.evaluate(J), ensure_ascii=False)))
    print("[%s] errs %s" % (tag, errs[:2]))
    pg.screenshot(path="/workspace/work/ttokttok-v80/tmp/v121_journal_%s.png" % tag)
    ctx.close()


if __name__ == "__main__":
    srv = serve()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--no-sandbox", "--font-render-hinting=none"])
            run(b, 390, 844, True, "customer", "390-cust")
            run(b, 1280, 900, False, "customer", "1280-cust")
            run(b, 390, 844, True, "therapist", "390-tp")
            b.close()
    finally:
        srv.shutdown()
