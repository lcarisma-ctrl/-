import os
_LDLP = "/workspace/.aptwork/rootfs"
if os.path.isdir(_LDLP + "/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = _LDLP + "/usr/lib/x86_64-linux-gnu:" + _LDLP + "/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright
URL = 'https://lcarisma-ctrl.github.io/-/?v=84&auth=demo&intro=0&skipTutorial=1'
with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
    page.goto(URL, wait_until='networkidle')
    page.wait_for_timeout(1500)
    page.evaluate("document.querySelector('[data-login=\"customer\"]').click()")
    page.wait_for_timeout(1800)
    print('active', page.evaluate("document.querySelector('.screen.is-active')?.id"))
    page.evaluate("document.querySelector('.tabbtn[data-tab=\"booking\"]').click()")
    page.wait_for_timeout(1000)
    print('active2', page.evaluate("document.querySelector('.screen.is-active')?.id"))
    for sel in ['#bookProvince', '#bookDistrict', '#bookSyms', '#bookTeacher', '[data-next="1"]']:
        print(sel, page.evaluate("(s)=>{const e=document.querySelector(s);return e?[e.offsetParent?'vis':'hid', e.tagName, e.disabled||false]:'none'}", sel))
    page.select_option('#bookProvince', '경기')
    page.wait_for_timeout(500)
    print('after province', page.evaluate("(()=>{const e=document.querySelector('#bookDistrict');return [e.disabled, e.options.length, e.options[1]&&e.options[1].value]})()"))
    print('province value', page.eval_on_selector('#bookProvince','e=>e.value'))
    b.close()
