import os, pathlib
os.environ['LD_LIBRARY_PATH'] = '/workspace/.tools/sysroot/usr/lib/x86_64-linux-gnu:/workspace/.tools/sysroot/lib/x86_64-linux-gnu'
from playwright.sync_api import sync_playwright

OUT = pathlib.Path('/workspace/downloads/ttokttok-v86/live')
OUT.mkdir(parents=True, exist_ok=True)
URL = 'https://lcarisma-ctrl.github.io/-/?v=86&auth=demo&intro=0&skipTutorial=1'

with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox'])
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul')
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)[:200]))
    page.goto(URL, wait_until='load')
    page.wait_for_function('window.__ttokttokBooted === true')
    page.wait_for_timeout(1200)
    page.evaluate("document.querySelector('[data-login=\"demo\"]').click()")
    page.wait_for_timeout(800)
    page.screenshot(path=str(OUT / 'live-390-guest-home.png'))
    page.evaluate("document.querySelector('#guestHome [data-book=\"p1\"]').click()")
    page.wait_for_timeout(900)
    page.screenshot(path=str(OUT / 'live-390-guest-book1.png'))
    page.select_option('#bookProvince', '서울'); page.wait_for_timeout(200)
    page.select_option('#bookDistrict', '강남구')
    page.fill('#bookAddress', '대치동 123-4, 101동 1203호')
    page.click('#bookSyms .pick'); page.click('[data-next="1"]'); page.wait_for_timeout(500)
    page.click('#bookDates [data-date]:not([disabled])'); page.wait_for_timeout(250)
    page.click('#bookSlots [data-time]:not([disabled])'); page.wait_for_timeout(350)
    page.click('[data-next="2"]'); page.wait_for_timeout(600)
    page.screenshot(path=str(OUT / 'live-390-guest-book3.png'))
    page.click('[data-next="3"]'); page.wait_for_timeout(5000)
    print('toss', page.evaluate('window.__ttokttokBook86.state()'))
    print('card hidden', page.evaluate("document.querySelector('#tossPayCard').hidden"))
    page.evaluate("document.querySelector('#tossPayCard').scrollIntoView({block:'start'})")
    page.wait_for_timeout(700)
    page.screenshot(path=str(OUT / 'live-390-toss-widget.png'))
    # 토스페이 선택 + 약관 동의
    for fr in page.frames:
        if 'payment-methods' in (fr.url or ''):
            try: fr.click('text=토스페이', timeout=4000)
            except Exception as e: print('method click', str(e)[:80])
    page.wait_for_timeout(1200)
    for fr in page.frames:
        if 'agreement' in (fr.url or ''):
            for bx in fr.query_selector_all('input[type=checkbox]'):
                try: bx.check(force=True)
                except Exception as e: print('chk', str(e)[:60])
    page.fill('#bookName', '김순자'); page.fill('#bookPhone', '010-9218-8577')
    page.check('#bookAgree')
    page.evaluate("document.querySelector('#payBtn').scrollIntoView({block:'center'})")
    page.wait_for_timeout(400)
    page.click('#payBtn')
    page.wait_for_timeout(6000)
    print('after pay iframes', page.evaluate("Array.from(document.querySelectorAll('iframe')).map(f=>(f.src||'').slice(0,80))"))
    print('pages', [pg.url[:80] for pg in ctx.pages])
    page.screenshot(path=str(OUT / 'live-390-toss-window.png'))
    print('errors', errs[:5])

    # PC 위젯
    ctx2 = b.new_context(viewport={'width': 1280, 'height': 900}, locale='ko-KR', timezone_id='Asia/Seoul')
    page2 = ctx2.new_page()
    page2.goto(URL, wait_until='load')
    page2.wait_for_function('window.__ttokttokBooted === true'); page2.wait_for_timeout(900)
    page2.evaluate("document.querySelector('[data-login=\"customer\"]').click()"); page2.wait_for_timeout(1200)
    page2.screenshot(path=str(OUT / 'live-1280-home.png'))
    page2.evaluate("document.querySelector('.tabbtn[data-tab=\"booking\"]').click()"); page2.wait_for_timeout(700)
    page2.screenshot(path=str(OUT / 'live-1280-booking.png'))
    page2.evaluate("document.querySelector('.tabbtn[data-tab=\"journal\"]').click()"); page2.wait_for_timeout(800)
    page2.screenshot(path=str(OUT / 'live-1280-journal.png'))
    b.close()
print('done')
