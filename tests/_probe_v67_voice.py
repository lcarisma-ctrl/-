#!/usr/bin/env python3
"""v67 · 말로 쓰기 줄(.voice-row) 두 버튼이 나란히 서는지 — 320·390.""" 
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright  # noqa: E402

URL = "file://" + os.path.join(ROOT, "index.html") + "?intro=0&skipTutorial=1&auth=demo"

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
    for w, h in ((320, 568), (390, 844)):
        ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=2, is_mobile=True,
                            has_touch=True, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
        pg = ctx.new_page()
        pg.goto(URL)
        pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
        pg.wait_for_timeout(300)
        pg.eval_on_selector('[data-login="therapist"]', "el => el.click()")
        pg.wait_for_timeout(700)
        # '그만 말하기'를 잠깐 보이게 해 두 버튼 자리를 잰다
        info = pg.evaluate("""() => {
          const stop = document.getElementById('qlVoiceStop');
          if (stop) stop.hidden = false;
          const row = document.querySelector('.voice-row');
          const bs = [...row.querySelectorAll('.btn')].map(b => { const r = b.getBoundingClientRect();
            return {t: Math.round(r.top), l: Math.round(r.left), w: Math.round(r.width)}; });
          return {rowW: Math.round(row.getBoundingClientRect().width), btns: bs,
                  sameLine: bs.length > 1 && Math.abs(bs[0].t - bs[1].t) <= 2,
                  docW: document.documentElement.scrollWidth};
        }""")
        print(w, info)
        el = pg.query_selector('#qlVoiceBlock')
        if el:
            el.scroll_into_view_if_needed()
            pg.wait_for_timeout(200)
            pg.screenshot(path=os.path.join(ROOT, "preview", "v67_voice_row_%d.png" % w))
        ctx.close()
    b.close()
