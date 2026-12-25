#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""똑똑쌤 v188 검증 — 뮤즈 22:00 선생님 모드 P0·P1 전수: ① 방문 요청 거절 사유 모달·10초 되돌리기 ② 다음 방문 준비 4블록·일정 카드 클릭 이동
③ 2분 빠른 일지 필수값·NRS 0~10·임시저장 시각 ④ 오늘 0건/다음 방문 단일 출처·-0원 0 ⑤ 지각·당일취소·노쇼 진입점·일정 변경 검증 ⑥ 요청 카드 정보
⑦ 예약 요일 해제 충돌 경고 ⑧ 지급 요청 안전 가드 ⑨ 채팅 선생님용 문구·근무시간 외·차단/신고 ⑩ 선생님 프로필 시트 + v186 회귀."""
import asyncio, json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8907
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
        if path == '/api/intake/booking': out = {'ok': True, 'id': 'BK-V185-1'}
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
    chk('S1 index v188 마커', 'content="v188"' in idx and "version: 'v188'" in idx and 'content="v188"' in tpl and 'content="v186"' not in idx and 'content="v182"' not in idx)
    chk('S2 ops/demo v188 마커', all(m in ops and m in demo for m in ['content="v188"', '똑똑쌤 v188', 'v188<br>']) and 'content="v186"' not in ops and 'content="v186"' not in demo and 'content="v182"' not in ops and 'content="v182"' not in demo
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
            chk('A2 renderStats() 정상 호출 · version v188', isinstance(a['stats'], dict) and isinstance(a['stats'].get('count'), int) and 0 < a['stats']['count'] < 500 and a['ver'] == 'v188', a['stats'])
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
            chk('D1 요금 파라미터 — 기본 수당 70,000 · 1회권/10회권/포인트 10회만 노출(4·8·12회권 입력 0)', fee['inputs'][:5] == ['afBase=70000', 'afFee=15000', 'afP1=90000', 'afP10=900000', 'afPt10=5'] and fee['inputs'][5].startswith('afStart188=2026-') and not re.search(r'(4회권|8회권|12회권)', fee['txt']), fee)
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
            chk('D8 요금·이용 규칙 v188 — 기본 수당 70,000원 고정 · 상위 노출 우대 · 무료 평가 예약 확정 후 30일', 'v188' in rb1 and '기본 수당은 등급과 무관하게 회당 70,000원으로 같고' in rb1 and '인증·마스터 배지는 신뢰 우대로 상위 노출에 우대' in rb1 and '예약 확정 후 30일 이내에 받을 수 있습니다' in rb1 and re.search(r'시행일 2026[.-]12[.-]\d{2}', rb1) is not None, rb1[-260:])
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
                    bh = re.findall(r'(4회권|12회권)', t)
                    if hh: hits[tb] = hh
                    if bh: hits[tb + ':pass'] = bh
                except Exception:
                    pass
            chk('F1 demo 고객 탭 전수 — 옛 상충 문구·4·12회권 0(시드 보유 8회권은 기존 이용권으로 표시)', not hits, hits)
            await ctx.close()


            # ---------- H. v185 환자 P0/P1 ----------
            chk('H1 카드사 안내 정정 — 국민·현대카드 0건 · 현대카드는 카드사 심사 중(3파일)',
                '국민·현대카드' not in idx and '국민·현대카드' not in ops and '국민·현대카드' not in demo
                and idx.count('현대카드는 카드사 심사 중') >= 2 and ops.count('현대카드는 카드사 심사 중') >= 1)
            chk('H2 상세 취소·환불 — 24시간 이내 이용권 1회 차감 한 줄 기준', '방문 24시간 전까지 100% 환불 · 방문 24시간 이내 취소·노쇼는 이용권 1회 차감' in idx)
            _homejs = open(os.path.join(ROOT, 'src/v3/js/screens/home.js'), encoding='utf-8').read()
            _findjs = open(os.path.join(ROOT, 'src/v3/js/screens/find.js'), encoding='utf-8').read()
            chk('H3 지역 표기 통일 — 홈 "상담 가능" · 찾기 안내 "상담만 가능해요" · 지원 FAQ "상담만 가능해요"',
                "bookable ? '바로 예약' : '상담 가능'" in _homejs and '상담만 가능해요' in _findjs
                and '고양시 일산동구·파주시 모두 상담만 가능해요' in ops and '바로 가능해요' not in atpl)
            chk('H4 ops 정적 — 방문요청 수당 70,000 고정(요청 카드·생성·저장값 정규화)',
                'function requestPayoutFix() { return Number(TT_FEES.get(\'basePayout\', 70000)) || 70000; }' in atpl
                and "payout: Number(TT_FEES.get('basePayout', 70000)) || 70000, ago: '방금'" in atpl
                and "r.payout = Number(TT_FEES.get('basePayout', 70000)) || 70000;" in atpl
                and 'r.payout.toLocaleString' not in atpl)
            chk('H5 ops 정적 — 지난 날짜 체크인 차단 · 계좌 미등록 지급완료 가드 · 관리자 게이트 진입점 · 서류 단일 출처',
                'past_reservation' in atpl and 'sPast184' in atpl and 'SettlePaidBlocked184' in atpl
                and 'gateAdminLogin184' in atpl and 'function docsVerificationOf' in atpl
                and 'var vOf = docsVerificationOf(app);' in atpl and 'tpPatLocked184' in atpl)

            ctx = await new_ctx(b, state_init(logged_in=True)); pg = await ctx.new_page(); herr = []
            pg.on('pageerror', lambda e: herr.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(600)
            sub = await pg.evaluate("() => [...document.querySelectorAll('[data-reco-sub], .reco-sub, [data-region-sub]')].map(x=>x.innerText.replace(/\\s+/g,' ')).join(' | ') || document.body.innerText.match(/일산동구[^\\n]{0,30}/)?.[0] || ''")
            chk('H6 홈 지역 부제 — "상담 가능"(상담 문의 가능 아님)', '상담 가능' in sub and '상담 문의 가능' not in sub, sub[:120])
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg.wait_for_timeout(500)
            chips = await pg.evaluate("() => [...document.querySelectorAll('[data-region]')].map(b=>b.innerText.replace(/\\s+/g,' ')).join(' | ')")
            notice = await pg.evaluate("() => (document.querySelector('.notice')||{}).innerText||''")
            chk('H7 찾기 — 지역 칩 "상담 가능" · 하단 안내 "상담만 가능해요"', '상담 가능' in chips and '상담만 가능해요' in notice, [chips, notice[:100]])
            sc = {}
            for q, want in [('수술 후 재활', 1), ('무릎수술', 1), ('전방십자인대', 1), ('당뇨', 0)]:
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg.wait_for_timeout(350)
                await pg.fill('#findQ', q); await pg.wait_for_timeout(450)
                sc[q] = await pg.evaluate("() => document.querySelectorAll('#teacherList .tcard, #teacherList [data-id]').length")
            chk('H8 검색 보강 — 수술 후 재활·무릎수술·전방십자인대 각 1명 · 당뇨 0명(거짓 결과 없음)', sc.get('수술 후 재활') == 1 and sc.get('무릎수술') == 1 and sc.get('전방십자인대') == 1 and sc.get('당뇨') == 0, sc)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.getElementById('msegLogs').click()"); await pg.wait_for_timeout(500)
            rg = await pg.evaluate("() => ({txt: document.getElementById('manageLogsPane').innerText.replace(/\\s+/g,' '), pain: [...document.querySelectorAll('#todayPainCard [data-today-pain]')].map(b=>b.getAttribute('data-today-pain'))})")
            chk('H9 기록 척도 통일 — 오늘의 통증 NRS 0~10(버튼 11개) · 옛 1~5 없음', '오늘의 통증 (NRS 0~10)' in rg['txt'] and '오늘의 통증 (1~5)' not in rg['txt'] and rg['pain'] == [str(i) for i in range(11)] and '0은 통증 없음' in rg['txt'], [rg['pain'], rg['txt'][:160]])
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(500)
            await pg.evaluate("() => { const b=document.querySelector('[data-act=\"book\"]'); if(b) b.click(); }"); await pg.wait_for_timeout(500)
            bk = await pg.evaluate("() => ({hash: location.hash, blocked: !!document.getElementById('bookingBlocked'), txt: (document.getElementById('bookingBlocked')||{}).innerText?.replace(/\\s+/g,' ').slice(0,90)||''})")
            chk('H10 예약 화면(심사 중) — 상담으로 넘기지 않고 예약 화면 안내 배너', bk['hash'].startswith('#/booking') and bk['blocked'], bk)
            chk('H11 v185 환자 ctx 페이지 오류 0', not herr, herr[:3])
            await ctx.close()

            # H12 상세 — 매칭 근거 · 취소·환불 (검색어가 있는 상태로 진입)
            ctx = await new_ctx(b, state_init({'find': {'q': '무릎수술', 'cond': '전체', 'region': 'all', 'gender': '전체', 'career': '전체', 'day': '전체', 'time': '전체'}}, logged_in=True))
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: herr.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/detail/B', wait_until='domcontentloaded'); await pg.wait_for_timeout(600)
            basis = await pg.evaluate("() => (document.getElementById('detailBasis')||{}).innerText?.replace(/\\s+/g,' ')||''")
            dref = await pg.evaluate("() => [...document.querySelectorAll('.rows .row, .row')].map(x=>x.innerText.replace(/\\s+/g,' ')).join(' | ')")
            chk('H12 상세 매칭 근거 — 검색어 "무릎수술" · 프로필 태그', bool(basis) and '무릎수술' in basis and '프로필 태그' in basis, basis[:160])
            chk('H13 상세 취소·환불 row — 24시간 이내 이용권 1회 차감', '24시간 이내 취소·노쇼는 이용권 1회 차감' in dref, dref[:240])
            await ctx.close()

            # H14 게스트 게이트 딥링크 유지
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: herr.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0#/detail/B', wait_until='domcontentloaded'); await pg.wait_for_timeout(600)
            g1 = await pg.evaluate("() => ({open: !document.getElementById('entryGate').hidden, hash: location.hash})")
            await pg.evaluate("() => document.querySelector('[data-gate=\"browse\"]').click()"); await pg.wait_for_timeout(450)
            g2 = await pg.evaluate("() => ({hash: location.hash, screen: document.querySelector('#screen .screen')?.dataset.screen, gateHidden: document.getElementById('entryGate').hidden})")
            chk('H14 게스트 게이트 — 둘러보기 후 원래 딥링크(#/detail/B) 유지', g1['open'] and g1['hash'] == '#/detail/B' and g2['hash'] == '#/detail/B' and g2['screen'] == 'detail' and g2['gateHidden'], [g1, g2])
            await ctx.close()

            # H15 새로고침 유지 — 검색어 · 기록 탭
            ctx = await new_ctx(b, state_init({'find': {'q': '무릎'}, 'manageTab': 'logs'}, logged_in=True)); pg = await ctx.new_page(); pg.on('pageerror', lambda e: herr.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg.wait_for_timeout(600)
            rq = await pg.evaluate("() => ({q: (document.getElementById('findQ')||{}).value||'', n: document.querySelectorAll('#teacherList .tcard, #teacherList [data-id]').length})")
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
            rt = await pg.evaluate("() => ({logs: !!document.getElementById('manageLogsPane') && !document.getElementById('manageLogsPane').hidden, sel: document.getElementById('msegLogs')?.getAttribute('aria-selected')})")
            chk('H15 새로고침 유지 — 찾기 검색어 "무릎" · 관리 탭 기록(logs) 세그먼트', rq['q'] == '무릎' and rq['n'] == 2 and rt['logs'] and rt['sel'] == 'true', [rq, rt])
            await ctx.close()

            # ---------- I. v185 선생님·관리자 P0 (demo) ----------
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(BASE + 'demo.html?intro=0&gate=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(1100)
            await pg.click('#demo156Bar [data-dm156-role="therapist"]'); await pg.wait_for_timeout(700)
            await pg.evaluate("() => document.querySelector('[data-tab=\"tp-journal\"]').click()"); await pg.wait_for_timeout(700)
            q1 = await pg.evaluate("() => ({hits: [...document.querySelectorAll('#qlPainChips [data-ql-pain]')].map(b=>b.getAttribute('data-ql-pain')), ends: (document.getElementById('qlPainChips')||{}).innerText.replace(/\\s+/g,' '), pat: document.getElementById('qlPatient')?.value})")
            chk('I1 2분 일지 통증 — NRS 0~10 슬라이더(0 없음 · 10 매우 심함)', q1['hits'] == [str(i) for i in range(11)] and '0 없음' in q1['ends'] and '10 매우 심함' in q1['ends'], q1)
            await pg.evaluate("() => document.querySelector('#qlPainChips [data-ql-pain=\"7\"]')?.click()"); await pg.wait_for_timeout(300)
            await pg.evaluate("() => document.querySelector('#qlCondChips [data-ql-cond=\"4\"]')?.click()"); await pg.wait_for_timeout(300)
            await pg.evaluate("() => document.querySelector('#qlActChips [data-ql-act]')?.click()"); await pg.wait_for_timeout(300)
            st1 = await pg.evaluate("() => window.__ttokttokModel.quickLogState()")
            chk('I2 통증 NRS 7 · 컨디션 4 저장 상태', st1.get('pain') == 7 and st1.get('painNrs') == 7 and st1.get('condition') == 4, st1)
            pat0 = await pg.evaluate("() => document.getElementById('qlPatient')?.value||''")
            await pg.evaluate("() => { const b=[...document.querySelectorAll('#qlPatient96 [data-qlpt96]')].find(x=>x.getAttribute('data-qlpt96')!==document.getElementById('qlPatient').value); if(b) b.click(); }"); await pg.wait_for_timeout(400)
            st2 = await pg.evaluate("() => window.__ttokttokModel.quickLogState()")
            chk('I3 환자 전환 — 새 환자 초안은 빈 초안(이전 통증·동작 안 넘어옴) · 이전 환자 초안 저장', st2.get('pain') == -1 and not st2.get('activities') and pat0 in (st2.get('draftPatients') or []) and st2.get('draftPatient') != pat0, st2)
            await pg.evaluate("() => { const b=[...document.querySelectorAll('#qlPatient96 [data-qlpt96]')].find(x=>x.getAttribute('data-qlpt96')===%s); if(b) b.click(); }" % json.dumps(pat0)); await pg.wait_for_timeout(400)
            st3 = await pg.evaluate("() => window.__ttokttokModel.quickLogState()")
            chk('I4 환자 복귀 — 저장해 둔 초안(통증 7) 다시 로드', st3.get('pain') == 7, st3)
            # 지난 날짜 체크인 차단 — 모델 판정
            past = await pg.evaluate("() => window.__ttokttokModel.recordReservationEvent({ id: 'x-past', dateIso: '2026-12-01', status: 'confirmed' }, 'check_in', { actor: 'teacher' })")
            today = await pg.evaluate("() => { const d = new Date(); const iso = d.getFullYear() + '-' + String(d.getMonth()+1).padStart(2,'0') + '-' + String(d.getDate()).padStart(2,'0'); return window.__ttokttokModel.recordReservationEvent({ id: 'x-today', dateIso: iso, status: 'confirmed' }, 'check_in', { actor: 'teacher' }); }")
            chk('I5 지난 날짜 체크인 차단(past_reservation) · 오늘 예약 체크인은 허용', past.get('ok') is False and past.get('error') == 'past_reservation' and today.get('ok') is True, [past, today])
            # 17) 기존 평가지 바인딩 — 김○○ 님 저장 평가지 열기 → 폼 탭 값
            await pg.evaluate("() => { const t=[...document.querySelectorAll('.tabbtn')].find(x=>/환자/.test(x.innerText)); if(t) t.click(); }"); await pg.wait_for_timeout(600)
            await pg.evaluate("() => document.querySelector('#tpPatRows103 [data-pat]')?.click()"); await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.querySelector('[data-patact=\"journal\"]')?.click()"); await pg.wait_for_timeout(600)
            await pg.evaluate("() => document.getElementById('as81InitBtn')?.click()"); await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.querySelector('#as81Tabs [data-as81tab=\"form\"]')?.click()"); await pg.wait_for_timeout(500)
            asv = await pg.evaluate("() => ({scores: ['pain','motion','balance','adl'].map(k=>document.getElementById('as81v_'+k)?.innerText), zones: [...document.querySelectorAll('#as81Zones .pick.is-on')].map(x=>x.innerText), goals: [...document.querySelectorAll('#as81Goals .pick.is-on')].map(x=>x.innerText)})")
            chk('I6 기존 평가지 폼 바인딩 — 저장값(통증 4·6·6·5 · 무릎 · 혼자 서기·계단 오르기)로 열림(빈 5·5·5·5 아님)', asv['scores'] == ['4','6','6','5'] and '무릎' in asv['zones'] and '혼자 서기' in asv['goals'], asv)
            await ctx.close()

            # I7 계좌 미등록 지급완료 가드(테스트 콘솔) · 관리자 진입점
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(BASE + 'demo.html?intro=0&gate=0&test=1', wait_until='domcontentloaded'); await pg.wait_for_timeout(1200)
            await pg.evaluate("() => document.getElementById('testConsoleOpen')?.click()"); await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.getElementById('testSeed')?.click()"); await pg.wait_for_timeout(800)
            await pg.evaluate("() => { const p = window.__ttGetPartner82 && window.__ttGetPartner82(); if (p) { p.ledger = p.ledger || []; p.ledger.unshift({ id: 'stl-test-9003', reservationId: 'test-9003', reservationNo: 'TT-261207-9003', patient: '최○○ 님', visitDate: '2026-12-18', grossAmount: 320000, feeAmount: 250000, netAmount: 70000, status: 'scheduled', payoutDueDate: '2026-12-31' }); } }"); await pg.wait_for_timeout(200)
            await pg.evaluate("() => { document.querySelector('#testConsole [data-test-close]')?.click(); }"); await pg.wait_for_timeout(300)
            await pg.evaluate("() => document.getElementById('testConsoleOpen')?.click()"); await pg.wait_for_timeout(500)
            sb = await pg.evaluate("() => { const b=document.querySelector('[data-test-settle=\"TT-261207-9003\"]'); if(b) { b.click(); return true; } return false; }"); await pg.wait_for_timeout(500)
            sb2 = await pg.evaluate("() => ({blocked: window.__ttokttokSettlePaidBlocked184||null, toast: (document.getElementById('toast')||{}).innerText||'', badge: [...document.querySelectorAll('[data-test-card=\"TT-261207-9003\"] .status-badge')].map(x=>x.innerText).join('|')})")
            chk('I7 계좌 미등록 — 지급완료(정산 완료) 차단', sb and (sb2['blocked'] or {}).get('reason') == 'bank_required' and '정산 지급 완료' not in sb2['badge'], [sb, sb2])
            await ctx.close()

            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(BASE + 'ops.html?intro=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            ga = await pg.evaluate("() => ({vis: !!document.getElementById('gateAdminLogin184') && document.getElementById('gateAdminLogin184').offsetParent !== null, gateOpen: !!document.getElementById('entryGate') && document.getElementById('entryGate').classList.contains('is-open')})")
            await pg.evaluate("() => document.getElementById('gateAdminLogin184')?.click()"); await pg.wait_for_timeout(500)
            ga2 = await pg.evaluate("() => ({sheet: document.getElementById('gateSheet')?.classList.contains('is-open'), admin: document.body.classList.contains('mode-admin')})")
            chk('I8 ops 게이트 관리자 진입점 — 로그인 시트만 열고 권한은 주지 않음', ga['vis'] and ga['gateOpen'] and ga2['sheet'] and not ga2['admin'], [ga, ga2])
            await ctx.close()

            # I9 심사 중 선생님 — 환자 명단·기록 잠금
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'ops.html?intro=0&gate=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            await pg.evaluate("() => localStorage.setItem('ttokttok_partner_v1', JSON.stringify(Object.assign({}, JSON.parse(localStorage.getItem('ttokttok_partner_v1')||'{}'), {status:'pending'})))")
            await pg.evaluate("() => localStorage.setItem('ttokttok_signup_v1', JSON.stringify({phone:'01024517788', role:'therapist', name:'박○○'}))")
            await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            await ctx.close()

            # ---------- K. v185 뮤즈 20시 발견 5건 ----------
            # K1~K3 로그인 시트: Esc·뒤로가기·닫기
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg.wait_for_timeout(600)
            await pg.evaluate("() => document.querySelector('.tab[data-tab=\"my\"]').click()"); await pg.wait_for_timeout(600)
            await pg.evaluate("() => document.querySelector('[data-act=\"login\"]').click()"); await pg.wait_for_timeout(600)
            k0 = await pg.evaluate("() => ({open: !!(window.__ttokttokAuthSheet161||{}).open, hidden: document.getElementById('authSheet').hidden, hash: location.hash})")
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(400)
            k1 = await pg.evaluate("() => ({open: !!(window.__ttokttokAuthSheet161||{}).open, hidden: document.getElementById('authSheet').hidden, hash: location.hash, screen: document.querySelector('#screen .screen')?.dataset.screen})")
            chk('K1 마이→로그인 시트 Esc 닫힘 — 시트 닫히고 마이 화면 유지', k0['open'] and not k0['hidden'] and k0['hash'] == '#/my' and not k1['open'] and k1['hidden'] and k1['hash'] == '#/my' and k1['screen'] == 'my', [k0, k1])
            await pg.go_back(); await pg.wait_for_timeout(500)
            k1b = await pg.evaluate("() => ({hash: location.hash, screen: document.querySelector('#screen .screen')?.dataset.screen})")
            chk('K1b Esc 로 닫은 뒤 뒤로가기 — 쌓인 항목 없이 이전 탭(찾기)으로 이동', k1b['hash'] == '#/find' and k1b['screen'] == 'find', k1b)

            await pg.evaluate("() => document.querySelector('.tab[data-tab=\"my\"]').click()"); await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.querySelector('[data-act=\"login\"]').click()"); await pg.wait_for_timeout(500)
            await pg.go_back(); await pg.wait_for_timeout(600)
            k2 = await pg.evaluate("() => ({open: !!(window.__ttokttokAuthSheet161||{}).open, hidden: document.getElementById('authSheet').hidden, hash: location.hash, screen: document.querySelector('#screen .screen')?.dataset.screen})")
            await pg.go_back(); await pg.wait_for_timeout(500)
            k2b = await pg.evaluate("() => ({hash: location.hash, screen: document.querySelector('#screen .screen')?.dataset.screen})")
            chk('K2 로그인 시트 열린 상태 뒤로가기 — 시트만 먼저 닫히고 마이 화면 유지(찾기로 이탈 0) · 한 번 더 뒤로가기면 찾기', (not k2['open']) and k2['hidden'] and k2['hash'] == '#/my' and k2['screen'] == 'my' and k2b['hash'] == '#/find' and k2b['screen'] == 'find', [k2, k2b])

            await pg.evaluate("() => document.querySelector('.tab[data-tab=\"my\"]').click()"); await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.querySelector('[data-act=\"login\"]').click()"); await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.getElementById('authCloseText').click()"); await pg.wait_for_timeout(500)
            k3 = await pg.evaluate("() => ({open: !!(window.__ttokttokAuthSheet161||{}).open, hidden: document.getElementById('authSheet').hidden, hash: location.hash})")
            await pg.go_back(); await pg.wait_for_timeout(500)
            k3b = await pg.evaluate("() => ({hash: location.hash, screen: document.querySelector('#screen .screen')?.dataset.screen})")
            chk('K3 로그인 시트 닫기 버튼 — 닫힘 · 히스토리 깨끗(뒤로가기 → 찾기)', (not k3['open']) and k3['hidden'] and k3['hash'] == '#/my' and k3b['hash'] == '#/find' and k3b['screen'] == 'find', [k3, k3b])
            await ctx.close()

            # K4 찾기 검색어·결과 다른 탭 다녀와도 유지 (초기화 버튼으로만 해제)
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg.wait_for_timeout(650)
            await pg.fill('#findQ', '무릎'); await pg.wait_for_timeout(500)
            f0 = await pg.evaluate("() => ({q: (document.getElementById('findQ')||{}).value||'', n: document.querySelectorAll('#teacherList .tcard, #teacherList [data-id]').length})")
            await pg.evaluate("() => document.querySelector('.tab[data-tab=\"records\"]').click()"); await pg.wait_for_timeout(550)
            await pg.evaluate("() => document.querySelector('.tab[data-tab=\"find\"]').click()"); await pg.wait_for_timeout(550)
            f1 = await pg.evaluate("() => ({q: (document.getElementById('findQ')||{}).value||'', n: document.querySelectorAll('#teacherList .tcard, #teacherList [data-id]').length, reset: !!document.querySelector('[data-act=\"reset\"]')})")
            await pg.evaluate("() => document.querySelector('.tab[data-tab=\"home\"]').click()"); await pg.wait_for_timeout(450)
            await pg.evaluate("() => document.querySelector('.tab[data-tab=\"find\"]').click()"); await pg.wait_for_timeout(500)
            f2 = await pg.evaluate("() => ({q: (document.getElementById('findQ')||{}).value||'', n: document.querySelectorAll('#teacherList .tcard, #teacherList [data-id]').length})")
            await pg.evaluate("() => document.querySelector('[data-act=\"reset\"]')?.click()"); await pg.wait_for_timeout(500)
            f3 = await pg.evaluate("() => ({q: (document.getElementById('findQ')||{}).value||'', n: document.querySelectorAll('#teacherList .tcard, #teacherList [data-id]').length})")
            chk('K4 찾기 검색어·결과 유지 — 무릎 검색 후 관리·홈 다녀와도 "무릎"·결과 유지 · 초기화 버튼으로만 해제',
                f0['q'] == '무릎' and f0['n'] >= 1 and f1['q'] == '무릎' and f1['n'] == f0['n'] and f1['reset'] and f2['q'] == '무릎' and f2['n'] == f0['n'] and f3['q'] == '' and f3['n'] == 4,
                [f0, f1, f2, f3])
            await ctx.close()

            # K5 아주 크게(로그인 시트 포함) — 짧은 화면에서도 시트 글자가 기본 크기로 줄지 않는다
            fs = {}
            for font, w, h in [('sm', 390, 844), ('lg', 390, 844), ('lg', 375, 667)]:
                ctx = await new_ctx(b, state_init(font=font), w=w, h=h); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
                await pg.route(API + '/**', Api().handle)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(650)
                await pg.evaluate("() => document.querySelector('[data-act=\"login\"]').click()"); await pg.wait_for_timeout(500)
                fs[(font, h)] = await pg.evaluate("() => { const q=(x)=>{const e=document.querySelector('#authSheet '+x); return e?Math.round(parseFloat(getComputedStyle(e).fontSize)*100)/100:null}; return {h2:q('.auth-lead h2'), p:q('.auth-lead p'), btn:q('#authKakao'), note:q('.auth-note')}; }")
                await ctx.close()
            sm0, lg0, lgS = fs[('sm', 844)], fs[('lg', 844)], fs[('lg', 667)]
            chk('K5 아주 크게 로그인 시트 글자 — 시트 제목·본문·버튼 모두 루트 글자 크기 단계(1.2배)를 따르고, 짧은 화면(667)에서도 기본 크기로 줄지 않음',
                lg0['h2'] >= sm0['h2'] * 1.15 and lg0['btn'] >= sm0['btn'] * 1.15 and lg0['p'] >= sm0['p'] * 1.15 and
                lgS['h2'] >= sm0['h2'] * 1.15 and lgS['h2'] == lg0['h2'] and lgS['btn'] == lg0['btn'], [sm0, lg0, lgS])
            chk('K5b 시트 제목 축소 규칙(1.16rem) 0', 'font-size:1.16rem' not in idx.replace(' ', ''))

            # K6 크게·아주 크게 홈 첫 화면 상담/찾기 CTA — 하단 탭바에 가리지 않고 온전히 보인다
            cta_res = []
            for font, w, h in [('md', 360, 640), ('md', 375, 667), ('md', 390, 844), ('lg', 360, 640), ('lg', 375, 667), ('lg', 390, 844)]:
                ctx = await new_ctx(b, state_init(font=font), w=w, h=h); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
                await pg.route(API + '/**', Api().handle)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(650)
                r = await pg.evaluate("""() => { const tb=document.getElementById('tabbar').getBoundingClientRect(); const btns=[...document.querySelectorAll('.hello-cta .btn')]; const rects=btns.map(e=>{const r=e.getBoundingClientRect(); return [Math.round(r.top),Math.round(r.bottom),Math.round(r.left),Math.round(r.right)];}); const b=btns[0]?.getBoundingClientRect(); const hit = b ? document.elementFromPoint((b.left+b.right)/2, (b.top+b.bottom)/2) : null; return {tabTop: Math.round(tb.top), rects, hit: hit ? (hit.closest('.hello-cta') ? 'cta' : (hit.className||hit.tagName)) : null, labels: btns.map(e=>e.innerText.trim())}; }""")
                cta_res.append((font, w, h, r))
                await ctx.close()
            bad_cta = [(f, w, h, r['rects'], r['tabTop'], r['hit']) for f, w, h, r in cta_res if not (len(r['rects']) == 2 and all(x[1] < r['tabTop'] - 4 for x in r['rects']) and r['hit'] == 'cta')]
            chk('K6 크게·아주 크게 홈 첫 화면 상담/찾기 CTA — 360×640·375×667·390×844 모두 탭바 위에 온전히 보임(가림 0)', not bad_cta and len(cta_res) == 6, bad_cta[:2])
            chk('K6b CTA 문구 그대로(상담으로 먼저 문의하기 · 선생님 찾기)', all(r['labels'] == ['상담으로 먼저 문의하기', '선생님 찾기'] for _, _, _, r in cta_res), cta_res[0][3]['labels'])

            # K7 demo 시연 데이터 — 홈 5/8 · 기록 3회차 38% · 최근 3회(1~3회차) 숫자 모순 0 (v186: demo 단독 첫 방문에도 시드)
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'demo.html?intro=0&gate=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(1400)
            dh = await pg.evaluate("() => document.getElementById('screen-home').innerText.replace(/\\s+/g,' ')")
            await pg.evaluate("() => window.__ttokNav.go('journal')"); await pg.wait_for_timeout(700)
            dj = await pg.evaluate("() => document.getElementById('screen-journal').innerText.replace(/\\s+/g,' ')")
            dja = await pg.evaluate("() => document.getElementById('screen-journal').textContent.replace(/\\s+/g,' ')")
            await pg.evaluate("() => window.__ttokNav.go('mypage')"); await pg.wait_for_timeout(600)
            dm = await pg.evaluate("() => document.getElementById('screen-mypage').innerText.replace(/\\s+/g,' ')")
            chk('K7 demo 시연 데이터 단일 출처 — 홈 8회권 5/8 · 기록 "전체 8회차 중 3회차 진행 38%" · 최근 3회(1·2·3회차) · 옛 5회차/8회차·0회차 0% 없음',
                '5 / 8회' in dh and '전체 8회차 중 3회차 진행 38%' in dj and '최근 3회' in dj and
                all(x in dja for x in ['1회차', '2회차', '3회차']) and '0회차' not in dj and '0%' not in dj and
                '5회차' not in dj and not any(x in dja for x in ['2026.11.22', '2026.11.08', '8회차후기']) and '보유 회차권 5 회' in dm,
                [dh[-120:], dj[:220], dm[:80]])
            # K8 demo 관리자 상단 안내 — 시연 환경에 맞게 국내 서버로 보내지 않음으로 통일
            await pg.evaluate("() => window.__demo156.applyRole('admin')"); await pg.wait_for_timeout(900)
            da = await pg.evaluate("() => ({notice: (document.getElementById('adminResvDemoNotice')||{}).textContent||'', bar: (document.getElementById('demo156Bar')||{}).innerText.replace(/\\s+/g,' ')||''})")
            chk('K8 demo 관리자 상단 안내 — "국내 서버에 저장" 상충 0 · 시연은 국내 서버로 보내지 않고 이 화면에만 보여요',
                '시연용 미리보기라 예약·지원 접수도 국내 서버로 보내지 않고 이 화면에만 보여요' in da['notice'] and '국내 서버에 저장' not in da['notice'] and '시연용 미리보기' in da['bar'], da)
            await ctx.close()

            # K9 ops(운영) 관리자 상단 안내는 그대로 · 시드 계정 잔여/사용 일치
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'ops.html?intro=0&gate=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(1000)
            on = await pg.evaluate("() => (document.getElementById('adminResvDemoNotice')||{}).textContent||''")
            wl = await pg.evaluate("() => { const w=document.getElementById('walletList'); return w ? w.textContent.replace(/\\s+/g,' ') : ''; }")
            chk('K9 ops 운영 안내는 그대로 · 시드 8회권 잔여 5/8 = 3회 사용', '국내 서버에 저장' in on and '5회 / 8회' in wl and '3회 사용' in wl, [on[:60], wl[:120]])
            await ctx.close()

            # ---------- L. v186 뮤즈 21:00 발견 5건 ----------
            OLD_SEED = {
                'profile': {'name': '현수', 'id': 'usr-demo', 'role': 'customer', 'status': 'active'},
                'passes': [
                    {'id': 'seed-pass', 'userId': 'usr-demo', 'passId': 'p8', 'name': '8회권', 'total': 8, 'remaining': 5, 'purchased': '2026.10.28', 'expire': '2027.01.27', 'status': 'active'},
                    {'id': 'seed-pass-p1', 'userId': 'usr-demo', 'passId': 'p1', 'name': '1회권', 'total': 1, 'remaining': 0, 'purchased': '2026.10.12', 'expire': '2026.12.11', 'status': 'expired'}],
                'bookings': [
                    {'id': 'res-tt-261021-7302', 'no': 'TT-261021-7302', 'userId': 'usr-demo', 'date': '2026.12.18', 'day': '금', 'time': '10:30', 'teacher': '박○○ 선생님', 'teacherId': 'park', 'region': '서울 강남구 대치동', 'regionId': 'reg-서울-강남구', 'status': 'confirmed', 'passId': 'p8', 'walletId': 'seed-pass', 'dateIso': '2026-12-18', 'amount': 74000, 'paymentStatus': 'paid'},
                    {'id': 'res-tt-261019-4811', 'no': 'TT-261019-4811', 'userId': 'usr-demo', 'memberName': '현수', 'date': '2026.11.19', 'day': '목', 'time': '10:30', 'teacher': '박○○ 선생님', 'teacherId': 'park', 'region': '서울 강남구 대치동', 'regionId': 'reg-서울-강남구', 'status': 'completed', 'passId': '', 'walletId': '', 'dateIso': '2026-11-19', 'amount': 0, 'paymentStatus': 'paid', 'memo': '첫 1:1 방문 평가 (예시 데이터)'},
                    {'id': 'res-tt-261015-7742', 'no': 'TT-261015-7742', 'userId': 'usr-demo', 'memberName': '현수', 'date': '2026.11.10', 'day': '화', 'time': '10:30', 'teacher': '박○○ 선생님', 'teacherId': 'park', 'region': '서울 강남구 대치동', 'regionId': 'reg-서울-강남구', 'status': 'completed', 'passId': 'p1', 'walletId': 'seed-pass-p1', 'dateIso': '2026-11-10', 'amount': 90000, 'paymentStatus': 'paid', 'memo': '1회 방문 재활 (예시 데이터)'}],
                'receipts': [{'id': 'pay-tt-261028-4192', 'no': 'TT-261028-4192', 'date': '2026.10.28', 'item': '8회권', 'amount': 592000, 'method': '신용/체크카드', 'status': 'paid'}],
                'sessions': [
                    {'id': 'v1', 'teacherId': 'park', 'date': '2026.11.22', 'time': '10:30', 'round': '5회차', 'pass': '8회권', 'reviewed': False},
                    {'id': 'v2', 'teacherId': 'lee', 'date': '2026.11.08', 'time': '15:00', 'round': '8회차', 'pass': '8회권', 'reviewed': False}],
                'myReviews': [], 'consents': []}
            SEED_CONSIST = """() => { const a=window.__ttGetAccount82 && window.__ttGetAccount82(); if(!a) return null; const bs=a.bookings||[]; const ss=a.sessions||[]; const p=(a.passes||[]).find(x=>x&&x.id==='seed-pass')||{}; const done=bs.filter(x=>x&&x.status==='completed').length; return {seed:window.__ttSeed186||null, seedVersion:a.seedVersion||'', total:Number(p.total||0), remain:Number(p.remaining||0), used:Number(p.total||0)-Number(p.remaining||0), done, sessions:ss.length, rounds:ss.map(s=>s.round), dates:ss.map(s=>String(s.date||'')), bcount:bs.length}; }"""

            # L1 demo 첫 방문(빈 localStorage) 시드 — 회차권 5/8 · 방문완료 3 · 최근 회차 3 · 진행 38% 단일 출처
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'demo.html?intro=0&gate=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(1300)
            l1 = await pg.evaluate(SEED_CONSIST)
            await pg.evaluate("() => window.__ttokNav.go('journal')"); await pg.wait_for_timeout(600)
            l1j = await pg.evaluate("() => document.getElementById('screen-journal').innerText.replace(/\\s+/g,' ')")
            l1r = await pg.evaluate("() => [...document.querySelectorAll('#journalRail89 .jr89-round')].map(x=>x.childNodes[0].textContent.trim())")
            l1sub = await pg.evaluate("() => [...document.querySelectorAll('#journalRail89 .jr89-sub')].map(x=>x.innerText.replace(/\\s+/g,' '))")
            l1ok = (l1 and l1['seed'] and l1['seed'].get('version') == 'v186' and l1['seedVersion'] == 'v186'
                    and l1['total'] == 8 and l1['remain'] == 5 and l1['used'] == 3
                    and l1['done'] == 3 and l1['sessions'] == 3 and l1['rounds'] == ['1회차', '2회차', '3회차']
                    and l1r == ['1회차', '2회차', '3회차']
                    and '전체 8회차 중 3회차 진행 38%' in l1j and '최근 3회' in l1j
                    and not any(('2026.11.22' in x or '2026.11.08' in x) for x in l1sub))
            chk('L1 demo 첫 방문 시드 단일 출처 — 8회권 5/8 = 사용 3 = 방문완료 3 = 최근 회차 3(1·2·3회차) · 진행 38% · 옛 5회차 11.22/8회차 11.08 0',
                bool(l1ok), [l1, l1r, l1sub, l1j[:200]])
            await ctx.close()

            # L2 옛 localStorage 시드 주입(뮤즈가 본 상태) — 로드 시 자동 마이그레이션으로 모순 0
            old_init = "localStorage.setItem('ttokttok_account_v3', %s);" % json.dumps(json.dumps(OLD_SEED, ensure_ascii=False))
            ctx = await new_ctx(b, state_init()); await ctx.add_init_script(old_init)
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'demo.html?intro=0&gate=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(1300)
            l2 = await pg.evaluate(SEED_CONSIST)
            await pg.evaluate("() => window.__ttokNav.go('journal')"); await pg.wait_for_timeout(600)
            l2j = await pg.evaluate("() => document.getElementById('screen-journal').innerText.replace(/\\s+/g,' ')")
            l2r = await pg.evaluate("() => [...document.querySelectorAll('#journalRail89 .jr89-round')].map(x=>x.childNodes[0].textContent.trim())")
            l2sub = await pg.evaluate("() => [...document.querySelectorAll('#journalRail89 .jr89-sub')].map(x=>x.innerText.replace(/\\s+/g,' '))")
            l2stored = await pg.evaluate("() => { try { const o=JSON.parse(localStorage.getItem('ttokttok_account_v3')||'{}'); return {seedVersion:o.seedVersion||'', ss:(o.sessions||[]).map(s=>s.round+' '+s.date), done:(o.bookings||[]).filter(x=>x.status==='completed').length}; } catch(e) { return null; } }")
            await pg.evaluate("() => window.__ttokNav.go('mypage')"); await pg.wait_for_timeout(500)
            l2m = await pg.evaluate("() => document.getElementById('screen-mypage').innerText.replace(/\\s+/g,' ')")
            l2ok = (l2 and l2['seed'] and l2['seed'].get('migrated') is True and l2['seedVersion'] == 'v186'
                    and l2['total'] == 8 and l2['remain'] == 5 and l2['used'] == 3 and l2['done'] == 3 and l2['sessions'] == 3
                    and l2['rounds'] == ['1회차', '2회차', '3회차']
                    and '전체 8회차 중 3회차 진행 38%' in l2j and '최근 3회' in l2j and l2r == ['1회차', '2회차', '3회차']
                    and not any(('2026.11.22' in x or '2026.11.08' in x) for x in l2sub)
                    and l2stored and l2stored.get('seedVersion') == 'v186' and l2stored.get('done') == 3
                    and len(l2stored.get('ss') or []) == 3 and '보유 회차권 5 회' in l2m)
            chk('L2 옛 localStorage 시드(방문완료 2·5회차 11.22·8회차 11.08) 주입 후 demo 로드 — 자동 마이그레이션(migrated=true)으로 5/8·3회차 38%·최근 3회·방문완료 3 일치 · 옛 값 0 · 저장소도 갱신',
                bool(l2ok), [l2, l2r, l2sub, l2stored, l2j[:180]])
            await ctx.close()

            # L3 빈 계정(?fresh=1) 첫 방문 — 빈 상태 안내 유지
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'demo.html?intro=0&gate=0&fresh=1', wait_until='domcontentloaded'); await pg.wait_for_timeout(1200)
            l3 = await pg.evaluate(SEED_CONSIST)
            await pg.evaluate("() => window.__ttokNav.go('journal')"); await pg.wait_for_timeout(600)
            l3j = await pg.evaluate("() => document.getElementById('screen-journal').innerText.replace(/\\s+/g,' ')")
            await pg.evaluate("() => window.__ttokNav.go('home')"); await pg.wait_for_timeout(500)
            l3h = await pg.evaluate("() => document.getElementById('screen-home').innerText.replace(/\\s+/g,' ')")
            chk('L3 빈 계정(?fresh=1) 첫 방문 — 빈 상태 안내 유지(아직 방문 기록이 없어요 · 최근 회차 기록 없음 · 보유 회차권 없음) · 없는 기록 지어내지 않음',
                l3 and l3['done'] == 0 and l3['sessions'] == 0 and '아직 방문 기록이 없어요' in l3j and '최근 회차 기록 없음' in l3j and '예정된 방문이 없어요' in l3j and '아직 없어요' in l3h,
                [l3, l3j[:160], l3h[-120:]])
            await ctx.close()

            # L4 상세 지역 표기 통일 — 4명 모두 '일산동구·파주 상담 가능 · 프로필 심사 중' · 옛 '일산동구만'/'상담 후 안내' 0 · 지원 시트 범위 구분 유지
            ctx = await new_ctx(b, state_init(logged_in=True)); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            l4 = {}
            for tid in ['A', 'B', 'C', 'D']:
                await pg.goto(BASE + f'index.html?intro=0&gate=0#/detail/{tid}', wait_until='domcontentloaded'); await pg.wait_for_timeout(500)
                t = await pg.evaluate("() => document.getElementById('screen').innerText.replace(/\\s+/g,' ')")
                l4[tid] = t
            bad4 = [k for k, t in l4.items() if ('일산동구·파주 상담 가능 · 프로필 심사 중' not in t or '경력 검증 중 · 일산동구·파주 상담 가능' not in t
                                              or '(상담 후 안내)' in t or '일산동구 방문 가능' in t or '파주 방문 가능' in t)]
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(550)
            await pg.evaluate("() => document.querySelector('[data-act=\"apply\"]')?.click()"); await pg.wait_for_timeout(500)
            apply_t = await pg.evaluate("() => (document.getElementById('sheetBody')||{}).innerText.replace(/\\s+/g,' ')||''")
            chk('L4 상세 4명 지역 표기 통일 — "일산동구·파주 상담 가능 · 프로필 심사 중" · 헤더 "경력 검증 중 · 일산동구·파주 상담 가능" · 옛 일산동구만/파주만/상담 후 안내 0',
                not bad4 and all('일산동구' in t for t in l4.values()), [(k, l4[k][:150]) for k in bad4])
            chk('L4b 지원(선생님 지원하기) 범위 구분 유지 — 모집 지역 "고양 전체(덕양·일산서구 포함) · 파주"', '고양 전체(덕양·일산서구 포함) · 파주' in apply_t, apply_t[:200])
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
            await ctx.close()

            # L5 아주 크게 토스트 — 하단 탭바 바로 위 고정 · 본문 중앙(뷰포트 중앙) 가리지 않음
            l5 = []
            for font, target_fs in [('sm', 'lg'), ('md', 'lg'), ('lg', 'md')]:
                for w, h in [(390, 844), (375, 667), (360, 640)]:
                    ctx = await new_ctx(b, state_init(font=font, logged_in=True), w=w, h=h); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
                    await pg.route(API + '/**', Api().handle)
                    await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(600)
                    await pg.evaluate("(sel) => document.querySelector(sel)?.click()", f'[data-fs=\"{target_fs}\"]'); await pg.wait_for_timeout(420)
                    r = await pg.evaluate("""() => { const t=document.getElementById('toast'); const tr=t.getBoundingClientRect(); const tb=document.getElementById('tabbar').getBoundingClientRect(); const cs=getComputedStyle(t); return {shown:t.classList.contains('is-show'), txt:t.textContent, top:Math.round(tr.top), bottom:Math.round(tr.bottom), h:Math.round(tr.height), tabTop:Math.round(tb.top), vh:innerHeight, vc:Math.round(innerHeight/2), bottomCss:cs.bottom}; }""")
                    l5.append((font, w, h, r))
                    await ctx.close()
            bad5 = [(f, w, h, r) for f, w, h, r in l5 if not (r['shown'] and r['bottom'] <= r['tabTop'] - 2 and r['bottom'] >= r['tabTop'] - 24 and r['top'] >= r['vc'])]
            chk('L5 아주 크게(및 보통·크게) 토스트 — 하단 탭바(상단) 바로 위 2~24px 안전 여백 · 뷰포트 중앙 위로 넘치지 않음(본문 중앙 안 가림) · 9조합',
                not bad5 and len(l5) == 9, bad5[:3])
            chk('L5b 토스트 하단값 96px + 안전영역 고정(옛 116px 0)', all('96px' in r['bottomCss'] for *_x, r in l5), l5[0][3]['bottomCss'])

            # L6 로그인 시트 첫 오픈 — 컨테이너·패널 불투명 유지(투명 겹침 0) · 배경만 페이드
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(600)
            await pg.evaluate("() => document.querySelector('[data-act=\"login\"]').click()")
            frames = []
            for _i in range(7):
                await pg.wait_for_timeout(35)
                frames.append(await pg.evaluate("() => { const s=document.getElementById('authSheet'); const p=s.querySelector('.auth-panel'); const cs=getComputedStyle(s); const cp=getComputedStyle(p); const bf=getComputedStyle(s,'::before'); return {open:s.classList.contains('is-open'), hidden:s.hidden, sOp:parseFloat(cs.opacity), pOp:parseFloat(cp.opacity), pBg:cp.backgroundColor, dim:parseFloat(bf.opacity), z:cp.zIndex, pos:cp.position}; }"))
            bad6 = [f for f in frames if not (f['sOp'] == 1 and f['pOp'] == 1 and f['pBg'] == 'rgb(255, 255, 255)' and f['z'] == '1' and f['pos'] == 'relative')]
            opened6 = len([f for f in frames if f['open']]) >= 1
            dims6 = [f['dim'] for f in frames]
            chk('L6 로그인 시트 첫 오픈 — 모든 프레임에서 컨테이너 opacity 1 · 패널 opacity 1 · 흰 배경 불투명(z-index 1) → 투명 겹침 0',
                opened6 and not bad6, [frames[0], bad6[:2]])
            chk('L6b 로그인 시트 진입 트랜지션 유지 — 어두운 배경(::before)만 0→1 페이드', max(dims6) >= 0.95 and min(dims6) < 0.9 and dims6[-1] >= 0.95, dims6)
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(250)
            await pg.goto(BASE + 'index.html?intro=0&gate=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(400)
            await ctx.close()

            # L6c 게이트(첫 화면) → 로그인 시트 첫 오픈도 동일 — #entryGate '휴대폰 번호로 시작하기'
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
            await pg.evaluate("() => document.querySelector('[data-gate=\"phone\"]')?.click()")
            gf = []
            for _i in range(7):
                await pg.wait_for_timeout(35)
                gf.append(await pg.evaluate("() => { const s=document.getElementById('authSheet'); const p=s.querySelector('.auth-panel'); if(!p) return null; const cs=getComputedStyle(s); const cp=getComputedStyle(p); return {open:s.classList.contains('is-open'), hidden:s.hidden, sOp:parseFloat(cs.opacity), pOp:parseFloat(cp.opacity), pBg:cp.backgroundColor}; }"))
            gf = [x for x in gf if x]
            chk('L6c 게이트→로그인 시트 첫 오픈도 컨테이너·패널 불투명 유지(투명 겹침 0)', len(gf) >= 1 and any(x['open'] for x in gf) and all(x['sOp'] == 1 and x['pOp'] == 1 and x['pBg'] == 'rgb(255, 255, 255)' for x in gf), gf[:2])
            await ctx.close()

            # L7 마이 하단 작은 버전 표기 — index(#myAppVer) · ops·demo(#mpVerBottom187) 공통, meta app-version 자동 참조
            ctx = await new_ctx(b, state_init(logged_in=True)); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(600)
            v_idx = await pg.evaluate("() => { const e=document.getElementById('myAppVer'); if(!e) return null; const cs=getComputedStyle(e); const r=e.getBoundingClientRect(); return {txt:e.textContent.trim(), fs:parseFloat(cs.fontSize), color:cs.color, align:cs.textAlign, bottomInScreen: r.bottom > 0, meta:(document.querySelector('meta[name=\\'app-version\\']')||{}).content}; }")
            chk('L7 index 마이 하단 버전 표기 — #myAppVer "v188" · meta app-version 과 일치 · 작은/은은한 글자(≤12.5px, align center)',
                v_idx and v_idx['txt'] == 'v188' and v_idx['meta'] == 'v188' and v_idx['fs'] <= 12.5 and v_idx['align'] == 'center', v_idx)
            await ctx.close()
            for pg_name in ['ops.html', 'demo.html']:
                ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
                await pg.route(API + '/**', Api().handle)
                await pg.goto(BASE + pg_name + '?intro=0&gate=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(1100)
                if pg_name == 'demo.html':
                    await pg.evaluate("() => window.__demo156.applyRole('customer')"); await pg.wait_for_timeout(600)
                await pg.evaluate("() => window.__ttokNav.go('mypage')"); await pg.wait_for_timeout(600)
                vv = await pg.evaluate("() => { const e=document.getElementById('mpVerBottom187'); if(!e) return null; const cs=getComputedStyle(e); const r=e.getBoundingClientRect(); return {txt:e.textContent.trim(), fs:parseFloat(cs.fontSize), align:cs.textAlign, meta:(document.querySelector('meta[name=\\'app-version\\']')||{}).content}; }")
                chk(f'L7 {pg_name} 마이 하단 버전 표기 — #mpVerBottom187 "v188" · meta app-version 과 일치 · 작은 글자', vv and vv['txt'] == 'v188' and vv['meta'] == 'v188' and vv['fs'] <= 13 and vv['align'] == 'center', vv)
                await ctx.close()

            # L8 v186 정적 — 상세 코드에 p.areas 표시 잔여 0 · 지원 FAQ 문구 유지 · auth 컨테이너 opacity 0 제거 · 토스트 96px
            _detail = open(os.path.join(ROOT, 'src/v3/js/screens/detail.js'), encoding='utf-8').read()
            _gcss = open(os.path.join(ROOT, 'src/v3/styles/gate.css'), encoding='utf-8').read()
            _ccss = open(os.path.join(ROOT, 'src/v3/styles/components.css'), encoding='utf-8').read()
            chk('L8 정적 — 상세 p.areas 표시 0 · 상세 지역 문구 · auth 컨테이너 opacity 페이드 제거/::before · 토스트 96px · 지원 모집 지역 유지',
                'p.areas.join(' not in _detail and "(상담 후 안내)" not in _detail and "DETAIL_REGION = '일산동구·파주'" in _detail
                and '.auth{position:fixed;inset:0;z-index:950;display:flex' in _gcss and '.auth::before{' in _gcss and 'opacity:0;transition:opacity .18s}' not in _gcss.split('.auth::before')[0].split('.auth{')[1][:200]
                and 'bottom:calc(96px + max(env(safe-area-inset-bottom,0px),var(--bottom-padding,0px)))' in _ccss
                and '고양 전체(덕양·일산서구 포함) · 파주' in open(os.path.join(ROOT, 'src/v3/js/sheets.js'), encoding='utf-8').read())

            # ---------- M. v188 선생님 모드 P0·P1 전수 (demo) ----------
            async def go_teacher(w=390, h=844):
                c = await new_ctx(b, state_init(), w, h)
                p2 = await c.new_page()
                me = []
                p2.on('pageerror', lambda e: me.append('pageerror:' + str(e)))
                p2.on('console', lambda m: me.append('console:' + m.text) if m.type == 'error' else None)
                await p2.route(API + '/**', Api().handle)
                await p2.goto(BASE + 'demo.html?intro=0&gate=0', wait_until='domcontentloaded'); await p2.wait_for_timeout(1200)
                await p2.click('#demo156Bar [data-dm156-role="therapist"]'); await p2.wait_for_timeout(800)
                return c, p2, me

            import datetime as _dt
            _today_kst = (_dt.datetime.utcnow() + _dt.timedelta(hours=9)).strftime('%Y-%m-%d')

            # M1 홈 — 오늘 건수·다음 방문 단일 출처 + 준비 4블록
            ctx, pg, merr = await go_teacher()
            m1 = await pg.evaluate("""() => ({mini: (document.getElementById('tpMini91')||{}).innerText.replace(/\\s+/g,' '),
              prep: document.querySelectorAll('#tpNextPrep187 [data-prep187]').length,
              prepTxt: (document.getElementById('tpNextPrep187')||{}).innerText.replace(/\\s+/g,' '),
              nav: !!document.querySelector('#tpNextPrep187 [data-tp-nav187]')})""")
            chk('M1 홈 — 오늘 0건일 때 다음 방문에 날짜 포함(단일 출처, "다음 10:30" 모순 0) · 다음 방문 준비 4블록 + 길찾기 버튼',
                '오늘 방문 0건' in m1['mini'] and '다음 방문' in m1['mini'] and '(' in m1['mini'] and '다음 10:30' not in m1['mini']
                and m1['prep'] == 4 and m1['nav'] and all(x in m1['prepTxt'] for x in ['① 주소 상세', '② 환자 · 보호자 연락', '③ 준비물', '④ 주의사항']), m1)

            # M2 방문 요청 카드 정보 + 거절 사유 모달 + 되돌리기
            await pg.evaluate("() => document.querySelector('[data-s88=\"tphome:req\"]')?.click()"); await pg.wait_for_timeout(400)
            m2r = await pg.evaluate("""() => { const r=document.querySelector('#tpReqList .req'); return {txt: (r?r.innerText:'').replace(/\\s+/g,' '), n: document.querySelectorAll('#tpReqList .req').length}; }""")
            chk('M2 방문 요청 카드 — 이동 거리·응답 기한·환자 주의 요약 표시', '이동 약' in m2r['txt'] and '응답 기한' in m2r['txt'] and '주의 ·' in m2r['txt'] and m2r['n'] >= 1, m2r)
            await pg.evaluate("() => document.querySelector('#tpReqList [data-tp-reject]').click()"); await pg.wait_for_timeout(400)
            m2a = await pg.evaluate("""() => ({open: document.getElementById('tpRejectSheet187').classList.contains('is-open'),
              desc: (document.getElementById('tpRejectDesc187')||{}).textContent,
              dis: document.getElementById('tpRejectConfirm187').disabled,
              n: document.querySelectorAll('#tpReqList .req').length})""")
            chk('M2b 거절 클릭 → 즉시 확정 아님: 사유 선택 모달 열림 · 확인 버튼 비활성 · 요청 수 유지 · 문안 일치',
                m2a['open'] and m2a['desc'] == '이 요청을 거절할까요? 사유를 선택하면 다른 선생님 배정에 도움이 돼요.' and m2a['dis'] and m2a['n'] == m2r['n'], m2a)
            await pg.evaluate("() => document.querySelector('#tpRejectReasons187 [data-tp-reject-reason=\"시간\"]').click()"); await pg.wait_for_timeout(150)
            await pg.fill('#tpRejectNote187', '이동에 40분')
            await pg.evaluate("() => document.getElementById('tpRejectConfirm187').click()"); await pg.wait_for_timeout(500)
            m2c = await pg.evaluate("""() => { const p=JSON.parse(localStorage.getItem('ttokttok_partner_v1')||'{}'); const r=(p.requests||[]).find(x=>x.status==='rejected')||{}; return {n: document.querySelectorAll('#tpReqList .req').length, rr: r.rejectReason, note: r.rejectNote, hist: (r.statusHistory||[]).slice(-1)[0]||{}, undo: document.getElementById('tpUndoToast187').classList.contains('is-on'), undoHidden: document.getElementById('tpUndoToast187').hidden, ut: document.getElementById('tpUndoText187').textContent}; }""")
            chk('M2c 거절 확정 — 사유(시간)·메모·이력 저장 · 10초 되돌리기 토스트 표시',
                m2c['n'] == m2r['n'] - 1 and m2c['rr'] == '시간' and m2c['note'] == '이동에 40분' and '시간' in str(m2c['hist'].get('reason', '')) and m2c['undo'] and not m2c['undoHidden'] and '되돌릴 수 있어요' in m2c['ut'] and '되돌리기' in (await pg.evaluate("() => document.getElementById('tpUndoBtn187').textContent")), m2c)
            await pg.evaluate("() => document.getElementById('tpUndoBtn187').click()"); await pg.wait_for_timeout(500)
            m2d = await pg.evaluate("""() => { const p=JSON.parse(localStorage.getItem('ttokttok_partner_v1')||'{}'); return {n: document.querySelectorAll('#tpReqList .req').length, st: (p.requests||[]).map(x=>x.status)}; }""")
            chk('M2d 되돌리기 — 요청 원복 + 저장소 반영', m2d['n'] == m2r['n'] and m2d['st'].count('pending') >= 2, m2d)
            await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(1200)
            await pg.click('#demo156Bar [data-dm156-role="therapist"]'); await pg.wait_for_timeout(800)
            await pg.evaluate("() => document.querySelector('[data-s88=\"tphome:req\"]')?.click()"); await pg.wait_for_timeout(400)
            m2e = await pg.evaluate("() => ({n: document.querySelectorAll('#tpReqList .req').length})")
            chk('M2e 되돌린 뒤 새로고침해도 요청 유지(저장 일관성)', m2e['n'] == m2r['n'], m2e)

            # M3 2분 빠른 일지
            await pg.evaluate("() => document.querySelector('[data-tab=\"tp-journal\"]').click()"); await pg.wait_for_timeout(700)
            m3a = await pg.evaluate("""() => ({lbl: document.getElementById('qlPainVal').parentElement.textContent.replace(/\\s+/g,' '),
              dis: document.getElementById('qlSave').disabled, hint: document.getElementById('qlHint').textContent,
              on: document.querySelectorAll('#qlPainChips .is-on, #qlCondChips .is-on, #qlActChips .is-on').length,
              savedHidden: document.getElementById('qlSavedAt').hidden})""")
            chk('M3 빠른 일지 진입 — 통증 NRS 0~10(/10) · 기본 선택 0 · 저장 비활성 · "필수 항목을 입력해 주세요"',
                'NRS 0~10' in m3a['lbl'] and '/ 10' in m3a['lbl'] and m3a['dis'] and '필수 항목을 입력해 주세요' in m3a['hint'] and m3a['on'] == 0 and m3a['savedHidden'], m3a)
            await pg.evaluate("() => document.querySelector('#qlPainChips [data-ql-pain=\"3\"]')?.click()"); await pg.wait_for_timeout(200)
            await pg.evaluate("() => document.querySelector('#qlCondChips [data-ql-cond=\"4\"]')?.click()"); await pg.wait_for_timeout(200)
            await pg.evaluate("() => document.querySelector('#qlActChips [data-ql-act]')?.click()"); await pg.wait_for_timeout(300)
            m3b = await pg.evaluate("""() => ({dis: document.getElementById('qlSave').disabled, hint: document.getElementById('qlHint').textContent, saved: document.getElementById('qlSavedAt').textContent, hidden: document.getElementById('qlSavedAt').hidden, prog: document.getElementById('qlProgress').textContent})""")
            chk('M3b 필수 3항목 선택 → 저장 활성 · 임시저장됨 HH:MM 표시',
                (not m3b['dis']) and '저장 준비 완료' in m3b['hint'] and bool(re.match(r'^임시저장됨 \d{2}:\d{2}$', m3b['saved'])) and not m3b['hidden'], m3b)

            # M4 환자 상세 준비 4블록 + M5 일정 카드 클릭 이동 + 진입점
            await pg.evaluate("() => document.querySelector('[data-pat=\"김○○\"]')?.click()"); await pg.wait_for_timeout(500)
            m4a = await pg.evaluate("""() => ({prep: document.querySelectorAll('#tpPatPrep103 [data-prep187]').length, txt: document.getElementById('tpPatPrep103').innerText.replace(/\\s+/g,' ')})""")
            chk('M4 환자 상세 — 방문 준비 정보 4블록(주소·연락·준비물·주의)', m4a['prep'] == 4 and '① 주소 상세' in m4a['txt'] and '④ 주의사항' in m4a['txt'], m4a)
            await pg.evaluate("() => document.querySelector('[data-tab=\"tp-schedule\"]').click()"); await pg.wait_for_timeout(700)
            await pg.evaluate("() => document.querySelector('[data-cal-day$=\"-28\"]')?.click()"); await pg.wait_for_timeout(400)
            m4b = await pg.evaluate("""() => ({cards: document.querySelectorAll('#tpScheduleList .tp-sched').length, more: document.querySelectorAll('#tpScheduleList .tp-more187 button').length})""")
            chk('M5 일정 카드 — 지각 알림·당일 취소·노쇼 진입점(예정 방문마다 3개)', m4b['cards'] >= 1 and m4b['more'] == m4b['cards'] * 3, m4b)
            await pg.evaluate("() => document.querySelector('#tpScheduleList .tp-sched .who').click()"); await pg.wait_for_timeout(500)
            m4c = await pg.evaluate("""() => ({active: (document.querySelector('.screen.is-active')||{}).id, detail: !document.getElementById('tpPatDetail103').hidden, prep: document.querySelectorAll('#tpPatPrep103 [data-prep187]').length, name: document.getElementById('tpPatHead103').innerText.replace(/\\s+/g,' ').slice(0,12)})""")
            chk('M5b 일정 카드 클릭 → 같은 환자/방문 상세로 이동(방문 준비 포함)', m4c['active'] == 'screen-tp-journal' and m4c['detail'] and m4c['prep'] == 4 and '김' in m4c['name'], m4c)

            # M6 지각 알림 · 당일 취소 · 노쇼
            await pg.evaluate("() => document.querySelector('[data-tab=\"tp-schedule\"]').click()"); await pg.wait_for_timeout(700)
            await pg.evaluate("() => document.querySelector('[data-cal-day$=\"-28\"]')?.click()"); await pg.wait_for_timeout(400)
            await pg.evaluate("() => document.querySelector('#tpScheduleList [data-tp-late]').click()"); await pg.wait_for_timeout(350)
            m6a = await pg.evaluate("() => ({cf: document.getElementById('confirmSheet').classList.contains('is-open'), t: document.getElementById('confirmTitle').textContent})")
            await pg.evaluate("() => document.getElementById('confirmOk98').click()"); await pg.wait_for_timeout(450)
            m6b = await pg.evaluate("() => ({txt: document.getElementById('tpScheduleList').innerText.replace(/\\s+/g,' '), st: window.__ttVisit187})")
            chk('M6 지각 알림 — 확인 모달 후 +15분 안내 + 카드 표시', m6a['cf'] and '지각 알림' in m6a['t'] and (m6b['st'] or {}).get('action') == 'late' and '지각 알림 · 예상 도착 +15분' in m6b['txt'], [m6a, m6b])
            await pg.evaluate("() => document.querySelector('#tpScheduleList [data-tp-daycancel]').click()"); await pg.wait_for_timeout(350)
            m6c = await pg.evaluate("() => ({cf: document.getElementById('confirmSheet').classList.contains('is-open'), t: document.getElementById('confirmTitle').textContent, d: document.getElementById('confirmDesc').textContent})")
            chk('M6b 당일 취소 — 확인 모달(24시간 이내 1회 차감 기준 안내)', m6c['cf'] and '당일 취소' in m6c['t'] and '이용권 1회 차감' in m6c['d'], m6c)
            await pg.evaluate("() => document.getElementById('confirmCancel98').click()"); await pg.wait_for_timeout(200)
            await pg.evaluate("() => document.querySelector('#tpScheduleList [data-tp-noshow]').click()"); await pg.wait_for_timeout(300)
            m6d = await pg.evaluate("() => ({t: document.getElementById('confirmTitle').textContent})")
            await pg.evaluate("() => document.getElementById('confirmOk98').click()"); await pg.wait_for_timeout(450)
            m6e = await pg.evaluate("() => ({st: window.__ttVisit187})")
            chk('M6c 노쇼 — 확인 모달 후 no_show 기록', '노쇼' in m6d['t'] and (m6e['st'] or {}).get('action') == 'noshow', [m6d, m6e])

            # M7 예약 있는 요일 해제 충돌 경고
            await pg.evaluate("() => document.querySelector('[data-tab=\"tp-mypage\"]').click()"); await pg.wait_for_timeout(700)
            await pg.evaluate("() => document.querySelector('[data-s88=\"tpmypage:schedule\"]').click()"); await pg.wait_for_timeout(400)
            await pg.evaluate("() => document.querySelector('#tpRegularCard [data-sch-day=\"월\"]').click()"); await pg.wait_for_timeout(350)
            m7a = await pg.evaluate("() => ({cf: document.getElementById('confirmSheet').classList.contains('is-open'), t: document.getElementById('confirmTitle').textContent})")
            chk('M7 정기 스케줄 — 예약 있는 요일(월) 해제 시도 → 충돌 경고 모달', m7a['cf'] and '월요일에 예약이' in m7a['t'], m7a)
            await pg.evaluate("() => document.getElementById('confirmCancel98').click()"); await pg.wait_for_timeout(200)
            await pg.evaluate("() => document.querySelector('[data-s88=\"tpmypage:area\"]').click()"); await pg.wait_for_timeout(400)
            await pg.evaluate("() => document.querySelector('#tpAvailForm [data-tp-day=\"월\"]').click()"); await pg.wait_for_timeout(350)
            m7b = await pg.evaluate("() => ({cf: document.getElementById('confirmSheet').classList.contains('is-open'), t: document.getElementById('confirmTitle').textContent})")
            chk('M7b 가능 요일 — 예약 있는 요일(월) 해제 시도 → 충돌 경고 모달', m7b['cf'] and '월요일에 예약이' in m7b['t'], m7b)
            await pg.evaluate("() => document.getElementById('confirmCancel98').click()"); await pg.wait_for_timeout(200)

            # M8 정산 지급 요청 안전 가드
            await pg.evaluate("() => document.querySelector('[data-tab=\"tp-settle\"]').click()"); await pg.wait_for_timeout(700)
            m8a = await pg.evaluate("() => ({dis: document.getElementById('tpPayoutBtn')?.disabled, hint: document.getElementById('tpPayoutHint187')?.textContent})")
            chk('M8 정산 — 계좌 미등록이면 지급 요청 비활성 + 사유 안내', m8a['dis'] and '정산 계좌를 먼저 등록하면' in (m8a['hint'] or ''), m8a)
            await pg.evaluate("() => document.querySelector('#tpsBankCard [data-tp-bank-open]').click()"); await pg.wait_for_timeout(350)
            await pg.select_option('#tpBankName', label='KB국민은행')
            await pg.fill('#tpBankHolder', '박서준'); await pg.fill('#tpBankNo', '12345678901234')
            await pg.evaluate("() => document.getElementById('tpBankSave').click()"); await pg.wait_for_timeout(550)
            await pg.evaluate("() => document.querySelector('#tpsMonths [data-stl-month=\"2026-11\"]')?.click()"); await pg.wait_for_timeout(500)
            m8b = await pg.evaluate("() => ({dis: document.getElementById('tpPayoutBtn')?.disabled, hint: document.getElementById('tpPayoutHint187')?.textContent})")
            await pg.evaluate("() => document.querySelector('#tpsMonths [data-stl-month=\"2026-12\"]')?.click()"); await pg.wait_for_timeout(500)
            m8c = await pg.evaluate("() => ({dis: document.getElementById('tpPayoutBtn')?.disabled, hint: document.getElementById('tpPayoutHint187')?.textContent, sum: document.getElementById('tpsSummary').innerText})")
            chk('M8b 계좌 등록 후 지급 요청 활성 · 0원 달에는 비활성 + 사유 · -0원 표기 0 · 일괄 지급 문구 정합',
                (not m8b['dis']) and '일괄 지급' in (m8b['hint'] or '') and m8c['dis'] and '지급 예정 정산금이 없어' in (m8c['hint'] or '') and '-0원' not in m8c['sum'], [m8b, m8c])

            # M9 채팅 — 선생님용 빠른 문구·근무시간 외 안내·신고/차단
            await pg.evaluate("() => document.querySelector('[data-tab=\"tp-journal\"]').click()"); await pg.wait_for_timeout(700)
            await pg.evaluate("() => document.querySelector('#tpPatRows103 [data-pat=\"김○○\"]')?.click()"); await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.querySelector('[data-patact=\"message\"]').click()"); await pg.wait_for_timeout(500)
            m9a = await pg.evaluate("""() => ({open: document.getElementById('chatSheet').classList.contains('is-open'), quick: [...document.querySelectorAll('#chatQuick button')].map(x=>x.textContent), hours: document.getElementById('chatAfterHours187')?.textContent||'', att: document.querySelectorAll('#chat97Attach button').length, tools: [...document.querySelectorAll('.ch187-tools button')].map(x=>x.textContent)})""")
            chk('M9 채팅 — 선생님용 빠른 문구 3개 분기 · 근무시간 외 안내 · 첨부 2 · 신고/차단 버튼',
                m9a['open'] and m9a['quick'] == ['도착 예정 안내', '일정 확인', '준비물 안내'] and ('근무시간 외 안내' in m9a['hours'] or '운영 시간 안내' in m9a['hours'])
                and m9a['att'] == 2 and '신고' in m9a['tools'] and '차단' in m9a['tools'], m9a)
            await pg.evaluate("() => document.querySelector('[data-chat-report187]').click()"); await pg.wait_for_timeout(300)
            m9r = await pg.evaluate("() => ({cf: document.getElementById('confirmSheet').classList.contains('is-open'), t: document.getElementById('confirmTitle').textContent})")
            chk('M9b 신고 — 확인 모달(시연이라 실제 접수 안 됨 안내)', m9r['cf'] and '신고' in m9r['t'], m9r)
            await pg.evaluate("() => document.getElementById('confirmCancel98').click()"); await pg.wait_for_timeout(200)
            await pg.evaluate("() => document.querySelector('[data-chat-block187=\"on\"]').click()"); await pg.wait_for_timeout(300)
            await pg.evaluate("() => document.getElementById('confirmOk98').click()"); await pg.wait_for_timeout(350)
            m9b = await pg.evaluate("() => ({note: (document.getElementById('chatBlockedNote187')||{}).textContent||'', form: !!document.getElementById('chatForm'), quick: !!document.getElementById('chatQuick')})")
            await pg.evaluate("() => document.querySelector('#chatSheet [data-chat-block187=\"off\"]')?.click()"); await pg.wait_for_timeout(300)
            m9c = await pg.evaluate("() => ({form: !!document.getElementById('chatForm')})")
            chk('M9c 차단 — 확인 모달 후 입력·첨부 잠금(안전 가드), 해제하면 복원', '차단한 대화예요' in m9b['note'] and not m9b['form'] and not m9b['quick'] and m9c['form'], [m9b, m9c])
            await pg.evaluate("() => document.querySelector('[data-chat-close]').click()"); await pg.wait_for_timeout(250)

            # M10 선생님 프로필 버튼 → 프로필 시트
            await pg.evaluate("() => document.querySelector('[data-tab=\"tp-mypage\"]').click()"); await pg.wait_for_timeout(700)
            await pg.evaluate("() => document.getElementById('tp97Profile').click()"); await pg.wait_for_timeout(400)
            m10 = await pg.evaluate("""() => ({open: document.getElementById('tpProfileSheet187').classList.contains('is-open'), settings: document.getElementById('settingsSheet').classList.contains('is-open'), txt: document.getElementById('tpProfileSheetBody187').innerText.replace(/\\s+/g,' ')})""")
            chk('M10 선생님 프로필 버튼 — 일반 설정 대신 프로필 시트(사진·소개 수정 안내 · 면허/보험 만료 상태)',
                m10['open'] and not m10['settings'] and all(x in m10['txt'] for x in ['프로필 사진 · 소개', '면허 상태', '배상책임보험 상태', 'D-']), m10)
            await pg.fill('#tpProfileIntro187', '다시 걷는 한 걸음을 함께합니다.')
            await pg.evaluate("() => document.getElementById('tpProfileIntroSave187').click()"); await pg.wait_for_timeout(400)
            m10b = await pg.evaluate("() => { const p=JSON.parse(localStorage.getItem('ttokttok_partner_v1')||'{}'); return {intro:p.intro}; }")
            await pg.evaluate("() => document.querySelector('#tpProfileSheet187 [data-tp-profile-close187]').click()"); await pg.wait_for_timeout(200)
            chk('M10b 소개 문구 저장 — partner.intro 반영', m10b['intro'] == '다시 걷는 한 걸음을 함께합니다.', m10b)

            # M11 일정 변경 — 기본일=원래 예약일 · 날짜·시간 미선택 비활성
            await pg.evaluate("() => document.querySelector('[data-tab=\"tp-journal\"]').click()"); await pg.wait_for_timeout(700)
            await pg.evaluate("() => document.querySelector('#tpPatRows103 [data-pat=\"김○○\"]')?.click()"); await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.querySelector('[data-patact=\"schedule\"]').click()"); await pg.wait_for_timeout(400)
            m11a = await pg.evaluate("""() => ({open: document.getElementById('tpPat103').classList.contains('is-open'), date: document.querySelector('#tpPatSchedDates103 .date-chip.is-on')?.getAttribute('data-tpd')||'', time: document.querySelector('#tpPatSchedSlots103 .slot.is-on')?.getAttribute('data-tpt')||'', dis: document.getElementById('tpPatSchedSave103').disabled})""")
            chk('M11 일정 변경 — 기본일이 오늘이 아닌 원래 예약일 · 시간 미선택 · 변경 버튼 비활성',
                m11a['open'] and m11a['date'] and m11a['date'] != _today_kst and m11a['time'] == '' and m11a['dis'], [m11a, _today_kst])
            await pg.evaluate("() => document.querySelector('#tpPatSchedSlots103 [data-tpt=\"10:30\"]').click()"); await pg.wait_for_timeout(250)
            m11b = await pg.evaluate("() => ({dis: document.getElementById('tpPatSchedSave103').disabled})")
            chk('M11b 날짜·시간 선택 후 변경 버튼 활성', not m11b['dis'], m11b)
            await pg.evaluate("() => document.getElementById('tpPat103').classList.remove('is-open')")
            chk('M13 v188 테스트 페이지 오류 누적 0', not merr, merr[:3])
            await ctx.close()

            # M12 360/390px — 선생님 모드 전수 클릭 · 콘솔 오류 0 · 가로 넘침 0
            for w_, h_ in [(390, 844), (360, 640)]:
                c2, p2, me2 = await go_teacher(w_, h_)
                ov = []
                for sel in ['tp-home', 'tp-schedule', 'tp-journal', 'tp-settle', 'tp-mypage']:
                    await p2.evaluate(f"() => document.querySelector('[data-tab=\"{sel}\"]').click()"); await p2.wait_for_timeout(500)
                    sw = await p2.evaluate("() => document.documentElement.scrollWidth")
                    if sw > w_ + 1: ov.append((sel, sw))
                    if sel == 'tp-home':
                        for seg in ['tphome:req', 'tphome:week', 'tphome:today']:
                            await p2.evaluate(f"() => document.querySelector('[data-s88=\"{seg}\"]')?.click()"); await p2.wait_for_timeout(250)
                    if sel == 'tp-schedule':
                        await p2.evaluate("() => document.querySelector('[data-cal-day$=\"-28\"]')?.click()"); await p2.wait_for_timeout(300)
                    if sel == 'tp-journal':
                        await p2.evaluate("() => document.querySelector('#tpPatRows103 [data-pat=\"김○○\"]')?.click()"); await p2.wait_for_timeout(400)
                        await p2.evaluate("() => document.querySelector('[data-patact=\"message\"]')?.click()"); await p2.wait_for_timeout(400)
                        await p2.evaluate("() => document.querySelector('[data-chat-close]')?.click()"); await p2.wait_for_timeout(200)
                        await p2.evaluate("() => document.getElementById('tpPatBack103')?.click()"); await p2.wait_for_timeout(200)
                chk(f'M12 선생님 모드 전수 클릭 {w_}px — 콘솔/페이지 오류 0 · 가로 넘침 0', not me2 and not ov, [me2[:3], ov])
                await c2.close()

            # ---------- N. v188 관리자 모드 P0·P1 전수 (demo) ----------
            chk('N0 v188 정적 — 서류 5종(배상책임보험)·반려 모달·일정 변경 모달·요금 확인 모달·등급 확인 모달·지역 경고·단일 집계·±70,000 가드·마스킹',
                '배상책임보험 확인서' in atpl and 'function appRegionInfo188' in atpl and 'function adminCounts188' in atpl
                and 'function adminOpsTotal188' in atpl and 'function as81AdjLimit188' in atpl and 'function feeEval188' in atpl
                and 'function settleCsv188' in atpl and 'function openAdmGradeConfirm188' in atpl and 'function openAdmResched188' in atpl
                and 'function confirmAdmReject188' in atpl and 'function syncAdminNoticeBtn188' in atpl and '이(가)' in atpl
                and all(x in ops and x in demo for x in ['id="admResched188"', 'id="admReject188"', 'id="admFeeConfirm188"', 'id="admGradeConfirm188"', '배상책임보험 확인서', 'function settleCsv188']))

            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); nerr = []
            pg.on('pageerror', lambda e: nerr.append('pageerror:' + str(e)))
            pg.on('console', lambda m: nerr.append('console:' + m.text) if m.type == 'error' else None)
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'demo.html?intro=0&gate=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(1100)
            await pg.click('#demo156Bar [data-dm156-role="admin"]'); await pg.wait_for_timeout(900)

            # N1 관리자 진입 착지 = '오늘' (지난번 '더보기' 기억 무시)
            n1a = await pg.evaluate("() => ({seg: window.__ttSeg88.current('admin'), tab: window.__ttokttokAdm104 && window.__ttokttokAdm104.tab})")
            await pg.evaluate("() => document.querySelector('#adminSeg88 [data-s88=\"admin:tools\"]').click()"); await pg.wait_for_timeout(450)
            await pg.evaluate("() => window.__demo156.applyRole('customer')"); await pg.wait_for_timeout(450)
            await pg.evaluate("() => window.__demo156.applyRole('admin')"); await pg.wait_for_timeout(650)
            n1b = await pg.evaluate("() => ({seg: window.__ttSeg88.current('admin'), tab: window.__ttokttokAdm104 && window.__ttokttokAdm104.tab, first: document.getElementById('a104First').innerText.replace(/\\s+/g,' ').slice(0,60)})")
            chk('N1 관리자 진입 착지 — 더보기로 기억돼 있어도 다시 들어오면 오늘 탭', n1a['seg'] == 'today' and n1a['tab'] == 'today' and n1b['seg'] == 'today' and n1b['tab'] == 'today' and n1b['first'].startswith('오늘 방문'), [n1a, n1b])

            # N2 배지·요약 카드 단일 집계
            n2 = await pg.evaluate("""() => {
              const c = window.__ttokttokCounts188();
              const badge = (k) => { const e = document.querySelector('[data-badge="admin:' + k + '"]'); return e && !e.hidden ? Number(e.textContent) : 0; };
              const cards = [...document.querySelectorAll('#a104First .a104-card')].map(b => [b.getAttribute('data-a104-open'), b.innerText.replace(/\\s+/g,' ')]);
              return {c, today: badge('today'), sched: badge('sched'), cs: badge('cs'), cards, kpi: document.getElementById('a104Kpi').innerText.replace(/\\s+/g,' ')};
            }""")
            chk('N2 배지 = 단일 집계(adminCounts188) — 오늘 배지=처리할 일+예약 접수 · 배정 배지=배정 대기(0) · 상담 배지=미답변+승인대기',
                n2['today'] == n2['c']['today'] and n2['today'] == n2['c']['ops'] + n2['c']['received'] and n2['sched'] == n2['c']['sched'] and n2['sched'] == 0
                and n2['cs'] == n2['c']['cs'] and any(k == 'ops' and '처리할 일' in t and str(n2['c']['ops']) + '건' in t.replace(' ', '') for k, t in n2['cards'])
                and '처리할 일 ' + str(n2['c']['ops']) in n2['kpi'], n2)

            # N3 요약 카드·KPI 클릭 → 해당 목록 이동
            await pg.evaluate("() => document.querySelector('#a104First [data-a104-kpi=\"ops\"]').click()"); await pg.wait_for_timeout(500)
            n3 = await pg.evaluate("() => ({open: document.getElementById('screen-admin').classList.contains('adm104-open'), title: document.getElementById('admDetail104Title').innerText, cnt: document.getElementById('admDetail104Count').innerText, vis: !document.getElementById('adminOpsSec').classList.contains('a104-hide')})")
            chk('N3 요약 카드·KPI 클릭 → 해당 목록(처리할 일) 상세로 이동', n3['open'] and n3['title'] == '오늘 처리할 일' and n3['vis'] and n3['cnt'] == str(n2['c']['ops']) + '건', n3)
            await pg.evaluate("() => document.querySelector('[data-adm104-close]').click()"); await pg.wait_for_timeout(400)

            # N4 방문일 미래 → 방문 완료·노쇼 버튼 비활성 + 사유 (일정 변경 전에 확인)
            n4 = await pg.evaluate("""() => ({
              btns: [...document.querySelectorAll('#adminResvQueue [data-admin-resv-to]')].map(b => b.getAttribute('data-admin-resv-to') + ':' + b.disabled),
              blocked: [...document.querySelectorAll('#adminResvQueue [data-adm188-blocked]')].map(b => b.getAttribute('data-admin-resv-to')),
              why: [...document.querySelectorAll('#adminResvQueue [data-adm188-why]')].map(x => x.innerText)
            })""")
            chk('N4 미래 방문(12.28) — 방문 완료·노쇼 버튼 비활성 + 방문일 전 처리 불가 사유 안내', 'completed:true' in n4['btns'] and 'no_show:true' in n4['btns']
                and set(n4['blocked']) == {'completed', 'no_show'} and any('방문일' in w and '전에는' in w for w in n4['why']), n4)

            # N5 일정 변경 — 1클릭 즉시 확정 금지: 모달 + 알림 미리보기 후 확정
            await pg.evaluate("() => document.querySelector('#adminResvQueue [data-admin-resv-to=\"rescheduled\"]').click()"); await pg.wait_for_timeout(550)
            n5a = await pg.evaluate("() => ({open: document.getElementById('admResched188').classList.contains('is-open'), dis: document.getElementById('admReschedConfirm188').disabled, cur: document.getElementById('admReschedCur188').innerText, prev: document.getElementById('admReschedPreview188').innerText.replace(/\\s+/g,' '), b: (JSON.parse(localStorage.getItem('ttokttok_account_v3')||'{}').bookings||[]).filter(x=>x.no==='TT-261021-7302').map(x=>x.status)[0]})")
            chk('N5 일정 변경 클릭 — 즉시 확정 아님: 새 일시 모달 열림 · 확인 비활성 · 예약 상태 그대로(confirmed)', n5a['open'] and n5a['dis'] and 'TT-261021-7302' in n5a['cur'] and n5a['b'] == 'confirmed', n5a)
            await pg.fill('#admReschedDate188', '2026-12-30'); await pg.select_option('#admReschedTime188', '14:00'); await pg.wait_for_timeout(400)
            n5b = await pg.evaluate("() => ({dis: document.getElementById('admReschedConfirm188').disabled, prev: document.getElementById('admReschedPreview188').innerText.replace(/\\s+/g,' ')})")
            chk('N5b 새 일시 선택 — 고객·선생님 알림 미리보기(12.30 (수) 14:00 · 중복 요일 0) · 확인 버튼 활성', (not n5b['dis']) and '방문 일정이 변경됐어요' in n5b['prev'] and '고객이 일정을 변경했어요' in n5b['prev']
                and '12.30 (수) 14:00' in n5b['prev'] and '12.30 (수) (수)' not in n5b['prev'], n5b)
            await pg.evaluate("() => document.getElementById('admReschedConfirm188').click()"); await pg.wait_for_timeout(650)
            n5c = await pg.evaluate("""() => ({open: document.getElementById('admResched188').classList.contains('is-open'), res: window.__ttResched188,
              b: (JSON.parse(localStorage.getItem('ttokttok_account_v3')||'{}').bookings||[]).filter(x=>x.no==='TT-261021-7302').map(x=>[x.status, x.dateIso, x.time])[0],
              hist: (JSON.parse(localStorage.getItem('ttokttok_account_v3')||'{}').bookings||[]).filter(x=>x.no==='TT-261021-7302').map(x=>(x.statusHistory||[]).slice(-1)[0]&&(x.statusHistory||[]).slice(-1)[0].reason)[0]})""")
            chk('N5c 일정 변경 확정 — 12.30 14:00 · 일정 변경됨(rescheduled) 저장 · 이력에 변경 전→후', (not n5c['open']) and n5c['res'] and n5c['res']['ok'] and n5c['b'] == ['rescheduled', '2026-12-30', '14:00']
                and n5c['hist'] and '12.28' in n5c['hist'] and '12.30' in n5c['hist'], n5c)

            # N6 1:1 상담 — 답변 1건 이상만 완료 · 접수 상태에서 완료 자동문구 0 · 헤더/목록 건수 일치
            await pg.evaluate("() => document.querySelector('#adminSeg88 [data-s88=\"admin:cs\"]').click()"); await pg.wait_for_timeout(600)
            tid = await pg.evaluate("() => window.__ttokttokCS87.create({topic:'문의', kind:'inquiry', text:'문의드립니다'}).id")
            await pg.evaluate("() => window.__ttSeg87.show('cs')"); await pg.wait_for_timeout(400)
            n6a = await pg.evaluate("""(tid) => { const r = [...document.querySelectorAll('#adminCsList87 .cs87-admin-row')].find(x => x.innerText.includes(tid)); const c = window.__ttokttokCounts188();
              return {row: r ? [...r.querySelectorAll('[data-cs-status]')].map(b => b.getAttribute('data-cs-status') + ':' + b.disabled) : null, done: window.__ttokttokCS87.status(tid, 'done'), csAll: c.csAll, threads: window.__ttokttokCS87.threads().length, detail: document.getElementById('admDetail104Count').innerText}; }""", tid)
            chk('N6 접수(답변 0건) 상담 — 완료 버튼 비활성 · 완료 전이 차단 · 헤더/목록 건수 단일 출처(csAll=스레드 수)', n6a['row'] and 'done:true' in n6a['row'] and n6a['done'] is None and n6a['csAll'] == n6a['threads'], n6a)
            await pg.evaluate("(tid) => window.__ttokttokCS87.open({as:'admin', view:'thread', id:tid})", tid); await pg.wait_for_timeout(550)
            n6b = await pg.evaluate("() => ({dis: [...document.querySelectorAll('#csSheetBody [data-cs-status]')].filter(b=>b.getAttribute('data-cs-status')==='done')[0].disabled, note: (document.querySelector('#csSheetBody [data-cs-done-block188]')||{}).innerText||'', log: document.getElementById('csLog87').innerText})")
            chk('N6b 스레드 — 완료 버튼 비활성 + 사유 문구 · 접수 상태에 "상담이 완료됐어요" 0', n6b['dis'] and '답변을 1건 이상' in n6b['note'] and '상담이 완료됐어요' not in n6b['log'], n6b)
            await pg.fill('#csInput87', '안녕하세요 답변드려요'); await pg.wait_for_timeout(120)
            await pg.evaluate("() => document.getElementById('csForm87').dispatchEvent(new Event('submit', {bubbles:true, cancelable:true}))"); await pg.wait_for_timeout(450)
            n6c = await pg.evaluate("() => [...document.querySelectorAll('#csSheetBody [data-cs-status]')].filter(b=>b.getAttribute('data-cs-status')==='done')[0].disabled")
            await pg.evaluate("() => [...document.querySelectorAll('#csSheetBody [data-cs-status]')].find(b=>b.getAttribute('data-cs-status')==='done').click()"); await pg.wait_for_timeout(450)
            n6d = await pg.evaluate("(tid) => { const t = window.__ttokttokCS87.threads().find(x => x.id === tid); return {status: t.status, sys: t.messages.filter(m => m.from === 'system').map(m => m.text).join(' | ')}; }", tid)
            await pg.evaluate("() => [...document.querySelectorAll('#csSheetBody [data-cs-status]')].find(b=>b.getAttribute('data-cs-status')==='open').click()"); await pg.wait_for_timeout(450)
            n6e = await pg.evaluate("(tid) => { const t = window.__ttokttokCS87.threads().find(x => x.id === tid); return {status: t.status, hasDone: t.messages.some(m => /상담이 완료됐어요/.test(m.text)), log: document.getElementById('csLog87').innerText}; }", tid)
            chk('N6c~e 답변 후 완료 가능 → 완료 문구 1회 · 다시 접수로 바꾸면 완료 문구 제거', (not n6c) and n6d['status'] == 'done' and '상담이 완료됐어요' in n6d['sys'] and n6e['status'] == 'open' and (not n6e['hasDone']) and '상담이 완료됐어요' not in n6e['log'], [n6c, n6d, n6e])
            await pg.evaluate("() => window.__ttokttokCS87.open({view:'list'})"); await pg.wait_for_timeout(300)
            await pg.evaluate("() => document.querySelector('#csSheet [data-cs-close]')?.click()"); await pg.wait_for_timeout(300)

            # N7 문자·알림 — 내부 식별자 기본 마스킹 · 상세 보기 토글 · {address} 치환 · 이중 호칭 제거
            await pg.evaluate("() => document.querySelector('#adminSeg88 [data-s88=\"admin:tools\"]').click()"); await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.querySelector('#a104First [data-a104-open=\"talk-alert\"]').click()"); await pg.wait_for_timeout(650)
            n7a = await pg.evaluate("""() => { const root = document.getElementById('adminSms104'); const t = root.innerText; return {pfid: t.includes('KA01PF2612160125465117VIwgdYkvP3'), code: t.includes('AHixdUlxeT'), addr: t.includes('{address}'), dbl: document.body.innerText.includes('선생님 님'), name: t.includes('이하늘 선생님이 메시지를 보냈어요'), msg: (document.getElementById('sms104Templates').innerText.match(/방문 전날 안내\\(고객\\)[^가-힣]{0,10}([^\\n]{0,80})/) || [])[1] || '', masked: t.includes('••••'), server: t.includes('49-247-132-133') || t.includes('49.247.132.133')}; }""")
            chk('N7 문자·알림 기본 — 발신프로필 ID·템플릿 코드·서버 주소 마스킹 · {address} 치환 · "이하늘 선생님 님" 이중 호칭 0 · "이하늘 선생님이" 표기', (not n7a['pfid']) and (not n7a['code']) and (not n7a['addr']) and (not n7a['dbl']) and n7a['name'] and n7a['masked'] and (not n7a['server']), n7a)
            n7b = await pg.evaluate("() => ({tpl: document.getElementById('sms104Templates').innerText.replace(/\\s+/g,' ')})")
            chk('N7b 방문 전날 안내 미리보기 — 샘플 주소로 치환({address} 0)', '야당동 123-4' in n7b['tpl'] and '{address}' not in n7b['tpl'], n7b['tpl'][:300])
            await pg.evaluate("() => document.getElementById('sms104Detail188').click()"); await pg.wait_for_timeout(400)
            n7c = await pg.evaluate("() => ({pfid: document.getElementById('adminSms104').innerText.includes('KA01PF2612160125465117VIwgdYkvP3'), code: document.getElementById('adminSms104').innerText.includes('AHixdUlxeT'), btn: document.getElementById('sms104Detail188').innerText})")
            chk('N7c 상세 보기 켜면 발신프로필·템플릿 코드 전체 노출 · 버튼 "식별자 숨기기"', n7c['pfid'] and n7c['code'] and n7c['btn'] == '식별자 숨기기', n7c)
            await pg.evaluate("() => document.getElementById('sms104Detail188').click()"); await pg.wait_for_timeout(300)
            await pg.evaluate("() => document.querySelector('[data-adm104-close]').click()"); await pg.wait_for_timeout(400)

            # N8 심사 상세 — 서류 5종(배상책임보험)·지역 밖 경고 칩·경과일/처리 기한·승인 비활성→5종 확인 후 활성
            await pg.evaluate("() => document.querySelector('#adminSeg88 [data-s88=\"admin:today\"]').click()"); await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.querySelector('#a104First [data-a104-open=\"ops\"]')?.click()"); await pg.wait_for_timeout(450)
            await pg.evaluate("() => document.querySelector('[data-adm104-close]')?.click()"); await pg.wait_for_timeout(350)
            n8a = await pg.evaluate("""() => { const b=[...document.querySelectorAll('button')].find(x=>x.innerText.trim()==='배정'); if(b) b.click(); return true; }"""); await pg.wait_for_timeout(500)
            n8b = await pg.evaluate("""() => ({
              chips: [...document.querySelectorAll('#adminQueue .admin-card')].map(c => [c.getAttribute('data-app-region-code'), (c.querySelector('[data-app-region188]')||{}).innerText||'', c.innerText.replace(/\\s+/g,' ').slice(0,140)]),
              verified: document.getElementById('adminQueue').innerText.includes('배상책임보험'),
              docsN: document.getElementById('adminQueue').innerText.match(/5종/g) ? true : false
            })""")
            chk('N8 심사 대기 카드 — 신청 지역 서비스 지역 밖(성남·부산) 경고 칩 · 접수 경과일/처리 기한 · 서류 5종 표기',
                all(c[0] == 'out' and '서비스 지역 밖' in c[1] for c in n8b['chips']) and len(n8b['chips']) == 2 and any('경과' in c[2] and '처리 기한' in c[2] for c in n8b['chips']) and n8b['docsN'], n8b)
            await pg.evaluate("() => document.querySelector('[data-app-open=\"adm-2\"]').click()"); await pg.wait_for_timeout(550)
            n8c = await pg.evaluate("""() => ({docs: [...document.querySelectorAll('#appSheetBody .admin-doc')].map(x => x.innerText.replace(/\\s+/g,' ').trim()), docN: (document.querySelector('#appSheetBody .row:last-child')||{}).innerText||'', dis: document.querySelector('[data-admin-approve=\"adm-2\"]').disabled, info: (document.querySelector('#appSheetBody [data-app-date188]')||{}).innerText||'', reg: (document.querySelector('#appSheetBody [data-app-region188]')||{}).innerText||'', rejectBtn: !!document.querySelector('[data-admin-reject188=\"adm-2\"]')})""")
            chk('N8b 지원서 상세 — 서류 5종(배상책임보험 확인서 포함) · 승인 버튼 비활성(전체 확인 전) · 반려 버튼 · 접수 경과일/처리 기한', len(n8c['docs']) == 5 and any('배상책임보험' in d for d in n8c['docs']) and '0/5 확인' in n8c['docN']
                and n8c['dis'] and n8c['rejectBtn'] and '경과' in n8c['info'] and '처리 기한' in n8c['info'] and '서비스 지역 밖' in n8c['reg'], n8c)
            await pg.evaluate("() => document.querySelector('[data-admin-doc-all=\"adm-2\"]').click()"); await pg.wait_for_timeout(550)
            n8d = await pg.evaluate("() => ({dis: document.querySelector('[data-admin-approve=\"adm-2\"]').disabled})")
            chk('N8c 서류 5종 전체 확인 → 승인 버튼 활성', not n8d['dis'], n8d)

            # N9 반려 동선 — 사유 선택 모달 → 확정 시 심사 대기에서 제거 · 반려 이력
            await pg.evaluate("() => document.querySelector('[data-admin-reject188=\"adm-2\"]').click()"); await pg.wait_for_timeout(450)
            n9a = await pg.evaluate("() => ({open: document.getElementById('admReject188').classList.contains('is-open'), dis: document.getElementById('admRejectConfirm188').disabled})")
            await pg.evaluate("() => document.querySelector('[data-adm-reject-reason188=\"자격·면허 확인 불가\"]').click()"); await pg.wait_for_timeout(250)
            n9b = await pg.evaluate("() => ({dis: document.getElementById('admRejectConfirm188').disabled})")
            await pg.evaluate("() => document.getElementById('admRejectConfirm188').click()"); await pg.wait_for_timeout(550)
            n9c = await pg.evaluate("""() => ({apps: [...document.querySelectorAll('#adminQueue .admin-card')].map(c => c.getAttribute('data-app')), hook: window.__ttokttokReject188, recent: document.getElementById('adminRecent').innerText.replace(/\\s+/g,' ').slice(0,120)})""")
            chk('N9 반려 모달 — 사유 선택 전 비활성 → 확정 시 심사 대기에서 제거 · 반려 이력', n9a['open'] and n9a['dis'] and (not n9b['dis']) and n9c['apps'] == ['adm-1'] and n9c['hook'] and n9c['hook']['ok'] and '반려' in n9c['recent'], [n9a, n9b, n9c])
            await pg.evaluate("() => document.querySelector('[data-app-close]')?.click()"); await pg.wait_for_timeout(250)

            # N10 공지 발송 — 빈 제목/내용 비활성
            await pg.evaluate("() => document.querySelector('#adminSeg88 [data-s88=\"admin:tools\"]').click()"); await pg.wait_for_timeout(450)
            await pg.evaluate("() => document.querySelector('#a104First [data-a104-open=\"notice\"]').click()"); await pg.wait_for_timeout(550)
            n10a = await pg.evaluate("() => ({dis: document.getElementById('adminNoticeSend').disabled})")
            await pg.fill('#adminNoticeTitle', '12월 안내'); await pg.wait_for_timeout(250)
            n10b = await pg.evaluate("() => ({dis: document.getElementById('adminNoticeSend').disabled})")
            await pg.fill('#adminNoticeBody', '방문 일정을 확인해 주세요.'); await pg.wait_for_timeout(250)
            n10c = await pg.evaluate("() => ({dis: document.getElementById('adminNoticeSend').disabled})")
            await pg.fill('#adminNoticeTitle', ''); await pg.wait_for_timeout(250)
            n10d = await pg.evaluate("() => ({dis: document.getElementById('adminNoticeSend').disabled})")
            chk('N10 공지 발송 — 빈 제목/빈 내용이면 보내기 비활성 · 둘 다 채우면 활성', n10a['dis'] and n10b['dis'] and (not n10c['dis']) and n10d['dis'], [n10a, n10b, n10c, n10d])
            await pg.evaluate("() => document.querySelector('[data-adm104-close]').click()"); await pg.wait_for_timeout(350)

            # N11 정산 원장 — 선생님별 합계 · 원천징수 3.3% · CSV 내보내기
            await pg.evaluate("() => document.querySelector('#adminSeg88 [data-s88=\"admin:settle\"]').click()"); await pg.wait_for_timeout(450)
            await pg.evaluate("() => document.querySelector('#a104First [data-a104-open=\"due\"]').click()"); await pg.wait_for_timeout(650)
            n11a = await pg.evaluate("""() => ({sum: (document.getElementById('as81Summary188')||{}).innerText?.replace(/\\s+/g,' ')||'', hook: window.__ttSettleSum188, btn: !!document.getElementById('as81Csv188')})""")
            await pg.evaluate("() => document.getElementById('as81Csv188').click()"); await pg.wait_for_timeout(450)
            n11b = await pg.evaluate("""() => { const c = window.__ttSettleCsv188; return c ? {name: c.name, rows: c.rows, cols: c.cols, head: c.text.split('\\r\\n')[0], total: c.total} : null; }""")
            chk('N11 정산 원장 — 선생님별 합계 · 원천징수 3.3% 계산(세전→세금→실지급) · CSV 내보내기(12열 · 합계행)',
                '선생님별 합계' in n11a['sum'] and '원천징수 3.3%' in n11a['sum'] and n11a['hook'] and n11a['hook']['total']['tax'] == round(n11a['hook']['total']['pre'] * 0.033)
                and n11a['hook']['total']['net'] == n11a['hook']['total']['pre'] - n11a['hook']['total']['tax'] and n11a['btn']
                and n11b and n11b['cols'] == 12 and n11b['rows'] == 25 and '원천징수3.3%' in n11b['head'] and n11b['name'].startswith('똑똑쌤_정산원장_') and n11b['name'].endswith('.csv'), [n11a, n11b])

            # N12 정산 조정 금액 — ±70,000 초과 오류+비활성 · 0원/비숫자 가드
            await pg.fill('#as81AdjAmt', '99999'); await pg.wait_for_timeout(300)
            n12a = await pg.evaluate("() => ({dis: document.getElementById('as81AdjSave').disabled, err: document.getElementById('as81AdjErr188').innerText})")
            await pg.fill('#as81AdjAmt', '0'); await pg.wait_for_timeout(250)
            n12b = await pg.evaluate("() => ({dis: document.getElementById('as81AdjSave').disabled, err: document.getElementById('as81AdjErr188').innerText})")
            await pg.fill('#as81AdjAmt', '70000'); await pg.wait_for_timeout(250)
            n12c = await pg.evaluate("() => ({dis: document.getElementById('as81AdjSave').disabled})")
            n12d = await pg.evaluate("() => { const el=document.getElementById('as81AdjAmt'); el.value='abc'; el.dispatchEvent(new Event('input',{bubbles:true})); return {dis: document.getElementById('as81AdjSave').disabled, err: document.getElementById('as81AdjErr188').innerText}; }")
            chk('N12 정산 조정 — ±70,000 초과 오류+비활성 · 0원/비숫자 가드 · 경계 70,000 활성', n12a['dis'] and '70,000' in n12a['err'] and n12b['dis'] and '0원' in n12b['err'] and (not n12c['dis']) and n12d['dis'], [n12a, n12b, n12c, n12d])
            await pg.evaluate("() => document.querySelector('[data-adm104-close]').click()"); await pg.wait_for_timeout(350)

            # N13 요금 파라미터 — 0원 이하 차단 · ±20% 초과 경고 모달(전/후 비교·영향 범위) · 적용 시작일 · 변경 이력
            await pg.evaluate("() => document.querySelector('#adminSeg88 [data-s88=\"admin:tools\"]').click()"); await pg.wait_for_timeout(450)
            await pg.evaluate("() => document.querySelector('#a104First [data-a104-open=\"fee\"]').click()"); await pg.wait_for_timeout(600)
            n13a = await pg.evaluate("""() => ({start: document.getElementById('afStart188') && document.getElementById('afStart188').value, baseline: window.__ttokttokFees80.config().passes.p1.price})""")
            await pg.fill('#afP1', '-1000'); await pg.wait_for_timeout(300)
            n13b = await pg.evaluate("() => ({dis: document.getElementById('afSave80').disabled, err: document.getElementById('afErr188').innerText})")
            await pg.fill('#afP1', '0'); await pg.wait_for_timeout(250)
            n13c = await pg.evaluate("() => ({dis: document.getElementById('afSave80').disabled, err: document.getElementById('afErr188').innerText})")
            await pg.fill('#afP1', '120000'); await pg.wait_for_timeout(250)
            n13d = await pg.evaluate("() => ({dis: document.getElementById('afSave80').disabled, savedYet: window.__ttokttokFees80.config().passes.p1.price})")
            await pg.evaluate("() => document.getElementById('afSave80').click()"); await pg.wait_for_timeout(500)
            n13e = await pg.evaluate("""() => ({open: document.getElementById('admFeeConfirm188').classList.contains('is-open'), cmp: document.getElementById('admFeeCmp188').innerText.replace(/\\s+/g,' '), imp: document.getElementById('admFeeImpact188').innerText.replace(/\\s+/g,' '), saved: window.__ttokttokFees80.config().passes.p1.price})""")
            chk('N13 요금 파라미터 — 0원 이하(음수·0) 오류+저장 비활성 · ±20% 초과 시 즉시 저장 대신 경고 모달(전/후 비교·기존 회차권 유지·적용 시작일)',
                bool(n13a['start']) and n13b['dis'] and '0원보다' in n13b['err'] and n13c['dis'] and (not n13d['dis']) and n13d['savedYet'] == 90000
                and n13e['open'] and '90000 → 120000원' in n13e['cmp'].replace(',', '') and '+33.3%' in n13e['cmp'] and '기존 가격·수당을 그대로 유지' in n13e['imp'] and n13a['start'] in n13e['imp'] and n13e['saved'] == 90000,
                [n13a, n13b, n13c, n13d, n13e])
            await pg.evaluate("() => document.getElementById('admFeeConfirmOk188').click()"); await pg.wait_for_timeout(600)
            n13f = await pg.evaluate("""() => { const h = JSON.parse(localStorage.getItem('ttokttok_fees_history_v1')||'[]'); return {p1: window.__ttokttokFees80.config().passes.p1.price, saved: window.__ttFeeSaved188, row: h[0] ? [h[0].reason, h[0].startDate, h[0].after.passes.p1.price] : null, hist: document.getElementById('adminFeeHist80').innerText.replace(/\\s+/g,' ').slice(0,200)}; }""")
            chk('N13b 경고 확인 후 적용 — 새 요금 저장 · 변경 이력에 적용 시작일·전/후 금액 기록', n13f['p1'] == 120000 and n13f['saved'] and n13f['saved']['startDate'] == n13a['start'] and n13f['row'] and n13f['row'][1] == n13a['start'] and '90,000 → 120,000' in n13f['hist'], n13f)
            await pg.evaluate("() => document.querySelector('[data-adm104-close]').click()"); await pg.wait_for_timeout(350)

            # N14 등급 부여 — 마스터 기준 안내 + 확인 모달
            await pg.evaluate("() => document.querySelector('#adminSeg88 [data-s88=\"admin:tools\"]').click()"); await pg.wait_for_timeout(450)
            await pg.evaluate("() => document.querySelector('#a104First [data-a104-open=\"grade\"]').click()"); await pg.wait_for_timeout(600)
            gids = await pg.evaluate("() => [...document.querySelectorAll('[data-ag82-grade]')].map(s => s.getAttribute('data-ag82-grade'))")
            gid = gids[0]
            n14a = await pg.evaluate("() => ({crit: (document.querySelector('[data-grade-criteria188]')||{}).innerText||''})")
            await pg.evaluate("(id) => { const sel = document.querySelector('[data-ag82-grade=\"' + id + '\"]'); sel.value = 'master'; document.querySelector('[data-ag82-save=\"' + id + '\"]').click(); }", gid); await pg.wait_for_timeout(450)
            n14b = await pg.evaluate("() => ({open: document.getElementById('admGradeConfirm188').classList.contains('is-open'), info: document.getElementById('admGradeInfo188').innerText.replace(/\\s+/g,' '), from: window.__ttGradeConfirm188 && window.__ttGradeConfirm188.from, gradeNow: window.__ttGrade82.of(document.querySelector('[data-ag82-grade]').getAttribute('data-ag82-grade')).grade})")
            await pg.evaluate("() => document.getElementById('admGradeConfirmOk188').click()"); await pg.wait_for_timeout(500)
            n14c = await pg.evaluate("(id) => ({grade: window.__ttGrade82.of(id).grade, hook: window.__ttokttokGrade82})", gid)
            chk('N14 마스터 등급 — 기준 안내 문구 · 선택 시 확인 모달(기준·기록·인센티브) → 확정 후에만 부여', '마스터 기준' in n14a['crit'] and n14b['open'] and '마스터 부여 기준' in n14b['info'] and '표준 평가·치료 교육 이수' in n14b['info']
                and '50,000원' in n14b['info'] and n14b['from'] != 'master' and n14b['gradeNow'] != 'master' and n14c['grade'] == 'master' and n14c['hook'] and n14c['hook']['saved'], [n14a, n14b, n14c])
            await pg.evaluate("() => window.__adm188Close && window.__adm188Close()")
            chk('N15 v188 관리자 모드 페이지 오류 0', not nerr, nerr[:5])
            await ctx.close()

            # N16 관리자 모드 360/390px 전수 클릭 — 콘솔/페이지 오류 0 · 가로 넘침 0
            for w_, h_ in [(390, 844), (360, 640)]:
                c3 = await new_ctx(b, state_init(), w_, h_); p3 = await c3.new_page(); ne3 = []
                p3.on('pageerror', lambda e: ne3.append('pageerror:' + str(e)))
                p3.on('console', lambda m: ne3.append('console:' + m.text) if m.type == 'error' else None)
                await p3.route(API + '/**', Api().handle)
                await p3.goto(BASE + 'demo.html?intro=0&gate=0', wait_until='domcontentloaded'); await p3.wait_for_timeout(1100)
                await p3.click('#demo156Bar [data-dm156-role="admin"]'); await p3.wait_for_timeout(800)
                ov3 = []
                for tb3 in ['today', 'sched', 'cs', 'settle', 'tools']:
                    await p3.evaluate("(t) => document.querySelector('#adminSeg88 [data-s88=\"admin:' + t + '\"]').click()", tb3); await p3.wait_for_timeout(500)
                    sw3 = await p3.evaluate("() => document.documentElement.scrollWidth")
                    if sw3 > w_ + 1: ov3.append((tb3, sw3))
                    keys3 = await p3.evaluate("() => [...document.querySelectorAll('#a104First [data-a104-open]')].map(x => x.getAttribute('data-a104-open'))")
                    for k3 in keys3:
                        await p3.evaluate("(k) => document.querySelector('#a104First [data-a104-open=\"' + k + '\"]').click()", k3); await p3.wait_for_timeout(300)
                        sw3b = await p3.evaluate("() => document.documentElement.scrollWidth")
                        if sw3b > w_ + 1: ov3.append((tb3 + ':' + k3, sw3b))
                        await p3.evaluate("() => document.querySelector('[data-adm104-close]').click()"); await p3.wait_for_timeout(200)
                await p3.evaluate("() => document.querySelector('#adminSeg88 [data-s88=\"admin:today\"]').click()"); await p3.wait_for_timeout(300)
                await p3.evaluate("() => document.querySelector('[data-app-open]')?.click()"); await p3.wait_for_timeout(400)
                sw3c = await p3.evaluate("() => document.documentElement.scrollWidth")
                if sw3c > w_ + 1: ov3.append(('appSheet', sw3c))
                await p3.evaluate("() => document.querySelector('[data-admin-reject188]')?.click()"); await p3.wait_for_timeout(350)
                sw3d = await p3.evaluate("() => document.documentElement.scrollWidth")
                if sw3d > w_ + 1: ov3.append(('rejectSheet', sw3d))
                await p3.evaluate("() => window.__adm188Close && window.__adm188Close()"); await p3.wait_for_timeout(200)
                chk(f'N16 관리자 모드 전수 클릭 {w_}px — 콘솔/페이지 오류 0 · 가로 넘침 0', (not ne3) and (not ov3), [ne3[:3], ov3])
                await c3.close()

            chk('G1 전체 페이지 오류 누적 0', not errs, errs[:3])
            await b.close()
    finally:
        srv.terminate()

    ok = sum(1 for _, c, _ in results if c)
    print(f'\n=== v188 검증: {ok}/{len(results)} PASS ===')
    if ok != len(results):
        sys.exit(1)

if __name__ == '__main__':
    asyncio.run(main())
