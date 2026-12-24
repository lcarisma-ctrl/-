#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""똑똑쌤 v182 검증 — 뮤즈 17개 차수(48건) 판정 중 실제 재현 수정분 + 핵심 회귀."""
import asyncio, json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8872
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
        if path == '/api/intake/booking': out = {'ok': True, 'id': 'BK-V182-1'}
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

async def main():
    # ---------- static ----------
    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    ops = open(os.path.join(ROOT, 'ops.html'), encoding='utf-8').read()
    demo = open(os.path.join(ROOT, 'demo.html'), encoding='utf-8').read()
    tpl = open(os.path.join(ROOT, 'src/v3/index.template.html'), encoding='utf-8').read()
    atpl = open(os.path.join(ROOT, 'src/app.template.html'), encoding='utf-8').read()
    chk('S1 index v182 마커', 'content="v182"' in idx and "version: 'v182'" in idx and 'content="v182"' in tpl)
    chk('S2 ops/demo v182 마커', all(m in ops for m in ['content="v182"', 'content="v182"'.replace('content','content')]) and 'ops v182' not in ops and '똑똑쌤 v182' in ops and '똑똑쌤 v182' in demo)
    chk('S3 토스트 z-index 1100', 'z-index:1100' in idx)
    chk('S4 aria-disabled 버튼 스타일', '.btn[aria-disabled="true"]' in idx)
    chk('S5 ops 글자 크기 이어받기 코드', 'ttokttok.fontScale' in atpl and "ttokttok_textsize_v1" in idx)

    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--no-sandbox'])

            # ---------- A. 딥링크 ----------
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); errs = []
            pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/records/logs', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
            a = await pg.evaluate("() => ({lock: !!document.getElementById('guestRecordsLock'), sched: !!document.getElementById('manageSchedulePane'), sel: document.getElementById('msegLogs')?.getAttribute('aria-selected'), logs: !!document.getElementById('manageLogsPane')})")
            chk('A1 #/records/logs 딥링크 → 기록 세그먼트', a['logs'] and a['sel'] == 'true' and a['lock'] and not a['sched'], a)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/records/schedule', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
            a = await pg.evaluate("() => ({sched: !!document.getElementById('manageSchedulePane'), sel: document.getElementById('msegSchedule')?.getAttribute('aria-selected')})")
            chk('A2 #/records/schedule 딥링크 → 일정', a['sched'] and a['sel'] == 'true', a)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/records?tab=logs', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
            a = await pg.evaluate("() => ({logs: !!document.getElementById('manageLogsPane'), sel: document.getElementById('msegLogs')?.getAttribute('aria-selected')})")
            chk('A3 #/records?tab=logs 딥링크 → 기록', a['logs'] and a['sel'] == 'true', a)
            # 세그먼트를 직접 바꾸면 딥링크 파라미터가 덮어쓰지 않는다
            await pg.evaluate("() => document.getElementById('msegSchedule').click()"); await pg.wait_for_timeout(500)
            a = await pg.evaluate("() => ({sched: !!document.getElementById('manageSchedulePane'), hash: location.hash})")
            chk('A4 딥링크 뒤 세그먼트 전환(일정) 유지', a['sched'] and a['hash'] == '#/records', a)
            await ctx.close()

            # ---------- B. 찾기 재진입 0명 · 빈 상태 상담 · 툴바 줄바꿈 · 필터 ----------
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
            await pg.evaluate("() => document.querySelector('[data-act=\"cond\"][data-cond=\"소아 재활\"]').click()"); await pg.wait_for_timeout(700)
            a = await pg.evaluate("() => ({cond: window.__ttokttok.state.find.cond, count: document.querySelector('.result-count')?.innerText, consultBtn: !!document.querySelector('[data-act=\"toconsult\"]')})")
            chk('B1 홈 분야(소아 재활)→찾기: 분야 유지 + 0명 + 상담 버튼', a['cond'] == '소아 재활' and '0명' in a['count'] and a['consultBtn'], a)
            await pg.evaluate("() => document.querySelector('#tabbar [data-tab=\"home\"]').click()"); await pg.wait_for_timeout(500)
            await pg.evaluate("() => document.querySelector('#tabbar [data-tab=\"find\"]').click()"); await pg.wait_for_timeout(600)
            a = await pg.evaluate("() => ({cond: window.__ttokttok.state.find.cond, region: window.__ttokttok.state.find.region, count: document.querySelector('.result-count')?.innerText, cards: document.querySelectorAll('.tcard').length})")
            chk('B2 다른 탭→찾기 재진입: 이전 분야 초기화로 0명 진입 안 함', a['cond'] == '전체' and a['region'] == 'all' and a['cards'] == 4, a)
            # 툴바 줄바꿈: 요일 필터 적용 후 초기화 버튼이 떠도 선생님 N명 한 줄
            await pg.evaluate("() => document.querySelector('[data-act=\"filter\"]').click()"); await pg.wait_for_timeout(400)
            fg = await pg.evaluate("() => [...document.querySelectorAll('.flabel')].map(x=>x.innerText)")
            chk('B3 필터 시트: 심사 중엔 성별·경력 숨김(가능 요일/선호 시간대만)', fg == ['가능 요일', '선호 시간대'] or all('성별' not in x and '경력' not in x for x in fg), fg)
            # 필터 드래프트: 고르고 X로 닫으면 미적용
            await pg.evaluate("() => { const c=[...document.querySelectorAll('[data-fkey=\"day\"]')].find(x=>x.dataset.fval==='월'); c.click(); }"); await pg.wait_for_timeout(150)
            await pg.evaluate("() => document.getElementById('sheetClose').click()"); await pg.wait_for_timeout(450)
            a = await pg.evaluate("() => ({day: window.__ttokttok.state.find.day, count: document.querySelector('.result-count')?.innerText, cards: document.querySelectorAll('.tcard').length})")
            chk('B4 필터 시트 닫기(X) = 미적용(초안만)', a['day'] == '전체' and a['cards'] == 4, a)
            await pg.evaluate("() => document.querySelector('[data-act=\"filter\"]').click()"); await pg.wait_for_timeout(400)
            await pg.evaluate("() => { const c=[...document.querySelectorAll('[data-fkey=\"day\"]')].find(x=>x.dataset.fval==='월'); c.click(); document.getElementById('filterApply').click(); }"); await pg.wait_for_timeout(600)
            a = await pg.evaluate("() => ({day: window.__ttokttok.state.find.day, chip: document.querySelector('.af-chip')?.innerText||'', count: document.querySelector('.result-count')?.innerText})")
            chk('B5 필터 적용 → 활성 필터 요약 칩 노출', a['day'] == '월' and '요일' in a['chip'] and '월' in a['chip'], a)
            await pg.evaluate("() => document.querySelector('.af-chip').click()"); await pg.wait_for_timeout(500)
            a = await pg.evaluate("() => ({day: window.__ttokttok.state.find.day, cards: document.querySelectorAll('.tcard').length})")
            chk('B6 요약 칩 클릭 → 해당 필터 해제', a['day'] == '전체' and a['cards'] == 4, a)
            # 적용 후 툴바 한 줄 여부 (390, 360)
            await pg.evaluate("() => document.querySelector('[data-act=\"filter\"]').click()"); await pg.wait_for_timeout(400)
            await pg.evaluate("() => { const c=[...document.querySelectorAll('[data-fkey=\"day\"]')].find(x=>x.dataset.fval==='월'); c.click(); document.getElementById('filterApply').click(); }"); await pg.wait_for_timeout(500)
            for w in (390, 360):
                await pg.set_viewport_size({'width': w, 'height': 844}); await pg.wait_for_timeout(300)
                rc = await pg.evaluate("() => { const e=document.querySelector('.result-count'); const r=e.getBoundingClientRect(); const lh=parseFloat(getComputedStyle(e).lineHeight)||22; return {h:Math.round(r.height), lh:Math.round(lh), text:e.innerText, sw:document.documentElement.scrollWidth}; }")
                chk(f'B7 찾기 툴바: 초기화 버튼 있어도 선생님 N명 한 줄({w})', rc['h'] <= rc['lh'] + 4 and rc['sw'] <= w, rc)
            await pg.set_viewport_size({'width': 390, 'height': 844})
            # 거리순 막다른 길: 위치 거부 시 시트 안 안내
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
            await pg.evaluate("() => document.querySelector('[data-act=\"sort\"]').click()"); await pg.wait_for_timeout(400)
            await pg.evaluate("() => document.querySelector('[data-sort=\"distance\"]').click()"); await pg.wait_for_timeout(1200)
            a = await pg.evaluate("() => { const n=document.getElementById('sortGeoNote'); return {hidden: n?n.hidden:null, text: n?n.innerText:'', sheetOpen: document.getElementById('sheetWrap').classList.contains('on')}; }")
            chk('B8 거리순: 위치 없음 → 정렬 시트 안에 이유 안내', a['sheetOpen'] and a['hidden'] is False and '위치' in a['text'], a)
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
            # 검색 매칭 근거: '무릎' → 카드에 검색 일치 표시
            await pg.fill('#findQ', '무릎'); await pg.wait_for_timeout(600)
            a = await pg.evaluate("() => ({n: document.querySelectorAll('.tcard').length, why: document.querySelector('.search-why')?.innerText||''})")
            chk('B9 검색어 키워드 매칭 근거 카드에 표시', a['n'] >= 1 and '무릎' in a['why'], a)
            # 찜 심사 중 가드
            await pg.fill('#findQ', ''); await pg.wait_for_timeout(500)
            h = await pg.evaluate("() => { const hb=document.querySelector('.heart'); return {dis: hb?.getAttribute('aria-disabled'), pr: hb?.getAttribute('aria-pressed')}; }")
            await pg.evaluate("() => document.querySelector('.heart').click()"); await pg.wait_for_timeout(400)
            a = await pg.evaluate("() => ({size: [...window.__ttokttok.state.favs].length, toast: document.getElementById('toast').innerText})")
            chk('B10 심사 중(시드) 선생님은 찜 불가 안내', h['dis'] == 'true' and a['size'] == 0 and '심사' in a['toast'], {'h':h,'a':a})
            await ctx.close()

            # ---------- C. 상세: 찜 라벨·공유 라벨/패턴·후기 순서 ----------
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
            d = await pg.evaluate("() => { const sh=document.querySelector('.share-pill'); const hb=document.querySelector('.heartbtn'); const secs=[...document.querySelectorAll('.sec-head h3')].map(x=>x.innerText); return {shareLbl: sh?sh.innerText.trim():'', shareAria: sh?sh.getAttribute('aria-label'):'', heartDis: hb.getAttribute('aria-disabled'), heartAria: hb.getAttribute('aria-label'), order: secs}; }")
            chk('C1 공유 버튼에 보이는 라벨(공유) + aria-label', d['shareLbl'] == '공유' and '공유' in (d['shareAria'] or ''), d)
            chk('C2 상세 후기 섹션이 자격과 검증 다음(방문 안내·기록보다 앞)', ('방문 후기' in d['order'] and '기록으로 이어져요' in d['order'] and d['order'].index('방문 후기') < d['order'].index('기록으로 이어져요') and d['order'].index('방문 후기') > 0), d['order'])
            chk('C3 심사 중 상세 찜 버튼 비활성 안내', d['heartDis'] == 'true' and '심사' in (d['heartAria'] or ''), d)
            await pg.evaluate("() => document.querySelector('.share-pill').click()"); await pg.wait_for_timeout(500)
            t = await pg.evaluate("() => document.getElementById('toast').innerText")
            chk('C4 상세 공유 클릭 → 안내 토스트(복사 성공/실패 명시)', ('복사' in t), t)
            await ctx.close()

            # ---------- D. 캐러셀 일시정지 · 가격 카드 조건 ----------
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
            a = await pg.evaluate("() => ({pause: !!document.getElementById('heroPause'), auto: window.__ttHeroCarousel && window.__ttHeroCarousel.autoplay, price: document.querySelector('.price-card')?.innerText.replace(/\\s+/g,' ')||''})")
            chk('D1 히어로 일시정지 버튼 존재 + 자동 재생', a['pause'] and a['auto'] is True, a)
            await pg.evaluate("() => document.getElementById('heroPause').click()"); await pg.wait_for_timeout(300)
            p1 = await pg.evaluate("() => ({pr: document.getElementById('heroPause').getAttribute('aria-pressed'), auto: window.__ttHeroCarousel && window.__ttHeroCarousel.autoplay, dot: document.querySelector('.hero-dot.is-on')?.dataset.heroDot})")
            await pg.wait_for_timeout(5000)
            p2 = await pg.evaluate("() => document.querySelector('.hero-dot.is-on')?.dataset.heroDot")
            chk('D2 일시정지 → 자동 넘김 멈춤(5초 지켜도 그대로)', p1['pr'] == 'true' and p1['auto'] is False and p1['dot'] == p2, {'p1':p1,'p2':p2})
            await pg.evaluate("() => document.getElementById('heroPause').click()"); await pg.wait_for_timeout(300)
            p3 = await pg.evaluate("() => ({pr: document.getElementById('heroPause').getAttribute('aria-pressed'), auto: window.__ttHeroCarousel && window.__ttHeroCarousel.autoplay})")
            chk('D3 다시 재생 → aria-pressed false', p3['pr'] == 'false' and p3['auto'] is True, p3)
            chk('D4 가격 카드에 VAT 포함·유효기간 조건 명시', 'VAT 포함' in a['price'] and '결제일부터 90일' in a['price'] and '24시간 전 100% 환불' in a['price'], a['price'][:200])
            await ctx.close()

            # ---------- E. 자가측정: 의자 지시 모순 · 낙상 뒤로가기 ----------
            ctx = await new_ctx(b, state_init(logged_in=True)); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/records/logs', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
            await pg.evaluate("() => document.querySelector('[data-act=\"chair\"]').click()"); await pg.wait_for_timeout(500)
            a = await pg.evaluate("() => ({guide: document.getElementById('chairGuide')?.innerText||'', hasTap: document.getElementById('chairTapArea')?.getAttribute('role')})")
            chk('E1 의자 측정 안내: 팔 교차 대신 한 손으로 누르며 세기', '팔을 가슴에 교차' not in a['guide'] and '누르' in a['guide'] and a['hasTap'] == 'button', a)
            await pg.evaluate("() => document.getElementById('chairBtn').click()"); await pg.wait_for_timeout(300)
            bt = await pg.evaluate("() => document.getElementById('chairBtn').innerText")
            await pg.evaluate("() => { document.getElementById('chairTapArea').click(); document.getElementById('chairBtn').click(); }"); await pg.wait_for_timeout(200)
            cnt = await pg.evaluate("() => document.getElementById('chairCount').innerText")
            chk('E2 측정 중 버튼 문구 일치 + 원/버튼 둘 다 셈', '누르' in bt and cnt == '2', {'bt':bt,'cnt':cnt})
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
            await pg.evaluate("() => document.querySelector('[data-act=\"fall\"]').click()"); await pg.wait_for_timeout(500)
            s1 = await pg.evaluate("() => document.querySelector('.quiz-step')?.innerText")
            await pg.evaluate("() => document.querySelector('[data-opt=\"0\"]').click()"); await pg.wait_for_timeout(400)
            hasBack = await pg.evaluate("() => !!document.getElementById('fallBack') && document.querySelector('.quiz-step')?.innerText")
            await pg.evaluate("() => document.getElementById('fallBack').click()"); await pg.wait_for_timeout(400)
            s2 = await pg.evaluate("() => document.querySelector('.quiz-step')?.innerText")
            chk('E3 낙상 체크: 2번째 질문에서 이전 질문으로 돌아가기', hasBack and '2 /' in hasBack and s1 == s2, {'s1':s1,'hasBack':hasBack,'s2':s2})
            await ctx.close()

            # ---------- F. 기록 게스트: 문구 모순 · 용어/척도 · 기본 접힘 ----------
            ctx = await new_ctx(b, state_init(), w=390, h=844); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/records/logs', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
            a = await pg.evaluate("() => ({lock: document.getElementById('guestRecordsLock')?.innerText||'', top: document.querySelector('.topbar .share-pill')?.innerText.trim()||'', open: document.getElementById('guestLogsGuideMore')?.open})")
            await pg.evaluate("() => { const d=document.getElementById('guestLogsGuideMore'); if(!d.open) d.querySelector('summary').click(); }"); await pg.wait_for_timeout(300)
            a['sample'] = await pg.evaluate("() => document.getElementById('recSamplePreview')?.innerText.replace(/\\s+/g,' ')||''")
            chk('F1 게스트 기록 잠금 문구 모순 해소(예시 안내로 명시)', '예시나 가짜 기록은 보여드리지' not in a['lock'] and '예시로 안내해요' in a['lock'], a['lock'][:140])
            chk('F2 기록 상단 공유 버튼에 보이는 라벨(가족 공유)', a['top'] == '가족 공유', a['top'])
            chk('F3 예시 미리보기 척도 명시(운동 일지 5점·불편감 0~10)', '운동 일지 5점 기준' in a['sample'] and '0~10' in a['sample'], a['sample'][:160])
            await ctx.close()

            # 로그인 기록: 용어·오늘의 통증 라벨
            ctx = await new_ctx(b, state_init(logged_in=True)); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/records/logs', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
            a = await pg.evaluate("() => ({today: document.getElementById('todayPainCard')?.innerText||document.body.innerText.match(/오늘의 통증[^\\n]*/)?.[0]||'', text: document.getElementById('manageLogsPane')?.innerText||''})")
            chk('F4 기록 화면 오늘의 통증(1~5) 라벨 사용·컨디션 기록 용어 없음', '오늘의 통증 (1~5)' in a['text'] and '컨디션 기록' not in a['text'], a['text'][:160])
            await ctx.close()

            # ---------- G. 전자 동의서 오류 표시 / 알림 빈 상태 / 알림 설정 완료 / 주소 / 리포트 ----------
            ctx = await new_ctx(b, state_init(logged_in=True, extra={'bookings': [{'id': 'bk-c1', 'status': 'canceled', 'planId': 'eval', 'dateIso': '2026-12-20', 'time': '10:00', 'partnerId': 'A'}]})); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
            await pg.evaluate("() => document.querySelector('[data-act=\"consent\"]').click()"); await pg.wait_for_timeout(500)
            g1 = await pg.evaluate("() => { const b=document.getElementById('consentSave'); b.click(); return {dis: b.getAttribute('aria-disabled'), disabled: b.disabled, err: document.getElementById('consentErr')?.innerText||'', hidden: document.getElementById('consentErr')?.hidden}; }")
            await pg.wait_for_timeout(300)
            g1['err'] = await pg.evaluate("() => document.getElementById('consentErr')?.innerText||''"); g1['hidden'] = await pg.evaluate("() => document.getElementById('consentErr')?.hidden")
            chk('G1 동의서: 미동의 저장 클릭 → 필수 항목 오류 문구 표시', g1['dis'] == 'true' and g1['disabled'] is False and g1['hidden'] is False and '필수 항목' in g1['err'], g1)
            await pg.evaluate("() => document.getElementById('consentAll').click()"); await pg.wait_for_timeout(300)
            g2 = await pg.evaluate("() => ({dis: document.getElementById('consentSave').getAttribute('aria-disabled')})")
            chk('G2 모두 동의 → 저장 가능 상태', g2['dis'] == 'false', g2)
            await pg.evaluate("() => document.getElementById('sheetClose').click()"); await pg.wait_for_timeout(400)
            # 알림 빈 상태 (로그인, 예약·이용권·측정 없음 + canceled만)
            await pg.evaluate("() => document.getElementById('myNotiBell') ? document.getElementById('myNotiBell').click() : document.querySelector('[data-act=\"notifs\"]').click()"); await pg.wait_for_timeout(600)
            g3 = await pg.evaluate("() => document.getElementById('sheetBody').innerText.replace(/\\s+/g,' ')")
            chk('G3 알림함 빈 상태: "아직 새 알림이 없어요" + 상시 안내 구분', '아직 새 알림이 없어요' in g3 and '항상 보여드는 안내' in g3 and '알림이 아니라' in g3, g3[:200])
            await pg.evaluate("() => document.getElementById('notiSetBtn').click()"); await pg.wait_for_timeout(500)
            g4 = await pg.evaluate("() => ({done: !!document.getElementById('notisetDone'), open: !!document.getElementById('notisetOpen')})")
            chk('G4 알림 설정 시트에 완료·알림함 보기 버튼', g4['done'] and g4['open'], g4)
            await pg.evaluate("() => document.getElementById('sheetClose').click()"); await pg.wait_for_timeout(400)
            # 빈 리포트: 취소된 예약만 → 공유 버튼 없는 빈 상태
            await pg.evaluate("() => document.querySelector('[data-act=\"share\"]').click()"); await pg.wait_for_timeout(600)
            g5 = await pg.evaluate("() => ({body: document.getElementById('sheetBody').innerText.replace(/\\s+/g,' '), share: !!document.getElementById('recShareBtn')})")
            chk('G5 취소된 예약만 있을 때 빈 리포트(공유 버튼 없음)', g5['share'] is False and '아직 가족과 공유할 기록이 없어요' in g5['body'], g5['body'][:140])
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
            # 주소: 잘못된 주소 안내
            await pg.evaluate("() => document.querySelector('[data-act=\"addresses\"]').click()"); await pg.wait_for_timeout(500)
            await pg.fill('#adAddr', 'asdfgh'); await pg.evaluate("() => document.getElementById('adAdd').click()"); await pg.wait_for_timeout(300)
            h1 = await pg.evaluate("() => ({inv: document.getElementById('fAdAddr').classList.contains('invalid'), err: document.querySelector('#fAdAddr .err').innerText})")
            await pg.fill('#adAddr', '서울특별시 강남구 테헤란로 1'); await pg.evaluate("() => document.getElementById('adAdd').click()"); await pg.wait_for_timeout(400)
            h2 = await pg.evaluate("() => { const w=document.getElementById('adAddrWarn'); return {toast: document.getElementById('toast').innerText, warnHidden: w?w.hidden:null}; }")
            chk('G6 잘못된 주소(의미 없는 글자)는 이유와 함께 막힘', h1['inv'] is True and '주소를 확인' in h1['err'], h1)
            chk('G7 서비스 지역 밖 주소는 저장하되 안내(상담 후 확인)', '서비스 지역 밖' in (h2['toast'] or ''), h2)
            await ctx.close()

            # ---------- H. 로그인 시트: 선생님 배너 혼동 · 초점 가둠 · 상태 초기화 · 토스트 레이어 ----------
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
            await pg.evaluate("() => document.querySelector('[data-gate=\"teacherLogin\"]').click()"); await pg.wait_for_timeout(600)
            h = await pg.evaluate("() => ({tip: document.querySelector('#authSheet .auth-tip')?.innerText||'', title: document.getElementById('authTitle')?.innerText, desc: document.querySelector('#authSheet .auth-lead p')?.innerText||''})")
            chk('H1 선생님 로그인 시트에 고객 무료평가 배너 없음', '무료' not in h['tip'] and h['title'] == '선생님 로그인' and '선생님' in h['desc'] and '무료' not in h['desc'], h)
            # 초점 가둠 (탭 12번)
            inside = True
            for i in range(12):
                await pg.keyboard.press('Tab')
                ok = await pg.evaluate("() => { const a=document.activeElement; const s=document.getElementById('authSheet'); return !!(s && s.contains(a)); }")
                if not ok: inside = False; break
            chk('H2 로그인 시트 키보드 Tab 초점이 배경으로 빠지지 않음', inside)
            # 상태 초기화: 닫고 다시 열면 이전 번호 없음 + 카카오/역할 초기화
            await pg.evaluate("() => document.getElementById('authCloseText').click()"); await pg.wait_for_timeout(300)
            await pg.evaluate("() => document.querySelector('[data-gate=\"phone\"]').click()"); await pg.wait_for_timeout(500)
            await pg.fill('#authPhone', '01012345678')
            await pg.evaluate("() => document.getElementById('authCloseText').click()"); await pg.wait_for_timeout(300)
            await pg.evaluate("() => document.querySelector('[data-gate=\"phone\"]').click()"); await pg.wait_for_timeout(500)
            h2 = await pg.evaluate("() => ({v: document.getElementById('authPhone')?.value, title: document.getElementById('authTitle')?.innerText, role: window.__ttokttok.gate.authState().role})")
            chk('H3 로그인 시트 다시 열면 번호·역할 초기화', h2['v'] == '' and h2['title'] != '선생님 로그인' and h2['role'] == 'customer', h2)
            # 토스트 레이어: 인증번호 보내기 토스트가 시트 위에 보이는지
            await pg.fill('#authPhone', '01012345678'); await pg.evaluate("() => document.getElementById('authSend').click()"); await pg.wait_for_timeout(400)
            h3 = await pg.evaluate("() => { const t=document.getElementById('toast'); const cs=getComputedStyle(t); return {show:t.classList.contains('is-show'), text:t.innerText, z:cs.zIndex, op:cs.opacity, appIsolation:getComputedStyle(document.getElementById('app')).isolation, authZ:getComputedStyle(document.getElementById('authSheet')).zIndex, authOpen:document.getElementById('authSheet').classList.contains('is-open')}; }")
            await pg.wait_for_timeout(450)
            h3['op2'] = await pg.evaluate("() => getComputedStyle(document.getElementById('toast')).opacity")
            chk('H4 토스트가 로그인 시트 위에 표시(z 1100·앱 격리 해제)', h3['show'] and '인증번호' in h3['text'] and h3['z'] == '1100' and h3['appIsolation'] == 'auto' and int(h3['authZ']) < 1100 and float(h3['op2']) > 0.5, h3)
            await ctx.close()

            # 시트 초점 가둠: 정책 시트
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
            await pg.evaluate("() => document.querySelector('[data-act=\"policy\"]').click()"); await pg.wait_for_timeout(500)
            s0 = await pg.evaluate("() => document.getElementById('sheetWrap').contains(document.activeElement)")
            ins = True
            for i in range(10):
                await pg.keyboard.press('Tab')
                if not await pg.evaluate("() => document.getElementById('sheetWrap').contains(document.activeElement)"): ins = False; break
            chk('H5 바텀시트 키보드 Tab 초점 가둠 + 열 때 시트로 초점 이동', s0 and ins, {'start': s0, 'stay': ins})
            await ctx.close()

            # ---------- I. 마이: 게스트 잠금 정리 · 카카오 문구 · 글자 크기 복구 · 접이식 메뉴 ----------
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
            a = await pg.evaluate("() => ({lock: !!document.getElementById('myGuestLock'), loginAfter: (document.getElementById('screen').innerText.match(/로그인 후/g)||[]).length, menus: document.querySelectorAll('.menu-card button').length, more: !!document.getElementById('myMoreMenu'), moreOpen: document.getElementById('myMoreMenu')?.open})")
            chk('I1 게스트 마이: 잠금 항목 한 카드로 정리(로그인 후 반복 없음)', a['lock'] and a['loginAfter'] == 0, a)
            chk('I2 마이 부가 메뉴 접이식(공지·약관·사업자) 기본 닫힘', a['more'] and a['moreOpen'] is False, a)
            await ctx.close()

            ctx = await new_ctx(b, state_init(font='lg')); pg = await ctx.new_page(); await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
            a = await pg.evaluate("() => ({reset: !!document.querySelector('.fs-reset'), txt: document.querySelector('.fs-reset')?.innerText||''})")
            await pg.evaluate("() => document.querySelector('.fs-reset').click()"); await pg.wait_for_timeout(500)
            a2 = await pg.evaluate("() => ({fs: document.documentElement.getAttribute('data-font-scale'), toast: document.getElementById('toast').innerText, ls: localStorage.getItem('ttokttok.fontScale'), opss: localStorage.getItem('ttokttok_textsize_v1')})")
            chk('I3 글자 크기: 기본으로 되돌리기 버튼 + 위치 안내 토스트', a['reset'] and a['txt'] == '기본으로' and a2['fs'] == 'sm' and '마이 > 글자 크기' in a2['toast'], {'a':a,'a2':a2})
            chk('I4 글자 크기 변경이 ops 키(ttokttok_textsize_v1)와 동기화', a2['ls'] == 'sm' and a2['opss'] == 'md', a2)
            await ctx.close()

            ctx = await new_ctx(b, state_init(more="localStorage.setItem('ttokttok_kakao_v1', JSON.stringify({id:'12345', nickname:'카카오친구', linked:false, at:new Date().toISOString()}));"))
            pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e))); await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
            m = await pg.evaluate("() => document.getElementById('screen').innerText.replace(/\\s+/g,' ')")
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
            c = await pg.evaluate("() => document.getElementById('screen').innerText.replace(/\\s+/g,' ')")
            chk('I5 카카오 미연결: 마이 문구 "번호 연결하면"으로 통일(로그인 후 남발 없음)', '연결하면 내 재활 메뉴가 열려요' in m and '로그인 후' not in m, m[:120])
            chk('I6 카카오 미연결: 상담 채팅 잠금도 번호 연결 안내', '휴대폰 번호를 연결하면 선생님 채팅이 열려요' in c, c[:120])
            await ctx.close()

            # ---------- J. FAQ 초기화(소실) · 전화 문의 용어 ----------
            ctx = await new_ctx(b, state_init()); pg = await ctx.new_page(); pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
            n0 = await pg.evaluate("() => [...document.querySelectorAll('#faqList details')].filter(d=>!d.hidden).length")
            await pg.fill('#faqQ', '환불'); await pg.wait_for_timeout(400)
            n1 = await pg.evaluate("() => [...document.querySelectorAll('#faqList details')].filter(d=>!d.hidden).length")
            # 다른 화면 갔다가 돌아와(재렌더) 검색어를 지운다
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(500)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
            n2 = await pg.evaluate("() => [...document.querySelectorAll('#faqList details')].filter(d=>!d.hidden).length")
            await pg.fill('#faqQ', ''); await pg.wait_for_timeout(500)
            n3 = await pg.evaluate("() => [...document.querySelectorAll('#faqList details')].filter(d=>!d.hidden).length")
            chk('J1 FAQ 검색 후 지우면 전체 질문 복귀(소실 없음)', n0 >= 5 and 0 < n1 < n0 and n2 == n1 and n3 == n0, {'n0': n0, 'n1': n1, 'n2': n2, 'n3': n3})
            tx = await pg.evaluate("() => document.getElementById('screen').innerText")
            chk('J2 전화 예약 요청 → 전화 문의 남기기로 통일', '전화 예약 요청' not in tx and '전화 문의 남기기' in tx)
            await ctx.close()

            # ---------- K. ops 글자 크기 이어받기 ----------
            ctx = await new_ctx(b, state_init(more="localStorage.setItem('ttokttok.fontScale','lg'); localStorage.removeItem('ttokttok_textsize_v1');"))
            pg = await ctx.new_page(); await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'ops.html?intro=0', wait_until='domcontentloaded'); await pg.wait_for_timeout(1000)
            k = await pg.evaluate("() => ({ts: document.documentElement.getAttribute('data-textsize'), fs: getComputedStyle(document.documentElement).getPropertyValue('--fs-scale').trim(), ls: localStorage.getItem('ttokttok_textsize_v1')})")
            chk('K1 ops: 고객 앱 글자 크기(lg)를 이어받아 data-textsize=xl', k['ts'] == 'xl' and k['fs'] == '1.3', k)
            await ctx.close()

            # ---------- L. 회귀: 화면별 오류 0 + 360 lg 가로 넘침 0 ----------
            ctx = await new_ctx(b, state_init(logged_in=True, font='lg'), w=360, h=740); pg = await ctx.new_page(); perr = []
            pg.on('pageerror', lambda e: perr.append(str(e)))
            await pg.route(API + '/**', Api().handle)
            ov = []
            for r in ['home', 'find', 'records', 'consult', 'my', 'detail/A']:
                await pg.goto(BASE + f'index.html?intro=0&gate=0#/{r}', wait_until='domcontentloaded'); await pg.wait_for_timeout(500)
                sw = await pg.evaluate("() => document.documentElement.scrollWidth")
                if sw > 360: ov.append((r, sw))
            chk('L1 360 폭·아주 큰 글자(lg) 6개 화면 가로 넘침 0', not ov, ov)
            chk('L2 6개 화면 페이지 오류 0', not perr, perr[:3])
            await ctx.close()

            chk('L3 전체 페이지 오류 누적 0', not errs, errs[:3])
            await b.close()
    finally:
        srv.terminate()

    ok = sum(1 for _, c, _ in results if c)
    print(f'\n=== v182 검증: {ok}/{len(results)} PASS ===')
    if ok != len(results):
        sys.exit(1)

if __name__ == '__main__':
    asyncio.run(main())
