import os
import pathlib
import mimetypes

_LDLP = "/workspace/.aptwork/rootfs"
if os.path.isdir(_LDLP + "/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = _LDLP + "/usr/lib/x86_64-linux-gnu:" + _LDLP + "/lib/x86_64-linux-gnu"

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path('/workspace/work/ttokttok-v80')
OUT = pathlib.Path('/workspace/downloads/ttokttok-v84')
OUT.mkdir(parents=True, exist_ok=True)
ORIGIN = 'https://ttokttok.test'
HTML = (ROOT / 'index.html').read_text(encoding='utf-8')


def serve(route):
    url = route.request.url
    rel = url.split('ttokttok.test/', 1)[1].split('?')[0].split('#')[0]
    if rel in ('', 'index.html'):
        return route.fulfill(status=200, content_type='text/html; charset=utf-8', body=HTML)
    f = ROOT / rel
    if f.is_file():
        ctype = mimetypes.guess_type(str(f))[0] or 'application/octet-stream'
        return route.fulfill(status=200, content_type=ctype, body=f.read_bytes())
    return route.fulfill(status=404, body='not found')


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul')
    page = ctx.new_page()
    page.route(ORIGIN + '/**', serve)
    base = ORIGIN + '/?auth=demo&intro=0&skipTutorial=1'
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)[:200]))
    page.goto(base, wait_until='load')
    page.wait_for_timeout(1400)
    page.evaluate("document.querySelector('[data-login=\"customer\"]') && document.querySelector('[data-login=\"customer\"]').click()")
    page.wait_for_timeout(1600)
    page.screenshot(path=str(OUT / 'v84-390-home.png'))

    el = page.query_selector('.h84-cmp')
    if el:
        el.scroll_into_view_if_needed()
        page.wait_for_timeout(400)
        page.screenshot(path=str(OUT / 'v84-390-compare.png'))

    page.evaluate("document.querySelector('.tabbtn[data-tab=\"teachers\"]').click()")
    page.wait_for_timeout(800)
    page.screenshot(path=str(OUT / 'v84-390-teachers.png'))

    page.evaluate("document.querySelector('.tabbtn[data-tab=\"home\"]').click()")
    page.wait_for_timeout(600)
    page.evaluate("document.querySelector('#homeFirstVisitGuide') ? document.querySelector('#homeFirstVisitGuide').click() : document.querySelector('#homeGuideBtn').click()")
    page.wait_for_timeout(700)
    page.evaluate("document.querySelector('#guideSheet .sheet-scroll').scrollTop = 640")
    page.wait_for_timeout(300)
    page.screenshot(path=str(OUT / 'v84-390-guide-compare.png'))
    page.keyboard.press('Escape')
    page.wait_for_timeout(400)

    # 선생님 모드 — 정기 스케줄
    page.evaluate("document.querySelector('#rolePill').click()")
    page.wait_for_timeout(400)
    page.evaluate("document.querySelector('#roleSheet [data-role-switch=\"therapist\"]').click()")
    page.wait_for_timeout(800)
    page.evaluate("document.querySelector('.tabbtn[data-tab=\"tp-mypage\"]').click()")
    page.wait_for_timeout(900)
    card = page.query_selector('#tpRegularCard')
    card.scroll_into_view_if_needed()
    page.wait_for_timeout(400)
    page.screenshot(path=str(OUT / 'v84-390-schedule-form.png'))

    page.click('#tpRegularCard [data-sch-day="화"]')
    page.wait_for_timeout(200)
    page.click('#tpRegularCard [data-sch-add-block]')
    page.wait_for_timeout(200)
    starts = page.query_selector_all('#tpRegularCard [data-sch-part="start"]')
    ends = page.query_selector_all('#tpRegularCard [data-sch-part="end"]')
    starts[0].fill('09:00'); ends[0].fill('12:00')
    starts[1].fill('13:00'); ends[1].fill('15:00')
    page.fill('#schMaxDay', '4')
    page.fill('#schExcDate', '2026-12-25')
    page.click('#tpRegularCard [data-sch-exc-add]')
    page.wait_for_timeout(250)
    page.screenshot(path=str(OUT / 'v84-390-schedule-draft.png'))
    page.click('#tpRegularCard [data-sch-save]')
    page.wait_for_timeout(900)
    page.query_selector('#tpRegularCard').scroll_into_view_if_needed()
    page.wait_for_timeout(300)
    page.screenshot(path=str(OUT / 'v84-390-schedule-saved.png'))

    # 보호자 예약 화면 — 정기 스케줄 반영
    page.evaluate("document.querySelector('#rolePill').click()")
    page.wait_for_timeout(300)
    page.evaluate("document.querySelector('#roleSheet [data-role-switch=\"customer\"]').click()")
    page.wait_for_timeout(700)
    page.click('[data-book="eval"]')
    page.wait_for_timeout(900)
    page.select_option('#bookProvince', '경기')
    page.wait_for_timeout(250)
    page.select_option('#bookDistrict', '고양시 일산동구')
    page.fill('#bookAddress', '일산동구 백석동 1234')
    page.click('#bookSyms [data-val="허리·디스크"]')
    page.select_option('#bookTeacher', 'park')
    page.wait_for_timeout(400)
    page.click('#bookDates .date-chip')
    page.wait_for_timeout(500)
    page.screenshot(path=str(OUT / 'v84-390-booking-schedule.png'))
    print('slots', page.evaluate("Array.from(document.querySelectorAll('#bookSlots .slot')).map(b=>b.textContent.trim()+(b.disabled?'*':''))"))
    print('hint', page.eval_on_selector('#slotHint', 'e=>e.textContent'))
    print('errors', errors[:3])
    b.close()
print('done')
