import os, pathlib, json
_LDLP = "/workspace/.tools/sysroot"
if os.path.isdir(_LDLP + "/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = _LDLP + "/usr/lib/x86_64-linux-gnu:" + _LDLP + "/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright

OUT = pathlib.Path('/workspace/downloads/ttokttok-v85')
OUT.mkdir(parents=True, exist_ok=True)
URL = 'file:///workspace/work/ttokttok-v80/index.html?auth=demo&intro=0&skipTutorial=1&admin=1'

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul')
    page = ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)[:200]))
    sess = {'token': 'admin.token', 'phone': '010-****-8577', 'trust_until': 4102444800}
    page.add_init_script("localStorage.setItem('ttokttok_admin_session_v1', %s);" % json.dumps(json.dumps(sess)))
    page.goto(URL, wait_until='networkidle')
    page.wait_for_timeout(1600)
    page.evaluate("document.querySelector('[data-login=\"customer\"]').click()")
    page.wait_for_timeout(1500)
    # 역할 전환 → 관리자
    page.evaluate("document.querySelector('#rolePill').click()")
    page.wait_for_timeout(500)
    ok = page.evaluate("(function(){var b=document.querySelector('#roleSheet [data-role-switch=\"admin\"]'); if(!b) return 'no-admin-btn'; b.click(); return 'clicked';})()")
    page.wait_for_timeout(1500)
    print('role', ok, page.evaluate("document.querySelector('.screen.is-active') && document.querySelector('.screen.is-active').id"))
    page.evaluate("(function(){var t=document.querySelector('[data-aseg=\"overview\"]'); if(t) t.click();})()")
    page.wait_for_timeout(700)
    el = page.query_selector('#adminRegion85')
    if el:
        el.scroll_into_view_if_needed()
        page.wait_for_timeout(600)
    page.screenshot(path=str(OUT / 'v85-390-admin-region.png'))
    print('rows', page.evaluate("document.querySelectorAll('#adminRegion85 .rg85-row').length"))
    print('errors', errs[:3])
    b.close()
