import os, json
import pathlib
_LDLP = "/workspace/.aptwork/rootfs"
if os.path.isdir(_LDLP + "/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = _LDLP + "/usr/lib/x86_64-linux-gnu:" + _LDLP + "/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright

OUT = pathlib.Path('/workspace/downloads/ttokttok-v84')
OUT.mkdir(parents=True, exist_ok=True)
URL = 'https://lcarisma-ctrl.github.io/-/?v=84&auth=demo&intro=0&skipTutorial=1'

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul')
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)[:160]))
    page.goto(URL, wait_until='networkidle')
    page.wait_for_timeout(1500)
    page.evaluate("document.querySelector('[data-login=\\\"customer\\\"]').click()")
    page.wait_for_timeout(1800)
    page.screenshot(path=str(OUT / 'v84-live-390-home.png'))

    el = page.query_selector('.h84-cmp')
    if el:
        el.scroll_into_view_if_needed()
        page.wait_for_timeout(500)
        page.screenshot(path=str(OUT / 'v84-live-390-compare.png'))

    # 선생님 모드 — 정기 스케줄 등록
    page.evaluate("document.querySelector('#rolePill').click()")
    page.wait_for_timeout(500)
    page.evaluate("document.querySelector('#roleSheet [data-role-switch=\\\"therapist\\\"]').click()")
    page.wait_for_timeout(900)
    page.evaluate("document.querySelector('.tabbtn[data-tab=\\\"tp-mypage\\\"]').click()")
    page.wait_for_timeout(900)
    page.query_selector('#tpRegularCard [data-sch-day]').scroll_into_view_if_needed()
    page.wait_for_timeout(400)
    page.screenshot(path=str(OUT / 'v84-live-390-schedule-form.png'))
    page.click('#tpRegularCard [data-sch-day="화"]')
    page.wait_for_timeout(150)
    page.click('#tpRegularCard [data-sch-add-block]')
    page.wait_for_timeout(150)
    st = page.query_selector_all('#tpRegularCard [data-sch-part="start"]')
    en = page.query_selector_all('#tpRegularCard [data-sch-part="end"]')
    st[0].fill('09:00'); en[0].fill('12:00')
    st[1].fill('13:00'); en[1].fill('15:00')
    page.fill('#schMaxDay', '4')
    page.click('#tpRegularCard [data-sch-save]')
    page.wait_for_timeout(900)
    page.query_selector('#tpRegularCard').scroll_into_view_if_needed()
    page.wait_for_timeout(400)
    page.screenshot(path=str(OUT / 'v84-live-390-schedule-saved.png'))

    # 보호자 예약 — 정기 스케줄 반영
    page.evaluate("document.querySelector('#rolePill').click()")
    page.wait_for_timeout(400)
    page.evaluate("document.querySelector('#roleSheet [data-role-switch=\\\"customer\\\"]').click()")
    page.wait_for_timeout(800)
    page.evaluate("document.querySelector('.tabbtn[data-tab=\\\"booking\\\"]').click()")
    page.wait_for_timeout(900)
    print('STEP province', flush=True)
    page.select_option('#bookProvince', '경기')
    page.wait_for_function("!document.querySelector('#bookDistrict').disabled", timeout=8000)
    page.wait_for_timeout(300)
    print('STEP district', flush=True)
    page.select_option('#bookDistrict', '고양시 일산동구')
    print('ok district', flush=True)
    page.fill('#bookAddress', '일산동구 백석동 1234')
    print('STEP addr/syms', flush=True)
    page.click('#bookSyms [data-val="허리·디스크"]')
    print('ok syms', flush=True)
    page.wait_for_timeout(200)
    print('STEP teacher', flush=True)
    page.select_option('#bookTeacher', 'park')
    await_wait = page.wait_for_timeout(400)
    print('STEP next', flush=True)
    page.click('[data-next="1"]')
    print('ok next', flush=True)
    page.wait_for_timeout(700)

    iso = page.evaluate("""() => {
      const chips = Array.from(document.querySelectorAll('#bookDates [data-date]'));
      const wd = (s) => { const p = s.split('-'); return new Date(+p[0], +p[1]-1, +p[2]).getDay(); };
      const hit = chips.find(c => wd(c.getAttribute('data-date')) === 3);
      return hit ? hit.getAttribute('data-date') : null;
    }""")
    print('wed', iso)
    if iso:
        page.click('#bookDates [data-date="%s"]' % iso)
        page.wait_for_timeout(600)
        page.screenshot(path=str(OUT / 'v84-live-390-booking-schedule.png'))
        print('slots', page.evaluate("Array.from(document.querySelectorAll('#bookSlots .slot')).map(b=>b.textContent.trim()+(b.disabled?'*':''))"))
    print('errors', errs[:3])
    b.close()
print('done')
