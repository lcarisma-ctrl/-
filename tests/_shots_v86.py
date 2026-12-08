import os, pathlib, sys
_LDLP = "/workspace/.tools/sysroot"
if os.path.isdir(_LDLP + "/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = _LDLP + "/usr/lib/x86_64-linux-gnu:" + _LDLP + "/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright

TAG = sys.argv[1] if len(sys.argv) > 1 else "after"
OUT = pathlib.Path('/workspace/downloads/ttokttok-v86/' + TAG)
OUT.mkdir(parents=True, exist_ok=True)
ROOT = '/workspace/work/ttokttok-v80/index.html'
URL = 'file://' + ROOT + '?auth=demo&intro=0&skipTutorial=1'


def shot(page, name, full=None):
    page.wait_for_timeout(520)
    if full is None:
        full = page.viewport_size['width'] < 768
    page.screenshot(path=str(OUT / name), full_page=full)


def new_ctx(b, w, h):
    return b.new_context(viewport={'width': w, 'height': h}, device_scale_factor=1,
                         locale='ko-KR', timezone_id='Asia/Seoul')


def boot(page):
    page.goto(URL, wait_until='networkidle')
    page.wait_for_function('window.__ttokttokBooted === true')
    page.wait_for_timeout(800)


with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h, tag in [(390, 844, '390'), (1280, 900, '1280')]:
        # 1) 보호자
        ctx = new_ctx(b, w, h)
        page = ctx.new_page()
        errs = []
        page.on('pageerror', lambda e: errs.append(str(e)[:200]))
        boot(page)
        page.evaluate("document.querySelector('[data-login=\"customer\"]').click()")
        page.wait_for_timeout(1100)
        shot(page, f'v86-{tag}-home.png')
        for tab in ['teachers', 'booking', 'journal', 'mypage']:
            page.evaluate(f"document.querySelector('.tabbtn[data-tab=\"{tab}\"]').click()")
            page.wait_for_timeout(700)
            shot(page, f'v86-{tag}-{tab}.png')
        page.evaluate("document.querySelector('.tabbtn[data-tab=\"teachers\"]').click()")
        page.wait_for_timeout(600)
        page.evaluate("(function(){var c=document.querySelector('#teacherList .teacher .t-open'); if(c) c.click();})()")
        page.wait_for_timeout(700)
        shot(page, f'v86-{tag}-teacher-sheet.png', full=False)
        page.keyboard.press('Escape')
        page.wait_for_timeout(300)
        page.evaluate("document.querySelector('#rolePill').click()")
        page.wait_for_timeout(500)
        page.evaluate("document.querySelector('[data-role-switch=\"admin\"]').click()")
        page.wait_for_timeout(1200)
        shot(page, f'v86-{tag}-admin.png')
        # 관리자 → 지역 현황 구역
        page.evaluate("(function(){var s=document.querySelector('#adminRegion85'); if(s) s.scrollIntoView({block:'start'});})()")
        page.wait_for_timeout(500)
        shot(page, f'v86-{tag}-admin-region.png', full=False)
        print(tag, 'errors', errs[:3])
        ctx.close()

        # 2) 둘러보기(비회원)
        ctx = new_ctx(b, w, h)
        page = ctx.new_page()
        boot(page)
        page.evaluate("document.querySelector('[data-login=\"demo\"]').click()")
        page.wait_for_timeout(900)
        shot(page, f'v86-{tag}-guest-home.png')
        page.evaluate("document.querySelector('#guestHome [data-book=\"p1\"]').click()")
        page.wait_for_timeout(800)
        shot(page, f'v86-{tag}-guest-book1.png')
        page.select_option('#bookProvince', '서울'); page.wait_for_timeout(200)
        page.select_option('#bookDistrict', '강남구')
        page.fill('#bookAddress', '대치동 123-4, 101동 1203호')
        page.click('#bookSyms .pick'); page.click('[data-next="1"]'); page.wait_for_timeout(400)
        page.click('#bookDates [data-date]:not([disabled])'); page.wait_for_timeout(200)
        page.click('#bookSlots [data-time]:not([disabled])'); page.wait_for_timeout(300)
        page.click('[data-next="2"]'); page.wait_for_timeout(500)
        shot(page, f'v86-{tag}-guest-book3.png')
        page.click('[data-next="3"]'); page.wait_for_timeout(900)
        shot(page, f'v86-{tag}-guest-book4.png')
        ctx.close()

        # 3) 선생님
        ctx = new_ctx(b, w, h)
        page = ctx.new_page()
        boot(page)
        page.evaluate("document.querySelector('[data-login=\"customer\"]').click()")
        page.wait_for_timeout(900)
        page.evaluate("document.querySelector('#rolePill').click()")
        page.wait_for_timeout(400)
        page.evaluate("document.querySelector('[data-role-switch=\"therapist\"]').click()")
        page.wait_for_timeout(1200)
        for tab in ['tp-home', 'tp-schedule', 'tp-journal', 'tp-mypage']:
            page.evaluate(f"document.querySelector('.tabbtn[data-tab=\"{tab}\"]').click()")
            page.wait_for_timeout(600)
            shot(page, f'v86-{tag}-{tab}.png')
        ctx.close()
    b.close()
print('done', OUT)
