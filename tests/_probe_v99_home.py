import os, sys, json
ROOT = "/workspace/work/ttokttok-v80"
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright

URL = "file://" + ROOT + "/index.html?auth=demo&intro=0&skipTutorial=1"

def css(page):
    return page.evaluate("""() => {
      const g = (s) => { const el = document.querySelector(s); if (!el) return null; const c = getComputedStyle(el); const b = el.getBoundingClientRect();
        return {fs: c.fontSize, fw: c.fontWeight, color: c.color, mb: c.marginBottom, mt: c.marginTop, pad: c.padding, h: Math.round(b.height), top: Math.round(b.top)}; };
      const kids = [...document.querySelectorAll('#screen-home > *')].map(el => ({cls: (el.className||el.id||'').toString().slice(0,30), id: el.id, top: Math.round(el.getBoundingClientRect().top), h: Math.round(el.getBoundingClientRect().height), disp: getComputedStyle(el).display}));
      const home = [...document.getElementById('homeSimple81').children].map(el => ({cls: (el.className||'').toString().slice(0,30), id: el.id, top: Math.round(el.getBoundingClientRect().top), h: Math.round(el.getBoundingClientRect().height), disp: getComputedStyle(el).display}));
      return {region: g('.ah-region'), title: g('#homeSimple81 .h81-cta'), sub: g('#homeSimple81 .h81-sub'),
        q: g('#homeSimple81 .h81-q-t'), qd: g('#homeSimple81 .h81-q-d'), more: g('#homeSimple81 .h81-more'),
        prod: g('#screen-home .h94-productline'), prodspan: g('#screen-home .h94-productline span'),
        railk: g('.hs97-k'), railt: g('.hs97-t'), railcard: g('.hs97-card'),
        body: document.body.className, kids, home};
    }""")

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
    ctx = b.new_context(viewport={"width":390,"height":844}, is_mobile=True, has_touch=True, locale="ko-KR")
    page = ctx.new_page()
    page.goto(URL)
    page.wait_for_function("window.__ttokttokBooted === true")
    page.click("#gateSignupLink"); page.wait_for_timeout(400); page.click('[data-login="customer"]')
    page.wait_for_timeout(1500)
    print(json.dumps(css(page), ensure_ascii=False, indent=1))
    ctx.close(); b.close()
