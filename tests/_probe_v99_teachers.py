import os, json
ROOT = "/workspace/work/ttokttok-v80"
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB
from playwright.sync_api import sync_playwright

URL = "file://" + ROOT + "/index.html?auth=demo&intro=0&skipTutorial=1"

with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--allow-file-access-from-files"])
    ctx = b.new_context(viewport={"width":390,"height":844}, is_mobile=True, has_touch=True, locale="ko-KR")
    page = ctx.new_page()
    page.goto(URL); page.wait_for_function("window.__ttokttokBooted === true")
    page.click("#gateSignupLink"); page.wait_for_timeout(400); page.click('[data-login="customer"]')
    page.wait_for_timeout(900)
    page.click('.h99-pair [data-go="teachers"]'); page.wait_for_timeout(900)
    print(json.dumps(page.evaluate("""() => {
      const g = (s) => { const el = document.querySelector(s); if (!el) return null; const c = getComputedStyle(el); const b = el.getBoundingClientRect();
        return {fs:c.fontSize, fw:c.fontWeight, h:Math.round(b.height), top:Math.round(b.top), w:Math.round(b.width), ov:c.overflow}; };
      const foot = document.querySelector('#teacherList .teacher .t94-foot');
      const kids = foot ? [...foot.children].map(el=>({cls:(el.className||'').toString().slice(0,24), w:Math.round(el.getBoundingClientRect().width), x:Math.round(el.getBoundingClientRect().left), txt:(el.textContent||'').slice(0,24)})) : [];
      return {h1:g('#screen-teachers .page-head h1'), top:g('#screen-teachers .page-head'), search:g('#teacherSideCol .s94-search'),
        tool:g('#screen-teachers .t94-tool'), syms:g('#screen-teachers .t94-syms'), tool2:g('#screen-teachers .t94-tool2'),
        firstCard:g('#teacherList .teacher'), cardTop: Math.round(document.querySelector('#teacherList .teacher').getBoundingClientRect().top),
        foot:g('#teacherList .teacher .t94-foot'), kids, price:g('.t94-price'), book:g('.t97-book'),
        listScroll: document.querySelector('#screen-teachers').scrollHeight};
    }"""), ensure_ascii=False, indent=1))
    ctx.close(); b.close()
