#!/usr/bin/env python3
"""v121 검증 — 하단 바 결제 CTA(3단계)·필수 항목 안내 상자·접수 완료 뒤 바 숨김·푸터 버전 표기."""
import os
import json
import threading
import functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "tmp")
PORT = 8796

FOOT = """() => { const b=(el)=>{if(!el)return null;const r=el.getBoundingClientRect();return {w:Math.round(r.width),h:Math.round(r.height),l:Math.round(r.left),t:Math.round(r.top),visible:!!(r.width&&r.height)};};
 return {footHidden:document.getElementById('bookFoot103').hidden, back:b(document.getElementById('bookBackFoot103')),
   next:b(document.getElementById('bookNextFoot103')), pay:b(document.getElementById('bookPayFoot103')),
   payTxt:(document.getElementById('bookPayFoot103')||{}).textContent, payBtnTxt:(document.getElementById('payBtn')||{}).textContent,
   step:(document.getElementById('bookStepCount')||{}).textContent}; }"""


def serve():
    h = functools.partial(SimpleHTTPRequestHandler, directory=ROOT)
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def step1(pg):
    pg.select_option("#bookProvince", "서울")
    pg.wait_for_timeout(140)
    pg.select_option("#bookDistrict", "강남구")
    pg.evaluate("""() => { const i=document.querySelector('#bookAddress'); i.value='대치동 123-4, 101동 1203호';
      i.dispatchEvent(new Event('input',{bubbles:true})); i.dispatchEvent(new Event('change',{bubbles:true})); }""")
    pg.eval_on_selector('#bookSyms [data-val="뇌졸중·신경계 재활"]', "el => el.click()")
    pg.eval_on_selector("#bookDates .date-chip", "el => el.click()")
    pg.wait_for_timeout(220)
    pg.evaluate("() => { const b=[...document.querySelectorAll('#bookSlots .slot')].find(x=>!x.disabled); if(b)b.click(); }")
    pg.wait_for_timeout(180)
    pg.eval_on_selector('[data-next="1"]', "el => el.click()")
    pg.wait_for_timeout(650)
    pg.evaluate("() => { const b=document.getElementById('bookNextFoot103'); if(b)b.click(); }")
    pg.wait_for_timeout(850)


if __name__ == "__main__":
    srv = serve()
    try:
        with sync_playwright() as p:
            br = p.chromium.launch(args=["--no-sandbox"])
            ctx = br.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="ko-KR")
            ctx.add_init_script("try{localStorage.setItem('ttokttok_tutorial_v1','1');}catch(e){}")
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto("http://127.0.0.1:%d/index.html?auth=demo&intro=0&skipTutorial=1&test=1" % PORT)
            pg.wait_for_function("window.__ttokttokBooted === true", timeout=25000)
            pg.wait_for_timeout(300)
            pg.eval_on_selector('[data-login="customer"]', "el => el.click()")
            pg.wait_for_timeout(1600)
            print("A 푸터 버전:", pg.evaluate("() => (document.getElementById('mpVer121')||{}).textContent"))
            pg.evaluate("() => { try { window.__ttokttokBook101.open(); } catch(e){} }")
            pg.wait_for_timeout(600)
            print("B 1단계 바:", json.dumps(pg.evaluate(FOOT), ensure_ascii=False))
            step1(pg)
            print("C 3단계 바:", json.dumps(pg.evaluate(FOOT), ensure_ascii=False))
            pg.eval_on_selector('#passList [data-pass="p1"]', "el => el.click()")
            pg.wait_for_timeout(700)
            print("D 1회권 선택 뒤:", json.dumps(pg.evaluate(FOOT), ensure_ascii=False))
            pg.evaluate("() => document.getElementById('bookPayFoot103').click()")
            pg.wait_for_timeout(800)
            print("E 필수 안내:", pg.evaluate("() => { const a=document.querySelector('#wstep-3 .form-alert'); return a? {on:a.classList.contains('is-on'), txt:a.innerText.replace(/\\s+/g,' ').slice(0,90), top:Math.round(a.getBoundingClientRect().top)}:null; }"))
            print("F 오류 칸:", pg.evaluate("() => [...document.querySelectorAll('.field.is-error')].map(f=>f.id)"))
            pg.fill("#bookName", "김순자")
            pg.fill("#bookPhone", "01012345678")
            pg.evaluate("() => { const c=document.getElementById('bookAgree'); if(c && !c.checked) c.click(); }")
            pg.evaluate("() => { const b=document.getElementById('bookConsentOpen'); if(b)b.click(); }")
            pg.wait_for_timeout(700)
            pg.evaluate("() => { const a=document.getElementById('consentAgree'); if(a)a.click(); }")
            pg.wait_for_timeout(700)
            pg.evaluate("() => { const r=[...document.querySelectorAll('#payMethods [data-pay]')].find(x=>x.offsetParent); if(r) r.click(); }")
            pg.wait_for_timeout(400)
            print("G 결제 직전:", json.dumps(pg.evaluate(FOOT), ensure_ascii=False))
            pg.evaluate("() => document.getElementById('bookPayFoot103').click()")
            pg.wait_for_timeout(2000)
            print("H 접수 뒤:", json.dumps(pg.evaluate(FOOT), ensure_ascii=False))
            print("I 완료 화면:", pg.evaluate("() => !document.getElementById('bookingDone').hidden"))
            pg.screenshot(path=os.path.join(OUT, "v121_done_foot.png"))
            print("errs", errs[:3])
            br.close()
    finally:
        srv.shutdown()
