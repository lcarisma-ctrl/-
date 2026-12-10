import os,json
os.environ["LD_LIBRARY_PATH"]="/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright
URL="https://lcarisma-ctrl.github.io/-/?v=92&auth=demo&intro=0&skipTutorial=1"
OUT="/workspace/downloads/ttokttok-v92/"
errs=[]
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-sandbox"])
    pg=b.new_page(viewport={"width":390,"height":844},device_scale_factor=2,is_mobile=True,has_touch=True,locale="ko-KR")
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL,wait_until="load"); pg.wait_for_function("window.__ttokttokBooted === true",timeout=30000); pg.wait_for_timeout(800)
    print("meta:", pg.evaluate("()=>document.querySelector('meta[name=app-version]').content"))
    print("gate:", pg.inner_text("#gateRegionText"), "/", pg.inner_text("#gateTrust92"))
    pg.eval_on_selector('[data-login="customer"]',"e=>e.click()"); pg.wait_for_timeout(700)
    pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]',"e=>e.click()"); pg.wait_for_timeout(400)
    pg.eval_on_selector('#mpBookLink',"e=>e.click()"); pg.wait_for_timeout(400)
    pg.eval_on_selector('#bookingList [data-manage]',"e=>e.click()"); pg.wait_for_timeout(500)
    print("stages:", pg.evaluate("()=>[...document.querySelectorAll('#manageSheetBody .rst92 li')].map(li=>li.querySelector('.rst92-b b').textContent.trim()+(li.getAttribute('aria-current')?':NOW':'')).join(' > ')"))
    print("mini:", pg.inner_text("#bookingList .rst92-mini") if pg.query_selector("#bookingList .rst92-mini") else None)
    pg.screenshot(path=OUT+"92-live-390-manage-stages.png")
    pg.eval_on_selector('#manageSheet [data-manage-close]',"e=>e.click()"); pg.wait_for_timeout(300)
    pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="home"]',"e=>e.click()"); pg.wait_for_timeout(400)
    pg.screenshot(path=OUT+"92-live-390-home.png")
    print("errors:", errs[:3])
    b.close()
