import os, sys
LIB = "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
if os.path.isdir("/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = LIB + (":" + os.environ["LD_LIBRARY_PATH"] if os.environ.get("LD_LIBRARY_PATH") else "")
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = "file://" + os.path.join(ROOT, "index.html")
OUT = os.environ.get("OUT", "/workspace/downloads/ttokttok-v103/_before")
os.makedirs(OUT, exist_ok=True)
W = int(os.environ.get("W", "390")); H = int(os.environ.get("H", "844"))
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox","--allow-file-access-from-files"])
    ctx = b.new_context(viewport={"width":W,"height":H}, device_scale_factor=2, is_mobile=W<600, has_touch=W<600, locale="ko-KR")
    pg = ctx.new_page(); errs=[]
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL)
    pg.wait_for_function("window.__ttokttokBooted === true", timeout=20000)
    pg.wait_for_timeout(400)
    pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
    pg.wait_for_timeout(900)
    pg.screenshot(path=OUT+"/home.png")
    print("home ok")
    pg.evaluate("() => document.querySelector('.tabbar[data-mode=customer] .tabbtn[data-tab=teachers]').click()")
    pg.wait_for_timeout(800); pg.screenshot(path=OUT+"/teachers.png")
    pg.evaluate("() => { const t=document.querySelector('.tabbar[data-mode=customer] .tabbtn[data-tab=booking]'); t.click(); }")
    pg.wait_for_timeout(700); pg.screenshot(path=OUT+"/booking.png")
    pg.evaluate("() => document.querySelector('#bookNew101, #bookCta101').click()")
    pg.wait_for_timeout(800); pg.screenshot(path=OUT+"/book1.png")
    pg.evaluate("() => document.querySelector('.tabbar[data-mode=customer] .tabbtn[data-tab=chat]').click()")
    pg.wait_for_timeout(600); pg.screenshot(path=OUT+"/chat.png")
    pg.evaluate("() => document.querySelector('.tabbar[data-mode=customer] .tabbtn[data-tab=mypage]').click()")
    pg.wait_for_timeout(600); pg.screenshot(path=OUT+"/mypage.png")
    print("errors", errs[:3]); b.close()
