import os, pathlib
os.environ['LD_LIBRARY_PATH'] = '/workspace/.tools/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.tools/sysroot/lib/x86_64-linux-gnu'
from playwright.sync_api import sync_playwright

OUT = pathlib.Path('/workspace/downloads/ttokttok-v86/probe')
URL = 'http://127.0.0.1:8766/index.html?auth=demo&intro=0&skipTutorial=1'

with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul')
    page = ctx.new_page()
    page.on('pageerror', lambda e: print('PAGEERR', str(e)[:150]))
    page.goto(URL, wait_until='load')
    page.wait_for_function('window.__ttokttokBooted === true')
    page.wait_for_timeout(700)
    page.evaluate("document.querySelector('[data-login=\"demo\"]').click()")
    page.wait_for_timeout(600)
    page.evaluate("document.querySelector('#guestHome [data-book=\"p1\"]').click()")
    page.wait_for_timeout(600)
    page.select_option('#bookProvince', '서울'); page.wait_for_timeout(150)
    page.select_option('#bookDistrict', '강남구')
    page.fill('#bookAddress', '대치동 123-4')
    page.click('#bookSyms .pick')
    page.click('[data-next="1"]'); page.wait_for_timeout(350)
    page.click('#bookDates [data-date]:not([disabled])'); page.wait_for_timeout(150)
    page.click('#bookSlots [data-time]:not([disabled])'); page.wait_for_timeout(250)
    page.click('[data-next="2"]'); page.wait_for_timeout(400)
    page.click('[data-next="3"]'); page.wait_for_timeout(4000)

    pm = [f for f in page.frames if 'payment-methods' in (f.url or '')]
    ag = [f for f in page.frames if 'agreement' in (f.url or '')]
    print('frames', len(pm), len(ag))
    if pm:
        fr = pm[0]
        # 토스페이 버튼(간편결제) 시도
        try:
            fr.click('text=토스페이', timeout=4000)
            print('clicked tosspay')
        except Exception as e:
            print('tosspay click fail', str(e)[:100])
        page.wait_for_timeout(1200)
        try:
            print('PM TEXT AFTER:', fr.inner_text('body').replace('\n', ' ')[:300])
        except Exception as e:
            print('read fail', e)
    page.screenshot(path=str(OUT / 'q1-tosspay-method.png'))
    if ag:
        boxes = ag[0].query_selector_all('input[type=checkbox]')
        print('agree boxes', len(boxes))
        for bx in boxes:
            try: bx.check(force=True)
            except Exception as e: print('chk fail', str(e)[:80])
    page.wait_for_timeout(400)
    page.fill('#bookName', '김순자')
    page.fill('#bookPhone', '010-9218-8577')
    page.check('#bookAgree')
    page.evaluate("document.querySelector('#payBtn').scrollIntoView({block:'center'})")
    page.wait_for_timeout(300)
    page.click('#payBtn')
    page.wait_for_timeout(6000)
    print('url after pay', page.url)
    print('state', page.evaluate('window.__ttokttokBook86.state()'))
    print('err', page.evaluate("(document.querySelector('#bookError')||{}).textContent"))
    print('iframes', page.evaluate("Array.from(document.querySelectorAll('iframe')).map(f=>(f.src||'').slice(0,90))"))
    print('pages', [pg.url[:90] for pg in ctx.pages])
    page.screenshot(path=str(OUT / 'q2-after-pay.png'))
    b.close()
