#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""똑똑쌤 v183 검증 — 대표 확정 정책 3종(24시간 이내 이용권 1회 차감 · 무료 평가 예약 확정 후 30일 ·
기본 수당 70,000원 고정 + 인증 배지 상위 노출 우대) + ops 옛 4·8·12회권 문구 정리 + 회귀."""
import asyncio, json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8902
BASE = f'http://127.0.0.1:{PORT}/'
API = 'https://49-247-132-133.sslip.io'
syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.async_api import async_playwright

WD_FALSE = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true });"

def state_init(extra=None, logged_in=False, font='sm', more=''):
    st = {'v': 1, 'reservation': {}, 'bookings': [], 'passes': [], 'coupons': [], 'consult': {},
          'profile': {}, 'favs': [], 'homeRegion': 'ilsandong'}
    if extra: st.update(extra)
    init = f"(() => {{ const now = Math.floor(Date.now()/1000); localStorage.setItem('ttokttok.fontScale', '{font}');"
    if logged_in:
        init += ("localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({ token: 'qa-token', phone: '01012345678', trust_until: now + 3600, role: 'user', saved_at: new Date().toISOString() }));"
                 "localStorage.setItem('ttokttok_signup_v1', JSON.stringify({ phone: '01012345678', role: 'customer', name: '임현수' }));")
    init += f"localStorage.setItem('ttokttok_v3_state_v1', {json.dumps(json.dumps(st, ensure_ascii=False))}); {more}}})()"
    return init

class Api:
    def __init__(self): self.calls = []
    async def handle(self, route):
        req = route.request; path = req.url[len(API):].split('?')[0]
        self.calls.append(path)
        if path == '/api/intake/booking': out = {'ok': True, 'id': 'BK-V183-1'}
        elif path == '/api/otp/verify': out = {'ok': True, 'verified': True, 'token': 'tok-qa', 'expires_in': 1800, 'role': 'user'}
        elif path == '/api/otp/send': out = {'ok': True}
        elif path == '/api/reviews': out = {'ok': True, 'items': [], 'summary': {'count': 0, 'avgStars': 0}}
        elif path == '/api/records': out = {'ok': True, 'records': []}
        elif path == '/api/intake/mine': out = {'ok': True, 'items': [], 'freeEvalUsed': False}
        else: out = {'ok': True, 'items': [], 'messages': []}
        await route.fulfill(status=200, content_type='application/json', body=json.dumps(out))

async def new_ctx(browser, init=None, w=390, h=844):
    ctx = await browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    await ctx.add_init_script(WD_FALSE)
    if init: await ctx.add_init_script(init)
    return ctx

results = []
def chk(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    print(('PASS ' if cond else 'FAIL ') + name + (' — ' + str(detail)[:220] if detail and not cond else ''))

STALE_PATS = {
    '50%환불': r'50\s*%\s*환불',
    '이내50%': r'이내\s*50\s*%',
    '단건50%': r'단건[^<]{0,12}50\s*%',
    '60,000원': r'(?<![\d,])60,000\s*원',
    '등급별수당': r'등급별\s*수당',
    '등급차액': r'등급\s*차액',
    '수당차액': r'수당\s*차액은',
    '예약확정일로부터': r'예약\s*확정일로부터',
    '모든상품유효기간': r'모든\s*상품의?\s*유효기간',
    '일반60,000': r'일반\s*60,000',
    '평가유효기간90일': r'(무료\s*평가|첫\s*방문\s*평가)[^<]{0,10}유효기간\s*90\s*일',
}

def stale_hits(text):
    out = {}
    for k, p in STALE_PATS.items():
        ms = list(re.finditer(p, text))
        if ms:
            i = ms[0].start()
            out[k] = (len(ms), text[max(0, i - 30):i + 40].replace('\n', ' '))
    return out

async def main():
    # ---------- 0. static ----------
    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    ops = open(os.path.join(ROOT, 'ops.html'), encoding='utf-8').read()
    demo = open(os.path.join(ROOT, 'demo.html'), encoding='utf-8').read()
    tpl = open(os.path.join(ROOT, 'src/v3/index.template.html'), encoding='utf-8').read()
    atpl = open(os.path.join(ROOT, 'src/app.template.html'), encoding='utf-8').read()
    chk('S1 index v183 마커', 'content="v183"' in idx and "version: 'v183'" in idx and 'content="v183"' in tpl and 'content="v182"' not in idx)
    chk('S2 ops/demo v183 마커', all(m in ops and m in demo for m in ['content="v183"', '똑똑쌤 v183', 'v183<br>']) and 'content="v182"' not in ops and 'content="v182"' not in demo
        and "'updatedAt': '2026-12-25'" not in atpl and "updatedAt: '2026-12-25'" in atpl)
    st = {'index': stale_hits(idx), 'ops': stale_hits(ops), 'demo': stale_hits(demo)}
    chk('S3 옛 상충 문구(50% 환불·60,000원·등급별 수당·확정일로부터·모든 상품 90일) 3파일 0건', not any(st.values()), st)
    chk('S4 변경 문구 존재(이용권 1회 차감·예약 확정 후 30일·기본 수당 70,000원 고정)', all(x in idx for x in ['이용권 1회 차감', '예약 확정 후 30일'])
        and all(x in ops and x in demo for x in ['이용권 1회 차감', '예약 확정 후 30일', '기본 수당 70,000원(모든 등급 공통 고정)', '상위 노출·신뢰 우대']))
    chk('S5 환불 규정 로직 — 24시간 이내 pct 0 + 1회 차감', "code: 'within_24h', minHours: 0, pct: 0, label: '방문 24시간 이내 · 이용권 1회 차감'" in atpl
        and "quote.deductSessions = num(tier.deductSessions, 0);" in atpl and "'이용권 1회가 차감되고 환불 금액은 없어요.'" in atpl)
    chk('S6 등급 수당 — 기본 70,000원 고정(gradeOf가 basePayout 사용)·표준 등급 70,000', 'out.pay = Number(config().basePayout) || 0;' in atpl
        and "standard: { label: '일반', pay: 70000" in atpl and 'payoutMin: 70000' in atpl and "pay: 60000" not in atpl)
    chk('S7 ops 옛 4·8·12회권 입력/등급별 수당 입력 제거', 'id="afP4"' not in atpl and 'id="afP8"' not in atpl and 'id="afP12"' not in atpl
        and 'id="afPt4"' not in atpl and 'id="ag82Pay_standard"' not in atpl and 'id="ag82PayBase"' in atpl and 'id="afPt10"' in atpl)
    chk('S8 상품 안내 회차권 목록 — 라이브 허용 상품만', "TT_FEES.passList().filter(function (p) { return ttPayAllowedPass141(p.id); })" in atpl and '방문 24시간 전까지 100% 환불, 24시간 이내 이용권 1회 차감' in atpl)
    chk('S9 무료 평가 30일 — ops 계약·규칙·FAQ', "예약 확정 후 30일 이내에 받을 수 있고, 평가 후 정규 회차권을 안내해요." in atpl
        and '첫 1:1 방문 평가는 계정(휴대폰 번호)당 평생 1회 무료이며, 예약 확정 후 30일 이내에 받을 수 있습니다.' in atpl and '예약 확정 후 30일 이내 1회 40분 평가' in atpl)

    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--no-sandbox'])
            errs = []

            # ---------- A. index: 정책 시트 · FAQ · 공지 · 약관 ----------
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
            a = await pg.evaluate("() => ({price: document.querySelector('.price-card').innerText.replace(/\\s+/g,' '), stats: window.__ttokttok.renderStats(), ver: window.__ttokttok.version})")
            chk('A1 홈 가격 카드 — 첫 방문 평가 예약 확정 후 30일 노출', '첫 방문 평가' in a['price'] and '예약 확정 후 30일' in a['price'], a['price'][:200])
            chk('A2 renderStats() 정상 호출 · version v183', isinstance(a['stats'], dict) and isinstance(a['stats'].get('count'), int) and 0 < a['stats']['count'] < 500 and a['ver'] == 'v183', a['stats'])
            await pg.evaluate("() => document.querySelector('[data-act=\"policy\"]').click()"); await pg.wait_for_timeout(500)
            ps = await pg.evaluate("() => ({t: document.getElementById('sheetBody').innerText.replace(/\\s+/g,' '), title: document.getElementById('sheetTitle')?.innerText||''})")
            chk('A3 취소·환불 정책 시트 — 24시간 이내 이용권 1회 차감 · 무료 평가 예약 확정 후 30일', '방문 24시간 이내 취소 이용권 1회 차감' in ps['t'] and '첫 방문 무료 평가 휴대폰 번호 기준 1회 · 예약 확정 후 30일' in ps['t'] and '50%' not in ps['t'], ps['t'][:260])
            chk('A4 정책 시트 안내문 — 무료 평가 예약 확정 후 30일 이내 · 이용권 90일 구분', '첫 방문 무료 평가는 예약 확정 후 30일 이내예요' in ps['t'] and '이용권 유효기간은 결제일로부터 90일' in ps['t'] and '모든 상품의 유효기간' not in ps['t'], ps['t'][-200:])
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)

            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
            await pg.fill('#faqQ', '환불'); await pg.wait_for_timeout(400)
            f1 = await pg.evaluate("() => [...document.querySelectorAll('#faqList details')].filter(d=>!d.hidden).map(d=>d.textContent.replace(/\\s+/g,' ')).join(' || ')")
            await pg.fill('#faqQ', '평가'); await pg.wait_for_timeout(400)
            f2 = await pg.evaluate("() => [...document.querySelectorAll('#faqList details')].filter(d=>!d.hidden).map(d=>d.textContent.replace(/\\s+/g,' ')).join(' || ')")
            chk('A5 FAQ 환불 검색 — 이용권 1회 차감 · 50% 없음', '이용권 1회가 차감' in f1 and '50%' not in f1 and '단건 결제' not in f1, f1[:200])
            chk('A6 FAQ 평가 검색 — 첫 방문 평가 예약 확정 후 30일 이내', '첫 방문 평가는 정말 무료인가요' in f2 and '예약 확정 후 30일 이내' in f2, f2[:200])
            await pg.fill('#faqQ', ''); await pg.wait_for_timeout(300)

            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
            await pg.evaluate("() => { const m=document.getElementById('myMoreMenu'); if(m && !m.open) m.querySelector('summary').click(); }"); await pg.wait_for_timeout(300)
            await pg.evaluate("() => { const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('공지사항')); if(b) b.click(); }"); await pg.wait_for_timeout(500)
            nt = await pg.evaluate("() => document.getElementById('sheetBody').innerText.replace(/\\s+/g,' ')")
            chk('A7 공지사항 — 첫 방문 평가 공지에 예약 확정 후 30일 이내', '예약 확정 후 30일 이내에 받을 수 있고' in nt, nt[:200])
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
            await pg.evaluate("() => { const m=document.getElementById('myMoreMenu'); if(m && !m.open) m.querySelector('summary').click(); }"); await pg.wait_for_timeout(200)
            await pg.evaluate("() => { const b=[...document.querySelectorAll('button')].find(x=>x.innerText.includes('약관')); if(b) b.click(); }"); await pg.wait_for_timeout(500)
            tm = await pg.evaluate("() => document.getElementById('sheetBody').innerText.replace(/\\s+/g,' ')")
            chk('A8 이용약관 요약 — 유효기간(이용권 90일 · 무료 평가 예약 확정 후 30일) · 취소·환불 이용권 1회 차감', '첫 방문 무료 평가는 예약 확정 후 30일 이내에 받을 수 있어요' in tm and '이용권 1회 차감' in tm and '50%' not in tm, tm[:200])
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(200)
            await ctx.close()

            # ---------- B. index 회귀 6개 화면 (390) ----------
            ctx = await new_ctx(b, state_init(logged_in=True)); pg = await ctx.new_page(); perr = []
            pg.on('pageerror', lambda e: perr.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            ov = []
            for r in ['home', 'find', 'records', 'consult', 'my', 'detail/A']:
                await pg.goto(BASE + f'index.html?intro=0&gate=0#/{r}', wait_until='domcontentloaded'); await pg.wait_for_timeout(500)
                sw = await pg.evaluate("() => document.documentElement.scrollWidth")
                if sw > 390: ov.append((r, sw))
                t = await pg.evaluate("() => document.getElementById('screen').innerText")
                h = stale_hits(t)
                if h: ov.append((r, 'stale', list(h)))
            chk('B1 6개 화면 390 가로 넘침 0 · 옛 상충 문구 0', not ov, ov)
            # 관리(일정|기록) 세그먼트
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await pg.wait_for_timeout(600)
            await pg.evaluate("() => document.getElementById('msegLogs').click()"); await pg.wait_for_timeout(500)
            sg = await pg.evaluate("() => ({logs: !!document.getElementById('manageLogsPane') && !document.getElementById('manageLogsPane').hidden, sel: document.getElementById('msegLogs').getAttribute('aria-selected'), stats: window.__ttokttok.renderStats()})")
            await pg.evaluate("() => document.getElementById('msegSchedule').click()"); await pg.wait_for_timeout(500)
            sg2 = await pg.evaluate("() => ({sched: !!document.getElementById('manageSchedulePane') && !document.getElementById('manageSchedulePane').hidden, sel: document.getElementById('msegSchedule').getAttribute('aria-selected')})")
            chk('B2 관리(일정|기록) 세그먼트 전환 정상 · renderStats 정상', sg['logs'] and sg['sel'] == 'true' and sg2['sched'] and sg2['sel'] == 'true' and sg['stats']['count'] < 500, {'sg': sg, 'sg2': sg2})
            chk('B3 index 페이지 오류 0', not perr, perr[:3])
            await ctx.close()

            # ---------- C. ops: 상품 안내(게스트) ----------
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(BASE + 'ops.html?intro=0&gate=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(1000)
            await pg.evaluate("() => { const el=document.getElementById('gateProductLink94'); if(el) el.click(); }"); await pg.wait_for_timeout(600)
            await pg.evaluate("() => { const el=document.querySelector('[data-product93-open]') || document.getElementById('gateProduct93'); if(el) el.click(); }"); await pg.wait_for_timeout(600)
            pd = await pg.evaluate("() => (document.getElementById('productDetail93')||{}).innerText||''")
            chk('C1 ops 상품 안내 회차권 — 1회 90,000원 · 10회 900,000원(옛 4·8·12회권 0건)', '1회 90,000원 · 10회 900,000원' in pd and not re.search(r'(4회권|8회권|12회권|\b4회 \d|\b8회 \d|12회 \d)', pd), pd[:240])
            chk('C2 ops 상품 안내 취소·환불 — 24시간 이내 이용권 1회 차감', '24시간 이내 이용권 1회 차감' in pd and '50%' not in pd, pd[:240])
            await ctx.close()

            # ---------- D. demo 관리자: 요금 파라미터 · 등급·수당 · 위탁계약 · 이용 규칙 ----------
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(BASE + 'demo.html?intro=0&gate=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(1100)
            await pg.click('#demo156Bar [data-dm156-role="admin"]'); await pg.wait_for_timeout(700)
            await pg.evaluate("() => { const b=[...document.querySelectorAll('button')].find(x=>x.innerText.trim()==='더보기'); if(b) b.click(); }"); await pg.wait_for_timeout(500)
            await pg.evaluate("() => { const b=[...document.querySelectorAll('button')].find(x=>x.innerText.replace(/\\s+/g,' ').includes('요금 파라미터')); if(b) b.click(); }"); await pg.wait_for_timeout(600)
            fee = await pg.evaluate("() => ({txt: (document.getElementById('adminFeeForm80')||{}).innerText.replace(/\\s+/g,' ')||'', inputs: [...document.querySelectorAll('#adminFeeForm80 input')].map(i=>i.id+'='+i.value)})")
            chk('D1 요금 파라미터 — 기본 수당 70,000 · 1회권/10회권/포인트 10회만 노출(4·8·12회권 입력 0)', fee['inputs'] == ['afBase=70000', 'afFee=15000', 'afP1=90000', 'afP10=900000', 'afPt10=5'] and not re.search(r'(4회권|8회권|12회권)', fee['txt']), fee)
            chk('D2 요금 파라미터 — 기본 수당(원) 라벨', '기본 수당(원)' in fee['txt'] and '기준 수당' not in fee['txt'], fee['txt'][:160])

            await pg.evaluate("() => { const b=[...document.querySelectorAll('button')].find(x=>x.innerText.trim()==='더보기'); if(b) b.click(); }"); await pg.wait_for_timeout(500)
            await pg.evaluate("() => { const b=[...document.querySelectorAll('button')].find(x=>x.innerText.replace(/\\s+/g,' ').includes('선생님 등급')); if(b) b.click(); }"); await pg.wait_for_timeout(600)
            gr = await pg.evaluate("() => ({txt: (document.getElementById('adminGradeFee82')||{}).innerText.replace(/\\s+/g,' ')||'', inputs: [...document.querySelectorAll('#adminGradeFee82 input')].map(i=>i.id+'='+i.value), sub: document.getElementById('admFeeGrade80')?.innerText.replace(/\\s+/g,' ').slice(0,200)||''})")
            chk('D3 등급·수당 — 기본 수당 70,000원 고정 · 인증 배지 상위 노출·신뢰 우대 안내', '모든 등급 회당 70,000원' in gr['txt'] and '상위 노출·신뢰 우대' in gr['txt'] and '70,000원 + 15,000원 + 5,000원 = 90,000원' in gr['txt'] and gr['inputs'] == ['ag82PayBase=70000', 'ag82Inc_master=50000'], gr)
            chk('D4 등급·수당 — 옛 등급별 수당·60,000 문구 0', not re.search(r'(60,000|등급별\s*수당|등급이 수당|등급 차액)', gr['txt'] + gr['sub']), gr['txt'][:200])
            await pg.evaluate("() => document.getElementById('ag82PaySave').click()"); await pg.wait_for_timeout(600)
            gs = await pg.evaluate("() => ({toast: document.getElementById('toast').innerText, saved: window.__ttokttokGrade82 && window.__ttokttokGrade82.saved, grades: window.__ttokttokGrade82 && window.__ttokttokGrade82.grades})")
            chk('D5 기본 수당 저장 — 모든 등급 pay 70,000 저장', gs['saved'] is True and all(g.get('pay') == 70000 for g in gs['grades']) and '기본 수당을 저장했어요' in gs['toast'], gs)

            # 위탁계약
            await pg.evaluate("() => { const b=[...document.querySelectorAll('button')].find(x=>x.innerText.trim()==='더보기'); if(b) b.click(); }"); await pg.wait_for_timeout(500)
            await pg.evaluate("() => { const b=[...document.querySelectorAll('button')].find(x=>x.innerText.replace(/\\s+/g,' ').includes('전자 위탁계약')); if(b) b.click(); }"); await pg.wait_for_timeout(600)
            await pg.evaluate("() => { const b=document.querySelector('[data-as81-ct=\"teacher\"]'); if(b) b.click(); }"); await pg.wait_for_timeout(500)
            tc = await pg.evaluate("() => document.getElementById('as81ContractBody').innerText.replace(/\\s+/g,' ')")
            chk('D6 선생님 위탁계약 동의서 — 기본 수당 70,000원 고정 · 상위 노출·신뢰 우대 · 옛 60,000원/등급별 수당 0', '기본 수당 70,000원(모든 등급 공통 고정)' in tc and '상위 노출·신뢰 우대' in tc and '90,000원 = 선생님 기본 수당 70,000원 + 플랫폼 수수료 15,000원 + 운영·결제 5,000원' in tc and not re.search(r'(60,000|등급별\s*수당|등급 차액)', tc), tc[:260])
            await pg.evaluate("() => document.querySelector('[data-as81-ct-close]').click()"); await pg.wait_for_timeout(400)
            await pg.evaluate("() => { const b=document.querySelector('[data-as81-ct=\"guardian\"]'); if(b) b.click(); }"); await pg.wait_for_timeout(500)
            gc = await pg.evaluate("() => document.getElementById('as81ContractBody').innerText.replace(/\\s+/g,' ')")
            chk('D7 고객 위탁·기록 공유 동의서 — 무료 평가 예약 확정 후 30일 이내', '예약 확정 후 30일 이내에 받을 수 있습니다' in gc, gc[:200])
            await pg.evaluate("() => document.querySelector('[data-as81-ct-close]').click()"); await pg.wait_for_timeout(400)

            # 이용 규칙
            await pg.evaluate("() => { const b=document.querySelector('[data-open-rules]'); if(b) b.click(); }"); await pg.wait_for_timeout(600)
            rb = await pg.evaluate("() => (document.getElementById('rulesBody')||{}).innerText||''")
            rb1 = re.sub(r'\s+', ' ', rb)
            chk('D8 요금·이용 규칙 v183 — 기본 수당 70,000원 고정 · 상위 노출 우대 · 무료 평가 예약 확정 후 30일', 'v183' in rb1 and '기본 수당은 등급과 무관하게 회당 70,000원으로 같고' in rb1 and '인증·마스터 배지는 신뢰 우대로 상위 노출에 우대' in rb1 and '예약 확정 후 30일 이내에 받을 수 있습니다' in rb1 and ('시행일 2026-12-25' in rb1 or '시행일 2026.12.25' in rb1), rb1[-260:])
            chk('D9 요금·이용 규칙 가격표 — 라이브 1회권·10회권만(4·8·12회권 0)', '1회권' in rb1 and '10회권' in rb1 and not re.search(r'(4회권|8회권|12회권)', rb1), rb1[:200])
            chk('D10 이용 규칙 — 옛 상충 문구 0', not stale_hits(rb1), stale_hits(rb1))
            await pg.evaluate("() => { const b=document.getElementById('rulesClose'); if(b) b.click(); }"); await pg.wait_for_timeout(300)
            await ctx.close()

            # ---------- E. demo 선생님: 정산 · 내 정보(등급·수당) ----------
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(BASE + 'demo.html?intro=0&gate=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(1100)
            await pg.click('#demo156Bar [data-dm156-role="therapist"]'); await pg.wait_for_timeout(700)
            await pg.evaluate("() => document.querySelector('[data-tab=\"tp-settle\"]').click()"); await pg.wait_for_timeout(700)
            ts = await pg.evaluate("() => document.body.innerText.replace(/\\s+/g,' ')")
            chk('E1 선생님 정산 명세서 — 세전 70,000원 · 옛 60,000원 0', '세전 70,000원' in ts and not re.search(r'(?<![\d,])60,000\s*원', ts), ts[:200])
            await pg.evaluate("() => document.querySelector('[data-tab=\"tp-mypage\"]').click()"); await pg.wait_for_timeout(700)
            td = await pg.evaluate("() => (document.getElementById('tpSettleDetail')||{}).innerText.replace(/\\s+/g,' ')||''")
            chk('E2 선생님 내 정보 — 기본 수당 70,000원(등급 무관) · 인증 배지 상위 노출·신뢰 우대', '기본 수당' in td and '70,000원' in td and '등급 무관' in td and '인증·마스터 배지는 상위 노출·신뢰 우대로 쓰여요' in td, td[:300])
            chk('E3 선생님 내 정보 — 옛 등급 수당·수당 차액·60,000원 0 · 중복 "원원" 0', not re.search(r'(등급 수당|수당 차액|등급 차액|(?<![\\d,])60,000\\s*원|원원)', td), td[:300])
            await ctx.close()

            # ---------- F. demo 고객: 화면 탭 전수 옛 문구 0 ----------
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(BASE + 'demo.html?intro=0&gate=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(1000)
            await pg.click('#demo156Bar [data-dm156-role="customer"]'); await pg.wait_for_timeout(600)
            tabs = await pg.evaluate("() => [...document.querySelectorAll('[data-tab]')].map(b=>b.getAttribute('data-tab')).filter(Boolean)")
            hits = {}
            for tb in list(dict.fromkeys(tabs)):
                try:
                    await pg.evaluate(f"() => {{ const b=document.querySelector('[data-tab=\"{tb}\"]'); if(b) b.click(); }}"); await pg.wait_for_timeout(400)
                    t = await pg.evaluate("() => document.body.innerText")
                    hh = stale_hits(t)
                    bh = re.findall(r'(4회권|8회권|12회권)', t)
                    if hh: hits[tb] = hh
                    if bh: hits[tb + ':pass'] = bh
                except Exception:
                    pass
            chk('F1 demo 고객 탭 전수 — 옛 상충 문구·4·8·12회권 0', not hits, hits)
            await ctx.close()

            chk('G1 전체 페이지 오류 누적 0', not errs, errs[:3])
            await b.close()
    finally:
        srv.terminate()

    ok = sum(1 for _, c, _ in results if c)
    print(f'\n=== v183 검증: {ok}/{len(results)} PASS ===')
    if ok != len(results):
        sys.exit(1)

if __name__ == '__main__':
    asyncio.run(main())
