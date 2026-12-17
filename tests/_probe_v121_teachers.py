#!/usr/bin/env python3
"""v121 확인 — 선생님 목록 인원이 390과 1280에서 달라 보이는지(추천 레일 vs 목록)."""
import os
import json
import threading
import functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8799
Q = """() => {
  const t = [...document.querySelectorAll('#teacherList .teacher')];
  return {n: t.length, names: t.slice(0,3).map(x => (x.querySelector('.t-name')||{}).textContent),
          count: (document.querySelector('#teacherCount94')||document.querySelector('[id*=teacherCount]')||{}).textContent,
          rail: document.querySelectorAll('#teacherRec .teacher, #recRail .teacher, [data-rec-rail] .teacher').length,
          visTab: (document.querySelector('#teacherViewTabs .is-on')||{}).textContent,
          cat: (document.querySelector('#teacherFilters .is-on')||{}).textContent,
          region: (document.querySelector('#regionFilters .is-on')||{}).textContent,
          quick: [...document.querySelectorAll('[data-teacher-quick].is-on, .t88-chip.is-on')].map(x=>x.textContent.slice(0,10)),
          bodyClass: document.body.className};
}"""


def serve():
    h = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def run(b, W, H, mob, tag):
    ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=1, is_mobile=mob, has_touch=mob, locale="ko-KR")
    ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
    pg = ctx.new_page()
    pg.goto("http://127.0.0.1:%d/index.html?auth=demo&intro=0&skipTutorial=1" % PORT)
    pg.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
    pg.wait_for_timeout(300)
    pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
    pg.wait_for_timeout(1500)
    pg.evaluate("() => { const t = document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"teachers\"], .tabbtn[data-tab=\"teachers\"]'); if (t) t.click(); }")
    pg.wait_for_timeout(1200)
    print(tag, json.dumps(pg.evaluate(Q), ensure_ascii=False))
    ctx.close()


if __name__ == "__main__":
    srv = serve()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(args=["--no-sandbox"])
            run(b, 390, 844, True, "390 ")
            run(b, 1024, 800, False, "1024")
            run(b, 1280, 900, False, "1280")
            b.close()
    finally:
        srv.shutdown()
