#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""똑똑쌤 v224 검증 — 여백·호흡이 있는 레이어 감각 (대표님 레퍼런스 반영) Playwright(Chromium).

검증 축:
  0  산출물 HTTP 200 · meta v224 (index·ops·demo)
  1  index 홈 390×844 — 웜 오프화이트 라운드 히어로 카드(캡슐 칩 → 굵은 제목 → 2줄 설명 → 주 버튼 1개 → 여유로운 신뢰 칩)
     · 실사 사진 카드의 두꺼운 네이비 덮개 제거(화이트 캡션 · 사진이 숨 쉼)
     · 바닥 밀착 화이트 탭바(border-top · radius 0 · 5탭) · 자동 전환 OFF 유지 · 유아틱 0
  2  찾기 390×844 — 분야 칩 1줄 가로 스크롤 + 여유 있는 흰색 1열 리스트(카드 패딩 20px · 쿠폰 1줄)
     · 칩 필터 · 카드 클릭 → 상세
  3  상세 390×844 — 여유 있는 프로필 카드(padding 20 · radius 20) · 56px PT 모노그램 · 정직 배지
     · 이 선생님으로 시작하기(쿠폰) · 심사 중 오픈 알림 시트 정직 차단 · 상담 보조 링크
  4  다른 화면(예약 심사 중 · 상담) — 유아틱 일러스트 0 · 콘솔 오류 0
  5  bookable 메모리 주입(보험 활성) — 찾기 카드 '예약 가능 · 쿠폰 포함' → 상세 → #/booking/{id}(상품 eval)
  6  1280×800 홈 · 320×568 '아주 크게' 홈/찾기 — 가로 넘침 0 · 캡처 저장
  7  AA 대비 ≥ 4.5:1 (v224 새 요소 — 웜 카드·캡슐 칩·화이트 캡션·바닥 탭바 포함) · 44px 터치 타깃
  8  ops.html · demo.html 부팅 · 콘솔 오류 0 · meta v224
