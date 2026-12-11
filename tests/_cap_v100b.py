import os, json
os.environ.setdefault("LD_LIBRARY_PATH", "/workspace/.aptwork/rootfs/usr/lib/x86_64-linux-gnu:/workspace/.aptwork/rootfs/lib/x86_64-linux-gnu")
from playwright.sync_api import sync_playwright

URL = "file:///workspace/work/ttokttok-v80/index.html?v=100&auth=demo&intro=0&skipTutorial=1"
OUT = "/workspace/downloads/ttokttok-v100/"

errs = []
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"])
    # 인앱 브라우저와 비슷한 짧은 화면(390x667)
    ctx = b.new_context(viewport={"width": 390, "height": 667}, device_scale_factor=2, is_mobile=True, has_touch=True, locale="ko-KR")
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(URL, wait_until="load")
    pg.wait_for_function("window.__ttokttokBooted === true", timeout=30000)
    pg.wait_for_timeout(600)
    pg.eval_on_selector('[data-login="customer"]', "e=>e.click()")
    pg.wait_for_timeout(800)
    # 다른 탭에서 스크롤을 내린 뒤 내 정보 탭으로 — 스크롤이 맨 위로 돌아오는지
    pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="home"]', "e=>e.click()")
    pg.wait_for_timeout(400)
    pg.evaluate("()=>window.scrollTo(0, 400)")
    pg.wait_for_timeout(300)
    pg.eval_on_selector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]', "e=>e.click()")
    pg.wait_for_timeout(600)
    print("scrollY after mypage:", pg.evaluate("()=>window.scrollY"))
    pg.screenshot(path=OUT + "100-06-마이페이지-667.png")
    # 맨 아래로 스크롤해 탭바 아래 틈 확인
    pg.evaluate("()=>window.scrollTo(0, document.body.scrollHeight)")
    pg.wait_for_timeout(400)
    pg.screenshot(path=OUT + "100-07-마이페이지-스크롤끝-667.png")
    # 고객센터 탭
    pg.evaluate("""()=>{const b=document.querySelector('#mypageSeg88 [data-s88="mypage:cs"]'); if(b) b.click();}""")
    pg.wait_for_timeout(500)
    pg.evaluate("()=>window.scrollTo(0,0)")
    pg.wait_for_timeout(300)
    pg.screenshot(path=OUT + "100-08-고객센터-667.png")
    pg.evaluate("()=>window.scrollTo(0, document.body.scrollHeight)")
    pg.wait_for_timeout(400)
    pg.screenshot(path=OUT + "100-09-고객센터-스크롤끝-667.png")
    print("cs scrollH/vh:", pg.evaluate("()=>[document.body.scrollHeight, window.innerHeight]"))
    # 설정 시트 — 모드·파트너 줄
    pg.evaluate("()=>window.scrollTo(0,0)")
    pg.evaluate("""()=>{const b=document.querySelector('#mypageSeg88 [data-s88="mypage:info"]'); if(b) b.click();}""")
    pg.wait_for_timeout(300)
    pg.eval_on_selector('#mpSettings', "e=>e.click()")
    pg.wait_for_timeout(500)
    pg.evaluate("()=>{const s=document.querySelector('#setMode100Title'); if(s) s.scrollIntoView({block:'center'});}")
    pg.wait_for_timeout(300)
    pg.screenshot(path=OUT + "100-10-설정-모드파트너-390.png")
    # 평가·동의 시트
    pg.evaluate("()=>document.querySelector('[data-settings-close]').click()")
    pg.wait_for_timeout(400)
    pg.eval_on_selector('#mpRec100', "e=>e.click()")
    pg.wait_for_timeout(500)
    print("rec sheet open:", pg.evaluate("()=>document.querySelector('#mpRec100Sheet').classList.contains('is-open')"))
    pg.screenshot(path=OUT + "100-11-평가동의-시트-390.png")
    print("errors:", errs[:5])
    b.close()
