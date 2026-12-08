import os, pathlib
_LDLP = "/workspace/.tools/sysroot"
if os.path.isdir(_LDLP + "/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = _LDLP + "/usr/lib/x86_64-linux-gnu:" + _LDLP + "/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright

OUT = pathlib.Path('/workspace/downloads/ttokttok-v85')
OUT.mkdir(parents=True, exist_ok=True)
URL = 'https://lcarisma-ctrl.github.io/-/?v=85&auth=demo&intro=0&skipTutorial=1'

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul')
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)[:200]))
    page.goto(URL, wait_until='networkidle')
    page.wait_for_timeout(1800)
    page.evaluate("document.querySelector('[data-login=\"customer\"]').click()")
    page.wait_for_timeout(2000)
    page.screenshot(path=str(OUT / 'v85-live-390-home.png'))
    print('meta', page.evaluate("document.querySelector('meta[name=\"app-version\"]').content"))
    # 홈 아래 비교표
    el = page.query_selector('.h84-cmp')
    if el:
        el.scroll_into_view_if_needed(); page.wait_for_timeout(600)
        page.screenshot(path=str(OUT / 'v85-live-390-compare.png'))
    # 찾기 필터 접기
    page.evaluate("document.querySelector('.tabbtn[data-tab=\"teachers\"]').click()")
    page.wait_for_timeout(1400)
    page.screenshot(path=str(OUT / 'v85-live-390-teachers.png'))
    # 예약 3단계 가격
    page.evaluate("document.querySelector('.tabbtn[data-tab=\"home\"]').click()")
    page.wait_for_timeout(600)
    page.evaluate("document.querySelector('[data-book=\"eval\"]').click()")
    page.wait_for_timeout(1000)
    page.evaluate("(function(){var b=document.querySelector('#provinceQuick [data-prov=\"서울\"]'); if(b) b.click();})()")
    page.wait_for_timeout(300)
    page.evaluate("(function(){var b=document.querySelector('#bookDistricts [data-district], .district-chips [data-district]'); if(b) b.click();})()")
    page.wait_for_timeout(250)
    page.evaluate("(function(){var b=document.querySelector('#bookSyms [data-val]'); if(b) b.click();})()")
    page.wait_for_timeout(250)
    page.evaluate("(function(){var b=document.querySelector('[data-next=\"1\"]'); if(b) b.click();})()")
    page.wait_for_timeout(800)
    page.evaluate("(function(){var d=document.querySelector('#bookDates [data-date]:not([disabled])'); if(d) d.click();})()")
    page.wait_for_timeout(400)
    page.evaluate("(function(){var s=document.querySelector('#bookSlots [data-time]:not([disabled])'); if(s) s.click();})()")
    page.wait_for_timeout(400)
    page.evaluate("(function(){var b=document.querySelector('[data-next=\"2\"]'); if(b) b.click();})()")
    page.wait_for_timeout(1000)
    page.evaluate("document.querySelector('#wstep-3').scrollIntoView({block:'start'})")
    page.wait_for_timeout(400)
    page.screenshot(path=str(OUT / 'v85-live-390-pass.png'))
    # 안전 가이드
    page.evaluate("document.querySelector('.tabbtn[data-tab=\"mypage\"]').click()")
    page.wait_for_timeout(900)
    page.evaluate("document.querySelector('[data-safety-open]').click()")
    page.wait_for_timeout(800)
    page.evaluate("document.querySelector('#safetyFall').scrollIntoView({block:'start'})")
    page.wait_for_timeout(500)
    page.screenshot(path=str(OUT / 'v85-live-390-safety.png'))
    print('errors', errs[:3])
    b.close()