"""
import asyncio, json, os, subprocess, sys, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8926
BASE = f'http://127.0.0.1:{PORT}/'
SHOT_DIR = '/workspace/downloads/v224-verify'
try:
    os.makedirs(SHOT_DIR, exist_ok=True)
except Exception:
    SHOT_DIR = os.path.join(ROOT, 'artifacts', 'v224-verify')
    os.makedirs(SHOT_DIR, exist_ok=True)
API = 'https://49-247-132-133.sslip.io'
syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.async_api import async_playwright

WD_FALSE = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true });"
MOCK_BODY = json.dumps({'ok': True, 'items': [], 'messages': [], 'records': [], 'summary': {'count': 0, 'avgStars': 0}, 'id': 'inq-v224-test'})

results = []
def chk(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    print(('PASS ' if cond else 'FAIL ') + name + (' — ' + str(detail)[:400] if detail and not cond else ''), flush=True)

CONTRAST_FN = """
const parse = (s) => (s.match(/\\d+(\\.\\d+)?/g) || [0,0,0]).map(Number);
const lum = (rgb) => { const a = rgb.map(v => { v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); }); return 0.2126*a[0]+0.7152*a[1]+0.0722*a[2]; };
const ratio = (fg, bg) => { const L1 = lum(parse(fg)), L2 = lum(parse(bg)); return Math.round(((Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05))*100)/100; };
const bgOf = (el) => { let e = el; while (e) { const c = getComputedStyle(e).backgroundColor; if (c && c !== 'rgba(0, 0, 0, 0)' && c !== 'transparent') return c; e = e.parentElement; } return 'rgb(255,255,255)'; };
"""

async def new_ctx(browser, w=390, h=844, fs=None):
    ctx = await browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    await ctx.add_init_script(WD_FALSE)
    if fs:
        await ctx.add_init_script("localStorage.setItem('ttokttok.fontScale','%s');" % fs)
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

async def shot(pg, name):
    try:
        await pg.screenshot(path=os.path.join(SHOT_DIR, name))
    except Exception as e:
        print('shot fail', name, e)

async def tx(pg, sel='#screen'):
    return await pg.evaluate("(s) => { const e=document.querySelector(s); return e? e.innerText.replace(/\\s+/g,' ').trim():''; }", sel)

async def contrast(pg, sel):
    return await pg.evaluate("(s) => { " + CONTRAST_FN + """
      const e = document.querySelector(s); if (!e) return { missing: true };
      const cs = getComputedStyle(e); const bg = bgOf(e);
      return { color: cs.color, bg, ratio: ratio(cs.color, bg) };
    }""", sel)

async def no_cartoon(pg):
    return await pg.evaluate("""() => ({
      bustSvg: document.querySelectorAll('svg.bust, .bust222, .bust222-svg, .tav222, .bustSVG').length,
      pastelBg: [...document.querySelectorAll('#screen *')].filter(e => { const b = getComputedStyle(e).backgroundColor; return /255, 231, 204|210, 240, 228|214, 232, 255/.test(b); }).length,
      bigSvg: [...document.querySelectorAll('#screen svg')].filter(s => { const r = s.getBoundingClientRect(); return r.width >= 60 || r.height >= 60; }).length,
    })""")

async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    all_errs = []
    try:
        # ── 0. 산출물 HTTP 200 · meta v224 ───────────────────────────────
        for f in ('index.html', 'ops.html', 'demo.html'):
            try:
                with urllib.request.urlopen(BASE + f, timeout=15) as r:
                    body = r.read().decode('utf-8', 'ignore')
                    chk(f'0 HTTP 200 · {f} · meta v224', r.status == 200 and '<meta name="app-version" content="v224">' in body, r.status)
            except Exception as e:
                chk(f'0 HTTP 200 · {f}', False, e)

        async with async_playwright() as p:
            browser = await p.chromium.launch(args=['--no-sandbox'])

            # ── 1. index 홈 (390×844) ──────────────────────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            v = await pg.evaluate("() => (window.__ttokttok && window.__ttokttok.version) || ''")
            home = await tx(pg)
            chk('1 index 부팅 · version v224 · 콘솔/CSP 오류 0', v == 'v224' and not errs, [v, errs[:3]])
            reqs0 = list(pg._reqs)
            chk('1 v217 첫 로드 — promo 2·3번째 슬라이드 이미지 요청 0 (hero-home.jpg 만 받음)',
                any('hero-home.jpg' in u for u in reqs0) and not any('promo-pain.jpg' in u for u in reqs0) and not any('promo-ortho.jpg' in u for u in reqs0),
                [u.split('/')[-1] for u in reqs0 if 'assets/' in u])
            mb = await pg.evaluate("""() => {
              const r = (s) => { const e=document.querySelector(s); if(!e) return null; const b=e.getBoundingClientRect(); return {t:Math.round(b.top), b:Math.round(b.bottom), l:Math.round(b.left), r:Math.round(b.right), w:Math.round(b.width), h:Math.round(b.height)}; };
              const scr = document.getElementById('scroll');
              const hello = document.querySelector('.hello224');
              const hcs = hello ? getComputedStyle(hello) : null;
              const chip = document.querySelector('#homeCouponChip224');
              const ccs = chip ? getComputedStyle(chip) : null;
              const sub = document.getElementById('homeSub223');
              const scs = sub ? getComputedStyle(sub) : null;
              const cta = document.querySelector('.hello-main209');
              const tcs = cta ? getComputedStyle(cta) : null;
              const heroCard = document.querySelector('.hero-card.is-first');
              const heroCap = document.querySelector('.hero-card.is-first .cap');
              const hcapcs = heroCap ? getComputedStyle(heroCap) : null;
              const h2 = document.querySelector('.hero-card.is-first .cap h2');
              const hp = document.querySelector('.hero-card.is-first .cap p');
              const note = document.querySelector('.hero-card.is-first .hero-note223');
              const shade = document.querySelector('.hero-card.is-first .shade');
              const tb = document.getElementById('tabbar');
              const tbcs = getComputedStyle(tb);
              const tbBefore = getComputedStyle(tb, '::before');
              const tabs = [...tb.querySelectorAll('.tab')];
              const pcs = getComputedStyle(document.querySelector('.price-card'));
              const subLH = scs ? parseFloat(scs.lineHeight) : 0;
              const subLines = sub && subLH ? Math.round(sub.getBoundingClientRect().height / subLH * 10) / 10 : 0;
              const trustChips = [...document.querySelectorAll('.trust-chip214')].map(c => ({ t: c.textContent.trim(), y: Math.round(c.getBoundingClientRect().top), r: Math.round(c.getBoundingClientRect().right), l: Math.round(c.getBoundingClientRect().left) }));
              return {
                vw: innerWidth, vh: innerHeight,
                hello: r('.hello224'), chip: r('#homeCouponChip224'), h1: r('.hello224 h1'), sub: r('#homeSub223'), cta: r('.hello-main209'), trust: r('#homeTrust209'), hero: r('#heroCarousel'), price: r('#homePrice220'), quiet: r('#homeQuietLinks223'),
                helloBg: hcs && hcs.backgroundColor, helloRadius: hcs && hcs.borderRadius, helloPadL: hcs && hcs.paddingLeft, helloPadR: hcs && hcs.paddingRight, helloBorder: hcs && hcs.borderTopWidth,
                chipTxt: chip ? chip.innerText.replace(/\\s+/g,' ').trim() : '', chipColor: ccs && ccs.color, chipBg: ccs && ccs.backgroundColor, chipRadius: ccs && ccs.borderRadius,
                h1Txt: (document.querySelector('.hello224 h1')||{}).innerText.replace(/\\s+/g,' ').trim(),
                subTxt: sub ? sub.innerText.trim() : '', subLines, subColor: scs && scs.color,
                ctaTxt: cta ? cta.innerText.trim() : '', ctaN: document.querySelectorAll('.hello-main209').length, ctaBg: tcs && tcs.backgroundColor, ctaColor: tcs && tcs.color, ctaRadius: tcs && tcs.borderRadius,
                trustChips, trustColor: (() => { const c = document.querySelector('.trust-chip214'); return c ? getComputedStyle(c).color : ''; })(),
                heroCards: document.querySelectorAll('.hero-card').length, heroBtn: document.querySelectorAll('.hero-card .btn, .hero-card button, .hero-card a, .hero-card [data-act]').length,
                heroCardBg: heroCard ? getComputedStyle(heroCard).backgroundColor : '', heroCapBg: hcapcs && hcapcs.backgroundColor, heroCapPadL: hcapcs && hcapcs.paddingLeft,
                shadeDisplay: shade ? getComputedStyle(shade).display : 'missing',
                capH2Color: h2 ? getComputedStyle(h2).color : '', capPColor: hp ? getComputedStyle(hp).color : '', noteColor: note ? getComputedStyle(note).color : '',
                heroImg: r('.hero-card.is-first img'), heroCap: r('.hero-card.is-first .cap'), heroCard: r('.hero-card.is-first'),
                heroNote: note ? note.innerText.replace(/\\s+/g,' ').trim() : '',
                heroSrc: (document.querySelector('.hero-card.is-first img')||{}).getAttribute ? document.querySelector('.hero-card.is-first img').getAttribute('src') : '',
                ds: [...document.querySelectorAll('.hero-card img')].map(i => ({ src: !!i.getAttribute('src'), data: i.getAttribute('data-src') })),
                dots: document.querySelectorAll('.hero-dot').length,
                dotsH: Math.min(...[...document.querySelectorAll('.hero-dot')].map(c => Math.round(c.getBoundingClientRect().height))),
                pause: !!document.getElementById('heroPause'),
                carState: window.__ttHeroCarousel || null,
                priceTxt: (document.querySelector('.price-card')||{}).innerText.replace(/\\s+/g,' ') || '',
                pricePad: pcs ? [pcs.paddingTop, pcs.paddingLeft] : null,
                quietTxt: (document.getElementById('homeQuietLinks223')||{}).innerText.replace(/\\s+/g,' ') || '',
                quietN: document.querySelectorAll('.qlink223').length,
                quietH: Math.min(...[...document.querySelectorAll('.qlink223')].map(c => Math.round(c.getBoundingClientRect().height))),
                tab: r('#tabbar'), tabPos: tbcs.position, tabBottom: tbcs.bottom, tabLeft: tbcs.left, tabRight: tbcs.right, tabRadius: tbcs.borderTopLeftRadius,
                tabBg: tbcs.backgroundColor, tabBorderTop: tbcs.borderTopWidth + ' ' + tbcs.borderTopColor, tabBeforeDisplay: tbBefore.display,
                tabs: tabs.map(t => ({ t: t.textContent.trim(), cur: t.getAttribute('aria-current'), h: Math.round(t.getBoundingClientRect().height), w: Math.round(t.getBoundingClientRect().width), color: getComputedStyle(t).color })),
                cards: document.querySelectorAll('#screen .fcard223, #screen .fchip223, #screen .chip222, #screen #homeGrid222, #screen .recruit222, #screen .consult-link222, #screen .bust222').length,
                findLink: [...document.querySelectorAll('#screen button, #screen a')].filter(b => /^찾기/.test(b.innerText.trim())).length,
                scroll: [scr.scrollWidth, scr.clientWidth, scr.scrollHeight],
              };
            }""")
            chk('1 v224 웜 히어로 카드 — bg ' + str(mb['helloBg']) + ' · radius ' + str(mb['helloRadius']) + ' · border ' + str(mb['helloBorder']) + ' · padding L/R ' + str(mb['helloPadL']) + '/' + str(mb['helloPadR']) + ' (≥20)',
                mb['helloBg'] == 'rgb(249, 248, 244)' and mb['helloRadius'] == '24px' and mb['helloBorder'] == '1px' and mb['helloPadL'] == mb['helloPadR'] and int(mb['helloPadL'].replace('px','')) >= 20,
                [mb['helloBg'], mb['helloRadius'], mb['helloBorder'], mb['helloPadL']])
            chk('1 v224 캡슐 칩 — "' + mb['chipTxt'] + '" · --blue-d(' + str(mb['chipColor']) + ') on 흰색(' + str(mb['chipBg']) + ') · pill radius · 제목 위 · 카드 안',
                mb['chipTxt'] == '첫 결제 시 40분 무료 평가 쿠폰' and mb['chipColor'] == 'rgb(27, 100, 218)' and mb['chipBg'] == 'rgb(255, 255, 255)' and
                mb['chipRadius'] == '999px' and mb['chip']['t'] >= mb['hello']['t'] and mb['chip']['b'] <= mb['h1']['t'] and mb['chip']['l'] >= mb['hello']['l'],
                [mb['chipTxt'], mb['chipColor'], mb['chipBg'], mb['chipRadius'], mb['chip'], mb['h1']])
            chk('1 v224 홈 제목 — "' + mb['h1Txt'] + '" · 2줄 설명 ' + str(mb['subLines']) + '줄("' + mb['subTxt'][:30] + '…") · 제목→설명 간격 ' + str(mb['sub']['t'] - mb['h1']['b']) + 'px',
                mb['h1Txt'] == '원하는 선생님을 직접 고르세요' and 1.8 <= mb['subLines'] <= 2.2 and '면허·보험' in mb['subTxt'] and
                mb['sub']['t'] - mb['h1']['b'] >= 12, [mb['h1Txt'], mb['subLines'], mb['subTxt']])
            chk('1 v224 주 버튼 딱 1개 — "' + mb['ctaTxt'] + '" · --blue-d(' + str(mb['ctaBg']) + ') · 흰 글씨 · 높이 ' + str(mb['cta']['h'] if mb['cta'] else 0) + 'px(≥52) · 화면 안(bottom ' + str(mb['cta']['b'] if mb['cta'] else None) + '≤844)',
                mb['ctaN'] == 1 and mb['ctaTxt'] == '선생님 선택하기' and mb['ctaBg'] == 'rgb(27, 100, 218)' and mb['ctaColor'] == 'rgb(255, 255, 255)' and
                mb['cta']['h'] >= 52 and mb['cta']['b'] <= 844 and mb['cta']['t'] - mb['sub']['b'] >= 16, [mb['ctaN'], mb['ctaTxt'], mb['ctaBg'], mb['cta']])
            _ys = sorted(set(c['y'] for c in mb['trustChips']))
            chk('1 v224 신뢰 칩 3개 — 면허 확인 후 · 보험 가입 후 · 24시간 전 100% 환불 · ' + str(len(_ys)) + '줄(y ' + str(_ys) + ') · 버튼 아래 · 카드 안(우 ' + str(max(c['r'] for c in mb['trustChips']) if mb['trustChips'] else None) + '≤카드 우 ' + str(mb['hello']['r']) + ')',
                len(mb['trustChips']) == 3 and len(_ys) <= 2 and mb['trustChips'][0]['y'] >= mb['cta']['b'] + 8 and
                all(c['r'] <= mb['hello']['r'] and c['l'] >= mb['hello']['l'] for c in mb['trustChips']) and
                '면허 확인 후' in ' '.join(c['t'] for c in mb['trustChips']) and '보험 가입 후' in ' '.join(c['t'] for c in mb['trustChips']) and '24시간 전 100% 환불' in ' '.join(c['t'] for c in mb['trustChips']),
                mb['trustChips'])
            chk('1 v224 첫 화면(390×844) — 주 버튼 bottom ' + str(mb['cta']['b'] if mb['cta'] else None) + '(≤844) · 히어로 카드 top ' + str(mb['hero']['t'] if mb['hero'] else None) + ' · 캡션/사진 카드 화면 안',
                mb['cta'] and mb['cta']['b'] <= 844 and mb['hero'] and mb['hero']['t'] <= 520,
                [mb['hero'], mb['cta']])
            chk('1 v224 실사 사진 카드 네이비 덮개 해제 — 카드 bg ' + str(mb['heroCardBg']) + '(흰색) · shade ' + str(mb['shadeDisplay']) + ' · 캡션 bg ' + str(mb['heroCapBg']) + ' · 사진 높이 ' + str(mb['heroImg']['h']) + 'px(≥200) · 캡션은 사진 아래',
                mb['heroCardBg'] == 'rgb(255, 255, 255)' and mb['shadeDisplay'] == 'none' and mb['heroCapBg'] == 'rgb(255, 255, 255)' and
                mb['heroCap']['t'] >= mb['heroImg']['b'] - 1 and mb['heroImg']['h'] >= 200 and mb['heroImg']['h'] <= 280,
                [mb['heroCardBg'], mb['shadeDisplay'], mb['heroCapBg'], mb['heroImg'], mb['heroCap']])
            chk('1 v224 화이트 캡션 가독 — 제목 ' + str(mb['capH2Color']) + ' · 설명 ' + str(mb['capPColor']) + ' · 쿠폰 ' + str(mb['noteColor']) + ' · 좌우 패딩 ' + str(mb['heroCapPadL']) + '(20) · "' + mb['heroNote'][:24] + '"',
                mb['capH2Color'] == 'rgb(25, 31, 40)' and mb['capPColor'] == 'rgb(71, 85, 105)' and mb['noteColor'] == 'rgb(27, 100, 218)' and mb['heroCapPadL'] == '20px' and
                '첫 결제 시 40분 무료 평가 쿠폰 포함' in mb['heroNote'],
                [mb['capH2Color'], mb['capPColor'], mb['noteColor'], mb['heroCapPadL'], mb['heroNote']])
            chk('1 v224 실사 히어로 사진 카드 — 3장(div) · 첫 장 hero-home.jpg src · 2·3번째 data-src · 내부 버튼/링크 0',
                mb['heroCards'] == 3 and mb['heroBtn'] == 0 and bool(mb['heroSrc']) and 'hero-home.jpg' in mb['heroSrc'] and
                (not mb['ds'][1]['src']) and mb['ds'][1]['data'] == 'assets/promo-pain.jpg' and (not mb['ds'][2]['src']) and mb['ds'][2]['data'] == 'assets/promo-ortho.jpg',
                [mb['heroCards'], mb['heroBtn'], mb['ds'], mb['heroSrc']])
            chk('1 v221 자동 전환 OFF 유지 — autoplay=false · intervalMs=0 · index=0 · 도트 3개 · 일시정지 버튼 0 · 도트 높이 ' + str(mb['dotsH']) + 'px(≥44)',
                mb['carState'] and mb['carState'].get('autoplay') is False and mb['carState'].get('intervalMs') == 0 and mb['carState'].get('index') == 0 and
                mb['dots'] == 3 and mb['dotsH'] >= 44 and not mb['pause'], [mb['carState'], mb['dots'], mb['dotsH'], mb['pause']])
            chk('1 v224 바닥 밀착 화이트 탭바 — pos ' + str(mb['tabPos']) + ' · left/right ' + str(mb['tabLeft']) + '/' + str(mb['tabRight']) + ' · bottom ' + str(mb['tabBottom']) + ' · radius ' + str(mb['tabRadius']) + ' · bg ' + str(mb['tabBg']) + ' · border-top ' + str(mb['tabBorderTop']) + ' · 슬라이딩 필 ' + str(mb['tabBeforeDisplay']) + ' · 높이 ' + str(mb['tab']['h']) + 'px',
                mb['tabPos'] == 'absolute' and mb['tabLeft'] == '0px' and mb['tabRight'] == '0px' and mb['tabBottom'] == '0px' and mb['tabRadius'] == '0px' and
                mb['tabBg'] == 'rgb(255, 255, 255)' and mb['tabBorderTop'] == '1px rgb(236, 238, 241)' and mb['tabBeforeDisplay'] == 'none' and
                mb['tab']['l'] == 0 and mb['tab']['r'] == 390 and mb['tab']['b'] == 844 and 60 <= mb['tab']['h'] <= 72,
                [mb['tab'], mb['tabPos'], mb['tabLeft'], mb['tabRight'], mb['tabBottom'], mb['tabRadius'], mb['tabBg'], mb['tabBorderTop'], mb['tabBeforeDisplay']])
            chk('1 v224 탭바 5탭 — ' + ' · '.join(t['t'] for t in mb['tabs']) + ' · 높이 ' + str(min(t['h'] for t in mb['tabs'])) + 'px(≥52) · 홈 활성 ' + str(mb['tabs'][0]['color']) + ' · 비활성 ' + str(mb['tabs'][1]['color']),
                [t['t'] for t in mb['tabs']] == ['홈', '찾기', '관리', '상담', '마이'] and min(t['h'] for t in mb['tabs']) >= 52 and
                min(t['w'] for t in mb['tabs']) >= 44 and mb['tabs'][0]['cur'] == 'page' and mb['tabs'][0]['color'] == 'rgb(27, 100, 218)' and
                mb['tabs'][1]['color'] == 'rgb(91, 107, 128)', mb['tabs'])
            chk('1 v224 홈에는 선생님 리스트·분야 칩·찾기 링크·모집 배너 0 (역할 분리 유지) · 유아틱 요소 0',
                mb['cards'] == 0 and mb['findLink'] == 0 and '선생님을 골라 보세요' not in home and '파트너 선생님' not in home, [mb['cards'], mb['findLink']])
            chk('1 v224 홈 요금 1블록 — 90,000원 · 900,000원 · 첫 결제 시 40분 무료 평가 쿠폰 포함 · 카드 패딩 ' + str(mb['pricePad']),
                '90,000원' in mb['priceTxt'] and '900,000원' in mb['priceTxt'] and '첫 결제 시 40분 무료 평가 쿠폰 포함' in mb['priceTxt'] and mb['pricePad'] == ['28px', '24px'], [mb['priceTxt'][:120], mb['pricePad']])
            chk('1 v224 홈 조용한 텍스트 링크 2개 — 상담으로 먼저 문의하기 · 선생님 지원하기 · 최소 높이 ' + str(mb['quietH']) + 'px(≥44) · "무료 평가 상담하기" 0',
                mb['quietN'] == 2 and '상담으로 먼저 문의하기' in mb['quietTxt'] and '선생님 지원하기' in mb['quietTxt'] and mb['quietH'] >= 44 and '무료 평가 상담하기' not in home,
                [mb['quietN'], mb['quietTxt'], mb['quietH']])
            _rules = await pg.evaluate("() => { const e=document.getElementById('homeRules198'); return e ? e.textContent.replace(/\\s+/g,' ') : ''; }")
            chk('1 홈 — 내부 수수료·확정 만료일 0 · 조건형 유효기간(접힌 details 안) · 띄어쓰기 깨짐 0',
                '수수료 20,000' not in home and '2027.' not in _rules and '구매 후 90일' in _rules and '적립 후 12개월' in _rules and
                not any(k in home for k in ['상담만받고', '받고있어요', '바로예약', '바로 예약할 수 있어요']), _rules[:120])
            chk('1 홈 — 접힌 안내(FAQ·비교·가격 규칙·사업자) 기본 닫힘 · 회차권 0 · 이용권 표기',
                await pg.evaluate("['homeFaqMore214','homeCompare214','homePriceRules219','homeLegal219'].every(id => { const d=document.getElementById(id); return d && d.tagName==='DETAILS' && !d.open; })")
                and '회차권' not in home and '이용권' in home)
            h_screens = mb['scroll'][2] / 844
            chk('1 v224 홈 스크롤 ' + str(round(h_screens, 2)) + '화면(1.6~2.3 · 여백 있는 호흡) · scrollW ' + str(mb['scroll'][0]) + '=' + str(mb['scroll'][1]),
                1.6 <= h_screens <= 2.3 and mb['scroll'][0] <= mb['scroll'][1], [h_screens, mb['scroll']])
            nc_home = await no_cartoon(pg)
            chk('1 v224 홈 유아틱 일러스트 0 — 캐릭터 SVG/파스텔 배경/큰 장식 SVG 0', nc_home['bustSvg'] == 0 and nc_home['pastelBg'] == 0 and nc_home['bigSvg'] == 0, nc_home)
            await shot(pg, 'v224-01-home-390.png')

            # 캐러셀 — 도트 클릭 시 활성 슬라이드만 추가 로드
            await pg.evaluate("document.querySelector('[data-hero-dot=\"1\"]').click()")
            await pg.wait_for_timeout(480)
            req1 = list(pg._reqs)
            chk('1 v217 슬라이드 활성 시에만 이미지 요청 — 2번째(promo-pain.jpg) 로드 · 3번째는 아직 0', any('promo-pain.jpg' in u for u in req1) and not any('promo-ortho.jpg' in u for u in req1), [u.split('/')[-1] for u in req1 if 'promo' in u])
            await pg.evaluate("document.querySelector('[data-hero-dot=\"2\"]').click()")
            await pg.wait_for_timeout(480)
            req2 = list(pg._reqs)
            chk('1 v217 3번째 슬라이드(promo-ortho.jpg)는 활성화 때만 요청', any('promo-ortho.jpg' in u for u in req2), [u.split('/')[-1] for u in req2 if 'promo' in u])

            # 주 버튼 → 찾기 탭
            await pg.click('.hello-main209')
            await pg.wait_for_timeout(700)
            hh = await pg.evaluate("location.hash")
            tabOn = await pg.evaluate("() => [...document.querySelectorAll('#tabbar .tab')].filter(t => t.getAttribute('aria-current') === 'page').map(t => t.dataset.tab)")
            tabFindCol = await pg.evaluate("() => { const t=document.querySelector('#tabbar .tab[data-tab=find]'); return t ? getComputedStyle(t).color : ''; }")
            chk('1 v224 주 버튼(선생님 선택하기) 클릭 → #/find · 하단 탭 찾기 활성(' + str(tabOn) + ') · 활성 색 --blue-d · 콘솔 오류 0', hh == '#/find' and tabOn == ['find'] and tabFindCol == 'rgb(27, 100, 218)' and not errs, [hh, tabOn, tabFindCol, errs[:2]])

            # ── 2. 찾기 (390×844) ──────────────────────────────────────────
            finfo = await pg.evaluate("""() => {
              const r = (s) => { const e=document.querySelector(s); if(!e) return null; const b=e.getBoundingClientRect(); return {t:Math.round(b.top), b:Math.round(b.bottom), l:Math.round(b.left), r:Math.round(b.right), w:Math.round(b.width), h:Math.round(b.height)}; };
              const scr = document.getElementById('scroll');
              const chipRow = document.getElementById('findConds223');
              const cards = [...document.querySelectorAll('#teacherList .fcard223')];
              const mono = document.querySelector('.fcard223 .fmono223');
              const badge = document.querySelector('.fcard223 .fbadge223');
              const card = cards[0];
              const cs = card ? getComputedStyle(card) : null;
              const mcs = mono ? getComputedStyle(mono) : null;
              const fmain = document.querySelector('.fcard223 .fmain223');
              const fcs = fmain ? getComputedStyle(fmain) : null;
              return {
                chips: [...document.querySelectorAll('.fchip223')].map(c => ({ t: c.innerText.trim(), on: c.classList.contains('is-on'), h: Math.round(c.getBoundingClientRect().height), y: Math.round(c.getBoundingClientRect().top) })),
                chipRowScroll: chipRow ? chipRow.scrollWidth > chipRow.clientWidth : false,
                chipRowH: chipRow ? Math.round(chipRow.getBoundingClientRect().height) : 0,
                n: cards.length,
                cards: cards.map(c => { const b = c.getBoundingClientRect(); return { id: c.dataset.id, l: Math.round(b.left), w: Math.round(b.width), h: Math.round(b.height), top: Math.round(b.top), bottom: Math.round(b.bottom) }; }),
                cardGap: cards.length > 1 ? Math.round(cards[1].getBoundingClientRect().top - cards[0].getBoundingClientRect().bottom) : null,
                fmainPad: fcs ? [fcs.paddingTop, fcs.paddingLeft] : null, fmainGap: fcs ? fcs.gap : null,
                cardBg: cs && cs.backgroundColor, cardRadius: cs && cs.borderRadius, cardBorder: cs && cs.borderTopWidth,
                mono: mono ? { w: Math.round(mono.getBoundingClientRect().width), h: Math.round(mono.getBoundingClientRect().height), radius: mcs.borderRadius, txt: (mono.innerText || '').trim(), bg: mcs.backgroundColor, border: mcs.borderTopColor } : null,
                names: [...document.querySelectorAll('.fcard223 .fname223')].map(e => e.innerText.trim()),
                badges: [...document.querySelectorAll('.fcard223 .fbadge223')].map(e => ({ t: e.innerText.trim(), bg: getComputedStyle(e).backgroundColor, c: getComputedStyle(e).color })),
                areas: [...document.querySelectorAll('.fcard223 .farea223')].map(e => e.innerText.replace(/\\s+/g,' ').trim()),
                intros: [...document.querySelectorAll('.fcard223 .fintro223')].map(e => e.innerText.trim()),
                tags: cards.map(c => c.querySelectorAll('.ftag223').length),
                tagBg: (() => { const t = document.querySelector('.ftag223'); return t ? getComputedStyle(t).backgroundColor : ''; })(),
                coupons: [...document.querySelectorAll('.fcard223 .fcoupon223')].map(e => ({ t: e.innerText.replace(/\\s+/g,' ').trim(), h: Math.round(e.getBoundingClientRect().height) })),
                couponColor: (() => { const t = document.querySelector('.fcoupon223'); return t ? getComputedStyle(t).color : ''; })(),
                heartsDisabled: document.querySelectorAll('.fcard223 .fheart223[disabled]').length,
                heartSize: (() => { const t = document.querySelector('.fheart223'); const b = t ? t.getBoundingClientRect() : null; return b ? [Math.round(b.width), Math.round(b.height)] : null; })(),
                count: (document.getElementById('findCount')||{}).innerText || '',
                scroll: [scr.scrollWidth, scr.clientWidth, scr.scrollHeight],
                filterBtn: !!document.querySelector('[data-act="filter"]'), sortBtn: !!document.querySelector('[data-act="sort"]'),
              };
            }""")
            chk('2 v224 찾기 분야 칩 1줄 가로 스크롤 — 7개(전체 + 6분야: ' + ' · '.join(c['t'] for c in finfo['chips']) + ') · 최소 높이 ' + str(min(c['h'] for c in finfo['chips'])) + 'px(≥44) · 같은 줄(y ' + str(sorted(set(c['y'] for c in finfo['chips']))) + ') · 가로 스크롤 ' + str(finfo['chipRowScroll']),
                [c['t'] for c in finfo['chips']] == ['전체', '뇌졸중·신경계', '수술 후 재활', '보행·낙상 예방', '일상생활 동작', '언어·연하', '소아 재활'] and
                min(c['h'] for c in finfo['chips']) >= 44 and len(set(c['y'] for c in finfo['chips'])) == 1 and finfo['chipRowScroll'] and finfo['chips'][0]['on'],
                finfo['chips'])
            chk('2 v224 찾기 1열 리스트 — 카드 ' + str(finfo['n']) + '장 · 전부 같은 x(' + str(len(set(c['l'] for c in finfo['cards']))) + '열) · 흰 카드(bg ' + str(finfo['cardBg']) + ' · radius ' + str(finfo['cardRadius']) + ' · border ' + str(finfo['cardBorder']) + ') · 카드 사이 ' + str(finfo['cardGap']) + 'px(14)',
                finfo['n'] == 4 and len(set(c['l'] for c in finfo['cards'])) == 1 and finfo['cardBg'] == 'rgb(255, 255, 255)' and finfo['cardRadius'] == '16px' and finfo['cardGap'] == 14,
                [finfo['n'], finfo['cards'], finfo['cardBg'], finfo['cardRadius'], finfo['cardGap']])
            chk('2 v224 찾기 카드 여백 — 안쪽 패딩 ' + str(finfo['fmainPad']) + '(top 20 · left 18) · 모노그램–본문 간격 ' + str(finfo['fmainGap']) + 'px(12)',
                finfo['fmainPad'] == ['20px', '18px'] and finfo['fmainGap'] == '12px', [finfo['fmainPad'], finfo['fmainGap']])
            chk('2 v224 찾기 카드 왼쪽 48px 원형 모노그램 PT/OT — ' + str(finfo['mono']) + ' · 4장 모두 PT/OT',
                finfo['mono'] and finfo['mono']['w'] == 48 and finfo['mono']['h'] == 48 and finfo['mono']['radius'] == '50%' and finfo['mono']['txt'] in ('PT', 'OT') and
                all(n in ('PT', 'OT') for n in await pg.evaluate("() => [...document.querySelectorAll('.fcard223 .mtxt223')].map(e => e.innerText.trim())")),
                finfo['mono'])
            chk('2 v224 찾기 카드 내용 — 이름 · 프로필 심사 중 중립 배지(bg ' + (finfo['badges'][0]['bg'] if finfo['badges'] else '') + ' / ' + (finfo['badges'][0]['c'] if finfo['badges'] else '') + ') · 지역 · 한 줄 소개 · 회색 태그 ' + str(finfo['tags']) + ' · 쿠폰 적용 예정 1줄(높이 ' + str(finfo['coupons'][0]['h'] if finfo['coupons'] else None) + '≤22)',
                all(b['t'] == '프로필 심사 중' for b in finfo['badges']) and finfo['badges'][0]['bg'] == 'rgb(242, 244, 247)' and
                all('일산동구' in a or '파주' in a for a in finfo['areas']) and all(len(i) > 5 for i in finfo['intros']) and
                all(2 <= t <= 3 for t in finfo['tags']) and finfo['tagBg'] == 'rgb(242, 244, 247)' and
                all(c['t'] == '첫 결제 시 40분 무료 평가 쿠폰 적용 예정' for c in finfo['coupons']) and all(c['h'] <= 22 for c in finfo['coupons']) and finfo['couponColor'] == 'rgb(27, 100, 218)',
                [finfo['badges'], finfo['areas'], finfo['tags'], finfo['coupons'], finfo['tagBg']])
            chk('2 v224 찾기 카드 — 가격 0 · 심사 중 찜 disabled 4 · 찜 44px ' + str(finfo['heartSize']) + ' · 결과 라벨 "' + finfo['count'] + '" · 필터/정렬 숨김(단순 목록) · 넘침 0',
                all('90,000원' not in c['t'] for c in finfo['coupons']) and finfo['heartsDisabled'] == 4 and finfo['heartSize'] == [44, 44] and
                finfo['count'] == '심사 중인 선생님 예시' and not finfo['filterBtn'] and not finfo['sortBtn'] and finfo['scroll'][0] <= finfo['scroll'][1],
                [finfo['heartsDisabled'], finfo['heartSize'], finfo['count'], finfo['scroll']])
            nc_find = await no_cartoon(pg)
            chk('2 v224 찾기 유아틱 일러스트 0 — 캐릭터 SVG/파스텔 배경/큰 장식 SVG 0', nc_find['bustSvg'] == 0 and nc_find['pastelBg'] == 0 and nc_find['bigSvg'] == 0, nc_find)
            await shot(pg, 'v224-02-find-390.png')

            # 분야 칩 필터
            await pg.click('.fchip223[data-cond="근골격계·수술 후"]')
            await pg.wait_for_timeout(500)
            f1 = await pg.evaluate("() => ({ hash: location.hash, n: document.querySelectorAll('#teacherList .fcard223').length, id: (document.querySelector('#teacherList .fcard223')||{dataset:{}}).dataset.id||'', on: (document.querySelector('.fchip223.is-on')||{}).innerText||'' })")
            chk('2 v224 찾기 분야 칩 필터 — 수술 후 재활 → ' + str(f1['n']) + '장(id ' + f1['id'] + ') · 찾기에 머무름 · 칩 활성 "' + f1['on'] + '"',
                f1['n'] == 1 and f1['id'] == 'B' and f1['hash'] == '#/find' and '수술 후 재활' in f1['on'], f1)
            await pg.click('.fchip223[data-cond="노인·보행 재활"]')
            await pg.wait_for_timeout(500)
            f2 = await pg.evaluate("() => ({ n: document.querySelectorAll('#teacherList .fcard223').length, id: (document.querySelector('#teacherList .fcard223')||{dataset:{}}).dataset.id||'' })")
            chk('2 v224 찾기 분야 칩 필터 — 보행·낙상 예방 → ' + str(f2['n']) + '장(id ' + f2['id'] + ')', f2['n'] == 1 and f2['id'] == 'C', f2)
            await pg.click('.fchip223[data-cond="전체"]')
            await pg.wait_for_timeout(500)
            f3 = await pg.evaluate("() => document.querySelectorAll('#teacherList .fcard223').length")
            chk('2 v224 찾기 분야 칩 필터 — 전체 → 4장 복귀', f3 == 4, f3)

            # 카드 클릭 → 상세
            await pg.click('#teacherList .fcard223 .fmain223')
            await pg.wait_for_timeout(700)

            # ── 3. 상세 (390×844) ─────────────────────────────────────────
            d = await pg.evaluate("""() => {
              const r = (s) => { const e=document.querySelector(s); if(!e) return null; const b=e.getBoundingClientRect(); return {t:Math.round(b.top), b:Math.round(b.bottom), l:Math.round(b.left), r:Math.round(b.right), w:Math.round(b.width), h:Math.round(b.height)}; };
              const scr = document.getElementById('scroll');
              const head = document.querySelector('.detail-head223');
              const hcs = head ? getComputedStyle(head) : null;
              const mono = document.querySelector('.detail-head223 .m223-56');
              const mcs = mono ? getComputedStyle(mono) : null;
              const start = document.querySelector('#fixed .start-btn222');
              const scs = start ? getComputedStyle(start) : null;
              const sec = document.querySelector('.screen[data-screen="detail"] .sec');
              const box = document.querySelector('.avail-box214');
              const bcs = box ? getComputedStyle(box) : null;
              const cp = document.querySelector('.detail-coupon222');
              const ccs = cp ? getComputedStyle(cp) : null;
              return {
                hash: location.hash,
                head: !!head, headBg: hcs && hcs.backgroundColor, headRadius: hcs && hcs.borderRadius, headBorder: hcs && hcs.borderTopWidth, headBorderColor: hcs && hcs.borderTopColor,
                headPad: hcs ? [hcs.paddingTop, hcs.paddingLeft] : null, headGap: hcs ? hcs.gap : null,
                headPos: r('.detail-head223'),
                headH: head ? Math.round(head.getBoundingClientRect().height) : 0,
                mono: mono ? { w: Math.round(mono.getBoundingClientRect().width), h: Math.round(mono.getBoundingClientRect().height), radius: mcs.borderRadius, txt: (mono.innerText || '').trim(), bg: mcs.backgroundColor, color: mcs.color, border: mcs.borderTopColor } : null,
                name: (document.querySelector('.detail-head223 h2')||{}).innerText || '',
                line: (document.querySelector('.detail-head223 p')||{}).innerText || '',
                badge: (document.querySelector('.detail-head223 .badge223')||{}).innerText || '',
                badgeBg: (() => { const b = document.querySelector('.detail-head223 .badge223'); return b ? getComputedStyle(b).backgroundColor : ''; })(),
                startTxt: start ? start.innerText.replace(/\\s+/g,' ').trim() : '', startBg: scs && scs.backgroundColor, startH: start ? Math.round(start.getBoundingClientRect().height) : 0,
                heartDis: document.querySelectorAll('#fixed .heartbtn[disabled]').length,
                couponTxt: cp ? cp.innerText.replace(/\\s+/g,' ') : '', couponPad: ccs ? [ccs.paddingTop, ccs.paddingLeft] : null,
                boxPad: bcs ? [bcs.paddingTop, bcs.paddingLeft] : null, boxRadius: bcs && bcs.borderRadius,
                secMt: sec ? getComputedStyle(sec).marginTop : '',
                consultLink: !!document.querySelector('.detail-consult222'),
                scroll: [scr.scrollWidth, scr.clientWidth, scr.scrollHeight],
              };
            }""")
            chk('3 v224 상세 — #/detail/A · 여유 있는 화이트/슬레이트 카드(bg ' + str(d['headBg']) + ' · border ' + str(d['headBorder']) + ' ' + str(d['headBorderColor']) + ' · radius ' + str(d['headRadius']) + '(20) · padding ' + str(d['headPad']) + ' · gap ' + str(d['headGap']) + ' · ' + str(d['headH']) + 'px)',
                d['hash'] == '#/detail/A' and d['head'] and d['headBg'] == 'rgb(255, 255, 255)' and d['headRadius'] == '20px' and d['headBorder'] == '1px' and
                d['headPad'] == ['20px', '20px'] and d['headGap'] == '16px' and d['headPos']['t'] - 56 >= 8 and not errs, [d['hash'], d['headBg'], d['headRadius'], d['headPad'], d['headGap'], errs[:2]])
            chk('3 v224 상세 모노그램 — 56px 원형 PT (' + str(d['mono']) + ') · 이름 "' + d['name'] + '" · 직종·분야·지역 "' + d['line'] + '" · 상태 배지 "' + d['badge'] + '" (중립 ' + str(d['badgeBg']) + ')',
                d['mono'] and d['mono']['w'] == 56 and d['mono']['h'] == 56 and d['mono']['radius'] == '50%' and d['mono']['txt'] == 'PT' and
                d['name'] == '물리치료사 선생님' and d['line'] == '물리치료사 · 뇌졸중·신경계 · 일산동구·파주 상담 가능' and
                d['badge'] == '프로필 심사 중' and d['badgeBg'] == 'rgb(242, 244, 247)', [d['mono'], d['name'], d['line'], d['badge'], d['badgeBg']])
            chk('3 v224 상세 여백 리듬 — 가능/준비 박스 padding ' + str(d['boxPad']) + ' · radius ' + str(d['boxRadius']) + ' · 쿠폰 안내 padding ' + str(d['couponPad']) + ' · 섹션 간격 ' + str(d['secMt']) + '(36)',
                d['boxPad'] == ['8px', '18px'] and d['boxRadius'] == '20px' and d['couponPad'] == ['12px', '16px'] and d['secMt'] == '36px',
                [d['boxPad'], d['boxRadius'], d['couponPad'], d['secMt']])
            chk('3 v224 상세 주 버튼 — "' + d['startTxt'] + '" · --blue-d · 높이 ' + str(d['startH']) + 'px(≥52) · 하트 disabled · 쿠폰 안내 "' + d['couponTxt'][:40] + '" · 상담 보조 링크 · 넘침 0',
                '이 선생님으로 시작하기' in d['startTxt'] and '첫 결제 무료 평가 쿠폰' in d['startTxt'] and d['startBg'] == 'rgb(27, 100, 218)' and d['startH'] >= 52 and
                d['heartDis'] == 1 and '첫 결제 시 40분 무료 평가 쿠폰' in d['couponTxt'] and d['consultLink'] and d['scroll'][0] <= d['scroll'][1],
                [d['startTxt'], d['startBg'], d['startH'], d['heartDis'], d['couponTxt'], d['scroll']])
            nc_det = await no_cartoon(pg)
            chk('3 v224 상세 유아틱 일러스트 0 — 캐릭터 SVG/파스텔 배경/큰 장식 SVG 0', nc_det['bustSvg'] == 0 and nc_det['pastelBg'] == 0 and nc_det['bigSvg'] == 0, nc_det)
            await shot(pg, 'v224-03-detail-390.png')

            # 심사 중 시작 클릭 → 오픈 알림 시트 정직 차단
            await pg.click('#fixed .start-btn222')
            await pg.wait_for_timeout(620)
            sh = await pg.evaluate("() => ({ on: document.getElementById('sheetWrap').classList.contains('on'), title: (document.getElementById('sheetTitle')||{}).innerText||'', body: (document.getElementById('sheetBody')||{}).innerText.replace(/\\s+/g,' ')||'', hash: location.hash, cal: !!document.getElementById('bookMcal') })")
            chk('3 v224 심사 중 시작 클릭 → 예약 화면 아님(#/detail/A 유지) · 오픈 알림 시트("' + sh['title'].strip() + '") · "면허·보험 확인 후 예약·결제가 열려요" · "오픈 알림 신청하기"',
                sh['on'] and sh['hash'] == '#/detail/A' and not sh['cal'] and '예약 오픈 알림 신청' in sh['title'] and '면허·보험 확인 후 예약·결제가 열려요' in sh['body'] and '오픈 알림 신청하기' in sh['body'],
                sh)
            await shot(pg, 'v224-06-detail-notify-sheet-390.png')
            await pg.evaluate("() => document.getElementById('sheetClose').click()")
            await pg.wait_for_timeout(350)
            await pg.click('.detail-consult222')
            await pg.wait_for_timeout(600)
            cq = await pg.evaluate("() => ({ hash: location.hash, tid: window.__ttokttok.state.consult.teacherId })")
            chk('3 v224 상세 보조 링크 "상담으로 먼저 문의하기" → #/consult · 선생님 맥락 유지(teacherId A)', cq['hash'] == '#/consult' and cq['tid'] == 'A', cq)
            nc_cons = await no_cartoon(pg)
            chk('4 v224 상담 화면 유아틱 일러스트 0 · 콘솔 오류 0', nc_cons['bustSvg'] == 0 and nc_cons['pastelBg'] == 0 and nc_cons['bigSvg'] == 0 and not errs, [nc_cons, errs[:2]])
            await ctx.close()

            # ── 3b. 예약(심사 중) · 상세 B(작업치료사 OT) ─────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/booking/A', wait_until='domcontentloaded')
            await pg.wait_for_timeout(800)
            bk = await pg.evaluate("() => ({ blocked: !!document.getElementById('bookingBlocked'), cal: !!document.querySelector('#bookMcal'), times: document.querySelectorAll('.time-pick').length, txt: document.getElementById('screen').innerText.replace(/\\s+/g,' '), bust: document.querySelectorAll('.bust, .bust222, svg.bust').length, big: [...document.querySelectorAll('#screen svg')].filter(s => { const r=s.getBoundingClientRect(); return r.width>=60 || r.height>=60; }).length })\n")
            chk('4 v224 #/booking/A(심사 중) — 상담 전환 화면 1장 · 달력/시간칩 0 · 콘솔 오류 0 · 유아틱 일러스트 0', bk['blocked'] and not bk['cal'] and bk['times'] == 0 and not errs and bk['bust'] == 0 and bk['big'] == 0, [bk['blocked'], bk['cal'], bk['times'], errs[:2], bk['bust'], bk['big']])
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/detail/D', wait_until='domcontentloaded')
            await pg.wait_for_timeout(800)
            dd = await pg.evaluate("() => ({ mono: (document.querySelector('.detail-head223 .m223-56 .mtxt223')||{}).innerText||'', name: (document.querySelector('.detail-head223 h2')||{}).innerText||'', line: (document.querySelector('.detail-head223 p')||{}).innerText||'' })")
            chk('4 v224 상세 D(작업치료사) — 모노그램 OT · "작업치료사 선생님" · 작업치료·일상생활', dd['mono'].strip() == 'OT' and dd['name'] == '작업치료사 선생님' and '작업치료·일상생활' in dd['line'], dd)
            await ctx.close()

            # ── 5. bookable 메모리 주입 — 찾기 카드 → 상세 → booking/{id} ─────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            await pg.evaluate("""() => {
              window.__ttokttok.policy.insuranceActive = true;
              window.__ttPartnerSync.apply([{ id: 't-901', name: '김O', license: '물리치료사', field: '정형·통증', districts: ['고양시 일산동구'], days: ['월', '수'], verified: { license: 'verified', career: 'verified' }, insuranceChecked: true, bookable: true, career: '10년 이상' }]);
            }""")
            await pg.wait_for_timeout(500)
            b1 = await pg.evaluate("""() => { const c = document.querySelector('#teacherList .fcard223[data-id="live-t-901"]'); return { has: !!c, txt: c ? c.innerText.replace(/\\s+/g,' ') : '', badge: c ? (c.querySelector('.fbadge223')||{}).innerText||'' : '', heartDis: c ? !!c.querySelector('.fheart223[disabled]') : null, n: document.querySelectorAll('#teacherList .fcard223').length, mono: c ? (c.querySelector('.mtxt223')||{}).innerText||'' : '' }; }""")
            chk('5 v224 bookable 승인 1명(메모리) — 찾기 카드 5장 · "김O 선생님" · "예약 가능" 배지 · "첫 결제 시 40분 무료 평가 쿠폰 포함" · 찜 활성', b1['has'] and b1['n'] == 5 and '김O 선생님' in b1['txt'] and b1['badge'] == '예약 가능' and '첫 결제 시 40분 무료 평가 쿠폰 포함' in b1['txt'] and b1['heartDis'] is False, b1)
            await pg.click('#teacherList .fcard223[data-id="live-t-901"] .fmain223')
            await pg.wait_for_timeout(700)
            b2 = await pg.evaluate("() => ({ hash: location.hash, badge: (document.querySelector('.detail-head223 .badge223')||{}).innerText||'', mono: (document.querySelector('.detail-head223 .m223-56 .mtxt223')||{}).innerText||'' })")
            chk('5 v224 카드 클릭 → #/detail/live-t-901 · 배지 "예약 가능" · PT 모노그램', b2['hash'] == '#/detail/live-t-901' and b2['badge'] == '예약 가능' and b2['mono'].strip() == 'PT', b2)
            await pg.click('#fixed [data-act="book"]')
            await pg.wait_for_timeout(700)
            b3 = await pg.evaluate("() => ({ hash: location.hash, cal: !!document.getElementById('bookMcal'), bk: window.__ttokttok.state.booking || {}, partner: (document.querySelector('[data-bk-partner]')||{}).innerText||'', avatar: (document.querySelector('.teacher-mini .m223 .mtxt223')||{}).innerText||'' })")
            chk('5 v224 "이 선생님으로 시작하기" → #/booking/live-t-901 · 달력 · partnerId=live-t-901 · product=eval · 담당 선생님 "김O 선생님 · 물리치료사" · 예약 화면 아바타 PT 모노그램',
                b3['hash'] == '#/booking/live-t-901' and b3['cal'] and b3['bk'].get('partnerId') == 'live-t-901' and b3['bk'].get('product') == 'eval' and '김O 선생님' in b3['partner'] and b3['avatar'].strip() == 'PT',
                b3)
            await shot(pg, 'v224-07-booking-bookable-390.png')
            await ctx.close()

            # ── 6. 1280×800 홈 · 320×568 '아주 크게' 홈/찾기 ─────────────────
            ctx = await new_ctx(browser, 1280, 800)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            m1280 = await pg.evaluate("""() => { const scr=document.getElementById('scroll'); const copy=document.querySelector('.stage__copy'); const tb=document.getElementById('tabbar'); const b=tb.getBoundingClientRect(); const ph=document.querySelector('.phone').getBoundingClientRect(); return { copy: !!copy && getComputedStyle(copy).display !== 'none', phoneW: Math.round(ph.width), tab: { l: Math.round(b.left), r: Math.round(b.right), w: Math.round(b.width), bottom: Math.round(b.bottom) }, phone: { l: Math.round(ph.left), r: Math.round(ph.right), bottom: Math.round(ph.bottom) }, scroll: [scr.scrollWidth, scr.clientWidth], docW: document.documentElement.scrollWidth, vw: innerWidth, h1: (document.querySelector('.hello224 h1')||{}).innerText.replace(/\\s+/g,' ').trim() }; }""")
            chk('6 v224 1280×800 홈 — 좌측 소개 패널 · 폰 폭 ' + str(m1280['phoneW']) + 'px · 바닥 탭바가 폰 프레임 안에 밀착 · 가로 넘침 0 · h1 "' + m1280['h1'] + '" · 콘솔 오류 0',
                m1280['copy'] and m1280['phoneW'] <= 420 and m1280['scroll'][0] <= m1280['scroll'][1] and m1280['docW'] <= m1280['vw'] and not errs and
                m1280['tab']['l'] >= m1280['phone']['l'] and m1280['tab']['r'] <= m1280['phone']['r'] and abs(m1280['tab']['bottom'] - m1280['phone']['bottom']) <= 12,
                [m1280, errs[:2]])
            await shot(pg, 'v224-04-home-1280.png')
            await ctx.close()

            ctx = await new_ctx(browser, 320, 568, fs='lg')
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            lgh = await pg.evaluate("""() => { const scr=document.getElementById('scroll'); const inScrollX=(e)=>!!e.closest('#heroTrack, #findConds223, .region-chips, .chips, .search'); const over=[...document.querySelectorAll('#screen *')].filter(e=>{ if (inScrollX(e)) return false; const r=e.getBoundingClientRect(); if(!r.width||!r.height) return false; return r.right > innerWidth + 0.5 || r.left < -0.5;}).map(e=>(e.className&&e.className.baseVal!==undefined?e.className.baseVal:e.className||e.tagName)+':'+Math.round(e.getBoundingClientRect().right)).slice(0,4); const hc=document.querySelector('.hello224').getBoundingClientRect(); const ys=[...new Set([...document.querySelectorAll('.trust-chip214')].map(c=>Math.round(c.getBoundingClientRect().top)))]; return { scroll: [scr.scrollWidth, scr.clientWidth], over, ctaH: Math.round(document.querySelector('.hello-main209').getBoundingClientRect().height), qlinks: [...document.querySelectorAll('.qlink223')].map(q=>Math.round(q.getBoundingClientRect().height)), qsep: getComputedStyle(document.querySelector('.qsep223')).display, fontScale: document.documentElement.getAttribute('data-font-scale'), hello: [Math.round(hc.left), Math.round(hc.right)], trustRows: ys.length, chipH: Math.round(document.querySelector('#homeCouponChip224').getBoundingClientRect().height), tabH: Math.round(document.getElementById('tabbar').getBoundingClientRect().height) }; }""")
            chk('6 v224 320×568 "아주 크게" 홈 — 가로 넘침 0 · 스크롤W=클라W · 주 버튼 ' + str(lgh['ctaH']) + 'px(≥44) · 캡슐 칩 ' + str(lgh['chipH']) + 'px · 신뢰 칩 ' + str(lgh['trustRows']) + '줄 · 조용한 링크 세로(구분점 ' + lgh['qsep'] + ') · 탭바 ' + str(lgh['tabH']) + 'px · 콘솔 오류 0',
                lgh['fontScale'] == 'lg' and lgh['scroll'][0] <= lgh['scroll'][1] and not lgh['over'] and lgh['ctaH'] >= 44 and lgh['qsep'] == 'none' and all(h >= 44 for h in lgh['qlinks']) and lgh['trustRows'] <= 2 and not errs,
                [lgh, errs[:2]])
            await shot(pg, 'v224-05-home-320-lg.png')
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            lgf = await pg.evaluate("""() => { const scr=document.getElementById('scroll'); const inScrollX=(e)=>!!e.closest('#heroTrack, #findConds223, .region-chips, .chips, .search'); const over=[...document.querySelectorAll('#screen .fcard223 *, #screen .search')].filter(e=>{ if (inScrollX(e)) return false; const r=e.getBoundingClientRect(); if(!r.width||!r.height) return false; return r.right > innerWidth + 0.5 || r.left < -0.5;}).map(e=>(e.className||e.tagName)+':'+Math.round(e.getBoundingClientRect().right)).slice(0,4); return { scroll: [scr.scrollWidth, scr.clientWidth], over, n: document.querySelectorAll('#teacherList .fcard223').length, chips: document.querySelectorAll('.fchip223').length }; }""")
            chk('6 v224 320×568 "아주 크게" 찾기 — 가로 넘침 0 · 카드 4장 · 분야 칩 7개 · 콘솔 오류 0', lgf['scroll'][0] <= lgf['scroll'][1] and not lgf['over'] and lgf['n'] == 4 and lgf['chips'] == 7 and not errs, [lgf, errs[:2]])
            await shot(pg, 'v224-08-find-320-lg.png')
            await ctx.close()

            # ── 7. AA 대비 ≥ 4.5:1 (v224 새 요소 전수) ────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            hcon = {}
            for k, sel in [('chip', '#homeCouponChip224'), ('h1', '.hello224 h1'), ('sub', '#homeSub223'), ('cta', '.hello-main209'), ('trust', '.trust-chip214'),
                           ('cap_h2', '.hero-card.is-first .cap h2'), ('cap_p', '.hero-card.is-first .cap p'), ('hero_note', '.hero-note223'),
                           ('qlink', '.qlink223'), ('price_benefit', '.price-benefit222'), ('tab_active', '#tabbar .tab[aria-current="page"]'), ('tab_idle', '#tabbar .tab[data-tab="find"]')]:
                hcon[k] = await contrast(pg, sel)
            bad = {k: v for k, v in hcon.items() if not v.get('ratio') or v['ratio'] < 4.5}
            chk('7 v224 홈 새 요소 AA — ' + ' · '.join(k + ' ' + str(v.get('ratio')) for k, v in hcon.items()), not bad, bad or hcon)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            fcon = {}
            for k, sel in [('name', '.fname223'), ('badge', '.fbadge223.is-wait'), ('area', '.farea223'), ('intro', '.fintro223'), ('tag', '.ftag223'), ('coupon', '.fcoupon223'), ('chip', '.fchip223:not(.is-on)'), ('chip_on', '.fchip223.is-on')]:
                fcon[k] = await contrast(pg, sel)
            badf = {k: v for k, v in fcon.items() if not v.get('ratio') or v['ratio'] < 4.5}
            chk('7 v224 찾기 새 요소 AA — ' + ' · '.join(k + ' ' + str(v.get('ratio')) for k, v in fcon.items()), not badf, badf or fcon)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            dcon = {}
            for k, sel in [('mono', '.detail-head223 .mtxt223'), ('badge', '.detail-head223 .badge223'), ('line', '.detail-head223 p'), ('name', '.detail-head223 h2'), ('start', '#fixed .start-btn222 span'), ('coupon', '.detail-coupon222 b'), ('consult', '.detail-consult222')]:
                dcon[k] = await contrast(pg, sel)
            badd = {k: v for k, v in dcon.items() if not v.get('ratio') or v['ratio'] < 4.5}
            chk('7 v224 상세 새 요소 AA — ' + ' · '.join(k + ' ' + str(v.get('ratio')) for k, v in dcon.items()), not badd, badd or dcon)
            t44 = await pg.evaluate("""() => { const bad=[]; ['.detail-consult222', '.detail-head223 .m223-56'].forEach(s => document.querySelectorAll(s).forEach(e => { const r=e.getBoundingClientRect(); if (r.width < 44 || r.height < 44) bad.push([s, Math.round(r.width), Math.round(r.height)]); })); return bad; }""")
            chk('7 v224 상세 44px 터치 타깃 — 상담 보조 링크·모노그램', len(t44) == 0, t44)
            all_errs += errs
            await ctx.close()

            # ── 8. ops.html · demo.html 부팅 ────────────────────────────────
            for f in ('ops.html', 'demo.html'):
                ctx = await new_ctx(browser)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + f, wait_until='domcontentloaded')
                await pg.wait_for_timeout(1000)
                ver = await pg.evaluate("() => { const m = document.querySelector('meta[name=app-version]'); return m ? m.content : ''; }")
                body_len = await pg.evaluate("() => document.body.innerText.length")
                chk(f'8 {f} 부팅 — meta v224 · 콘솔/CSP 오류 0 · 본문 렌더(' + str(body_len) + '자)', ver == 'v224' and not errs and body_len > 50, [ver, errs[:3], body_len])
                all_errs += errs
                await ctx.close()

            await browser.close()
    finally:
        srv.terminate()
    fails = [r for r in results if not r[1]]
    print('\n===== v224 verify 결과: %d / %d =====' % (len(results) - len(fails), len(results)))
    if fails:
        print('FAIL:')
        for name, _, detail in fails:
            print('  ✗ ' + name + ' — ' + str(detail)[:300])
        sys.exit(1)
    print('전부 통과')

if __name__ == '__main__':
    asyncio.run(main())
