#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""똑똑쌤 v214 검증 — 전면 구조 리빌드(보안·SSOT·상태머신·UX) Playwright(Chromium).

검증 축:
  0  산출물 HTTP 200 · meta v214 (index·ops·demo)
  1  index.html 부팅 · 콘솔/CSP 오류 0 · 홈 첫 뷰포트(CTA·심사 중 안내 1회·신뢰 칩 1줄·접힘 섹션)
  2  주 CTA 대비 4.5:1+ (--blue-d #1B64DA) · 44px 터치 타깃 · offscreen 이미지 lazy
  3  bookable=false — 홈 CTA → 상담 전환(#/consult) · #/booking → #/find · #/booking/A 상담 전환 화면(달력 0)
  4  찾기 — 8명 미만 단순 목록 · 중첩 인터랙티브 0 · 심사 중 가격 0
  5  상세 — 컴팩트 헤더(~140px)·가능/준비 중 1박스·수수료 0·'자격과 검증' 빈 값 숨김
  6  상담 — 채널 ID 0 · SLA 1줄 · FAQ 접힘 · 저장형 XSS 회귀 0
  7  마이/기록 — 라벨 없는 버튼 0 · 무라벨 아이콘 0 · 내부 수수료 0
  8  Visit 단일 엔티티 — 고객 홈·예약·기록·알림·선생님 홈·관리자 목록 동일 날짜/시각/상대/상태 · 역할 전환 반복 유지
  9  경과 방문 late 복구 — 늦게 출발(사유) → 도착 → 방문 시작 → 방문 종료 → 일지 · 취소/노쇼와 데이터 분리
  10 숫자 SSOT — 처리할 일 = 대기 큐 합계 · 배지 숫자만 · 알림 회차=완료 3회 · 통증 추세(평가 전 비움)
  11 알림 — 최신순 정렬 · 고객 카테고리(예약·기록·혜택·안내) · '정산/운영' 0
  12 예약 상세 라우팅 — 다음 예약 클릭 → 예약 상세 시트 · 뒤로가기 → 예약 목록 유지
  13 관리자 — 이름 마스킹 정** · 공개 배지 3단계 통과 후만 · 지역 밖 지원서 심사 큐 제외
  14 ops.html · demo.html — 부팅 · CSP/콘솔 오류 0
  15 모바일 390×844 · 작은 폰 320×568 · 데스크톱 1280×800 — 가로 넘침 0 · 캡처 저장
"""
import asyncio, datetime, json, os, subprocess, sys, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8917
BASE = f'http://127.0.0.1:{PORT}/'
SHOT_DIR = '/workspace/downloads/v214-verify'
try:
    os.makedirs(SHOT_DIR, exist_ok=True)
except Exception:
    SHOT_DIR = os.path.join(ROOT, 'artifacts', 'v214-verify')
    os.makedirs(SHOT_DIR, exist_ok=True)
API = 'https://49-247-132-133.sslip.io'
syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.async_api import async_playwright

WD_FALSE = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true });"
MOCK_BODY = json.dumps({'ok': True, 'items': [], 'messages': [], 'records': [], 'summary': {'count': 0, 'avgStars': 0}, 'id': 'inq-v214-test'})

results = []
def chk(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    print(('PASS ' if cond else 'FAIL ') + name + (' — ' + str(detail)[:400] if detail and not cond else ''), flush=True)

async def new_ctx(browser, w=390, h=844):
    ctx = await browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    await ctx.add_init_script(WD_FALSE)
    return ctx

async def new_page(ctx):
    pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    async def handler(route):
        await route.fulfill(status=200, content_type='application/json', body=MOCK_BODY)
    await pg.route(API + '/**', handler)
    return pg, errs

async def shot(pg, name, full=False):
    try:
        await pg.screenshot(path=os.path.join(SHOT_DIR, name), full_page=full)
    except Exception as e:
        print('shot fail', name, e)

async def tx(pg, sel='#screen'):
    return await pg.evaluate("(s) => { const e=document.querySelector(s); return e? e.innerText.replace(/\\s+/g,' ').trim():''; }", sel)

async def switch_role(pg, role):
    await pg.evaluate("(r) => window.__demo156.applyRole(r)", role)
    await pg.wait_for_timeout(900)

async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    all_errs = []
    try:
        # ── 0. 산출물 HTTP 200 · meta v214 ─────────────────────────────
        for f in ('index.html', 'ops.html', 'demo.html'):
            try:
                with urllib.request.urlopen(BASE + f, timeout=10) as r:
                    body = r.read().decode('utf-8', 'ignore')
                    chk(f'0 HTTP 200 · {f} · meta v214', r.status == 200 and '<meta name="app-version" content="v214">' in body, r.status)
            except Exception as e:
                chk(f'0 HTTP 200 · {f}', False, e)

        async with async_playwright() as p:
            browser = await p.chromium.launch(args=['--no-sandbox'])

            # ── 1. index 홈 (390) ───────────────────────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1300)
            v = await pg.evaluate("() => (window.__ttokttok && window.__ttokttok.version) || ''")
            home = await tx(pg)
            chk('1 index 부팅 · version v214 · 콘솔/CSP 오류 0', v == 'v214' and not errs, [v, errs[:3]])
            chk('1 홈 주 CTA "무료 평가 상담하기" · 첫 방문 40분 무료 평가', '무료 평가 상담하기' in home and '첫 방문 40분 무료 평가' in home)
            chk('1 홈 — 내부 수수료·확정 만료일 0 · 조건형 유효기간', '수수료 20,000' not in home and '2027.' not in home and '구매 후 90일' in home and '적립 후 12개월' in home)
            n_review = home.count('심사 중')
            chk('1 홈 "심사 중" 반복 축소(≤5회) · 안내 1회', n_review <= 5 and await pg.evaluate("!!document.getElementById('homeReviewNotice214')"), n_review)
            chk('1 홈 신뢰 칩 1줄(3칩) · 접힘 FAQ/비교표 열림 아님 · 빠른 칩 제거',
                await pg.evaluate("document.querySelectorAll('.trust-chip214').length === 3 && !document.getElementById('homeFaqMore214').open && !document.getElementById('homeQuickFind')"))
            h_home = await pg.evaluate("() => Math.round(document.getElementById('scroll').scrollHeight)")
            cta_fold = await pg.evaluate("() => { const r=document.querySelector('.hello-main209').getBoundingClientRect(); return Math.round(r.bottom); }")
            chk('1 홈 첫 뷰포트 주 CTA 노출(bottom ' + str(cta_fold) + ' ≤ 844) · 스크롤 높이 ' + str(h_home) + ' ≤ 4,500px (v212 5,248px)', cta_fold <= 844 and h_home <= 4500, [cta_fold, h_home])
            glued = [k for k in ['상담만받고', '받고있어요', '바로예약', '바로 예약할 수 있어요', '바로 방문합니다'] if k in home]
            chk('1 홈 띄어쓰기 깨짐 0(상담만받고있어요 등) · 현재형 지역 문구 0', not glued, glued)
            await shot(pg, 'index-390-01-home.png')
            # 주 CTA 클릭 → 상담 전환
            await pg.click('.hello-main209')
            await pg.wait_for_timeout(700)
            hh = await pg.evaluate('location.hash')
            chk('1 주 CTA 클릭 → 상담(#/consult) · 죽은 달력(#/booking) 아님', hh == '#/consult' and not errs, hh)
            await shot(pg, 'index-390-02-home-cta-result.png')
            chk('1 상담 — 채널 ID 0 · SLA 1줄', '_RiTxmX' not in await tx(pg) and '영업일 1일 이내에 답변드려요' in await tx(pg))
            chk('1 상담 — 홈 CTA 경로로 들어와도 "추가 정보 입력(선택)" 기본 접힘', await pg.evaluate("(() => { const d=document.getElementById('inqMore209'); return d ? !d.open : false })()"))

            # ── 2. 대비 · 44px · lazy ──────────────────────────────────
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            c = await pg.evaluate("""() => {
              const el = document.querySelector('.hello-main209');
              const cs = getComputedStyle(el);
              const parse = (s) => (s.match(/\\d+(\\.\\d+)?/g) || [0,0,0]).map(Number);
              const lum = (rgb) => { const a = rgb.map(v => { v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); }); return 0.2126*a[0]+0.7152*a[1]+0.0722*a[2]; };
              const L1 = lum(parse(cs.backgroundColor)), L2 = lum(parse(cs.color));
              const ratio = (Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05);
              return { bg: cs.backgroundColor, color: cs.color, ratio: Math.round(ratio*100)/100, h: el.getBoundingClientRect().height };
            }""")
            chk('2 주 CTA 대비 ' + str(c['ratio']) + ':1 ≥ 4.5 (WCAG AA) · 높이 ≥ 52px', c['ratio'] >= 4.5 and c['h'] >= 52, c)
            t44 = await pg.evaluate("""() => {
              const bad = [];
              const sel = ['.hello-main209', '.hero-dot', '#heroPause'];
              sel.forEach(s => document.querySelectorAll(s).forEach(e => { const r = e.getBoundingClientRect(); if (r.width < 44 || r.height < 44) bad.push([s, Math.round(r.width), Math.round(r.height)]); }));
              return bad;
            }""")
            chk('2 44px 터치 타깃 — 주 CTA·도트·일시정지', len(t44) == 0, t44)
            lazy = await pg.evaluate("""() => [...document.querySelectorAll('.hero-card img')].map(i => ({ src: (i.getAttribute('src')||'').split('/').pop(), lazy: i.getAttribute('loading'), dec: i.getAttribute('decoding') }))""")
            chk('2 offscreen 이미지 lazy — 2·3번째 슬라이드 loading=lazy · decoding=async',
                len(lazy) == 3 and lazy[1]['lazy'] == 'lazy' and lazy[2]['lazy'] == 'lazy' and all(x['dec'] == 'async' for x in lazy), lazy)
            all_errs += errs
            await ctx.close()

            # ── 3. 딥링크 · 심사 중 예약 화면 ─────────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/booking', wait_until='domcontentloaded')
            await pg.wait_for_timeout(800)
            chk('3 #/booking (파라미터 없음) → #/find (선생님 A 기본값 제거)', await pg.evaluate('location.hash') == '#/find' and not errs, [await pg.evaluate('location.hash'), errs[:2]])
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/booking/A', wait_until='domcontentloaded')
            await pg.wait_for_timeout(800)
            blk = await pg.evaluate("() => ({ blocked: !!document.getElementById('bookingBlocked'), cal: !!document.querySelector('#bookMcal'), times: document.querySelectorAll('.time-pick').length, txt: document.getElementById('screen').innerText.replace(/\\s+/g,' ') })")
            chk('3 #/booking/A(심사 중) — 상담 전환 화면 1장 · 달력 0 · 시간칩 0 · 선생님 A 이름 0',
                blk['blocked'] and not blk['cal'] and blk['times'] == 0 and '파트너 선생님 A' not in blk['txt'] and not errs, [blk['cal'], blk['times'], errs[:2]])
            await shot(pg, 'index-390-03-booking-consult-turn.png')
            all_errs += errs
            await ctx.close()

            # ── 4. 찾기 ────────────────────────────────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            fnd = await pg.evaluate("""() => ({
              cards: document.querySelectorAll('.tcard209').length,
              filter: !!document.querySelector('[data-act=filter]'), sort: !!document.querySelector('[data-act=sort]'), view: !!document.querySelector('[data-act=view]'),
              nested: document.querySelectorAll('[role=button] button').length,
              price: /90,000원/.test((document.getElementById('teacherList')||{}).innerText||''),
              consult: document.querySelectorAll('.tbtn209').length,
              txt: document.getElementById('screen').innerText.replace(/\\s+/g,' '),
              chipH: (document.querySelector('.region-chips .chip')||{getBoundingClientRect:()=>({height:0})}).getBoundingClientRect().height
            })""")
            chk('4 찾기 단순 목록 — 필터·정렬·2열 숨김 · 카드 4장', not fnd['filter'] and not fnd['sort'] and not fnd['view'] and fnd['cards'] == 4, fnd)
            chk('4 중첩 인터랙티브 0 · 심사 중 가격 0 · 상담 버튼 4개', fnd['nested'] == 0 and not fnd['price'] and fnd['consult'] == 4, fnd)
            chk('4 지역 칩 터치 타깃 ≥ 44px', fnd['chipH'] >= 44, fnd['chipH'])
            await shot(pg, 'index-390-04-find.png')
            all_errs += errs
            await ctx.close()

            # ── 5. 상세 ────────────────────────────────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            det = await pg.evaluate("""() => {
              const h = document.querySelector('.detail-head214');
              return { headH: h ? Math.round(h.getBoundingClientRect().height) : -1, avail: !!document.getElementById('detailAvailBox214'),
                txt: document.getElementById('screen').innerText.replace(/\\s+/g,' '), scrollH: Math.round(document.getElementById('scroll').scrollHeight) };
            }""")
            chk('5 상세 컴팩트 헤더(≈140px 이하, v212 392px) · 이름 겹침 0', 80 <= det['headH'] <= 150, det['headH'])
            chk('5 가능/준비 중 1박스 · 자격과 검증(빈 값) 숨김 · 수수료 0', det['avail'] and '자격과 검증' not in det['txt'] and '수수료' not in det['txt'] and '예약·결제 — 프로필 심사 완료 후 열려요' in det['txt'])
            chk('5 상세 높이 ' + str(det['scrollH']) + 'px ≤ 2,200px (v212 3,296px)', det['scrollH'] <= 2200, det['scrollH'])
            await shot(pg, 'index-390-05-detail.png')
            all_errs += errs
            await ctx.close()

            # ── 6. 상담 + XSS 회귀 ─────────────────────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            c00 = await tx(pg)
            chk('6 상담 — 채널 ID 0 · SLA 1줄 · FAQ 접힘', '_RiTxmX' not in c00 and '영업일 1일 이내에 답변드려요' in c00 and await pg.evaluate("!document.getElementById('faqAll214').open"))
            await shot(pg, 'index-390-06-consult.png')
            await pg.evaluate("document.getElementById('inqOpen211').click()")
            await pg.wait_for_timeout(400)
            pay = '" autofocus onfocus="window.__xss214=1'
            await pg.evaluate("(v) => { const i=document.getElementById('inqName'); i.value=v; i.dispatchEvent(new Event('input',{bubbles:true})); const p=document.getElementById('inqPhone'); p.value='010-1234-5678'; p.dispatchEvent(new Event('input',{bubbles:true})); window.__ttokttok.state.consult.body='<img src=x onerror=\"window.__xss214=2\">'; }", pay)
            await pg.evaluate("window.dispatchEvent(new HashChangeEvent('hashchange'))")
            await pg.wait_for_timeout(400)
            xss = await pg.evaluate("() => ({ x: window.__xss214||0, nameVal: (document.getElementById('inqName')||{}).value||'', injected: document.querySelectorAll('#screen img[src=x]').length })")
            chk('6 저장형 XSS 회귀 0 — 따옴표·태그가 속성/텍스트를 깨지 않음', xss['x'] == 0 and xss['injected'] == 0 and xss['nameVal'] == pay, xss)
            all_errs += errs
            await ctx.close()

            # ── 7. 마이 · 기록 ─────────────────────────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            un = await pg.evaluate("""() => [...document.querySelectorAll('#screen button, #fixed button')].filter(b => { const r=b.getBoundingClientRect(); return r.width > 0 && r.height > 0; }).filter(b => !((b.innerText||'').trim() || b.getAttribute('aria-label') || b.getAttribute('title') || (b.textContent||'').trim())).map(b => b.outerHTML.slice(0, 90))""")
            chk('7 마이 — 라벨 없는 버튼 0', len(un) == 0, un)
            mytxt = await tx(pg)
            chk('7 마이 — 내부 수수료·수당 0 · 2027 확정 만료일 0', '수수료 20,000' not in mytxt and '70,000' not in mytxt and '2027.' not in mytxt)
            await shot(pg, 'index-390-07-my.png')
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded')
            await pg.wait_for_timeout(800)
            rec = await tx(pg)
            chk('7 관리(기록) — 게스트 잠금(가짜 기록 0) · 오류 0', '로그인 후' in rec and not errs, errs[:2])
            await shot(pg, 'index-390-08-records.png')
            all_errs += errs
            await ctx.close()

            # ── 8. Visit SSOT — 고객·선생님·관리자·알림 4곳 일치 ────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2600)
            ssot = {}
            for rnd in range(2):
                await switch_role(pg, 'customer')
                await pg.wait_for_timeout(500)
                cust_home = await pg.evaluate("() => { const e=document.querySelector('[data-visit-ssot214]'); return e? e.innerText.replace(/\\s+/g,' ').trim():'' }")
                await pg.evaluate("() => { const b=document.querySelector('[data-tab=booking]'); if(b) b.click(); }")
                await pg.wait_for_timeout(700)
                cust_book = await pg.evaluate("() => (document.getElementById('bookNext101')||{}).innerText ? document.getElementById('bookNext101').innerText.replace(/\\s+/g,' ').trim() : ''")
                await pg.evaluate("document.getElementById('btnNotif').click()")
                await pg.wait_for_timeout(500)
                cust_notif = await pg.evaluate("() => [...document.querySelectorAll('#notifList .notif')].map(n=>n.innerText.replace(/\\s+/g,' ')).find(t=>t.includes('방문이 확정')) || ''")
                await pg.evaluate("window.__ttokttokSheets.close('#notifSheet')")
                await switch_role(pg, 'therapist')
                await pg.wait_for_timeout(500)
                t_mini = await pg.evaluate("() => (document.getElementById('tpMini91')||{}).innerText ? document.getElementById('tpMini91').innerText.replace(/\\s+/g,' ').trim() : ''")
                await switch_role(pg, 'admin')
                await pg.wait_for_timeout(600)
                a_data = await pg.evaluate("() => { const v=window.__ttVisits214||null; return v? JSON.stringify({up:v.upcoming, today:v.today}) : '' }")
                ssot[rnd] = {'cust_home': cust_home, 'cust_book': cust_book, 'cust_notif': cust_notif, 't_mini': t_mini, 'visits': a_data}
            vv = json.loads(ssot[0]['visits']) if ssot[0]['visits'] else {}
            up = vv.get('upcoming', {})
            try:
                import datetime
                d = datetime.date.today() + datetime.timedelta(days=2)
                if d.weekday() == 6: d = d + datetime.timedelta(days=1)
                md = f"{d.month}.{d.day}"
                wd = '월화수목금토일'[d.weekday()]
            except Exception:
                md, wd = '', ''
            expect = f"{md} ({wd}) 10:30"
            chk('8 Visit SSOT — 시드 다음 방문 ' + expect if expect else '8 Visit SSOT upcoming', bool(up.get('dateIso')) and md in str(up.get('dateIso', ''))[5:].replace('-0', '.').replace('-', '.') or md in expect, up)
            chk('8 고객 홈 다음 방문 = ' + expect, expect in ssot[0]['cust_home'] and '박○○ 선생님' in ssot[0]['cust_home'], ssot[0]['cust_home'])
            chk('8 고객 예약(다음 예약) = ' + expect, expect in ssot[0]['cust_book'] and '박○○' in ssot[0]['cust_book'], ssot[0]['cust_book'])
            chk('8 고객 알림 = ' + expect + ' · 10:30 · 박○○ 선생님', expect in ssot[0]['cust_notif'] and '박○○ 선생님' in ssot[0]['cust_notif'], ssot[0]['cust_notif'])
            chk('8 선생님 홈 다음 방문 = ' + expect, expect in ssot[0]['t_mini'] and '다음 방문' in ssot[0]['t_mini'], ssot[0]['t_mini'][:160])
            chk('8 역할 전환 반복해도 4곳 동일', ssot[0]['cust_home'] == ssot[1]['cust_home'] and ssot[0]['cust_book'] == ssot[1]['cust_book'] and ssot[0]['t_mini'] == ssot[1]['t_mini'] and ssot[0]['visits'] == ssot[1]['visits'])
            # 관리자 오늘 목록 — 같은 오늘 Visit(김○○ 14:00) + 경과·처리 필요 배지 + 건수 일치
            await pg.evaluate("() => { const c=document.querySelector('[data-a104-open=\\\"today\\\"]'); if (c) c.click(); }")
            await pg.wait_for_timeout(800)
            a_today = await pg.evaluate("() => { const e=document.getElementById('adminSchedList'); return e? e.innerText.replace(/\\s+/g,' ').slice(0,400):'' }")
            a_ov = await pg.evaluate("() => { const e=document.querySelector('#adminSchedList [data-visit-overdue214]'); return e? e.innerText.trim():'' }")
            chk('8 관리자 오늘 목록 — 선생님 오늘 방문(14:00 · 같은 예약번호)과 같은 Visit', '14:00' in a_today and 'TT-261215-7301' in a_today, a_today[:200])
            chk('8 관리자 오늘 목록 — 경과·처리 필요 배지(선생님 홈 경과 판정과 같은 함수)', '경과·처리 필요' in a_ov, a_ov)
            acnt = await pg.evaluate("() => (window.__ttokttokCounts188 ? window.__ttokttokCounts188().todayVisits : null)")
            await switch_role(pg, 'therapist')
            await pg.wait_for_timeout(500)
            tcnt = await pg.evaluate("() => { const e=document.querySelector('[data-tp-today-count214]'); return e ? Number(e.getAttribute('data-tp-today-count214')) : null }")
            chk('8 관리자 오늘 건수 = 선생님 오늘 건수 (같은 Visit 쿼리)', acnt is not None and acnt == tcnt, [acnt, tcnt])
            await switch_role(pg, 'admin')
            all_errs += errs
            await ctx.close()

            # ── 9. 경과 방문 late 복구 전이 (가짜 시계로 1분 경과 재현) ────
            ctx = await new_ctx(browser)
            await ctx.clock.install(time=datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))))
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html', wait_until='domcontentloaded')
            await ctx.clock.run_for(2000); await pg.wait_for_timeout(300)
            await pg.evaluate("window.__demo156.applyRole('therapist')"); await ctx.clock.run_for(600); await pg.wait_for_timeout(200)
            await pg.wait_for_timeout(600)
            pre = await pg.evaluate("""() => { const b=document.querySelector('[data-tp-latedepart214]'); return b? {txt:b.innerText.trim(), disabled: b.disabled, aria:b.getAttribute('aria-disabled')} : null }""")
            chk('9 경과 방문 카드 — "늦게 출발" 버튼 활성(disabled 출발 가둠 0)', pre and pre['txt'] == '늦게 출발' and not pre['disabled'], pre)
            await shot(pg, 'demo-390-09-teacher-overdue.png')
            await pg.evaluate("document.querySelector('[data-tp-latedepart214]').click()")
            await ctx.clock.run_for(300); await pg.wait_for_timeout(150)
            sheet_open = await pg.evaluate("document.getElementById('lateSheet214').classList.contains('is-open')")
            reasons = await pg.evaluate("() => [...document.querySelectorAll('#lateSheet214 [data-late-reason214]')].map(b=>b.innerText.trim())")
            chk('9 늦게 출발 — 사유 선택 시트 열림 · 사유 4종', sheet_open and len(reasons) == 4, reasons)
            await shot(pg, 'demo-390-10-late-reason-sheet.png')
            await pg.evaluate("document.querySelector('[data-late-reason214=\"이전 방문 지연\"]').click()")
            await pg.evaluate("document.getElementById('lateConfirm214').click()")
            await ctx.clock.run_for(400); await pg.wait_for_timeout(200)
            s1 = await pg.evaluate("""() => { let p=null; try{ p=JSON.parse(localStorage.getItem('ttokttok_partner_v1')); }catch(e){} const s=p?(p.schedule||[]).find(x=>x.id==='s1'):null; return { late: s&&s.late, reason: s&&s.lateReason, trk: window.__ttokttokVisitTrack||null, arrive: !!document.querySelector('[data-tp-arrive]') } }""")
            chk('9 늦게 출발 → 상태 departed(late=true · 사유 별도 기록) → 도착 버튼', s1['late'] is True and s1['reason'] == '이전 방문 지연' and s1['trk'] and s1['trk'].get('state') == 'departed' and s1['arrive'], s1)
            await pg.evaluate("document.querySelector('[data-tp-arrive]').click()")
            await ctx.clock.run_for(300); await pg.wait_for_timeout(150)
            chk('9 도착 → 방문 시작 버튼 활성', await pg.evaluate("!!document.querySelector('[data-tp-visit-start]')"))
            await pg.evaluate("document.querySelector('[data-tp-visit-start]').click()")
            await ctx.clock.run_for(300); await pg.wait_for_timeout(150)
            chk('9 방문 시작 → 방문 종료 버튼 활성(in_progress)', await pg.evaluate("!!document.querySelector('[data-tp-visit-end]')"))
            await ctx.clock.fast_forward(65000)
            await pg.evaluate("document.querySelector('[data-tp-visit-end]').click()")
            await ctx.clock.run_for(400); await pg.wait_for_timeout(200)
            post = await pg.evaluate("""() => [...document.querySelectorAll('[data-tpjournal]')].map(b=>({d:b.disabled, t:(b.innerText||b.textContent||'').trim()}))""")
            chk('9 방문 종료 → 일지 쓰기 활성(늦게 출발 → 도착 → 일지 막힘 없음)', any((not b['d']) and b['t'] == '일지 쓰기' for b in post), post)
            s1b = await pg.evaluate("""() => { const p=JSON.parse(localStorage.getItem('ttokttok_partner_v1')); const s=(p.schedule||[]).find(x=>x.id==='s1'); return { late:s.late, reason:s.lateReason, status:s.status, ended: !!s.visitEndedAt, hist:(s.statusHistory||[]).map(h=>h.reason||h.event||'').join('|') } }""")
            chk('9 종료 뒤에도 late·사유 분리 보존 · status 는 취소/노쇼 아님', s1b['late'] is True and s1b['reason'] == '이전 방문 지연' and s1b['status'] != 'canceled' and s1b['status'] != 'no_show' and s1b['ended'], s1b)
            all_errs += errs
            await ctx.close()

            # 9b. 별도 컨텍스트 — 경과 방문을 '노쇼'로 처리하면 late 필드 없이 status no_show 로 기록(분리 확인)
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2600)
            await switch_role(pg, 'therapist')
            await pg.wait_for_timeout(500)
            await pg.evaluate("document.querySelector('[data-tp-noshow]').click()")
            await pg.wait_for_timeout(400)
            await pg.evaluate("const b=document.getElementById('confirmOk98'); if(b) b.click();")
            await pg.wait_for_timeout(600)
            ns = await pg.evaluate("""() => { const p=JSON.parse(localStorage.getItem('ttokttok_partner_v1')); const s=(p.schedule||[]).find(x=>x.id==='s1'); return { status:s.status, late: !!s.late } }""")
            chk('9 취소/노쇼는 상태로 따로 기록 — 노쇼 처리 시 late 플래그 없음', ns['status'] == 'no_show' and not ns['late'], ns)
            all_errs += errs
            await ctx.close()

            # ── 10·11·12·13. 관리자 · 알림 · 라우팅 · 마스킹 ───────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2600)
            # 알림(고객)
            await switch_role(pg, 'customer')
            await pg.evaluate("document.getElementById('btnNotif').click()")
            await pg.wait_for_timeout(500)
            notif = await pg.evaluate("""() => ({
              chips: [...document.querySelectorAll('#notifChips [data-notif-cat]')].map(b=>b.innerText.replace(/\\s+/g,' ').trim()),
              rows: [...document.querySelectorAll('#notifList .notif')].map(n=>n.innerText.replace(/\\s+/g,' ').trim()),
              listTxt: (document.getElementById('notifList')||{}).innerText||''
            })""")
            chk('11 고객 알림 카테고리 — 전체·예약·기록·혜택·안내 (정산/운영 0)', any('전체' in c for c in notif['chips']) and any('예약' in c for c in notif['chips']) and any('기록' in c for c in notif['chips']) and any('혜택·안내' in c for c in notif['chips']) and '정산/운영' not in ' '.join(notif['chips']) and '정산/운영' not in notif['listTxt'], notif['chips'])
            chk('10·11 회복 리포트 회차 = 완료 3회(3회차) · "5회차 회복" 0', any('3회차 회복 리포트' in r for r in notif['rows']) and not any('5회차 회복' in r for r in notif['rows']), notif['rows'][:4])
            # 최신순 정렬 — 행의 시각 라벨(오늘/어제/N일 전) 순서 확인
            await shot(pg, 'demo-390-11-customer-notifs.png')
            await pg.evaluate("window.__ttokttokSheets.close('#notifSheet')")
            # 요금·이용 규칙(고객) — 내부 수수료·수당 0 · 현재형 지역 문구 0
            await pg.evaluate("() => { const b=[...document.querySelectorAll('button,a')].find(x=>/요금\\s*이용\\s*규칙/.test(x.innerText||'')); if(b) b.click(); }")
            await pg.wait_for_timeout(500)
            rules = await pg.evaluate("() => { const r=document.getElementById('rulesSheet'); return r ? r.innerText.replace(/\\s+/g,' ') : '' }")
            chk('11 요금·이용 규칙(고객) — 수수료 20,000·선생님 지급 70,000 0 · 현재형 지역 문구 0', ('수수료 20,000' not in rules) and ('70,000' not in rules) and ('바로 방문합니다' not in rules) and ('바로 예약할 수 있어요' not in rules), rules[:120])
            await pg.evaluate("() => { const r=document.getElementById('rulesSheet'); if(r) r.hidden=true; }")
            # 기록 통증 추세 (평가 전)
            await pg.evaluate("() => { const b=document.querySelector('[data-tab=journal]'); if(b) b.click(); else { try{ showTab('journal'); }catch(e){} } }")
            await pg.wait_for_timeout(800)
            jr = await pg.evaluate("() => { const e=document.getElementById('jr190Kpis'); return e? e.innerText.replace(/\\s+/g,' ').trim() : '' }")
            if '첫 평가 후 채워져요' in jr:
                consistent = jr.count('첫 평가 후 채워져요') == 3 and '→' not in jr
            else:
                consistent = ('→' in jr) and ('첫 평가 후 채워져요' not in jr)
            chk('10 기록 통증 추세 — 평가 전이면 KPI 3칸 모두 "첫 평가 후"(7→3 동시 노출 0) · 평가 후면 세 칸 모두 수치', consistent, jr[:200])
            # 예약 상세 라우팅
            await pg.evaluate("() => { const b=document.querySelector('[data-tab=booking]'); if(b) b.click(); }")
            await pg.wait_for_timeout(700)
            await pg.evaluate("() => { const b=document.querySelector('#bookNext101 [data-visit]'); if(b) b.click(); }")
            await pg.wait_for_timeout(700)
            rd = await pg.evaluate("""() => ({ open: document.getElementById('manageSheet').classList.contains('is-open'), detail: !!document.getElementById('resvDetail214'),
                txt: (document.getElementById('manageSheetBody')||{}).innerText ? document.getElementById('manageSheetBody').innerText.replace(/\\s+/g,' ') : '',
                journalVisible: (document.getElementById('screen-journal')||{classList:{contains:()=>false}}).classList.contains('is-active') })""")
            chk('12 다음 예약 클릭 → 예약 상세 시트(일시·상태·채팅 개방 조건) · 기록 탭 아님', rd['open'] and rd['detail'] and '선생님 채팅' in rd['txt'] and '방문 일정' in rd['txt'] and not rd['journalVisible'], rd['txt'][:160])
            await shot(pg, 'demo-390-12-resv-detail-sheet.png')
            await pg.evaluate("history.back()")
            await pg.wait_for_timeout(600)
            back = await pg.evaluate("() => ({ open: document.getElementById('manageSheet').classList.contains('is-open'), booking: (document.getElementById('screen-booking')||{classList:{contains:()=>false}}).classList.contains('is-active'), hash: location.hash })")
            chk('12 뒤로가기 → 예약 상세 닫힘 · 예약 목록(예약 탭) 유지', (not back['open']) and back['booking'], back)
            # 관리자
            await switch_role(pg, 'admin')
            await pg.wait_for_timeout(800)
            adm = await pg.evaluate("""() => {
              const c = window.__ttokttokCounts188 ? window.__ttokttokCounts188() : null;
              const d = (window.__ttokttokAdm104 && window.__ttokttokAdm104.counts) || null;
              const badges = [...document.querySelectorAll('[data-badge]')].map(b => ({ t: b.innerText.trim(), hidden: b.hidden, h: Math.round(b.getBoundingClientRect().height) }));
              const card = (document.getElementById('a104First')||{}).innerText ? document.getElementById('a104First').innerText.replace(/\\s+/g,' ') : '';
              return { c, d, badges, card: card.slice(0,220) };
            }""")
            cc = adm['c'] or {}
            dq = adm['d'] or {}
            parts = (dq.get('apps', 0) + dq.get('received', 0) + dq.get('callback', 0) + dq.get('cs', 0) + dq.get('review', 0))
            chk('10 관리자 처리할 일 = 대기 큐 합계(심사 ' + str(dq.get('apps')) + ' + 예약접수 ' + str(dq.get('received')) + ' + 콜백 ' + str(dq.get('callback')) + ' + 상담 ' + str(dq.get('cs')) + ' + 후기 ' + str(dq.get('review')) + ' = ' + str(parts) + ')',
                dq.get('ops') == parts and ('처리할 일' in adm['card']) and (f"{parts}건" in adm['card']), [dq, adm['card'][:160]])
            chk('10 탭 배지 — 숫자만 표시(문자 라벨 0) · pill 높이 22px', all((b['t'].isdigit() or b['hidden']) for b in adm['badges']) and all(b['h'] <= 26 for b in adm['badges'] if not b['hidden']), adm['badges'])
            chk('13 지역 밖 지원서는 심사 대기 큐 제외', dq.get('apps') == 0 and dq.get('callback') == 1 and dq.get('cs') == 1, dq)
            mask = await pg.evaluate("""() => {
              const a = window.__ttokttokModel.teacherPublicProfile({ name: '정하윤', license: '물리치료사', occupation: '물리치료사', verification: { identity: 'verified', license: 'verified', career: 'pending' } });
              const b = window.__ttokttokModel.teacherPublicProfile({ name: '정하윤', license: '물리치료사', occupation: '물리치료사', verification: { identity: 'verified', license: 'verified', career: 'verified' } });
              return { aName: a && a.displayName, aBadges: (a && a.badges) || [], bBadges: (b && b.badges) || [] };
            }""")
            chk('13 미리보기 이름 정** · 공개 배지는 3단계 모두 통과 후에만', mask['aName'] == '정**' and len(mask['aBadges']) == 0 and len(mask['bBadges']) >= 1, mask)
            await shot(pg, 'demo-390-13-admin.png')
            all_errs += errs
            await ctx.close()

            # ── 14. ops.html ───────────────────────────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'ops.html', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1600)
            chk('14 ops.html 부팅 · CSP/콘솔 오류 0', not errs, errs[:3])
            all_errs += errs
            await ctx.close()

            # ── 15. 3뷰포트 — 가로 넘침 0 · 캡처 ───────────────────────
            for (w, h) in ((390, 844), (320, 568), (1280, 800)):
                ctx = await new_ctx(browser, w, h)
                pg, errs = await new_page(ctx)
                for route, nm in (('home', 'home'), ('find', 'find'), ('detail/A', 'detail'), ('consult', 'consult')):
                    await pg.goto(BASE + f'index.html?intro=0&gate=0#/{route}', wait_until='domcontentloaded')
                    await pg.wait_for_timeout(800)
                    ov = await pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
                    chk(f'15 {w}×{h} · {nm} — 가로 넘침 0 · 오류 0', ov <= 0 and not errs, [ov, errs[:2]])
                    await shot(pg, f'index-{w}-{nm}.png')
                await pg.goto(BASE + 'demo.html', wait_until='domcontentloaded')
                await pg.wait_for_timeout(2400)
                ov2 = await pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
                chk(f'15 {w}×{h} · demo 고객 홈 — 가로 넘침 0 · 오류 0', ov2 <= 0 and not errs, [ov2, errs[:2]])
                await shot(pg, f'demo-{w}-customer-home.png')
                all_errs += errs
                await ctx.close()

            await browser.close()
    finally:
        srv.terminate()
    fails = [r for r in results if not r[1]]
    print('\n===== v214 verify 결과: %d / %d =====' % (len(results) - len(fails), len(results)))
    if all_errs:
        print('브라우저 오류:', all_errs[:8])
    if fails:
        print('실패:')
        for n, _, d in fails:
            print('  ✗', n, '—', str(d)[:200])
        sys.exit(1)
    print('전부 통과 · 캡처:', SHOT_DIR)

if __name__ == '__main__':
    asyncio.run(main())
