import os, pathlib
os.environ['LD_LIBRARY_PATH'] = '/workspace/.tools/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.tools/sysroot/lib/x86_64-linux-gnu'
from playwright.sync_api import sync_playwright
OUT = pathlib.Path('/workspace/downloads/ttokttok-v86/live')
URL = 'https://lcarisma-ctrl.github.io/-/?v=86&auth=demo&intro=0&skipTutorial=1'
with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul')
    page = ctx.new_page()
    page.goto(URL, wait_until='load')
    page.wait_for_function('window.__ttokttokBooted === true'); page.wait_for_timeout(1000)
    page.evaluate("document.querySelector('[data-login=\"demo\"]').click()"); page.wait_for_timeout(700)
    page.evaluate("document.querySelector('#guestHome [data-book=\"p1\"]').click()"); page.wait_for_timeout(700)
    page.select_option('#bookProvince', '서울'); page.wait_for_timeout(150)
    page.select_option('#bookDistrict', '강남구'); page.fill('#bookAddress', '대치동 123-4')
    page.click('#bookSyms .pick'); page.click('[data-next="1"]'); page.wait_for_timeout(400)
    page.click('#bookDates [data-date]:not([disabled])'); page.wait_for_timeout(200)
    page.click('#bookSlots [data-time]:not([disabled])'); page.wait_for_timeout(250)
    page.click('[data-next="2"]'); page.wait_for_timeout(500)
    page.click('[data-next="3"]'); page.wait_for_timeout(5000)
    for fr in page.frames:
        if 'payment-methods' in (fr.url or ''):
            try: fr.click('text=토스페이', timeout=4000)
            except Exception as e: print('click', str(e)[:60])
    page.wait_for_timeout(900)
    for fr in page.frames:
        if 'agreement' in (fr.url or ''):
            for bx in fr.query_selector_all('input[type=checkbox]'):
                try: bx.check(force=True)
                except Exception: pass
    page.fill('#bookName', '김순자'); page.fill('#bookPhone', '010-9218-8577'); page.check('#bookAgree')
    page.click('#payBtn')
    page.wait_for_timeout(7000)
    print('pages', [pg.url[:100] for pg in ctx.pages])
    for i, pg in enumerate(ctx.pages[1:], 1):
        try:
            pg.wait_for_load_state('load', timeout=8000)
        except Exception: pass
        pg.wait_for_timeout(1500)
        try:
            pg.screenshot(path=str(OUT / ('live-390-tosspay-popup%d.png' % i)))
            print('shot', i, pg.url[:80])
        except Exception as e:
            print('shot fail', str(e)[:80])
    # 결제창 iframe(샌드박스) 안 화면도 캡처
    for fr in page.frames:
        if 'payment-gateway-sandbox' in (fr.url or ''):
            try:
                print('gateway frame text', fr.inner_text('body')[:200].replace('\n', ' '))
            except Exception as e:
                print('gw read fail', str(e)[:60])
    b.close()
