import json, time, hashlib, urllib.request, pathlib, re
from playwright.sync_api import sync_playwright

OUT = pathlib.Path('/workspace/downloads/ttokttok-v80')
OUT.mkdir(parents=True, exist_ok=True)
URL = 'https://lcarisma-ctrl.github.io/-/?v=80&auth=demo&intro=0&skipTutorial=1'
TOKEN = 'eyJwIjogIjAxMDkyMTg4NTc3IiwgImUiOiAxNzk5MjE0Nzg4LCAiciI6ICJhZG1pbiJ9.1664aa742d55c36fe2746a299d144f86'

def api(path, body=None, token=None):
    req = urllib.request.Request('https://49-247-132-133.sslip.io' + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={'Content-Type': 'application/json', **({'X-Admin-Token': token} if token else {})})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul')
    page = ctx.new_page()
    page.goto(URL, wait_until='networkidle')
    page.wait_for_timeout(900)
    page.screenshot(path=str(OUT / 'v80_390_home.png'))

    # 규칙 페이지
    page.click('.tabbtn[data-tab="mypage"]')
    page.wait_for_timeout(500)
    page.click('#screen-mypage [data-open-rules]')
    page.wait_for_timeout(500)
    page.screenshot(path=str(OUT / 'v80_390_rules_top.png'))
    page.evaluate("document.querySelector('#rulesBody').scrollTop = 1200")
    page.wait_for_timeout(300)
    page.screenshot(path=str(OUT / 'v80_390_rules_price.png'))
    page.keyboard.press('Escape')
    page.wait_for_timeout(200)

    # 결제 4단계 미리보기
    page.click('.tabbtn[data-tab="booking"]')
    page.wait_for_timeout(400)
    page.select_option('#bookProvince', '경기')
    page.select_option('#bookDistrict', '고양시 일산동구')
    page.fill('#bookAddress', '일산동구 백석동 1234')
    page.click('#bookSyms [data-val="허리·디스크"]')
    page.click('[data-next="1"]')
    page.wait_for_timeout(300)
    page.click('#bookDates .date-chip')
    page.wait_for_timeout(200)
    page.evaluate("Array.from(document.querySelectorAll('#bookSlots .slot')).find(b=>!b.disabled).click()")
    page.click('[data-next="2"]')
    page.wait_for_timeout(300)
    page.click('#passList [data-pass="p8"]')
    page.click('[data-next="3"]')
    page.wait_for_timeout(500)
    page.screenshot(path=str(OUT / 'v80_390_pay_preview.png'))
    # 실제 접수 (이름/연락처/동의)
    page.fill('#bookName', '테스트접수')
    page.fill('#bookPhone', '01011112222')
    page.click('#payMethods [data-pay="신용/체크카드"]')
    page.check('#bookAgree')
    # 전자 동의서(필수 3) — 시트가 있으면 전체 동의
    try:
        page.click('#bookConsentOpen', timeout=1500)
        page.wait_for_timeout(400)
        if page.query_selector('#consentAgreeAll'):
            page.click('#consentAgreeAll')
        if page.query_selector('#consentSave'):
            page.click('#consentSave')
        page.wait_for_timeout(400)
    except Exception:
        pass
    page.click('#payBtn')
    page.wait_for_timeout(2500)
    page.screenshot(path=str(OUT / 'v80_390_done_server.png'))
    val = page.text_content('#doneServerVal') or ''
    print('doneServerVal:', val.strip())

    # 관리자 — 서버 접수 목록
    page.evaluate("""(t) => { localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify({token: t, phone: '010-****-8577', trust_until: Math.floor(Date.now()/1000)+86400})); }""", TOKEN)
    page.goto(URL, wait_until='networkidle')
    page.wait_for_timeout(1800)
    page.screenshot(path=str(OUT / 'v80_390_admin_badge.png'))
    page.click('#adminOpen80')
    page.wait_for_timeout(1800)
    page.screenshot(path=str(OUT / 'v80_390_admin_overview.png'))
    page.evaluate("document.querySelector('#adminAll80').scrollIntoView()")
    page.wait_for_timeout(400)
    page.screenshot(path=str(OUT / 'v80_390_admin_intake.png'))

    # 768
    ctx2 = b.new_context(viewport={'width': 768, 'height': 1024}, device_scale_factor=1, locale='ko-KR')
    p2 = ctx2.new_page()
    p2.goto(URL, wait_until='networkidle')
    p2.wait_for_timeout(700)
    p2.click('.tabbtn[data-tab="mypage"]')
    p2.wait_for_timeout(300)
    p2.click('#screen-mypage [data-open-rules]')
    p2.wait_for_timeout(400)
    p2.screenshot(path=str(OUT / 'v80_768_rules.png'))
    b.close()

# 서버 접수 목록 확인
d = api('/api/intake/list?limit=50', token=TOKEN)
print('live intake count:', d.get('count'))
items = [x for x in (d.get('items') or []) if x.get('source') != 'qa']
print('latest:', json.dumps(items[0] if items else {}, ensure_ascii=False)[:300])
