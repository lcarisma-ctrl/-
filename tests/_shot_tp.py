import os, sys
os.environ["LD_LIBRARY_PATH"]="/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL="file://"+os.path.join(ROOT,"index.html")
OUT=os.environ.get("OUT","/workspace/downloads/ttokttok-v103/_wip"); os.makedirs(OUT,exist_ok=True)
W=int(os.environ.get("W","390")); H=int(os.environ.get("H","844"))
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-sandbox","--allow-file-access-from-files"])
    ctx=b.new_context(viewport={"width":W,"height":H},device_scale_factor=2,is_mobile=W<600,has_touch=W<600,locale="ko-KR")
    pg=ctx.new_page(); errs=[]
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL); pg.wait_for_function("window.__ttokttokBooted === true",timeout=20000)
    pg.wait_for_timeout(400); pg.eval_on_selector('[data-login="customer"]',"el=>el.click()"); pg.wait_for_timeout(500)
    pg.evaluate("() => { const p=document.querySelector('#rolePill'); if(p) p.click(); }"); pg.wait_for_timeout(400)
    pg.evaluate("() => { const b=document.querySelector('[data-role-switch=therapist]'); if(b) b.click(); }"); pg.wait_for_timeout(800)
    pg.evaluate("() => document.querySelector('.tabbar[data-mode=therapist] .tabbtn[data-tab=tp-journal]').click()"); pg.wait_for_timeout(700)
    pg.screenshot(path=OUT+"/tp_list.png")
    pg.evaluate("() => { const r=document.querySelector('#tpPatRows103 [data-pat]'); if(r) r.click(); }"); pg.wait_for_timeout(600)
    pg.screenshot(path=OUT+"/tp_detail.png")
    pg.evaluate("() => { const a=document.querySelector('[data-patact=repeat]'); if(a) a.click(); }"); pg.wait_for_timeout(700)
    pg.screenshot(path=OUT+"/tp_repeat.png")
    print("errors", errs[:4])
    b.close()
