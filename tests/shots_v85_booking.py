import os, pathlib
_LDLP = "/workspace/.tools/sysroot"
if os.path.isdir(_LDLP + "/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = _LDLP + "/usr/lib/x86_64-linux-gnu:" + _LDLP + "/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright

OUT = pathlib.Path('/workspace/downloads/ttokttok-v85')
URL = 'file:///workspace/work/ttokttok-v80/index.html?auth=demo&intro=0&skipTutorial=1'

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul')
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)[:200]))
    page.goto(URL, wait_until='networkidle')
    page.wait_for_timeout(1500)
    page.evaluate("document.querySelector('[data-login=\"customer\"]').click()")
    page.wait_for_timeout(1500)
    page.evaluate("document.querySelector('[data-book=\"eval\"]').click()")
    page.wait_for_timeout(900)
    page.evaluate("(function(){var b=document.querySelector('#provinceQuick [data-prov=\"서울\"]'); if(b) b.click();})()")
    page.wait_for_timeout(300)
    page.evaluate("(function(){var b=document.querySelector('.district-chips [data-district], #bookDistricts [data-district], #districtChips [data-district]'); if(b) b.click();})()")
    page.wait_for_timeout(250)
    page.evaluate("(function(){var b=document.querySelector('#bookSyms [data-val]'); if(b) b.click();})()")
    page.wait_for_timeout(250)
    page.evaluate("(function(){var b=document.querySelector('[data-next=\"1\"]'); if(b) b.click();})()")
    page.wait_for_timeout(600)
    print('step2?', page.evaluate("document.querySelector('#wstep-2') && document.querySelector('#wstep-2').classList.contains('is-active')"))
    page.evaluate("(function(){var d=document.querySelector('#bookDates [data-date]:not([disabled])'); if(d) d.click();})()")
    page.wait_for_timeout(400)
    page.evaluate("(function(){var s=document.querySelector('#bookSlots [data-time]:not([disabled])'); if(s) s.click();})()")
    page.wait_for_timeout(400)
    page.evaluate("(function(){var b=document.querySelector('[data-next=\"2\"]'); if(b) b.click();})()")
    page.wait_for_timeout(900)
    print('step3?', page.evaluate("document.querySelector('#wstep-3').classList.contains('is-active')"))
    page.evaluate("document.querySelector('#wstep-3').scrollIntoView({block:'start'})")
    page.wait_for_timeout(400)
    page.screenshot(path=str(OUT / 'v85-390-pass-prices.png'))
    page.evaluate("(function(){var b=document.querySelector('[data-next=\"3\"]'); if(b) b.click();})()")
    page.wait_for_timeout(900)
    print('step4?', page.evaluate("document.querySelector('#wstep-4').classList.contains('is-active')"))
    page.evaluate("(function(){var t=document.querySelector('.total'); if(t) t.scrollIntoView({block:'center'});})()")
    page.wait_for_timeout(400)
    page.screenshot(path=str(OUT / 'v85-390-total.png'))
    print('errors', errs[:3])
    b.close()
