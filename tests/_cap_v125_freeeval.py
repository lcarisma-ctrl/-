#!/usr/bin/env python3
"""v125 · 무료 평가 1회 제한 안내 화면 캡처 — 서버가 '이미 사용'이라고 답한 경우(가짜 응답)."""
import os, sys, threading, functools, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT=os.path.join(ROOT,'downloads','v125-shot'); os.makedirs(OUT,exist_ok=True)
PORT=8798; HOST='http://127.0.0.1:%d'%PORT
class H(SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=ThreadingHTTPServer(('127.0.0.1',PORT), functools.partial(H,directory=ROOT))
threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as p:
    b=p.chromium.launch(args=['--no-sandbox','--font-render-hinting=none'])
    for W,Hh,mob,tag in [(390,844,True,'v125_21_freeeval_switch_390'),(1280,900,False,'v125_22_freeeval_switch_1280')]:
        ctx=b.new_context(viewport={'width':W,'height':Hh},device_scale_factor=2,is_mobile=mob,has_touch=mob,locale='ko-KR')
        ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1');window.__ttIntakeForceLive=true;}catch(e){}")
        pg=ctx.new_page()
        def handle(route):
            u=route.request.url
            if '/api/intake/eval-check' in u:
                route.fulfill(status=200,content_type='application/json',body=json.dumps({'ok':True,'used':True,'remaining':False,'limit':1,'usedAt':'2026-12-18T09:00:00+09:00'}))
            else:
                route.fulfill(status=200,content_type='application/json',body=json.dumps({'ok':True,'admin':False,'items':[],'count':0,'freeEvalUsed':True}))
        pg.route('https://49-247-132-133.sslip.io/**', handle)
        pg.goto(HOST+'/index.html?auth=demo&intro=0&skipTutorial=1&fresh=1')
        pg.wait_for_function('window.__ttokttokBooted === true', timeout=25000)
        pg.wait_for_timeout(350)
        pg.eval_on_selector('[data-login="customer"]','el => el.click()'); pg.wait_for_timeout(1500)
        pg.eval_on_selector('#bookCta101','el => el.click()'); pg.wait_for_timeout(350)
        pg.select_option('#bookProvince','서울'); pg.wait_for_timeout(120)
        pg.select_option('#bookDistrict','강남구')
        pg.evaluate("() => { const i=document.querySelector('#bookAddress'); if(i){i.value='대치동 123-4, 101동 1203호'; i.dispatchEvent(new Event('input',{bubbles:true})); i.dispatchEvent(new Event('change',{bubbles:true}));}}")
        pg.eval_on_selector('#bookSyms .pick','el => el.click()'); pg.wait_for_timeout(120)
        pg.eval_on_selector('#bookDates .date-chip','el => el.click()'); pg.wait_for_timeout(200)
        pg.evaluate("() => { const b=[...document.querySelectorAll('#bookSlots .slot')].find(x=>!x.disabled); if(b) b.click(); }"); pg.wait_for_timeout(160)
        pg.eval_on_selector('[data-next="1"]','el => el.click()'); pg.wait_for_timeout(650)
        pg.evaluate("() => { const b=document.getElementById('bookNextFoot103'); if(b) b.click(); }"); pg.wait_for_timeout(750)
        pg.evaluate("() => { const b=document.getElementById('bookPhone'); if(b){ b.value='01012345678'; b.dispatchEvent(new Event('input',{bubbles:true})); b.dispatchEvent(new Event('blur',{bubbles:true})); }}")
        pg.wait_for_timeout(800)
        pg.evaluate("() => { const b=document.getElementById('bookSheetBody101'); if(b) b.scrollTop = 0; }")
        pg.wait_for_timeout(250)
        path=os.path.join(OUT,tag+'.png'); pg.screenshot(path=path)
        print(tag, pg.evaluate("() => ({on:(document.querySelector('#passList .pass.is-on')||{}).getAttribute && document.querySelector('#passList .pass.is-on').getAttribute('data-pass'), banner:!document.getElementById('freeEvalUsedBanner').hidden, total:document.getElementById('totalAmount').textContent})"))
        ctx.close()
    b.close()
srv.shutdown()
