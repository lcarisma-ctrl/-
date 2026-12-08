import os, pathlib, sys
_LDLP = "/workspace/.tools/sysroot"
if os.path.isdir(_LDLP + "/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = _LDLP + "/usr/lib/x86_64-linux-gnu:" + _LDLP + "/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright

OUT = pathlib.Path('/workspace/downloads/ttokttok-v85')
OUT.mkdir(parents=True, exist_ok=True)
ROOT = '/workspace/work/ttokttok-v80/index.html'
URL = 'file://' + ROOT + '?auth=demo&intro=0&skipTutorial=1'

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul')
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)[:200]))
    page.goto(URL, wait_until='networkidle')
    page.wait_for_timeout(1600)
    page.evaluate("document.querySelector('[data-login=\"customer\"]').click()")
    page.wait_for_timeout(1800)
    page.screenshot(path=str(OUT / 'v85-390-home.png'))

    # 비교표 + 우리동네 (홈 아래 리듬)
    el = page.query_selector('.h84-cmp')
    if el:
        el.scroll_into_view_if_needed(); page.wait_for_timeout(500)
        page.screenshot(path=str(OUT / 'v85-390-compare.png'))
    el = page.query_selector('.h82-near')
    if el:
        el.scroll_into_view_if_needed(); page.wait_for_timeout(400)
        page.screenshot(path=str(OUT / 'v85-390-near.png'))

    # 찾기 — 필터 기본 접기
    page.evaluate("document.querySelector('.tabbtn[data-tab=\"teachers\"]').click()")
    page.wait_for_timeout(1200)
    page.screenshot(path=str(OUT / 'v85-390-teachers-closed.png'))
    page.evaluate("document.querySelector('#teacherFilterToggle').click()")
    page.wait_for_timeout(400)
    page.screenshot(path=str(OUT / 'v85-390-teachers-open.png'))
    page.evaluate("document.querySelector('#regionFilters [data-reg=\"수도권\"]').click()")
    page.wait_for_timeout(600)
    page.evaluate("document.querySelector('#homeSearch') && document.querySelector('#homeSearch').blur()")
    page.evaluate("document.querySelector('#teacherFilterToggle').click()")
    page.wait_for_timeout(500)
    page.screenshot(path=str(OUT / 'v85-390-teachers-badge.png'))

    # 예약 3단계 회차권 가격
    page.evaluate("document.querySelector('.tabbtn[data-tab=\"home\"]').click()")
    page.wait_for_timeout(600)
    page.evaluate("document.querySelector('[data-book=\"eval\"]').click()")
    page.wait_for_timeout(900)
    page.evaluate("(function(){var b=document.querySelector('[data-next=\"1\"]'); if(b) b.click();})()")
    page.wait_for_timeout(500)
    page.evaluate("(function(){var d=document.querySelector('#bookDates [data-date]:not([disabled])'); if(d) d.click();})()")
    page.wait_for_timeout(300)
    page.evaluate("(function(){var s=document.querySelector('#bookSlots [data-time]:not([disabled])'); if(s) s.click();})()")
    page.wait_for_timeout(300)
    page.evaluate("(function(){var b=document.querySelector('[data-next=\"2\"]'); if(b) b.click();})()")
    page.wait_for_timeout(900)
    page.screenshot(path=str(OUT / 'v85-390-pass-prices.png'))

    # 지원서 2단계 — 시·도 다중
    page.evaluate("document.querySelector('.tabbtn[data-tab=\"home\"]').click()")
    page.wait_for_timeout(500)
    page.evaluate("document.querySelector('#homePartnerCard').click()")
    page.wait_for_timeout(900)
    page.fill('#pName', '김현수'); page.fill('#pPhone', '01098765432')
    page.evaluate("document.querySelector('[data-pnext=\"1\"]').click()")
    page.wait_for_timeout(600)
    page.evaluate("document.querySelector('#pProvinces [data-pprov=\"부산\"]').click()")
    page.wait_for_timeout(250)
    page.evaluate("document.querySelector('#pProvinces [data-pprov=\"경기\"]').click()")
    page.wait_for_timeout(350)
    page.evaluate("document.querySelector('#pDistricts [data-pdistrict=\"해운대구\"]').click()")
    page.wait_for_timeout(200)
    page.evaluate("document.querySelector('#pDistricts [data-pdistrict=\"파주시\"]').click()")
    page.wait_for_timeout(400)
    page.screenshot(path=str(OUT / 'v85-390-apply-region.png'))
    page.evaluate("document.querySelector('#f-pProvince').scrollIntoView({block:'center'})")
    page.wait_for_timeout(300)

    # 안전 시트 — 낙상·고위험
    page.evaluate("window.scrollTo(0,0)")
    page.evaluate("document.querySelector('.tabbtn[data-tab=\"mypage\"]').click()")
    page.wait_for_timeout(700)
    page.evaluate("document.querySelector('[data-safety-open]').click()")
    page.wait_for_timeout(700)
    page.evaluate("document.querySelector('#safetyFall').scrollIntoView({block:'start'})")
    page.wait_for_timeout(400)
    page.screenshot(path=str(OUT / 'v85-390-safety-fall.png'))
    page.evaluate("document.querySelector('#safetyHighRisk').scrollIntoView({block:'start'})")
    page.wait_for_timeout(400)
    page.screenshot(path=str(OUT / 'v85-390-safety-highrisk.png'))
    page.evaluate("document.querySelector('#safetySheet [data-safety-close]').click()")
    page.wait_for_timeout(400)

    # 관리자 — 지역 현황
    page.evaluate("document.querySelector('#rolePill').click()")
    page.wait_for_timeout(400)
    page.evaluate("document.querySelector('#roleSheet [data-role-switch=\"therapist\"]').click()")
    page.wait_for_timeout(900)
    page.evaluate("document.querySelector('#screen-tp-mypage [data-role-switch=\"admin\"]').click()")
    page.wait_for_timeout(900)
    page.evaluate("(function(){var t=document.querySelector('[data-aseg=\"overview\"]'); if(t) t.click();})()")
    page.wait_for_timeout(700)
    el = page.query_selector('#adminRegion85')
    if el:
        el.scroll_into_view_if_needed(); page.wait_for_timeout(500)
    page.screenshot(path=str(OUT / 'v85-390-admin-region.png'))

    print('errors', errs[:4])
    b.close()
