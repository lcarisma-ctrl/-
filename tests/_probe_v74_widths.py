#!/usr/bin/env python3
"""v74 · 카드 메타 문구가 한 줄에 들어가는 폭(px) 실측 — 320·390 컨테이너 기준."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright

URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
JS = """() => {
  const metas = [...document.querySelectorAll('#teacherList .t-meta')];
  const regs = [...document.querySelectorAll('#teacherList .t-region > span:first-of-type')];
  const card = document.querySelector('#teacherList .teacher');
  const avail = (el) => Math.round(el.getBoundingClientRect().width);
  const measure = (txt, cls) => {
    const d = document.createElement('span');
    d.className = cls; d.style.whiteSpace = 'nowrap'; d.style.position = 'absolute'; d.style.visibility = 'hidden';
    d.textContent = txt; document.querySelector('#teacherList').appendChild(d);
    const w = Math.round(d.getBoundingClientRect().width); d.remove(); return w;
  };
  return {
    meta: metas.slice(0, 6).map(el => ({t: el.textContent.replace(/\\s+/g,' ').trim(), avail: avail(el), need: measure(el.textContent.replace(/\\s+/g,' ').trim(), 't-meta')})),
    reg: regs.slice(0, 6).map(el => ({t: el.textContent.replace(/\\s+/g,' ').trim(), avail: avail(el), need: measure(el.textContent.replace(/\\s+/g,' ').trim(), 't-meta')})),
    cardW: card ? Math.round(card.getBoundingClientRect().width) : null
  };
}"""
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox","--allow-file-access-from-files","--font-render-hinting=none"])
    for w,h in ((320,568),(390,844),(1280,900)):
        for ts in ("md","lg","xl"):
            ctx = b.new_context(viewport={"width":w,"height":h}, device_scale_factor=1, is_mobile=w<1000, has_touch=w<1000, locale="ko-KR")
            ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','%s');localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % ts)
            page = ctx.new_page(); page.goto(URL)
            page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
            page.wait_for_timeout(150)
            page.eval_on_selector('[data-login="customer"]', "el => el.click()"); page.wait_for_timeout(400)
            page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()"); page.wait_for_timeout(400)
            r = page.evaluate(JS)
            print(w, ts, "card", r["cardW"])
            for it in r["meta"][:4]: print("   meta", it["avail"], "/", it["need"], it["t"])
            for it in r["reg"][:3]: print("   reg ", it["avail"], "/", it["need"], it["t"])
            ctx.close()
    b.close()
