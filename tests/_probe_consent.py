import os
os.environ["LD_LIBRARY_PATH"]="/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright
URL="file:///workspace/work/ttokttok-v72/index.html?auth=demo&intro=0&skipTutorial=1"
JS="""()=>{const l=document.querySelector('label.consent');if(!l)return null;const s=l.querySelector('span');
return {label:Math.round(l.getBoundingClientRect().height),span:Math.round(s.getBoundingClientRect().height),w:Math.round(l.getBoundingClientRect().width),cls:s.className}}"""
with sync_playwright() as p:
    b=p.chromium.launch(args=["--no-sandbox","--allow-file-access-from-files"])
    for w,h in ((320,568),(390,844),(1280,900)):
        c=b.new_context(viewport={"width":w,"height":h},is_mobile=w<1000,has_touch=w<1000)
        pg=c.new_page();pg.goto(URL);pg.wait_for_function("window.__ttokttokBooted===true");pg.wait_for_timeout(250)
        pg.eval_on_selector('[data-login="customer"]','e=>e.click()');pg.wait_for_timeout(2200)
        pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]','e=>e.click()');pg.wait_for_timeout(700)
        pg.eval_on_selector('#provinceQuick [data-prov="서울"]','e=>e.click()');pg.wait_for_timeout(150)
        pg.select_option('#bookDistrict','강남구');pg.fill('#bookAddress','대치동 123-4')
        pg.eval_on_selector('#bookSyms [data-val="뇌졸중·편마비"]','e=>e.click()')
        pg.eval_on_selector('[data-next="1"]','e=>e.click()');pg.wait_for_timeout(500)
        pg.eval_on_selector('#bookDates .date-chip','e=>e.click()');pg.wait_for_timeout(150)
        pg.eval_on_selector('#bookSlots .slot:not([disabled])','e=>e.click()')
        pg.eval_on_selector('[data-next="2"]','e=>e.click()');pg.wait_for_timeout(600)
        pg.eval_on_selector('#passList [data-pass="p8"]','e=>e.click()');pg.wait_for_timeout(300)
        pg.eval_on_selector('[data-next="3"]','e=>e.click()');pg.wait_for_timeout(650)
        print(w, pg.evaluate(JS)); c.close()
    b.close()
