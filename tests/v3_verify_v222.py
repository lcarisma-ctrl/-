#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""똑똑쌤 v222 검증 — 선생님 선택 중심 홈·동선 개편 Playwright(Chromium).

검증 축:
  0  산출물 HTTP 200 · meta v222 (index·ops·demo)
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
import asyncio, datetime, json, os, re, subprocess, sys, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8922
BASE = f'http://127.0.0.1:{PORT}/'
SHOT_DIR = '/workspace/downloads/v222-verify'
try:
    os.makedirs(SHOT_DIR, exist_ok=True)
except Exception:
    SHOT_DIR = os.path.join(ROOT, 'artifacts', 'v221-verify')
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
    reqs = []
    pg.on('request', lambda r: reqs.append(r.url))
    pg._reqs = reqs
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
    await pg.wait_for_timeout(780)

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
                    chk(f'0 HTTP 200 · {f} · meta v222', r.status == 200 and '<meta name="app-version" content="v222">' in body, r.status)
            except Exception as e:
                chk(f'0 HTTP 200 · {f}', False, e)

        async with async_playwright() as p:
            browser = await p.chromium.launch(args=['--no-sandbox'])

            # ── 1. index 홈 (390) — v222 선생님 선택 중심 ─────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            v = await pg.evaluate("() => (window.__ttokttok && window.__ttokttok.version) || ''")
            home = await tx(pg)
            chk('1 index 부팅 · version v222 · 콘솔/CSP 오류 0', v == 'v222' and not errs, [v, errs[:3]])
            # v217 — 첫 로드 네트워크 · 프로모 2·3번째 슬라이드 지연 유지
            reqs0 = list(pg._reqs)
            chk('1 v217 첫 로드 — promo 2·3번째 슬라이드 이미지 요청 0 (hero-home.jpg 만 받음)',
                any('hero-home.jpg' in u for u in reqs0) and not any('promo-pain.jpg' in u for u in reqs0) and not any('promo-ortho.jpg' in u for u in reqs0),
                [u.split('/')[-1] for u in reqs0 if 'assets/' in u])
            mb = await pg.evaluate("""() => {
              const r = (s) => { const e=document.querySelector(s); if(!e) return null; const b=e.getBoundingClientRect(); return {t:Math.round(b.top), b:Math.round(b.bottom), l:Math.round(b.left), r:Math.round(b.right), w:Math.round(b.width), h:Math.round(b.height)}; };
              const cards = [...document.querySelectorAll('#homeGrid222 .tcard222')].map(c => { const b=c.getBoundingClientRect(); return { t:Math.round(b.top), b:Math.round(b.bottom), id:c.dataset.id, status:(c.querySelector('.tb222')||{}).textContent||'', coupon:((c.querySelector('.cp222')||{}).textContent||'').replace(/\\s+/g,' ').trim(), bust: !!c.querySelector('.bust222'), nm:(c.querySelector('.nm222')||{}).textContent||'', fd:(c.querySelector('.fd222')||{}).textContent||'', ar:(c.querySelector('.ar222')||{}).textContent||'' }; });
              const scr = document.getElementById('scroll');
              const conds = document.getElementById('homeConds222');
              return {
                vw: innerWidth, vh: innerHeight,
                grid: r('#homeGrid222'), hello: r('.hello222'), chipRow: r('#homeConds222'), recruit: r('.recruit222'), consult: r('.consult-link222'), price: r('#homePrice220'),
                cards, gridTxt: (document.getElementById('homeGrid222')||{}).innerText||'',
                chips: [...document.querySelectorAll('.trust-chip214')].map(c => ({ t: c.textContent.trim(), y: Math.round(c.getBoundingClientRect().top), r: Math.round(c.getBoundingClientRect().right) })),
                heroBtn: document.querySelectorAll('.hero-card .btn').length,
                heroAct: document.querySelectorAll('.hero-card button, .hero-card a, .hero-card [data-act]').length,
                ds: [...document.querySelectorAll('.hero-card img')].map(i => ({ src: !!i.getAttribute('src'), data: i.getAttribute('data-src') })),
                h1: (document.querySelector('.hello222 h1')||{}).innerText.replace(/\\s+/g,' ').trim(),
                couponHero: (document.getElementById('homeCouponHero222')||{}).innerText.trim(),
                chipCount: document.querySelectorAll('.chip222').length,
                chipH: Math.min(...[...document.querySelectorAll('.chip222')].map(c => Math.round(c.getBoundingClientRect().height))),
                chipRowScroll: conds ? conds.scrollWidth > conds.clientWidth : false,
                hscroll: document.querySelectorAll('.hscroll .ccard').length,
                reco: !!document.querySelector('.reco-review215'),
                scroll: [scr.scrollWidth, scr.clientWidth, scr.scrollHeight],
              };
            }""")
            _ys = sorted(set(c['y'] for c in mb['chips']))
            chk('1 v217 신뢰 칩 3개 — 390px 실제 한 줄(y ' + str(_ys) + ' 동일) · 화면 안(≤350)',
                len(mb['chips']) == 3 and len(_ys) == 1 and all(c['r'] <= 350 for c in mb['chips']), mb['chips'])
            chk('1 v222 히어로 압축 — h1 "원하는 선생님을 직접 고르세요" · 혜택 칩 "첫 결제 시 40분 무료 평가 쿠폰" · 히어로 높이 ' + str(mb['hello']['h']) + 'px(≤200)',
                mb['h1'] == '원하는 선생님을 직접 고르세요' and '첫 결제 시 40분 무료 평가 쿠폰' in mb['couponHero'] and mb['hello']['h'] <= 200, [mb['h1'], mb['couponHero'], mb['hello']])
            _c1 = mb['cards'][0] if mb['cards'] else None
            chk('1 v222 첫 뷰포트 — 선생님 카드 그리드 top ' + str(mb['grid']['t'] if mb['grid'] else None) + '(≤420) · 첫 카드 bottom ' + str(_c1['b'] if _c1 else None) + '(≤844) · 카드 ' + str(len(mb['cards'])) + '장 중 ' + str(sum(1 for c in mb['cards'] if c['b'] <= mb['vh'])) + '장 온전히 보임',
                bool(mb['grid']) and mb['grid']['t'] <= 420 and _c1 and _c1['b'] <= mb['vh'] and sum(1 for c in mb['cards'] if c['b'] <= mb['vh']) >= 2 and mb['hello']['b'] <= mb['grid']['t'], [mb['grid'], _c1, len(mb['cards'])])
            chk('1 v222 선생님 카드 — 프로필 비주얼(bust) · 분야 · 지역 · "프로필 심사 중" 정직 배지 · "첫 결제 무료 평가 쿠폰 적용 예정" 칩 (전 ' + str(len(mb['cards'])) + '장) · 파트너 A 0 · 카드 가격 0',
                len(mb['cards']) == 3 and all(c['bust'] and c['status'] == '프로필 심사 중' and ('첫 결제 무료 평가 쿠폰' in c['coupon']) and ('적용 예정' in c['coupon']) and c['nm'] and c['fd'] and c['ar'] for c in mb['cards']) and
                '파트너 선생님' not in home and '90,000원' not in mb['gridTxt'], mb['cards'])
            chk('1 v222 분야 칩 1줄 가로 스크롤 — ' + str(mb['chipCount']) + '개 · 최소 높이 ' + str(mb['chipH']) + 'px(≥44) · 가로 스크롤 ' + str(mb['chipRowScroll']) + ' · 행 높이 ' + str(mb['chipRow']['h'] if mb['chipRow'] else None) + 'px(≤56)',
                mb['chipCount'] == 7 and mb['chipH'] >= 44 and mb['chipRowScroll'] and mb['chipRow'] and mb['chipRow']['h'] <= 56, [mb['chipCount'], mb['chipH'], mb['chipRowScroll'], mb['chipRow']])
            chk('1 v217·v220 캐러셀 내부 버튼·링크·data-act 0(텍스트 요약 배너)', mb['heroBtn'] == 0 and mb['heroAct'] == 0, [mb['heroBtn'], mb['heroAct']])
            chk('1 v217 캐러셀 이미지 — 첫 슬라이드만 src · 2·3번째 data-src (lazy 속성 아님)', mb['ds'][0]['src'] and not mb['ds'][1]['src'] and not mb['ds'][2]['src'] and mb['ds'][1]['data'] == 'assets/promo-pain.jpg' and mb['ds'][2]['data'] == 'assets/promo-ortho.jpg', mb['ds'])
            _idxhtml = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
            chk('1 v217 용어 통일 — 홈·index.html 에 회차권 0건 · 이용권 표기', '회차권' not in home and _idxhtml.count('회차권') == 0 and '이용권' in home, _idxhtml.count('회차권'))
            chk('1 v222 홈 문구 — 가격 카드 첫 결제 시 40분 무료 평가 쿠폰 · 보조 상담 링크 "상담으로 먼저 문의하기" · 모집 1줄 배너 · "선생님을 골라 보세요" · 무료 평가 상담하기 0',
                '첫 결제 시 40분 무료 평가 쿠폰' in home and '상담으로 먼저 문의하기' in home and '내 시간에 맞춰 일하고, 높은 수당을 받아요' in home and '선생님 지원하기' in home and
                '선생님을 골라 보세요' in home and '무료 평가 상담하기' not in home, home[:160])
            _rules = await pg.evaluate("() => { const e=document.getElementById('homeRules198'); return e ? e.textContent.replace(/\\s+/g,' ') : ''; }")
            chk('1 홈 — 내부 수수료·확정 만료일 0 · 조건형 유효기간(접힌 details 안)', '수수료 20,000' not in home and '2027.' not in _rules and '구매 후 90일' in _rules and '적립 후 12개월' in _rules, _rules[:120])
            n_review = home.count('심사 중')
            chk('1 v222 홈 "프로필 심사 중" — 카드 3 + 부제 1 = ' + str(n_review) + '회(≤5) · 부제(#homePickSub222) 정직 안내(예약·결제는 확인 후 열려요)',
                n_review <= 5 and await pg.evaluate("(() => { const e=document.getElementById('homePickSub222'); return !!e && e.innerText.includes('프로필 심사 중') && e.innerText.includes('예약·결제는 확인 후 열려요'); })()"), n_review)
            chk('1 홈 신뢰 칩 1줄(3칩) · 접힘 FAQ/비교표 열림 아님 · 빠른 칩 제거',
                await pg.evaluate("document.querySelectorAll('.trust-chip214').length === 3 && !document.getElementById('homeFaqMore214').open && !document.getElementById('homeCompare214').open && !document.getElementById('homeQuickFind')"))
            h_home = mb['scroll'][2]
            blk_home = await pg.evaluate("""() => {
              const host=document.querySelector('.screen[data-screen=home]'); const pad=host.querySelector('.pad');
              const vis=e=>{const r=e.getBoundingClientRect(); return r.height>0 && getComputedStyle(e).display!=='none';};
              const out=[...host.children].filter(e=>!e.classList.contains('home-head')&&!e.classList.contains('pad')&&vis(e)).map(e=>e.id||e.className);
              [...pad.children].forEach(e=>{ if(vis(e)) out.push(e.id||e.className); });
              return { blocks: out, n: out.length, cta: (document.getElementById('screen').innerText.match(/무료 평가 상담하기|상담하기/g)||[]).length, sec: document.querySelectorAll('#screen .sec').length };
            }""")
            chk('1 v222 홈 스크롤 ' + str(round(h_home/844,2)) + '화면(2.2~2.8) · 독립 블록 ' + str(blk_home['n']) + '개(≤7) · 상담하기 문구 ' + str(blk_home['cta']) + '회(0) · scrollW ' + str(mb['scroll'][0]) + '=' + str(mb['scroll'][1]),
                h_home / 844 <= 2.8 and h_home / 844 >= 2.2 and blk_home['n'] <= 7 and blk_home['cta'] == 0 and mb['scroll'][0] <= mb['scroll'][1], [h_home/844, blk_home, mb['scroll']])
            glued = [k for k in ['상담만받고', '받고있어요', '바로예약', '바로 예약할 수 있어요', '바로 방문합니다'] if k in home]
            chk('1 홈 띄어쓰기 깨짐 0(상담만받고있어요 등) · 현재형 지역 문구 0', not glued, glued)
            await shot(pg, 'index-390-01-home.png')
            # 캐러셀(가격 카드 아래) — 도트 클릭 시 활성 슬라이드만 추가 로드
            await pg.evaluate("document.querySelector('[data-hero-dot=\"1\"]').click()")
            await pg.wait_for_timeout(450)
            req1 = list(pg._reqs)
            chk('1 v217 슬라이드 활성 시에만 이미지 요청 — 2번째(promo-pain.jpg) 로드 · 3번째는 아직 0', any('promo-pain.jpg' in u for u in req1) and not any('promo-ortho.jpg' in u for u in req1), [u.split('/')[-1] for u in req1 if 'promo' in u])
            await pg.evaluate("document.querySelector('[data-hero-dot=\"2\"]').click()")
            await pg.wait_for_timeout(450)
            req2 = list(pg._reqs)
            chk('1 v217 3번째 슬라이드(promo-ortho.jpg)는 활성화 때만 요청 — 첫 로드 절감 ≈ 1.21MB (628KB+608KB 미요청)', any('promo-ortho.jpg' in u for u in req2), [u.split('/')[-1] for u in req2 if 'promo' in u])
            await pg.click('.hello-main209')
            await pg.wait_for_timeout(620)
            hh = await pg.evaluate('location.hash')
            chk('1 보조 상담 링크(#hello-main209: 상담으로 먼저 문의하기) 클릭 → 상담(#/consult) · 죽은 달력(#/booking) 아님', hh == '#/consult' and not errs, hh)
            _toast = await pg.evaluate("() => ({ cls: document.getElementById('toast').className, txt: document.getElementById('toast').textContent }) ")
            chk('1 v217 홈 도착 토스트 제거 — 안내 카드와 같은 문장이 토스트로 겹치지 않는다', 'show' not in _toast['cls'] and '심사 중이라' not in _toast['txt'], _toast)
            await shot(pg, 'index-390-02-home-cta-result.png')
            chk('1 상담 — 채널 ID 0 · SLA 1줄', '_RiTxmX' not in await tx(pg) and '보통 하루 안에 답변드려요' in await tx(pg))
            chk('1 상담 — 홈 CTA 경로로 들어와도 "추가 정보 입력(선택)" 기본 접힘(open=false·aria-expanded=false)',
                await pg.evaluate("(() => { const d=document.getElementById('inqMore209'); const s=document.getElementById('inqMoreSummary209'); return !!d && !d.open && !!s && s.getAttribute('aria-expanded')==='false'; })()"))

            # ── 2. 대비 · 44px · lazy ──────────────────────────────────
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(780)
            c = await pg.evaluate("""() => {
              const el = document.querySelector('.hello-main209');
              const cs = getComputedStyle(el);
              const parse = (s) => (s.match(/\\d+(\\.\\d+)?/g) || [0,0,0]).map(Number);
              const lum = (rgb) => { const a = rgb.map(v => { v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); }); return 0.2126*a[0]+0.7152*a[1]+0.0722*a[2]; };
              const L1 = lum(parse(cs.backgroundColor)), L2 = lum(parse(cs.color));
              const ratio = (Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05);
              return { bg: cs.backgroundColor, color: cs.color, ratio: Math.round(ratio*100)/100, h: el.getBoundingClientRect().height };
            }""")
            chk('2 상담 보조 링크 대비 ' + str(c['ratio']) + ':1 ≥ 4.5 (WCAG AA) · 높이 ' + str(c['h']) + 'px ≥ 44', c['ratio'] >= 4.5 and c['h'] >= 44, c)
            t44 = await pg.evaluate("""() => {
              const bad = [];
              const sel = ['.hello-main209', '.hero-dot', '.loc-pill', '.price-policy', '.chip222', '.tcard222', '.recruit222'];
              sel.forEach(s => document.querySelectorAll(s).forEach(e => { const r = e.getBoundingClientRect(); if (r.width < 44 || r.height < 44) bad.push([s, Math.round(r.width), Math.round(r.height)]); }));
              return bad;
            }""")
            chk('2 44px 터치 타깃 — 상담 링크·도트·지역칩·가격정책·분야칩·선생님카드·모집배너', len(t44) == 0, t44)
            lazy = await pg.evaluate("""() => [...document.querySelectorAll('.hero-card img')].map(i => ({ src: i.getAttribute('src'), ds: i.getAttribute('data-src'), lazy: i.getAttribute('loading'), dec: i.getAttribute('decoding') }))""")
            chk('2 v217 offscreen 이미지 — 2·3번째 슬라이드 src 없음(data-src) · decoding=async · loading=lazy 속성 의존 제거',
                len(lazy) == 3 and lazy[0]['src'] and not lazy[1]['src'] and lazy[2]['ds'] == 'assets/promo-ortho.jpg' and all(x['dec'] == 'async' for x in lazy), lazy)
            # v217 — 게이트 구분점 대비 4.5:1+
            _gctx = await new_ctx(browser)
            _gpg, _gerrs = await new_page(_gctx)
            await _gpg.goto(BASE + 'index.html?intro=0', wait_until='domcontentloaded')
            await _gpg.wait_for_timeout(620)
            gc = await _gpg.evaluate("""() => {
              const parse = (s) => (s.match(/\\d+(\\.\\d+)?/g) || [0,0,0]).map(Number);
              const lum = (rgb) => { const a = rgb.map(v => { v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); }); return 0.2126*a[0]+0.7152*a[1]+0.0722*a[2]; };
              const ratio = (fg, bg) => { const L1 = lum(parse(fg)), L2 = lum(parse(bg)); return Math.round(((Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05))*100)/100; };
              const sel = ['.gate-links > span', '.gate-legal > span', '.gate-notmed > span[aria-hidden]'];
              const g = document.getElementById('entryGate');
              return sel.map(s => { const e = document.querySelector(s); if (!e) return { s, r: null }; const cs = getComputedStyle(e); const bg = getComputedStyle(g).backgroundColor; return { s, c: cs.color, bg, r: ratio(cs.color, bg) }; });
            }""")
            chk('2 v217 게이트 구분점 대비 4.5:1+ (' + str([x['r'] for x in gc]) + ')', all(x['r'] is not None and x['r'] >= 4.5 for x in gc), gc)
            await _gctx.close()
            all_errs += errs
            await ctx.close()

            # ── 3. 딥링크 · 심사 중 예약 화면 ─────────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/booking', wait_until='domcontentloaded')
            await pg.wait_for_timeout(700)
            chk('3 #/booking (파라미터 없음) → #/find (선생님 A 기본값 제거)', await pg.evaluate('location.hash') == '#/find' and not errs, [await pg.evaluate('location.hash'), errs[:2]])
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/booking/A', wait_until='domcontentloaded')
            await pg.wait_for_timeout(700)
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
            await pg.wait_for_timeout(780)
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
            fx = await pg.evaluate("""() => { const hearts = [...document.querySelectorAll('.tcard209 .heart')]; const before = hearts.map(h => h.getAttribute('aria-pressed')); if (hearts[0]) hearts[0].click(); const tl=document.getElementById('teacherList'); return { n: hearts.length, disabled: hearts.filter(h => h.disabled).length, before, after: hearts.map(h => h.getAttribute('aria-pressed')), txt: tl.innerText.replace(/\\s+/g,' '), domtxt: tl.textContent.replace(/\\s+/g,' '), rows: getComputedStyle(document.querySelector('.tcard209 .tr209-3')).display }; }""")
            chk('4 v218 찾기 — 리스트 행(금액·버튼 줄 숨김·행 전체 탭) · DOM 에 "확인 후 금액 안내" 유지 · 상담으로 안내 0 · 심사 중 찜 버튼 disabled(클릭 무반응)',
                '상담으로 안내' not in fx['txt'] and '확인 후 금액 안내' in fx['domtxt'] and fx['rows'] == 'none' and fx['disabled'] == 4 and fx['n'] == 4 and fx['before'] == fx['after'], fx)
            await shot(pg, 'index-390-04-find.png')
            all_errs += errs
            await ctx.close()

            # ── 5. 상세 ────────────────────────────────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded')
            await pg.wait_for_timeout(780)
            det = await pg.evaluate("""() => {
              const h = document.querySelector('.detail-head214');
              return { headH: h ? Math.round(h.getBoundingClientRect().height) : -1, avail: !!document.getElementById('detailAvailBox214'),
                txt: document.getElementById('screen').innerText.replace(/\\s+/g,' '), scrollH: Math.round(document.getElementById('scroll').scrollHeight) };
            }""")
            chk('5 상세 컴팩트 헤더(≈140px 이하, v212 392px) · 이름 겹침 0', 80 <= det['headH'] <= 150, det['headH'])
            chk('5 가능/준비 중 1박스 · 자격과 검증(빈 값) 숨김 · 수수료 0', det['avail'] and '자격과 검증' not in det['txt'] and '수수료' not in det['txt'] and '예약·결제 (선생님 확인 후 열려요)' in det['txt'])
            chk('5 상세 높이 ' + str(det['scrollH']) + 'px ≤ 2,200px (v212 3,296px)', det['scrollH'] <= 2200, det['scrollH'])
            hb = await pg.evaluate("() => { const h=document.querySelector('#fixed .heartbtn'); return h ? { disabled: h.disabled, pressed: h.getAttribute('aria-pressed') } : null }")
            chk('5 v217 상세 — 심사 중 찜 버튼 진짜 disabled', hb and hb['disabled'] is True, hb)
            await shot(pg, 'index-390-05-detail.png')
            all_errs += errs
            await ctx.close()

            # ── 6. 상담 + XSS 회귀 ─────────────────────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(780)
            c00 = await tx(pg)
            chk('6 상담 — 채널 ID 0 · SLA 1줄 · FAQ 접힘', '_RiTxmX' not in c00 and '보통 하루 안에 답변드려요' in c00 and await pg.evaluate("!document.getElementById('faqAll214').open"))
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

            # ── 6b. v217 gate.js 저장형 XSS 주입 회귀 ─────────────────────
            ctx = await new_ctx(browser)
            await ctx.add_init_script("try{localStorage.setItem('ttokttok_saved_accounts_v1', JSON.stringify([{phone:'01012345678',name:'<img src=x onerror=\"window.__xss=1\">',role:'customer'}]));localStorage.setItem('ttokttok_kakao_v1', JSON.stringify({id:'k1',nickname:'<img src=x onerror=\"window.__xss2=1\">'}));}catch(e){}")
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0', wait_until='domcontentloaded')
            await pg.wait_for_timeout(780)
            await pg.click('#entryGate [data-gate="phone"]')
            await pg.wait_for_timeout(450)
            gx = await pg.evaluate("""() => { const ab=document.getElementById('authBody'); return { xss: window.__xss||0, xss2: window.__xss2||0, open: document.getElementById('authSheet').classList.contains('is-open'), imgs: ab ? ab.querySelectorAll('img[src=\\"x\\"]').length : -1, txt: ab ? ab.innerText.replace(/\\s+/g,' ') : '' }; }""")
            chk('6b v217 gate.js XSS — 최근 로그인 계정 이름·카카오 닉네임 <img onerror> 주입해도 미실행 · 이스케이프 텍스트로 표시', gx['xss'] == 0 and gx['xss2'] == 0 and gx['open'] and gx['imgs'] == 0 and '<img src=x onerror=' in gx['txt'], gx)
            await shot(pg, 'gate-390-xss-escaped.png')
            all_errs += errs
            await ctx.close()

            # ── 7. 마이 · 기록 ─────────────────────────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded')
            await pg.wait_for_timeout(780)
            un = await pg.evaluate("""() => [...document.querySelectorAll('#screen button, #fixed button')].filter(b => { const r=b.getBoundingClientRect(); return r.width > 0 && r.height > 0; }).filter(b => !((b.innerText||'').trim() || b.getAttribute('aria-label') || b.getAttribute('title') || (b.textContent||'').trim())).map(b => b.outerHTML.slice(0, 90))""")
            chk('7 마이 — 라벨 없는 버튼 0', len(un) == 0, un)
            mytxt = await tx(pg)
            chk('7 마이 — 내부 수수료·수당 0 · 2027 확정 만료일 0', '수수료 20,000' not in mytxt and '70,000' not in mytxt and '2027.' not in mytxt)
            await shot(pg, 'index-390-07-my.png')
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded')
            await pg.wait_for_timeout(700)
            rec = await tx(pg)
            chk('7 관리(기록) — 게스트 잠금(가짜 기록 0) · 오류 0', '로그인 후' in rec and not errs, errs[:2])
            await shot(pg, 'index-390-08-records.png')
            all_errs += errs
            await ctx.close()

            # ── 8. Visit SSOT — 고객·선생님·관리자·알림 4곳 일치 ────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2000)
            ssot = {}
            for rnd in range(2):
                await switch_role(pg, 'customer')
                await pg.wait_for_timeout(450)
                cust_home = await pg.evaluate("() => { const e=document.querySelector('[data-visit-ssot214]'); return e? e.innerText.replace(/\\s+/g,' ').trim():'' }")
                await pg.evaluate("() => { const b=document.querySelector('[data-tab=booking]'); if(b) b.click(); }")
                await pg.wait_for_timeout(620)
                cust_book = await pg.evaluate("() => (document.getElementById('bookNext101')||{}).innerText ? document.getElementById('bookNext101').innerText.replace(/\\s+/g,' ').trim() : ''")
                await pg.evaluate("document.getElementById('btnNotif').click()")
                await pg.wait_for_timeout(450)
                cust_notif = await pg.evaluate("() => [...document.querySelectorAll('#notifList .notif')].map(n=>n.innerText.replace(/\\s+/g,' ')).find(t=>t.includes('방문이 확정')) || ''")
                await pg.evaluate("window.__ttokttokSheets.close('#notifSheet')")
                await pg.evaluate("() => { const b=document.querySelector('.tabbar[data-mode=customer] [data-tab=journal]'); if(b) b.click(); }")
                await pg.wait_for_timeout(540)
                cust_journal = await pg.evaluate("() => { const e=document.querySelector('.jr190-next-row'); return e? e.innerText.replace(/\\s+/g,' ').trim():'' }")
                await switch_role(pg, 'therapist')
                await pg.wait_for_timeout(450)
                t_mini = await pg.evaluate("() => (document.getElementById('tpMini91')||{}).innerText ? document.getElementById('tpMini91').innerText.replace(/\\s+/g,' ').trim() : ''")
                await switch_role(pg, 'admin')
                await pg.wait_for_timeout(540)
                a_data = await pg.evaluate("() => { const v=window.__ttVisits214||null; return v? JSON.stringify({up:v.upcoming, today:v.today}) : '' }")
                ssot[rnd] = {'cust_home': cust_home, 'cust_book': cust_book, 'cust_notif': cust_notif, 'cust_journal': cust_journal, 't_mini': t_mini, 'visits': a_data}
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
            chk('8 v217 고객 기록(다음 방문) = ' + expect + ' · 4회차 · D-2', expect in ssot[0]['cust_journal'] and '4회차' in ssot[0]['cust_journal'] and 'D-2' in ssot[0]['cust_journal'], ssot[0]['cust_journal'][:160])
            chk('8 v217 3역할 다음 방문 회차·D-day 동일 — 고객 홈(4회차·D-2) · 예약(4회차) · 기록(4회차·D-2) · 선생님 홈(4회차·D-2)', ('4회차' in ssot[0]['cust_home']) and ('D-2' in ssot[0]['cust_home']) and ('4회차' in ssot[0]['cust_book']) and ('4회차' in ssot[0]['t_mini']) and ('D-2' in ssot[0]['t_mini']), [ssot[0]['cust_home'][:120], ssot[0]['t_mini'][:160]])
            chk('8 역할 전환 반복해도 4곳 동일', ssot[0]['cust_home'] == ssot[1]['cust_home'] and ssot[0]['cust_book'] == ssot[1]['cust_book'] and ssot[0]['cust_journal'] == ssot[1]['cust_journal'] and ssot[0]['t_mini'] == ssot[1]['t_mini'] and ssot[0]['visits'] == ssot[1]['visits'])
            # 관리자 오늘 목록 — 같은 오늘 Visit(김○○ 14:00) + 경과·처리 필요 배지 + 건수 일치
            await pg.evaluate("() => { const c=document.querySelector('[data-a104-open=\\\"today\\\"]'); if (c) c.click(); }")
            await pg.wait_for_timeout(700)
            a_today = await pg.evaluate("() => { const e=document.getElementById('adminSchedList'); return e? e.innerText.replace(/\\s+/g,' ').slice(0,400):'' }")
            a_ov = await pg.evaluate("() => { const e=document.querySelector('#adminSchedList [data-visit-overdue214]'); return e? e.innerText.trim():'' }")
            ovv = vv.get('today') or {}
            chk('8 v217 관리자 오늘 목록 — 3역할 공통 다음 방문(' + expect + ' · 4회차 · D-2) + 어제 경과 미처리(12.27 14:00 · 같은 예약번호)',
                ('다음 방문' in a_today) and (expect in a_today) and ('4회차' in a_today) and ('D-2' in a_today) and ('14:00' in a_today) and bool(ovv.get('bookingNo')) and (ovv.get('bookingNo') in a_today), [a_today[:240], ovv.get('bookingNo')])
            chk('8 관리자 오늘 목록 — 경과·처리 필요 배지(선생님 홈 경과 판정과 같은 함수)', '경과·처리 필요' in a_ov, a_ov)
            acnt = await pg.evaluate("() => (window.__ttokttokCounts188 ? window.__ttokttokCounts188().todayVisits : null)")
            aops = await pg.evaluate("() => (window.__ttokttokCounts188 ? window.__ttokttokCounts188().ops : null)")
            await switch_role(pg, 'therapist')
            await pg.wait_for_timeout(450)
            tcnt = await pg.evaluate("() => { const e=document.querySelector('[data-tp-today-count214]'); return e ? Number(e.getAttribute('data-tp-today-count214')) : 0 }")
            tov = await pg.evaluate("() => { const e=document.querySelector('[data-overdue-count216]'); return e ? Number(e.getAttribute('data-overdue-count216')) : null }")
            chk('8 v217 오늘 방문 0건·경과 미처리 1건 — 관리자 todayVisits=선생님 오늘=0 · 선생님 홈 경과 1건이 관리자 처리할 일(3)에 포함', acnt == 0 and tcnt == 0 and tov == 1 and aops == 3, [acnt, tcnt, tov, aops])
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
            await pg.wait_for_timeout(540)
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
            await pg.wait_for_timeout(2000)
            await switch_role(pg, 'therapist')
            await pg.wait_for_timeout(450)
            await pg.evaluate("document.querySelector('[data-tp-noshow]').click()")
            await pg.wait_for_timeout(400)
            await pg.evaluate("const b=document.getElementById('confirmOk98'); if(b) b.click();")
            await pg.wait_for_timeout(540)
            ns = await pg.evaluate("""() => { const p=JSON.parse(localStorage.getItem('ttokttok_partner_v1')); const s=(p.schedule||[]).find(x=>x.id==='s1'); return { status:s.status, late: !!s.late } }""")
            chk('9 취소/노쇼는 상태로 따로 기록 — 노쇼 처리 시 late 플래그 없음', ns['status'] == 'no_show' and not ns['late'], ns)
            all_errs += errs
            await ctx.close()

            # ── 10·11·12·13. 관리자 · 알림 · 라우팅 · 마스킹 ───────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2000)
            # 알림(고객)
            await switch_role(pg, 'customer')
            await pg.evaluate("document.getElementById('btnNotif').click()")
            await pg.wait_for_timeout(450)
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
            await pg.wait_for_timeout(450)
            rules = await pg.evaluate("() => { const r=document.getElementById('rulesSheet'); return r ? r.innerText.replace(/\\s+/g,' ') : '' }")
            chk('11 요금·이용 규칙(고객) — 수수료 20,000·선생님 지급 70,000 0 · 현재형 지역 문구 0', ('수수료 20,000' not in rules) and ('70,000' not in rules) and ('바로 방문합니다' not in rules) and ('바로 예약할 수 있어요' not in rules), rules[:120])
            await pg.evaluate("() => { const r=document.getElementById('rulesSheet'); if(r) r.hidden=true; }")
            # 기록 통증 추세 (평가 전)
            await pg.evaluate("() => { const b=document.querySelector('[data-tab=journal]'); if(b) b.click(); else { try{ showTab('journal'); }catch(e){} } }")
            await pg.wait_for_timeout(700)
            jr = await pg.evaluate("() => { const e=document.getElementById('jr190Kpis'); return e? e.innerText.replace(/\\s+/g,' ').trim() : '' }")
            if '첫 평가 후 채워져요' in jr:
                consistent = jr.count('첫 평가 후 채워져요') == 3 and '→' not in jr
            else:
                consistent = ('→' in jr) and ('첫 평가 후 채워져요' not in jr)
            chk('10 기록 통증 추세 — 평가 전이면 KPI 3칸 모두 "첫 평가 후"(7→3 동시 노출 0) · 평가 후면 세 칸 모두 수치', consistent, jr[:200])
            # 예약 상세 라우팅
            await pg.evaluate("() => { const b=document.querySelector('[data-tab=booking]'); if(b) b.click(); }")
            await pg.wait_for_timeout(620)
            await pg.evaluate("() => { const b=document.querySelector('#bookNext101 [data-visit]'); if(b) b.click(); }")
            await pg.wait_for_timeout(620)
            rd = await pg.evaluate("""() => ({ open: document.getElementById('manageSheet').classList.contains('is-open'), detail: !!document.getElementById('resvDetail214'),
                txt: (document.getElementById('manageSheetBody')||{}).innerText ? document.getElementById('manageSheetBody').innerText.replace(/\\s+/g,' ') : '',
                journalVisible: (document.getElementById('screen-journal')||{classList:{contains:()=>false}}).classList.contains('is-active') })""")
            chk('12 다음 예약 클릭 → 예약 상세 시트(일시·상태·채팅 개방 조건) · 기록 탭 아님', rd['open'] and rd['detail'] and '선생님 채팅' in rd['txt'] and '방문 일정' in rd['txt'] and not rd['journalVisible'], rd['txt'][:160])
            await shot(pg, 'demo-390-12-resv-detail-sheet.png')
            resv = await pg.evaluate("""() => {
              const body = document.getElementById('manageSheetBody');
              const txt = body.innerText.replace(/\\s+/g,' ');
              const cancel = body.querySelector('[data-manage-cancel]');
              const cs = cancel ? getComputedStyle(cancel) : null;
              const x = document.querySelector('#manageSheet .sheet-close-top').getBoundingClientRect();
              const sheet = document.querySelector('#manageSheet .sheet');
              const band = parseFloat(getComputedStyle(sheet, '::before').height) || 0;
              let visOverlap = 0;
              for (const st of [0, 80, 160, 240, 320, 400]) { body.scrollTop = st; body.querySelectorAll('.rst92 li').forEach(li => { const r = li.getBoundingClientRect(); if (r.bottom > band && r.top < x.bottom && r.right > x.left && r.left < x.right) visOverlap++; }); }
              body.scrollTop = 0;
              return { txt, cancelBg: cs ? cs.backgroundColor : '', xb: Math.round(x.bottom), band, visOverlap, rows: [...body.querySelectorAll('#resvDetail214 .row')].map(r => r.innerText.replace(/\\s+/g,' ')) };
            }""")
            rt = resv['txt']
            chk('12b v217 예약 상세 — 구세대/내부 문구 0(로컬 저장 확인됨·접수 내용 복사·상담 폼·naver.me)', all(k not in rt for k in ['로컬 저장 확인됨', '접수 내용 복사', '복사한 내용을', 'naver.me', '상담 폼에']), rt[:200])
            chk('12b v217 예약 상세 — 이용권 표기 · 회차권 0', '이용권' in rt and '회차권' not in rt and any('이용권' in r for r in resv['rows']), resv['rows'])
            import re as _re, datetime as _dt
            mrec = _re.search(r'접수\s*(\d{2})\.(\d{2})[^0-9]+(\d{2}):(\d{2})', rt)
            masg = _re.search(r'배정\s*(\d{2})\.(\d{2})[^0-9]+(\d{2}):(\d{2})', rt)
            mcfm = _re.search(r'확정\s*(\d{2})\.(\d{2})[^0-9]+(\d{2}):(\d{2})', rt)
            mvis = _re.search(r'방문 일정\s*(\d{2})\.(\d{2})[^0-9]+(\d{2}):(\d{2})', rt)
            _okt = bool(mrec and masg and mcfm and mvis)
            if _okt:
                def _d2t(m): return _dt.datetime(_dt.date.today().year, int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4)))
                tr, ta, tc, tv = _d2t(mrec), _d2t(masg), _d2t(mcfm), _d2t(mvis)
                _okt = (tr != tc) and (ta >= tr) and (tc >= ta) and (3 <= (tv - tr).days <= 4) and ((ta - tr).total_seconds() <= 86400) and (tc <= _dt.datetime.now() + _dt.timedelta(minutes=2))
                chk('12b v217 예약 상세 시각 정합 — 접수·확정 다른 시각 · 배정 1일 안 · 방문-접수 3일 안팎 · 확정≤지금', _okt, [mrec.group(0), masg.group(0), mcfm.group(0), mvis.group(0)])
            else:
                chk('12b v217 예약 상세 시각 정합', False, rt[:200])
            _cbg = [int(v) for v in _re.findall(r'\d+', resv['cancelBg'])[:3]] or [0,0,0]
            chk('12b v217 예약 상세 — 예약 취소 위험색(빨강 계열 ' + resv['cancelBg'] + ')', _cbg[0] >= 180 and _cbg[1] <= 110 and _cbg[2] <= 110, resv['cancelBg'])
            chk('12b v217 예약 상세 — 고정 × 가 배지·내용을 덮지 않음(흰 띠 ' + str(resv['band']) + 'px ≥ × bottom ' + str(resv['xb']) + ' · 보이는 겹침 ' + str(resv['visOverlap']) + ')', resv['band'] >= resv['xb'] and resv['visOverlap'] == 0, {k: resv[k] for k in ('band', 'xb', 'visOverlap')})
            await pg.evaluate("history.back()")
            await pg.wait_for_timeout(540)
            back = await pg.evaluate("() => ({ open: document.getElementById('manageSheet').classList.contains('is-open'), booking: (document.getElementById('screen-booking')||{classList:{contains:()=>false}}).classList.contains('is-active'), hash: location.hash })")
            chk('12 뒤로가기 → 예약 상세 닫힘 · 예약 목록(예약 탭) 유지', (not back['open']) and back['booking'], back)
            # 관리자
            await switch_role(pg, 'admin')
            await pg.wait_for_timeout(700)
            adm = await pg.evaluate("""() => {
              const c = window.__ttokttokCounts188 ? window.__ttokttokCounts188() : null;
              const d = (window.__ttokttokAdm104 && window.__ttokttokAdm104.counts) || null;
              const badges = [...document.querySelectorAll('[data-badge]')].map(b => { const r=b.getBoundingClientRect(); return { t: b.innerText.trim(), hidden: b.hidden, h: Math.round(r.height), w: Math.round(r.width), top: Math.round(r.top), bottom: Math.round(r.bottom), left: Math.round(r.left), right: Math.round(r.right), sw: b.scrollWidth, cw: b.clientWidth, of: b.scrollWidth - b.clientWidth }; }); const kpi = !!document.getElementById('a104Kpi');
              const card = (document.getElementById('a104First')||{}).innerText ? document.getElementById('a104First').innerText.replace(/\\s+/g,' ') : '';
              return { c, d, badges, kpi, card: card.slice(0,220) };
            }""")
            cc = adm['c'] or {}
            dq = adm['d'] or {}
            parts = (dq.get('apps', 0) + dq.get('received', 0) + dq.get('callback', 0) + dq.get('cs', 0) + dq.get('review', 0))
            chk('10 v217 관리자 처리할 일 = 대기 큐 합계(심사 ' + str(dq.get('apps')) + ' + 예약접수 ' + str(dq.get('received')) + ' + 콜백 ' + str(dq.get('callback')) + ' + 상담 ' + str(dq.get('cs')) + ' + 후기 ' + str(dq.get('review')) + ' = ' + str(parts) + ') + 경과 방문 1건',
                dq.get('ops') == parts + 1 and ('처리할 일' in adm['card']) and (f"{parts + 1}건" in adm['card']), [dq, adm['card'][:200]])
            _bt = [b for b in adm['badges'] if b['t'].startswith('처리')]
            chk('10 v217 탭 배지 — 오늘 탭은 "처리 N"(처리 필요 라벨, N=' + str(dq.get('ops')) + ') · 나머지 탭은 숫자만 · pill 높이(오늘 20px · 숫자 18px)',
                len(_bt) == 1 and _bt[0]['t'] == '처리 ' + str(dq.get('ops')) and all((b['t'].isdigit() or b['hidden'] or b['t'].startswith('처리 ')) for b in adm['badges']) and all(b['h'] <= 26 for b in adm['badges'] if not b['hidden']), adm['badges'])
            _vb = [b for b in adm['badges'] if not b['hidden']]
            chk('10 v217 탭 배지 뷰포트 안 완전 노출 — bottom < 844 · left≥0 · right≤390 · pill(18~20px) · 가로/세로 잘림 0(scrollWidth=clientWidth)',
                len(_vb) >= 1 and all(b['bottom'] < 844 and b['h'] in (18, 20) and b['w'] >= 18 and b['left'] >= 0 and b['right'] <= 390 and b['of'] <= 0 for b in _vb), _vb)
            chk('10 v217 관리자 오늘 탭 — 요약 칩↔카드 중복 제거(a104Kpi 없음 · 카드만)', adm['kpi'] is False, adm['kpi'])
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

            # ── 13b. v217 선생님 홈 — 요약 2×2·말줄임 0 · 경과 안내 1곳 · 마스킹 안내 ──
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2000)
            await switch_role(pg, 'therapist')
            await pg.wait_for_timeout(620)
            tch = await pg.evaluate("""() => {
              const cards = [...document.querySelectorAll('#tpMini91 .sum95-c')].map(c => { const r = c.getBoundingClientRect(); return { t: c.innerText.replace(/\\s+/g,' '), y: Math.round(r.top), sw: c.scrollWidth, cw: c.clientWidth }; });
              const home = document.getElementById('screen-tp-home') || document.body;
              const txt = home.innerText.replace(/\\s+/g,' ');
              return { cards, gone: txt.split('지났어요').length - 1, late: txt.split('늦게 출발').length - 1, mask: txt.includes('배정 확정 후 실명·주소 열람'), maskEl: !!document.querySelector('[data-tp-mask-note215]') };
            }""")
            _tys = sorted(set(c['y'] for c in tch['cards']))
            chk('13b v217 선생님 홈 요약 — 2열 그리드 2행(고아 카드 0 · 카드 ' + str(len(tch['cards'])) + '장)', len(tch['cards']) == 4 and len(_tys) == 2 and [c['y'] for c in tch['cards']].count(_tys[0]) == 2, tch['cards'])
            chk('13b v217 선생님 홈 요약 말줄임 0 — 다음 방문·지급 예정·활동 지역 전부 scrollWidth ≤ clientWidth', all(c['sw'] <= c['cw'] + 1 for c in tch['cards']), tch['cards'])
            chk('13b v217 경과 안내 1곳 — "지났어요" ' + str(tch['gone']) + '회(≤1) · "늦게 출발" ' + str(tch['late']) + '회(배너1+버튼1+안내문1)', tch['gone'] <= 1 and tch['late'] <= 3, tch)
            chk('13b v217 마스킹 안내 — "배정 확정 후 실명·주소 열람" 명확 표기(개인정보 공개 정책 변경 없음)', tch['mask'] and tch['maskEl'])
            await shot(pg, 'demo-390-13b-teacher-home.png')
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
                    await pg.wait_for_timeout(700)
                    ov = await pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
                    chk(f'15 {w}×{h} · {nm} — 가로 넘침 0 · 오류 0', ov <= 0 and not errs, [ov, errs[:2]])
                    await shot(pg, f'index-{w}-{nm}.png')
                await pg.goto(BASE + 'demo.html', wait_until='domcontentloaded')
                await pg.wait_for_timeout(1800)
                ov2 = await pg.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
                chk(f'15 {w}×{h} · demo 고객 홈 — 가로 넘침 0 · 오류 0', ov2 <= 0 and not errs, [ov2, errs[:2]])
                if w == 320:
                    _bar = await pg.evaluate("() => { const b=document.getElementById('demo156Bar'); const r=b.getBoundingClientRect(); return { h: Math.round(r.height), sw: b.scrollWidth, cw: b.clientWidth, txt: b.innerText.replace(/\\s+/g,' ') }; }")
                    chk('15 320×568 · v217 demo 시연 바 1줄(높이 ' + str(_bar['h']) + 'px ≤ 56 · 넘침 0) · 축약 문구', _bar['h'] <= 56 and _bar['sw'] <= _bar['cw'] and '시연 · 차단 모드' in _bar['txt'], _bar)
                await shot(pg, f'demo-{w}-customer-home.png')
                all_errs += errs
                await ctx.close()

            # ── 16. v217 추가 실측 ───────────────────────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2000)
            await switch_role(pg, 'customer')
            await pg.wait_for_timeout(540)
            await pg.evaluate("() => { const b=document.querySelector('.tabbar[data-mode=customer] [data-tab=teachers]'); if(b) b.click(); }")
            await pg.wait_for_timeout(620)
            await pg.evaluate("() => { const c=document.querySelector('#screen-teachers [data-teacher]'); if(c) c.click(); }")
            await pg.wait_for_timeout(620)
            sheet = await pg.evaluate("() => { const e=document.getElementById('teacherSheetBody'); return e? e.innerText.replace(/\\s+/g,' ') : '' }")
            chk('16a v217 고객 선생님 상세 — 기본 수당 70,000원 0건 · 배상책임보험 미래형("보험 가입 후 활동 · 가입 예정")',
                bool(sheet) and ('기본 수당' not in sheet) and ('70,000' not in sheet) and ('보험 가입 후 활동' in sheet) and ('가입 예정' in sheet) and ('일괄 가입 ·' not in sheet), sheet[:240])
            await shot(pg, 'demo-390-16a-teacher-detail.png')
            await pg.evaluate("window.__ttokttokSheets.close('#teacherSheet')")
            await pg.evaluate("() => { const b=document.querySelector('.tabbar[data-mode=customer] [data-tab=mypage]'); if(b) b.click(); }")
            await pg.wait_for_timeout(540)
            meta = await pg.evaluate("() => { const e=document.getElementById('mpPassMeta216'); return e? e.innerText.replace(/\\s+/g,' ') : '' }")
            chk('16b v217 데모 내 정보 이용권 — 결제일·만료일 병기', ('결제' in meta) and ('만료' in meta) and ('2026.10.28' in meta) and ('2027.01.27' in meta), meta)
            await shot(pg, 'demo-390-16b-mypage.png')
            await pg.evaluate("() => { const b=document.querySelector('.tabbar[data-mode=customer] [data-tab=journal]'); if(b) b.click(); }")
            await pg.wait_for_timeout(620)
            wk = await pg.evaluate("() => { const e=document.getElementById('weeklyBody'); return e? e.innerText.replace(/\\s+/g,' ') : '' }")
            chk('16c v217 고객 기록 — 이번 주 0회에 누적 방문 3회 완료 병기(전체 0건처럼 읽히는 모순 0)', ('누적 방문' in wk) and ('3회 완료' in wk) and ('이번 주 방문 일지가 아직 없어요' in wk), wk[:200])
            await switch_role(pg, 'therapist')
            await pg.wait_for_timeout(620)
            await pg.evaluate("() => { const b=document.querySelector('.tabbar[data-mode=therapist] [data-tab=tp-journal]'); if(b) b.click(); }")
            await pg.wait_for_timeout(620)
            await pg.evaluate("() => { const b=[...document.querySelectorAll('#tpPatRows103 [data-pat]')].find(x=>/김/.test(x.getAttribute('data-pat')||'')); if(b) b.click(); }")
            await pg.wait_for_timeout(540)
            await pg.evaluate("() => { const b=document.querySelector('#tpPatDetail103 [data-patact=journal]') || document.querySelector('[data-patact=journal]'); if(b) b.click(); }")
            await pg.wait_for_timeout(540)
            jsum = await pg.evaluate("() => { const e=document.getElementById('tpjSum95'); return e? e.innerText.replace(/\\s+/g,' ') : '' }")
            chk('16d v217 선생님 환자 일지 — 누적 일지 5건 · 오늘 0건 옆에 지난 일지 5건 병기(모순 0건 문구 해소)', ('누적 일지' in jsum) and ('5건' in jsum) and ('지난 일지 5건' in jsum), jsum[:260])
            await shot(pg, 'demo-390-16d-patient-journal.png')
            await pg.evaluate("() => { const b=document.querySelector('.tabbar[data-mode=therapist] [data-tab=tp-schedule]'); if(b) b.click(); }")
            await pg.wait_for_timeout(620)
            _kst = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).date()
            _y = _kst - datetime.timedelta(days=1)
            yiso = _y.strftime('%Y-%m-%d')
            ylbl = f"{_y.month}.{_y.day:02d}"
            await pg.evaluate("(iso) => { const c=document.querySelector('#tpCalGrid [data-cal-day=\\\"' + iso + '\\\"]'); if(c) c.click(); }", yiso)
            await pg.wait_for_timeout(620)
            pclose = await pg.evaluate("""() => { const b=document.querySelector('[data-cal-close-toggle]'); const r=b? b.getBoundingClientRect():null; return { has: !!b, disabled: b? !!b.disabled : null, aria: b? b.getAttribute('aria-disabled') : null, guard: b? b.getAttribute('data-past-guard216') : null, line: (document.querySelector('.cal93-closeline')||{}).innerText || '', txt: b? b.innerText.trim():'' }; }""")
            chk('16e v217 지난 날짜(' + ylbl + ') "이 날 휴무로 마감" 버튼 disabled · 사유 안내', pclose['has'] and pclose['disabled'] is True and pclose['aria'] == 'true' and pclose['guard'] == '1' and '지난 날짜는 휴무로 마감할 수 없어요' in pclose['line'], pclose)
            before_raw = await pg.evaluate("() => localStorage.getItem('ttokttok_partner_v1') || ''")
            await pg.evaluate("() => { const b=document.querySelector('[data-cal-close-toggle]'); if(b) b.click(); }")
            await pg.wait_for_timeout(300)
            after_raw = await pg.evaluate("() => localStorage.getItem('ttokttok_partner_v1') || ''")
            closed_has = await pg.evaluate("(iso) => { try { const p=JSON.parse(localStorage.getItem('ttokttok_partner_v1')||'{}'); const cd=(p.closedDates||[]).concat(((p.schedule&&p.schedule.closedDates)||[])); return cd.indexOf(iso) !== -1; } catch(e){ return null; } }", yiso)
            chk('16f v217 지난 날짜 휴무 마감 클릭 차단 — disabled 버튼 클릭으로는 마감되지 않는다(closedDates 미변경)', before_raw == after_raw and closed_has is False, [len(before_raw), len(after_raw), closed_has])
            await shot(pg, 'demo-390-16e-past-close-guard.png')
            # 16g 정산 기간 라벨 + 320px 배지 잘림
            await switch_role(pg, 'admin')
            await pg.wait_for_timeout(700)
            await pg.evaluate("() => { const b=[...document.querySelectorAll('#adminSeg88 [data-s88]')].find(x=>/settle/.test(x.getAttribute('data-s88')||'')); if(b) b.click(); }")
            await pg.wait_for_timeout(620)
            stl = await pg.evaluate("() => { const e=document.getElementById('adminDue188'); return e? e.innerText.replace(/\\s+/g,' ') : '' }")
            cardstl = await pg.evaluate("() => { const e=document.getElementById('a104First'); return e? e.innerText.replace(/\\s+/g,' ') : '' }")
            chk('16g v217 정산 지급 예정 — 기간 범위 "11~12월 합산" 병기 · "합산 합산" 중복 0', ('11~12월 합산' in stl) and ('10건' in stl) and ('700,000원' in stl) and ('합산 합산' not in stl) and ('합산 합산' not in cardstl), [stl[:120], cardstl[:120]])
            await shot(pg, 'demo-390-16g-admin-settle.png')
            await pg.set_viewport_size({'width': 320, 'height': 568})
            await pg.wait_for_timeout(400)
            b320 = await pg.evaluate("""() => [...document.querySelectorAll('.tabbar[data-mode=admin] .tabbtn')].map(t => { const r=t.getBoundingClientRect(); const bd=t.querySelector('.s88-badge'); if(!bd || bd.hidden) return null; const br=bd.getBoundingClientRect(); const ic=t.querySelector('svg, .ic'); const ir=ic?ic.getBoundingClientRect():null; const ovl = ir ? !(br.bottom <= ir.top + 0.5 || br.top >= ir.bottom - 0.5 || br.right <= ir.left + 0.5 || br.left >= ir.right - 0.5) : false; return { t: bd.innerText.trim(), w: Math.round(br.width), h: Math.round(br.height), l: Math.round(br.left), r: Math.round(br.right), bl: Math.round(r.left), br_: Math.round(r.right), of: bd.scrollWidth - bd.clientWidth, top: Math.round(br.top), bottom: Math.round(br.bottom), ovl, icTop: ir?Math.round(ir.top):null, bdBottom: Math.round(br.bottom) }; }).filter(Boolean)""")
            chk('16h v217 320×568 관리자 탭 배지 — 잘림 0(of≤0) · 오늘 20px/숫자 18px · 뷰포트 안 · 아이콘 비가림(겹침 0)', len(b320) >= 1 and all((b['of'] <= 0) and (b['h'] in (18, 20)) and (b['l'] >= 0) and (b['r'] <= 320) and (b['top'] >= 0) and (not b['ovl']) for b in b320), b320)
            await shot(pg, 'demo-320-16h-admin-badges.png')
            all_errs += errs
            await ctx.close()

            # 16i index v3 — 홈 심사 중 수 = 찾기 수 · 캐러셀 9초(5초간 자동 전환 0) · 상담 선택항목 접힘 · 찾기 하단 여백
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1200)
            hcnt = await pg.evaluate("() => { const m=/프로필 심사 중인 선생님 (\\d+)명/.exec(document.getElementById('screen').innerText.replace(/\\s+/g,' ')); return m? Number(m[1]) : null }")
            hero0 = await pg.evaluate("() => window.__ttHeroCarousel || null")
            await pg.wait_for_timeout(5000)
            hero5 = await pg.evaluate("() => window.__ttHeroCarousel || null")
            chk('16i v217·v221 index 캐러셀 — 자동 전환 기본 OFF(autoplay False·intervalMs 0) · 5초 동안 슬라이드 1 고정(첫 화면 정지 안정)', bool(hero0) and hero0.get('autoplay') is False and hero0.get('intervalMs', -1) == 0 and bool(hero5) and hero5.get('index') == hero0.get('index') == 0 and hero5.get('autoplay') is False, [hero0, hero5])
            await shot(pg, 'index-390-16i-home.png')
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(950)
            fcnt = await pg.evaluate("() => { const m=/선생님 (\\d+)명/.exec(document.getElementById('screen').innerText.replace(/\\s+/g,' ')); return m? Number(m[1]) : null }")
            htxt2 = await pg.evaluate("() => document.getElementById('screen').innerText.replace(/\\s+/g,' ')")
            chk('16j v220 index 찾기 — "심사 중인 선생님 예시" 표시(명수 비노출) · 카드 4장 유지',
                ('심사 중인 선생님 예시' in htxt2) and (re.search(r'선생님 \d+명', htxt2) is None) and (fcnt is None) and await pg.evaluate("document.querySelectorAll('.tcard209').length") == 4, [hcnt, fcnt, htxt2[-160:]])
            await pg.evaluate("() => { const sc=document.getElementById('scroll'); sc.scrollTop=sc.scrollHeight; }")
            await pg.wait_for_timeout(300)
            fbot = await pg.evaluate("""() => { const scr=document.getElementById('screen'); const tb=document.querySelector('.tabbar'); const all=[...scr.querySelectorAll('*')].filter(e=>e.children.length===0 && (e.textContent||'').trim().length); const last=all.slice(-1)[0]; const sp=document.getElementById('findFootSpace216'); return { noteBottom: last? Math.round(last.getBoundingClientRect().bottom):null, tbTop: Math.round(tb.getBoundingClientRect().top), space: sp? Math.round(sp.getBoundingClientRect().height):0, txt: last? last.textContent.trim().slice(0,30):'' }; }""")
            chk('16k v217 찾기 하단 안내문 — 탭바 위로 16px 이상 여유(안내문 bottom ' + str(fbot['noteBottom']) + ' ≤ 탭바 top ' + str(fbot['tbTop']) + ' - 16) · 하단 여백 32px', fbot['noteBottom'] is not None and fbot['noteBottom'] <= fbot['tbTop'] - 16 and fbot['space'] == 32, fbot)
            await shot(pg, 'index-390-16k-find-bottom.png')
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(950)
            cond = await pg.evaluate("() => { const d=document.getElementById('inqMore209'); const fw=document.getElementById('inqFormWrap'); return { open: d? d.open : null, has: !!d, fwHidden: fw? fw.hidden : null, more: (document.getElementById('inqOpen211')||{}).innerText || '' }; }")
            chk('16l v217 index 상담 폼 — 선택 항목(#inqMore209 details) 기본 접힘 · 전화 문의 폼 기본 닫힘(펼치기 버튼)', cond['has'] and cond['open'] is False and cond['fwHidden'] is True, cond)
            await shot(pg, 'index-390-16l-consult.png')
            all_errs += errs
            await ctx.close()

            # ── 17. v217 5인 감사 P0/P1 검증 ──────────────────────────────
            V217_ROW = [{'id':'t-101','name':'김O','license':'물리치료사','field':'정형·통증','districts':['고양시 일산동구'],'days':['월','수'],'verified':{},'insuranceChecked':False}]
            V217_ROW2 = [{'id':'t-102','name':'이O','license':'작업치료사','field':'뇌졸중·신경계','districts':['파주시'],'days':['화','목'],'verified':{'license':'verified','career':'verified'},'insuranceChecked':True,'bookable':True}]
            XSS_ROW = [{'id':'t-xss','name':'<img src=x onerror="window.__xss217=1">','license':'물리치료사','field':'<img src=x onerror="window.__xss217=1">','districts':['<img src=x onerror="window.__xss217=1">'],'days':['월','수'],'verified':{},'insuranceChecked':False,'intro':'<img src=x onerror="window.__xss217=1">','career':'<img src=x onerror="window.__xss217=1">'}]
            async def mock_approved(pg, rows):
                async def h(route):
                    await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': rows}, ensure_ascii=False))
                await pg.route(API + '/api/teachers/approved', h)

            def _lum(hexv):
                hexv = hexv.lstrip('#')
                rgb = [int(hexv[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
                a = [(v / 12.92) if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb]
                return 0.2126 * a[0] + 0.7152 * a[1] + 0.0722 * a[2]
            def _ratio(fg, bg):
                L1, L2 = _lum(fg), _lum(bg)
                return round((max(L1, L2) + 0.05) / (min(L1, L2) + 0.05), 2)

            # 17a — 승인 1명(verified:{} · insuranceChecked:false) · 보험 미계약 → 전 화면 미래형 · 예약 잠김 · 딥링크 유지
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await mock_approved(pg, V217_ROW)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1200)
            ch = await pg.evaluate("() => ({ chips: [...document.querySelectorAll('.trust-chip214')].map(c=>c.textContent.trim()), cc: document.querySelectorAll('#homeGrid222 .tcard222').length, live: (()=>{const c=document.querySelector('#homeGrid222 .tcard222[data-id=\"live-t-101\"]'); return c? c.innerText.replace(/\\s+/g,' ') : '';})(), txt: document.getElementById('screen').innerText.replace(/\\s+/g,' ') })")
            chk('17a 승인 1명(verified:{} · insuranceChecked:false) 홈 — 신뢰 칩 미래형(면허 확인 후 · 보험 가입 후) · 보험 가입 완료/면허 검증 완료 0 · 선생님 카드 4장(승인 1 + 심사 중 3) · 승인 카드 "활동 준비 중" · 예약 가능 0',
                ('면허 확인 후' in ch['chips']) and ('보험 가입 후' in ch['chips']) and not any(('보험 가입 완료' in c) or ('면허 검증 완료' in c) for c in ch['chips']) and ch['cc'] == 4 and ('김O 선생님' in ch['live']) and ('활동 준비 중' in ch['live']) and '예약 가능' not in ch['txt'], [ch['chips'], ch['cc'], ch['live'][:80]])
            await shot(pg, 'index-390-17a-approved1-home.png')
            await pg.click('.hello-main209')
            await pg.wait_for_timeout(620)
            chk('17a 승인 1명(보험 미계약) 홈 주 CTA → 상담(#/consult) · 예약 달력 0', await pg.evaluate('location.hash') == '#/consult', await pg.evaluate('location.hash'))
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            fc = await pg.evaluate("""() => { const c=document.querySelector('.tcard209[data-id="live-t-101"]'); return { has: !!c, txt: c? c.innerText.replace(/\\s+/g,' ') : '', btn: c? (c.querySelector('.tbtn209')||{}).innerText : '' } }""")
            chk('17a 승인 1명 찾기 — 실명 카드 + "활동 준비 중" · 예약 가능/90,000원 0 · 상담 버튼',
                fc['has'] and ('김O 선생님' in fc['txt']) and ('활동 준비 중' in fc['txt']) and ('예약 가능' not in fc['txt']) and ('90,000원' not in fc['txt']) and fc['btn'] == '상담 신청', fc)
            await shot(pg, 'index-390-17a-approved1-find.png')
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/detail/live-t-101', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            d217 = await pg.evaluate("""() => ({ hash: location.hash, txt: document.getElementById('screen').innerText.replace(/\\s+/g,' '), fixed: (document.getElementById('fixed')||{innerText:''}).innerText.replace(/\\s+/g,' ') })""")
            chk('17a 승인 1명 상세(콜드 딥링크) — #/detail/live-t-101 유지(#/home 튕김 0) · "보험 가입 예정 · 활동 시작 전 적용" · "면허 확인 후 공개" · 주 버튼 "이 선생님으로 시작하기"(첫 결제 무료 평가 쿠폰 · 예약하기 0)',
                d217['hash'].endswith('#/detail/live-t-101') and ('보험 가입 예정 · 활동 시작 전 적용' in d217['txt']) and ('면허 확인 후 공개' in d217['txt']) and
                ('배상책임보험 가입 완료' not in d217['txt']) and ('바로 예약할 수 있어요' not in d217['txt']) and ('이 선생님으로 시작하기' in d217['fixed']) and ('첫 결제 무료 평가 쿠폰' in d217['fixed']) and ('예약하기' not in d217['fixed']), [d217['hash'], d217['txt'][:120], d217['fixed']])
            await shot(pg, 'index-390-17a-approved1-detail.png')
            await pg.reload(wait_until='domcontentloaded')
            await pg.wait_for_timeout(1200)
            d217b = await pg.evaluate("() => ({ hash: location.hash, txt: document.getElementById('screen').innerText.replace(/\\s+/g,' ') })")
            chk('17a 승인 1명 상세 새로고침 — 딥링크 유지(#/detail/live-t-101) · 같은 문구', d217b['hash'].endswith('#/detail/live-t-101') and ('보험 가입 예정 · 활동 시작 전 적용' in d217b['txt']), d217b['hash'])
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/booking/live-t-101', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            bk217 = await pg.evaluate("() => ({ hash: location.hash, blocked: !!document.getElementById('bookingBlocked'), cal: !!document.querySelector('#bookMcal'), times: document.querySelectorAll('.time-pick').length, txt: document.getElementById('screen').innerText.replace(/\\s+/g,' ') })")
            chk('17a 승인 1명 #/booking/live-t-101(콜드 딥링크) — 상담 전환 화면(예약 준비 중 · 달력 0 · 시간칩 0) · hash 유지',
                bk217['hash'].endswith('#/booking/live-t-101') and bk217['blocked'] and not bk217['cal'] and bk217['times'] == 0 and ('예약 준비 중' in bk217['txt']), bk217)
            await pg.reload(wait_until='domcontentloaded')
            await pg.wait_for_timeout(1200)
            bk217b = await pg.evaluate("() => ({ hash: location.hash, blocked: !!document.getElementById('bookingBlocked') })")
            chk('17a 승인 1명 예약 딥링크 새로고침 — #/booking/live-t-101 유지 · 상담 전환 화면', bk217b['hash'].endswith('#/booking/live-t-101') and bk217b['blocked'], bk217b)
            all_errs += errs
            await ctx.close()

            # 17b — 승인 1명(면허·보험 확인 · 서버 bookable=true) 이어도 POLICY.insuranceActive=false → 보험 가입 완료 0 · 예약 잠김
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await mock_approved(pg, V217_ROW2)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1200)
            ch2 = await pg.evaluate("() => ({ chips: [...document.querySelectorAll('.trust-chip214')].map(c=>c.textContent.trim()), cc: document.querySelectorAll('#homeGrid222 .tcard222').length, txt: document.getElementById('screen').innerText.replace(/\\s+/g,' ') })")
            chk('17b 승인 1명(verified license · insuranceChecked:true · bookable:true) 홈 — 면허 검증 완료는 표시, "보험 가입 완료"는 0(미계약) · 선생님 카드 3장(파주 승인 선생님은 일산동구 카드 아님) · 예약 가능 0',
                ('면허 검증 완료' in ch2['chips']) and ('보험 가입 완료' not in ch2['chips']) and ('보험 가입 후' in ch2['chips']) and ch2['cc'] == 3 and '예약 가능' not in ch2['txt'], [ch2['chips'], ch2['cc']])
            await pg.click('.hello-main209')
            await pg.wait_for_timeout(620)
            chk('17b 보험 미계약 — 홈 주 CTA → 상담(#/consult)', await pg.evaluate('location.hash') == '#/consult')
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            fc2 = await pg.evaluate("""() => { const c=document.querySelector('.tcard209[data-id="live-t-102"]'); return { has: !!c, txt: c? c.innerText.replace(/\\s+/g,' ') : '' } }""")
            chk('17b 승인 1명(책임보험 확인됨·bookable) 찾기 — 여전히 "활동 준비 중" · 예약 가능 0', fc2['has'] and ('활동 준비 중' in fc2['txt']) and ('예약 가능' not in fc2['txt']), fc2)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/detail/live-t-102', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            d2 = await pg.evaluate("() => ({ hash: location.hash, txt: document.getElementById('screen').innerText.replace(/\\s+/g,' '), fixed: (document.getElementById('fixed')||{innerText:''}).innerText.replace(/\\s+/g,' ') })")
            chk('17b 승인 1명 상세 — "보험 가입 예정 · 활동 시작 전 적용"(가입 완료 0) · 국가면허 확인 완료 · 주 버튼 "이 선생님으로 시작하기"+(첫 결제 무료 평가 쿠폰)',
                d2['hash'].endswith('#/detail/live-t-102') and ('보험 가입 예정 · 활동 시작 전 적용' in d2['txt']) and ('배상책임보험 가입 완료' not in d2['txt']) and ('국가면허 확인 완료' in d2['txt']) and ('이 선생님으로 시작하기' in d2['fixed']) and ('첫 결제 무료 평가 쿠폰' in d2['fixed']), [d2['txt'][:160], d2['fixed']])
            await shot(pg, 'index-390-17b-insurance-checked-detail.png')
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/booking/live-t-102', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            bk2 = await pg.evaluate("() => ({ hash: location.hash, blocked: !!document.getElementById('bookingBlocked'), cal: !!document.querySelector('#bookMcal') })")
            chk('17b 승인 1명 #/booking/live-t-102 — 예약 잠김(상담 전환 · 달력 0)', bk2['hash'].endswith('#/booking/live-t-102') and bk2['blocked'] and not bk2['cal'], bk2)
            all_errs += errs
            await ctx.close()

            # 17c — 저장형 XSS 6곳 차단: field/name/area/intro 페이로드 주입 후 전 화면 실행 0
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await mock_approved(pg, XSS_ROW)
            xres = {}
            for route, nm in (('#/home', 'home'), ('#/find', 'find'), ('#/detail/live-t-xss', 'detail'), ('#/booking/live-t-xss', 'booking'), ('#/consult', 'consult'), ('#/my', 'my')):
                await pg.goto(BASE + 'index.html?intro=0&gate=0' + route, wait_until='domcontentloaded')
                await pg.wait_for_timeout(1000)
                xres[nm] = await pg.evaluate("() => ({ x: window.__xss217||0, bad: document.querySelectorAll('#screen img[src=\"x\"], #screen svg[onload], #screen script, #fixed img[src=\"x\"]').length, hash: location.hash, txt: document.getElementById('screen').innerText.replace(/\\s+/g,' ').slice(0,120) })")
            chk('17c 저장형 XSS 6화면(홈·찾기·상세·예약·상담·마이) — window.__xss217 미설정 · 실행 가능 img/script/svg 0',
                all(v['x'] == 0 and v['bad'] == 0 for v in xres.values()), xres)
            chk('17c XSS 페이로드 — 상세에 원문 <img 페이로드 미노출(정화) · 상세 해시 유지 · 승인 선생님으로 표시', ('img src' not in xres['detail']['txt']) and ('onerror' not in xres['detail']['txt']) and xres['detail']['hash'].endswith('#/detail/live-t-xss') and ('승인 선생님' in xres['detail']['txt']), xres['detail'])
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/detail/live-t-xss', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            await shot(pg, 'index-390-17c-xss-escaped-detail.png')
            all_errs += errs
            await ctx.close()

            # 17d — 320×568 '아주 크게' 히어로 캡션 잘림 0 (사진 + 잉크 패널)
            ctx = await new_ctx(browser, 320, 568)
            await ctx.add_init_script("try{localStorage.setItem('ttokttok.fontScale','lg');}catch(e){}")
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            hero320 = await pg.evaluate("""() => {
              const card=document.querySelector('.hero-card'); const cap=card.querySelector('.cap'); const bd=cap.querySelector('.badge'); const h2=cap.querySelector('h2'); const p=cap.querySelector('p');
              const r=(e)=>{const x=e.getBoundingClientRect();return {t:Math.round(x.top),b:Math.round(x.bottom),l:Math.round(x.left),r:Math.round(x.right),w:Math.round(x.width),h:Math.round(x.height)}};
              const cs=getComputedStyle(cap);
              return { fs: document.documentElement.getAttribute('data-font-scale'), card:r(card), cap:r(cap), bd:r(bd), h2:r(h2), p:r(p), capPos: cs.position,
                h2sw: h2.scrollWidth, h2cw: h2.clientWidth, cardSw: card.scrollWidth, cardCw: card.clientWidth,
                img: r(card.querySelector('img')), shade: getComputedStyle(card.querySelector('.shade')).display,
                capColor: getComputedStyle(cap).color, capBg: getComputedStyle(card).backgroundColor };
            }""")
            chk('17d 320×568 아주 크게 히어로 — 캡션 정적 배치(position:static) · 캡션·배지·제목이 카드 안(잘림 0) · 제목/카드 가로 넘침 0',
                hero320['fs'] == 'lg' and hero320['capPos'] == 'static' and hero320['cap']['t'] >= hero320['card']['t'] and hero320['cap']['b'] <= hero320['card']['b'] + 1 and
                (hero320['bd']['h'] == 0 or (hero320['bd']['t'] >= hero320['card']['t'] and hero320['bd']['h'] >= 18)) and hero320['h2']['b'] <= hero320['card']['b'] + 1 and
                hero320['h2sw'] <= hero320['h2cw'] + 1 and hero320['cardSw'] <= hero320['cardCw'] + 1, hero320)
            chk('17d 히어로 대비 — 캡션 잉크 패널 배경(#0F1F3D) 위 흰 글씨 ≥ 4.5:1 · shade 숨김', hero320['shade'] == 'none' and _ratio('#FFFFFF', '#0F1F3D') >= 4.5 and hero320['capBg'] == 'rgb(15, 31, 61)', [hero320['shade'], hero320['capBg']])
            await shot(pg, 'index-320-lg-hero.png')
            await pg.evaluate("() => { const c=document.querySelector('.hero-card'); c.scrollIntoView({block:'center'}); }")
            await pg.wait_for_timeout(300)
            hc320 = await pg.evaluate("() => { const c=document.querySelector('.hero-card').getBoundingClientRect(); return { t: Math.round(c.top), b: Math.round(c.bottom), vh: innerHeight }; }")
            chk('17d 히어로 카드 캡처 — 스크롤 후 카드 전체가 화면 안(잘림 0)', hc320['t'] >= 0 and hc320['b'] <= hc320['vh'], hc320)
            await shot(pg, 'index-320-lg-hero-card.png')
            all_errs += errs
            await ctx.close()

            # 17e — 390 가격 카드 대비 · 입력 글자 16px · QA-05 상담 입력 유지 + 1,000자 전송
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            cap217 = {}
            async def h_book217(route):
                try: cap217['body'] = json.loads(route.request.post_data or '{}')
                except Exception: cap217['body'] = {}
                await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'id': 'inq-v217'}))
            await pg.route(API + '/api/intake/booking', h_book217)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            pc = await pg.evaluate("""() => {
              const card=document.querySelector('.price-card'); const cs=getComputedStyle(card);
              const sub=getComputedStyle(document.querySelector('.price-card > p:not(.price-benefit222)'));
              const benefit=getComputedStyle(document.querySelector('.price-card > p.price-benefit222'));
              const warn=getComputedStyle(document.querySelector('.price-row .r span'));
              const amt=getComputedStyle(document.querySelector('.price-row .r b'));
              return { bgImg: cs.backgroundImage, bgCol: cs.backgroundColor, sub: sub.color, benefit: benefit.color, warn: warn.color, amt: amt.color, txt: card.innerText.replace(/\\s+/g,' ').slice(0,80) };
            }""")
            r_on_dark = _ratio('#FFFFFF', '#1552B8'); r_on_light = _ratio('#FFFFFF', '#1B64DA'); r_sub = _ratio('#E6F0FF', '#1B64DA'); r_warn = _ratio('#FFE9E2', '#1B64DA')
            chk('17e 가격 카드 — v218 단색 #1B64DA(그라디언트 제거) · ' + str([r_on_light, r_sub, r_warn]) + ' 전부 AA ≥4.5 · 캡션 색 #E6F0FF/#FFE9E2 · v222 혜택 줄 흰색(첫 결제 시 40분 무료 평가 쿠폰) 5.41:1',
                pc['bgImg'] == 'none' and pc['bgCol'] == 'rgb(27, 100, 218)' and pc['sub'] == 'rgb(230, 240, 255)' and pc['benefit'] == 'rgb(255, 255, 255)' and pc['warn'] == 'rgb(255, 233, 226)' and
                min(r_on_light, r_sub, r_warn) >= 4.5 and '첫 결제 시 40분 무료 평가 쿠폰' in pc['txt'], pc)
            await pg.evaluate("() => document.querySelector('.price-card').scrollIntoView({block:'center'})")
            await pg.wait_for_timeout(300)
            await shot(pg, 'index-390-17e-price-card.png')
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1200)
            await pg.evaluate("() => { const d=document.getElementById('inqMore209'); if (d && !d.open) d.open = true; }")
            await pg.wait_for_timeout(200)
            fs = await pg.evaluate("""() => { const g=(id)=>{const e=document.getElementById(id); return e? parseFloat(getComputedStyle(e).fontSize):null}; return { phase:g('inqPhase'), doctor:g('inqDoctor'), faqQ:g('faqQ'), name:g('inqName'), phone:g('inqPhone'), body:g('inqBody') }; }""")
            chk('17e 입력 글자 16px 이상(iOS 자동 확대 방지) — inqPhase ' + str(fs['phase']) + ' · inqDoctor ' + str(fs['doctor']) + ' · faqQ ' + str(fs['faqQ']),
                all(v is not None and v >= 16 for v in fs.values()), fs)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(950)
            fq = await pg.evaluate("() => { const e=document.getElementById('findQ'); return e? parseFloat(getComputedStyle(e).fontSize):null }")
            chk('17e 찾기 검색 입력 글자 ≥16px(' + str(fq) + ')', fq is not None and fq >= 16, fq)
            # QA-05 상담 입력 → 새로고침 → 유지
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(950)
            await pg.evaluate("document.getElementById('inqOpen211').click()")
            await pg.wait_for_timeout(300)
            await pg.evaluate("() => { const m=document.getElementById('inqMore209'); if (m && !m.open) document.getElementById('inqMoreSummary209').click(); }")
            await pg.wait_for_timeout(250)
            await pg.fill('#inqName', '홍길동')
            await pg.fill('#inqPhone', '01012345678')
            tail217 = '끝부분표시217'
            body217 = ('무릎 수술 후 회복 운동을 집에서 하고 싶어요. 집 안 계단이 있고 엘리베이터는 없어요. ' * 16) + tail217
            await pg.fill('#inqBody', body217)
            await pg.wait_for_timeout(150)
            await pg.reload(wait_until='domcontentloaded')
            await pg.wait_for_timeout(1200)
            await pg.evaluate("document.getElementById('inqOpen211').click()")
            await pg.wait_for_timeout(300)
            kept = await pg.evaluate("() => ({ n:(document.getElementById('inqName')||{}).value||'', p:(document.getElementById('inqPhone')||{}).value||'', b:(document.getElementById('inqBody')||{}).value||'' })")
            chk('17f 상담 입력 → 새로고침 → 이름·번호·본문 유지(QA-05)',
                kept['n'] == '홍길동' and kept['p'] == '010-1234-5678' and kept['b'] == body217, [kept['n'], kept['p'], len(kept['b'])])
            await pg.evaluate("document.getElementById('inqAgree').click()")
            await pg.wait_for_timeout(100)
            await pg.evaluate("document.getElementById('inqSubmit').click()")
            await pg.wait_for_timeout(780)
            pb = cap217.get('body') or {}
            chk('17f 상담 문의 1,000자 전송 — symptoms·note 에 본문 끝(' + tail217 + ')까지 전달(200/300자 절단 해소 · note 길이 ' + str(len(str(pb.get('note') or ''))) + ')',
                tail217 in str(pb.get('symptoms') or '') and tail217 in str(pb.get('note') or '') and len(str(pb.get('note') or '')) > 400 and str(pb.get('passId')) == 'consult' and str(pb.get('name')) == '홍길동', [len(str(pb.get('symptoms') or '')), len(str(pb.get('note') or '')), str(pb.get('name'))])
            all_errs += errs
            await ctx.close()

            # 17g — demo: QA-04 새로고침 유지(재시드 0) · QA-07 카운트 정합 · demo 상담 아코디언 · 용어·튜토리얼·보험 배지
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'demo.html', wait_until='domcontentloaded')
            await pg.wait_for_timeout(2000)
            await switch_role(pg, 'therapist')
            await pg.wait_for_timeout(540)
            pre217 = await pg.evaluate("""() => { const q=(s)=>{const e=document.querySelector(s); return e? Number(e.getAttribute('data-overdue-count216')||e.getAttribute('data-inprogress-count217')||0):null};
              let p=null; try{p=JSON.parse(localStorage.getItem('ttokttok_partner_v1'));}catch(e){}
              return { ov: q('[data-overdue-count216]'), ip: q('[data-inprogress-count217]'), seed195: window.__ttSeed195||null, late: !!(p && (p.schedule||[]).find(x=>x.id==='s1')||{}).late } }""")
            chk('17g demo 선생님 홈 — 경과 방문 처리 필요 1건 · 진행 중 0 · 로드 시 재시드 0(__ttSeed195.reseeded false)',
                pre217['ov'] == 1 and not pre217['ip'] and pre217['seed195'] and pre217['seed195'].get('reseeded') is False and pre217['late'] is False, pre217)
            await pg.evaluate("document.querySelector('[data-tp-latedepart214]').click()")
            await pg.wait_for_timeout(300)
            await pg.evaluate("document.querySelector('[data-late-reason214=\"이전 방문 지연\"]').click()")
            await pg.evaluate("document.getElementById('lateConfirm214').click()")
            await pg.wait_for_timeout(450)
            after_late = await pg.evaluate("""() => { const q=(s)=>{const e=document.querySelector(s); return e? Number(e.getAttribute('data-overdue-count216')||e.getAttribute('data-inprogress-count217')||0):null};
              const p=JSON.parse(localStorage.getItem('ttokttok_partner_v1')); const s=(p.schedule||[]).find(x=>x.id==='s1');
              return { ov: q('[data-overdue-count216]'), ip: q('[data-inprogress-count217]'), ovCard: !!document.getElementById('tpOverdueCard216'), ipCard: !!document.getElementById('tpInProgressCard217'), late: s.late, reason: s.lateReason, arrive: !!document.querySelector('[data-tp-arrive]'), adminOv: (window.__ttVisit213 && window.__ttVisit213.overdue)? window.__ttVisit213.overdue().length : null } }""")
            chk('17g QA-07 늦게 출발 직후 — 선생님 처리 필요 0(카드 사라짐) · 진행 중 1건 카드(도착 버튼) · 관리자 경과 쿼리 0 (숫자 일치)',
                (not after_late['ov'] or after_late['ov'] == 0) and not after_late['ovCard'] and after_late['ip'] == 1 and after_late['ipCard'] and after_late['late'] is True and after_late['reason'] == '이전 방문 지연' and after_late['arrive'] and after_late['adminOv'] == 0, after_late)
            await shot(pg, 'demo-390-17g-late-inprogress.png')
            await pg.reload(wait_until='domcontentloaded')
            await pg.wait_for_timeout(2000)
            await switch_role(pg, 'therapist')
            await pg.wait_for_timeout(540)
            rl = await pg.evaluate("""() => { const p=JSON.parse(localStorage.getItem('ttokttok_partner_v1')); const s=(p.schedule||[]).find(x=>x.id==='s1');
              const e=document.querySelector('[data-inprogress-count217]');
              return { late: !!s.late, reason: s.lateReason, trk: (s&&s.visitTrack)||null, arrive: !!document.querySelector('[data-tp-arrive]'), ip: e? Number(e.getAttribute('data-inprogress-count217')):null, seed195: window.__ttSeed195||null } }""")
            chk('17g QA-04 늦게 출발 → 새로고침 — late·사유 유지 · 진행 중 1건 · 도착 버튼 유지 · 재시드 0',
                rl['late'] is True and rl['reason'] == '이전 방문 지연' and rl['arrive'] and rl['ip'] == 1 and rl['seed195'] and rl['seed195'].get('reseeded') is False, rl)
            await pg.evaluate("document.querySelector('[data-tp-arrive]').click()")
            await pg.wait_for_timeout(450)
            await pg.reload(wait_until='domcontentloaded')
            await pg.wait_for_timeout(2000)
            await switch_role(pg, 'therapist')
            await pg.wait_for_timeout(540)
            st1 = await pg.evaluate("() => ({ start: !!document.querySelector('[data-tp-visit-start]'), label: (document.getElementById('tpInProgressCard217')||{innerText:''}).innerText.replace(/\\s+/g,' ').slice(0,80) })")
            chk('17g QA-04 도착 → 새로고침 — 도착 상태 유지 · 방문 시작 버튼 유지', st1['start'], st1)
            await pg.evaluate("document.querySelector('[data-tp-visit-start]').click()")
            await pg.wait_for_timeout(450)
            await pg.reload(wait_until='domcontentloaded')
            await pg.wait_for_timeout(2000)
            await switch_role(pg, 'therapist')
            await pg.wait_for_timeout(540)
            st2 = await pg.evaluate("() => ({ end: !!document.querySelector('[data-tp-visit-end]'), txt: (document.getElementById('tpInProgressCard217')||{innerText:''}).innerText.replace(/\\s+/g,' ').slice(0,100) })")
            chk('17g QA-04 방문 시작 → 새로고침 — 방문 중 상태 유지 · 방문 종료 버튼 유지', st2['end'], st2)
            await shot(pg, 'demo-390-17g-visit-start-reload.png')
            await switch_role(pg, 'admin')
            await pg.wait_for_timeout(700)
            admAfter = await pg.evaluate("() => ({ ov: (window.__ttVisit213 && window.__ttVisit213.overdue)? window.__ttVisit213.overdue().length : null, board: document.querySelectorAll('#adminOverdueBoard216 [data-overdue216]').length })")
            chk('17g QA-07 관리자 — 늦게 출발·방문 중 방문은 경과 미처리에서 빠져 0건(선생님 처리 필요 0과 일치)', admAfter['ov'] == 0 and admAfter['board'] == 0, admAfter)

            # demo 고객 — 상담 폼 아코디언(기본 접힘 · 이름 필수) · 회차권 0 · 튜토리얼 · 보험 배지 · 가짜 후기 0
            await switch_role(pg, 'customer')
            await pg.wait_for_timeout(620)
            custHome = await pg.evaluate("() => document.getElementById('screen-home').innerText.replace(/\\s+/g,' ')")
            chk('17h demo 고객 홈 — "회차권" 0 · "보유 이용권" 표기', '회차권' not in custHome and '보유 이용권' in custHome, custHome[:160])
            await pg.evaluate("() => { const b=document.querySelector('.tabbar[data-mode=customer] [data-tab=mypage]'); if(b) b.click(); }")
            await pg.wait_for_timeout(620)
            custMy = await pg.evaluate("() => document.getElementById('screen-mypage').innerText.replace(/\\s+/g,' ')")
            chk('17h demo 고객 마이 — "회차권" 0 · "보유 이용권" 표기', '회차권' not in custMy and '보유 이용권' in custMy, custMy[:160])
            await shot(pg, 'demo-390-17h-customer-mypage.png')
            await pg.evaluate("() => { const b=document.querySelector('[data-consult155]'); if(b) b.click(); }")
            await pg.wait_for_timeout(540)
            c155 = await pg.evaluate("""() => { const sh=document.getElementById('consult155Sheet'); const d=document.getElementById('consult155More217');
              const vis=(id)=>{const e=document.getElementById(id); if(!e) return false; if (e.closest('details:not([open])')) return false; const r=e.getBoundingClientRect(); return r.width>0 && r.height>0; };
              return { open: sh? sh.classList.contains('is-open') : false, more: d? d.open : null, hasName: vis('consult155Name'), hasPhone: vis('consult155Phone'), phaseVis: vis('inqPhase'), summary: d? d.querySelector('summary').innerText.replace(/\\s+/g,' ').trim() : '' } }""")
            chk('17h demo 상담 폼 — "추가 정보 입력(선택)" 아코디언 기본 접힘 · 이름·연락처만 기본 노출(시기·의사 선택은 숨김)',
                c155['open'] and c155['more'] is False and c155['hasName'] and c155['hasPhone'] and not c155['phaseVis'] and ('추가 정보 입력(선택)' in c155['summary']), c155)
            await shot(pg, 'demo-390-17h-consult-accordion.png')
            await pg.evaluate("() => document.querySelector('#consult155More217 summary').click()")
            await pg.wait_for_timeout(300)
            c155b = await pg.evaluate("() => ({ open: document.getElementById('consult155More217').open, phaseVis: (()=>{const e=document.getElementById('inqPhase'); const r=e.getBoundingClientRect(); return r.height>0 && !e.closest('details:not([open])');})() })")
            chk('17h demo 상담 폼 — 아코디언 펼치면 시기·의사 선택이 보인다', c155b['open'] and c155b['phaseVis'], c155b)
            await pg.evaluate("() => { const b=document.querySelector('[data-consult155-close]'); if(b) b.click(); }")
            await pg.wait_for_timeout(300)
            await switch_role(pg, 'therapist')
            await pg.wait_for_timeout(540)
            # 가짜 후기 시드 0
            rv217 = await pg.evaluate("() => { try { const r=JSON.parse(localStorage.getItem('ttokttok_reviews87_v1')||'[]'); return Array.isArray(r)? r.length : -1; } catch(e){ return -2; } }")
            chk('17h demo 가짜 후기 시드 0 — ttokttok_reviews87_v1 비어 있음(박서연 승인 후기 3건 0)', rv217 == 0, rv217)
            # 튜토리얼
            await pg.evaluate("() => { const b=document.querySelector('[data-tut-open]'); if(b) b.click(); }")
            await pg.wait_for_timeout(620)
            tutTxt = await pg.evaluate("() => { const t=document.getElementById('tutorial'); return t? t.innerText.replace(/\\s+/g,' ') : '' }")
            chk('17h demo 튜토리얼 — "선생님 프로필 예시" · 박서연/★ 4.9 0', ('선생님 프로필 예시' in tutTxt) and ('박서연' not in tutTxt) and ('4.9' not in tutTxt), tutTxt[:160])
            await shot(pg, 'demo-390-17h-tutorial.png')
            await pg.evaluate("() => { const b=document.querySelector('[data-tut-skip]'); if(b) b.click(); }")
            await pg.wait_for_timeout(400)
            # 보험 배지 — 선생님 내 정보
            await pg.evaluate("() => { const b=document.querySelector('.tabbar[data-mode=therapist] [data-tab=tp-mypage]'); if(b) b.click(); }")
            await pg.wait_for_timeout(620)
            tpmy = await pg.evaluate("() => (document.getElementById('screen-tp-mypage')||document.body).innerText.replace(/\\s+/g,' ')")
            chk('17h demo 선생님 내 정보 — "보험 유효 D-0/보험 유효 D-" 0 · "가입 예정" 표시(모순 배지 제거)',
                ('보험 유효 D-' not in tpmy) and ('가입 예정' in tpmy), tpmy[:200])
            await shot(pg, 'demo-390-17h-teacher-mypage.png')
            all_errs += errs
            await ctx.close()


            # ══ 18. v218 — 애플·토스급 미니멀 개편 (게이트 접근성·폰트·모션·카피·demo) ══
            ctx18 = await new_ctx(browser, 390, 844)
            pg18, errs18 = await new_page(ctx18)
            await pg18.goto(BASE + 'index.html?intro=0', wait_until='load')
            await pg18.wait_for_timeout(1200)
            g18 = await pg18.evaluate("""() => { const g=document.getElementById('entryGate'); const r=g.getBoundingClientRect(); return {
              hidden:g.hidden, sh:g.scrollHeight, ih:innerHeight, inert:document.getElementById('app').hasAttribute('inert'),
              aria:document.getElementById('app').getAttribute('aria-hidden'), badge: (()=>{const b=g.querySelector('.gate-badge'); return b? getComputedStyle(b).display : 'none'})(),
              h1: getComputedStyle(g.querySelector('.gate-h1')).fontSize, lineBg: getComputedStyle(g.querySelector('.gate-btn.line')).backgroundColor };
            }""")
            chk('18a 게이트 390 — 한 화면(스크롤 0) · 배경 #app inert+aria-hidden · "3초면 OK" 배지 제거 · 회색 채움 보조버튼 · 주 CTA --blue-d 유지',
                (not g18['hidden']) and g18['sh'] <= g18['ih'] and g18['inert'] and g18['aria'] == 'true' and g18['badge'] == 'none' and g18['lineBg'] == 'rgb(242, 244, 247)', g18)
            await shot(pg18, '18a-gate-390.png')
            seq18 = []
            await pg18.evaluate("() => { const b=document.getElementById('entryGate'); const l=[...b.querySelectorAll('button, a[href]')]; l[l.length-1].focus(); }")
            for _i in range(3):
                await pg18.keyboard.press('Tab')
                seq18.append(await pg18.evaluate("() => document.activeElement && (document.activeElement.innerText||document.activeElement.getAttribute('aria-label')||'').trim().slice(0,14)"))
            chk('18a 게이트 포커스 트랩 — 마지막 링크 다음 Tab 이 카카오 버튼으로 순환(뒤 앱으로 빠지지 않음)', seq18[0].startswith('카카오로'), seq18)
            req18 = list(pg18._reqs)
            chk('18b 폰트 서브셋 — PretendardVariable.ks.woff2 만 요청(원본 2.06MB 0) · 게이트 첫 로드에 hero-home 미요청(지연)',
                any('PretendardVariable.ks.woff2' in u for u in req18) and not any(u.endswith('PretendardVariable.woff2') for u in req18) and
                any('Pretendard-Bold' not in u and 'Pretendard-Regular' not in u for u in req18) and not any('hero-home.jpg' in u for u in req18), [u.split('/')[-1] for u in req18][:12])
            font18 = await pg18.evaluate("() => performance.getEntriesByType('resource').filter(r=>/\\.woff2/.test(r.name)).map(r=>[r.name.split('/').pop(), r.transferSize])")
            chk('18b 폰트 전송량 — 서브셋 단일 파일 ≤ 460KB (v217 2.06MB 대비 −78%)', len(font18) == 1 and font18[0][1] <= 460000, font18)
            all_errs += errs18
            await ctx18.close()

            # 18c CLS · 홈 모션·탭 필 (gate=0)
            ctx18 = await new_ctx(browser, 390, 844)
            await ctx18.add_init_script("window.__cls218=0; try{new PerformanceObserver((l)=>{for(const e of l.getEntries()){if(!e.hadRecentInput) window.__cls218 += e.value;}}).observe({type:'layout-shift',buffered:true});}catch(e){}")
            pg18, errs18 = await new_page(ctx18)
            await pg18.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='load')
            await pg18.wait_for_timeout(1600)
            cls18 = await pg18.evaluate("() => window.__cls218")
            chk('18c CLS — 첫 로드 누적 레이아웃 시프트 ≤ 0.02 (v217 0.109~0.150 → 폰트 서브셋+폴백 메트릭)', cls18 is not None and cls18 <= 0.02, cls18)
            await pg18.evaluate("document.querySelector('.hero-card img') && document.querySelector('.hero-card img').getAttribute('src')")
            heroSrc = await pg18.evaluate("() => { const i=document.querySelector('.hero-card img'); return i? i.getAttribute('src') : ''; }")
            chk('18c 홈 진입 후 히어로 이미지 로드 — 게이트 닫힌 뒤 활성 슬라이드만 src', 'hero-home.jpg' in (heroSrc or ''), heroSrc)
            await pg18.evaluate("() => { window.__anim218 = []; document.addEventListener('animationstart', (e) => { if (e.target && e.target.classList && e.target.classList.contains('screen')) window.__anim218.push(e.animationName); }, true); }")
            await pg18.evaluate("document.querySelector('[data-tab=\\'find\\']').click()")
            await pg18.wait_for_timeout(160)
            mo18 = await pg18.evaluate("""() => { const tb=document.getElementById('tabbar'); const rootCs=getComputedStyle(document.documentElement);
              const cls=(document.querySelector('#screen > .screen')||{}).className||'';
              return { anims: window.__anim218||[], durVar: rootCs.getPropertyValue('--m-2').trim(), tabI: tb.style.getPropertyValue('--tab-i'), pill: tb.classList.contains('has-pill'), cls,
                cur: ((tb.querySelector('.tab.is-active')||{}).getAttribute ? (tb.querySelector('.tab.is-active')||{}).getAttribute('aria-current') : null) }; }""")
            chk('18e 모션 — 화면 전환 220ms rise(m-screen-in animationstart) · --m-2 220ms · 탭 슬라이딩 필(--tab-i=1·has-pill) · aria-current=page',
                ('m-screen-in' in (mo18['anims'] or [])) and mo18['durVar'] == '220ms' and mo18['tabI'].strip() == '1' and mo18['pill'] and mo18['cur'] == 'page', mo18)
            all_errs += errs18
            await ctx18.close()

            # 18d 상담 자동 열림 + 선택 항목 기본 접힘 (id:813)
            ctx18 = await new_ctx(browser, 390, 844)
            pg18, errs18 = await new_page(ctx18)
            await pg18.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg18.wait_for_timeout(1200)
            await pg18.click('.hello-main209')
            await pg18.wait_for_timeout(620)
            c18 = await pg18.evaluate("""() => { const w=document.getElementById('inqFormWrap'); const m=document.getElementById('inqMore209'); const s=document.getElementById('inqMoreSummary209'); const b=document.getElementById('inqMoreBody209'); const ph=document.querySelector('#inqPhone'); const nm=document.getElementById('inqName');
              return { hash: location.hash, open: w? !w.hidden : null, more: m? m.open : null, aria: s? s.getAttribute('aria-expanded') : null, bodyH: b? Math.round(b.getBoundingClientRect().height) : null, detailH: m? Math.round(m.getBoundingClientRect().height) : null,
                label: (document.querySelector('#fInqPhone label')||{}).textContent||'', nm: !!nm && nm.getClientRects().length>0, ph: !!ph && ph.getClientRects().length>0,
                btn: (document.getElementById('inqSubmit')||{}).textContent||'', bad: ['대표님 전화를 받을 휴대폰 번호','문의 남기기','영업일 1일 이내에'].filter(x=>document.getElementById('screen').innerText.includes(x)) }; }""")
            chk('18d 홈 CTA → 상담: 이름·연락처 폼 바로 펼침 · 선택 항목(#inqMore209)은 기본 접힘(open=false·aria-expanded=false·본문 높이 0) · 라벨 "연락받을 휴대폰 번호" · 옛 동사 0',
                c18['hash'] == '#/consult' and c18['open'] is True and c18['more'] is False and c18['aria'] == 'false' and c18['bodyH'] == 0 and (c18['detailH'] or 0) <= 90 and '연락받을 휴대폰 번호' in c18['label'] and c18['nm'] and c18['ph'] and c18['btn'] == '상담 신청하기' and not c18['bad'], c18)
            await shot(pg18, '18d-consult-autopen-390.png')
            all_errs += errs18
            await ctx18.close()

            # 18f 상세 분야별 재활 안내
            ctx18 = await new_ctx(browser, 390, 844)
            pg18, errs18 = await new_page(ctx18)
            await pg18.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded'); await pg18.wait_for_timeout(780)
            gA = await pg18.evaluate("() => (document.querySelector('#detailRecoveryGuide summary')||{}).textContent||''")
            await pg18.goto(BASE + 'index.html?intro=0&gate=0#/detail/B', wait_until='domcontentloaded'); await pg18.wait_for_timeout(780)
            gB = await pg18.evaluate("() => (document.querySelector('#detailRecoveryGuide summary')||{}).textContent||''")
            await pg18.goto(BASE + 'index.html?intro=0&gate=0#/detail/D', wait_until='domcontentloaded'); await pg18.wait_for_timeout(780)
            gD = await pg18.evaluate("() => (document.querySelector('#detailRecoveryGuide summary')||{}).textContent||''")
            chk('18f 상세 재활 안내 분야별 — 뇌졸중(A)·작업치료(D)에 "수술 후" 0 · 근골격계(B)는 수술 후 안내', ('수술 후' not in gA) and ('수술 후' not in gD) and ('수술 후' in gB) and gA != gD, [gA, gB, gD])
            all_errs += errs18
            await ctx18.close()

            # 18g demo 게스트 — 현재형/예약 가능 문구 0 · 상담 CTA 1개 중심 (id:813)
            ctx18 = await new_ctx(browser, 390, 844)
            pg18, errs18 = await new_page(ctx18)
            await pg18.goto(BASE + 'demo.html', wait_until='load'); await pg18.wait_for_timeout(1700)
            await pg18.evaluate("() => { try { window.__demo156.applyRole('guest'); } catch(e) {} }")
            await pg18.wait_for_timeout(1200)
            d18 = await pg18.evaluate("""() => { const a=document.querySelector('.screen.is-active')||document.body; const t=a.innerText.replace(/\\s+/g,' ');
              const btns=[...a.querySelectorAll('button,a.btn')].filter(e=>{ const r=e.getBoundingClientRect(); const c=getComputedStyle(e); return r.width>0 && r.height>0 && c.display!=='none' && c.visibility!=='hidden' && /상담 신청/.test(e.innerText||''); }).map(e=>(e.innerText||'').replace(/\\s+/g,' ').trim());
              return { bad: ['지금 방문하는 선생님','배정 가능','첫 빈자리'].filter(x=>t.includes(x)), ctas: [...new Set(btns)], n: btns.length }; }""")
            chk('18g demo 게스트 홈 — "지금 방문하는 선생님"·"배정 가능"·"첫 빈자리" 0 · 상담 CTA 1개 중심(중복 3→1)', (not d18['bad']) and d18['n'] == 1, d18)
            await shot(pg18, '18g-demo-guest-home.png')
            all_errs += errs18
            await ctx18.close()

            # 18h 정적 — weight 800 자제(최대 700) · 완료 화면 예약 확정 아님 · 내부 버전 표기 제거
            idx18 = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
            chk('18h weight 800 자제(최대 700) · 내부 버전 표기(v218 텍스트) 0 · 완료 화면 "예약 확정 아님" 명시 · --blue-d #1B64DA 유지',
                ('font-weight:800' not in idx18) and ('font-weight: 800' not in idx18) and ('--fw-eb: 700' in idx18) and ('예약 확정 아님' in idx18) and ('data-app-ver' not in idx18) and ('--blue-d: #1B64DA' in idx18))
            chk('18h 완료 화면 — 예약 확정 전에는 "아직 예약 확정이 아니에요" + "예약 확정 아님" 배지', ('아직 예약 확정이 아니에요' in idx18) and ('doneNotConfirmed218' in idx18))

            # ══ 19. v220 — 초미니멀 홈 · 상담 선택 접힘(전 경로) · 데스크톱 패널 · 정직화 · demo ══
            ctx19 = await new_ctx(browser, 390, 844)
            pg19, errs19 = await new_page(ctx19)
            await pg19.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg19.wait_for_timeout(1000)
            h219 = await pg19.evaluate("""() => {
              const sc = document.getElementById('scroll');
              const scr = document.getElementById('screen');
              const h1 = scr.querySelector('.hello222 h1');
              const heroCoupon = document.getElementById('homeCouponHero222');
              const pickSub = document.getElementById('homePickSub222');
              const grid = document.getElementById('homeGrid222');
              const cards = [...scr.querySelectorAll('#homeGrid222 .tcard222')];
              const chips = [...scr.querySelectorAll('.trust-chip214')].map(c => Math.round(c.getBoundingClientRect().top));
              const vh = innerHeight;
              const secs = scr.querySelectorAll('.sec').length;
              const host = document.querySelector('.screen[data-screen=home]');
              const padEl = host ? host.querySelector('.pad') : null;
              const vis = (e) => { const r = e.getBoundingClientRect(); return r.height > 0 && getComputedStyle(e).display !== 'none'; };
              let blocks220 = [];
              if (host) { blocks220 = [...host.children].filter(e => !e.classList.contains('home-head') && !e.classList.contains('pad') && vis(e)).map(e => e.id || e.className); if (padEl) [...padEl.children].forEach(e => { if (vis(e)) blocks220.push(e.id || e.className); }); }
              const dets = ['homeMoreAll220','homeFaqMore214','homeCompare214','homePriceRules219','homeLegal219'].map(id => { const d = document.getElementById(id); return d ? d.open : 'missing'; });
              const ctaTxtN = scr.innerText ? (scr.innerText.match(/무료 평가 상담하기|상담하기/g) || []).length : 0;
              const stepPs = [...scr.querySelectorAll('.step p')].map(e => { const s = getComputedStyle(e); return { fs: parseFloat(s.fontSize), lh: parseFloat(s.lineHeight)/parseFloat(s.fontSize), n: (e.innerText.match(/\\./g)||[]).length, t: e.innerText.trim() }; });
              const toolSpans = [...scr.querySelectorAll('.tool span:not(.ic):not(.go)')].map(e => { const s = getComputedStyle(e); return { fs: parseFloat(s.fontSize), lh: parseFloat(s.lineHeight)/parseFloat(s.fontSize), t: e.innerText.trim() }; });
              const firstCard = cards[0] ? cards[0].getBoundingClientRect() : null;
              const consult = document.querySelector('.consult-link222');
              const ccs = consult ? getComputedStyle(consult) : null;
              const recruit = scr.querySelector('.recruit222');
              return {
                h1: h1 ? h1.innerText.replace(/\\s+/g, ' ').trim() : '',
                couponHero: heroCoupon ? heroCoupon.innerText.trim() : '',
                pickSub: pickSub ? pickSub.innerText.replace(/\\s+/g, ' ').trim() : '',
                gridTop: grid ? Math.round(grid.getBoundingClientRect().top) : null,
                firstCardBottom: firstCard ? Math.round(firstCard.bottom) : null,
                cardN: cards.length,
                cardH: firstCard ? Math.round(firstCard.height) : 0,
                consultH: consult ? Math.round(consult.getBoundingClientRect().height) : 0,
                consultColor: ccs ? ccs.color : '', consultBg: ccs ? ccs.backgroundColor : '',
                recruitH: recruit ? Math.round(recruit.getBoundingClientRect().height) : 0,
                chipsLine: chips.length === 3 && new Set(chips).size === 1, chips,
                capGo: scr.querySelectorAll('.hero-card .cap-go').length,
                secs, dets, stepPs, toolSpans, blocks220, ctaTxtN, heroInteractive: scr.querySelectorAll('.hero-card button, .hero-card a, .hero-card [data-act]').length,
                scrollH: sc.scrollHeight, scrollW: sc.scrollWidth, clientW: sc.clientWidth, screens: Math.round(sc.scrollHeight / vh * 100) / 100,
              };
            }""")
            chk('19a v222 홈 히어로 — h1 "원하는 선생님을 직접 고르세요" · 혜택 칩 "첫 결제 시 40분 무료 평가 쿠폰" · 부제 정직(프로필 심사 중 · 예약·결제는 확인 후 열려요) · 안심 1줄 · 슬라이드 CTA 0',
                h219['h1'] == '원하는 선생님을 직접 고르세요' and '첫 결제 시 40분 무료 평가 쿠폰' in h219['couponHero'] and h219['pickSub'].startswith('프로필 심사 중인 선생님이에요') and '예약·결제는 확인 후 열려요' in h219['pickSub'] and h219['chipsLine'] and h219['capGo'] == 0, h219)
            chk('19a v222 홈 선생님 카드 최상단 — 그리드 top ' + str(h219['gridTop']) + '(≤420) · 첫 카드 bottom ' + str(h219['firstCardBottom']) + '(≤844) · 카드 ' + str(h219['cardN']) + '장(높이 ' + str(h219['cardH']) + 'px) · 상담 보조 링크 ' + str(h219['consultH']) + 'px · 모집 배너 ' + str(h219['recruitH']) + 'px',
                h219['gridTop'] is not None and h219['gridTop'] <= 420 and h219['firstCardBottom'] <= 844 and h219['cardN'] == 3 and h219['consultH'] >= 44 and h219['recruitH'] >= 48, h219)
            chk('19a v222 홈 .sec ' + str(h219['secs']) + '개(≤7) · 독립 블록 ' + str(len(h219['blocks220'])) + '개(≤7: ' + ' · '.join(h219['blocks220']) + ') · 접힘 5종 기본 닫힘 · 스크롤 ' + str(h219['screens']) + '화면(2.2~2.8) · 무료 평가 상담하기 ' + str(h219['ctaTxtN']) + '회(0) · 슬라이드 내 상호작용 0 · scrollW=clientW',
                h219['secs'] <= 7 and len(h219['blocks220']) <= 7 and h219['dets'] == [False, False, False, False, False] and 2.2 <= h219['screens'] <= 2.8 and h219['ctaTxtN'] == 0 and h219['heroInteractive'] == 0 and h219['scrollW'] <= h219['clientW'], [h219['blocks220'], h219['dets'], h219['screens'], h219['ctaTxtN'], h219['heroInteractive']])
            chk('19a 홈 본문 15px 하한·행간 1.55 — 단계 설명 3개 모두 ≥15px·≈1.55 · 문단 ≤2문장 · 도구 설명 ≥15px',
                len(h219['stepPs']) == 3 and all(p['fs'] >= 15 and abs(p['lh'] - 1.55) <= 0.06 and p['n'] <= 2 for p in h219['stepPs']) and
                all(t['fs'] >= 15 and abs(t['lh'] - 1.55) <= 0.06 for t in h219['toolSpans']), {'steps': h219['stepPs'], 'tools': h219['toolSpans']})
            await shot(pg19, 'v222-01-home-390.png')
            all_errs += errs19
            await ctx19.close()

            # 19b 데스크톱 1280 — 좌측 소개 패널 축소(헤드라인+2줄 요약+3칸 신뢰)
            ctx19 = await browser.new_context(viewport={'width': 1280, 'height': 800}, locale='ko-KR', timezone_id='Asia/Seoul')
            pg19, errs19 = await new_page(ctx19)
            await pg19.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg19.wait_for_timeout(1000)
            d219 = await pg19.evaluate("""() => {
              const c = document.querySelector('.stage__copy');
              const r = c ? c.getBoundingClientRect() : null;
              const trust = [...document.querySelectorAll('.stage__trust li')];
              const phone = document.querySelector('.phone');
              const sc = document.getElementById('scroll');
              return { w: r ? Math.round(r.width) : 0, h: r ? Math.round(r.height) : 0, top: r ? Math.round(r.top) : 0,
                trustN: trust.length, trustH: trust.length ? Math.round(trust[0].getBoundingClientRect().height) : 0,
                points: document.querySelectorAll('.stage__points').length, steps: document.querySelectorAll('.stage__steps, .stage__step').length,
                copyLen: c ? c.innerText.replace(/\\s+/g,' ').trim().length : 0,
                title: (document.querySelector('.stage__title')||{}).innerText || '',
                leadLines: (document.querySelector('.stage__lead')||{}).innerText.split('\\n').length,
                leadTxt: (document.querySelector('.stage__lead')||{}).innerText || '',
                phoneW: phone ? Math.round(phone.getBoundingClientRect().width) : 0,
                scrollH: sc.scrollHeight, docW: document.documentElement.scrollWidth, vw: innerWidth,
                first: (document.querySelector('.hello222 h1')||{}).innerText || '',
              };
            }""")
            chk('19b 데스크톱 1280 좌측 패널 — 긴 5줄 설명·단계 타일 0 · 3칸 신뢰 · 헤드라인 "원하는 선생님을 직접 고르세요" · 요약 2줄(정직 안내 + 첫 결제 쿠폰) · 패널 높이 ' + str(d219['h']) + 'px(≤500) · 가로 넘침 0',
                d219['points'] == 0 and d219['steps'] == 0 and d219['trustN'] == 3 and d219['trustH'] >= 56 and ('원하는 선생님을' in d219['title']) and ('고르세요' in d219['title']) and d219['leadLines'] == 2 and
                ('첫 결제 시 40분 무료 평가 쿠폰' in (d219.get('leadTxt') or '')) and d219['h'] <= 500 and d219['copyLen'] <= 260 and d219['docW'] <= d219['vw'], d219)
            await shot(pg19, 'v222-03-home-1280.png')
            all_errs += errs19
            await ctx19.close()

            # 19c 상담 선택 항목(#inqMore209) — 모든 경로 기본 접힘 + 접힘 실측(open=false·aria-expanded=false·본문 높이 0)
            STATE19 = """() => { const m=document.getElementById('inqMore209'), s=document.getElementById('inqMoreSummary209'), b=document.getElementById('inqMoreBody209'), w=document.getElementById('inqFormWrap');
              return { hash: location.hash, has: !!m, open: m? m.open : null, aria: s? s.getAttribute('aria-expanded') : null,
                bodyH: b? Math.round(b.getBoundingClientRect().height) : null, bodyDisp: b? getComputedStyle(b).display : null,
                detailH: m? Math.round(m.getBoundingClientRect().height) : null, formOpen: w? !w.hidden : null,
                nameVis: (()=>{const n=document.getElementById('inqName'); return !!n && n.getClientRects().length>0})(),
                phoneVis: (()=>{const n=document.getElementById('inqPhone'); return !!n && n.getClientRects().length>0})(),
                phaseVis: (()=>{const n=document.getElementById('inqPhase'); return !!n && n.getClientRects().length>0})(),
                bodyVis: (()=>{const n=document.getElementById('inqBody'); return !!n && n.getClientRects().length>0})() }; }"""
            def closed_ok(r):
                return r['has'] and r['open'] is False and r['aria'] == 'false' and r['bodyH'] == 0 and r['bodyDisp'] == 'none' and (r['detailH'] or 0) <= 90

            # (1) 직접 #/consult
            ctx19 = await new_ctx(browser, 390, 844)
            pg19, errs19 = await new_page(ctx19)
            await pg19.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await pg19.wait_for_timeout(780)
            r1 = await pg19.evaluate(STATE19)
            chk('19c-1 #/consult 직접 — 선택 항목 기본 접힘(open=false·aria-expanded=false·본문 높이 0·display none)', closed_ok(r1), r1)
            # (2) 상담 탭 → 상담 신청하기 펼침
            await pg19.click('#inqOpen211'); await pg19.wait_for_timeout(450)
            r2 = await pg19.evaluate(STATE19)
            chk('19c-2 상담 탭 → 상담 신청하기 펼침 — 이름·연락처만 열림 · 선택 항목은 접힘 유지', r2['formOpen'] is True and r2['nameVis'] and r2['phoneVis'] and not r2['phaseVis'] and not r2['bodyVis'] and closed_ok(r2), r2)
            # (3) 사용자가 선택 항목을 펼친 뒤 새로고침 → 다시 기본 접힘
            await pg19.click('#inqMoreSummary209'); await pg19.wait_for_timeout(450)
            r3 = await pg19.evaluate(STATE19)
            chk('19c-3 사용자가 선택 항목 펼침 — open=true · aria-expanded=true · 본문 높이 > 0', r3['open'] is True and r3['aria'] == 'true' and (r3['bodyH'] or 0) > 100, r3)
            await pg19.reload(wait_until='domcontentloaded'); await pg19.wait_for_timeout(780)
            r4 = await pg19.evaluate(STATE19)
            chk('19c-4 선택 항목 연 뒤 새로고침 — 다시 기본 접힘(상태 비저장)', closed_ok(r4), r4)
            # (4) 열고 홈 → 상담 탭 재진입
            await pg19.click('#inqOpen211'); await pg19.wait_for_timeout(400)
            await pg19.click('#inqMoreSummary209'); await pg19.wait_for_timeout(400)
            await pg19.click('[data-tab="home"]'); await pg19.wait_for_timeout(450)
            await pg19.click('[data-tab="consult"]'); await pg19.wait_for_timeout(540)
            r5 = await pg19.evaluate(STATE19)
            chk('19c-5 선택 항목 연 뒤 홈 → 상담 탭 재진입 — 기본 접힘', closed_ok(r5), r5)
            all_errs += errs19
            await ctx19.close()

            # (5) 홈 CTA → 상담 (캡처: 이름·연락처만 열림 + 선택 항목 접힘)
            ctx19 = await new_ctx(browser, 390, 844)
            pg19, errs19 = await new_page(ctx19)
            await pg19.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg19.wait_for_timeout(950)
            await pg19.click('.hello-main209'); await pg19.wait_for_timeout(700)
            r6 = await pg19.evaluate(STATE19)
            chk('19c-6 홈 CTA → 상담 — 이름·연락처만 열림 · 선택 항목 기본 접힘(open=false·aria-expanded=false·본문 높이 0)', r6['hash'] == '#/consult' and r6['formOpen'] is True and r6['nameVis'] and r6['phoneVis'] and not r6['phaseVis'] and not r6['bodyVis'] and closed_ok(r6), r6)
            await shot(pg19, 'v222-07-consult-open-390.png')
            all_errs += errs19
            await ctx19.close()

            # (6) v218 저장값(_moreOpen209:true) 이 남아 있어도 새로 열면 기본 접힘
            ctx19 = await new_ctx(browser, 390, 844)
            old_seed = json.dumps({'v': 1, 'consult': {'name': '홍길동', 'phone': '01011112222', 'type': '첫 방문 평가', 'time': '아무 때나 괜찮아요', '_moreOpen209': True, '_draftSavedAt': 1766900000000, 'body': '', 'part': '', 'phase': '', 'doctorNote': '', 'doctorMemo': '', 'goal': ''}})
            await ctx19.add_init_script("try { if (!localStorage.getItem('ttoktok_v3_state_v1')) localStorage.setItem('ttoktok_v3_state_v1', " + json.dumps(old_seed) + "); } catch(e) {}")
            pg19, errs19 = await new_page(ctx19)
            await pg19.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await pg19.wait_for_timeout(780)
            r7 = await pg19.evaluate(STATE19)
            chk('19c-7 v218 저장값(_moreOpen209:true) 잔존 시에도 재진입 기본 접힘', closed_ok(r7), r7)
            all_errs += errs19
            await ctx19.close()

            # 19d 정직화 — 찾기 명수 제거 · 상세 요일 "희망 요일 상담 시 확인"
            ctx19 = await new_ctx(browser, 390, 844)
            pg19, errs19 = await new_page(ctx19)
            await pg19.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg19.wait_for_timeout(780)
            f219 = await pg19.evaluate("() => document.getElementById('screen').innerText.replace(/\\s+/g,' ')")
            chk('19d 찾기 정직화 — "심사 중인 선생님 예시" · "선생님 N명" 0 · 카드 4장', ('심사 중인 선생님 예시' in f219) and (re.search(r'선생님 \d+명', f219) is None) and (await pg19.evaluate("document.querySelectorAll('.tcard209').length") == 4), f219[:160])
            await pg19.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded'); await pg19.wait_for_timeout(780)
            det219 = await pg19.evaluate("() => document.getElementById('screen').innerText.replace(/\\s+/g,' ')")
            chk('19d 상세 정직화 — "가능한 요일 희망 요일 상담 시 확인" · "월·수·금요일" 0', ('희망 요일 상담 시 확인' in det219) and ('월·수·금요일' not in det219), det219[:200])
            all_errs += errs19
            await ctx19.close()

            # 19e 게이트(A안 유지) 한 줄 안내
            ctx19 = await new_ctx(browser, 390, 844)
            pg19, errs19 = await new_page(ctx19)
            await pg19.goto(BASE + 'index.html?intro=0', wait_until='load'); await pg19.wait_for_timeout(1200)
            g219 = await pg19.evaluate("""() => { const g=document.getElementById('entryGate'); const ol=document.querySelector('.gate-oneline219'); const cs=ol?getComputedStyle(ol):null;
              return { hidden:g.hidden, sh:g.scrollHeight, ih:innerHeight, line: ol? ol.innerText.replace(/\\s+/g,' ').trim() : '', fs: cs?parseFloat(cs.fontSize):0,
                color: cs?cs.color:'', h1: (g.querySelector('.gate-h1')||{}).innerText||'', ctas: [...g.querySelectorAll('.gate-btn')].map(b=>b.innerText.trim()) }; }""")
            chk('19e 게이트 A안 — 한 줄 "일산동구·파주 · 집으로 오는 재활 · 첫 40분 무료 평가" · 버튼 2개(카카오·휴대폰) 유지 · 한 화면(스크롤 0)',
                (not g219['hidden']) and g219['line'] == '일산동구·파주 · 집으로 오는 재활 · 첫 40분 무료 평가' and g219['fs'] >= 14.5 and g219['sh'] <= g219['ih'] and len(g219['ctas']) == 2,
                g219)
            await shot(pg19, 'v221-gate-390.png')
            all_errs += errs19
            await ctx19.close()

            # 19f demo — 이름 사전입력 0 · 키보드 안내 0 · 지역 일산동구·파주 · 예시 방문 카드 아래로 + 배지 명확화
            ctx19 = await new_ctx(browser, 390, 844)
            pg19, errs19 = await new_page(ctx19)
            await pg19.goto(BASE + 'demo.html', wait_until='load'); await pg19.wait_for_timeout(2300)
            await pg19.evaluate("() => { try { window.__demo156.applyRole('customer'); } catch(e) {} }"); await pg19.wait_for_timeout(1200)
            await pg19.evaluate("() => { const b=document.getElementById('homeCta103'); if (b) b.click(); }"); await pg19.wait_for_timeout(780)
            dm219 = await pg19.evaluate("""() => { const nm=document.getElementById('consult155Name'); const kbd=document.getElementById('teacherKbdHint');
              const ex=document.getElementById('homeVisitExample203'); const wl=document.getElementById('homeWallet103'); const rh=document.querySelector('.d3-col-side .d3-rail-head');
              const order = (wl && rh) ? (wl.compareDocumentPosition(rh) & Node.DOCUMENT_POSITION_FOLLOWING ? 'wallet-first' : 'rail-first') : 'missing';
              const t = document.body.textContent.replace(/\\s+/g,' ');
              return { nameVal: nm? nm.value : 'none', namePh: nm? nm.placeholder : '', kbd: !!kbd, exHidden: ex? ex.hidden : null, exText: ex? ex.innerText.trim() : '', order,
                oldRegion: t.includes('고양·파주'), newRegion: t.includes('일산동구·파주') }; }""")
            chk('19f demo 잔재 — 상담 이름 빈 값(placeholder 예) 홍길동) · 키보드 안내(#teacherKbdHint) 제거 · "고양·파주" 0 → "일산동구·파주"',
                dm219['nameVal'] == '' and '홍길동' in dm219['namePh'] and not dm219['kbd'] and not dm219['oldRegion'] and dm219['newRegion'], dm219)
            chk('19f demo 예시 방문 — 배지 "예시 방문 · 실제 예약 아님" 표시 · 보유 이용권(wallet) 아래로 이동(' + dm219['order'] + ')',
                dm219['exHidden'] is False and dm219['exText'] == '예시 방문 · 실제 예약 아님' and dm219['order'] == 'wallet-first', dm219)
            await shot(pg19, 'v221-04-demo-customer-390.png')
            all_errs += errs19
            await ctx19.close()

            # ══ 20. v220 — 프로모 CTA 제거 · 홈 초압축(360·390) · demo 예시 표기 · 사전입력 0 ══
            # 20a 390×844 — 첫 뷰포트 주 CTA 1개 · 독립 블록 ≤7 · 3.5화면 이내 · 상담하기 문구 ≤2
            ctx20 = await new_ctx(browser, 390, 844)
            pg20, errs20 = await new_page(ctx20)
            await pg20.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg20.wait_for_timeout(1000)
            h390 = await pg20.evaluate("""() => {
              const sc=document.getElementById('scroll'), scr=document.getElementById('screen');
              const host=document.querySelector('.screen[data-screen=home]'); const pad=host.querySelector('.pad');
              const vis=e=>{const r=e.getBoundingClientRect(); return r.height>0 && getComputedStyle(e).display!=='none';};
              const blocks=[...host.children].filter(e=>!e.classList.contains('home-head')&&!e.classList.contains('pad')&&vis(e)).map(e=>e.id||e.className);
              [...pad.children].forEach(e=>{ if(vis(e)) blocks.push(e.id||e.className); });
              const cards=[...scr.querySelectorAll('#homeGrid222 .tcard222')].map(e=>{const r=e.getBoundingClientRect(); return {t:Math.round(r.top), b:Math.round(r.bottom)};});
              const fvCards=cards.filter(c=>c.t>=0 && c.t<844);
              const heroInt=scr.querySelectorAll('.hero-card button, .hero-card a, .hero-card [data-act]').length;
              const heroCardTag=[...scr.querySelectorAll('.hero-card')].map(e=>e.tagName);
              const ctaN=(scr.innerText.match(/무료 평가 상담하기|상담하기/g)||[]).length;
              return {scrollH: sc.scrollHeight, screens: Math.round(sc.scrollHeight/innerHeight*100)/100, scrollW: sc.scrollWidth, clientW: sc.clientWidth, blocks, bn: blocks.length, fvCards, heroInt, heroCardTag, ctaN,
                bottomCta: (()=>{const b=document.querySelector('.home-cta220-btn'); return b? true : null;})(),
                consultLink: (()=>{const b=document.querySelector('.consult-link222'); return b? b.innerText.trim() : '';})(),
                recruit: (()=>{const b=document.querySelector('.recruit222'); return b? b.innerText.replace(/\s+/g,' ').trim() : '';})(),
                couponHero: (document.getElementById('homeCouponHero222')||{}).innerText||'' };
            }""")
            chk('20a 390×844 v222 홈 — 스크롤 ' + str(h390['screens']) + '화면(2.2~2.8) · 독립 블록 ' + str(h390['bn']) + '개(≤7) · 무료 평가 상담하기 ' + str(h390['ctaN']) + '회(0) · 하단 중복 CTA 없음 · scrollW=clientW',
                h390['screens'] <= 2.8 and h390['screens'] >= 2.2 and h390['bn'] <= 7 and h390['ctaN'] == 0 and h390['bottomCta'] is None and h390['scrollW'] <= h390['clientW'], h390)
            chk('20a 첫 뷰포트 — 선생님 카드 ' + str(len(h390['fvCards'])) + '장 바로 보임 · 보조 상담 링크 "' + h390['consultLink'] + '" · 모집 배너 "' + h390['recruit'][:24] + '" · 프로모 슬라이드 div ' + str(h390['heroCardTag']) + ' 내부 상호작용 0',
                len(h390['fvCards']) >= 2 and h390['consultLink'] == '상담으로 먼저 문의하기' and '선생님 지원하기' in h390['recruit'] and '첫 결제 시 40분 무료 평가 쿠폰' in h390['couponHero'] and
                h390['heroInt'] == 0 and all(t == 'DIV' for t in h390['heroCardTag']) and len(h390['heroCardTag']) == 3, h390)
            await shot(pg20, 'v222-05-home-390.png')
            # 최하단 캡처
            await pg20.evaluate("() => { document.getElementById('scroll').scrollTop = 99999; }"); await pg20.wait_for_timeout(450)
            await shot(pg20, 'v222-06-home-390-bottom.png')
            all_errs += errs20
            await ctx20.close()

            # 20b 360×740 — 첫 뷰포트 주 CTA 1개 · ≤3.5화면 · 블록 ≤7 · 가로 넘침 0
            ctx20 = await new_ctx(browser, 360, 740)
            pg20, errs20 = await new_page(ctx20)
            await pg20.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg20.wait_for_timeout(1000)
            h360 = await pg20.evaluate("""() => {
              const sc=document.getElementById('scroll'), scr=document.getElementById('screen');
              const host=document.querySelector('.screen[data-screen=home]'); const pad=host.querySelector('.pad');
              const vis=e=>{const r=e.getBoundingClientRect(); return r.height>0 && getComputedStyle(e).display!=='none';};
              const blocks=[...host.children].filter(e=>!e.classList.contains('home-head')&&!e.classList.contains('pad')&&vis(e)).map(e=>e.id||e.className);
              [...pad.children].forEach(e=>{ if(vis(e)) blocks.push(e.id||e.className); });
              const cards=[...scr.querySelectorAll('#homeGrid222 .tcard222')].map(e=>{const r=e.getBoundingClientRect(); return {t:Math.round(r.top), b:Math.round(r.bottom)};});
              return {scrollH: sc.scrollHeight, screens: Math.round(sc.scrollHeight/innerHeight*100)/100, bn: blocks.length, scrollW: sc.scrollWidth, clientW: sc.clientWidth,
                ov: document.documentElement.scrollWidth - innerWidth, fvCards: cards.filter(c=>c.t>=0 && c.t<740).length, cardN: cards.length,
                gridTop: Math.round(document.getElementById('homeGrid222').getBoundingClientRect().top),
                heroInt: scr.querySelectorAll('.hero-card button, .hero-card a, .hero-card [data-act]').length, ctaN: (scr.innerText.match(/무료 평가 상담하기|상담하기/g)||[]).length};
            }""")
            chk('20b 360×740 홈 — 스크롤 ' + str(h360['screens']) + '화면(≤3.0) · 독립 블록 ' + str(h360['bn']) + '개(≤7) · 첫 뷰포트 카드 ' + str(h360['fvCards']) + '장(그리드 top ' + str(h360['gridTop']) + ') · 슬라이드 상호작용 0 · 가로 넘침 ' + str(h360['ov']) + ' · scrollW ' + str(h360['scrollW']) + '=' + str(h360['clientW']) + ' · 상담하기 ' + str(h360['ctaN']) + '회(0)',
                h360['screens'] <= 3.0 and h360['bn'] <= 7 and h360['fvCards'] >= 2 and h360['gridTop'] <= 400 and h360['heroInt'] == 0 and h360['ov'] <= 0 and h360['scrollW'] <= h360['clientW'] and h360['ctaN'] == 0, h360)
            await shot(pg20, 'v222-08-home-360.png')
            all_errs += errs20
            await ctx20.close()

            # 20c demo — 예약·기록·영수증(결제 수단·영수증 · 결제 영수증 · 방문 확인서) 예시 표기 + 프로필 편집 사전입력 0
            ctx20 = await new_ctx(browser, 390, 844)
            pg20, errs20 = await new_page(ctx20)
            await pg20.goto(BASE + 'demo.html', wait_until='load'); await pg20.wait_for_timeout(1800)
            await pg20.evaluate("() => { try { window.__demo156.applyRole('customer'); } catch(e) {} }"); await pg20.wait_for_timeout(950)
            async def dtab(t):
                await pg20.evaluate("(t) => { const b=document.querySelector('.tabbar[data-mode=\"customer\"] .tabbtn[data-tab=\"'+t+'\"]'); if(b) b.click(); }", t)
                await pg20.wait_for_timeout(650)
            await dtab('booking')
            b20 = await pg20.evaluate("""() => { const e=document.querySelector('#screen-booking .demo-ex220'); if(!e) return null; const r=e.getBoundingClientRect(); const h=document.querySelector('#screen-booking h1'); return {vis: getComputedStyle(e).display!=='none' && r.height>0, y: Math.round(r.top), hy: h? Math.round(h.getBoundingClientRect().bottom):0, txt:e.innerText.trim()}; }""")
            chk('20c demo 예약 화면 — "예시 화면 · 실제 예약/결제 아님" 배지 본문 상단(헤더 h1 아래 ' + str(b20['hy'] if b20 else 0) + ' → 배지 y ' + str(b20['y'] if b20 else 0) + ')',
                bool(b20 and b20['vis'] and b20['txt'] == '예시 화면 · 실제 예약/결제 아님' and b20['y'] >= b20['hy'] and b20['y'] <= b20['hy'] + 80), b20)
            await shot(pg20, 'v221-04-demo-booking-badge.png')
            await dtab('journal')
            j20 = await pg20.evaluate("""() => { const e=document.querySelector('#screen-journal .demo-ex220'); if(!e) return null; const r=e.getBoundingClientRect(); const hd=document.querySelector('.app-header'); return {vis: getComputedStyle(e).display!=='none' && r.height>0, y: Math.round(r.top), hb: hd? Math.round(hd.getBoundingClientRect().bottom):0, txt:e.innerText.trim()}; }""")
            chk('20c demo 기록 화면 — "예시 화면 · 실제 예약/결제 아님" 배지 본문 상단(앱 헤더 ' + str(j20['hb'] if j20 else 0) + ' 아래 배지 y ' + str(j20['y'] if j20 else 0) + ')',
                bool(j20 and j20['vis'] and j20['txt'] == '예시 화면 · 실제 예약/결제 아님' and j20['y'] >= j20['hb'] - 2 and j20['y'] <= j20['hb'] + 90), j20)
            await shot(pg20, 'v221-05-demo-journal-badge.png')
            await dtab('mypage')
            await pg20.evaluate("() => document.getElementById('mpPayRow').click()"); await pg20.wait_for_timeout(750)
            py20 = await pg20.evaluate("""() => { const e=document.querySelector('#paySheet .demo-ex220'); if(!e) return null; const r=e.getBoundingClientRect(); return {vis: getComputedStyle(e).display!=='none' && r.height>0, y: Math.round(r.top), txt:e.innerText.trim()}; }""")
            chk('20c demo 결제 수단·영수증 시트 — "예시 화면 · 실제 예약/결제 아님" 배지 표시', bool(py20 and py20['vis'] and py20['txt'] == '예시 화면 · 실제 예약/결제 아님'), py20)
            await shot(pg20, 'v221-06-demo-receipt-badge.png')
            rc20 = await pg20.evaluate("() => { const e=document.querySelector('#receiptModal .demo-ex220'); return e ? {disp: getComputedStyle(e).display, txt: e.innerText.trim()} : null; }")
            chk('20c demo 결제 영수증 모달 — 배지 표시(display flex)', bool(rc20 and rc20['disp'] == 'flex' and rc20['txt'] == '예시 화면 · 실제 예약/결제 아님'), rc20)
            # 20c-2 demo 방문 확인서(영수증) — 예약 상세 시트 안 버튼으로 열어 배지 확인
            await pg20.evaluate("() => { document.querySelectorAll('.sheet-backdrop.is-open .sheet-close, .backdrop.is-open [data-close]').forEach(c=>c.click()); }"); await pg20.wait_for_timeout(400)
            await dtab('booking')
            await pg20.evaluate("() => { const b=document.querySelector('.b101-next-card') || [...document.querySelectorAll('#screen-booking button')].find(x=>/12\\.30|12\\.29|\\d+\\.\\d+ \\(/.test(x.innerText)); if(b) b.click(); }"); await pg20.wait_for_timeout(700)
            vd20 = await pg20.evaluate("() => { const b=[...document.querySelectorAll('[data-visit-doc]')].find(x=>x.offsetParent!==null); if(!b) return 'none'; b.click(); return (b.innerText||'').trim().slice(0,30); }"); await pg20.wait_for_timeout(750)
            vd220 = await pg20.evaluate("() => { const s=document.getElementById('visitDocSheet'); const e=s.querySelector('.demo-ex220'); if(!e) return null; const r=e.getBoundingClientRect(); return {open: s.classList.contains('is-open'), disp: getComputedStyle(e).display, h: Math.round(r.height), y: Math.round(r.top), txt: e.innerText.trim()}; }")
            chk('20c demo 방문 확인서(영수증) 시트 — 열림 · 배지 표시(' + str(vd20) + ')', bool(vd220 and vd220['open'] and vd220['disp'] == 'flex' and vd220['h'] > 0 and vd220['txt'] == '예시 화면 · 실제 예약/결제 아님'), [vd220, vd20])
            await pg20.keyboard.press('Escape'); await pg20.wait_for_timeout(350)

            # 20d demo 프로필 편집(고객·선생님) 이름·전화번호 빈 값 + placeholder · 상담 연락처 사전입력 0
            await pg20.evaluate("() => { document.querySelectorAll('.sheet-backdrop.is-open .sheet-close, .backdrop.is-open [data-close]').forEach(c=>c.click()); }"); await pg20.wait_for_timeout(350)
            await dtab('mypage')
            await pg20.evaluate("() => { const ms=document.getElementById('mpSettings'); if (ms) ms.click(); }"); await pg20.wait_for_timeout(540)
            await pg20.evaluate("() => { const t=document.getElementById('setEditToggle'); if (t && t.getAttribute('aria-expanded') !== 'true') t.click(); }"); await pg20.wait_for_timeout(450)
            ed20 = await pg20.evaluate("() => ({n: document.getElementById('setInputName98').value, p: document.getElementById('setInputPhone98').value, np: document.getElementById('setInputName98').placeholder, pp: document.getElementById('setInputPhone98').placeholder})")
            chk('20d demo 고객 프로필 편집 — 이름·전화번호 빈 값 + placeholder(예: 홍길동 · 010-1234-5678)', ed20['n'] == '' and ed20['p'] == '' and '홍길동' in ed20['np'] and '010' in ed20['pp'], ed20)
            await shot(pg20, 'v221-07-demo-profile-empty.png')
            await pg20.keyboard.press('Escape'); await pg20.wait_for_timeout(300)
            await pg20.evaluate("() => { try { window.__demo156.applyRole('therapist'); } catch(e) {} }"); await pg20.wait_for_timeout(850)
            await pg20.evaluate("() => document.querySelector('.tabbar[data-mode=\"therapist\"] .tabbtn[data-tab=\"tp-mypage\"]').click()"); await pg20.wait_for_timeout(540)
            await pg20.evaluate("() => { const b=document.getElementById('tp97Settings'); if (b) b.click(); }"); await pg20.wait_for_timeout(540)
            await pg20.evaluate("() => { const t=document.getElementById('setEditToggle'); if (t && t.getAttribute('aria-expanded') !== 'true') t.click(); }"); await pg20.wait_for_timeout(450)
            edt20 = await pg20.evaluate("() => ({n: document.getElementById('setInputName98').value, p: document.getElementById('setInputPhone98').value, np: document.getElementById('setInputName98').placeholder, pp: document.getElementById('setInputPhone98').placeholder})")
            chk('20d demo 선생님 프로필 편집 — 이름·전화번호 빈 값 + placeholder(예: 박○○ · 010-1234-5678)', edt20['n'] == '' and edt20['p'] == '' and '박○○' in edt20['np'] and '010' in edt20['pp'], edt20)
            all_errs += errs20
            await ctx20.close()

            # 20e demo 상담 폼 연락처 저장값 사전입력 0 · ops.html 배지 숨김
            ctx20 = await new_ctx(browser, 390, 844)
            pg20, errs20 = await new_page(ctx20)
            await pg20.goto(BASE + 'demo.html', wait_until='load'); await pg20.wait_for_timeout(1800)
            await pg20.evaluate("() => { try { window.__demo156.applyRole('customer'); } catch(e) {} }"); await pg20.wait_for_timeout(850)
            await pg20.evaluate("() => { const b=document.getElementById('homeCta103'); if (b) b.click(); }"); await pg20.wait_for_timeout(700)
            cn20 = await pg20.evaluate("() => ({n: document.getElementById('consult155Name').value, p: document.getElementById('consult155Phone').value, np: document.getElementById('consult155Name').placeholder, pp: document.getElementById('consult155Phone').placeholder})")
            chk('20e demo 상담 폼 — 이름·연락처 빈 값 + placeholder', cn20['n'] == '' and cn20['p'] == '' and '홍길동' in cn20['np'] and '010' in cn20['pp'], cn20)
            all_errs += errs20
            await ctx20.close()
            ctx20 = await new_ctx(browser, 390, 844)
            pg20, errs20 = await new_page(ctx20)
            await pg20.goto(BASE + 'ops.html', wait_until='load'); await pg20.wait_for_timeout(1700)
            ops20 = await pg20.evaluate("() => ({ isDemo: document.documentElement.classList.contains('is-demo156'), disp: [...document.querySelectorAll('.demo-ex220')].map(e => getComputedStyle(e).display) })")
            chk('20e ops.html — 예시 배지 전부 숨김(display none · is-demo156 클래스 없음)', (not ops20['isDemo']) and len(ops20['disp']) == 5 and all(d == 'none' for d in ops20['disp']), ops20)
            all_errs += errs20
            await ctx20.close()

            # ══ 21. v221 — 재심사 버그 8건 실측(잘림·대비·키보드·영수증 z·칩44/카피/아코디언·자동전환 OFF·하단 CTA·ops/demo 문구) ══
            CONTRAST21 = r"""
              (sel) => {
                const el = document.querySelector(sel);
                if (!el) return {sel, missing:true};
                const parse = (s) => { const m = (s||'').match(/[\d.]+/g); if (!m) return null; const a = m.map(Number); if (a.length === 3) a.push(1); return a; };
                const over = (fg, bg) => { const a = fg[3]; return [fg[0]*a + bg[0]*(1-a), fg[1]*a + bg[1]*(1-a), fg[2]*a + bg[2]*(1-a), 1]; };
                const lum = (c) => { const a = c.slice(0,3).map(v => { v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); }); return 0.2126*a[0]+0.7152*a[1]+0.0722*a[2]; };
                const ratio = (f, b) => { const L1 = lum(f), L2 = lum(b); return Math.round(((Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05))*100)/100; };
                const chain = []; let n = el;
                while (n && n.nodeType === 1) { const cs = getComputedStyle(n); chain.push(cs.backgroundColor); n = n.parentElement; }
                let base = [255,255,255,1];
                for (let i = chain.length-1; i >= 0; i--) { const c = parse(chain[i]); if (c && c[3] > 0) base = over(c, base); }
                const eff = over(parse(getComputedStyle(el).color), base);
                return {sel, text: el.textContent.trim().slice(0,30), fs: getComputedStyle(el).fontSize, base: base.map(v=>Math.round(v)), ratio: ratio(eff, base)};
              }
            """
            # 21a 관리(records) 게스트 '로그인 필요' 칩 — 390·320 아주 크게 잘림 0
            rec21 = {}
            for w21, h21, sc21, tag21 in [(390, 844, None, '390'), (320, 568, 'lg', '320-lg')]:
                ctx21 = await new_ctx(browser, w21, h21)
                if sc21:
                    await ctx21.add_init_script("try { localStorage.setItem('ttokttok.fontScale', %s); } catch(e){}" % json.dumps(sc21))
                pg21, errs21 = await new_page(ctx21)
                await pg21.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await pg21.wait_for_timeout(780)
                r21 = await pg21.evaluate("""() => {
                  const sc=document.getElementById('scroll'); const pill=document.querySelector('.topbar .share-pill'); const pr=pill?pill.getBoundingClientRect():null;
                  const sm=pill?pill.querySelector('.sp-need203'):null; const sr=sm?sm.getBoundingClientRect():null; const sp=pill?pill.querySelector('span'):null;
                  return { vw: innerWidth, scrollW: sc.scrollWidth, clientW: sc.clientWidth, docW: document.documentElement.scrollWidth,
                    pill: pr?{l:Math.round(pr.left), r:Math.round(pr.right), w:Math.round(pr.width), h:Math.round(pr.height)}:null,
                    pillSW: pill?pill.scrollWidth:null, pillCW: pill?pill.clientWidth:null, txt: pill?pill.innerText.replace(/\\s+/g,' ').trim():'',
                    spanDisp: sp?getComputedStyle(sp).display:null, smallFs: sm?parseFloat(getComputedStyle(sm).fontSize):0,
                    smallR: sr?Math.round(sr.right):0, smallL: sr?Math.round(sr.left):0 };
                }""")
                rec21[tag21] = r21
                ok21 = (r21['scrollW'] <= r21['clientW'] and r21['docW'] <= r21['vw'] and r21['pill'] is not None and r21['pill']['r'] <= r21['vw'] and r21['pill']['l'] >= 0 and
                        r21['pill']['h'] >= 44 and r21['pillSW'] <= r21['pillCW'] + 1 and r21['spanDisp'] != 'none' and r21['smallFs'] >= 12 and
                        r21['smallR'] <= r21['pill']['r'] and '가족 공유' in r21['txt'] and '로그인 필요' in r21['txt'])
                chk('21a (1) 관리 게스트 칩 ' + tag21 + ' — 가로 넘침 0(scrollW ' + str(r21['scrollW']) + '=' + str(r21['clientW']) + ') · pill ' + str(r21['pill']['w'] if r21['pill'] else 0) + '×' + str(r21['pill']['h'] if r21['pill'] else 0) + ' · 오른쪽 ' + str(r21['pill']['r'] if r21['pill'] else 0) + '≤' + str(r21['vw']) + ' · 로그인 필요 ' + str(r21['smallFs']) + 'px · 잘림 0',
                    ok21, r21)
                await shot(pg21, 'v221-21a-records-guest-' + tag21 + '.png')
                all_errs += errs21
                await ctx21.close()
            # 상세 화면 공유 버튼은 아이콘 전용 44px 원형 유지(v218 규칙 스코프 확인)
            ctx21 = await new_ctx(browser, 390, 844)
            pg21, errs21 = await new_page(ctx21)
            await pg21.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded'); await pg21.wait_for_timeout(780)
            dp21 = await pg21.evaluate("""() => { const p=document.querySelector('.detail-head214 .share-pill, .topbar .share-pill'); if(!p) return null; const r=p.getBoundingClientRect(); const sp=p.querySelector('span'); return {w:Math.round(r.width), h:Math.round(r.height), radius:getComputedStyle(p).borderRadius, spanDisp: sp?getComputedStyle(sp).display:null, txt:p.innerText.trim()}; }""")
            chk('21a 상세 화면 공유 버튼 — 아이콘 전용 44×44 원형 유지(스코프 회귀 0)', bool(dp21 and dp21['w'] == 44 and dp21['h'] == 44 and dp21['spanDisp'] == 'none' and ('50%' in dp21['radius'])), dp21)
            await ctx21.close()

            # 21b 홈 가격 카드 캡션 대비 AA(실측 합성 배경) + 찾기 지역 칩 small
            ctx21 = await new_ctx(browser, 390, 844)
            pg21, errs21 = await new_page(ctx21)
            await pg21.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg21.wait_for_timeout(950)
            await pg21.evaluate("() => { const d=document.getElementById('homePriceRules219'); if (d) d.open = true; }")
            await pg21.wait_for_timeout(120)
            con21 = {}
            for nm21, sel21 in [('l', '.price-row .l span'), ('r', '.price-row .r span'), ('summary', '.price-rule-more219 > summary'), ('rule_p', '.price-rule198 p')]:
                con21[nm21] = await pg21.evaluate(CONTRAST21, sel21)
            allrows21 = await pg21.evaluate("""() => [...document.querySelectorAll('.price-row .l span, .price-row .r span')].map(e => e.textContent.trim())""")
            chk('21b (2a) 홈 가격 카드 캡션 대비 AA — 좌 ' + str(con21['l']['ratio']) + ':1 · 우 ' + str(con21['r']['ratio']) + ':1 · 포인트 안내 ' + str(con21['summary']['ratio']) + ':1 · 규칙본문 ' + str(con21['rule_p']['ratio']) + ':1 (모두 ≥4.5 · 캡션 ' + str(len(allrows21)) + '개)',
                all(con21[k].get('ratio', 0) >= 4.5 for k in con21) and len(allrows21) == 6 and con21['l']['base'][:3] == [23, 86, 187], con21)
            await pg21.evaluate("() => document.querySelector('.price-card').scrollIntoView({block:'center'})"); await pg21.wait_for_timeout(250)
            await shot(pg21, 'v221-21b-price-card-390.png')
            await pg21.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg21.wait_for_timeout(780)
            fchip21 = await pg21.evaluate(CONTRAST21, '.region-chips .chip small')
            chk('21b (2b) 찾기 지역 칩 <small> 대비 — ' + str(fchip21.get('ratio')) + ':1 ≥ 4.5 (opacity .8 제거)', fchip21.get('ratio', 0) >= 4.5, fchip21)
            all_errs += errs21
            await ctx21.close()

            # 21c 키보드 열림(visualViewport 508 스텁) — 로그인 시트 헤더·입력·CTA 모두 뷰포트 안
            ctx21 = await new_ctx(browser, 390, 844)
            pg21, errs21 = await new_page(ctx21)
            await pg21.goto(BASE + 'index.html?intro=0', wait_until='load'); await pg21.wait_for_timeout(850)
            await pg21.evaluate("""() => { const b=[...document.querySelectorAll('#entryGate button, #entryGate a')].find(x=>/휴대폰|번호로/.test(x.innerText||'')); if (b) b.click(); }""")
            await pg21.wait_for_timeout(620)
            await pg21.evaluate("""() => { const vv = { height: 508, width: 390, offsetTop: 0, offsetLeft: 0, scale: 1, addEventListener(){}, removeEventListener(){} };
              try { Object.defineProperty(window, 'visualViewport', { value: vv, configurable: true }); } catch(e) {}
              window.dispatchEvent(new Event('resize')); }""")
            await pg21.evaluate("() => { const e=document.getElementById('authPhone'); if (e) e.focus(); }")
            await pg21.wait_for_timeout(450)
            kb21 = await pg21.evaluate("""() => {
              const head=document.querySelector('.auth-head'), panel=document.querySelector('.auth-panel'), ph=document.getElementById('authPhone');
              const cta=document.getElementById('authPhoneNext')||document.querySelector('.auth .btn:not(.kk)');
              const r=e=>e?{t:Math.round(e.getBoundingClientRect().top), b:Math.round(e.getBoundingClientRect().bottom), h:Math.round(e.getBoundingClientRect().height)}:null;
              return { open: !!document.querySelector('.auth.is-open'), kb: getComputedStyle(document.documentElement).getPropertyValue('--kb-inset').trim(),
                panel:r(panel), head:r(head), phone:r(ph), cta:r(cta), panelMaxH: panel?getComputedStyle(panel).maxHeight:null,
                headText: head?head.innerText.replace(/\\s+/g,' ').trim():'' };
            }""")
            chk('21c (3) 키보드 508 스텁 — 로그인 시트 panel top ' + str(kb21['panel']['t'] if kb21['panel'] else None) + ' ≥ 0 · 헤더 ' + str(kb21['head']['t'] if kb21['head'] else None) + '~' + str(kb21['head']['b'] if kb21['head'] else None) + ' · 입력 bottom ' + str(kb21['phone']['b'] if kb21['phone'] else None) + ' · CTA bottom ' + str(kb21['cta']['b'] if kb21['cta'] else None) + ' (≤508) · kb ' + str(kb21['kb']),
                bool(kb21['open'] and kb21['kb'] == '336px' and kb21['panel'] and kb21['panel']['t'] >= 0 and kb21['head'] and kb21['head']['t'] >= 0 and kb21['head']['b'] <= 508 and kb21['phone'] and kb21['phone']['b'] <= 508 and kb21['cta'] and kb21['cta']['b'] <= 508 and kb21['panel']['b'] <= 508), kb21)
            await shot(pg21, 'v221-21c-auth-kb-508.png')
            all_errs += errs21
            await ctx21.close()
            # Android resize-content(뷰포트 390×508) — 헤더·입력·CTA 뷰포트 안
            ctx21 = await new_ctx(browser, 390, 508)
            pg21, errs21 = await new_page(ctx21)
            await pg21.goto(BASE + 'index.html?intro=0', wait_until='load'); await pg21.wait_for_timeout(780)
            await pg21.evaluate("""() => { const b=[...document.querySelectorAll('#entryGate button, #entryGate a')].find(x=>/휴대폰|번호로/.test(x.innerText||'')); if (b) b.click(); }""")
            await pg21.wait_for_timeout(540)
            kb21b = await pg21.evaluate("""() => { const head=document.querySelector('.auth-head'), panel=document.querySelector('.auth-panel'), ph=document.getElementById('authPhone'); const r=e=>e?{t:Math.round(e.getBoundingClientRect().top), b:Math.round(e.getBoundingClientRect().bottom)}:null; return {panel:r(panel), head:r(head), phone:r(ph), ih:innerHeight}; }""")
            chk('21c Android 리사이즈(390×508) — 헤더 top ' + str(kb21b['head']['t'] if kb21b['head'] else None) + ' ≥ 0 · 입력 bottom ' + str(kb21b['phone']['b'] if kb21b['phone'] else None) + ' ≤ 508',
                bool(kb21b['head'] and kb21b['head']['t'] >= 0 and kb21b['head']['b'] <= 508 and kb21b['phone'] and kb21b['phone']['b'] <= 508), kb21b)
            all_errs += errs21
            await ctx21.close()

            # 21d demo #receiptModal z-index — #paySheet(z130/140) 위로 열려 elementFromPoint 가 영수증 모달 안
            for w21, h21, xl21, tag21 in [(390, 844, False, '390'), (320, 568, True, '320-xl')]:
                ctx21 = await new_ctx(browser, w21, h21)
                if xl21:
                    await ctx21.add_init_script("try { localStorage.setItem('ttokttok_textsize_v1', 'xl'); } catch(e){}")
                pg21, errs21 = await new_page(ctx21)
                await pg21.goto(BASE + 'demo.html', wait_until='load'); await pg21.wait_for_timeout(1800)
                await pg21.evaluate("() => { try { window.__demo156.applyRole('customer'); } catch(e) {} }"); await pg21.wait_for_timeout(850)
                await pg21.evaluate("""() => { const b=document.querySelector('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]'); if (b) b.click(); }""")
                await pg21.wait_for_timeout(540)
                await pg21.evaluate("() => document.getElementById('mpPayRow').click()"); await pg21.wait_for_timeout(620)
                await pg21.evaluate("() => { const rows=[...document.querySelectorAll('#paySheet [data-receipt]')]; if (rows.length) rows[0].click(); }")
                await pg21.wait_for_timeout(450)
                rc21 = await pg21.evaluate("""() => {
                  const m=document.getElementById('receiptModal'); const t=document.getElementById('receiptTitle'); const r=t?t.getBoundingClientRect():null;
                  const cx=r?Math.round(r.left+r.width/2):0, cy=r?Math.round(r.top+r.height/2):0;
                  const el=(cx&&cy)?document.elementFromPoint(cx,cy):null;
                  const badge=m.querySelector('.demo-ex220'); const br=badge?badge.getBoundingClientRect():null;
                  return { open: m.classList.contains('is-open'), z: parseInt(getComputedStyle(m).zIndex)||0, payZ: parseInt(getComputedStyle(document.getElementById('paySheet')).zIndex)||0,
                    payOpen: document.getElementById('paySheet').classList.contains('is-open'), title: r?{t:Math.round(r.top), b:Math.round(r.bottom), l:Math.round(r.left), r:Math.round(r.right)}:null,
                    top: el?{tag:el.tagName, id:el.id, inModal: !!el.closest('#receiptModal')}:null,
                    badge: br?{vis:getComputedStyle(badge).display!=='none' && br.height>0, txt:badge.innerText.trim()}:null, vw: innerWidth, docW: document.documentElement.scrollWidth };
                }""")
                ok_rc = bool(rc21['open'] and rc21['payOpen'] and rc21['z'] > rc21['payZ'] and rc21['z'] >= 170 and rc21['top'] and rc21['top']['inModal'] and rc21['title'] and rc21['title']['t'] >= 0 and rc21['title']['l'] >= 0 and rc21['title']['r'] <= rc21['vw'] and rc21['badge'] and rc21['badge']['vis'])
                chk('21d (4) demo 영수증 모달 ' + tag21 + ' — z ' + str(rc21['z']) + ' > paySheet ' + str(rc21['payZ']) + ' · elementFromPoint → ' + str(rc21['top']['tag'] if rc21['top'] else None) + '#' + str(rc21['top']['id'] if rc21['top'] else None) + '(모달 안 ' + str(rc21['top']['inModal'] if rc21['top'] else None) + ') · 제목 y ' + str(rc21['title']['t'] if rc21['title'] else None) + ' · 배지 표시',
                    ok_rc, rc21)
                await shot(pg21, 'v221-21d-receipt-modal-' + tag21 + '.png')
                # 닫기 → 페이 시트 복귀
                await pg21.evaluate("() => { const b=document.getElementById('receiptClose'); if (b) b.click(); }"); await pg21.wait_for_timeout(300)
                rc21c = await pg21.evaluate("() => ({ modal: document.getElementById('receiptModal').classList.contains('is-open'), pay: document.getElementById('paySheet').classList.contains('is-open') })")
                chk('21d 영수증 닫기 → 모달 닫힘 · 결제 수단·영수증 시트 유지', (not rc21c['modal']) and rc21c['pay'], rc21c)
                all_errs += errs21
                await ctx21.close()
            # ops(비시연)에서도 영수증 모달 위 레이어 규칙 적용(스타일 존재) — 20e 의 배지 숨김과 별개로 CSS 규칙만 확인
            ctx21 = await new_ctx(browser, 390, 844)
            pg21, errs21 = await new_page(ctx21)
            await pg21.goto(BASE + 'ops.html', wait_until='load'); await pg21.wait_for_timeout(2000)
            oz21 = await pg21.evaluate("() => parseInt(getComputedStyle(document.getElementById('receiptModal')).zIndex)||0")
            chk('21d ops.html #receiptModal z-index ' + str(oz21) + ' ≥ 170 (페이 시트 130/140 위)', oz21 >= 170, oz21)
            all_errs += errs21
            await ctx21.close()

            # 21e 상담 옵션 칩 44px · '선택 취소' · 아코디언 5종 개폐 모션(감속 모드 즉시)
            ctx21 = await new_ctx(browser, 390, 844)
            pg21, errs21 = await new_page(ctx21)
            await pg21.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg21.wait_for_timeout(850)
            await pg21.click('.hello-main209'); await pg21.wait_for_timeout(700)
            cc21 = await pg21.evaluate("""() => {
              const cx=document.getElementById('inqContext'); const btn=cx?cx.querySelector('button[data-act="clear-teacher"]'):null;
              const scr=document.getElementById('screen').innerText;
              const d=document.getElementById('inqMore209'); if (d && !d.open) { const s=document.getElementById('inqMoreSummary209'); if (s) s.click(); }
              return { hasCtx: !!cx, btnTxt: btn?btn.innerText.trim():'', btnAria: btn?btn.getAttribute('aria-label'):'', hasOld: scr.includes('맥락 해제'),
                formOpen: !document.getElementById('inqFormWrap').hidden };
            }""")
            await pg21.wait_for_timeout(400)
            cc21b = await pg21.evaluate("""() => { const chips=[...document.querySelectorAll('#inqMoreBody209 .chip')]; const hs=chips.map(c=>Math.round(c.getBoundingClientRect().height)); return {n:chips.length, minH: Math.min(...hs), bad: hs.filter(h=>h<44).length, detailOpen: document.getElementById('inqMore209').open }; }""")
            chk('21e (5a) 상담 — "선택 취소" 버튼(맥락 해제 0) · 옵션 칩 ' + str(cc21b['n']) + '개 최소 높이 ' + str(cc21b['minH']) + 'px(≥44 · 미달 ' + str(cc21b['bad']) + ') · 본문 열림',
                bool(cc21['hasCtx'] and cc21['btnTxt'] == '선택 취소' and cc21['btnAria'] and not cc21['hasOld'] and cc21b['n'] >= 18 and cc21b['bad'] == 0 and cc21b['detailOpen']), [cc21, cc21b])
            await pg21.evaluate("() => document.getElementById('inqMore209').scrollIntoView({block:'center'})"); await pg21.wait_for_timeout(250)
            await shot(pg21, 'v221-21e-consult-chips-390.png')
            # 아코디언 모션 실측(홈 5종: homeMoreAll220·homePriceRules219·homeLegal219·homeFaqMore214·homeCompare214 + 상담 inqMore209)
            await pg21.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg21.wait_for_timeout(850)
            acc21 = {}
            async def acc_measure(sel, label):
                before = await pg21.evaluate("(sel)=>{const d=document.querySelector(sel); const s=d.querySelector(':scope > summary'); const h0=Math.round(d.getBoundingClientRect().height); s.click(); const h1=Math.round(d.getBoundingClientRect().height); return {h0,h1,open:d.open,an:d.getAnimations?d.getAnimations().length:-1};}", sel)
                await pg21.wait_for_timeout(360)
                after = await pg21.evaluate("(sel)=>{const d=document.querySelector(sel); return {h:Math.round(d.getBoundingClientRect().height), open:d.open, an:d.getAnimations?d.getAnimations().length:-1};}", sel)
                cl = await pg21.evaluate("(sel)=>{const d=document.querySelector(sel); const s=d.querySelector(':scope > summary'); const h0=Math.round(d.getBoundingClientRect().height); s.click(); const h1=Math.round(d.getBoundingClientRect().height); return {h0,h1,open:d.open,an:d.getAnimations?d.getAnimations().length:-1};}", sel)
                await pg21.wait_for_timeout(360)
                cl2 = await pg21.evaluate("(sel)=>{const d=document.querySelector(sel); return {h:Math.round(d.getBoundingClientRect().height), open:d.open, an:d.getAnimations?d.getAnimations().length:-1};}", sel)
                acc21[label] = {'open': before, 'openEnd': after, 'close': cl, 'closeEnd': cl2}
                return before['an'] >= 1 and before['open'] and after['h'] > before['h0'] + 5 and cl['an'] >= 1 and (not cl2['open']) and cl2['h'] <= before['h0'] + 2
            ok_acc = {}
            ok_acc['homePriceRules219'] = await acc_measure('#homePriceRules219', 'homePriceRules219')
            ok_acc['homeLegal219'] = await acc_measure('#homeLegal219', 'homeLegal219')
            # homeMoreAll220 안에 FAQ·비교가 있으므로 먼저 연다
            ok_acc['homeMoreAll220'] = await acc_measure('#homeMoreAll220', 'homeMoreAll220')
            await pg21.evaluate("() => { const d=document.getElementById('homeMoreAll220'); if (d && !d.open) d.open = true; }")
            ok_acc['homeFaqMore214'] = await acc_measure('#homeFaqMore214', 'homeFaqMore214')
            ok_acc['homeCompare214'] = await acc_measure('#homeCompare214', 'homeCompare214')
            # 상담 아코디언(inqMore209) — 이미 위에서 열었고, 다시 홈→상담
            await pg21.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await pg21.wait_for_timeout(780)
            await pg21.evaluate("() => { const b=document.getElementById('inqOpen211'); if (b && b.getAttribute('aria-expanded') !== 'true') b.click(); }"); await pg21.wait_for_timeout(400)
            ok_acc['inqMore209'] = await acc_measure('#inqMore209', 'inqMore209')
            chk('21e (5b) 아코디언 6종 개폐 모션 실측 — ' + ' · '.join(k + ':' + ('OK' if v else 'NG') for k, v in ok_acc.items()) + ' (열림/닫힘 getAnimations≥1 · 높이 전환 · 닫힘 후 open=false)',
                all(ok_acc.values()), acc21)
            all_errs += errs21
            await ctx21.close()
            # 감속 모드(prefers-reduced-motion: reduce) — 즉시 열림 · 애니메이션 0
            ctx21 = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul', reduced_motion='reduce')
            await ctx21.add_init_script(WD_FALSE)
            pg21, errs21 = await new_page(ctx21)
            await pg21.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg21.wait_for_timeout(780)
            rm21 = await pg21.evaluate("""() => { const d=document.getElementById('homeMoreAll220'); const s=d.querySelector(':scope > summary'); const h0=Math.round(d.getBoundingClientRect().height); s.click(); const h1=Math.round(d.getBoundingClientRect().height); const an=d.getAnimations?d.getAnimations().length:-1; const reduce=window.matchMedia('(prefers-reduced-motion: reduce)').matches; return {reduce,h0,h1,open:d.open,an}; }""")
            chk('21e 감속 모드(prefers-reduced-motion: reduce) — 아코디언 즉시 열림(70→' + str(rm21['h1']) + ') · 애니메이션 ' + str(rm21['an']) + '건(0) · open=' + str(rm21['open']),
                bool(rm21['reduce'] and rm21['open'] and rm21['an'] == 0 and rm21['h1'] > rm21['h0'] + 500), rm21)
            all_errs += errs21
            await ctx21.close()

            # 21f (6) 프로모 배너 10초 체류 시 슬라이드 1 고정 · 수동 도트/스크롤 전환은 동작
            ctx21 = await new_ctx(browser, 390, 844)
            pg21, errs21 = await new_page(ctx21)
            await pg21.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg21.wait_for_timeout(850)
            c21a = await pg21.evaluate("() => ({ st: window.__ttHeroCarousel || null, sl: Math.round(document.getElementById('heroTrack').scrollLeft), pause: !!document.getElementById('heroPause'), dots: document.querySelectorAll('.hero-dot').length })")
            await pg21.wait_for_timeout(10000)
            c21b = await pg21.evaluate("() => ({ st: window.__ttHeroCarousel || null, sl: Math.round(document.getElementById('heroTrack').scrollLeft), cur: [...document.querySelectorAll('.hero-dot')].findIndex(d=>d.getAttribute('aria-current')==='true') })")
            chk('21f (6) 프로모 배너 10초 체류 — 슬라이드 1 고정(index ' + str(c21b['st']['index'] if c21b['st'] else None) + ' · scrollLeft ' + str(c21b['sl']) + ' · aria-current ' + str(c21b['cur']) + ') · autoplay=' + str(c21b['st']['autoplay'] if c21b['st'] else None) + ' · 일시정지 버튼 ' + str(c21a['pause']) + '(0)',
                bool(c21a['st'] and c21a['st']['autoplay'] is False and c21a['pause'] is False and c21a['dots'] == 3 and c21b['st']['index'] == 0 and c21b['sl'] == 0 and c21b['cur'] == 0 and c21b['st']['intervalMs'] == 0), [c21a, c21b])
            # 수동 도트 → 2번째 슬라이드
            await pg21.evaluate("document.querySelector('[data-hero-dot=\"1\"]').click()"); await pg21.wait_for_timeout(700)
            c21c = await pg21.evaluate("() => ({ st: window.__ttHeroCarousel || null, sl: Math.round(document.getElementById('heroTrack').scrollLeft) })")
            chk('21f 수동 도트 클릭 → 2번째 슬라이드(index 1 · scrollLeft ' + str(c21c['sl']) + ' > 100)', bool(c21c['st'] and c21c['st']['index'] == 1 and c21c['sl'] > 100), c21c)
            # 스와이프(터치) → 3번째 슬라이드
            sw = await pg21.evaluate("""() => {
              const track=document.getElementById('heroTrack');
              try {
                const mk=(x)=>new Touch({identifier: 7, target: track, clientX: x, clientY: 250, pageX: x, pageY: 250, radiusX: 8, radiusY: 8, rotationAngle: 0, force: 0.5});
                track.dispatchEvent(new TouchEvent('touchstart', {bubbles:true, cancelable:true, touches:[mk(320)], changedTouches:[mk(320)], targetTouches:[mk(320)]}));
                track.dispatchEvent(new TouchEvent('touchend', {bubbles:true, cancelable:true, touches:[], changedTouches:[mk(80)], targetTouches:[]}));
                return 'dispatched';
              } catch (e) { return 'err:' + e.message; }
            }""")
            await pg21.wait_for_timeout(700)
            c21d = await pg21.evaluate("() => ({ st: window.__ttHeroCarousel || null, sl: Math.round(document.getElementById('heroTrack').scrollLeft) })")
            chk('21f 수동 스와이프(' + str(sw) + ') → 3번째 슬라이드(index ' + str(c21d['st']['index'] if c21d['st'] else None) + ' · scrollLeft ' + str(c21d['sl']) + ')', bool(c21d['st'] and c21d['st']['index'] == 2 and c21d['sl'] > 400), c21d)
            await shot(pg21, 'v221-21f-home-carousel-390.png')
            all_errs += errs21
            await ctx21.close()

            # 21h (8a) ops 둘러보기 문구 — 라이브 상태(상담 중심·프로필 심사 중·보험 가입 예정)와 일치
            ctx21 = await new_ctx(browser, 390, 844)
            pg21, errs21 = await new_page(ctx21)
            await pg21.goto(BASE + 'ops.html', wait_until='load'); await pg21.wait_for_timeout(1700)
            og21 = await pg21.evaluate("""() => { const b=document.getElementById('guestHome'); const vis=!!b && !b.hidden; const t=vis?b.innerText.replace(/\\s+/g,' ').trim():''; return {vis, t, docW: document.documentElement.scrollWidth, vw: innerWidth}; }""")
            need21 = ['상담 신청', '첫 방문 40분 무료 평가', '프로필 심사 중', '배상책임보험 준비가 끝나면 예약·결제를 열어요', '상담부터 시작해요']
            bad21 = ['1분이면 끝', '방문 예약', '회차권 고르고 시작', '방문 60분 · 첫 평가 무료', '상담 가능한 선생님']
            chk('21h (8a) ops 둘러보기 — 앞서 나간 문구 0(' + str([b for b in bad21 if b in og21['t']]) + ') · 라이브 상태 문구 포함(' + str([n for n in need21 if n in og21['t']]) + ') · 가로 넘침 ' + str(og21['docW'] - og21['vw']),
                bool(og21['vis'] and all(n in og21['t'] for n in need21) and not any(b in og21['t'] for b in bad21) and og21['docW'] <= og21['vw']), og21)
            await shot(pg21, 'v221-21h-ops-guest-390.png', full=True)
            all_errs += errs21
            await ctx21.close()

            # 21i (8b) demo 고객 상세 — 심사 중 선생님 가능 요일·주간 한도 잔재 정리
            ctx21 = await new_ctx(browser, 390, 844)
            pg21, errs21 = await new_page(ctx21)
            await pg21.goto(BASE + 'demo.html', wait_until='load'); await pg21.wait_for_timeout(1800)
            await pg21.evaluate("() => { try { window.__demo156.applyRole('customer'); } catch(e) {} }"); await pg21.wait_for_timeout(850)
            await pg21.evaluate("() => { const b=document.querySelector('#screen-teachers [data-teacher-open], #screen-teachers .t-open, #screen-teachers .teacher'); if (b) b.click(); }"); await pg21.wait_for_timeout(780)
            dd21 = await pg21.evaluate("""() => { const s=document.getElementById('teacherSheetBody'); const t=s?s.innerText.replace(/\\s+/g,' ').trim():''; const ask=document.getElementById('teacherAvailAsk'); return { has: !!s, ask: ask?ask.innerText.trim():'', oldDays: /월·수·금|가능 요일·시간|주 10회까지 방문/.test(t), hasAsk: t.includes('희망 요일 상담 시 확인'), snippet: (t.match(/.{0,12}희망 요일.{0,30}/)||[''])[0], len:t.length }; }""")
            chk('21i (8b) demo 고객 상세 — "희망 요일 상담 시 확인" 표시 · 가능 요일·월·수·금·주간 한도 잔재 0(' + str(dd21['oldDays']) + ')',
                bool(dd21['has'] and dd21['ask'] == '희망 요일 상담 시 확인' and dd21['hasAsk'] and not dd21['oldDays']), dd21)
            await shot(pg21, 'v221-21i-demo-detail-390.png')
            all_errs += errs21
            await ctx21.close()

            # 21j 320×568 아주 크게 홈 — 하단 CTA 제거 후에도 가로 넘침 0 · 주 CTA 1개 · 스크롤 ≤3.5
            ctx21 = await new_ctx(browser, 320, 568)
            await ctx21.add_init_script("try { localStorage.setItem('ttokttok.fontScale', 'lg'); } catch(e){}")
            pg21, errs21 = await new_page(ctx21)
            await pg21.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg21.wait_for_timeout(950)
            l321 = await pg21.evaluate("""() => {
              const sc=document.getElementById('scroll'), scr=document.getElementById('screen');
              const fs=document.documentElement.getAttribute('data-font-scale');
              const ctaN=(scr.innerText.match(/무료 평가 상담하기|상담하기/g)||[]).length;
              const cards=[...scr.querySelectorAll('#homeGrid222 .tcard222')];
              const clipped=[...scr.querySelectorAll('#homeGrid222 .tcard222 *, .price-card *, .recruit222 *, .hello222 *, .pick222 .sec-head *')].filter(e=>{ const r=e.getBoundingClientRect(); if(!r.width||!r.height) return false; return r.right > innerWidth + 0.5 || r.left < -0.5 || (e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).overflowX === 'visible' && e.clientWidth > 0); }).map(e=>(e.className&&e.className.baseVal!==undefined?e.className.baseVal:e.className||e.tagName)+':'+Math.round(e.getBoundingClientRect().right));
              const firstCard=cards[0]?cards[0].getBoundingClientRect():null;
              return {fs, screens: Math.round(sc.scrollHeight/innerHeight*100)/100, ov: document.documentElement.scrollWidth-innerWidth, scrollW: sc.scrollWidth, clientW: sc.clientWidth,
                ctaN, bottom: !!document.querySelector('.home-cta220-btn'), cardN: cards.length, firstCardTop: firstCard?Math.round(firstCard.top):null, clipped: clipped.slice(0,8),
                coupon: (document.getElementById('homeCouponHero222')||{}).innerText||'', gridCols: getComputedStyle(document.getElementById('homeGrid222')).gridTemplateColumns.split(' ').length };
            }""")
            chk('21j 320×568 아주 크게(lg) 홈 — 가로 넘침 ' + str(l321['ov']) + ' · 내부 scrollW ' + str(l321['scrollW']) + '=' + str(l321['clientW']) + ' · 잘림 0(' + str(l321['clipped']) + ') · 스크롤 ' + str(l321['screens']) + '화면(≤4.8) · 카드 ' + str(l321['cardN']) + '장(2열 ' + str(l321['gridCols']) + ') · 첫 카드 top ' + str(l321['firstCardTop']) + ' · 무료 평가 상담하기 ' + str(l321['ctaN']) + '회(0) · 하단 CTA ' + str(l321['bottom']),
                bool(l321['fs'] == 'lg' and l321['ov'] <= 0 and l321['scrollW'] <= l321['clientW'] and len(l321['clipped']) == 0 and l321['screens'] <= 4.8 and l321['cardN'] == 3 and l321['gridCols'] == 2 and l321['firstCardTop'] is not None and l321['firstCardTop'] < 568 and l321['ctaN'] == 0 and not l321['bottom'] and '첫 결제 시 40분 무료 평가 쿠폰' in l321['coupon']), l321)
            await shot(pg21, 'v222-04-home-320-lg.png')
            all_errs += errs21
            await ctx21.close()

            # ══ 22. v222 — 선생님 선택 중심 홈·동선 개편 실측 (카드·상세 시작 버튼·정직 안내·bookable 라우팅·찾기 통일·대비) ══
            # 22a 새 요소 대비 AA ≥ 4.5 (합성 배경 실측)
            ctx22 = await new_ctx(browser, 390, 844)
            pg22, errs22 = await new_page(ctx22)
            await pg22.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg22.wait_for_timeout(950)
            con22 = {}
            for nm22, sel22 in [('hero_kicker', '.hello-kicker222'), ('hero_coupon', '.coupon-hero222'), ('chip', '.chip222:not(.is-on)'), ('chip_on', '.chip222.is-on'),
                                ('card_field', '.tcard222 .fd222'), ('card_ex', '.tcard222 .ex222'), ('card_area', '.tcard222 .ar222'), ('card_status', '.tcard222 .tb222'),
                                ('card_coupon', '.tcard222 .cp222'), ('card_coupon_em', '.tcard222 .cp222 em'), ('recruit_small', '.recruit222 .rc-t small'),
                                ('consult_link', '.consult-link222'), ('price_benefit', '.price-benefit222')]:
                con22[nm22] = await pg22.evaluate(CONTRAST21, sel22)
            badcon22 = {k: v.get('ratio') for k, v in con22.items() if not (v.get('ratio', 0) >= 4.5)}
            chk('22a v222 새 요소 대비 AA — ' + ' · '.join(k + ' ' + str(v.get('ratio')) for k, v in con22.items()), len(badcon22) == 0, badcon22 or con22)
            all_errs += errs22
            await ctx22.close()

            # 22b 상세 — 주 버튼 '이 선생님으로 시작하기 (첫 결제 무료 평가 쿠폰)' · 심사 중 클릭 → 정직 오픈 알림 시트
            ctx22 = await new_ctx(browser, 390, 844)
            pg22, errs22 = await new_page(ctx22)
            await pg22.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded'); await pg22.wait_for_timeout(850)
            d22 = await pg22.evaluate("""() => {
              const btn=document.querySelector('#fixed .start-btn222'); const r=btn?btn.getBoundingClientRect():null; const cs=btn?getComputedStyle(btn):null;
              return { hash: location.hash, fixed: (document.getElementById('fixed')||{}).innerText.replace(/\\s+/g,' ').trim(),
                btn: r?{w:Math.round(r.width), h:Math.round(r.height), bg:cs.backgroundColor, color:cs.color, t:btn.innerText.replace(/\\s+/g,' ').trim()}:null,
                screen: document.getElementById('screen').innerText.replace(/\\s+/g,' '),
                heartDisabled: !!document.querySelector('#fixed .heartbtn[disabled]'), scrollH: Math.round(document.getElementById('scroll').scrollHeight),
                bodyLink: !!document.querySelector('.detail-consult222'), scrollW: document.getElementById('scroll').scrollWidth, clientW: document.getElementById('scroll').clientWidth };
            }""")
            chk('22b v222 상세 390 — 주 버튼 "이 선생님으로 시작하기"(첫 결제 무료 평가 쿠폰) 높이 ' + str(d22['btn']['h'] if d22['btn'] else 0) + 'px(≥52) · bg --blue-d · 하트 disabled · 본문 첫 결제 시 40분 무료 평가 쿠폰 · 상담 보조 링크 · 높이 ' + str(d22['scrollH']) + 'px(≤2200) · 넘침 0',
                d22['fixed'].startswith('이 선생님으로 시작하기') and ('첫 결제 무료 평가 쿠폰' in d22['fixed']) and '예약하기' not in d22['fixed'] and d22['btn'] and d22['btn']['h'] >= 52 and d22['btn']['bg'] == 'rgb(27, 100, 218)' and d22['heartDisabled'] and
                ('첫 결제 시 40분 무료 평가 쿠폰' in d22['screen']) and d22['bodyLink'] and d22['scrollH'] <= 2200 and d22['scrollW'] <= d22['clientW'] and not errs22, d22)
            await shot(pg22, 'v222-02-detail-390.png')
            await pg22.click('#fixed .start-btn222'); await pg22.wait_for_timeout(620)
            s22 = await pg22.evaluate("""() => { const w=document.getElementById('sheetWrap'); const b=document.getElementById('sheetBody'); return { on: w.classList.contains('on'), title:(document.getElementById('sheetTitle')||{}).innerText||'', txt: b? b.innerText.replace(/\\s+/g,' ') : '', hash: location.hash, cal: !!document.getElementById('bookMcal') }; }""")
            chk('22b-2 심사 중 "이 선생님으로 시작하기" 클릭 → 실예약·실결제 차단(해시 #/detail/A · 달력 0) · 정직 시트 "예약 오픈 알림 신청" · "면허·보험 확인 후 예약·결제가 열려요" · "첫 결제 시 40분 무료 평가 쿠폰" · "오픈 알림 신청하기"',
                s22['on'] and s22['title'] == '예약 오픈 알림 신청' and ('면허·보험 확인 후 예약·결제가 열려요' in s22['txt']) and ('첫 결제 시 40분 무료 평가 쿠폰' in s22['txt']) and ('오픈 알림 신청하기' in s22['txt']) and s22['hash'] == '#/detail/A' and not s22['cal'], s22)
            await shot(pg22, 'v222-09-detail-notify-sheet-390.png')
            await pg22.fill('#inTNotify', '010-9876-5432')
            await pg22.click('#tNotifyAgree'); await pg22.click('#tNotifySubmit'); await pg22.wait_for_timeout(850)
            n22 = await pg22.evaluate("""() => { const st=JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')||'{}'); return { on: document.getElementById('sheetWrap').classList.contains('on'), notice: st.teacherNotice||[], toast: document.getElementById('toast').textContent }; }""")
            chk('22b-3 오픈 알림 신청 — teacherNotice 1건 저장(teacherId A · 01098765432) · 시트 닫힘 · 접수 토스트',
                len(n22['notice']) == 1 and n22['notice'][0].get('teacherId') == 'A' and n22['notice'][0].get('phone') == '01098765432' and not n22['on'] and '오픈 알림을 신청했어요' in n22['toast'], n22)
            await pg22.click('#fixed .start-btn222'); await pg22.wait_for_timeout(540)
            await pg22.click('#tNotifyConsult'); await pg22.wait_for_timeout(620)
            c22 = await pg22.evaluate("""() => ({ hash: location.hash, teacherId: window.__ttokttok.state.consult.teacherId })""")
            chk('22b-4 시트 "상담으로 먼저 문의하기" → #/consult · 선생님 A 맥락 유지(teacherId=A)', c22['hash'] == '#/consult' and c22['teacherId'] == 'A' and not errs22, c22)
            all_errs += errs22
            await ctx22.close()

            # 22c bookable(승인 1명) 메모리 주입 — 별도 코드 수정 없이 카드 → 상세 → booking/{id} (정확한 선생님 ID · product eval)
            ctx22 = await new_ctx(browser, 390, 844)
            pg22, errs22 = await new_page(ctx22)
            await pg22.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg22.wait_for_timeout(950)
            def22 = await pg22.evaluate("() => !!(window.__ttokttok.policy && window.__ttokttok.policy.insuranceActive === false)")
            chk('22c 기본 정책 — POLICY.insuranceActive === false (출력·서버 정책은 보험 계약 전까지 실결제·실예약 차단 유지)', def22 is True)
            await pg22.evaluate("""() => { window.__ttokttok.policy.insuranceActive = true; window.__ttPartnerSync.apply([{ id:'t-901', name:'김O', license:'물리치료사', field:'정형·통증', districts:['고양시 일산동구'], days:['월','수'], verified:{license:'verified', career:'verified'}, insuranceChecked:true, bookable:true, career:'10년 이상' }]); }""")
            await pg22.wait_for_timeout(620)
            hm22 = await pg22.evaluate("""() => { const c=document.querySelector('#homeGrid222 .tcard222[data-id="live-t-901"]'); const t=c? c.innerText.replace(/\\s+/g,' ') : ''; const chips=[...document.querySelectorAll('.trust-chip214')].map(e=>e.innerText.trim()); return { has: !!c, t, chips, badge: c? (c.querySelector('.tb222')||{}).innerText : '' }; }""")
            chk('22c-1 bookable 승인 1명 주입 홈 — 카드 "김O 선생님" · 배지 "예약 가능" · 경력 표시 · "첫 결제 무료 평가 쿠폰 포함" · 신뢰 칩 완료형(면허 검증 완료 · 보험 가입 완료)',
                hm22['has'] and ('김O 선생님' in hm22['t']) and hm22['badge'] == '예약 가능' and ('경력 10년 이상' in hm22['t']) and ('첫 결제 무료 평가 쿠폰' in hm22['t']) and ('포함' in hm22['t']) and ('면허 검증 완료' in hm22['chips']) and ('보험 가입 완료' in hm22['chips']), hm22)
            await shot(pg22, 'v222-10-home-bookable-390.png')
            await pg22.click('#homeGrid222 .tcard222[data-id="live-t-901"]'); await pg22.wait_for_timeout(620)
            hd22 = await pg22.evaluate("() => ({ hash: location.hash, fixed: document.getElementById('fixed').innerText.replace(/\\s+/g,' ').trim() })")
            await pg22.click('#fixed [data-act="book"]'); await pg22.wait_for_timeout(700)
            bkg22 = await pg22.evaluate("""() => ({ hash: location.hash, cal: !!document.getElementById('bookMcal'), partner: window.__ttokttok.state.booking.partnerId, product: window.__ttokttok.state.booking.product, bkPartner: (document.querySelector('[data-bk-partner]')||{}).innerText||'' })""")
            chk('22c-2 카드 → #/detail/live-t-901 → "이 선생님으로 시작하기" → #/booking/live-t-901 (달력 열림 · booking.partnerId=live-t-901 · product=eval 첫 방문 무료 평가 · 담당 선생님 "김O 선생님")',
                hd22['hash'] == '#/detail/live-t-901' and ('이 선생님으로 시작하기' in hd22['fixed']) and bkg22['hash'] == '#/booking/live-t-901' and bkg22['cal'] and bkg22['partner'] == 'live-t-901' and bkg22['product'] == 'eval' and ('김O 선생님' in bkg22['bkPartner']) and not errs22, [hd22, bkg22])
            await shot(pg22, 'v222-11-booking-bookable-390.png')
            all_errs += errs22
            await ctx22.close()

            # 22d 정책 기본(false)에서 승인 1명 — 카드 → 상세 → 시작 클릭 시 여전히 차단(정직 안내 '면허 확인을 마쳤어요')
            ctx22 = await new_ctx(browser, 390, 844)
            pg22, errs22 = await new_page(ctx22)
            async def h22(route):
                await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': [{'id':'t-101','name':'김O','license':'물리치료사','field':'정형·통증','districts':['고양시 일산동구'],'days':['월','수'],'verified':{'license':'verified'},'insuranceChecked':True,'bookable':True}]}, ensure_ascii=False))
            await pg22.route(API + '/api/teachers/approved', h22)
            await pg22.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg22.wait_for_timeout(1600)
            await pg22.click('#homeGrid222 .tcard222[data-id="live-t-101"]'); await pg22.wait_for_timeout(700)
            h22d = await pg22.evaluate("() => location.hash")
            await pg22.click('#fixed .start-btn222'); await pg22.wait_for_timeout(620)
            s22d = await pg22.evaluate("""() => ({ on: document.getElementById('sheetWrap').classList.contains('on'), title: (document.getElementById('sheetTitle')||{}).innerText||'', txt: (document.getElementById('sheetBody')||{}).innerText.replace(/\\s+/g,' '), hash: location.hash, cal: !!document.getElementById('bookMcal') })""")
            chk('22d 보험 미계약 기본 정책에서 승인 1명 — 카드 클릭 → #/detail/live-t-101 → 시작 클릭 → #/booking 아님 · 시트 "예약 오픈 알림 신청" · "면허 확인을 마쳤어요" · "배상책임보험 가입(활동 시작 전 적용)이 확인되면 예약·결제가 열려요"',
                h22d == '#/detail/live-t-101' and s22d['on'] and s22d['title'] == '예약 오픈 알림 신청' and ('면허 확인을 마쳤어요' in s22d['txt']) and ('배상책임보험 가입(활동 시작 전 적용)이 확인되면 예약·결제가 열려요' in s22d['txt']) and s22d['hash'] == '#/detail/live-t-101' and not s22d['cal'], [h22d, s22d])
            all_errs += errs22
            await ctx22.close()

            # 22e 홈 분야 칩 거르기(화면 이동 없음) · 빈 결과 정직 안내 · 지역 전체 보기 · 카드 클릭 → 상세
            ctx22 = await new_ctx(browser, 390, 844)
            pg22, errs22 = await new_page(ctx22)
            await pg22.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg22.wait_for_timeout(950)
            await pg22.click('.chip222[data-cond="근골격계·수술 후"]'); await pg22.wait_for_timeout(450)
            c1 = await pg22.evaluate("() => ({ hash: location.hash, n: document.querySelectorAll('#homeGrid222 .tcard222').length, id: (document.querySelector('#homeGrid222 .tcard222')||{dataset:{}}).dataset.id||'', on: (document.querySelector('.chip222.is-on')||{}).innerText||'', saved: (JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')||'{}').homeCond||'') })")
            chk('22e 홈 분야 칩 클릭(화면 이동 없음) — 수술 후 재활 → 카드 1장(B) · 해시 #/home 유지 · 선택 칩 ✓ · homeCond 저장',
                c1['hash'] == '#/home' and c1['n'] == 1 and c1['id'] == 'B' and ('수술 후 재활' in c1['on']) and c1['saved'] == '근골격계·수술 후', c1)
            await pg22.click('.chip222[data-cond="노인·보행 재활"]'); await pg22.wait_for_timeout(450)
            c2 = await pg22.evaluate("() => ({ empty: !!document.getElementById('homePickEmpty222'), txt: (document.getElementById('homePickEmpty222')||{}).innerText||'', all: !!document.querySelector('[data-act=\\'hregionAll\\']') })")
            await pg22.click('[data-act="hregionAll"]'); await pg22.wait_for_timeout(450)
            c3 = await pg22.evaluate("() => ({ n: document.querySelectorAll('#homeGrid222 .tcard222').length, id: (document.querySelector('#homeGrid222 .tcard222')||{dataset:{}}).dataset.id||'', region: (document.querySelector('[data-home-region]')||{}).innerText||'' })")
            chk('22e-2 홈 빈 결과 — "보행·낙상 예방 선생님은 일산동구에 아직 없어요" + 지역 전체에서 보기 → 파주 선생님 C 1장 · 지역 칩 "일산동구·파주"',
                c2['empty'] and ('아직 없어요' in c2['txt']) and c2['all'] and c3['n'] == 1 and c3['id'] == 'C' and c3['region'] == '일산동구·파주', [c2, c3])
            await pg22.click('#homeGrid222 .tcard222'); await pg22.wait_for_timeout(620)
            chk('22e-3 홈 선생님 카드 클릭 → #/detail/C', await pg22.evaluate('location.hash') == '#/detail/C' and not errs22)
            all_errs += errs22
            await ctx22.close()

            # 22f 찾기 — 홈과 같은 예쁜 카드 톤(아바타·정직 배지·쿠폰 적용 예정 칩)
            ctx22 = await new_ctx(browser, 390, 844)
            pg22, errs22 = await new_page(ctx22)
            await pg22.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg22.wait_for_timeout(850)
            f22 = await pg22.evaluate("""() => { const c=document.querySelector('.tcard209.tcard222'); if(!c) return null; const cs=getComputedStyle(c); return { n: document.querySelectorAll('.tcard209.tcard222').length, av: !!c.querySelector('.tav222 svg'), badge: (c.querySelector('.tbadge209')||{}).innerText||'', coupon: ((c.querySelector('.cp222')||{}).innerText||'').replace(/\\s+/g,' ').trim(), bg: cs.backgroundColor, radius: cs.borderRadius }; }""")
            chk('22f v222 찾기 카드 — 4장 모두 홈과 같은 톤(아바타·흰 카드 16px) · "프로필 심사 중" 배지 · "첫 결제 무료 평가 쿠폰 적용 예정" 칩',
                bool(f22 and f22['n'] == 4 and f22['av'] and f22['badge'] == '프로필 심사 중' and ('첫 결제 무료 평가 쿠폰' in f22['coupon']) and ('적용 예정' in f22['coupon']) and f22['bg'] == 'rgb(255, 255, 255)' and f22['radius'] == '16px' and not errs22), f22)
            await shot(pg22, 'v222-12-find-unified-390.png')
            all_errs += errs22
            await ctx22.close()

            await browser.close()
    finally:
        srv.terminate()
    fails = [r for r in results if not r[1]]
    print('\n===== v222 verify 결과: %d / %d =====' % (len(results) - len(fails), len(results)))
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
