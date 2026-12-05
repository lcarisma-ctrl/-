import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("LD_LIBRARY_PATH","/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright
URL = "file://" + os.path.join(ROOT, "index.html") + "?auth=demo&intro=0&skipTutorial=1"
JS = """() => {
  const c = document.querySelector('#teacherList .teacher');
  const t = c.querySelector('.t-tags');
  const r = c.querySelector('.rating');
  const cr = c.getBoundingClientRect(), tr = t.getBoundingClientRect(), rr = r.getBoundingClientRect();
  return {card:[Math.round(cr.left),Math.round(cr.right),Math.round(cr.width)], tags:[Math.round(tr.left),Math.round(tr.right),Math.round(tr.width)], tagsScroll:[t.scrollWidth], tagN: t.children.length,
    rating:[Math.round(rr.left),Math.round(rr.right),Math.round(rr.width)],
    tagsStyle: [getComputedStyle(t).flexWrap, getComputedStyle(t).overflow, getComputedStyle(t).whiteSpace],
        over: Math.round(t.getBoundingClientRect().right - cr.right)};
}"""
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox","--allow-file-access-from-files","--font-render-hinting=none"])
    for w,h,ts in ((320,568,"md"),(320,568,"xl"),(390,844,"xl"),(1280,900,"md")):
        ctx = b.new_context(viewport={"width":w,"height":h}, is_mobile=w<1000, has_touch=w<1000, locale="ko-KR")
        ctx.add_init_script("try{localStorage.setItem('ttokttok_textsize_v1','%s');localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}" % ts)
        page = ctx.new_page(); page.goto(URL)
        page.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
        page.eval_on_selector('[data-login="customer"]', "el => el.click()"); page.wait_for_timeout(400)
        page.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]', "el => el.click()"); page.wait_for_timeout(500)
        print(w, ts, page.evaluate(JS))
        ctx.close()
    b.close()
