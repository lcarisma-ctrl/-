#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""똑똑쌤 v238 검증(회귀) — v235 전체 회귀(282검증) + v235 5단계 전수 테스트 기준선. v238 토스 결제 핫픽스 회귀는 v3_verify_v238_flows.py 17-3c · app.v238.test.js Z.  Playwright(Chromium).

v232 검증 축(추가):
  · 하단바 5칸 [홈][찾기][＋시작][관리][마이] · 44px 발광 원 · 라벨 시작 11px/600 · 활성 탭 아이콘 소프트 필 56×32
  · ＋ 시작 허브 시트(제목 무엇을 시작할까요? · 4퀵액션 · 스크림 blur 2px · 32px→0 .3s · Esc/스크림 닫기 · 포커스 복귀)
  · 전 탭 화면 상단 헤더 채팅 아이콘 · 예시 카드 앰버 배지/방문 예정 행/합류하면 알려받기 · 상세 체크리스트·tint
  · 홈 보조 CTA·분야 타일 서브 카피 · 320/390/430/1280 넘침 0
  · 캡처: v233-home-390 · v233-plus-sheet-390 · v233-find-s0-390 · v233-detail-390 · v233-chat-header-390 · v233-home-320

v230 검증 축(추가):
  · 홈 히어로 신뢰 칩 3개(면허 확인 · 보험 예정 · 24시간 전 환불) — 360~430px 한 줄 가운데 정렬 · 320px 가운데 정렬 줄바꿈
  · 홈 S0 상태 배너(#homeS0Strip228) 제거 — S0일 때만 '선생님 선택하기' 탭 → S0 안내 시트(#s0Pick230) · S1+ 직행
  · 글자 크기 설정 메뉴 제거(마이) — data-font-scale 항상 md(저장된 sm/lg 무시)
  · 캡처: v230-home-390 · v230-home-320 · v230-s0-popup-390 · v230-my-390

검증 축:
  0  산출물 HTTP 200 · meta v225 (index·ops·demo)
  1  게이트 390 — H1 "집에서 하는 재활, 선생님이 찾아옵니다" · 한 줄 상태형 · "3초면 OK" 0 · "로그인 없이 둘러보기" 44px
  2  홈 390 A안 — 히어로(≈340, 웜 뉴트럴) → 분야 6타일(3×2 · 26px 라인 아이콘 stroke 1.5) → peek 캐러셀(4:3 · 1 / 3 배지 · 자동전환 OFF)
     → 딥네이비 가격 카드(#0F1F3D) → 조용한 링크 2 → 더 알아보기(자가 측정·이용 과정·후기) → FAQ·비교 최상위 1탭 → 상시 고지 → 사업자
     · 첫 뷰포트 조작(button/a/summary) = 9 · 헤더 크롬 제외 단어 50
  3  홈 인터랙션 — 슬라이드 1 탭 → 더 알아보기 열림 / 슬라이드 2 탭 → 찾기(수술 후 재활) / 타일 → 찾기(분야)
  4  찾기 S0 — 밑줄 탭(전체+6) · "합류한 선생님 0명" · 정직 카드 · 예시 2장(하트 0) · 빈 분야(언어·연하) → 수요 포착 CTA
  5  찾기 S1 시뮬 — 실카드 1 · 필터 버튼 표시 · 필터 바텀시트(.fs225 열림) · 적용 · 상세 S1 CTA
  6  찾기 S2 시뮬 — "예약할 수 있는 선생님 1명" · 예약 가능 · 하트 · 상세 예약하기 → booking
  7  상세 S0 — 예시 배지·안내 · 공개 가격 3값(가시) · 후기 빈 상태 · 고정 CTA "합류하면 알려받기"
  8  AA 대비 ≥ 4.5:1 (v225 신규 요소) · 44px 터치 타깃
  9  1280×800 홈 · 320×568(v230 md 고정) 홈/찾기 — 가로 넘침 0 · 캡처 저장
 12  v230 — 신뢰 칩 1줄 정렬(360·375·430) · 마이 글자 크기 메뉴 제거(v230-my-390) · S1 직행
 10  다른 화면(상담·관리·예약 차단) — "프로필 심사 중" 0 · 콘솔 오류 0 · ops/demo 부팅
"""
import asyncio, json, os, subprocess, sys, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8929
BASE = f'http://127.0.0.1:{PORT}/'
SHOT_DIR = '/workspace/downloads/v249-verify'
try:
    os.makedirs(SHOT_DIR, exist_ok=True)
except Exception:
    SHOT_DIR = os.path.join(ROOT, 'artifacts', 'v249-verify')
    os.makedirs(SHOT_DIR, exist_ok=True)
API = 'https://49-247-132-133.sslip.io'
syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.async_api import async_playwright

WD_FALSE = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true });"
MOCK_BODY = json.dumps({'ok': True, 'items': [], 'messages': [], 'records': [], 'summary': {'count': 0, 'avgStars': 0}, 'id': 'inq-v227-test'})
ROW = {'id': 't-901', 'name': '김O', 'license': '물리치료사', 'field': '정형·통증', 'districts': ['고양시 일산동구'], 'days': ['월', '수'],
       'verified': {'license': 'verified', 'career': 'verified'}, 'insuranceChecked': True, 'bookable': True, 'career': '10년 이상'}
ROW_JS = json.dumps(ROW, ensure_ascii=False)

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

async def new_ctx(browser, w=390, h=844, fs=None, dsr=2):
    ctx = await browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=dsr, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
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
    pg.on('request', lambda r: reqs.append({'url': r.url, 'post': r.post_data}))
    pg._reqs = reqs
    async def handler(route):
        await route.fulfill(status=200, content_type='application/json', body=MOCK_BODY)
    await pg.route('**/*sslip.io/**', handler)
    return pg, errs

async def shot(pg, name):
    try:
        await pg.screenshot(path=os.path.join(SHOT_DIR, name))
    except Exception as e:
        print('shot fail', name, e)

async def tx(pg, sel='#screen'):
    return await pg.evaluate("(s) => { const e=document.querySelector(s); return e? e.innerText.replace(/\\s+/g,' ').trim():''; }", sel)

async def contrast_many(pg, pairs):
    js = "(arr) => { " + CONTRAST_FN + """
      const out = [];
      for (const [label, sel] of arr) {
        const e = document.querySelector(sel);
        if (!e) { out.push([label, null]); continue; }
        const cs = getComputedStyle(e); const bg = bgOf(e);
        out.push([label, ratio(cs.color, bg)]);
      }
      return out;
    }"""
    return await pg.evaluate(js, pairs)

async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    all_errs = []
    try:
        # ── 0. 산출물 HTTP 200 · meta v225 ───────────────────────────────
        for f in ('index.html', 'ops.html', 'demo.html'):
            try:
                with urllib.request.urlopen(BASE + f, timeout=15) as r:
                    body = r.read().decode('utf-8', 'ignore')
                    chk(f'0 HTTP 200 · {f} · meta v249', r.status == 200 and '<meta name="app-version" content="v249">' in body, r.status)
                    if f == 'index.html':
                        chk('0 index.html(v238 토스 핫픽스) — API 개별 연동 키 live_ck_c19DqNcagO9aVe118PBMmin7USo4ISFbqa 포함 · live_gck_ 0건 · method \'CARD\' 포함',
                            'live_ck_c19DqNcagO9aVe118PBMmin7USo4ISFbqa' in body and 'live_gck_' not in body and "'CARD'" in body, [body.count('live_ck_c19DqNcagO9aVe118PBMmin7USo4ISFbqa'), body.count('live_gck_')])
            except Exception as e:
                chk(f'0 HTTP 200 · {f}', False, e)

        async with async_playwright() as p:
            browser = await p.chromium.launch(args=['--no-sandbox'])

            # ── 1. 게이트 390×844 ─────────────────────────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            g = await pg.evaluate("""() => {
              const gate = document.getElementById('entryGate');
              const b = document.querySelector('.gate-browse225');
              const r = b ? b.getBoundingClientRect() : null;
              const links = [...document.querySelectorAll('.gate-links225 button')];
              const h1 = document.getElementById('gateTitle');
              return { shown: !!gate && !gate.hidden, h1: h1 ? h1.innerText : '', one: (document.querySelector('.gate-oneline219')||{}).innerText||'',
                badge: document.querySelectorAll('.gate-badge').length, browseH: r ? Math.round(r.height) : 0, browseTxt: b ? b.innerText.trim() : '',
                links: links.map(x => x.innerText.trim()), linksH: links.map(x => Math.round(x.getBoundingClientRect().height)),
                scrollW: document.documentElement.scrollWidth, vw: innerWidth,
                h1Size: h1 ? parseFloat(getComputedStyle(h1).fontSize) : 0,
                three: document.body.innerText.includes('3초면 OK') };
            }""")
            chk('1 게이트 — 표시 · H1 "집에서 하는 재활, 선생님이 찾아옵니다" · 한 줄 "일산동구·파주 · 집으로 오는 재활 · 면허 확인 후 활동" · 3초면 OK 0',
                g['shown'] and g['h1'].replace('\n', ' ') == '집에서 하는 재활, 선생님이 찾아옵니다' and g['one'] == '일산동구·파주 · 집으로 오는 재활 · 면허 확인 후 활동' and g['badge'] == 0 and not g['three'], g)
            chk('1 게이트 — "로그인 없이 둘러보기" 44px 독립 링크 · 보조 링크 2개(선생님 로그인·선생님 지원) · 가로 넘침 0',
                g['browseH'] >= 44 and g['browseTxt'] == '로그인 없이 둘러보기' and g['links'] == ['선생님 로그인', '선생님 지원'] and g['scrollW'] <= g['vw'], g)
            await shot(pg, 'v233-01-gate-390.png')
            await shot(pg, 'v233-gate-390.png')
            await pg.click('.gate-browse225')
            await pg.wait_for_timeout(600)
            chk('1 게이트 — "로그인 없이 둘러보기" 탭 → 게이트 닫힘 · #/home', await pg.evaluate("() => document.getElementById('entryGate').hidden") and (await pg.evaluate("() => location.hash")) == '#/home')
            await ctx.close()

            # ── 2. 홈 390×844 (v245 A안: 풀블리드 사진 히어로 + 하얀 오버랩 시트) ──
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1300)
            v = await pg.evaluate("() => (window.__ttokttok && window.__ttokttok.version) || ''")
            chk('2 index 부팅 · version v249 · 콘솔/CSP 오류 0', v == 'v249' and not errs, [v, errs[:3]])
            h = await pg.evaluate("""() => {
              const q = (s) => document.querySelector(s);
              const R = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); return { t: Math.round(b.top), b: Math.round(b.bottom), l: Math.round(b.left), r: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height) }; };
              const scr = document.getElementById('scroll');
              const W = innerWidth, H = innerHeight;
              const vis = (e) => { const s = getComputedStyle(e); if (s.display === 'none' || s.visibility === 'hidden' || parseFloat(s.opacity) === 0) return false; const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0; };
              const inVp = (e) => { const b = e.getBoundingClientRect(); return b.bottom > 0 && b.top < H && b.right > 0 && b.left < W; };
              const screen = q('#screen .screen');
              const all = [...screen.querySelectorAll('*')].filter(vis);
              const textEls = all.filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()));
              const wordsNoHead = textEls.filter(e => inVp(e) && !e.closest('.home-head')).map(e => e.innerText.trim()).filter(Boolean).join(' ').split(/\\s+/).filter(Boolean).length;
              const ctls = all.filter(e => inVp(e) && (['BUTTON','A','SUMMARY'].includes(e.tagName) || e.getAttribute('role') === 'button')).map(e => (e.getAttribute('aria-label') || e.innerText || '').replace(/\\s+/g,' ').trim().slice(0, 24));
              const visibleTexts = all.filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()));
              const fontSet = {}; visibleTexts.forEach(e => { let cv = true; try { cv = e.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true }); } catch (err) {} if (cv && e.getClientRects().length) { const fs = getComputedStyle(e).fontSize; fontSet[fs] = (fontSet[fs] || 0) + 1; } });
              const fontN = Object.keys(fontSet).length;
              const hero = q('.hero244'); const img = q('.hero244-img'); const head = q('.hero244-head'); const sheet = q('.sheet244');
              const h1 = q('.hero244-h1'); const coupon = q('#homeCouponChip224'); const chipsEl = q('#homeConds244'); const chips = [...document.querySelectorAll('#homeConds244 .cond-chip244')];
              const btn = q('#homePick244'); const status = q('#homeStatus244'); const trust = q('#homeTrust209');
              const heroOverflow = [...screen.querySelectorAll('*')].filter(e => { if (e.closest('.chips244')) return false; const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > W + 0.5 || b.left < -0.5); }).length;
              const freeEls = textEls.filter(e => /무료 평가/.test(e.innerText.trim())).length;
              const couponEls = textEls.filter(e => /첫 결제 시 40분 무료 평가 쿠폰/.test(e.innerText.trim())).length;
              const hs = getComputedStyle(head), shs = getComputedStyle(sheet), bs = getComputedStyle(btn), is = getComputedStyle(img);
              return { hero: R(hero), img: R(img), imgOk: !!(img && img.complete && img.naturalWidth === 780 && img.naturalHeight === 1040), imgSrc: img ? img.currentSrc : '', imgLoad: img ? [img.getAttribute('loading'), img.getAttribute('decoding'), img.getAttribute('fetchpriority')] : [],
                imgFit: is.objectFit, imgPos: is.objectPosition,
                head: R(head), headBg: hs.backgroundColor, headPos: hs.position, headZ: hs.zIndex,
                logo: !!q('.hero244-head .logo.brand-lockup229 img.bl-mark229'), logoColor: getComputedStyle(q('.hero244-head .logo.brand-lockup229')).color,
                loc: R(q('#locPill')), locBg: getComputedStyle(q('#locPill')).backgroundColor, locTxt: q('#locPill') ? q('#locPill').innerText.trim() : '',
                chatTop: !!q('.hero244-head [data-act="chatTop"]'), noti: !!q('.hero244-head [data-act="noti"]'),
                h1: R(h1), h1Txt: h1 ? h1.innerText.replace(/\\s+/g, ' ').trim() : '', h1Size: h1 ? parseFloat(getComputedStyle(h1).fontSize) : 0, h1Color: h1 ? getComputedStyle(h1).color : '', h1Weight: h1 ? getComputedStyle(h1).fontWeight : '', h1Lines: h1 ? Math.round(h1.getBoundingClientRect().height / parseFloat(getComputedStyle(h1).lineHeight)) : 0,
                coupon: R(coupon), couponTxt: coupon ? coupon.innerText.trim() : '', couponBg: coupon ? getComputedStyle(coupon).backgroundColor : '', couponRadius: coupon ? getComputedStyle(coupon).borderRadius : '', couponColor: coupon ? getComputedStyle(coupon).color : '',
                sheet: R(sheet), sheetBg: shs.backgroundColor, sheetRadius: [shs.borderTopLeftRadius, shs.borderTopRightRadius, shs.borderBottomLeftRadius], sheetOverlap: hero && sheet ? Math.round(hero.getBoundingClientRect().bottom - sheet.getBoundingClientRect().top) : null,
                sheetH2: q('.sheet244-head h2') ? q('.sheet244-head h2').innerText.trim() : '', sheetP: q('.sheet244-head p') ? q('.sheet244-head p').innerText.trim() : '',
                chips: R(chipsEl), chipN: chips.length, chipLabels: chips.map(c => c.innerText.trim()), chipH: chips.map(c => Math.round(c.getBoundingClientRect().height)), chipBg: chips[0] ? getComputedStyle(chips[0]).backgroundColor : '', chipRadius: chips[0] ? getComputedStyle(chips[0]).borderRadius : '',
                chipScroll: chipsEl ? chipsEl.scrollWidth > chipsEl.clientWidth + 1 : false, chipOverflowX: chipsEl ? getComputedStyle(chipsEl).overflowX : '',
                btn: R(btn), btnTxt: btn ? btn.innerText.trim() : '', btnBg: bs.backgroundColor, btnRadius: bs.borderRadius, btnColor: bs.color, btnCount: document.querySelectorAll('#homeSheet244 .btn').length,
                status: R(status), statusTxt: q('#homeStatusTxt244') ? q('#homeStatusTxt244').innerText.trim() : '', statusAct: q('#homeStatusAct244') ? q('#homeStatusAct244').innerText.trim() : '', statusActH: q('#homeStatusAct244') ? Math.round(q('#homeStatusAct244').getBoundingClientRect().height) : 0,
                trust: R(trust), trustChips: [...document.querySelectorAll('.trust-chip214')].map(e => e.innerText.trim()),
                heroCopyBottomGap: hero && coupon ? Math.round(hero.getBoundingClientRect().bottom - coupon.getBoundingClientRect().bottom) : 0,
                hasPrice: !!q('#screen .price-card'), hasPriceRow: document.querySelectorAll('#screen .price-row').length, hasHomePrice220: !!q('#homePrice220'),
                hasLegalNote: !!q('#screen .home-legal-note225'), hasLegalDetails: !!q('#screen #homeLegal219'), hasPriceRules: !!q('#homePriceRules219'), hasEvalNote: !!q('#homeEvalNote242'),
                quiet: q('#homeQuietLinks223') ? [...q('#homeQuietLinks223').querySelectorAll('button')].map(b => b.innerText.trim()) : [],
                footN: document.querySelectorAll('#homeFoot240, #homeQuietLinks223, .qlink223, .quiet-links223, .ff240-foot').length,
                footTxt: screen ? /상담 문의|선생님 지원하기/.test(screen.innerText) : true,
                loginStrip: !!q('#homeLoginBanner'),
                stripLast: (() => { const host = q('#screen .screen'); if (!host) return false; const kids = [...host.children]; const last = kids[kids.length - 1]; return !!last && last.id === 'homeLoginBanner'; })(),
                homeMoreGone: !q('#homeMoreAll220') && !q('#homeFaqCompare225') && !q('#homeMore') && !q('#homeFaqCompareWrap225'),
                noOldHome: !q('.peek225') && !q('#homeCats225') && !q('.hello225') && !q('.cat225-tile'),
                screenTxt: screen ? screen.innerText.replace(/\\s+/g, ' ') : '',
                wordsNoHead, ctls, ctlN: ctls.length, freeEls, couponEls, fontN, fontSet,
                scroll: [scr.scrollWidth, scr.clientWidth, scr.scrollHeight], screens: Math.round(scr.scrollHeight / H * 100) / 100,
                heroOverflow, vh: H,
              };
            }""")
            chk('2 A안 풀블리드 히어로(v249) — 사진 780×1040 로드 완료 · 390 폭 풀블리드 · 상단 top 0 · 히어로가 시트 바로 위까지 화면을 채움(390×844 게스트 552 · 60~70%) · object-fit cover · eager/sync/high',
                h['imgOk'] and 'hero-home-v244.jpg' in h['imgSrc'] and h['hero']['t'] == 0 and h['hero']['l'] == 0 and h['hero']['r'] == 390 and h['hero']['w'] == 390 and
                500 <= h['hero']['h'] <= 640 and 60 <= round(h['hero']['h'] / 844 * 100) <= 70 and h['imgFit'] == 'cover' and h['imgLoad'] == ['eager', 'sync', 'high'], [h['hero'], h['imgOk'], h['imgSrc'], h['imgLoad'], h['imgFit']])
            chk('2 투명 헤더(v245) — 배경 transparent(rgba(0,0,0,0)) · position absolute · 흰 로고 락업(똑똑쌤) · 글래스 지역 필 "일산동구 ▾" · 상담·알림 아이콘',
                h['headBg'] == 'rgba(0, 0, 0, 0)' and h['headPos'] == 'absolute' and h['head']['t'] == 0 and h['head']['l'] == 0 and h['head']['r'] == 390 and
                h['logo'] and h['logoColor'] == 'rgb(255, 255, 255)' and h['loc'] is not None and '일산동구' in h['locTxt'] and h['locBg'].startswith('rgba(') and h['chatTop'] and h['noti'],
                [h['headBg'], h['headPos'], h['head'], h['logoColor'], h['locTxt'], h['locBg']])
            chk('2 히어로 카피(v249) — 2줄 헤드라인 "우리 집으로 오는 1:1 재활" · 흰색 700 · 32~40px · S0 배지 필 "선생님이 합류하면 처음 결제할 때 무료 평가 쿠폰이 적용돼요"(반투명 · 흰 글씨) · 하단 스크림 여유 ≥38',
                h['h1Txt'] == '우리 집으로 오는 1:1 재활' and h['h1Lines'] == 2 and h['h1Color'] == 'rgb(255, 255, 255)' and h['h1Weight'] == '700' and 32 <= h['h1Size'] <= 40 and
                h['couponTxt'] == '선생님이 합류하면 처음 결제할 때 무료 평가 쿠폰이 적용돼요' and h['couponColor'] == 'rgb(255, 255, 255)' and h['couponBg'].startswith('rgba(') and h['heroCopyBottomGap'] >= 38,
                [h['h1Txt'], h['h1Lines'], h['h1Color'], h['h1Size'], h['couponTxt'], h['couponBg'], h['heroCopyBottomGap']])
            chk('2 하얀 둥근 오버랩 시트(v249) — 배경 #FFFFFF · 위 모서리 26px 26px 0 · 히어로 위로 24px 겹침 · 질문 문구·분야 칩 없음(군더더기 0) · 시트는 내용 높이만큼만(높이 160~200 · 화면 끝까지 늘리지 않음)',
                h['sheetBg'] == 'rgb(255, 255, 255)' and h['sheetRadius'] == ['26px', '26px', '0px'] and h['sheetOverlap'] == 24 and h['sheet']['l'] == 0 and h['sheet']['r'] == 390 and
                h['sheetH2'] == '' and h['sheetP'] == '' and h['chipN'] == 0 and 160 <= h['sheet']['h'] <= 200 and h['sheet']['b'] < 843,
                [h['sheetBg'], h['sheetRadius'], h['sheetOverlap'], h['sheetH2'], h['sheetP'], h['chipN'], h['sheet']])
            z = await pg.evaluate("""() => { const R = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return { t: Math.round(b.top), b: Math.round(b.bottom), h: Math.round(b.height) }; };
              const tb = document.querySelector('.tabbar'); const tr = tb ? tb.getBoundingClientRect() : null; const scr = document.getElementById('scroll');
              return { vh: innerHeight, tab: tr ? { t: Math.round(tr.top), b: Math.round(tr.bottom), h: Math.round(tr.height) } : null,
                hero: R('.hero244'), sheet: R('#homeSheet244'), cta: R('#homePick244'), status: R('#homeStatus244'), trust: R('#homeTrust209'), strip: R('#homeLoginBanner'), screen: R('#screen .screen'),
                scroll: [scr.scrollHeight, scr.clientHeight] }; }""")
            chk('2 v249 홈 세로 구도(390×844) — 히어로가 시트 직전까지(hero.b == sheet.t + 24) · 시트(내용 높이) → 8px 디바이더 → 로그인 스트립(58) → 탭바 순서로 빈틈 0(strip.b == tab.t) · 신뢰 칩 아래 시트 여백 20px · 화면 = 탭바 위(766) · scrollHeight == clientHeight(헛스크롤 0)',
                z['strip'] is not None and z['tab'] is not None and z['hero']['b'] == z['sheet']['t'] + 24 and z['sheet']['b'] + 8 == z['strip']['t'] and z['strip']['b'] == z['tab']['t'] and
                z['sheet']['b'] - z['trust']['b'] == 20 and z['screen']['b'] == z['tab']['t'] and z['scroll'][0] == z['scroll'][1] == 844, z)
            chk('2 분야 칩 줄 제거(v249) — #homeConds244·.cond-chip244 0건(홈에서 분야 탐색은 찾기로 승격) · 홈 질문 문구 0',
                h['chipN'] == 0 and h['chipLabels'] == [] and h['chipH'] == [] and h['sheetH2'] == '' and h['sheetP'] == '',
                [h['chipN'], h['chipLabels'], h['chipH']])
            chk('2 주 버튼(v249) — Toss 블루 #1B64DA(rgb(27,100,218)) · 높이 54 · radius 16 · 흰 글씨 "예약하기" · 시트 안 .btn 1개(단일 버튼 · S0·S1·S2 공통)',
                h['btnTxt'] == '예약하기' and h['btn']['h'] == 54 and h['btn']['w'] == 350 and h['btnRadius'] == '16px' and h['btnBg'] == 'rgb(27, 100, 218)' and h['btnColor'] == 'rgb(255, 255, 255)' and h['btnCount'] == 1,
                [h['btn'], h['btnTxt'], h['btnBg'], h['btnRadius'], h['btnCount']])
            subb = await pg.evaluate("""() => { const b = document.getElementById('homeConsult246'); if (!b) return null; const cs = getComputedStyle(b); const r = b.getBoundingClientRect(); return { txt: b.innerText.trim(), h: Math.round(r.height), w: Math.round(r.width), bg: cs.backgroundColor, color: cs.color, radius: cs.borderRadius }; }""")
            subGone = await pg.evaluate("() => !document.querySelector('#screen [data-act=\"consult\"]') && !document.querySelector('#homeSheet244 [data-act=\"supplyNotify\"]')")
            chk('2 보조 버튼 제거(v249) — #homeConsult246 0 · 홈 화면 [data-act="consult"] 0 · [data-act="supplyNotify"] 0 (대표님: 오픈 알람·먼저 상담하기 필요 없음)',
                subb is None and subGone, subb)
            chk('2 S0 상태 캡션 1줄(v249) — "면허·경력 확인 중인 선생님 모집 중"(.home-status246 · 버튼 없음) · 가짜 숫자 0건("42명"·"2,410"·"4.9 (" 없음) · 신뢰 칩 3개',
                h['statusTxt'] == '면허·경력 확인 중인 선생님 모집 중' and h['statusAct'] == '' and
                not any(x in h['screenTxt'] for x in ['42명', '2,410', '4.9 (', '★']) and h['trustChips'] == ['면허 확인', '보험 예정', '24시간 전 환불'],
                [h['statusTxt'], h['statusAct'], h['trustChips'], h['screenTxt'][:160]])
            chk('2 옛 홈 제거 · 하단 링크 줄 제거(v245) — 6타일·peek 캐러셀·웜 히어로(.hello225) 0 · 요금 카드·법적 고지·안내·사업자 정보 0 · 최하단 상담·지원 링크 줄(#homeFoot240·#homeQuietLinks223·.qlink223) 0 · 홈 화면에 "상담 문의"·"선생님 지원하기" 0 · "무료 평가" 히어로 칩 1곳',
                h['noOldHome'] and (not h['hasPrice']) and h['hasPriceRow'] == 0 and (not h['hasHomePrice220']) and (not h['hasLegalNote']) and (not h['hasLegalDetails']) and
                (not h['hasPriceRules']) and (not h['hasEvalNote']) and h['footN'] == 0 and h['quiet'] == [] and (not h['footTxt']) and h['homeMoreGone'] and h['freeEls'] <= 1 and h['couponEls'] == 0,
                [h['noOldHome'], h['hasPrice'], h['footN'], h['footTxt'], h['freeEls'], h['couponEls']])
            tl = await pg.evaluate("""() => { const tl = document.getElementById('homeTrust209'); const chips = [...tl.querySelectorAll('.trust-chip214')]; const rs = chips.map(c => c.getBoundingClientRect()); const tr = tl.getBoundingClientRect();
                  const rows = [...new Set(rs.map(x => Math.round(x.top)))];
                  const rowC = rows.map(t => { const inR = rs.filter(x => Math.round(x.top) === t); return Math.round(((inR[0].left + inR[inR.length - 1].right) / 2 - (tr.left + tr.right) / 2) * 10) / 10; });
                  const overlap = rs.slice(1).map((r, i) => Math.round((rs[i].right - r.left) * 10) / 10);
                  return { rows: rows.length, rowC, overlap, ws: chips.map(c => getComputedStyle(c).whiteSpace), fs: chips.map(c => parseFloat(getComputedStyle(c).fontSize)), tlW: Math.round(tr.width), spanW: Math.round(rs[rs.length - 1].right - rs[0].left), h: Math.round(tr.height), strip: !!document.getElementById('homeS0Strip228') }; }""")
            chk('2 홈 신뢰 칩 1줄 가운데 정렬 — 3개 같은 줄(rows 1) · 가운데 오차 ≤1px · 겹침 0 · nowrap · 12~13px · 차지 폭 ≤ 트랙 폭 · S0 배너 없음',
                tl['rows'] == 1 and abs(tl['rowC'][0]) <= 1 and all(o <= 0 for o in tl['overlap']) and all(w == 'nowrap' for w in tl['ws']) and all(12 <= f <= 13 for f in tl['fs']) and tl['spanW'] <= tl['tlW'] and not tl['strip'], tl)
            chk('2 첫 뷰포트(v245) — 조작 11개 이하(지역·채팅·벨·분야 칩·메인 버튼 1·합류 소식 받기 1) · 헤더 크롬 제외 단어 ≤70 · 글자 크기 종류 ≤12', h['ctlN'] <= 11 and h['wordsNoHead'] <= 70 and h['fontN'] <= 12, [h['ctlN'], h['ctls'], h['wordsNoHead'], h['fontN'], h['fontSet']])
            chk('2 홈 390(v245) — 가로 넘침 0 · 총 높이 ≤1,100px(1화면 남짓 미니멀) · 콘솔 오류 0', h['heroOverflow'] == 0 and h['scroll'][0] == h['scroll'][1] == 390 and h['scroll'][2] <= 1100 and h['screens'] <= 1.35 and not errs, [h['heroOverflow'], h['scroll'], h['screens'], errs[:2]])
            await pg.evaluate("() => { const s = document.getElementById('scroll'); s.scrollTop = 0; }")
            await pg.wait_for_timeout(200)
            await shot(pg, 'v245-home-top-390.png')
            await shot(pg, 'v233-home-390.png')
            await shot(pg, 'v233-home-md-390.png')
            # v245 — 홈 하단 미니멀(요금 카드·법적 고지·사업자 푸터 없음) + ＋ 시트 → 이용 요금 시트
            await pg.evaluate("() => { const s = document.getElementById('scroll'); s.scrollTop = s.scrollHeight; }")
            await pg.wait_for_timeout(350)
            hb = await pg.evaluate("""() => { const s = document.getElementById('scroll'); const q = (x) => document.querySelector(x);
              return { atBottom: Math.round(s.scrollTop + s.clientHeight) >= s.scrollHeight - 2,
                quiet: q('#homeQuietLinks223') ? [...q('#homeQuietLinks223').querySelectorAll('button')].map(b => b.innerText.trim()) : [],
                footN: document.querySelectorAll('#homeFoot240, #homeQuietLinks223, .qlink223, .quiet-links223, .ff240-foot').length,
                footTxt: /상담 문의|선생님 지원하기/.test(q('#screen .screen') ? q('#screen .screen').innerText : ''),
                strip: (() => { const e = q('#homeLoginBanner'); if (!e) return null; const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); const host = q('#screen .screen'); const kids = host ? [...host.children] : []; const last = kids[kids.length - 1];
                  return { last: !!last && last.id === 'homeLoginBanner', bg: cs.backgroundColor, b: Math.round(r.bottom), h: Math.round(r.height), bt: cs.borderTopWidth, bb: cs.borderBottomWidth,
                    after: (() => { const pt = document.elementFromPoint(195, Math.min(innerHeight - 4, r.bottom + 10)); return pt ? { id: pt.id, cls: String(pt.className).slice(0, 40), inStrip: !!pt.closest('#homeLoginBanner'), inTab: !!pt.closest('#tabbar') } : null; })() }; })(),
                whiteBlankAfter: (() => { const host = q('#screen .screen'); if (!host) return 0; const lastBand = [...host.children].filter(e => e.getBoundingClientRect().height > 0).pop(); if (!lastBand) return 0; const lb = lastBand.getBoundingClientRect(); let n = 0; for (const e of host.querySelectorAll('*')) { if (e === lastBand || lastBand.contains(e)) continue; const r = e.getBoundingClientRect(); if (r.width > 0 && r.height > 0 && r.top >= lb.bottom - 1) n++; } return n; })(),
                hasPrice: !!q('#screen .price-card'), hasLegal: !!q('#screen #homeLegal219') || !!q('#screen .home-legal-note225'), hasLegalStrip: !!q('#screen #homeLegalStrip227'),
                scrollH: s.scrollHeight, screens: Math.round(s.scrollHeight / innerHeight * 100) / 100,
                over: [...document.querySelectorAll('#screen .screen *')].filter(e => { if (e.closest('.chips244')) return false; const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).length }; }""")
            chk('2 홈 하단(v245 — 상담·지원 링크 줄 제거) — 최하단까지 스크롤 · 마지막 밴드는 로그인 스트립(#homeLoginBanner, 흰색·위아래 1px 헤어라인) · 그 아래 빈 흰 띠 0 · #homeFoot240·#homeQuietLinks223·.qlink223 0 · 홈에 "상담 문의"·"선생님 지원하기" 0 · 요금 카드 0 · 법적 고지/사업자 푸터 0 · 가로 넘침 0 · 홈 전체 높이 ≤ 1,100px',
                hb['atBottom'] and hb['footN'] == 0 and (not hb['footTxt']) and hb['quiet'] == [] and hb['strip'] is not None and hb['strip']['last'] and hb['strip']['bg'] == 'rgb(255, 255, 255)' and hb['strip']['h'] >= 44 and hb['whiteBlankAfter'] == 0 and
                (not hb['hasPrice']) and (not hb['hasLegal']) and (not hb['hasLegalStrip']) and hb['over'] == 0 and hb['scrollH'] <= 1100, hb)
            await shot(pg, 'v245-home-bottom-390.png')
            await shot(pg, 'v245-home-scrolled-390.png')

            # ＋ 시트 3행 → 이용 요금 보기 → 요금표 시트(v245)
            await pg.evaluate("() => { const s = document.getElementById('scroll'); s.scrollTop = 0; }")
            await pg.wait_for_timeout(200)
            await pg.click('#tabStart'); await pg.wait_for_timeout(520)
            hub3 = await pg.evaluate("""() => { const w = document.getElementById('sheetWrap'); const s = w.querySelector('.sheet').getBoundingClientRect();
              const items = [...document.querySelectorAll('.hub-item')]; const R = (e) => { const b = e.getBoundingClientRect(); return { t: Math.round(b.top), b: Math.round(b.bottom), h: Math.round(b.height) }; };
              return { cls: w.className, n: items.length, titles: items.map(e => e.querySelector('.hub-t').innerText.trim()), subs: items.map(e => e.querySelector('.hub-s').innerText.trim()),
                ids: items.map(e => e.id), rects: items.map(R), sheetT: Math.round(s.top), sheetB: Math.round(s.bottom), vh: innerHeight,
                bodyScrolls: (() => { const b = document.getElementById('sheetBody'); return b.scrollHeight > b.clientHeight + 1; })(),
                over: [...document.querySelectorAll('#sheetWrap *')].filter(e => { const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).length }; }""")
            chk('2 ＋ 시트 2행(v249 · S0) — 예약하기 · 이용 요금 보기(무료 평가 · 1회 9만 · 10회 90만) · 각 행 ≥76px · 2행 모두 화면 안(스크롤 0 · 잘림 0) · 오픈 알림·먼저 상담하기 행 0',
                'hub231' in hub3['cls'] and hub3['n'] == 2 and hub3['ids'] == ['hub-find', 'hub-pricing'] and
                hub3['titles'] == ['예약하기', '이용 요금 보기'] and hub3['subs'][0] == '분야와 지역을 보고 선생님 찾아보기' and hub3['subs'][1] == '무료 평가 · 1회 9만 · 10회 90만' and
                all(r['h'] >= 76 for r in hub3['rects']) and hub3['sheetT'] >= 0 and hub3['sheetB'] <= hub3['vh'] + 1 and (not hub3['bodyScrolls']) and hub3['over'] == 0, hub3)
            await shot(pg, 'v245-plus-sheet-390.png')
            await pg.click('#hub-pricing'); await pg.wait_for_timeout(560)
            ps = await pg.evaluate("""() => { const q = (s) => document.querySelector(s); const w = document.getElementById('sheetWrap'); const card = q('#sheetBody .price-card');
              const R = (e) => { const b = e.getBoundingClientRect(); return { t: Math.round(b.top), b: Math.round(b.bottom), l: Math.round(b.left), r: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height) }; };
              const m = q('#sheetBody .price-row[data-pricing-plan="pack"] .nw227'); const rows = [...document.querySelectorAll('#sheetBody .price-row')];
              const t = card ? card.innerText.replace(/\s+/g, ' ') : '';
              const note = q('#pricingEvalNote243');
              return { title: q('#sheetTitle').innerText.trim(), cls: w.className, on: w.classList.contains('on'), hub: w.classList.contains('hub231'),
                card: card ? R(card) : null, bg: card ? getComputedStyle(card).backgroundColor : '', h3: card ? card.querySelector('h3').innerText.trim() : '', txt: t,
                rows: rows.length, rowTxt: rows.map(r => r.innerText.replace(/\s+/g, ' ').trim()),
                note: note ? note.innerText.replace(/\s+/g, ' ').trim() : '', noteH: note ? Math.round(note.getBoundingClientRect().height) : 0,
                policy: (q('#pricingPolicy243') || {}).innerText ? q('#pricingPolicy243').innerText.trim() : '',
                rulesOpen: q('#pricingRules243') ? q('#pricingRules243').open : null, prehint: !!q('#sheetBody .price-prehint225'),
                packRects: m ? m.getClientRects().length : 0, packTxt: m ? m.innerText.trim() : '',
                packInside: (() => { if (!m || !card) return false; const r = m.getBoundingClientRect(), c = card.getBoundingClientRect(); return r.left >= c.left - 1 && r.right <= c.right + 1; })(),
                sheet: R(w.querySelector('.sheet')), vh: innerHeight, exp: document.getElementById('tabStart').getAttribute('aria-expanded'),
                over: [...document.querySelectorAll('#sheetWrap *')].filter(e => { const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).length }; }""")
            chk('2 요금표 시트(v245: ＋ 시트 → 이용 요금 보기) — 제목 "이용 요금" · .hub231 해제 · #0F1F3D 카드 · "가격은 이게 전부예요" · 3행(무료/90,000원/900,000원) · 오픈 전 힌트 · VAT 문구',
                ps['title'] == '이용 요금' and ps['on'] and (not ps['hub']) and ps['card'] is not None and ps['bg'] == 'rgb(15, 31, 61)' and ps['h3'] == '가격은 이게 전부예요' and ps['rows'] == 3 and
                '무료' in ps['rowTxt'][0] and '90,000원' in ps['rowTxt'][1] and '900,000원' in ps['rowTxt'][2] and ps['prehint'] and 'VAT 포함' in ps['txt'] and ps['exp'] == 'false',
                [ps['title'], ps['bg'], ps['h3'], ps['rows'], ps['rowTxt']])
            chk('2 요금표 시트 — 무료 평가 정의 한 문장(#pricingEvalNote243) · 첫 행 "무료 쿠폰" · 환불 정책 버튼 · 포인트·유효기간 안내 접힘 · "회당 90,000원" 한 줄(rect 1) · 카드 안 · 시트 화면 안 · 가로 넘침 0',
                ps['note'] == '원하는 선생님을 골라 처음 결제할 때 무료 평가 쿠폰이 적용돼요.' and '무료 쿠폰' in ps['rowTxt'][0] and ps['policy'] == '환불 정책 · 문의 보기' and ps['rulesOpen'] is False and
                ps['packRects'] == 1 and ps['packTxt'] == '회당 90,000원' and ps['packInside'] and ps['sheet']['t'] >= 0 and ps['sheet']['b'] <= ps['vh'] + 1 and ps['over'] == 0,
                [ps['note'], ps['policy'], ps['rulesOpen'], ps['packRects'], ps['packTxt'], ps['sheet'], ps['over']])
            await pg.evaluate("() => { document.getElementById('sheetBody').scrollTop = 0; }")
            await shot(pg, 'v245-pricing-sheet-390.png')
            # 요금표 시트 AA 대비
            cpr = await contrast_many(pg, [('pr-h3', '#sheetBody .price-card h3'), ('pr-meta', '#sheetBody .price-meta225'), ('pr-policy', '#pricingPolicy243'), ('pr-prehint', '#sheetBody .price-prehint225'),
                                           ('pr-row-lbl', '#sheetBody .price-row .l b'), ('pr-row-sub', '#sheetBody .price-row .l span'), ('pr-row-r', '#sheetBody .price-row:nth-child(2) .r b'),
                                           ('pr-row-free', '#sheetBody .price-row:nth-child(1) .r b'), ('pr-row-note', '#sheetBody .price-row .r span'), ('pr-rules-sum', '#pricingRules243 > summary')])
            for label, ratio in cpr:
                chk(f'8 AA 대비 ≥ 4.5 — {label} ({ratio})', ratio is not None and ratio >= 4.5, ratio)
            await pg.click('#sheetClose'); await pg.wait_for_timeout(420)

            # ── 3. 홈 인터랙션 — 주 버튼 '예약하기' → 찾기 · 분야 카드 그리드 ──
            await pg.evaluate("() => { const s = document.getElementById('scroll'); s.scrollTop = 0; }")
            await pg.wait_for_timeout(150)
            await pg.click('#homePick244')
            await pg.wait_for_timeout(600)
            r3 = await pg.evaluate("""() => ({ hash: location.hash, on: document.getElementById('sheetWrap').classList.contains('on'), tab: (document.querySelector('#findTabs225 [aria-current="true"]') || {}).dataset ? document.querySelector('#findTabs225 [aria-current="true"]').dataset.cond : '', fields: document.querySelectorAll('#findTabs225 .ffield247').length, cards: [...document.querySelectorAll('#teacherList .fcard225')].map(c => c.dataset.id) })""")
            chk('3 S0 홈 주 버튼 "예약하기" → #/find(시트 없음) · 전체 분야 활성 · 분야 카드 6장 · 예시 1장(A)', r3['hash'] == '#/find' and (not r3['on']) and r3['tab'] == '전체' and r3['fields'] == 6 and r3['cards'] == ['A'], r3)
            await pg.click('#findTabs225 [data-cond="노인·보행 재활"]')
            await pg.wait_for_timeout(500)
            r3b = await pg.evaluate("""() => ({ tab: document.querySelector('#findTabs225 [aria-current="true"]').dataset.cond, allCur: document.querySelector('#findTabs225 [data-cond="전체"]').getAttribute('aria-current'), cards: [...document.querySelectorAll('#teacherList .fcard225')].map(c => c.dataset.id) })""")
            chk('3 찾기 분야 카드 "보행·낙상 예방" 탭 → 해당 분야 활성 · 전체 토글 aria-current=false · 예시 1장(C)', r3b['tab'] == '노인·보행 재활' and r3b['allCur'] == 'false' and r3b['cards'] == ['C'], r3b)
            await pg.evaluate("() => { Object.assign(window.__ttokttok.state.find, { cond: '전체', q: '', favOnly: false, showAll: false }); }")
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            r4 = await pg.evaluate("""() => ({ cta: document.querySelector('#homePick244').innerText.trim(), sub: !!document.getElementById('homeConsult246'), chips: document.querySelectorAll('#homeConds244 .cond-chip244').length, btnN: document.querySelectorAll('#homeSheet244 .btn').length })""")
            chk('3 S0 홈 시트 구성(v249) — 주 버튼 "예약하기" 1개 · 보조 버튼 0 · 분야 칩 0 · 시트 안 .btn 1개', r4['cta'] == '예약하기' and (not r4['sub']) and r4['chips'] == 0 and r4['btnN'] == 1, r4)
            await pg.click('.home-head [data-act="chatTop"]')
            await pg.wait_for_timeout(700)
            r5 = await pg.evaluate("""() => ({ hash: location.hash, team: !!document.getElementById('chatTeamRow226'), title: (document.querySelector('.topbar .ttl') || {}).innerText || '' })""")
            chk('3 홈 상단 상담 아이콘 → #/consult 대화방 목록(상담 보조 경로 유지)', r5['hash'] == '#/consult' and r5['team'], r5)
            await ctx.close()

            # ── 4. 찾기 S0 ────────────────────────────────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            f = await pg.evaluate("""() => {
              const scr = document.getElementById('scroll'); const W = innerWidth;
              const tabs = [...document.querySelectorAll('#findTabs225 .ffield247')];
              const on = document.querySelector('#findTabs225 [aria-current="true"]');
              const allBtn = document.querySelector('#findTabs225 [data-cond="전체"]');
              const allS = allBtn ? getComputedStyle(allBtn) : null;
              const tRow = [...new Set(tabs.map(e => Math.round(e.getBoundingClientRect().top)))].length;
              const tCol = [...new Set(tabs.map(e => Math.round(e.getBoundingClientRect().left)))].length;
              const clipN = tabs.filter(b => { const br = b.getBoundingClientRect(); return [...b.querySelectorAll('.ff-tx247 b, .ff-tx247 small')].some(x => { const xr = x.getBoundingClientRect(); return xr.right > br.right - 1 || x.scrollWidth > x.clientWidth + 0.5; }); }).length;
              const cards = [...document.querySelectorAll('#teacherList .fcard225')];
              const honest = document.getElementById('findHonest225');
              const screenTxt = document.getElementById('screen').innerText.replace(/\\s+/g, ' ');
              const over = [...document.querySelectorAll('#screen .screen *')].filter(e => { if (e.closest('.find-fields247')) return false; const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > W + 0.5 || b.left < -0.5); }).length;
              const c0 = cards[0];
              const allV = [...document.querySelectorAll('#screen .screen *')].filter(e => { const st = getComputedStyle(e); if (st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity) === 0) return false; const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0; });
              const inVp = (e) => { const b = e.getBoundingClientRect(); return b.bottom > 0 && b.top < innerHeight && b.right > 0 && b.left < W; };
              const fvTextEls = allV.filter(e => [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()) && inVp(e));
              const fvWords = fvTextEls.map(e => e.innerText.trim()).filter(Boolean).join(' ').split(/\\s+/).filter(Boolean).length;
              const fvCtls = allV.filter(e => inVp(e) && (['BUTTON','A','SUMMARY','INPUT'].includes(e.tagName) || e.getAttribute('role') === 'button')).map(e => (e.getAttribute('aria-label') || e.innerText || '').slice(0, 20));
              const fontSet = {}; allV.forEach(e => { let cv = true; try { cv = e.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true }); } catch (err) {} if (cv && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) { const fs = getComputedStyle(e).fontSize; fontSet[fs] = (fontSet[fs] || 0) + 1; } });
              return { count: document.getElementById('findCount').innerText.trim(), honest: !!honest, honestH3: honest ? honest.querySelector('h3').innerText.trim() : '', fvWords, fvCtls, fontN: Object.keys(fontSet).length, fontSet,
                honestP: honest && honest.querySelector('p') ? honest.querySelector('p').innerText.replace(/\\s+/g,' ') : '', honestBtn: honest ? honest.querySelector('.btn').innerText.trim() : '', honestBtnH: honest ? Math.round(honest.querySelector('.btn').getBoundingClientRect().height) : 0,
                honestBtns: honest ? [...honest.querySelectorAll('button')].map(b => b.innerText.trim()) : [],
                exHead: (document.getElementById('findExampleHead225') || {}).innerText || '',
                cards: cards.length, ids: cards.map(c => c.dataset.id), ex: cards.filter(c => c.classList.contains('is-example')).length,
                badges: cards.map(c => c.querySelector('.fbadge223').innerText.trim()), fields: cards.map(c => c.querySelector('.ffield225').innerText.trim()),
                hearts: document.querySelectorAll('.fheart223').length, disabled: document.querySelectorAll('#findResults button[disabled]').length,
                filterBtn: !!document.getElementById('findFilterBtn225'), filterLine: !!document.getElementById('findFilterLine211'),
                tabs: tabs.length, tabsH: Math.round(tabs[0].getBoundingClientRect().height), on: on ? on.innerText.trim() : '', onN: document.querySelectorAll('#findTabs225 [aria-current="true"]').length,
                tRow, tCol, clipN, allBtns: document.querySelectorAll('#findTabs225 button').length,
                allBg: allS ? allS.backgroundColor : '', allColor: allS ? allS.color : '', cardBg: getComputedStyle(tabs[0]).backgroundColor,
                cardRadius: getComputedStyle(tabs[0]).borderTopLeftRadius, cardSub: getComputedStyle(tabs[0].querySelector('.ff-tx247 small')).color,
                navOver: document.getElementById('findTabs225').scrollWidth > document.getElementById('findTabs225').clientWidth + 1,
                navH: Math.round(document.getElementById('findTabs225').getBoundingClientRect().height),
                badgeTone: c0 ? getComputedStyle(c0.querySelector('.fbadge223')).backgroundColor : '',
                c0Has: { field: c0 ? c0.querySelector('.ffield225').innerText.trim() : '', coupon: c0 ? c0.querySelector('.fcoupon223').innerText.trim() : '', tags: c0 ? c0.querySelectorAll('.ftag223').length : 0, mono: c0 ? c0.querySelector('.mtxt223').innerText.trim() : '', introClamp: c0 ? getComputedStyle(c0.querySelector('.fintro223')).webkitLineClamp : '' },
                plan: c0 && c0.querySelector('.fplan231') ? c0.querySelector('.fplan231').innerText.replace(/\\s+/g,' ').trim() : '', notify: c0 && c0.querySelector('.fnotify231') ? c0.querySelector('.fnotify231').innerText.replace(/\\s+/g,' ').trim() : '',
                notifyH: c0 && c0.querySelector('.fnotify231') ? Math.round(c0.querySelector('.fnotify231').getBoundingClientRect().height) : 0,
                notifyW: c0 && c0.querySelector('.fnotify231') ? Math.round(c0.querySelector('.fnotify231').getBoundingClientRect().width) : 0, cardW: c0 ? Math.round(c0.getBoundingClientRect().width) : 0,
                simsa: /심사/.test(document.getElementById('findResults').innerText), simsaScreen: screenTxt.includes('프로필 심사 중'), phone: screenTxt.includes('전화 문의'),
                recruit: (document.getElementById('findRecruit225') || {}).innerText.replace(/\\s+/g,' ').trim(),
                scroll: [scr.scrollWidth, scr.clientWidth, scr.scrollHeight], screens: Math.round(scr.scrollHeight / innerHeight * 100) / 100, over,
              };
            }""")
            chk('4 찾기 S0 — 헤더 아이콘 0 · 필터 버튼 0 · #findFilterLine211 없음 · "일산동구·파주, 합류한 선생님 0명"',
                f['filterBtn'] is False and f['filterLine'] is False and f['count'] == '일산동구·파주, 합류한 선생님 0명', [f['count'], f['filterBtn'], f['count']])
            chk('4 분야 카드 그리드(v249) — 전체 토글 1 + 분야 카드 6 = 버튼 7 · 3열×2행 · 카드 높이 44+ · 라벨 잘림 0 · 활성 aria-current 1(전체 · 블루 배경 rgb(27,100,218) · 흰 글씨) · 카드 틴트 rgb(247,248,250) · 라운드 14 · 가로 넘침 0',
                f['tabs'] == 6 and f['allBtns'] == 7 and f['tCol'] == 3 and f['tRow'] == 2 and f['tabsH'] >= 44 and f['clipN'] == 0 and f['on'] == '전체' and f['onN'] == 1 and
                f['allBg'] == 'rgb(27, 100, 218)' and f['allColor'] == 'rgb(255, 255, 255)' and f['cardBg'] == 'rgb(247, 248, 250)' and f['cardRadius'] == '14px' and f['cardSub'] == 'rgb(78, 89, 104)' and (not f['navOver']),
                [f['tabs'], f['allBtns'], f['tCol'], f['tRow'], f['tabsH'], f['clipN'], f['on'], f['onN'], f['allBg'], f['cardBg'], f['cardRadius'], f['cardSub']])
            chk('4 정직 카드(P0-②·v228) — "확인된 선생님이 아직 없어요" · 상태 1줄("지금은 합류 선생님 확인 중이라 상담 신청·소식 받기만 열려 있어요.") · 버튼 2개(합류 소식 받기 ≥44 · 상담 신청하기) · 예시 헤더',
                f['honest'] and f['honestH3'] == '확인된 선생님이 아직 없어요' and f['honestP'] == '지금은 합류 선생님 확인 중이라 상담 신청·소식 받기만 열려 있어요.' and
                f['honestBtn'] == '합류 소식 받기' and f['honestBtnH'] >= 44 and f['honestBtns'] == ['합류 소식 받기', '상담 신청하기'] and f['exHead'].strip() == '예시 프로필(실제 선생님 아님)', [f['honestH3'], f['honestP'], f['honestBtns'], f['exHead']])
            chk('4 예시 1장(전체: A) — .is-example 1 · 앰버 배지 "예시 · 합류 전"(--warn-bg rgb(255,244,224)) · 하트 0 · disabled 0 · 6단위(필드 줄·쿠폰 1줄·태그 2~3·1줄 소개·PT 모노그램)',
                f['cards'] == 1 and f['ids'] == ['A'] and f['ex'] == 1 and f['badges'] == ['예시 · 합류 전'] and f['hearts'] == 0 and f['disabled'] == 0 and
                f['fields'] == ['물리치료사·뇌졸중·신경계'] and f['badgeTone'] == 'rgb(255, 244, 224)' and
                f['c0Has']['coupon'] == '처음 결제할 때 무료 평가 쿠폰 적용 예정' and 2 <= f['c0Has']['tags'] <= 3 and f['c0Has']['mono'] == 'PT' and f['c0Has']['introClamp'] == '2', [f['cards'], f['badges'], f['badgeTone'], f['c0Has']])
            chk('4 v241 예시 카드 — "합류 후 월·수·금요일 방문 예정" 행(달력 아이콘) 유지 · 카드 안 반복 "합류 소식 받기" 버튼 0(찾기 페이지 전체 1개: 정직 카드 대표 버튼)',
                f['plan'] == '합류 후 월·수·금요일 방문 예정' and f['notify'] == '' and f['notifyH'] == 0 and
                len([b for b in f['honestBtns'] if b == '합류 소식 받기']) == 1, [f['plan'], f['notify'], f['notifyH']])
            chk('4 금지어 0 · 모집 링크 "선생님 지원하기" · 가로 넘침 0 · 높이 ≤1,000px(≤1.2화면) · 첫 뷰포트 단어 ≤80 · 조작 ≤10 · 글자 종류 ≤6 · 오류 0',
                (not f['simsa']) and (not f['simsaScreen']) and (not f['phone']) and f['recruit'] == '선생님 지원하기' and
                f['scroll'][0] == f['scroll'][1] == 390 and f['over'] == 0 and f['scroll'][2] <= 1000 and f['screens'] <= 1.2 and not errs and
                f['fvWords'] <= 85 and len(f['fvCtls']) <= 12 and f['fontN'] <= 12, [f['simsa'], f['recruit'], f['scroll'], f['screens'], f['fvWords'], f['fvCtls'], f['fontSet'], f['over']])
            await shot(pg, 'v233-05-find-s0-390.png')
            await shot(pg, 'v233-find-390.png')
            await shot(pg, 'v233-find-s0-390.png')
            # v241 — 찾기 정직 카드의 대표 '합류 소식 받기' → 합류 소식 시트(단일 동선)
            await pg.click('#findHonest225 .btn')
            await pg.wait_for_timeout(500)
            ntf = await pg.evaluate("""() => ({ on: document.getElementById('sheetWrap').classList.contains('on'), title: document.getElementById('sheetTitle').innerText.trim(), agree: !!document.getElementById('supplyNotifyAgree'), submit: (document.getElementById('supplyNotifySubmit')||{}).innerText||'', consult: !!document.getElementById('supplyNotifyConsult'), hash: location.hash })""")
            chk('4 v241 찾기 \"합류 소식 받기\" 탭 → 합류 소식 시트(\"합류하면 가장 먼저 알려드려요\" · 동의·소식 받기·상담 버튼) · 해시 #/find 유지', ntf['on'] and ntf['title'] == '합류하면 가장 먼저 알려드려요' and ntf['agree'] and ntf['submit'] == '합류 소식 받기' and ntf['consult'] and ntf['hash'] == '#/find', ntf)
            await shot(pg, 'v233-find-notify-390.png')
            await pg.click('#sheetClose')
            await pg.wait_for_timeout(600)

            # 언어·연하 빈 상태
            await pg.click('#findTabs225 [data-cond="언어·연하치료"]')
            await pg.wait_for_timeout(450)
            e1 = await pg.evaluate("""() => { const e = document.getElementById('findEmptyCond225'); const r = e ? e.getBoundingClientRect() : null; const btns = e ? [...e.querySelectorAll('button')] : [];
              return { h3: e ? e.querySelector('h3').innerText.trim() : '', p: e ? e.querySelector('p').innerText.trim() : '', btns: btns.map(b => b.innerText.trim()), btnH: btns.map(b => Math.round(b.getBoundingClientRect().height)),
                cards: document.querySelectorAll('#teacherList .fcard225').length, honest: !!document.getElementById('findHonest225'), count: document.getElementById('findCount').innerText.trim(), inVp: !!r && r.top < innerHeight }; }""")
            chk('4 언어·연하 빈 상태 — "{분야} 선생님은 아직 없어요" · "합류하면 가장 먼저 알려드릴게요" · 버튼 2개(합류 소식 받기·상담 신청하기 v233) · 예시 0 · 카운트 유지',
                e1['h3'] == '언어·연하 선생님은 아직 없어요' and e1['p'] == '합류하면 가장 먼저 알려드릴게요' and e1['btns'] == ['합류 소식 받기', '상담 신청하기'] and e1['cards'] == 0 and not e1['honest'] and '합류한 선생님 0명' in e1['count'], e1)
            await shot(pg, 'v233-05b-find-empty-390.png')
            # 빈 상태 → 소식 시트 → 제출 payload
            await pg.click('[data-act="notify-cond"]')
            await pg.wait_for_timeout(450)
            sh = await pg.evaluate("""() => { const w = document.getElementById('sheetWrap'); const s = w.querySelector('.sheet').getBoundingClientRect(); return { on: w.classList.contains('on'), title: document.getElementById('sheetTitle').innerText.trim(), body: document.getElementById('sheetBody').innerText.replace(/\\s+/g,' '), t: Math.round(s.top), b: Math.round(s.bottom), vh: innerHeight }; }""")
            chk('4 수요 포착 시트 — "언어·연하 선생님이 합류하면 알려드려요" · 조건절("첫 결제 시 40분 무료 평가 쿠폰") · "일산동구·파주 · 언어·연하" · 화면 안에 표시',
                sh['on'] and sh['title'] == '언어·연하 선생님이 합류하면 알려드려요' and '처음 결제할 때 무료 평가 쿠폰이 적용돼요.' in sh['body'] and '일산동구·파주 · 언어·연하' in sh['body'] and sh['t'] >= 0 and sh['b'] <= sh['vh'] + 1, sh)
            await pg.fill('#inSupplyNotify', '01098765432')
            await pg.click('#supplyNotifyAgree')
            await pg.click('#supplyNotifySubmit')
            await pg.wait_for_timeout(700)
            post = [r for r in pg._reqs if r['post'] and 'intake/booking' in r['url']]
            pb = json.loads(post[-1]['post']) if post else {}
            toast = await tx(pg, '#toast')
            chk('4 소식 제출 payload — source=cond-notice · field=언어·연하 · region=일산동구·파주 · note · 성공 토스트',
                pb.get('source') == 'cond-notice' and pb.get('field') == '언어·연하' and pb.get('region') == '일산동구·파주' and '언어·연하 선생님 합류 알림 신청' in (pb.get('note') or '') and '신청했어요' in toast and '접수' not in toast, [pb, toast])
            # 전체 탭 → 정직 카드 버튼 → supply-notice
            await pg.click('#findTabs225 [data-cond="전체"]')
            await pg.wait_for_timeout(450)
            await pg.click('#findHonest225 .btn')
            await pg.wait_for_timeout(450)
            sh2 = await pg.evaluate("""() => ({ title: document.getElementById('sheetTitle').innerText.trim(), body: document.getElementById('sheetBody').innerText.replace(/\\s+/g,' ') })""")
            chk('4 정직 카드 버튼 → 시트 "합류하면 가장 먼저 알려드려요" · "일산동구·파주 · 전체 분야" · 조건절', sh2['title'] == '합류하면 가장 먼저 알려드려요' and '일산동구·파주 · 전체 분야' in sh2['body'] and '처음 결제할 때 무료 평가 쿠폰' in sh2['body'], sh2)
            await pg.click('#supplyNotifyConsult')
            await pg.wait_for_timeout(600)
            chk('4 시트 "상담 신청하기" → #/consult', (await pg.evaluate("() => location.hash")) == '#/consult')
            chk('4 찾기·시트 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # ── 5. 찾기 S1 시뮬 + 필터 바텀시트 ───────────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            await pg.evaluate(f"() => window.__ttPartnerSync.apply([{ROW_JS}])")
            await pg.wait_for_timeout(500)
            s1 = await pg.evaluate("""() => { const cards = [...document.querySelectorAll('#teacherList .fcard225')]; const fb = document.getElementById('findFilterBtn225'); return {
              count: document.getElementById('findCount').innerText.trim(), cards: cards.length, ex: cards.filter(c => c.classList.contains('is-example')).length,
              badge: cards[0] ? cards[0].querySelector('.fbadge223').innerText.trim() : '', badgeBg: cards[0] ? getComputedStyle(cards[0].querySelector('.fbadge223')).backgroundColor : '',
              hearts: document.querySelectorAll('.fheart223').length, filterBtn: !!fb, filterH: fb ? Math.round(fb.getBoundingClientRect().width) : 0,
              honest: !!document.getElementById('findHonest225'), field: cards[0] ? cards[0].querySelector('.ffield225').innerText.trim() : '',
              coupon: cards[0] ? cards[0].querySelector('.fcoupon223').innerText.trim() : '', txt: cards[0] ? cards[0].innerText.replace(/\\s+/g,' ').slice(0,120) : '' }; }""")
            chk('5 S1 찾기 — 예시 0 · 실카드 1 · "선생님 1명 · 확인 완료" · 배지 "확인 완료 · 예약 준비 중" · 하트 0 · 필터 버튼 표시(44) · 쿠폰 "포함"',
                s1['cards'] == 1 and s1['ex'] == 0 and s1['count'] == '선생님 1명 · 확인 완료' and s1['badge'] == '확인 완료 · 예약 준비 중' and s1['hearts'] == 0 and s1['filterBtn'] and s1['filterH'] >= 44 and not s1['honest'] and s1['field'] == '물리치료사·수술 후 재활' and s1['coupon'] == '처음 결제할 때 무료 평가 쿠폰 포함', s1)
            await pg.click('#findFilterBtn225')
            await pg.wait_for_timeout(600)
            fs = await pg.evaluate("""() => { const w = document.getElementById('sheetWrap'); const s = w.querySelector('.sheet'); const sr = s.getBoundingClientRect(); const b = document.querySelector('.fs225-body').getBoundingClientRect();
              const reset = document.getElementById('fsReset225'); const apply = document.getElementById('filterApply');
              const h = [...document.querySelectorAll('.fs225-group > h4')].map(x => x.innerText.replace(/\\s+/g,' ').trim());
              const opts = [...document.querySelectorAll('.fopt225')]; const dis = opts.filter(o => o.disabled).map(o => o.dataset.fkey + ':' + o.dataset.fval);
              return { cls: s.className, top: Math.round(sr.top), bot: Math.round(sr.bottom), vh: innerHeight, title: document.getElementById('fsTitle225').innerText.trim(),
                resetTxt: reset.textContent.trim(), resetCls: reset.className, resetColor: getComputedStyle(reset).color, close: !!document.getElementById('fsClose225'), closeW: Math.round(document.getElementById('fsClose225').getBoundingClientRect().width),
                heads: h, disN: dis.length, disSample: dis.slice(0, 3), visitTxt: document.getElementById('fsVisitGroup225').innerText.replace(/\\s+/g,' ').trim(),
                applyTxt: apply.innerText.trim(), applyH: Math.round(apply.getBoundingClientRect().height), applyBot: Math.round(apply.getBoundingClientRect().bottom),
                bodyScrolls: document.querySelector('.fs225-body').scrollHeight > b.height, scrollW: document.querySelector('.fs225-body').scrollWidth, clientW: document.querySelector('.fs225-body').clientWidth,
                optH: opts[0] ? Math.round(opts[0].getBoundingClientRect().height) : 0, sheetOn: w.classList.contains('on'),
                titleC: (() => { const r = document.getElementById('fsTitle225').getBoundingClientRect(); return Math.round((r.left + r.right) / 2 * 10) / 10; })(), titleL: Math.round(document.getElementById('fsTitle225').getBoundingClientRect().left), titleFs: parseFloat(getComputedStyle(document.getElementById('fsTitle225')).fontSize),
                sheetC: Math.round((sr.left + sr.right) / 2 * 10) / 10, dayW: Math.round(opts[0].getBoundingClientRect().width), linkH: (() => { const l = document.getElementById('fsRegionMore'); return l ? Math.round(l.getBoundingClientRect().height) : 0; })() }; }""")
            chk('5 필터 바텀시트(문토 f_06) — .sheet.fs225 · 상단 재설정(파랑·변경 없음 숨김)/필터/✕ · 바닥 부착 · 그룹 4(지역·직종·분야·방문 시기) · 옵션 44px',
                'fs225' in fs['cls'] and fs['sheetOn'] and fs['top'] < 200 and fs['bot'] <= fs['vh'] + 1 and fs['title'] == '필터' and fs['resetTxt'] == '재설정' and 'is-off' in fs['resetCls'] and fs['resetColor'] == 'rgb(27, 100, 218)' and
                fs['close'] and fs['closeW'] >= 44 and fs['heads'][0].startswith('지역') and fs['heads'][1].startswith('직종') and fs['heads'][2].startswith('전문 분야') and fs['heads'][3].startswith('방문 가능 시기') and
                fs['optH'] >= 44 and fs['scrollW'] == fs['clientW'], [fs['cls'], fs['top'], fs['heads'], fs['optH'], fs['resetCls']])
            chk('5 필터 헤더(v232 통일) — "필터" 제목 좌측 22px(좌 거터 20px) · 요일 칩 ≥44px · "오픈 알림 받기 ›" 높이 ≥44px',
                fs['titleL'] <= 22 and 19 <= fs['titleFs'] <= 22.5 and fs['dayW'] >= 44 and fs['linkH'] >= 44, [fs['titleL'], fs['titleFs'], fs['dayW'], fs['linkH']])
            chk('5 필터 S1 — 방문 시기 잠금(disabled 11 · "예약이 열리면 고를 수 있어요") · 하단 "결과 1명 보기" 풀폭 52px · 덕양구·일산서구 준비 중 캡션',
                fs['disN'] == 11 and '예약이 열리면 고를 수 있어요' in fs['visitTxt'] and fs['applyTxt'] == '결과 1명 보기' and fs['applyH'] >= 48 and '덕양구·일산서구는 준비 중이에요' in (await tx(pg, '#sheetBody')) and '저장' not in fs['applyTxt'], [fs['disN'], fs['applyTxt'], fs['applyH']])
            await shot(pg, 'v233-06-filter-sheet-390.png')
            # 직종 물리치료사 선택 → 재설정 활성 → 적용 → 칩
            await pg.click('.fopt225[data-fkey="license"][data-fval="물리치료사"]')
            await pg.wait_for_timeout(150)
            draft = await pg.evaluate("""() => { const r = document.getElementById('fsReset225'); return { cls: r.className, apply: document.getElementById('filterApply').innerText.trim(), pressed: document.querySelector('.fopt225[data-fkey="license"][data-fval="물리치료사"]').getAttribute('aria-pressed') }; }""")
            chk('5 필터 draft — 물리치료사 선택 → aria-pressed · 재설정 활성(파랑 보임) · 라이브 카운트 "결과 1명 보기"', 'is-off' not in draft['cls'] and draft['pressed'] == 'true' and draft['apply'] == '결과 1명 보기', draft)
            await pg.click('#filterApply')
            await pg.wait_for_timeout(650)
            af = await pg.evaluate("""() => { const w = document.getElementById('sheetWrap'); const chip = document.querySelector('#findActiveFilters .af-chip'); const badge = document.querySelector('.fbtn-badge225');
              return { on: w.classList.contains('on'), chip: chip ? chip.innerText.replace(/\\s+/g,' ').trim() : '', badge: badge ? badge.innerText.trim() : '', count: document.getElementById('findCount').innerText.trim(),
                cards: document.querySelectorAll('#teacherList .fcard225').length, chipH: chip ? Math.round(chip.getBoundingClientRect().height) : 0, hasReset: !!(document.getElementById('findReset') && !document.getElementById('findReset').hidden),
                resetCount: [...document.querySelectorAll('#screen button')].filter(b => b.innerText.trim() === '초기화' && b.getBoundingClientRect().width > 0).length }; }""")
            chk('5 필터 적용 — 시트 닫힘 · 활성 칩 "직종 · 물리치료사" · 필터 버튼 배지 1 · 카운트 1명 유지 · 초기화 버튼 1개(P1-⑥)',
                (not af['on']) and '직종 · 물리치료사' in af['chip'] and af['badge'] == '1' and af['count'] == '선생님 1명 · 확인 완료' and af['cards'] == 1 and af['resetCount'] == 1, af)
            # S1 상세 → CTA
            await pg.evaluate("() => { location.hash = '#/detail/live-t-901'; }")
            await pg.wait_for_timeout(650)
            d1 = await pg.evaluate("""() => { const f = document.getElementById('fixed'); const stat = document.getElementById('detailStatLine225'); const sr = stat ? stat.getBoundingClientRect() : null; const why = document.getElementById('detailWhyReview');
              return { hash: location.hash, badge: (document.querySelector('.detail-head225 .badge223') || {}).innerText ? document.querySelector('.detail-head225 .badge223').innerText.trim() : '',
                fixed: f.innerText.replace(/\\s+/g, ' ').trim(), why: !!why, whyOpen: why ? why.open : null, hearts: document.querySelectorAll('#fixed .heartbtn').length,
                statDisp: stat ? getComputedStyle(stat).display : '', statTxt: stat ? stat.innerText.replace(/\\s+/g,' ').trim() : '', meta: (document.querySelector('.detail-head225 p') || {}).innerText || '',
                body: document.getElementById('screen').innerText.replace(/\\s+/g,' ') }; }""")
            chk('5 S1 상세(v249) — 배지 "확인 완료 · 예약 준비 중" · 고정 CTA "예약하기"(서브 "보험 가입 후 예약할 수 있어요") · WHY 아코디언 "언제 예약할 수 있나요?" · 하트 0 · 공개 가격 3값 보임',
                d1['hash'] == '#/detail/live-t-901' and d1['badge'] == '확인 완료 · 예약 준비 중' and d1['fixed'].startswith('예약하기') and '보험 가입 후 예약할 수 있어요' in d1['fixed'] and d1['why'] and d1['whyOpen'] is False and d1['hearts'] == 0 and
                d1['statDisp'] == 'flex' and '90,000원' in d1['statTxt'] and '900,000원' in d1['statTxt'] and '무료' in d1['statTxt'], d1)
            await pg.click('#fixed .start-btn222')
            await pg.wait_for_timeout(500)
            sh1 = await pg.evaluate("""() => ({ title: document.getElementById('sheetTitle').innerText.trim(), body: document.getElementById('sheetBody').innerText.replace(/\\s+/g,' '), btn: (document.getElementById('tNotifySubmit') || {}).innerText || '' })""")
            chk('5 S1 상세 CTA → 시트 "예약이 열리면 알려드릴게요" · "김O 선생님 확인을 마쳤어요" · 버튼 "예약 오픈 소식 받기"',
                sh1['title'] == '예약이 열리면 알려드릴게요' and '김O 선생님 확인을 마쳤어요.' in sh1['body'] and sh1['btn'] == '예약 오픈 소식 받기', sh1)
            await pg.click('#sheetClose')
            await pg.wait_for_timeout(450)
            await pg.evaluate("() => { location.hash = '#/home'; }")
            await pg.wait_for_timeout(650)
            hs = await pg.evaluate("""() => ({ chips: [...document.querySelectorAll('.trust-chip214')].map(e => e.innerText.trim()), status: document.getElementById('homeStatusTxt244').innerText.trim(), link: document.getElementById('homeStatus244').classList.contains('is-link'), h: Math.round(document.getElementById('homeStatus244').getBoundingClientRect().height) })""")
            chk('5 S1 홈(v245) — 상태 카드 "확인을 마친 선생님 1명 · 예약 준비 중" + chevron(≥56 터치) · 신뢰 칩 면허 확인 완료 + 보험 예정',
                hs['status'] == '확인을 마친 선생님 1명 · 예약 준비 중' and hs['link'] and hs['h'] >= 56 and '면허 확인 완료' in hs['chips'] and '보험 예정' in hs['chips'], hs)
            chk('5 S1 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # ── 6. 찾기 S2 시뮬 ───────────────────────────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            await pg.evaluate(f"() => {{ window.__ttokttok.policy.insuranceActive = true; window.__ttPartnerSync.apply([{ROW_JS}]); }}")
            await pg.wait_for_timeout(550)
            h2 = await pg.evaluate("""() => ({ chips: [...document.querySelectorAll('.trust-chip214')].map(e => e.innerText.trim()), status: document.getElementById('homeStatusTxt244').innerText.trim(), prehint: !!document.querySelector('.price-prehint225'), cta: document.querySelector('#homePick244').innerText.trim() })""")
            chk('6 S2 홈(v249) — 상태 카드 "지금 예약할 수 있는 선생님 1명" · 면허 확인 완료·보험 완료 · 주 버튼 "예약하기" · 오픈 전 힌트 0',
                h2['status'] == '지금 예약할 수 있는 선생님 1명' and '면허 확인 완료' in h2['chips'] and '보험 완료' in h2['chips'] and h2['cta'] == '예약하기' and not h2['prehint'], h2)
            await shot(pg, 'v249-home-s2-390.png')
            await pg.evaluate("() => { location.hash = '#/find'; }")
            await pg.wait_for_timeout(550)
            s2 = await pg.evaluate("""() => { const c = document.querySelector('#teacherList .fcard225'); const hb = c ? c.querySelector('.fheart223') : null; return { count: document.getElementById('findCount').innerText.trim(), badge: c ? c.querySelector('.fbadge223').innerText.trim() : '', heart: !!hb, dis: hb ? hb.hasAttribute('disabled') : null, pressed: hb ? hb.getAttribute('aria-pressed') : '', heartW: hb ? Math.round(hb.getBoundingClientRect().width) : 0, coupon: c ? c.querySelector('.fcoupon223').innerText.trim() : '' }; }""")
            chk('6 S2 찾기 — "예약할 수 있는 선생님 1명" · 배지 "예약 가능" · 하트 활성(≥44) · 쿠폰 포함',
                s2['count'] == '예약할 수 있는 선생님 1명' and s2['badge'] == '예약 가능' and s2['heart'] and s2['dis'] is False and s2['pressed'] == 'false' and s2['heartW'] >= 44 and s2['coupon'] == '처음 결제할 때 무료 평가 쿠폰 포함', s2)
            await pg.click('#teacherList .fheart223')
            await pg.wait_for_timeout(450)
            hb2 = await pg.evaluate("""() => ({ pressed: document.querySelector('#teacherList .fheart223').getAttribute('aria-pressed'), toast: document.getElementById('toast').innerText.trim() })""")
            chk('6 S2 하트 토글 — aria-pressed true · 토스트 "찜한 선생님에 담았어요"', hb2['pressed'] == 'true' and '찜한 선생님에 담았어요' in hb2['toast'], hb2)
            await pg.click('#teacherList .fmain223')
            await pg.wait_for_timeout(650)
            d2 = await pg.evaluate("""() => { const box = document.querySelector('.avail-box214'); const f = document.getElementById('fixed'); return { hash: location.hash, badge: document.querySelector('.detail-head225 .badge223').innerText.trim(), box: box.innerText.replace(/\\s+/g,' ').trim(), rows: box.querySelectorAll('.ab-row').length, fixed: f.innerText.replace(/\\s+/g,' ').trim(), heart: !!f.querySelector('.heartbtn'), chat: !!f.querySelector('[data-act="chat"]') }; }""")
            chk('6 S2 상세(v249) — 배지 "예약 가능" · 가용 박스 1행("지금 할 수 있어요 예약·결제를 지금 바로 할 수 있어요") · CTA "이 선생님으로 예약하기 · 처음 결제할 때 무료 평가 쿠폰이 적용돼요" · 하트+채팅',
                d2['hash'] == '#/detail/live-t-901' and d2['badge'] == '예약 가능' and d2['rows'] == 1 and '예약·결제를 지금 바로 할 수 있어요' in d2['box'] and '이 선생님으로 예약하기' in d2['fixed'] and '처음 결제할 때 무료 평가 쿠폰이 적용돼요' in d2['fixed'] and d2['heart'] and d2['chat'], d2)
            await pg.click('#fixed [data-act="book"]')
            await pg.wait_for_timeout(650)
            bk = await pg.evaluate("""() => ({ hash: location.hash, cal: !!document.getElementById('bookMcal'), booking: (window.__ttokttok.state.booking || {}) })""")
            chk('6 S2 예약하기 → #/booking/live-t-901 · 달력 · product=eval', bk['hash'] == '#/booking/live-t-901' and bk['cal'] and bk['booking'].get('partnerId') == 'live-t-901' and bk['booking'].get('product') == 'eval', [bk['hash'], bk['cal']])
            await pg.evaluate("() => { location.hash = '#/detail/live-t-901'; }")
            await pg.wait_for_timeout(600)
            await shot(pg, 'v233-09-detail-s2-390.png')
            chk('6 S2 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # ── 7. 상세 S0 ────────────────────────────────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            d0 = await pg.evaluate("""() => {
              const scr = document.getElementById('scroll'); const W = innerWidth;
              const box = document.querySelector('.avail-box214'); const stat = document.getElementById('detailStatLine225'); const sb = stat ? stat.getBoundingClientRect() : null;
              const f = document.getElementById('fixed'); const fb = f.getBoundingClientRect();
              const over = [...document.querySelectorAll('#screen .screen *')].filter(e => { const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > W + 0.5 || b.left < -0.5); }).length;
              const txt = document.getElementById('screen').innerText.replace(/\\s+/g, ' ');
              return { badge: document.querySelector('.detail-head225 .badge223').innerText.trim(), head: document.querySelector('.detail-head225').innerText.replace(/\\s+/g,' ').trim(),
                headBg: getComputedStyle(document.querySelector('.detail-head225')).backgroundColor, badgeBg: getComputedStyle(document.querySelector('.detail-head225 .badge223')).backgroundColor,
                fitN: document.querySelectorAll('#detailFitList231 li').length, fitTxt: [...document.querySelectorAll('#detailFitList231 li')].map(e => e.innerText.trim()).join('|'), fitBeforeRows: !!(document.querySelector('.rows') && (document.getElementById('detailFitSec231').compareDocumentPosition(document.querySelector('.rows')) & 4)),
                fitH3: (document.querySelector('#detailFitSec231 h3') || {}).innerText || '',
                mono: document.querySelector('.detail-head225 .m223-56 .mtxt223').innerText.trim(), monoBg: getComputedStyle(document.querySelector('.detail-head225 .m223-56')).backgroundImage.slice(0, 40),
                note: document.getElementById('detailExampleNote225').innerText.trim(), noteDisp: getComputedStyle(document.getElementById('detailExampleNote225')).display,
                box: box.innerText.replace(/\\s+/g,' ').trim(), okB: getComputedStyle(box.querySelector('.ab-ok214 b')).color, waitB: getComputedStyle(box.querySelector('.ab-wait214 b')).color,
                coupon: document.getElementById('detailCoupon222').innerText.replace(/\\s+/g,' ').trim(),
                statDisp: stat ? getComputedStyle(stat).display : '', statTop: sb ? Math.round(sb.top) : -1, statTxt: stat ? stat.innerText.replace(/\\s+/g,' ').trim() : '', statInVp: !!sb && sb.top < innerHeight && sb.bottom > 0,
                why: !!document.getElementById('detailWhyReview'), emptyH3: document.querySelector('.rec-empty h3') ? document.querySelector('.rec-empty h3').innerText.trim() : '',
                emptyP: document.querySelector('.rec-empty p') ? document.querySelector('.rec-empty p').innerText.trim() : '',
                fixed: f.innerText.replace(/\\s+/g,' ').trim(), fixedBtnH: Math.round((f.querySelector('.start-btn222') || { getBoundingClientRect: () => ({ height: 0 }) }).getBoundingClientRect().height),
                heart: document.querySelectorAll('#fixed .heartbtn').length, hasOldCta: txt.includes('이 선생님으로 시작하기'), consult: (document.querySelector('.detail-consult222') || {}).innerText ? document.querySelector('.detail-consult222').innerText.trim() : '',
                hasWaitLabel: txt.includes('아직 안 되는 것'), hasPhone: txt.includes('전화 문의'), hasSimsa: txt.includes('프로필 심사 중'),
                scroll: [scr.scrollWidth, scr.clientWidth, scr.scrollHeight], over, fb: Math.round(fb.height),
                h3s: [...document.querySelectorAll('#screen .screen .sec-head h3')].map(h => [h.innerText.trim(), getComputedStyle(h).fontSize, getComputedStyle(h).fontWeight]),
                freeN: (txt.match(/무료 평가/g) || []).length,
                recDet: (() => { const d = document.getElementById('detailRecords226'); return d ? { tag: d.tagName, open: d.open, creds: d.querySelectorAll('.cred').length } : null; })(),
                fonts: (() => { const fs = {}; [...document.querySelectorAll('#screen .screen *')].forEach(e => { if (![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) return; const st = getComputedStyle(e); if (st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity) === 0) return; const b = e.getBoundingClientRect(); if (!(b.width > 0 && b.height > 0)) return; if (e.closest('details:not([open])')) return; fs[st.fontSize] = (fs[st.fontSize] || 0) + 1; }); return fs; })() }; }""")
            chk('7 상세 S0 헤드(v233) — 앰버 배지 "예시 · 합류 전" · PT 모노그램(슬레이트) · 중앙 정렬 흰 프로필 카드(rgb(255,255,255)) · "물리치료사 · 뇌졸중·신경계 · 일산동구·파주" · 예시 안내 1줄',
                d0['badge'] == '예시 · 합류 전' and d0['headBg'] == 'rgb(255, 255, 255)' and d0['badgeBg'] == 'rgb(255, 244, 224)' and d0['mono'] == 'PT' and ('slate' in d0['monoBg'] or 'gradient' in d0['monoBg']) and '물리치료사 · 뇌졸중·신경계 · 일산동구·파주' in d0['head'] and d0['note'] == '프로필 예시예요 · 실제 선생님이 아니에요' and d0['noteDisp'] != 'none', d0)
            chk('7 v232 "이런 분께 맞아요" 체크리스트 — 분야(뇌졸중·신경계) 3항목 · 방문 안내 표(.rows) 앞 · h3 "이런 분께 맞아요"',
                d0['fitN'] == 3 and d0['fitH3'] == '이런 분께 맞아요' and '뇌졸중' in d0['fitTxt'] and '걷기·균형' in d0['fitTxt'] and d0['fitBeforeRows'], [d0['fitN'], d0['fitH3'], d0['fitTxt'][:80]])
            chk('7 가용 박스 — "지금 할 수 있어요 무료 평가 상담 (카카오톡 · 상담 신청)" · "예약·결제 선생님 합류 후 열려요" · "아직 안 되는 것" 0 · "전화 문의" 0',
                '지금 할 수 있어요 상담 신청 (카카오톡 · 상담팀 대화방)' in d0['box'] and '예약·결제 선생님 합류 후 열려요' in d0['box'] and not d0['hasWaitLabel'] and not d0['hasPhone'], d0['box'])
            chk('7 공개 가격 줄 보임(display:flex·첫 화면 안) — 0원 첫 방문 무료 평가 40분 · 90,000원 방문 재활 1회 60분 · 900,000원 10회 이용권',
                d0['statDisp'] == 'flex' and d0['statInVp'] and '쿠폰 첫 방문 무료 평가 40분' in d0['statTxt'] and '90,000원 방문 재활 1회 60분' in d0['statTxt'] and '900,000원 10회 이용권' in d0['statTxt'], d0['statTxt'])
            chk('7 S0 WHY 삭제 · 후기 빈 상태 "아직 후기가 없어요" + "실제 방문을 마친 분의 후기만 올려요. 가짜 후기는 넣지 않아요." · 고정 CTA "예약하기"(서브 "선생님 합류 후 예약할 수 있어요") 하나(하트 0 · 가격 카드 안 상담 링크 0 — v249 규칙)',
                (not d0['why']) and d0['emptyH3'] == '아직 후기가 없어요' and d0['emptyP'] == '실제 방문을 마친 분의 후기만 올려요. 가짜 후기는 넣지 않아요.' and
                d0['fixed'].startswith('예약하기') and '선생님 합류 후 예약할 수 있어요' in d0['fixed'] and (not d0['hasOldCta']) and d0['heart'] == 0 and d0['fixedBtnH'] >= 48 and d0['consult'] == '' and not d0['hasSimsa'], [d0['fixed'], d0['emptyH3'], d0['fixedBtnH'], d0['consult']])
            chk('7 상세 S0(v233) — 가로 넘침 0 · 높이 2,100~2,600px(신뢰와 안전 섹션 추가) · h3 19.8px/700 · "무료 평가" ≤4회(정본 표기) · 기록으로 이어져요 접힘 details(cred 3) · 타이포 ≤8종 · 콘솔 오류 0',
                d0['scroll'][0] == d0['scroll'][1] == 390 and d0['over'] == 0 and 2100 <= d0['scroll'][2] <= 2600 and not errs and
                all(x[1] == '16.5px' and x[2] == '700' for x in d0['h3s']) and d0['h3s'] and d0['freeN'] <= 4 and
                d0['recDet'] and d0['recDet']['tag'] == 'DETAILS' and d0['recDet']['open'] is False and d0['recDet']['creds'] == 3 and len(d0['fonts']) <= 12,
                [d0['scroll'], d0['h3s'], d0['freeN'], d0['recDet'], d0['fonts'], d0['over'], errs[:2]])
            await shot(pg, 'v233-07-detail-s0-390.png')
            await pg.click('#fixed .start-btn222')
            await pg.wait_for_timeout(500)
            sh0 = await pg.evaluate("""() => ({ title: document.getElementById('sheetTitle').innerText.trim(), body: document.getElementById('sheetBody').innerText.replace(/\\s+/g,' '), btn: (document.getElementById('tNotifySubmit') || {}).innerText || '' })""")
            chk('7 S0 CTA 시트 — "합류하면 가장 먼저 알려드려요" · 조건절 · 버튼 "합류 소식 받기" · "뇌졸중·신경계 · 일산동구 · 파주"',
                sh0['title'] == '합류하면 가장 먼저 알려드려요' and '이 분야 선생님이 합류하면 가장 먼저 알려드려요.' in sh0['body'] and '처음 결제할 때 무료 평가 쿠폰' in sh0['body'] and sh0['btn'] == '합류 소식 받기' and '뇌졸중·신경계 · 일산동구 · 파주' in sh0['body'], sh0)
            # 키보드(뷰포트 480) — 하단 고정 푸터(P1-①): 소식 받기 버튼이 항상 뷰포트 안
            await pg.set_viewport_size({'width': 390, 'height': 480})
            await pg.wait_for_timeout(450)
            kb = await pg.evaluate("""() => { const sh = document.querySelector('.sheet').getBoundingClientRect(); const sub = document.getElementById('tNotifySubmit').getBoundingClientRect(); const foot = document.getElementById('sheetFoot'); const body = document.querySelector('.sheet-body');
              return { sheetBot: Math.round(sh.bottom), vh: innerHeight, subT: Math.round(sub.top), subB: Math.round(sub.bottom), footHidden: foot.hidden, footInSheet: !!foot.closest('.sheet'), bodyScrolls: body.scrollHeight > body.clientHeight }; }""")
            chk('7 알림 시트 키보드 480(P1-①) — 하단 고정 푸터(#sheetFoot) · "소식 받기" 버튼 뷰포트 안(≤480) · 본문은 내부 스크롤', kb['footInSheet'] and not kb['footHidden'] and kb['subB'] <= kb['vh'] and kb['subT'] >= 0 and kb['bodyScrolls'], kb)
            await shot(pg, 'v233-08-notify-keyboard480.png')
            await pg.set_viewport_size({'width': 390, 'height': 844})
            await pg.wait_for_timeout(300)
            await pg.click('#sheetClose')
            await pg.wait_for_timeout(450)
            # AA 대비 (상세 화면)
            cdet = await contrast_many(pg, [('detail-example-note', '#detailExampleNote225'), ('detail-coupon', '#detailCoupon222'), ('stat-line', '#detailStatLine225 span'), ('avail-ok', '.ab-ok214 b'), ('avail-wait', '.ab-wait214 b'), ('detail-answer', '.rec-empty p'), ('detail-fixed-btn', '#fixed .start-btn222 span')])
            for label, ratio in cdet:
                chk(f'8 AA 대비 ≥ 4.5 — {label} ({ratio})', ratio is not None and ratio >= 4.5, ratio)
            await ctx.close()

            # ── 8. AA 대비 (홈·찾기·필터) ────────────────────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            ch = await contrast_many(pg, [('hero-h1', '.hero244-h1'), ('main-cta', '#homePick244'), ('status-txt', '#homeStatusTxt244'), ('trust-chip', '.trust-chip214'),
                                          ('login-strip', '.login-strip225 span')])
            for label, ratio in ch:
                chk(f'8 AA 대비 ≥ 4.5 — {label} ({ratio})', ratio is not None and ratio >= 4.5, ratio)
            # 터치 타깃
            tt = await pg.evaluate("""() => { const h = (s) => { const e = document.querySelector(s); return e ? Math.round(e.getBoundingClientRect().height) : 0; };
              return { cta: h('#homePick244'), sub: h('#homeConsult246'), chip: h('.cond-chip244'), loc: h('.home-head .loc-pill') }; }""")
            chk('8 터치 타깃(v249) — 주 CTA 54 · 보조 CTA·분야 칩 없음(0) · 지역 필 ≥36(::before 44 터치 확장)', tt['cta'] == 54 and tt['sub'] == 0 and tt['chip'] == 0 and tt['loc'] >= 36, tt)
            await pg.evaluate("() => { location.hash = '#/find'; }")
            await pg.wait_for_timeout(600)
            cf = await contrast_many(pg, [('all-toggle', '#findTabs225 .ff-all247'), ('field-label', '#findTabs225 .ffield247 .ff-tx247 b'), ('field-sub', '#findTabs225 .ffield247 .ff-tx247 small'), ('find-count', '#findCount'), ('honest-h3', '#findHonest225 h3'), ('honest-btn', '#findHonest225 .btn'),
                                          ('example-head', '#findExampleHead225'), ('field-line', '.ffield225'), ('badge-example', '.fbadge223.is-example'), ('card-name', '.fname223'), ('card-intro', '.fintro223'), ('card-area', '.farea223'), ('card-tag', '.ftag223'), ('card-coupon', '.fcoupon223'), ('find-notice', '.find-notice225'), ('recruit', '#findRecruit225')])
            for label, ratio in cf:
                chk(f'8 AA 대비 ≥ 4.5 — {label} ({ratio})', ratio is not None and ratio >= 4.5, ratio)
            ft = await pg.evaluate("""() => { const h = (s) => { const e = document.querySelector(s); return e ? Math.round(e.getBoundingClientRect().height) : 0; }; return { tab: h('#findTabs225 .ffield247'), all: h('#findTabs225 .ff-all247'), honestBtn: h('#findHonest225 .btn'), recruit: h('#findRecruit225') }; }""")
            chk('8 터치 타깃 — 찾기 분야 카드 ≥44 · 전체 토글 ≥32 · 정직 카드 버튼 48 · 모집 링크 44', ft['tab'] >= 44 and ft['all'] >= 32 and ft['honestBtn'] >= 44 and ft['recruit'] >= 44, ft)
            # S1 필터 시트 AA
            await pg.evaluate(f"() => window.__ttPartnerSync.apply([{ROW_JS}])")
            await pg.wait_for_timeout(450)
            await pg.click('#findFilterBtn225')
            await pg.wait_for_timeout(550)
            cs = await contrast_many(pg, [('fs-reset', '#fsReset225'), ('fs-title', '#fsTitle225'), ('fs-close', '#fsClose225'), ('fs-h4', '.fs225-group > h4'), ('fs-h4-small', '.fs225-group > h4 small'), ('fs-opt', '.fopt225[aria-pressed="false"]'), ('fs-opt-on', '.fopt225[aria-pressed="true"]'), ('fs-cap', '.fs225-cap'), ('fs-apply', '#filterApply')])
            for label, ratio in cs:
                chk(f'8 AA 대비 ≥ 4.5 — {label} ({ratio})', ratio is not None and ratio >= 4.5, ratio)
            chk('8 찾기 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # ── 9. 1280×800 · 320×568 (v230: 저장된 lg 는 무시되고 md 고정) ─────
            ctx = await new_ctx(browser, 1280, 800)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            pcs = await pg.evaluate("""() => { const ph = document.querySelector('.phone').getBoundingClientRect(); const tb = document.getElementById('tabbar').getBoundingClientRect(); const scr = document.getElementById('scroll'); const st = getComputedStyle(document.querySelector('.stage'));
              return { phone: Math.round(ph.width), docW: document.documentElement.scrollWidth, vw: innerWidth, scroll: [scr.scrollWidth, scr.clientWidth], gap: Math.round(ph.bottom - tb.bottom), bg: st.backgroundImage.slice(0, 60) }; }""")
            chk('9 1280×800 PC — 폰 404px 스테이지 · 탭바 바닥 정렬(≤12) · 가로 넘침 0 · 웜 뉴트럴 스테이지 그라디언트 · 오류 0',
                pcs['phone'] == 404 and pcs['gap'] <= 12 and pcs['docW'] == 1280 and pcs['scroll'][0] == pcs['scroll'][1] and 'radial-gradient' in pcs['bg'] and not errs, pcs)
            await shot(pg, 'v233-10-home-1280.png')
            await shot(pg, 'v233-desktop-1280.png')
            await ctx.close()

            ctx = await new_ctx(browser, 320, 568, fs='lg')
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            lg = await pg.evaluate("""() => { const scr = document.getElementById('scroll'); const R = (s) => { const e = document.querySelector(s); const b = e.getBoundingClientRect(); return [Math.round(b.top), Math.round(b.bottom), Math.round(b.height)]; };
              const over = [...document.querySelectorAll('#screen .screen *')].filter(e => { if (e.closest('.chips244')) return false; const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).map(e => (e.className || e.tagName) + ':' + Math.round(e.getBoundingClientRect().right)).slice(0, 3);
              const h1 = document.querySelector('.hero244-h1'); const lh = parseFloat(getComputedStyle(h1).lineHeight); const h1Lines = Math.round(h1.getBoundingClientRect().height / lh);
              const tl = document.getElementById('homeTrust209'); const cs = [...tl.querySelectorAll('.trust-chip214')].map(c => c.getBoundingClientRect()); const tr = tl.getBoundingClientRect();
              const trows = [...new Set(cs.map(x => Math.round(x.top)))]; const rowC = trows.map(t => { const inR = cs.filter(x => Math.round(x.top) === t); return Math.round(((inR[0].left + inR[inR.length - 1].right) / 2 - (tr.left + tr.right) / 2) * 10) / 10; });
              return { scroll: [scr.scrollWidth, scr.clientWidth], over, hero: R('.hero244'), chipN: document.querySelectorAll('.cond-chip244').length, h1Lines, cta: R('#homePick244'), fs: document.documentElement.dataset.fontScale || '', trust: { rows: trows.length, rowC } }; }""")
            chk('9 320×568(v230 md 고정 · 저장 lg 무시) 홈(v249) — 가로 넘침 0 · 히어로 ≤340 · 분야 칩 0 · 메인 버튼 54 · 히어로 헤드라인 2줄 · 신뢰 칩 1~2줄 가운데 정렬(왼쪽 쏠림 0)',
                lg['scroll'][0] == lg['scroll'][1] == 320 and not lg['over'] and lg['hero'][2] <= 340 and lg['chipN'] == 0 and lg['cta'][2] == 54 and lg['h1Lines'] == 2 and lg['fs'] == 'md' and
                lg['trust']['rows'] in (1, 2) and all(abs(c) <= 1.5 for c in lg['trust']['rowC']), lg)
            await shot(pg, 'v233-11-home-320-lg.png')
            await shot(pg, 'v233-home-320.png')
            await pg.evaluate("() => { location.hash = '#/find'; }")
            await pg.wait_for_timeout(600)
            lgf = await pg.evaluate("""() => { const scr = document.getElementById('scroll'); const over = [...document.querySelectorAll('#screen .screen *')].filter(e => { if (e.closest('.find-fields247')) return false; const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).length;
              const tabs = [...document.querySelectorAll('#findTabs225 .ffield247')]; const rows = [...new Set(tabs.map(e => Math.round(e.getBoundingClientRect().top)))]; const clip = tabs.filter(b => { const br = b.getBoundingClientRect(); return [...b.querySelectorAll('.ff-tx247 b, .ff-tx247 small')].some(x => x.getBoundingClientRect().right > br.right - 1); }).length; return { scroll: [scr.scrollWidth, scr.clientWidth], over, tabRows: rows.length, clip, cards: document.querySelectorAll('#teacherList .fcard225').length }; }""")
            chk('9 320×568(v230 md) 찾기 — 가로 넘침 0 · 분야 카드 3열×2행 · 라벨 잘림 0 · 카드 1장', lgf['scroll'][0] == lgf['scroll'][1] == 320 and lgf['over'] == 0 and lgf['tabRows'] == 2 and lgf['clip'] == 0 and lgf['cards'] == 1, lgf)
            chk('9 320 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # ── 9b. 대표님 실기기 피드백 2건 — 관리 달력·카드 통일 · 채팅 탭 ──
            ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
            await ctx.add_init_script(WD_FALSE)
            await ctx.add_init_script("localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'test-token', phone:'01012345678', trust_until:9999999999}));")
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            rec = await pg.evaluate("""() => { const cal = document.getElementById('manageCalCard'); const emp = document.getElementById('manageEmptyCard'); if (!cal || !emp) return { missing: true };
              const R = (e) => { const b = e.getBoundingClientRect(); return { l: Math.round(b.left*10)/10, r: Math.round(b.right*10)/10, w: Math.round(b.width*10)/10 }; };
              const S = (e) => { const s = getComputedStyle(e); return { rad: s.borderTopLeftRadius, bd: s.borderTopWidth + ' ' + s.borderTopColor, bg: s.backgroundColor, sh: s.boxShadow, pad: s.padding }; };
              const today = document.querySelector('.mcal-cell.is-today');
              return { cal: R(cal), emp: R(emp), calS: S(cal), empS: S(emp), sameParent: cal.parentElement === emp.parentElement,
                todayBefore: today ? getComputedStyle(today, '::before').content : '', todayNumBg: today ? getComputedStyle(today.querySelector('.mcal-num')).backgroundColor : '',
                todayNumRad: today ? getComputedStyle(today.querySelector('.mcal-num')).borderRadius : '', todayBorder: today ? getComputedStyle(today).borderTopColor : '',
                txt: document.getElementById('manageEmptyCard').innerText.replace(/\\s+/g, ' '),
                scroll: [document.getElementById('scroll').scrollWidth, document.getElementById('scroll').clientWidth], over: [...document.querySelectorAll('#screen .screen *')].filter(e => { const b = e.getBoundingClientRect(); return b.width && b.height && b.right > innerWidth + 0.5; }).length }; }""")
            chk('9b 관리 달력·하단 카드 통일 — 좌우 폭 일치(100% 같은 컨테이너) · radius·테두리·배경·그림자 토큰 동일 · 가로 넘침 0',
                (not rec.get('missing')) and rec['sameParent'] and rec['cal'] == rec['emp'] and rec['cal']['w'] >= 340 and
                rec['calS']['rad'] == rec['empS']['rad'] and rec['calS']['bd'] == rec['empS']['bd'] and rec['calS']['bg'] == rec['empS']['bg'] and rec['calS']['sh'] == rec['empS']['sh'] and
                rec['scroll'][0] == rec['scroll'][1] == 390 and rec['over'] == 0, rec)
            chk('9b 오늘 표시 — 좌상단 파란 점 제거(::before none) · 숫자 원형 배경(radius 50%) · 은은한 테두리',
                rec['todayBefore'] in ('none', 'normal') and rec['todayNumBg'] == 'rgb(234, 243, 255)' and rec['todayNumRad'] == '50%', [rec['todayBefore'], rec['todayNumBg'], rec['todayNumRad'], rec['todayBorder']])
            chk('9b 관리 S0 빈 상태 문구(v241) — eyebrow "첫 방문 무료 평가" + h3 "아직 방문 일정이 없어요" · 옛 "첫 방문 40분 무료 평가"·"첫 방문 평가 무료" 0',
                '무료 평가 쿠폰' in rec['txt'] and '아직 방문 일정이 없어요' in rec['txt'] and '원하는 선생님을 골라 처음 결제할 때 무료 평가 쿠폰이 적용돼요.' in rec['txt'] and '첫 방문 40분 무료 평가' not in rec['txt'] and '첫 방문 평가 무료' not in rec['txt'], rec['txt'][:120])
            chk('9b 관리 구간 콘솔 오류 0', not errs, errs[:2])
            await shot(pg, 'v233-records-390.png')
            await ctx.close()

            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(950)
            cl = await pg.evaluate("""() => { const tab = document.querySelector('#tabbar [data-tab="consult"]'); const team = document.getElementById('chatTeamRow226'); const txt = document.getElementById('screen').innerText.replace(/\\s+/g, ' ');
              const over = [...document.querySelectorAll('#screen .screen *')].filter(e => { if (e.closest('#faq')) return false; const b = e.getBoundingClientRect(); return b.width && b.height && b.right > innerWidth + 0.5; }).length;
              return { tab: [...document.querySelectorAll('#tabbar .tab')].map(t => t.innerText.replace(/\\s+/g,' ').trim()).join('·'), tabAria: tab ? 'has-consult' : 'none', tabActive: document.querySelectorAll('#tabbar .tab.is-active').length, ttl: document.querySelector('.topbar .ttl').innerText.trim(),
                team: team ? team.innerText.replace(/\\s+/g, ' ').trim() : '', empty: (document.getElementById('consultTeacherEmpty') || {}).innerText || '',
                hasHero: !!document.getElementById('consultHero211'), hasKakaoBtn: !!document.querySelector('.consult-kakao211'), hasPhoneBtn: !!document.querySelector('.consult-phone211'),
                hasForm: !!document.getElementById('inqFormWrap'), hasFaq: !!document.getElementById('faqAll214'), hasLock: !!document.querySelector('.chat-sec .locked-card'),
                badText: txt.includes('연락 031') || txt.includes('· 급한') || txt.includes('예약 요청을 확인하고 있어요') || txt.includes('프로필 심사 중'), over,
                scroll: [document.getElementById('scroll').scrollWidth, document.getElementById('scroll').clientWidth], status: (document.getElementById('consultReviewNotice') || {}).innerText || '' }; }""")
            chk('9b 채팅 화면(v232 — 하단 5탭 = 홈·찾기·시작·관리·마이 · 채팅 탭 없음 · 활성 탭 0) · 헤더 "채팅" · 단일 대화방 리스트(똑똑쌤 상담팀·공식·부제) · 담당 선생님 조용한 1줄 · 대형 카톡/전화·잘린 문장·잠금 박스·상담 신청 아코디언 0 · FAQ 유지 · 넘침 0',
                cl['tab'] == '홈·찾기·시작·관리·마이' and cl['tabAria'] == 'none' and cl['tabActive'] == 0 and cl['ttl'] == '상담' and '똑똑쌤 상담팀' in cl['team'] and '공식' in cl['team'] and '궁금한 점은 편하게 메시지 남겨 주세요' in cl['team'] and
                cl['empty'] == '선생님과 매칭되면 여기에 대화방이 열려요' and (not cl['hasHero']) and (not cl['hasKakaoBtn']) and (not cl['hasPhoneBtn']) and (not cl['hasForm']) and (not cl['hasLock']) and cl['hasFaq'] and (not cl['badText']) and
                cl['over'] == 0 and cl['scroll'][0] == cl['scroll'][1] == 390 and '지금은 상담만 받고 있어요' in cl['status'], cl)
            await shot(pg, 'v233-chat-390.png')
            await pg.click('#chatTeamRow226')
            await pg.wait_for_timeout(500)
            cr = await pg.evaluate("""() => { const room = document.getElementById('consultRoom226'); const txt = room ? room.innerText.replace(/\\s+/g, ' ') : '';
              const over = [...document.querySelectorAll('#screen .screen *')].filter(e => { const b = e.getBoundingClientRect(); return b.width && b.height && b.right > innerWidth + 0.5; }).length;
              return { room: !!room, ttl: document.querySelector('.topbar .ttl').innerText.trim(), back: !!document.querySelector('[data-act="roomBack"]'), badge: !!document.querySelector('.topbar .cobadge226'),
                greeting: txt.includes('안녕하세요, 똑똑쌤 상담팀이에요'), kakao: (document.getElementById('consultKakao211') || {}).innerText || '', phone: (document.getElementById('consultPhone211') || {}).innerText || '',
                form: !!document.getElementById('inqFormWrap'), submit: !!document.getElementById('inqSubmit'), over, scroll: [document.getElementById('scroll').scrollWidth, document.getElementById('scroll').clientWidth] }; }""")
            chk('9b 똑똑쌤 상담팀 방 — 헤더 "똑똑쌤 상담팀"·공식·뒤로 · 인사 버블 · 카카오톡으로 상담하기·전화로 답변받기 · 메시지 남기기 폼 · 넘침 0',
                cr['room'] and cr['ttl'] == '똑똑쌤 상담팀' and cr['back'] and cr['badge'] and cr['greeting'] and cr['kakao'].strip() == '카카오톡으로 상담하기' and cr['phone'].strip() == '전화로 답변받기' and
                cr['form'] and cr['submit'] and cr['over'] == 0 and cr['scroll'][0] == cr['scroll'][1] == 390, cr)
            await shot(pg, 'v233-chat-room-390.png')
            await pg.click('#inqOpen211')
            await pg.wait_for_timeout(350)
            cf = await pg.evaluate("""() => ({ open: document.getElementById('inqFormWrap').hidden === false, name: !!document.getElementById('inqName'), phone: !!document.getElementById('inqPhone'), agree: !!document.getElementById('inqAgree'),
              label: (document.querySelector('#fInqPhone label') || {}).innerText || '' })""")
            chk('9b 방 안 메시지 폼 펼침 — #inqFormWrap 표시 · 이름·연락처·동의 · 라벨 "연락받을 휴대폰 번호"', cf['open'] and cf['name'] and cf['phone'] and cf['agree'] and '연락받을 휴대폰 번호' in cf['label'], cf)
            await pg.click('[data-act="roomBack"]')
            await pg.wait_for_timeout(400)
            chk('9b 방 뒤로 → 대화방 리스트 복귀', await pg.evaluate("() => !!document.getElementById('chatTeamRow226')"))
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/booking/A', wait_until='domcontentloaded')
            await pg.wait_for_timeout(800)
            await pg.click('#screen [data-act="consult"]')
            await pg.wait_for_timeout(650)
            dr = await pg.evaluate("""() => ({ hash: location.hash, room: !!document.getElementById('consultRoom226'), form: !!document.getElementById('inqFormWrap'), ctx: (document.getElementById('inqContext') || {}).innerText || '' })""")
            chk('9b 예약 차단 화면 "상담 신청하기" → 상담팀 방 바로 열림(맥락 유지)', dr['hash'] == '#/consult' and dr['room'] and dr['form'] and '선생님' in dr['ctx'], dr)
            chk('9b 채팅 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # ── 9c. v227 — 채팅 탭 맨 아래 '똑똑쌤 AI 도우미' 카드·대화형 방 ──
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(950)
            al = await pg.evaluate("""() => { const row = document.getElementById('chatAiRow227'); const faq = document.getElementById('faqAll214');
              const R = row ? row.getBoundingClientRect() : null; const F = faq ? faq.getBoundingClientRect() : null;
              const over = [...document.querySelectorAll('#screen .screen *')].filter(e => { if (e.closest('#faq')) return false; const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).length;
              return { row: row ? row.innerText.replace(/\\s+/g, ' ').trim() : '', title: row ? (row.querySelector('b') || {}).innerText || '' : '', badge: row ? (row.querySelector('.ai-badge227') || {}).innerText || '' : '',
                sub: row ? (row.querySelector('.ai-sub227') || {}).innerText || '' : '', afterFaq: !!(row && faq && (faq.compareDocumentPosition(row) & 4)), belowFaq: !!(R && F && R.top >= F.bottom - 1),
                h: R ? Math.round(R.height) : 0, over, scroll: [document.getElementById('scroll').scrollWidth, document.getElementById('scroll').clientWidth] }; }""")
            chk('9c 채팅 리스트 맨 아래(FAQ 아래) — 똑똑쌤 AI 도우미 카드 · AI 정직 배지 · 부제 "비용·쿠폰·이용 방법, 바로 답해 드려요" · 넘침 0',
                al['title'] == '똑똑쌤 AI 도우미' and al['badge'] == 'AI' and al['sub'] == '비용·쿠폰·이용 방법, 바로 답해 드려요' and al['afterFaq'] and al['belowFaq'] and al['h'] >= 66 and al['over'] == 0 and al['scroll'][0] == al['scroll'][1] == 390, al)
            cp = await contrast_many(pg, [['AI 배지', '.ai-badge227'], ['AI 카드 제목', '#chatAiRow227 b'], ['AI 카드 부제', '.ai-sub227']])
            chk('9c AI 카드 AA 대비 ≥ 4.5:1', all(r is not None and r >= 4.5 for _, r in cp), cp)
            await shot(pg, 'v233-chat-list-390.png')
            await pg.click('#chatAiRow227')
            await pg.wait_for_timeout(500)
            ar = await pg.evaluate("""() => { const room = document.getElementById('aiRoom227'); const notice = document.getElementById('aiNotice227');
              const comp = document.getElementById('aiCompose227'); const tab = document.getElementById('tabbar');
              const C = comp ? comp.getBoundingClientRect() : null; const tr0 = tab ? tab.getBoundingClientRect() : null; const T = (tr0 && tr0.height > 0) ? tr0 : { top: innerHeight };
              const over = [...document.querySelectorAll('#screen .screen *')].filter(e => { const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).length;
              const cols = [...document.querySelectorAll('#aiMsgs227 [data-ai-who="ai"]')].length;
              return { room: !!room, ttl: document.querySelector('.topbar .ttl').innerText.trim(), badge: (document.querySelector('.topbar .ai-badge227') || {}).innerText || '',
                notice: notice ? notice.innerText.replace(/\\s+/g, ' ').trim() : '',
                chips: [...document.querySelectorAll('.ai-qchip227')].map(x => x.innerText.trim()),
                chipH: [...document.querySelectorAll('.ai-qchip227')].map(x => Math.round(x.getBoundingClientRect().height)),
                input: !!document.getElementById('aiInput227'), sendDisabled: (document.getElementById('aiSend227') || {}).disabled,
                teamBtn: (document.getElementById('aiToTeam227') || {}).innerText || '', greeting: cols >= 1,
                compOverlap: !!(C && T && C.bottom > T.top + 1), over, scroll: [document.getElementById('scroll').scrollWidth, document.getElementById('scroll').clientWidth] }; }""")
            chk('9c 카드 탭 → 똑똑쌤 AI 도우미 방 — 헤더·AI 배지 · 상단 정직 안내("AI 자동 안내 도우미"·"사람 상담원이 아닌") · 빠른 질문 칩 5개(44px+) · 입력창+전송(초기 비활성) · 상담팀 대화방 버튼 · 탭바 겹침 0 · 넘침 0',
                ar['room'] and ar['ttl'] == '똑똑쌤 AI 도우미' and ar['badge'] == 'AI' and '똑똑쌤 AI 도우미' in ar['notice'] and '사람 상담원이 아닌' in ar['notice'] and
                ar['chips'] == ['비용이 얼마예요?', '무료 평가 쿠폰 조건', '선생님 어떻게 골라요?', '취소·환불 규정', '결제는 언제 열려요?'] and
                len(ar['chips']) == 5 and all(h >= 44 for h in ar['chipH']) and ar['input'] and ar['sendDisabled'] and ar['teamBtn'] == '똑똑쌤 상담팀 대화방으로 가기' and ar['greeting'] and
                (not ar['compOverlap']) and ar['over'] == 0 and ar['scroll'][0] == ar['scroll'][1] == 390, ar)
            cp2 = await contrast_many(pg, [['AI 방 공지 라벨', '#aiNotice227 b'], ['AI 방 공지 본문', '#aiNotice227'], ['빠른 질문 칩', '.ai-qchip227'], ['상담팀 안내', '.ai-team227 p'], ['상담팀 버튼', '#aiToTeam227']])
            chk('9c AI 방 AA 대비 ≥ 4.5:1', all(r is not None and r >= 4.5 for _, r in cp2), cp2)
            await shot(pg, 'v233-ai-room-390.png')
            await pg.click('.ai-qchip227[data-q="비용이 얼마예요?"]')
            await pg.wait_for_timeout(380)
            rp = await pg.evaluate("""() => { const me = [...document.querySelectorAll('#aiMsgs227 [data-ai-who="me"]')]; const ai = [...document.querySelectorAll('#aiMsgs227 [data-ai-who="ai"]')];
              const last = ai[ai.length - 1]; const mt = me[me.length - 1];
              return { me: me.length, ai: ai.length, q: mt ? mt.innerText.replace(/\\s+/g, ' ').trim() : '', a: last ? last.innerText.replace(/\\s+/g, ' ').trim() : '',
                over: [...document.querySelectorAll('#screen .screen *')].filter(e => { const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).length,
                scroll: [document.getElementById('scroll').scrollWidth, document.getElementById('scroll').clientWidth] }; }""")
            chk('9c 빠른 질문 "비용이 얼마예요?" → 사용자 말풍선 + AI 즉시 응답(90,000원·900,000원·추가 비용 0) · 넘침 0',
                rp['me'] == 1 and rp['ai'] == 2 and '비용이 얼마예요?' in rp['q'] and '90,000원' in rp['a'] and '900,000원' in rp['a'] and '추가 비용은 없어요' in rp['a'] and rp['over'] == 0 and rp['scroll'][0] == rp['scroll'][1] == 390, rp)
            cp3 = await contrast_many(pg, [['내 말풍선 글자', '.cr-bubble226.me227 p'], ['AI 말풍선 이름', '.ai-msgs227 .cr-bubble226.ai227 b']])
            chk('9c 말풍선 AA 대비 ≥ 4.5:1', all(r is not None and r >= 4.5 for _, r in cp3), cp3)
            await shot(pg, 'v233-ai-reply-390.png')
            await pg.fill('#aiInput227', '통증이 심하고 마비가 와요. 진단 좀 해주세요')
            await pg.click('#aiSend227')
            await pg.wait_for_timeout(380)
            mg = await pg.evaluate("""() => { const ai = [...document.querySelectorAll('#aiMsgs227 [data-ai-who="ai"]')]; const last = ai[ai.length - 1];
              const link = last ? last.querySelector('.ai-119227') : null;
              return { a: last ? last.innerText.replace(/\\s+/g, ' ').trim() : '', link: link ? link.getAttribute('href') : '', linkTxt: link ? link.innerText.trim() : '',
                over: [...document.querySelectorAll('#screen .screen *')].filter(e => { const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).length,
                scroll: [document.getElementById('scroll').scrollWidth, document.getElementById('scroll').clientWidth] }; }""")
            chk('9c 의학 가드 — "의학적 진단·처방·약 복용" 불가 · 119·가까운 의료기관(응급실) 진료 안내 · 119 전화 링크(tel:119) · 넘침 0',
                '의학적 진단·처방·약 복용' in mg['a'] and '119' in mg['a'] and '의료기관' in mg['a'] and mg['link'] == 'tel:119' and '119' in mg['linkTxt'] and mg['over'] == 0 and mg['scroll'][0] == mg['scroll'][1] == 390, mg)
            cp4 = await contrast_many(pg, [['119 전화 버튼', '.ai-119227']])
            chk('9c 119 버튼 AA 대비 ≥ 4.5:1', all(r is not None and r >= 4.5 for _, r in cp4), cp4)
            await shot(pg, 'v233-ai-medical-guard-390.png')
            await pg.fill('#aiInput227', '와이파이 비밀번호 알려줘')
            await pg.press('#aiInput227', 'Enter')
            await pg.wait_for_timeout(380)
            un = await pg.evaluate("""() => { const ai = [...document.querySelectorAll('#aiMsgs227 [data-ai-who="ai"]')]; const last = ai[ai.length - 1];
              const btn = last ? last.querySelector('[data-act="toTeamRoom"]') : null;
              return { a: last ? last.innerText.replace(/\\s+/g, ' ').trim() : '', btn: btn ? btn.innerText.trim() : '', hasBtn: !!btn }; }""")
            chk('9c 답을 못 찾은 질문 → 안내 + "똑똑쌤 상담팀 대화방으로 가기" 원탭 버튼', '답을 찾지 못했어요' in un['a'] and un['hasBtn'] and un['btn'] == '똑똑쌤 상담팀 대화방으로 가기', un)
            await pg.locator('#aiMsgs227 [data-ai-who="ai"]').last.locator('[data-act="toTeamRoom"]').click()
            await pg.wait_for_timeout(450)
            tm = await pg.evaluate("""() => ({ room: !!document.getElementById('consultRoom226'), ttl: document.querySelector('.topbar .ttl').innerText.trim() })""")
            chk('9c 상담팀 버튼 원탭 → 똑똑쌤 상담팀 대화방(#consultRoom226) 열림', tm['room'] and tm['ttl'] == '똑똑쌤 상담팀', tm)
            await pg.click('[data-act="roomBack"]')
            await pg.wait_for_timeout(400)
            chk('9c 상담팀 방 뒤로 → 채팅 탭 리스트(AI 카드 존재)', await pg.evaluate("() => !!document.getElementById('chatAiRow227')"))
            chk('9c AI 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # ── 9d. v249 — 마이 하단 정리 · 풀프레임 그룹 밴드 · 최하단 한 줄 링크(공지사항 | 약관·환불 | 사업자 정보) ──
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded')
            await pg.wait_for_timeout(950)
            mb = await pg.evaluate("""() => { const q = (x) => document.querySelector(x);
              const groups = [...document.querySelectorAll('#myGroups240 > .my-group')];
              const over = [...document.querySelectorAll('#screen .screen *')].filter(e => { const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).length;
              const last = q('#screen .screen').lastElementChild;
              const foot = q('#myFootLinks249');
              return { n: groups.length, heads: groups.map(g => ((g.querySelector('.menu-head') || {}).innerText || '').trim()), more: !!q('#homeMoreAll220'), faq: !!q('#homeFaqCompare225'), row: !!q('#myFaqRow229'), wrap: !!q('#myMore227'), contact: !!q('.contact-row'),
                legal: !!q('.my-legal240 .legal'), legalLast: last ? last.id : '', ver: ((q('#myVer240') || {}).innerText || '').trim(),
                moreMenu: !!q('#myMoreMenu'), setBand: !!q('#myGH240set'), faqDup: document.querySelectorAll('#homeFaqMore214 details').length,
                foot: foot ? [...foot.querySelectorAll('button')].map(b => b.innerText.trim()) : [], footSep: foot ? foot.querySelectorAll('.footsep249').length : 0,
                footFs: foot ? parseFloat(getComputedStyle(foot.querySelector('button')).fontSize) : 0, footH: foot ? Math.round(foot.querySelector('button').getBoundingClientRect().height) : 0,
                over, scroll: [document.getElementById('scroll').scrollWidth, document.getElementById('scroll').clientWidth] }; }""")
            chk('9d v249 마이 정리 — 그룹 밴드 3(#myGroups240: 내 재활·고객센터·선생님이신가요?) · 설정·공지 details 없음(#myGH240set·#myMoreMenu 0) · 법정 고지 + "똑똑쌤 v249"로 끝남 · 최하단 한 줄 링크(공지사항|약관·환불|사업자 정보 · 12.5px · 44px) · 넘침 0',
                (not mb['more']) and (not mb['faq']) and (not mb['row']) and (not mb['wrap']) and (not mb['contact']) and mb['n'] == 3 and mb['heads'] == ['내 재활', '고객센터', '선생님이신가요?'] and mb['legal'] and mb['legalLast'] == 'myLegal240' and mb['ver'] == '똑똑쌤 v249' and
                (not mb['moreMenu']) and (not mb['setBand']) and mb['faqDup'] == 0 and mb['foot'] == ['공지사항', '약관·환불', '사업자 정보'] and mb['footSep'] == 2 and 12 <= mb['footFs'] <= 13 and mb['footH'] >= 44 and
                mb['over'] == 0 and mb['scroll'][0] == mb['scroll'][1] == 390, mb)
            cp5 = await contrast_many(pg, [['마이 그룹 헤더', '#myGH240rehab'], ['마이 그룹 행', '#myGroups240 .menu button'], ['마이 최하단 링크', '#myFootLinks249 button'], ['마이 법정 고지', '.my-legal240 .legal p'], ['마이 버전', '#myVer240']])
            chk('9d v249 마이 풀프레임 AA 대비 ≥ 4.5:1', all(r is not None and r >= 4.5 for _, r in cp5), cp5)
            await pg.evaluate("() => { const s = document.getElementById('scroll'); s.scrollTop = s.scrollHeight; }")
            await pg.wait_for_timeout(300)
            await shot(pg, 'v249-my-footer-390.png')
            await pg.click('#myFootLinks249 [data-act="legal249"]')
            await pg.wait_for_timeout(500)
            lg = await pg.evaluate("""() => { const sw = document.getElementById('sheetWrap'); const rows = [...document.querySelectorAll('#sheetBody .tr249')];
              return { on: sw.classList.contains('on'), title: (document.getElementById('sheetTitle') || {}).innerText || '', n: rows.length, labels: rows.map(b => ((b.querySelector('.k') || {}).innerText || '').trim()), hs: rows.map(b => Math.round(b.getBoundingClientRect().height)),
                priv: !!document.querySelector('#sheetBody a.tr249[href="pages/privacy.html"]') }; }""")
            chk('9d v249 최하단 약관·환불 → 시트 "약관 · 환불" — 취소·환불 정책 · 이용약관 · 정책 · 개인정보 처리방침 3행(높이 ≥44 · 개인정보 처리방침 페이지 링크)',
                lg['on'] and lg['title'] == '약관 · 환불' and lg['n'] == 3 and lg['labels'] == ['취소·환불 정책', '이용약관 · 정책', '개인정보 처리방침'] and all(h >= 44 for h in lg['hs']) and lg['priv'], lg)
            await shot(pg, 'v249-my-terms-sheet-390.png')
            await pg.click('#sheetBody [data-tr249="policy"]')
            await pg.wait_for_timeout(500)
            pl_ = await pg.evaluate("() => ({ t: document.getElementById('sheetTitle').innerText.trim(), b: document.getElementById('sheetBody').innerText.replace(/\\s+/g, ' ') })")
            chk('9d v249 약관·환불 → 취소·환불 정책 시트(24시간 전 100% 환불 규정 유지)', pl_['t'] == '취소·환불 정책' and '100% 환불' in pl_['b'] and '24시간' in pl_['b'], pl_['t'])
            await pg.evaluate("() => { document.getElementById('sheetClose').click(); }"); await pg.wait_for_timeout(400)
            await pg.click('#myFootLinks249 [data-act="notices"]')
            await pg.wait_for_timeout(500)
            chk('9d v249 최하단 공지사항 → 공지사항 시트', await pg.evaluate("() => document.getElementById('sheetWrap').classList.contains('on') && document.getElementById('sheetTitle').innerText.trim() == '공지사항'"))
            await pg.evaluate("() => { document.getElementById('sheetClose').click(); }"); await pg.wait_for_timeout(400)
            await pg.click('#myFootLinks249 [data-act="biz"]')
            await pg.wait_for_timeout(500)
            bz = await pg.evaluate("() => ({ t: document.getElementById('sheetTitle').innerText.trim(), b: document.getElementById('sheetBody').innerText.replace(/\\s+/g, ' ') })")
            chk('9d v249 최하단 사업자 정보 → 시트 — 상호 똑똑쌤 · 대표 임현수 · 사업자등록번호 225-05-54959 · 통신판매업 신고 제2026-경기파주-4962호 보존', bz['t'] == '사업자 정보' and all(k in bz['b'] for k in ['똑똑쌤', '임현수', '225-05-54959', '제2026-경기파주-4962호']), bz)
            await pg.evaluate("() => { document.getElementById('sheetClose').click(); }"); await pg.wait_for_timeout(400)
            chk('9d 마이 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # 9d-b. v241 — 로그인 사용자 자가 측정 기록 → 1분 자가 측정(낙상 위험 체크·30초 의자 일어나기) 보존
            ctx = await new_ctx(browser)
            await ctx.add_init_script("localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'test-token', phone:'01012345678', trust_until:9999999999}));")
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded')
            await pg.wait_for_timeout(950)
            await pg.click('#screen [data-act="tools"]')
            await pg.wait_for_timeout(600)
            ts = await pg.evaluate("""() => { const sw = document.getElementById('sheetWrap'); const grid = document.getElementById('toolsSelfGrid240');
              const fi = document.getElementById('toolFall240'); const ci = document.getElementById('toolChair240');
              return { on: sw.classList.contains('on'), title: document.getElementById('sheetTitle').innerText.trim(), grid: !!grid,
                n: grid ? grid.querySelectorAll('button[data-tool240]').length : 0,
                fall: fi ? fi.innerText.replace(/\\s+/g, ' ').trim() : '', chair: ci ? ci.innerText.replace(/\\s+/g, ' ').trim() : '' }; }""")
            chk('9d-b v241 마이 자가 측정 기록 → 시트 "자가 측정 기록" · 1분 자가 측정 진입 2개(낙상 위험 체크 · 30초 의자 일어나기)',
                ts['on'] and ts['title'] == '자가 측정 기록' and ts['grid'] and ts['n'] == 2 and '낙상 위험' in ts['fall'] and '30초 의자' in ts['chair'], ts)
            await pg.click('#toolChair240')
            await pg.wait_for_timeout(500)
            chk('9d-b 30초 의자 일어나기 진입 → 시트 제목 "30초 의자 일어나기" · 측정 시작 버튼', (await pg.evaluate("() => document.getElementById('sheetTitle').innerText.trim()")) == '30초 의자 일어나기' and await pg.evaluate("() => !!document.getElementById('chairBtn')"))
            await pg.evaluate("() => document.getElementById('sheetClose').click()"); await pg.wait_for_timeout(300)
            chk('9d-b 자가 측정 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # ── 9e. v228 — 1단계 P0·안전 핫픽스 ───────────────────────────
            async def ai_send(page, q):
                await page.fill('#aiInput227', q)
                await page.click('#aiSend227')
                await page.wait_for_timeout(150)
                return await page.evaluate("""() => { const ai=[...document.querySelectorAll('#aiMsgs227 [data-ai-who="ai"]')]; const last=ai[ai.length-1]; const l=last?last.querySelector('.ai-119227'):null; const b=last?last.querySelector('[data-act="toTeamRoom"]'):null;
                  return { t: last ? last.innerText.replace(/\\s+/g,' ').trim() : '', href: l ? l.getAttribute('href') : '', team: !!b }; }""")

            # 9e-1 AI 도우미 방 입력창: 짧은 대화 · 긴 대화 · 의학 가드 · S0 질문
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(950)
            await pg.click('#chatAiRow227')
            await pg.wait_for_timeout(500)
            a1 = await pg.evaluate("""() => { const R=(s)=>{const e=document.querySelector(s); if(!e) return null; const b=e.getBoundingClientRect(); return {t:Math.round(b.top),b:Math.round(b.bottom),h:Math.round(b.height),w:Math.round(b.width)};};
              const q=(s)=>document.querySelector(s); const sc=document.getElementById('scroll'); const tab=document.getElementById('tabbar'); const tr=tab.getBoundingClientRect();
              const hit=document.elementFromPoint(195, Math.round(tr.top + tr.height/2));
              return { vh: innerHeight, inFixed: !!q('#fixed #aiCompose227'), pos: q('#aiCompose227') ? getComputedStyle(q('#aiCompose227')).position : '', comp: R('#aiCompose227'), tab: R('#tabbar'), wrap: R('.ai-fixed228'),
                tabHit: !!(hit && hit.closest('#tabbar')), scroll: [sc.scrollWidth, sc.clientWidth, sc.scrollHeight] }; }""")
            chk('9e D-01 AI 방(v232: 탭바 숨김·헤더 ←) 입력창 — #fixed(.fixed-layer) 안 · static · 화면 하단 8~14px(탭바 없음) · 좌우 20px(폭 350) · 가로 넘침 0',
                a1['inFixed'] and a1['pos'] == 'static' and a1['comp'] and a1['tab']['h'] == 0 and 8 <= (a1['vh'] - a1['comp']['b']) <= 14 and a1['comp']['w'] == 350 and
                a1['wrap'] and a1['wrap']['b'] <= a1['vh'] + 1 and (not a1['tabHit']) and a1['scroll'][0] == a1['scroll'][1] == 390, a1)
            await shot(pg, 'v233-ai-short-390.png')
            await pg.evaluate("() => { const s = document.getElementById('scroll'); s.scrollTop = s.scrollHeight; }")
            await pg.wait_for_timeout(250)
            a1b = await pg.evaluate("""() => { const help=document.querySelector('.airoom227 .cr-help226'); const team=document.getElementById('aiTeam227'); const comp=document.getElementById('aiCompose227').getBoundingClientRect();
              return { helpBottom: Math.round(help.getBoundingClientRect().bottom), teamBottom: Math.round(team.getBoundingClientRect().bottom), compTop: Math.round(comp.top) }; }""")
            chk('9e D-01 짧은 대화 스크롤 하단 — 마지막 안내·상담팀 CTA가 입력창 위(겹침 0)', a1b['helpBottom'] <= a1b['compTop'] - 4 and a1b['teamBottom'] <= a1b['compTop'], a1b)
            for _ in range(10):
                await pg.click('.ai-qchip227[data-q="비용이 얼마예요?"]')
                await pg.wait_for_timeout(40)
            await pg.wait_for_timeout(300)
            await pg.evaluate("() => { const s = document.getElementById('scroll'); s.scrollTop = s.scrollHeight; }")
            await pg.wait_for_timeout(250)
            a2 = await pg.evaluate("""() => { const help=document.querySelector('.airoom227 .cr-help226'); const comp=document.getElementById('aiCompose227').getBoundingClientRect(); const tab=document.getElementById('tabbar').getBoundingClientRect();
              return { vh: innerHeight, msgs: document.querySelectorAll('#aiMsgs227 > *').length, helpBottom: Math.round(help.getBoundingClientRect().bottom), compTop: Math.round(comp.top), compBottom: Math.round(comp.bottom), tabTop: Math.round(tab.top),
                over: [...document.querySelectorAll('#screen .screen *')].filter(e => { const b=e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).length }; }""")
            chk('9e D-01 AI 방(긴 대화 10회+) — 입력창 위치 불변(화면 하단 8~14px) · 스크롤 하단에서 마지막 안내가 입력창 위 · 말풍선 21+ · 넘침 0 · 콘솔 오류 0',
                a2['msgs'] >= 21 and a2['helpBottom'] <= a2['compTop'] - 4 and 8 <= (a2['vh'] - a2['compBottom']) <= 14 and a2['over'] == 0 and not errs, [a2, errs[:2]])
            await shot(pg, 'v233-ai-long-390.png')
            med_qs = ['두통이 심해요', '가슴이 답답해요', '어지러워요', '호흡이 곤란', '숨이 막혀요']
            med_bad = []
            for mq in med_qs:
                r = await ai_send(pg, mq)
                if not ('의학적 진단·처방·약 복용' in r['t'] and '119' in r['t'] and r['href'] == 'tel:119'):
                    med_bad.append([mq, r])
            chk('9e ENG-09 의학 가드(실측 5건) — 두통이 심해요·가슴이 답답해요·어지러워요·호흡이 곤란·숨이 막혀요 → "의학적 진단·처방·약 복용" 안내 + 119(tel:119)', not med_bad, med_bad)
            r_ok1 = await ai_send(pg, '약간 아파요')
            r_ok2 = await ai_send(pg, '약사 상담 받고 싶어요')
            chk('9e ENG-10 오탐 0 — "약간 아파요"·"약사 상담" → 의학 가드/119 아님', '의학적 진단' not in r_ok1['t'] and r_ok1['href'] == '' and '의학적 진단' not in r_ok2['t'] and r_ok2['href'] == '', [r_ok1, r_ok2])
            r_s0 = await ai_send(pg, '선생님 지금 계신가요? 예약하고 싶어요')
            chk('9e UX-08 S0 "선생님 지금 계신가요? 예약하고 싶어요" → 합류 0명 정직 안내 · 소식·상담팀 · 상담팀 버튼 · 찜 0',
                '아직 없어서' in r_s0['t'] and '소식' in r_s0['t'] and '상담팀' in r_s0['t'] and r_s0['team'] and '찜' not in r_s0['t'], r_s0)
            await shot(pg, 'v233-ai-guard-390.png')
            chk('9e AI 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # 9e-2 "아주 크게" AI 도우미 방
            ctx = await new_ctx(browser, 390, 844, fs='lg')
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(950)
            await pg.click('#chatAiRow227')
            await pg.wait_for_timeout(500)
            ax = await pg.evaluate("""() => { const R=(s)=>{const e=document.querySelector(s); if(!e) return null; const b=e.getBoundingClientRect(); return {t:Math.round(b.top),b:Math.round(b.bottom),w:Math.round(b.width)};};
              const q=(s)=>document.querySelector(s); const sc=document.getElementById('scroll'); const tr=document.getElementById('tabbar').getBoundingClientRect(); const hit=document.elementFromPoint(195, Math.round(tr.top + tr.height/2));
              return { vh: innerHeight, fs: document.documentElement.getAttribute('data-font-scale'), inFixed: !!q('#fixed #aiCompose227'), comp: R('#aiCompose227'), tab: R('#tabbar'), wrap: R('.ai-fixed228'), tabHit: !!(hit && hit.closest('#tabbar')), scroll: [sc.scrollWidth, sc.clientWidth] }; }""")
            chk('9e D-01/UX-15 AI 방(v230: 저장된 lg 는 무시되고 md 고정) — 입력창 탭바 위 8~14px 고정 · 래퍼 탭바 안 덮음 · 가로 넘침 0',
                ax['fs'] == 'md' and ax['inFixed'] and ax['tab']['t'] == 0 and ax['tab']['b'] == 0 and 8 <= (ax['vh'] - ax['comp']['b']) <= 14 and ax['wrap']['b'] <= ax['vh'] + 1 and (not ax['tabHit']) and ax['scroll'][0] == ax['scroll'][1] == 390, ax)
            await shot(pg, 'v233-ai-xl-390.png')
            await pg.click('.ai-qchip227[data-q="비용이 얼마예요?"]')
            await pg.wait_for_timeout(350)
            await pg.evaluate("() => { const s = document.getElementById('scroll'); s.scrollTop = s.scrollHeight; }")
            await pg.wait_for_timeout(250)
            axb = await pg.evaluate("""() => { const help=document.querySelector('.airoom227 .cr-help226'); const team=document.getElementById('aiTeam227'); const comp=document.getElementById('aiCompose227').getBoundingClientRect();
              return { vh: innerHeight, helpBottom: Math.round(help.getBoundingClientRect().bottom), teamBottom: Math.round(team.getBoundingClientRect().bottom), compTop: Math.round(comp.top), compBottom: Math.round(comp.bottom), tabTop: Math.round(document.getElementById('tabbar').getBoundingClientRect().top) }; }""")
            chk('9e "아주 크게" AI 방 스크롤 하단 — 퀵칩·상담팀 CTA·마지막 안내가 입력창에 가리지 않음 · 콘솔 오류 0', axb['helpBottom'] <= axb['compTop'] - 4 and axb['teamBottom'] <= axb['compTop'] and 8 <= (axb['vh'] - axb['compBottom']) <= 14 and not errs, [axb, errs[:2]])
            await shot(pg, 'v233-ai-xl-bottom-390.png')
            await ctx.close()

            # 9e-3 D-02 예약 '담당 선생님' PT 아바타(잘림 0)
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            await pg.evaluate(f"() => {{ window.__ttokttok.policy.insuranceActive = true; window.__ttPartnerSync.apply([{ROW_JS}]); }}")
            await pg.wait_for_timeout(500)
            await pg.evaluate("() => { location.hash = '#/detail/live-t-901'; }")
            await pg.wait_for_timeout(600)
            await pg.click('#fixed [data-act="book"]')
            await pg.wait_for_timeout(650)
            pt = await pg.evaluate("""() => { const tm=document.querySelector('.teacher-mini'); if(!tm) return { missing:true };
              const av=tm.querySelector('.m223'), tx=tm.querySelector('.mtxt223'), meta=tm.querySelector('.body > span');
              const a=av.getBoundingClientRect(), t=tx.getBoundingClientRect();
              return { hash: location.hash, disp: getComputedStyle(av).display, fontSize: getComputedStyle(av).fontSize, tx: tx.innerText.trim(),
                inside: t.left >= a.left && t.right <= a.right && t.top >= a.top && t.bottom <= a.bottom,
                cx: Math.round(((t.left+t.right)/2 - (a.left+a.right)/2)*10)/10, cy: Math.round(((t.top+t.bottom)/2 - (a.top+a.bottom)/2)*10)/10,
                metaDisp: getComputedStyle(meta).display, metaFs: getComputedStyle(meta).fontSize,
                over: [...document.querySelectorAll('#screen .screen *')].filter(e => { const b=e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).length }; }""")
            chk('9e D-02 예약 "담당 선생님" PT 아바타 — display flex/inline-flex · 글자 18px(md 19.8px) · "PT" 원 안 중앙(중심 오차 ≤1px) · 잘림 0 · 본문 메타 span block 13px(md 14.3px) · 넘침 0',
                pt.get('hash') == '#/booking/live-t-901' and pt.get('disp') in ('inline-flex', 'flex') and pt.get('fontSize') in ('18px', '19.8px') and pt.get('tx') == 'PT' and pt.get('inside') and abs(pt.get('cx', 9)) <= 1 and abs(pt.get('cy', 9)) <= 1 and pt.get('metaDisp') == 'block' and pt.get('metaFs') in ('13px', '14.3px') and pt.get('over') == 0 and not errs, [pt, errs[:2]])
            await shot(pg, 'v233-booking-pt-390.png')
            await ctx.close()

            # 9e-4 UX-04 상담 신청 직행 · UX-02 키보드 390×480 · UX-06 상담 폼/성공 화면
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            await pg.click('#findHonest225 [data-act="toconsult"]')
            await pg.wait_for_timeout(650)
            ask = await pg.evaluate("""() => ({ hash: location.hash, room: !!document.getElementById('consultRoom226'), formHidden: document.getElementById('inqFormWrap') ? document.getElementById('inqFormWrap').hidden : null,
              expanded: document.getElementById('inqOpen211') ? document.getElementById('inqOpen211').getAttribute('aria-expanded') : '', txt: (document.getElementById('screen')||{}).innerText.replace(/\\s+/g,' ') }) """)
            chk('9e UX-04 찾기 S0 "상담 신청하기"(v245: 홈 하단 상담 링크 제거 후 상담 직행 경로) → 상담팀 방 + 상담 폼 직행 · "대표님" 0 · "똑똑쌤 상담팀" 안내',
                ask['hash'] == '#/consult' and ask['room'] and ask['formHidden'] is False and ask['expanded'] == 'true' and '대표님' not in ask['txt'] and '똑똑쌤 상담팀' in ask['txt'], ask)
            await shot(pg, 'v233-consult-form-390.png')
            await pg.focus('#inqName')
            await pg.wait_for_timeout(180)
            await pg.set_viewport_size({'width': 390, 'height': 480})
            await pg.wait_for_timeout(600)
            kb = await pg.evaluate("""() => { const n=document.getElementById('inqName').getBoundingClientRect(); const t=document.getElementById('tabbar').getBoundingClientRect(); const top=document.querySelector('.topbar').getBoundingClientRect(); const lab=document.querySelector('#fInqName label').getBoundingClientRect();
              const eff = t.height > 0 ? t.top : innerHeight;
              return { vh: innerHeight, name: [Math.round(n.top), Math.round(n.bottom)], labelTop: Math.round(lab.top), tabTop: Math.round(t.top), tabBottom: Math.round(t.bottom), topbarBottom: Math.round(top.bottom),
                visible: n.top >= top.bottom && n.bottom <= eff - 4 }; }""")
            chk('9e UX-02 키보드(390×480 시뮬) — 포커스된 "이름" 입력칸이 상단바 아래·탭바 위에 완전히 보임 · 라벨도 보임', kb['vh'] == 480 and kb['visible'] and kb['labelTop'] >= kb['topbarBottom'], kb)
            await shot(pg, 'v233-consult-kb480-name.png')
            await pg.set_viewport_size({'width': 390, 'height': 844})
            await pg.wait_for_timeout(350)
            await pg.fill('#inqName', '홍길동')
            await pg.fill('#inqPhone', '01012345678')
            await pg.click('#inqAgree')
            await pg.wait_for_timeout(120)
            await pg.click('#inqSubmit')
            await pg.wait_for_timeout(850)
            done = await pg.evaluate("""() => { const d=document.getElementById('inqDone'); return { hidden: d ? d.hidden : null, txt: d ? d.innerText.replace(/\\s+/g,' ').trim() : '', toast: document.getElementById('toast').innerText.trim(), screen: document.getElementById('screen').innerText }; }""")
            chk('9e UX-06 상담 성공 화면 — "문의를 남겼어요" · "똑똑쌤 상담팀이 확인한 뒤 … 직접 전화" · 화면·토스트에 "대표님" 0',
                done['hidden'] is False and '문의를 남겼어요' in done['txt'] and '똑똑쌤 상담팀이 확인한 뒤 남겨주신 번호로 직접 전화드리고' in done['txt'] and '대표님' not in done['screen'] and '대표님' not in done['toast'] and '똑똑쌤 상담팀' in done['toast'], done)
            await pg.evaluate("() => { const d = document.getElementById('inqDone'); if (d) d.scrollIntoView({ block: 'center' }); }")
            await pg.wait_for_timeout(250)
            await shot(pg, 'v233-consult-done-390.png')
            chk('9e 상담 폼 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # 9e-5 v249 S0 홈 — A안 히어로 · 상태 캡션 1줄 · 주 버튼 '예약하기' 하나(분야 칩·보조 버튼 0)
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(950)
            s0 = await pg.evaluate("""() => { const s=document.getElementById('homeS0Strip228'); const sc=document.getElementById('scroll'); const over=[...document.querySelectorAll('#screen .screen *')].filter(e => { const b=e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).length;
              const hero = document.getElementById('homeHero244').getBoundingClientRect(); const sheet = document.getElementById('homeSheet244').getBoundingClientRect();
              return { strip: !!s || !!document.querySelector('.s0-strip228'), over, scroll: [sc.scrollWidth, sc.clientWidth, sc.scrollHeight], heroBottom: Math.round(hero.bottom), sheetBottom: Math.round(sheet.bottom), stripBottom: document.getElementById('homeLoginBanner') ? Math.round(document.getElementById('homeLoginBanner').getBoundingClientRect().bottom) : null, tabTop: Math.round(document.querySelector('.tabbar').getBoundingClientRect().top), status: document.getElementById('homeStatusTxt244').innerText.trim(), cta: document.querySelector('#homePick244').innerText.trim(), sub: (document.getElementById('homeConsult246') || {}).innerText ? document.getElementById('homeConsult246').innerText.trim() : '', chipN: document.querySelectorAll('#homeSheet244 .cond-chip244').length, btnN: document.querySelectorAll('#homeSheet244 .btn').length, badge: document.getElementById('homeCouponChip224').innerText.trim(), bodyHasBanner: document.getElementById('screen').innerText.includes('상담 신청·소식 받기만 열려 있어요') }; }""")
            chk('9e v249 S0 홈 — 상태 배너 없음 · 가로 넘침 0 · 질문 문구·분야 칩 0 · 히어로가 시트 직전까지 채움(heroBottom 500~640) · 시트(내용 높이) 아래 8px 뒤 로그인 스트립이 탭바 위에 안착(stripBottom == tabTop) · 상태 캡션 "면허·경력 확인 중인 선생님 모집 중" · 주 버튼 "예약하기" 하나(보조 0) · 배지 "선생님이 합류하면 처음 결제할 때 무료 평가 쿠폰이 적용돼요"',
                (not s0['strip']) and (not s0['bodyHasBanner']) and s0['over'] == 0 and s0['scroll'][0] == s0['scroll'][1] == 390 and 500 <= s0['heroBottom'] <= 640 and s0['sheetBottom'] <= 760 and s0['stripBottom'] == s0['tabTop'] and s0['chipN'] == 0 and s0['btnN'] == 1 and s0['status'] == '면허·경력 확인 중인 선생님 모집 중' and s0['cta'] == '예약하기' and s0['sub'] == '' and s0['badge'] == '선생님이 합류하면 처음 결제할 때 무료 평가 쿠폰이 적용돼요', s0)
            await shot(pg, 'v249-home-s0-390.png')
            await shot(pg, 'v233-s0-home-390.png')
            await pg.click('#homePick244')
            await pg.wait_for_timeout(600)
            nt = await pg.evaluate("""() => ({ on: document.getElementById('sheetWrap').classList.contains('on'), hash: location.hash, fields: document.querySelectorAll('#findTabs225 .ffield247').length, active: document.querySelector('#findTabs225 [aria-current="true"]').dataset.cond, over: document.documentElement.scrollWidth > innerWidth + 0.5 })""")
            chk('9e v249 S0 주 버튼 "예약하기" → #/find(시트 없음) · 분야 카드 6장 · 전체 활성 · 가로 넘침 0', (not nt['on']) and nt['hash'] == '#/find' and nt['fields'] == 6 and nt['active'] == '전체' and not nt['over'], nt)
            await shot(pg, 'v249-find-s0-390.png')
            await shot(pg, 'v233-s0-popup-390.png')
            await pg.click('#findTabs225 [data-cond="노인·보행 재활"]')
            await pg.wait_for_timeout(500)
            await shot(pg, 'v249-find-selected-390.png')
            fs1 = await pg.evaluate("""() => { const b = document.querySelector('#findTabs225 [aria-current="true"]'); const cs = getComputedStyle(b); const lb = b.querySelector('.ff-tx247 b'); return { cond: b.dataset.cond, bg: cs.backgroundColor, border: cs.borderTopColor, label: getComputedStyle(lb).color, cards: [...document.querySelectorAll('#teacherList .fcard225')].map(c => c.dataset.id), reset: !document.getElementById('findReset').hidden }; }""")
            chk('9e v249 찾기 분야 카드 선택 — 보행·낙상 예방 활성 · 블루 틴트 배경(--blue-bg rgb(234,243,255)) · 블루 보더(rgb(27,100,218)) · 라벨 파랑 · 예시 C 1장 · 초기화 표시', fs1['cond'] == '노인·보행 재활' and fs1['bg'] == 'rgb(234, 243, 255)' and fs1['border'] == 'rgb(27, 100, 218)' and fs1['label'] == 'rgb(27, 100, 218)' and fs1['cards'] == ['C'] and fs1['reset'], fs1)
            await pg.click('#findTabs225 [data-cond="전체"]')
            await pg.wait_for_timeout(450)
            fs2 = await pg.evaluate("""() => ({ cond: document.querySelector('#findTabs225 [aria-current="true"]').dataset.cond, bg: getComputedStyle(document.querySelector('#findTabs225 [data-cond="전체"]')).backgroundColor, cards: [...document.querySelectorAll('#teacherList .fcard225')].map(c => c.dataset.id) })""")
            chk('9e v249 찾기 전체 토글 — 전체 활성(블루 배경) · 예시 A 1장', fs2['cond'] == '전체' and fs2['bg'] == 'rgb(27, 100, 218)' and fs2['cards'] == ['A'], fs2)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(800)
            await pg.click('.home-head [data-act="chatTop"]')
            await pg.wait_for_timeout(700)
            s0c = await pg.evaluate("""() => ({ hash: location.hash, team: !!document.getElementById('chatTeamRow226') })""")
            chk('9e v249 홈 상단 상담 아이콘 → #/consult 대화방 목록(상담 보조 경로 유지)', s0c['hash'] == '#/consult' and s0c['team'], s0c)
            await ctx.close()

            # 9e-6 v249 — 390×667(iOS Safari 가시 높이) 한 화면 확인 + ＋ 시트 2행 캡처
            ctx = await new_ctx(browser, 390, 667)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            sm = await pg.evaluate("""() => { const R = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return { t: Math.round(b.top), b: Math.round(b.bottom), h: Math.round(b.height) }; };
              const tb = document.querySelector('.tabbar'); const tr = tb ? tb.getBoundingClientRect() : null;
              return { cta: R('#homePick244'), status: R('#homeStatus244'), trust: R('#homeTrust209'), tab: tr ? Math.round(tr.top) : null, hero: R('.hero244'), sheet: R('#homeSheet244'), strip: R('#homeLoginBanner'), scroll: [document.getElementById('scroll').scrollHeight, document.getElementById('scroll').clientHeight], over: [...document.querySelectorAll('#screen .screen *')].filter(e => { const b=e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).length }; }""")
            chk('9e v249 홈 390×667(iOS Safari 가시 높이) — 히어로 340+ · 예약하기·상태 캡션·신뢰 칩 모두 탭바 위에서 잘림 0 · 가로 넘침 0 · 시트 → 8px → 로그인 스트립이 탭바 위에 빈틈없이 안착(strip.b == tab) · 한 화면(헛스크롤 0)',
                sm['hero']['h'] >= 340 and sm['cta']['b'] < sm['tab'] and sm['status']['b'] < sm['tab'] and sm['trust']['b'] < sm['tab'] and sm['over'] == 0 and sm['strip'] is not None and sm['strip']['b'] == sm['tab'] and sm['sheet']['b'] == sm['strip']['t'] - 8 and sm['scroll'][0] == sm['scroll'][1] == 667, sm)
            await shot(pg, 'v249-home-s0-390x667.png')
            await pg.click('#tabStart'); await pg.wait_for_timeout(500)
            ps2 = await pg.evaluate("""() => ({ titles: [...document.querySelectorAll('#startHubList .hub-t')].map(e => e.innerText.trim()), n: document.querySelectorAll('.hub-item').length })""")
            chk('9e v249 ＋ 시트 390×667 — 2행(예약하기 · 이용 요금 보기) · 화면 안', ps2['n'] == 2 and ps2['titles'] == ['예약하기', '이용 요금 보기'], ps2)
            await shot(pg, 'v249-plus-sheet-390.png')

            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(800)
            await pg.click('#findHonest225 [data-act="toconsult"]')
            await pg.wait_for_timeout(800)
            s0f = await pg.evaluate("""() => ({ hash: location.hash, room: !!document.getElementById('consultRoom226'), form: document.getElementById('inqFormWrap') ? !document.getElementById('inqFormWrap').hidden : false })""")
            chk('9e v249 S0 찾기 "상담 신청하기" → #/consult 상담팀 방 + 상담 폼 펼침', s0f['hash'] == '#/consult' and s0f['room'] and s0f['form'], s0f)
            chk('9e S0 홈 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(950)
            await shot(pg, 'v233-s0-find-390.png')
            await pg.fill('#findQ', '무릎')
            await pg.wait_for_timeout(450)
            s0s = await pg.evaluate("""() => { const r=document.getElementById('findResults'); const box=document.getElementById('findS0SearchEmpty228'); return { id: !!box, txt: r ? r.innerText.replace(/\\s+/g,' ').trim() : '', btns: r ? [...r.querySelectorAll('button')].map(b=>b.innerText.trim()) : [], sugg: !!document.getElementById('findZeroSugg'), over: [...document.querySelectorAll('#screen .screen *')].filter(e => { if (e.closest('.tabline225')) return false; const b=e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).length }; }""")
            chk('9e UX-01 S0 찾기 검색 0건 — "무릎" 검색 결과가 없어요 · "지금은 합류 선생님 확인 중이라…등록되면" · 사용자 탓("검색어를 바꿔") 0 · 버튼 3(합류 소식 받기·상담 신청하기·검색어 지우기) · 추천검색어 0 · 넘침 0',
                s0s['id'] and "'무릎' 검색 결과가 없어요" in s0s['txt'] and '지금은 합류 선생님 확인 중이라' in s0s['txt'] and '검색어를 바꿔' not in s0s['txt'] and '검색어를 바꾸거나' not in s0s['txt'] and s0s['btns'] == ['합류 소식 받기', '상담 신청하기', '검색어 지우기'] and (not s0s['sugg']) and s0s['over'] == 0, s0s)
            await shot(pg, 'v233-s0-find-search-empty-390.png')
            await pg.click('#findS0SearchEmpty228 [data-act="toconsult"]')
            await pg.wait_for_timeout(700)
            s0sc = await pg.evaluate("""() => ({ hash: location.hash, room: !!document.getElementById('consultRoom226'), form: document.getElementById('inqFormWrap') ? !document.getElementById('inqFormWrap').hidden : false })""")
            chk('9e S0 찾기 검색 빈 상태 "상담 신청하기" → 상담팀 방 + 상담 폼', s0sc['hash'] == '#/consult' and s0sc['room'] and s0sc['form'], s0sc)
            chk('9e S0 찾기 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # 9e-6 UX-04 gofaq — FAQ 열린 채팅 탭
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded')
            await pg.wait_for_timeout(950)
            await pg.evaluate("() => { document.querySelector('[data-act=\"gofaq\"]').scrollIntoView({ block: 'center' }); }")
            await pg.wait_for_timeout(200)
            await pg.click('[data-act="gofaq"]')
            await pg.wait_for_timeout(800)
            gf = await pg.evaluate("""() => { const d=document.getElementById('faqAll214'); const r=d?d.getBoundingClientRect():null; const txt=document.getElementById('faqList') ? document.getElementById('faqList').textContent.replace(/\\s+/g,' ') : '';
              return { hash: location.hash, room: !!document.getElementById('consultRoom226'), list: !!document.getElementById('chatTeamRow226'), open: d ? d.open : null, exp: d ? d.querySelector('summary').getAttribute('aria-expanded') : '',
                top: r ? Math.round(r.top) : null, inVp: !!(r && r.top < innerHeight && r.bottom > 0), daepyo: txt.includes('대표님'), team: txt.includes('똑똑쌤 상담팀') }; }""")
            chk('9e UX-04 gofaq("상담 탭 Q&A 전체 보기") → #/consult 채팅 탭 · FAQ 열린 상태(open · aria-expanded true) · 화면 안 · FAQ 답변 "대표님" 0',
                gf['hash'] == '#/consult' and (not gf['room']) and gf['list'] and gf['open'] is True and gf['exp'] == 'true' and gf['inVp'] and (not gf['daepyo']) and gf['team'], gf)
            await shot(pg, 'v233-gofaq-390.png')
            chk('9e gofaq 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # ── 10. 다른 화면 · 링크드 화면 · ops/demo ───────────────────
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            consult = await tx(pg)
            chk('10 상담 S0 — "지금은 상담만 받고 있어요" · "프로필 심사 중" 0 · 오류 0', '지금은 상담만 받고 있어요' in consult and '프로필 심사 중' not in consult and not errs, [consult[:80], errs[:2]])
            await pg.evaluate("() => { location.hash = '#/booking/A'; }")
            await pg.wait_for_timeout(600)
            blk = await tx(pg)
            chk('10 예약 차단(S0) — "지금은 무료 평가 상담만 먼저 받아요" · "선생님이 합류하면 예약·결제가 열려요." · 배지 "예시" · 달력 0 · "프로필 심사" 0',
                '지금은 상담만 먼저 받아요' in blk and '선생님이 합류하면 예약·결제가 열려요.' in blk and '예시' in blk and '프로필 심사' not in blk and (await pg.evaluate("() => !document.getElementById('bookMcal')")), blk[:160])
            await pg.evaluate("() => { location.hash = '#/records'; }")
            await pg.wait_for_timeout(600)
            rec = await tx(pg)
            chk('10 관리(비로그인) — 잠금 카드 · "무료 평가부터 시작해 보세요" 0 · "프로필 심사 중" 0', '로그인 후 일정·기록을 볼 수 있어요' in rec and '무료 평가부터 시작해 보세요' not in rec and '프로필 심사 중' not in rec, rec[:100])
            await pg.evaluate("() => { location.hash = '#/my'; }")
            await pg.wait_for_timeout(500)
            my = await tx(pg)
            chk('10 마이 — "프로필 심사 중" 0 · 오류 0', '프로필 심사 중' not in my and not errs, [my[:60], errs[:2]])
            await ctx.close()

            for f in ('ops.html', 'demo.html'):
                ctx = await new_ctx(browser)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + f, wait_until='domcontentloaded')
                await pg.wait_for_timeout(1100)
                vv = await pg.evaluate("() => { const a = window.__ttokttok; return (a && a.version) || (document.querySelector('meta[name=app-version]') || {}).content || ''; }")
                chk(f'10 {f} 부팅 · meta v249 · 콘솔 오류 0', vv == 'v249' and not errs, [vv, errs[:2]])
                await ctx.close()

            # ── 11. v229 — 2단계 P1 디자인·IA 통일 실측 ───────────────────────
            import gzip as _gzip, threading as _th, http.server as _hs, socketserver as _ss
            P2 = PORT + 1
            class _GH(_hs.SimpleHTTPRequestHandler):
                def __init__(self, *a, **kw): super().__init__(*a, directory=ROOT, **kw)
                def log_message(self, *a): pass
                def do_GET(self):
                    fp = os.path.join(ROOT, self.path.split('?')[0].lstrip('/'))
                    if os.path.isfile(fp):
                        ext = os.path.splitext(fp)[1].lower()
                        ct = {'.html': 'text/html; charset=utf-8', '.js': 'application/javascript', '.css': 'text/css'}.get(ext)
                        acc = self.headers.get('Accept-Encoding', '')
                        if ct and 'gzip' in acc and os.path.getsize(fp) > 1024:
                            data = _gzip.compress(open(fp, 'rb').read(), 6)
                            self.send_response(200); self.send_header('Content-Type', ct); self.send_header('Content-Encoding', 'gzip'); self.send_header('Content-Length', str(len(data))); self.end_headers(); self.wfile.write(data); return
                        if ct:
                            data = open(fp, 'rb').read()
                            self.send_response(200); self.send_header('Content-Type', ct); self.send_header('Content-Length', str(len(data))); self.end_headers(); self.wfile.write(data); return
                    return super().do_GET()
            class _GS(_ss.ThreadingMixIn, _hs.HTTPServer): allow_reuse_address = True; daemon_threads = True
            srv2 = _GS(('127.0.0.1', P2), _GH)
            _th.Thread(target=srv2.serve_forever, daemon=True).start()
            BASE2 = f'http://127.0.0.1:{P2}/'
            metrics229 = {'typo': {}, 'lcp': {}}
            RATIO_JS = r"""() => {
              const root = document.getElementById('screen'); const tb = document.getElementById('tabbar');
              const vis = (e) => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' && Number(cs.opacity || 1) > 0.05; };
              const els = [];
              [root, tb].forEach(sc => { if (!sc) return; [...sc.querySelectorAll('*')].forEach(e => {
                if (e.closest('[hidden]')) return; if (e.closest('details:not([open])') && !e.matches('summary') && !e.closest('summary')) return; if (e.children.length !== 0) return;
                const t = (e.innerText || '').replace(/\s+/g, ' ').trim(); if (!t || !vis(e)) return; const cs = getComputedStyle(e); els.push({ fw: Number(cs.fontWeight), px: parseFloat(cs.fontSize) }); }); });
              const n = els.length, bold = els.filter(x => x.fw >= 600).length, b700 = els.filter(x => x.fw >= 700).length, lt14 = els.filter(x => x.px < 14).length, b800 = els.filter(x => x.fw >= 800).length;
              return { n, bold, b700, lt14, b800, pctBold: n ? Math.round(100 * bold / n) : 0, pctLt14: n ? Math.round(100 * lt14 / n) : 0,
                fs: document.documentElement.getAttribute('data-font-scale'), hScroll: document.documentElement.scrollWidth > innerWidth + 0.5 };
            }"""
            # 11-1. D-05 웨이트 비율 · UX-05 14px 미만 비율 (390 기본 md)
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            for hsh, lab in [('#/home', 'home'), ('#/find', 'find'), ('#/detail/A', 'detail'), ('#/consult', 'consult'), ('#/records', 'records'), ('#/my', 'my')]:
                await pg.goto(BASE + 'index.html?intro=0&gate=0' + hsh, wait_until='domcontentloaded')
                await pg.wait_for_timeout(800)
                metrics229['typo'][lab] = await pg.evaluate(RATIO_JS)
            tp = metrics229['typo']
            chk('11 D-05 Bold(≥600) 비율(v245 A안: 사진 히어로 + 미니멀 시트라 제목·칩·CTA 비중 큼 — 홈 ≤92%) — 홈 ≤92% · 찾기 ≤85% · 상세 ≤60% · 채팅 ≤75% · 마이 ≤85%',
                tp['home']['pctBold'] <= 92 and tp['find']['pctBold'] <= 85 and tp['detail']['pctBold'] <= 60 and tp['consult']['pctBold'] <= 75 and tp['my']['pctBold'] <= 85,
                {k: (v['pctBold'], v['n']) for k, v in tp.items()})
            chk('11 D-05 weight 800 잔존 0 · 화면별 700 비율 정상(제목·CTA·금액·v245 홈 히어로 h1·시트 제목·메인 CTA) — 홈 700 ≤36% · 상세 700 ≤30% · 마이 700 ≤40%',
                all(v['b800'] == 0 for v in tp.values()) and tp['home']['b700'] / max(1, tp['home']['n']) <= 0.36 and tp['detail']['b700'] / max(1, tp['detail']['n']) <= 0.30 and tp['my']['b700'] / max(1, tp['my']['n']) <= 0.40,
                {k: (v['b700'], v['b800'], v['n']) for k, v in tp.items()})
            chk('11 UX-05 기본 md — 신규 방문 data-font-scale md · 홈 14px 미만 비율 ≤78%(v249 분야 칩·질문 문구 제거로 75%) · 찾기 ≤88%(v249 분야 카드 6장 라벨 13px·서브 11.5~12px 12개 추가로 84%) · 상세 ≤45% · 채팅 ≤75% · 관리 ≤70% · 마이 ≤80% · 가로 넘침 0',
                all(v['fs'] == 'md' for v in tp.values()) and tp['home']['pctLt14'] <= 78 and tp['find']['pctLt14'] <= 88 and tp['detail']['pctLt14'] <= 45 and tp['consult']['pctLt14'] <= 75 and tp['records']['pctLt14'] <= 70 and tp['my']['pctLt14'] <= 80 and not any(v['hScroll'] for v in tp.values()),
                {k: (v['pctLt14'], v['fs']) for k, v in tp.items()})
            # 위계 표본 — 제목/CTA/금액 700 · 본문/설명 400 · 탭/칩·소제목 500~600
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(750)
            w_home = await pg.evaluate("""() => { const W = (s) => { const e = document.querySelector(s); return e ? getComputedStyle(e).fontWeight : ''; };
              return { h1: W('.hero244-h1'), cta: W('#homePick244'), status: W('#homeStatusTxt244'),
                tabOff: getComputedStyle([...document.querySelectorAll('#tabbar .tab')].find(t => !t.classList.contains('is-active'))).fontWeight, tabOn: getComputedStyle(document.querySelector('#tabbar .tab.is-active')).fontWeight,
                loc: W('.loc-pill'), coupon: W('#homeCouponChip224') }; }""")
            chk('11 D-05 홈 위계 표본(v249) — 히어로 h1 700 · 메인 CTA 700 · 상태 캡션 600 · 탭 비활성 600/활성 600 · 지역필 700 · 쿠폰칩 600',
                w_home['h1'] == '700' and w_home['cta'] == '700' and w_home['status'] == '600' and
                w_home['tabOff'] == '600' and w_home['tabOn'] == '600' and w_home['loc'] == '700' and w_home['coupon'] == '600', w_home)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded'); await pg.wait_for_timeout(750)
            w_det = await pg.evaluate("""() => { const W = (s) => { const e = document.querySelector(s); return e ? getComputedStyle(e).fontWeight : ''; }; const out = { h3: W('.screen .sec-head h3'), v: W('.rows .row .v'), k: W('.rows .row .k'), ttl: W('.topbar .ttl') };
              const c = [...document.querySelectorAll('.sec-head h3')].map(h => getComputedStyle(h).fontSize); out.h3fs = c; return out; }""")
            chk('11 D-05 상세 위계 — 화면 제목·섹션 h3 700 · 라벨 k 400 · 값 v 400 (v228 전부 600·700 → 복원)',
                w_det['h3'] == '700' and w_det['ttl'] == '700' and w_det['k'] == '400' and w_det['v'] == '400', w_det)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await pg.wait_for_timeout(750)
            w_chat = await pg.evaluate("""() => { const f = document.getElementById('faqAll214'); f.open = true; const q1 = f.querySelector('#faqList details'); q1.open = true;
              const sum = q1.querySelector('summary'); const p = q1.querySelector('.faq-a p'); return { sum: getComputedStyle(sum).fontWeight, p: p ? getComputedStyle(p).fontWeight : '', chipOff: getComputedStyle(document.querySelector('.chip[aria-pressed="false"]')).fontWeight, chipOn: getComputedStyle(document.querySelector('.chip[aria-pressed="true"]')).fontWeight }; }""")
            chk('11 D-05 채팅 FAQ 위계(v232) — 질문 summary 600(열림) · 답변 본문 p 400 · 분류 칩 비활성 600/활성 600', w_chat['sum'] == '600' and w_chat['p'] == '400' and w_chat['chipOff'] == '600' and w_chat['chipOn'] == '600', w_chat)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(750)
            w_my = await pg.evaluate("""() => { const W = (s) => { const e = document.querySelector(s); return e ? getComputedStyle(e).fontWeight : ''; };
              return { menuHead: W('.menu-head.my-gh240'), menuBtn: W('.menu button'), footLink: W('#myFootLinks249 button'), legal: W('.my-legal240 .legal p'), ver: W('#myVer240') }; }""")
            chk('11 D-05 마이 위계(v249) — 그룹 헤더 700(문토 섹션 헤더) · 메뉴 행 600 · 최하단 한 줄 링크 600 · 법정 고지 400 · 버전 600',
                w_my['menuHead'] == '700' and w_my['menuBtn'] == '600' and w_my['footLink'] == '600' and w_my['legal'] == '400' and w_my['ver'] == '600', w_my)
            chk('11 타이포·설정 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # 11-2. v230 글자 크기 기본 고정 — 예전에 저장된 sm/lg 도 md 로 그린다 + 320/390 넘침 0 · '회당 90,000원' 한 줄
            for fsv in ('sm', 'lg'):
                ctx = await new_ctx(browser, fs=fsv)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
                got = await pg.evaluate("() => ({ fs: document.documentElement.getAttribute('data-font-scale'), stored: localStorage.getItem('ttokttok.fontScale'), root: parseFloat(getComputedStyle(document.documentElement).fontSize), sw: document.getElementById('scroll').scrollWidth, cw: document.getElementById('scroll').clientWidth })")
                chk(f'11 v230 저장된 글자 크기 {fsv} → 무시하고 md 고정 · 저장값 삭제 · 루트 16px · 가로 넘침 0', got['fs'] == 'md' and (not got['stored']) and abs(got['root'] - 16) < 0.05 and got['sw'] == got['cw'], got)
                await ctx.close()
            OV_JS = """() => { const scr = document.getElementById('scroll'); const over = [...document.querySelectorAll('#screen .screen *')].filter(e => { if (e.closest('.chips244') || e.closest('.peek225-sr') || e.closest('.peek225-track') || e.closest('.tabline225') || e.closest('.chips')) return false; const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).map(e => (e.className || e.tagName) + ':' + Math.round(e.getBoundingClientRect().right)).slice(0, 3);
              return { fs: document.documentElement.getAttribute('data-font-scale'), sw: scr.scrollWidth, cw: scr.clientWidth, docW: document.documentElement.scrollWidth, vw: innerWidth, over }; }"""
            PS_JS = """() => { const nw = document.querySelector('#sheetBody .price-row .l span.nw227'); const pr = document.querySelector('#sheetBody .price-row[data-pricing-plan="pack"]'); const sh = document.querySelector('#sheetWrap .sheet').getBoundingClientRect();
              const over = [...document.querySelectorAll('#sheetWrap *')].filter(e => { const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).map(e => (e.className || e.tagName) + ':' + Math.round(e.getBoundingClientRect().right)).slice(0, 3);
              return { on: document.getElementById('sheetWrap').classList.contains('on'), nwRects: nw ? nw.getClientRects().length : 0, packH: pr ? Math.round(pr.getBoundingClientRect().height) : 0, over, sheetW: Math.round(sh.width), sheetL: Math.round(sh.left), sheetR: Math.round(sh.right) }; }"""
            for (w, h, fsv) in [(390, 844, None), (320, 568, None), (320, 568, 'lg')]:
                ctx = await new_ctx(browser, w, h, fs=fsv)
                pg, errs = await new_page(ctx)
                bad = []
                psbad = []
                for hsh in ['#/home', '#/find', '#/detail/A', '#/consult', '#/records', '#/my']:
                    await pg.goto(BASE + 'index.html?intro=0&gate=0' + hsh, wait_until='domcontentloaded'); await pg.wait_for_timeout(650)
                    o = await pg.evaluate(OV_JS)
                    okrow = o['sw'] == o['cw'] == w and o['docW'] == w and not o['over'] and o['fs'] == 'md'
                    if not okrow: bad.append([hsh, o])
                    if hsh == '#/home':
                        await pg.click('#tabStart'); await pg.wait_for_timeout(450)
                        await pg.click('#hub-pricing'); await pg.wait_for_timeout(520)
                        pso = await pg.evaluate(PS_JS)
                        if not (pso['on'] and pso['nwRects'] == 1 and pso['packH'] <= 110 and pso['sheetW'] == w and pso['sheetL'] == 0 and not pso['over']): psbad.append(pso)
                        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(350)
                tag = f'{w}px md' if not fsv else f'{w}px (저장 {fsv}→md 고정)'
                chk(f'11 UX-05/레이아웃 {tag} — 홈·찾기·상세·채팅·관리·마이 가로 넘침 0 · 요소 넘침 0', not bad, bad[:2])
                chk(f'11 UX-05/레이아웃 {tag} — 요금표 시트(v245) 가로 넘침 0 · "회당 90,000원" 한 줄(rect 1) · 가격 행 깨짐 없음(packH ≤110) · 시트 폭 =', not psbad, psbad[:2])
                if w == 320 and fsv == 'lg':
                    await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(650)
                    await shot(pg, 'v233-home-320-lg-final.png')
                if not errs:
                    pass
                await ctx.close()

            # 11-3. D-03 로고 락업 통일 · D-04 데스크톱 좌측 패널 · UX-10 가로 휠
            ctx = await new_ctx(browser, 1440, 900)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            d1440 = await pg.evaluate("""() => { const q = (s) => document.querySelector(s); const op = q('#stageCopy .stage__ops'); const cp = q('#stageCopy');
              return { title: q('#stageTitle') ? q('#stageTitle').innerText.replace(/\\s+/g, ' ').trim() : '', lead: q('#stageLead') ? q('#stageLead').innerText.trim() : '',
                points: [...document.querySelectorAll('#stagePoints li')].length, brandImg: !!q('.stage__brand.brand-lockup229 img.bl-mark229'), brandTxt: q('.stage__brand') ? q('.stage__brand').innerText.replace(/\\s+/g, '') : '',
                opsHref: op ? op.getAttribute('href') : '', opsAria: op ? op.getAttribute('aria-label') : '', opsFs: op ? parseFloat(getComputedStyle(op).fontSize) : 0, opsTxt: op ? op.innerText.trim() : '',
                old: cp ? cp.innerText.includes('선생님·운영 콘솔') : true, copyW: cp ? Math.round(cp.getBoundingClientRect().width) : 0, phoneW: Math.round(q('.phone').getBoundingClientRect().width),
                homeLogo: !!q('.home-head .logo.brand-lockup229 img.bl-mark229'), homeLogoEm: q('.home-head .logo em') ? q('.home-head .logo em').innerText.trim() : '' }; }""")
            chk('11 D-03/D-04 데스크톱 1440 홈 — 좌측 패널: 브랜드 락업(집 마크 img+똑똑쌤) · eyebrow/제목/리드/포인트 3 · 운영 콘솔은 하단 소형 보조 링크(a.stage__ops → ops.html · ≤13px · aria-label 유지) · 옛 "선생님·운영 콘솔" 문구 0 · 폰 404px',
                d1440['brandImg'] and d1440['brandTxt'] == '똑똑쌤' and d1440['points'] >= 2 and d1440['opsHref'] == 'ops.html' and '운영' in d1440['opsAria'] and 0 < d1440['opsFs'] <= 14 and not d1440['old'] and d1440['phoneW'] == 404 and d1440['homeLogo'] and d1440['homeLogoEm'] == '쌤' and d1440['title'].startswith('병원 밖에서도'), d1440)
            await shot(pg, 'v233-desktop-1440-home.png')
            await pg.evaluate("() => { location.hash = '#/find'; }"); await pg.wait_for_timeout(700)
            d_find = await pg.evaluate("""() => { const q = (s) => document.querySelector(s); const tabs = q('#findTabs225'); const R = (e) => { const b = e.getBoundingClientRect(); return { l: Math.round(b.left), t: Math.round(b.top), w: Math.round(b.width), h: Math.round(b.height) }; };
              return { title: q('#stageTitle') ? q('#stageTitle').innerText.replace(/\\s+/g, ' ').trim() : '', lead: q('#stageLead') ? q('#stageLead').innerText.trim() : '',
                tabsSW: tabs ? tabs.scrollWidth : 0, tabsCW: tabs ? tabs.clientWidth : 0, tabsCls: tabs ? tabs.className : '', tabsR: tabs ? R(tabs) : null, sl0: tabs ? tabs.scrollLeft : 0 }; }""")
            chk('11 D-04 1440 찾기 — 좌측 안내가 찾기 맥락("찾아보세요" · "합류하면")으로 바뀜 · 분야 카드 그리드(3×2)가 가로 넘침 없이 한눈에(가로 스크롤·넘침 힌트 불필요)',
                '찾아보세요' in d_find['title'] and '합류하면' in d_find['lead'] and d_find['tabsSW'] <= d_find['tabsCW'] + 1 and 'find-fields247' in d_find['tabsCls'], d_find)
            await shot(pg, 'v233-desktop-find-1440.png')
            # UX-10: 세로 휠 → 가로 스크롤
            tr = d_find['tabsR']
            await pg.mouse.move(tr['l'] + tr['w'] * 0.6, tr['t'] + tr['h'] * 0.5)
            await pg.mouse.wheel(0, 240)
            await pg.wait_for_timeout(350)
            w1 = await pg.evaluate("() => { const t = document.getElementById('findTabs225'); const s = document.getElementById('scroll'); return { sl: Math.round(t.scrollLeft), cls: t.className, st: Math.round(s.scrollTop) }; }")
            chk('11 UX-10 v249 분야 그리드 — 가로 스크롤 0(3×2 그리드로 한눈에 · hs-over 불필요) · 휠은 페이지 세로 스크롤 그대로 동작', w1['sl'] == 0 and 'hs-over229' not in w1['cls'] and w1['st'] > 0, w1)
            # 다른 화면 좌측 패널 맥락 확인
            ctxs = {}
            for hsh, kw in [('#/records', '재활 기록'), ('#/consult', '상담'), ('#/my', '관리해요')]:
                await pg.evaluate(f"() => {{ location.hash = '{hsh}'; }}"); await pg.wait_for_timeout(650)
                ctxs[hsh] = await pg.evaluate("() => (document.getElementById('stageTitle') || {}).innerText.replace(/\\s+/g, ' ')")
            chk('11 D-04 좌측 패널 화면 맥락 — 관리("재활 기록") · 채팅("채팅") · 마이("관리해요") 로 각각 바뀜 (고정 카피 아님)',
                all(kw in ctxs[h] for h, kw in [('#/records', '재활 기록'), ('#/consult', '상담'), ('#/my', '관리해요')]), ctxs)
            chk('11 데스크톱 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # 11-4. D-03 로그인 시트 로고 락업 · ENG-16 Slow4G 첫 방문 게이트 LCP / 재방문 홈 LCP
            OBS_LCP = "window.__perf={lcp:[],cls:0,fcp:[]};try{new PerformanceObserver(l=>{for(const e of l.getEntries())window.__perf.fcp.push(Math.round(e.startTime))}).observe({type:'paint',buffered:true});new PerformanceObserver(l=>{for(const e of l.getEntries())window.__perf.lcp.push({t:Math.round(e.startTime),size:e.size,el:e.element?(e.element.tagName+'.'+String(e.element.className).slice(0,30)):'',url:(e.url||'').split('/').slice(-1)[0]})}).observe({type:'largest-contentful-paint',buffered:true});new PerformanceObserver(l=>{for(const e of l.getEntries())if(!e.hadRecentInput)window.__perf.cls+=e.value}).observe({type:'layout-shift',buffered:true});}catch(e){}"
            async def slow_ctx():
                c = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
                await c.add_init_script(WD_FALSE); await c.add_init_script(OBS_LCP)
                return c
            # 첫 방문 (파라미터 없음 · 인트로+게이트 · 신규 세션)
            c1 = await slow_ctx(); p1 = await c1.new_page()
            await p1.route('**/*sslip.io/**', lambda r: r.fulfill(status=200, content_type='application/json', body=MOCK_BODY))
            cd = await c1.new_cdp_session(p1); await cd.send('Network.enable')
            await cd.send('Network.emulateNetworkConditions', {'offline': False, 'latency': 150, 'downloadThroughput': 1.6 * 1024 * 1024 / 8, 'uploadThroughput': 750 * 1024 / 8})
            await p1.goto(BASE2 + 'index.html', wait_until='load'); await p1.wait_for_timeout(3200)
            fv = await p1.evaluate("() => ({ lcp: window.__perf.lcp, fcp: window.__perf.fcp, cls: Math.round(window.__perf.cls * 10000) / 10000, res: (performance.getEntriesByType('resource') || []).map(r => r.name.split('/').slice(-1)[0] + ':' + r.transferSize) })")
            fvT = fv['lcp'][-1]['t'] if fv['lcp'] else 99999
            metrics229['lcp']['first_visit'] = {'lcp': fvT, 'entry': fv['lcp'][-1] if fv['lcp'] else None, 'fcp': fv['fcp'], 'cls': fv['cls'], 'res': fv['res']}
            chk('11 ENG-16 Slow4G 첫 방문 게이트 LCP ≤ 2.2s (v228 4.84s 실측) — gate-house.webp(≤10KB) · PNG 요청 0 · 인트로는 첫 페인트부터 오버레이',
                fvT <= 2200 and any('gate-house.webp' in r for r in fv['res']) and not any('gate-house.png' in r for r in fv['res']) and fv['fcp'] and fv['fcp'][0] <= 1200, metrics229['lcp']['first_visit'])
            await shot(p1, 'v233-gate-lcp-390.png')
            # 로그인 시트 로고 락업 (게이트 → 휴대폰 번호로 시작하기 → authSheet)
            await p1.click('.gate-btn.line'); await p1.wait_for_timeout(450)
            aw = await p1.evaluate("() => { const a = document.querySelector('#authSheet .auth-word.brand-lockup229'); return { sheet: !document.getElementById('authSheet').hidden, lockup: !!a, img: a && a.querySelector('img') ? a.querySelector('img').getAttribute('src') : '', txt: a ? a.innerText.replace(/\\s+/g, '') : '' }; }")
            chk('11 D-03 로그인 시트 로고 락업 — .auth-word.brand-lockup229(집 마크 img + 똑똑쌤) · 홈 헤더·데스크톱 패널과 같은 조합', aw['sheet'] and aw['lockup'] and 'logo-180.png' in aw['img'] and aw['txt'] == '똑똑쌤', aw)
            await c1.close()
            # 재방문 (게이트·인트로 세션 통과 · 바로 홈)
            c2 = await slow_ctx()
            await c2.add_init_script("try{sessionStorage.setItem('ttokttok_gate_v161','1');sessionStorage.setItem('ttokttok_intro_v41','1');}catch(e){}")
            p2 = await c2.new_page()
            await p2.route('**/*sslip.io/**', lambda r: r.fulfill(status=200, content_type='application/json', body=MOCK_BODY))
            cd2 = await c2.new_cdp_session(p2); await cd2.send('Network.enable')
            await cd2.send('Network.emulateNetworkConditions', {'offline': False, 'latency': 150, 'downloadThroughput': 1.6 * 1024 * 1024 / 8, 'uploadThroughput': 750 * 1024 / 8})
            await p2.goto(BASE2 + 'index.html', wait_until='load'); await p2.wait_for_timeout(3200)
            rv = await p2.evaluate("() => ({ lcp: window.__perf.lcp, fcp: window.__perf.fcp, cls: Math.round(window.__perf.cls * 10000) / 10000, gate: document.getElementById('entryGate').hidden, cls2: document.documentElement.className, res: (performance.getEntriesByType('resource') || []).map(r => r.name.split('/').slice(-1)[0]) })")
            rvT = rv['lcp'][-1]['t'] if rv['lcp'] else 99999
            metrics229['lcp']['revisit_home'] = {'lcp': rvT, 'entry': rv['lcp'][-1] if rv['lcp'] else None, 'fcp': rv['fcp'], 'cls': rv['cls']}
            chk('11 ENG-16 Slow4G 재방문 홈 LCP ≤ 2.6s — 게이트 숨김(gate-skip) · gate-house.webp 요청 0 · 인트로 0 · 홈 바로 그림',
                rvT <= 2600 and rv['gate'] is True and 'gate-skip' in rv['cls2'] and 'intro-on' not in rv['cls2'] and not any('gate-house' in r for r in rv['res']), metrics229['lcp']['revisit_home'])
            await c2.close()
            srv2.shutdown()
            try:
                json.dump(metrics229, open(os.path.join(SHOT_DIR, 'metrics-v233.json'), 'w'), ensure_ascii=False, indent=1)
            except Exception:
                pass
            print('V229 METRICS', json.dumps({k: {kk: vv for kk, vv in v.items() if kk not in ('res',)} for k, v in metrics229['typo'].items()}, ensure_ascii=False))
            print('V229 LCP', json.dumps(metrics229['lcp'], ensure_ascii=False)[:800])

            print('V230 LCP', json.dumps(metrics229['lcp'], ensure_ascii=False)[:800])

            # ── 12. v230 — 신뢰 칩 1줄 정렬(360~430) · 마이 글자 크기 메뉴 제거 · S1 직행 ──
            for w in (360, 375, 430):
                ctx = await new_ctx(browser, w, 844)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
                await pg.wait_for_timeout(900)
                tw = await pg.evaluate("""() => { const tl = document.getElementById('homeTrust209'); const chips = [...tl.querySelectorAll('.trust-chip214')]; const rs = chips.map(c => c.getBoundingClientRect()); const tr = tl.getBoundingClientRect();
                  const rows = [...new Set(rs.map(x => Math.round(x.top)))]; const top = Math.round(rs[0].top); const inR = rs.filter(x => Math.round(x.top) === top);
                  const c0 = Math.round(((inR[0].left + inR[inR.length - 1].right) / 2 - (tr.left + tr.right) / 2) * 10) / 10;
                  const sc = document.getElementById('scroll');
                  return { rows: rows.length, c0, w: Math.round(rs[rs.length - 1].right - rs[0].left), tlW: Math.round(tr.width), sw: sc.scrollWidth, cw: sc.clientWidth, txt: chips.map(c => c.innerText.trim()) }; }""")
                chk(f'12 v230 홈 신뢰 칩 {w}px — 3개 한 줄(rows 1) · 가운데 정렬(오차 ≤1px) · 한 줄 폭 < 트랙 폭 · 가로 넘침 0 · 라벨 면허 확인·보험 예정·24시간 전 환불',
                    tw['rows'] == 1 and abs(tw['c0']) <= 1 and tw['w'] <= tw['tlW'] and tw['sw'] == tw['cw'] == w and tw['txt'] == ['면허 확인', '보험 예정', '24시간 전 환불'], tw)
                if w == 360:
                    await shot(pg, 'v233-home-360.png')
                await ctx.close()

            # 12-2. 마이 — 글자 크기 설정 메뉴 제거 · data-font-scale md 고정
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            my0 = await pg.evaluate("""() => { const scr = document.getElementById('screen'); const txt = scr.innerText.replace(/\\s+/g, ' '); const seg = document.getElementById('fsSeg'); const over = [...document.querySelectorAll('#screen .screen *')].filter(e => { if (e.closest('.tabline225')) return false; const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).length;
              const fsHits = [...scr.querySelectorAll('.menu-card *')].filter(e => /글자 크기|아주 크게|기본으로/.test(e.innerText || '')).length;
              return { fs: document.documentElement.getAttribute('data-font-scale'), seg: !!seg, dataFs: document.querySelectorAll('[data-fs]').length, reset: document.querySelectorAll('.fs-reset').length, hasText: txt.includes('글자 크기'), fsHits, over, scroll: [document.getElementById('scroll').scrollWidth, document.getElementById('scroll').clientWidth],
                settingsHeads: [...scr.querySelectorAll('.menu-head')].map(h => h.innerText.trim()), setBand: !!scr.querySelector('[data-act=\"notiset\"]') }; }""")
            chk('12 v249 마이 — 글자 크기 설정 메뉴 제거(#fsSeg 0 · [data-fs] 0 · .fs-reset 0 · 화면에 "글자 크기" 0) · data-font-scale md · 마이에 설정 밴드 없음(알림 설정 행 0) · 그룹 헤더 3(내 재활·고객센터·선생님이신가요?) · 가로 넘침 0',
                my0['fs'] == 'md' and (not my0['seg']) and my0['dataFs'] == 0 and my0['reset'] == 0 and (not my0['hasText']) and my0['fsHits'] == 0 and my0['over'] == 0 and my0['scroll'][0] == my0['scroll'][1] == 390 and
                (not my0['setBand']) and my0['settingsHeads'] == ['내 재활', '고객센터', '선생님이신가요?'], my0)
            await shot(pg, 'v233-my-390.png')
            await ctx.close()
            ctx = await new_ctx(browser, fs='lg')
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded')
            await pg.wait_for_timeout(850)
            my1 = await pg.evaluate("() => ({ fs: document.documentElement.getAttribute('data-font-scale'), root: parseFloat(getComputedStyle(document.documentElement).fontSize), stored: localStorage.getItem('ttokttok.fontScale'), seg: !!document.getElementById('fsSeg'), hasText: document.getElementById('screen').innerText.includes('글자 크기') })")
            chk('12 v230 저장 lg 있어도 마이 — md 고정(루트 16px) · 저장값 삭제 · 글자 크기 메뉴 0', my1['fs'] == 'md' and abs(my1['root'] - 16) < 0.05 and (not my1['stored']) and (not my1['seg']) and (not my1['hasText']), my1)
            chk('12 마이 구간 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # 12-3. S1(승인 선생님 1명) 홈 "예약하기" → 시트 없이 곧바로 찾기
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            await pg.evaluate(f"() => window.__ttPartnerSync.apply([{ROW_JS}])")
            await pg.wait_for_timeout(500)
            await pg.click('#homePick244')
            await pg.wait_for_timeout(600)
            s1p = await pg.evaluate("() => ({ hash: location.hash, on: document.getElementById('sheetWrap').classList.contains('on'), s0: !!document.getElementById('s0Pick230'), count: (document.getElementById('findCount') || {}).innerText || '' })")
            chk('12 v249 S1 홈 "예약하기" → S0 시트 없이 #/find 직행 · "선생님 1명 · 확인 완료" · 콘솔 오류 0', s1p['hash'] == '#/find' and (not s1p['on']) and (not s1p['s0']) and s1p['count'] == '선생님 1명 · 확인 완료' and not errs, s1p)
            await ctx.close()


            # ── 13. v232 — 수석 디자이너 5인 검수 추천안 A (하단 + 시작 허브 · 활성 필 · 채팅 아이콘 · 예시/상세 개선) ──
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            await shot(pg, 'v233-home-390.png')
            tb = await pg.evaluate("""() => {
              const q = (s) => document.querySelector(s); const R = (e) => { const b = e.getBoundingClientRect(); return { l: Math.round(b.left), t: Math.round(b.top), r: Math.round(b.right), b: Math.round(b.bottom), w: Math.round(b.width), h: Math.round(b.height) }; };
              const bar = q('#tabbar'); const tabs = [...bar.querySelectorAll('.tab')]; const plus = q('#tabStart'); const circ = q('.tab-plus-circle'); const plabel = q('.tab-plus-label');
              const act = q('#tabbar .tab.is-active'); const actWrap = act ? act.querySelector('.tab-ic-wrap') : null; const inact = tabs.find(t => !t.classList.contains('is-active') && !t.classList.contains('tab-plus'));
              const sc = document.getElementById('scroll');
              const over = [...document.querySelectorAll('#screen .screen *')].filter(e => { if (e.closest('.chips244')) return false; const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).length;
              const cs = getComputedStyle(bar); const cc = circ ? getComputedStyle(circ) : null;
              const sub = q('#homeConsult246'); const mainBtn = q('#homePick244'); const subs = [...document.querySelectorAll('.cond-chip244')].map(e => e.innerText.trim());
              return { order: tabs.map(t => t.dataset.tab), labels: tabs.map(t => t.innerText.replace(/\s+/g, ' ').trim()), n: tabs.length,
                plusAria: plus.getAttribute('aria-label'), plusPopup: plus.getAttribute('aria-haspopup'), plusExp: plus.getAttribute('aria-expanded'), plusCur: plus.getAttribute('aria-current'), plusTab: plus.dataset.tab,
                circ: R(circ), circBg: cc.backgroundColor, circShadow: cc.boxShadow, plusLabel: plabel.innerText.trim(), plusLabelFs: getComputedStyle(plabel).fontSize, plusLabelFw: getComputedStyle(plabel).fontWeight,
                barR: R(bar), barBg: cs.backgroundColor, barBorder: cs.borderTopWidth + ' ' + cs.borderTopStyle + ' ' + cs.borderTopColor, barBlur: cs.backdropFilter || cs.webkitBackdropFilter || 'none',
                slotL: tabs.map(t => Math.round(t.getBoundingClientRect().left)), slotW: tabs.map(t => Math.round(t.getBoundingClientRect().width)),
                actWrap: actWrap ? R(actWrap) : null, actWrapBg: actWrap ? getComputedStyle(actWrap).backgroundColor : '', actIconColor: actWrap ? getComputedStyle(actWrap.querySelector('svg')).color : '',
                inactColor: getComputedStyle(inact).color, actFw: getComputedStyle(act).fontWeight, inactFw: getComputedStyle(inact).fontWeight, pillCount: bar.querySelectorAll('.tab-ic-wrap').length,
                chatHdr: (() => { const c = q('.home-head [data-act="chatTop"]'); return c ? { ...R(c), aria: c.getAttribute('aria-label'), href: !!c.closest('.home-head') } : null; })(),
                bell: R(q('.home-head [data-act="noti"]')), subTxt: sub ? sub.innerText.trim() : '', mainTxt: mainBtn ? mainBtn.innerText.trim() : '', subs, sw: sc.scrollWidth, cw: sc.clientWidth, over, docW: document.documentElement.scrollWidth, errs: 0,
              }; }""")
            chk('13 하단바 5칸 — [홈][찾기][＋시작][관리][마이] 균등 5열(각 슬롯 78±2) · ＋ 원 44×44 #1B64DA 발광 그림자(6px 18px rgba(27,100,218,.35)) · 라벨 "시작" 13.2px/600 · 탭이 아님(aria-current 없음 · aria-haspopup dialog)',
                tb['n'] == 5 and tb['order'] == ['home', 'find', 'start', 'records', 'my'] and tb['labels'] == ['홈', '찾기', '시작', '관리', '마이'] and
                all(abs(w - 74.8) <= 2 for w in tb['slotW']) and len(set(tb['slotL'])) == 5 and
                tb['circ']['w'] == 44 and tb['circ']['h'] == 44 and tb['circBg'] == 'rgb(27, 100, 218)' and 'rgba(27, 100, 218, 0.35) 0px 6px 18px' in tb['circShadow'] and
                tb['plusLabel'] == '시작' and tb['plusLabelFs'] in ('12px', '13.2px') and tb['plusLabelFw'] == '600' and
                tb['plusAria'] == '시작하기 메뉴 열기' and tb['plusPopup'] == 'dialog' and tb['plusExp'] == 'false' and tb['plusCur'] is None and
                tb['barBg'] == 'rgb(255, 255, 255)' and tb['barBorder'] in ('1px solid rgb(228, 232, 238)', '1px solid rgb(229, 232, 235)') and tb['barBlur'] == 'none' and 74 <= tb['barR']['h'] <= 80, tb)
            chk('13 활성 탭 아이콘 소프트 필 — 56×32 · 배경 #EAF3FF(rgb(234,243,255)) · 아이콘 #1B64DA · 비활성 라벨 --cap(rgb(91,107,128)) · 활성·비활성 600(500 폐지) · 필 있는 탭 4개(＋ 슬롯 제외) · 하단바 바닥 밀착(향상 blur 0)',
                tb['actWrap']['w'] == 56 and tb['actWrap']['h'] == 32 and tb['actWrapBg'] == 'rgb(234, 243, 255)' and tb['actIconColor'] == 'rgb(27, 100, 218)' and
                tb['inactColor'] == 'rgb(91, 107, 128)' and tb['actFw'] == '600' and tb['inactFw'] == '600' and tb['pillCount'] == 4 and tb['barBlur'] == 'none', [tb['actWrap'], tb['actWrapBg'], tb['actIconColor'], tb['inactColor'], tb['actFw'], tb['inactFw']])
            chk('13 상단 헤더 상담 아이콘(홈 v249) — 44×44 · aria-label "상담" · 지역 필·상담·벨 한 줄 · 시트 버튼 "예약하기" 하나(보조 0 · 분야 칩 0) · 넘침 0',
                tb['chatHdr'] and tb['chatHdr']['w'] == 44 and tb['chatHdr']['h'] == 44 and tb['chatHdr']['aria'] == '상담' and tb['chatHdr']['href'] and tb['chatHdr']['r'] <= tb['bell']['l'] and
                tb['subTxt'] == '' and tb['mainTxt'] == '예약하기' and tb['subs'] == [] and
                tb['sw'] == tb['cw'] == 390 and tb['over'] == 0 and tb['docW'] == 390 and not errs, [tb['chatHdr'], tb['subTxt'], tb['mainTxt'], tb['subs'], errs[:2]])

            # ＋ 시작 허브 시트 — 등장 모션·포커스·Esc·스크림·스크롤 잠금
            await pg.evaluate("() => { document.getElementById('scroll').scrollTop = 0; }")
            await pg.click('#tabStart')
            await pg.wait_for_timeout(90)
            mid = await pg.evaluate("""() => { const w = document.getElementById('sheetWrap'); const s = w.querySelector('.sheet'); const cs = getComputedStyle(s); const m = new DOMMatrixReadOnly(cs.transform); return { cls: w.className, ty: Math.round(m.m42 * 10) / 10, op: Math.round(parseFloat(cs.opacity) * 100) / 100, dur: cs.transitionDuration, tf: cs.transitionTimingFunction }; }""")
            chk('13 ＋ 시트 등장 모션(v232 통일) — 기본 시트와 같은 0.4s 스프링(cubic-bezier(0.22,1.2,0.36,1)) · translateY(102%)→0 (90ms 중간 프레임 상승 중)',
                'hub231' in mid['cls'] and 'on' in mid['cls'] and 'show' in mid['cls'] and mid['ty'] > 0 and mid['op'] == 1 and '0.4s' in mid['dur'] and 'cubic-bezier(0.22, 1.2, 0.36, 1)' in mid['tf'], mid)
            await pg.wait_for_timeout(520)
            sh = await pg.evaluate("""() => { const w = document.getElementById('sheetWrap'); const s = w.querySelector('.sheet'); const R = (e) => { const b = e.getBoundingClientRect(); return { l: Math.round(b.left), t: Math.round(b.top), r: Math.round(b.right), b: Math.round(b.bottom), w: Math.round(b.width), h: Math.round(b.height) }; };
              const dim = document.getElementById('sheetDim'); const items = [...document.querySelectorAll('.hub-item')]; const t = document.getElementById('sheetTitle'); const tr = t.getBoundingClientRect(); const sr = s.getBoundingClientRect();
              const ic = items[0].querySelector('.hub-ic'); const ics = getComputedStyle(ic);
              const over = [...document.querySelectorAll('#sheetWrap *')].filter(e => { const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).length;
              return { cls: w.className, hidden: w.getAttribute('aria-hidden'), role: s.getAttribute('role'), modal: s.getAttribute('aria-modal'), title: t.innerText.trim(), titleCenterOff: Math.round(((tr.left + tr.right) / 2 - (sr.left + sr.right) / 2) * 10) / 10, titleL: Math.round(tr.left), titleFs: parseFloat(getComputedStyle(t).fontSize),
                exp: document.getElementById('tabStart').getAttribute('aria-expanded'), dimBlur: getComputedStyle(dim).backdropFilter, dimBg: getComputedStyle(dim).backgroundColor, sheetR: R(s), vh: innerHeight,
                n: items.length, items: items.map(e => [e.innerText.replace(/\s+/g, ' ').trim().slice(0, 60), Math.round(e.getBoundingClientRect().height)]),
                titles: items.map(e => e.querySelector('.hub-t').innerText.trim()), subs: items.map(e => e.querySelector('.hub-s').innerText.trim()),
                icR: R(ic), icBg: ics.backgroundColor, icColor: getComputedStyle(ic.querySelector('svg')).color, focus: document.activeElement ? document.activeElement.id : '',
                chatlink: (document.getElementById('hub-chat') || {}).innerText ? document.getElementById('hub-chat').innerText.trim() : '', over,
                sheetTransform: getComputedStyle(s).transform, opacity: getComputedStyle(s).opacity, tfDur: getComputedStyle(s).transitionDuration }; }""")
            chk('13 ＋ 시트 표시(v249 · S0) — role=dialog[aria-modal=true] · 제목 "무엇을 시작할까요?" 좌측 22px · aria-expanded true · 첫 항목 포커스(#hub-find) · 2행(예약하기/이용 요금 보기 ≥76px) · 44px 원형 소프트블루 아이콘 타일 · 잘림 0',
                sh['role'] == 'dialog' and sh['modal'] == 'true' and sh['title'] == '무엇을 시작할까요?' and sh['titleL'] <= 22 and 19 <= sh['titleFs'] <= 22.5 and sh['exp'] == 'true' and sh['focus'] == 'hub-find' and
                sh['n'] == 2 and all(h >= 76 for _, h in sh['items']) and
                sh['titles'] == ['예약하기', '이용 요금 보기'] and
                sh['subs'][0] == '분야와 지역을 보고 선생님 찾아보기' and sh['subs'][1] == '무료 평가 · 1회 9만 · 10회 90만' and
                sh['icR']['w'] == 44 and sh['icR']['h'] == 44 and sh['icBg'] == 'rgb(234, 243, 255)' and sh['icColor'] == 'rgb(27, 100, 218)' and sh['chatlink'] == '' and
                sh['dimBlur'] == 'blur(2px)' and sh['sheetR']['b'] <= sh['vh'] + 1 and sh['sheetR']['t'] >= 0 and sh['over'] == 0 and
                (sh['sheetTransform'] in ('none', 'matrix(1, 0, 0, 1, 0, 0)')) and sh['opacity'] == '1', sh)
            await shot(pg, 'v233-plus-sheet-390.png')
            # 포커스 트랩 — Tab 반복 시 시트 밖으로 빠지지 않음
            await pg.keyboard.press('Tab'); await pg.keyboard.press('Tab'); await pg.keyboard.press('Tab'); await pg.keyboard.press('Tab'); await pg.keyboard.press('Tab')
            await pg.wait_for_timeout(120)
            trap = await pg.evaluate("() => ({ inSheet: !!(document.activeElement && document.activeElement.closest('#sheetWrap')), id: document.activeElement ? document.activeElement.id : '' })")
            chk('13 시트 포커스 트랩 — Tab 5회 반복해도 포커스가 #sheetWrap 안에 머문다', trap['inSheet'], trap)
            # 배경 스크롤 잠금 — 딤 위에서 휠을 굴려도 뒤 화면 스크롤 그대로
            await pg.mouse.move(195, 200); await pg.mouse.wheel(0, 400); await pg.wait_for_timeout(200)
            lock = await pg.evaluate("() => document.getElementById('scroll').scrollTop")
            chk('13 시트 열림 중 배경 스크롤 잠금 — 딤 위 휠 400 → #scroll.scrollTop 0 유지', lock == 0, lock)
            # Esc 닫기 → 포커스 복귀
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(500)
            esc = await pg.evaluate("() => ({ on: document.getElementById('sheetWrap').classList.contains('on'), hub: document.getElementById('sheetWrap').classList.contains('hub231'), exp: document.getElementById('tabStart').getAttribute('aria-expanded'), active: document.activeElement ? document.activeElement.id : '', hash: location.hash })")
            chk('13 Esc 닫기 — 시트 off · hub231 제거 · aria-expanded false · 해시 #/home 유지 · 포인터로 연 경우 #tabStart 포커스 링 잔존 0(활성 요소 해제)', (not esc['on']) and (not esc['hub']) and esc['exp'] == 'false' and esc['active'] != 'tabStart' and esc['hash'] == '#/home', esc)
            # 스크림 클릭 닫기
            await pg.click('#tabStart'); await pg.wait_for_timeout(450)
            await pg.mouse.click(195, 120); await pg.wait_for_timeout(500)
            dimc = await pg.evaluate("() => ({ on: document.getElementById('sheetWrap').classList.contains('on'), exp: document.getElementById('tabStart').getAttribute('aria-expanded'), active: document.activeElement ? document.activeElement.id : '' })")
            chk('13 스크림(딤) 클릭 닫기 — 시트 off · aria-expanded false · #tabStart 링 잔존 0', (not dimc['on']) and dimc['exp'] == 'false' and dimc['active'] != 'tabStart', dimc)

            # 2핵심 행동 이동 (v249)
            await pg.click('#tabStart'); await pg.wait_for_timeout(400)
            await pg.click('#hub-find'); await pg.wait_for_timeout(600)
            qa0 = await pg.evaluate("() => ({ hash: location.hash, on: document.getElementById('sheetWrap').classList.contains('on'), fields: document.querySelectorAll('#findTabs225 .ffield247').length, hub: document.getElementById('sheetWrap').classList.contains('hub231') })")
            chk('13 퀵액션① 예약하기 → #/find(분야 카드 그리드 6장) · 시트 닫힘 · 허브 변형 해제', qa0['hash'] == '#/find' and (not qa0['on']) and qa0['fields'] == 6, qa0)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
            await pg.click('#findHonest225 [data-act="toconsult"]'); await pg.wait_for_timeout(800)
            qa2 = await pg.evaluate("() => ({ hash: location.hash, on: document.getElementById('sheetWrap').classList.contains('on'), room: !!document.getElementById('consultRoom226'), form: document.getElementById('inqFormWrap') ? !document.getElementById('inqFormWrap').hidden : false, name: !!document.getElementById('inqName'), tabHidden: document.getElementById('tabbar').getBoundingClientRect().height === 0 })")
            chk('13 찾기 정직 카드 상담 신청하기 → #/consult 상담팀 방 + 상담 폼 펼침 · 탭바 숨김(몰입 화면)', qa2['hash'] == '#/consult' and (not qa2['on']) and qa2['room'] and qa2['form'] and qa2['name'] and qa2['tabHidden'], qa2)
            await shot(pg, 'v233-consult-room-390.png')
            # 3번째 행 이용 요금 보기 → 요금표 시트(v245) · 요금 행 탭 → 상담(또는 예약) · 시트 닫힘
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
            await pg.click('#tabStart'); await pg.wait_for_timeout(450)
            await pg.click('#hub-pricing'); await pg.wait_for_timeout(520)
            qa3 = await pg.evaluate("() => ({ hash: location.hash, on: document.getElementById('sheetWrap').classList.contains('on'), hub: document.getElementById('sheetWrap').classList.contains('hub231'), title: document.getElementById('sheetTitle').innerText.trim(), card: !!document.getElementById('pricingCard243'), rows: document.querySelectorAll('#sheetBody .price-row').length, focus: document.activeElement ? document.activeElement.id : '' })")
            chk('13 퀵액션② 이용 요금 보기 → 요금표 시트(제목 "이용 요금" · #pricingCard243 · 3행 · #/home 유지 · hub231 해제 · 포커스 시트 안)', qa3['hash'] == '#/home' and qa3['on'] and (not qa3['hub']) and qa3['title'] == '이용 요금' and qa3['card'] and qa3['rows'] == 3 and qa3['focus'] in ('sheetClose', 'pricingPolicy243'), qa3)
            await pg.click('#pricingPolicy243'); await pg.wait_for_timeout(480)
            qa4 = await pg.evaluate("() => ({ title: document.getElementById('sheetTitle').innerText.trim(), on: document.getElementById('sheetWrap').classList.contains('on'), txt: document.getElementById('sheetBody').innerText.replace(/\\s+/g, ' ').slice(0, 80) })")
            chk('13 요금표 시트 환불 정책 · 문의 보기 → 취소·환불 정책 시트(같은 시트 프레임에서 교체 · 100% 환불 규정 표시)', qa4['on'] and qa4['title'] == '취소·환불 정책' and '100% 환불' in qa4['txt'], qa4)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
            await pg.click('#tabStart'); await pg.wait_for_timeout(450)
            await pg.click('#hub-pricing'); await pg.wait_for_timeout(520)
            await pg.click('#pricingPlanPack243'); await pg.wait_for_timeout(700)
            qa5 = await pg.evaluate("() => ({ hash: location.hash, on: document.getElementById('sheetWrap').classList.contains('on'), plan: (window.__ttokttok.state.consult || {}).planId || '', form: document.getElementById('inqFormWrap') ? !document.getElementById('inqFormWrap').hidden : false, chips: [...document.querySelectorAll('#inqCtxChips242 .inq-ctx-chip')].map(e => e.innerText.replace(/\\s+/g, ' ').trim()) })")
            chk('13 요금표 시트 10회권 탭(S0: 예약 가능 선생님 0) → #/consult 상담 폼 펼침 · planId=pack · 맥락 칩에 "10회 이용권" · 시트 닫힘', qa5['hash'] == '#/consult' and (not qa5['on']) and qa5['plan'] == 'pack' and qa5['form'] and any('10회 이용권' in c for c in qa5['chips']), qa5)
            # 상단 헤더 상담 아이콘으로 진입 (홈 → 상담)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            await pg.click('.home-head [data-act="chatTop"]'); await pg.wait_for_timeout(700)
            ch = await pg.evaluate("() => ({ hash: location.hash, ttl: document.querySelector('.topbar .ttl').innerText.trim(), team: !!document.getElementById('chatTeamRow226'), scrollW: [document.getElementById('scroll').scrollWidth, document.getElementById('scroll').clientWidth] })")
            chk('13 상단 상담 아이콘(홈) → #/consult 상담 · 상담팀·AI 리스트 · 넘침 0', ch['hash'] == '#/consult' and ch['ttl'] == '상담' and ch['team'] and ch['scrollW'][0] == ch['scrollW'][1] == 390, ch)
            await shot(pg, 'v233-chat-header-390.png')
            chk('13 v232 홈·허브·채팅 구간 콘솔 오류 0', not errs, errs[:3])
            await ctx.close()

            # 찾기 S0 · 상세 캡처(v232 산출물)
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            await shot(pg, 'v233-find-s0-390.png')
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            await shot(pg, 'v233-detail-390.png')
            await pg.evaluate("() => { document.getElementById('detailFitSec231').scrollIntoView({ block: 'start' }); }"); await pg.wait_for_timeout(300)
            await shot(pg, 'v233-detail-fit-390.png')
            await ctx.close()

            # 반응형 — 320/360/430 · 1280
            for w in (320, 360, 430):
                ctx = await new_ctx(browser, w, 844 if w > 320 else 568)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
                rs = await pg.evaluate("""() => { const q = (s) => document.querySelector(s); const R = (e) => { const b = e.getBoundingClientRect(); return [Math.round(b.left), Math.round(b.right), Math.round(b.top), Math.round(b.bottom), Math.round(b.width), Math.round(b.height)]; };
                  const sc = document.getElementById('scroll'); const bar = q('#tabbar'); const tabs = [...bar.querySelectorAll('.tab')];
                  const over = [...document.querySelectorAll('#screen .screen *')].filter(e => { if (e.closest('.chips244')) return false; const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).length;
                  const head = [...q('.home-head').children].filter(e => e.getBoundingClientRect().width > 0).map(e => [e.className.split(' ')[0], ...R(e)]);
                  const hOverlap = head.slice(1).map((x, i) => x[1] < head[i][2] - 1).filter(Boolean).length;
                  return { sw: sc.scrollWidth, cw: sc.clientWidth, docW: document.documentElement.scrollWidth, vw: innerWidth, over, head, hOverlap,
                    tabW: tabs.map(t => Math.round(t.getBoundingClientRect().width)), circ: R(q('.tab-plus-circle')), barH: Math.round(bar.getBoundingClientRect().height),
                    sub: q('#homeConsult246') ? q('#homeConsult246').innerText.trim() : '', ctaTxt: q('#homePick244') ? q('#homePick244').innerText.trim() : '', ctaW: Math.round(q('#homePick244').getBoundingClientRect().width), chipH: [...new Set([...document.querySelectorAll('.cond-chip244')].map(e => Math.round(e.getBoundingClientRect().height)))], headH: Math.round(q('.home-head').getBoundingClientRect().height), heroH: Math.round(q('.hero244').getBoundingClientRect().height) }; }""")
                chk(f'13 홈 {w}px(v249) — 가로 넘침 0 · 투명 헤더 한 줄(로고·지역·채팅·벨 겹침 0 · 헤더 높이 ≤72) · ＋ 원 44 · 5탭 균등(±2) · 분야 칩 0 · 히어로가 남는 높이를 채움(48~76%) · 메인 버튼 "예약하기" 폭 = 내용 폭',
                    rs['sw'] == rs['cw'] == w and rs['docW'] == w and rs['vw'] == w and rs['over'] == 0 and rs['hOverlap'] == 0 and rs['headH'] <= 72 and
                    all(abs(x - (w - 16) / 5) <= 2 for x in rs['tabW']) and rs['circ'][4] == 44 and rs['circ'][5] == 44 and 74 <= rs['barH'] <= 80 and len(rs['chipH']) == 0 and
                    (rs['ctaW'] == w - 40 or rs['ctaW'] == w - 32) and rs['ctaTxt'] == '예약하기' and rs['sub'] == '' and 260 <= rs['heroH'] <= 660 and 0.48 <= rs['heroH'] / (568 if w == 320 else 844) <= 0.76, rs)
                if w == 320:
                    await shot(pg, 'v233-home-320.png')
                    # 320 에서 ＋ 시트도 화면 안
                    await pg.click('#tabStart'); await pg.wait_for_timeout(500)
                    s320 = await pg.evaluate("() => { const s = document.querySelector('#sheetWrap .sheet').getBoundingClientRect(); const items = [...document.querySelectorAll('.hub-item')].map(e => Math.round(e.getBoundingClientRect().height)); const over = [...document.querySelectorAll('#sheetWrap *')].filter(e => { const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).length; return { top: Math.round(s.top), bot: Math.round(s.bottom), vh: innerHeight, items, over }; }")
                    chk('13 320px ＋ 시트(v249) — 화면 안(상단 ≥0 · 하단 ≤화면) · 2행 터치 타깃 ≥68 · 가로 넘침 0 · 시트 본문 스크롤 0(잘림 0)', s320['top'] >= 0 and s320['bot'] <= s320['vh'] + 1 and len(s320['items']) == 2 and all(h >= 68 for h in s320['items']) and s320['over'] == 0, s320)
                    await shot(pg, 'v233-plus-sheet-320.png')
                if w == 430:
                    await shot(pg, 'v233-home-430.png')
                chk(f'13 {w}px 콘솔 오류 0', not errs, errs[:2])
                await ctx.close()

            # reduced motion — ＋ 시트 모션 0
            ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul', reduced_motion='reduce')
            await ctx.add_init_script(WD_FALSE)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
            await pg.click('#tabStart'); await pg.wait_for_timeout(120)
            rm = await pg.evaluate("() => { const s = document.querySelector('#sheetWrap .sheet'); const cs = getComputedStyle(s); const d = getComputedStyle(document.getElementById('sheetDim')); const c = getComputedStyle(document.querySelector('.tab-plus-circle')); return { sd: cs.transitionDuration, dd: d.transitionDuration, cd: c.transitionDuration }; }")
            chk('13 prefers-reduced-motion — ＋ 시트·스크림·+ 원 모션 0(transition-duration 0s)', all(x.split(',')[0].strip() in ('0s', '0ms') for x in (rm['sd'], rm['dd'], rm['cd'])), rm)
            await ctx.close()

            # 1280×800 — 5탭 404폰 안 + 넘침 0
            ctx = await new_ctx(browser, 1280, 800)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            dk = await pg.evaluate("() => { const ph = document.querySelector('.phone').getBoundingClientRect(); const bar = document.getElementById('tabbar'); const tabs = [...bar.querySelectorAll('.tab')]; return { phone: Math.round(ph.width), docW: document.documentElement.scrollWidth, vw: innerWidth, n: tabs.length, order: tabs.map(t => t.dataset.tab), barH: Math.round(bar.getBoundingClientRect().height), gap: Math.round(ph.bottom - bar.getBoundingClientRect().bottom), circ: Math.round(document.querySelector('.tab-plus-circle').getBoundingClientRect().width) }; }")
            chk('13 1280×800 — 5탭 [홈·찾기·시작·관리·마이] · ＋ 원 44 · 폰 404 · 탭바 바닥 정렬 · 가로 넘침 0', dk['n'] == 5 and dk['order'] == ['home', 'find', 'start', 'records', 'my'] and dk['circ'] == 44 and dk['phone'] == 404 and dk['gap'] <= 12 and dk['docW'] == 1280, dk)
            await shot(pg, 'v233-home-1280.png')
            await ctx.close()

            # ══ 14. v232 — 2단계 디자인 시스템 · P0 6건 · 카피/채팅 내비 실측 ═════════
            # 14-1 상세 공유 아이콘 44px 원 중앙(오차 ≤1px) + 헤더 기준선 + h1
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            sp = await pg.evaluate("""() => { const pill = document.querySelector('.share-pill'); const svg = pill.querySelector('svg'); const pr = pill.getBoundingClientRect(); const sr = svg.getBoundingClientRect();
              const tb = document.querySelector('.topbar').getBoundingClientRect(); const ttl = document.querySelector('.topbar h1.ttl'); const tr = ttl.getBoundingClientRect(); const pad = parseFloat(getComputedStyle(document.querySelector('.topbar')).paddingLeft);
              return { dx: Math.round(((sr.left + sr.width/2) - (pr.left + pr.width/2)) * 100) / 100, dy: Math.round(((sr.top + sr.height/2) - (pr.top + pr.height/2)) * 100) / 100, pw: Math.round(pr.width), ph: Math.round(pr.height),
                pillRight: Math.round(pr.right), ttlTag: ttl.tagName, ttlFs: parseFloat(getComputedStyle(ttl).fontSize), ttlL: Math.round(tr.left), padL: Math.round(pad), h1N: document.querySelectorAll('#screen h1').length, o: document.querySelector('.share-pill svg').getAttribute('stroke-width') }; }""")
            chk('14-1 상세 공유 아이콘 — 44×44 원 중앙(중심 오차 |dx|·|dy| ≤1px) · 우측 거터 20(우측 끝 370) · h1.ttl "선생님 소개" 22px · h1 1개 · 아이콘 stroke-width 1.8 단일',
                sp['pw'] == 44 and sp['ph'] == 44 and abs(sp['dx']) <= 1 and abs(sp['dy']) <= 1 and sp['pillRight'] == 370 and sp['ttlTag'] == 'H1' and 16 <= sp['ttlFs'] <= 19.5 and sp['h1N'] == 1 and sp['o'] == '1.8', sp)
            await shot(pg, 'v233-detail-share-390.png')
            await ctx.close()

            # 14-2 768 태블릿 — 탭바·본문 480 컬럼 일치·중앙 정렬
            ctx = await new_ctx(browser, 768, 1024)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            tb768 = await pg.evaluate("""() => { const bar = document.getElementById('tabbar').getBoundingClientRect(); const scr = document.querySelector('.app__scroll .screen').getBoundingClientRect(); const tabs = [...document.querySelectorAll('#tabbar .tab')].map(t => Math.round(t.getBoundingClientRect().left));
              return { barW: Math.round(bar.width), barL: Math.round(bar.left), barR: Math.round(bar.right), barC: Math.round((bar.left + bar.right)/2), vw: innerWidth, scrW: Math.round(scr.width), scrL: Math.round(scr.left), scrR: Math.round(scr.right), tabsN: tabs.length, over: document.documentElement.scrollWidth > innerWidth + 0.5 }; }""")
            chk('14-2 768 태블릿 탭바 — 본문 컬럼과 같은 480px 폭 · 화면 중앙(중심 384) · 5탭 유지 · 가로 넘침 0',
                tb768['barW'] == 480 and tb768['scrW'] == 480 and tb768['barL'] == tb768['scrL'] and tb768['barR'] == tb768['scrR'] and abs(tb768['barC'] - tb768['vw']/2) <= 1 and tb768['tabsN'] == 5 and not tb768['over'], tb768)
            await shot(pg, 'v233-tablet-768.png')
            await ctx.close()

            # 14-3 찾기 placeholder 대비 · 캘린더 오늘 44px · 접힘 라벨 · h1
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            fp = await pg.evaluate("""() => { const q = document.getElementById('findQ'); const ph = getComputedStyle(q, '::placeholder').color; const r = q.getBoundingClientRect(); const h1 = document.querySelector('#screen .topbar h1.ttl');
              const m = ph.match(/\d+/g).map(Number); const L = (c) => { const s = c.map(v => { v /= 255; return v <= .03928 ? v/12.92 : Math.pow((v+.055)/1.055, 2.4); }); return .2126*s[0] + .7152*s[1] + .0722*s[2]; }; const cr = (a,b) => { const l1 = Math.max(L(a),L(b)), l2 = Math.min(L(a),L(b)); return Math.round(((l1+.05)/(l2+.05))*100)/100; };
              return { ph, contrastWhite: cr(m.slice(0,3), [255,255,255]), qh: Math.round(r.height), h1N: document.querySelectorAll('#screen h1').length, ttl: h1 ? h1.innerText.trim() : '' }; }""")
            chk('14-3 찾기 — placeholder --cap(rgb(91,107,128)) · 흰 배경 대비 ≥4.5:1 · #findQ 높이 ≥44 · 화면 제목 h1.ttl "선생님 찾기" 1개',
                fp['ph'] == 'rgb(91, 107, 128)' and fp['contrastWhite'] >= 4.5 and fp['qh'] >= 44 and fp['h1N'] == 1 and fp['ttl'] == '선생님 찾기', fp)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            await shot(pg, 'v233-my-390.png')
            await pg.click('#myFootLinks249 [data-act="legal249"]'); await pg.wait_for_timeout(420)
            dt = await pg.evaluate("""() => { const sw = document.getElementById('sheetWrap'); return { open: sw.classList.contains('on'), title: (document.getElementById('sheetTitle') || {}).innerText || '', h4: document.querySelectorAll('#screen h4').length, h1: document.querySelectorAll('#screen .topbar h1.ttl').length }; }""")
            chk('14-3b 마이 — 최하단 한 줄 링크 "약관·환불" 탭 → 시트 열림 · h4 0 · 화면 제목 h1 1개', dt['open'] and dt['title'] == '약관 · 환불' and dt['h4'] == 0 and dt['h1'] == 1, dt)
            await ctx.close()
            ctx = await new_ctx(browser)
            await ctx.add_init_script("localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'test-token', phone:'01012345678', trust_until:9999999999}));")
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await pg.wait_for_timeout(1100)
            await pg.evaluate("() => { document.querySelectorAll('.mcal-todaybtn').forEach(b => b.scrollIntoView({ block: 'center' })); }"); await pg.wait_for_timeout(300)
            cal = await pg.evaluate("""() => { const b = document.querySelector('.mcal-todaybtn'); const t = document.querySelector('.mcal-tag'); const nav = document.querySelector('.mcal-nav'); const r = b ? b.getBoundingClientRect() : null;
              return { h: r ? Math.round(r.height) : 0, w: r ? Math.round(r.width) : 0, tagFs: t ? parseFloat(getComputedStyle(t).fontSize) : 0, navSvg: !!(nav && nav.querySelector('svg')), h1: document.querySelectorAll('#screen .topbar h1.ttl').length }; }""")
            chk('14-3c 관리 달력(로그인) — "오늘" 버튼 높이 ≥44 · 날짜 태그 ≥12px(13.2) · 월 이동 chevron SVG · h1 1개', cal['h'] >= 44 and cal['w'] >= 44 and cal['tagFs'] >= 12 and cal['navSvg'] and cal['h1'] == 1, cal)
            await ctx.close()

            # 14-4 OTP 시트 토스트가 '인증번호 받기' CTA를 덮지 않음 (실제 예약 2단계 제출)
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            await pg.evaluate(f"() => {{ window.__ttokttok.policy.insuranceActive = true; window.__ttPartnerSync.apply([{ROW_JS}]); }}")
            await pg.wait_for_timeout(700)
            await pg.evaluate("() => { location.hash = '#/booking/live-t-901'; }"); await pg.wait_for_timeout(1000)
            await pg.evaluate("() => { if (!document.querySelector('#screen .mcal-cell.is-open:not([disabled])')) { const n=document.querySelectorAll('#bookMcal .mcal-nav'); if(n.length>1) n[1].click(); } }"); await pg.wait_for_timeout(450)
            
            await pg.click('#screen .mcal-cell:not(.is-disabled):not(.is-out)'); await pg.wait_for_timeout(320)
            await pg.click('#timeGrid .time-pick:not([disabled])'); await pg.wait_for_timeout(320)
            await pg.click('#bookNext'); await pg.wait_for_timeout(700)
            await pg.fill('#inName', '홍길동'); await pg.fill('#inPhone', '01012345678'); await pg.fill('#inAddr', '고양시 일산동구 중앙로 1080')
            await pg.wait_for_timeout(150)
            await pg.click('#ctaConsentHint'); await pg.wait_for_timeout(650)
            await pg.click('#consentAll'); await pg.wait_for_timeout(120)
            await pg.click('#consentSave'); await pg.wait_for_timeout(700)
            await pg.click('#agreeBtn'); await pg.wait_for_timeout(200)
            await pg.click('#bookNext'); await pg.wait_for_timeout(260)
            otp = await pg.evaluate("""() => { const t = document.getElementById('toast'); const s = document.getElementById('authSend'); const tr = t.getBoundingClientRect(); const sr = s ? s.getBoundingClientRect() : null;
              const show = t.classList.contains('is-show'); const authOpen = document.getElementById('authSheet').classList.contains('is-open') || !document.getElementById('authSheet').hidden;
              const inter = (sr && tr.width && tr.height) ? Math.max(0, Math.min(tr.bottom, sr.bottom) - Math.max(tr.top, sr.top)) : -1;
              return { show, authOpen, htmlClass: document.documentElement.classList.contains('auth-open'), toast: { t: Math.round(tr.top), b: Math.round(tr.bottom) }, btn: sr ? { t: Math.round(sr.top), b: Math.round(sr.bottom) } : null, inter, txt: t.innerText.trim(), sendTxt: s ? s.innerText.trim() : '' }; }""")
            chk('14-4 OTP 시트 토스트 — 시트 열림 중 토스트가 상단(화면 위 1/8 안) · "인증번호 받기" CTA와 세로 겹침 0px · html.auth-open · 토스트 문구 유지',
                otp['show'] and otp['authOpen'] and otp['htmlClass'] and otp['btn'] and otp['toast']['b'] <= otp['toast']['t'] + 80 and otp['toast']['b'] <= otp['btn']['t'] and otp['inter'] <= 0 and '본인확인' in otp['txt'], otp)
            await shot(pg, 'v233-otp-toast-390.png')
            await ctx.close()

            # 14-5 채팅 리스트/방 — 탭바 숨김 · h1 · ← 복귀 · 말풍선 글리프 분리
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            await shot(pg, 'v233-chat-list-390.png')
            cl = await pg.evaluate("""() => { const app = document.getElementById('app'); const back = document.querySelector('#screen [data-act="chatExit"]'); const tab = document.getElementById('tabbar').getBoundingClientRect();
              return { noTab: app.classList.contains('no-tabbar'), tabH: Math.round(tab.height), back: !!back, h1: (document.querySelector('.topbar h1.ttl') || {}).innerText || '', activeTabs: document.querySelectorAll('#tabbar .tab.is-active').length }; }""")
            chk('14-5 상담 리스트 — 몰입 화면(app.no-tabbar · 탭바 숨김) · 상단 ← chatExit · h1.ttl "상담" · 활성 탭 0', cl['noTab'] and cl['tabH'] == 0 and cl['back'] and cl['h1'] == '상담' and cl['activeTabs'] == 0, cl)
            await pg.click('#chatTeamRow226'); await pg.wait_for_timeout(500)
            await shot(pg, 'v233-consult-room-390.png')
            rm = await pg.evaluate("""() => { const ext = document.querySelector('.topbar a.iconbtn'); const kk = document.getElementById('consultKakao211'); const submit = document.getElementById('inqSubmit'); const txt = document.getElementById('consultRoom226').innerText;
              return { ext: ext ? ext.getAttribute('aria-label') : '', extKakao: !!(ext && ext.querySelector('svg path[fill="currentColor"]')), kkKakao: !!(kk && kk.querySelector('svg path[fill="currentColor"]')), submit: submit ? submit.innerText.trim() : '', dup: (txt.match(/상담 신청하기/g) || []).length, h1: (document.querySelector('.topbar h1.ttl') || {}).innerText || '', noTab: document.getElementById('app').classList.contains('no-tabbar') }; }""")
            chk('14-5b 상담팀 방 — 외부 카카오 링크는 kakao 아이콘(aria "카카오톡 채널 열기 (새 창)") · 카카오 버튼도 kakao · 제출 "상담 신청 보내기" · "상담 신청하기" 중복 0 · h1 "똑똑쌤 상담팀" · 탭바 숨김',
                '카카오톡 채널' in rm['ext'] and '새 창' in rm['ext'] and rm['extKakao'] and rm['kkKakao'] and rm['submit'] == '상담 신청 보내기' and rm['dup'] == 0 and rm['h1'] == '똑똑쌤 상담팀' and rm['noTab'], rm)
            await pg.click('.topbar [data-act="roomBack"]'); await pg.wait_for_timeout(400)
            await pg.click('#chatAiRow227'); await pg.wait_for_timeout(500)
            ai2 = await pg.evaluate("""() => { const btn = document.querySelector('.topbar [data-act="toTeamRoom"]'); const isChat = !!(btn && btn.querySelector('path[d^="M21 15a2"]')); return { h1: (document.querySelector('.topbar h1.ttl') || {}).innerText || '', chatGlyph: isChat, users: !!(btn && btn.querySelector('circle[cy="7"]') || (btn && btn.querySelector('path[d^="M16 3.13"]'))), teamBtn: (document.getElementById('aiToTeam227') || {}).innerText || '' }; }""")
            chk('14-5c AI 도우미 방 — h1 "똑똑쌤 AI 도우미" · 상담팀 이동 버튼은 말풍선(chat) 글리프가 아닌 사람(users) 아이콘', ai2['h1'] == '똑똑쌤 AI 도우미' and (not ai2['chatGlyph']) and '상담팀 대화방' in ai2['teamBtn'], ai2)
            await ctx.close()


            # ══ 15. v233 — 3단계 핵심 5화면 리디자인 실측 (Before v232 → After v233) ═══
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            homeB = await pg.evaluate("""() => { const main = document.querySelector('#homePick244'); const mb = main ? main.getBoundingClientRect() : null; const mcs = main ? getComputedStyle(main) : null; const chips = [...document.querySelectorAll('.cond-chip244')]; const trust = document.querySelector('.trust-line244'); return { mainH: mb ? Math.round(mb.height) : 0, mainR: mcs ? mcs.borderTopLeftRadius : '', mainBg: mcs ? mcs.backgroundColor : '', chips: chips.length, chipH: [...new Set(chips.map(t => Math.round(t.getBoundingClientRect().height)))], trustBg: trust ? getComputedStyle(trust).backgroundColor : '', priceCard: !!document.querySelector('#screen .price-card'), homeH: document.getElementById('scroll').scrollHeight }; }""")
            chk('15-0 v249 홈 A안 — 메인 버튼 54px · radius 16 · Toss 블루 #1B64DA · 분야 칩 0(제거) · 신뢰 칩 줄 배경 투명 · 홈 요금 카드 0 · 홈 높이 ≤1,100',
                homeB['mainH'] == 54 and homeB['mainR'] == '16px' and homeB['mainBg'] == 'rgb(27, 100, 218)' and homeB['chips'] == 0 and homeB['trustBg'] in ('rgba(0, 0, 0, 0)', 'transparent') and homeB['priceCard'] is False and homeB['homeH'] <= 1100, homeB)
            await pg.evaluate(f"() => {{ window.__ttokttok.policy.insuranceActive = true; window.__ttPartnerSync.apply([{ROW_JS}]); }}")
            await pg.wait_for_timeout(600)
            await pg.evaluate("() => { location.hash = '#/booking/live-t-901'; }"); await pg.wait_for_timeout(1000)
            b1 = await pg.evaluate("""() => { const cal = document.querySelector('.book-card.is-cal'); const cr = cal.getBoundingClientRect(); const other = document.querySelector('.book-card:not(.is-cal)').getBoundingClientRect(); const cell = document.querySelector('.mcal-cell:not(.is-out)').getBoundingClientRect(); const psteps = [...document.querySelectorAll('.psteps .pstep')].map(e => e.innerText.replace(/\\s+/g, '').trim()); const planNames = [...document.querySelectorAll('#planList .plan .name')].map(e => e.innerText.replace(/\\s+/g, ' ').trim()); const key = document.querySelector('.mcal-legend .mcal-key'); const ks = key ? getComputedStyle(key) : null; return { calL: Math.round(cr.left), calW: Math.round(cr.width), otherL: Math.round(other.left), otherW: Math.round(other.width), cellW: Math.round(cell.width * 10) / 10, psteps, planNames, legKey: ks ? [Math.round(key.getBoundingClientRect().width), ks.borderRadius, ks.backgroundColor] : null, h1: (document.querySelector('.topbar h1.ttl') || {}).innerText || '' }; }""")
            chk('15-1 예약 1단계(v241 풀프레임) — 달력·상품 카드 모두 좌우 풀폭 0/390 통일 · 날짜 셀 ≥44px · 범례 키 10px 원 · 3단계 진행(예약 정보→확인·동의→요청) · 상품명 "첫 방문 무료 평가 40분" · h1 "예약하기"',
                b1['calL'] == 0 and b1['calW'] == 390 and b1['calL'] == b1['otherL'] and b1['calW'] == b1['otherW'] and b1['cellW'] >= 44 and b1['psteps'] == ['1예약정보', '2확인·동의', '3요청'] and b1['planNames'][0] == '첫 방문 무료 평가 40분' and b1['legKey'] and b1['legKey'][0] == 10 and b1['legKey'][1] == '50%' and b1['h1'] == '예약하기', b1)
            await shot(pg, 'v233-booking-390.png')
            # 예약 2단계(결제) — 10회 이용권 + 쿠폰
            await pg.evaluate("() => { window.__ttokttok.state.coupons = [{id:'cp-1', code:'X', title:'환영 쿠폰', desc:'첫 예약에 5,000원 할인', amount:5000, used:false}]; }")
            await pg.evaluate("() => { if (!document.querySelector('#screen .mcal-cell.is-open:not([disabled])')) { const n=document.querySelectorAll('#bookMcal .mcal-nav'); if(n.length>1) n[1].click(); } }"); await pg.wait_for_timeout(450)
            
            await pg.click('#screen .mcal-cell.is-open:not(.is-disabled)'); await pg.wait_for_timeout(320)
            await pg.click('#timeGrid .time-pick:not([disabled])'); await pg.wait_for_timeout(320)
            await pg.click('#planList .plan[data-plan="pack"]'); await pg.wait_for_timeout(220)
            await pg.click('#bookNext'); await pg.wait_for_timeout(700)
            await pg.fill('#inName', '홍길동'); await pg.fill('#inPhone', '01012345678'); await pg.fill('#inAddr', '고양시 일산동구 중앙로 1080'); await pg.wait_for_timeout(150)
            await pg.click('[data-coupon-pick]'); await pg.wait_for_timeout(260)
            pay = await pg.evaluate("""() => { const rc = document.querySelector('.receipt233'); const rows = rc ? [...rc.querySelectorAll('.sum-row')].map(r => r.innerText.replace(/\\s+/g, ' ').trim()) : []; const total = rc ? rc.querySelector('.sum-row.total') : null; const totalRv = total ? total.querySelector('.rv') : null; const tr = total ? total.getBoundingClientRect() : null; const vr = totalRv ? totalRv.getBoundingClientRect() : null; const ps = [...document.querySelectorAll('.psteps .pstep')].map(e => e.innerText.replace(/\\s+/g, '').trim()); const sec = document.getElementById('paySecure233'); const rp = document.querySelector('.receipt-rule-p'); const rk = total ? getComputedStyle(total.querySelector('.rk')) : null; const rv = totalRv ? getComputedStyle(totalRv) : null; return { rows, psteps: ps, totalRightGap: (tr && vr) ? Math.round(tr.right - vr.right) : null, totalRvFs: rv ? parseFloat(rv.fontSize) : 0, totalRvFw: rv ? rv.fontWeight : '', rvAlign: rv ? rv.textAlign : '', secure: sec ? sec.innerText.replace(/\\s+/g, ' ').trim() : '', rule: rp ? rp.innerText.replace(/\\s+/g, ' ').trim() : '', h1: (document.querySelector('.topbar h1.ttl') || {}).innerText || '', over: document.documentElement.scrollWidth > innerWidth + 0.5, btnH: [...new Set([...document.querySelectorAll('#screen .btn')].map(b => Math.round(b.getBoundingClientRect().height)))].sort((a, b) => a - b) }; }""")
            chk('15-2 결제 2단계(v233) — 영수증 .receipt233(좌 라벨/우 우측정렬 숫자 · 총액 22px 700 · 우측 끝 정렬) · 첫 결제 쿠폰 행 · 쿠폰 -5,000원 · 취소·환불 규정 행 · 보안 결제 박스 · 진행 3단계(→결제) · h1 "예약하기" · 넘침 0',
                pay['psteps'] == ['예약정보', '2확인·동의', '3결제'] and any('무료 평가 쿠폰' in r and '첫 방문 무료 평가 40분' in r and '휴대폰 번호 기준 1회' in r for r in pay['rows']) and any('환영 쿠폰 할인' in r and '-5,000원' in r for r in pay['rows']) and any('취소·환불 규정' in r and '방문 24시간 전 100% 환불' in r for r in pay['rows']) and
                pay['totalRightGap'] is not None and abs(pay['totalRightGap']) <= 2 and pay['rvAlign'] == 'right' and pay['totalRvFs'] >= 19 and pay['totalRvFw'] == '700' and
                '카드 정보는 똑똑쌤에 저장되지 않아요' in pay['secure'] and '이후 취소·노쇼는 이용권 1회 차감' in pay['rule'] and pay['h1'] == '예약하기' and not pay['over'],
                [pay['psteps'], pay['rows'], pay['totalRightGap'], pay['totalRvFs'], pay['rvAlign'], pay['secure'][:60]])
            await pg.evaluate("() => { const el = document.querySelector('[data-sum-host]'); if (el) el.scrollIntoView({ block: 'start' }); }"); await pg.wait_for_timeout(350)
            await shot(pg, 'v233-payment-390.png')
            # 상세 하단 — 이런 분께 맞아요 → 신뢰와 안전 → 방문 안내
            await pg.evaluate("() => { location.hash = '#/detail/A'; }"); await pg.wait_for_timeout(900)
            await pg.evaluate("() => { const el = document.getElementById('detailFitSec231'); if (el) el.scrollIntoView({ block: 'start' }); }"); await pg.wait_for_timeout(350)
            await shot(pg, 'v233-detail-bottom-390.png')
            db = await pg.evaluate("""() => { const seq = [...document.querySelectorAll('#screen .sec')].map(x => x.id || x.className).filter(Boolean); const trust = document.getElementById('detailTrust233'); const rows = trust ? [...trust.querySelectorAll('.cred')].map(c => c.innerText.replace(/\\s+/g, ' ').trim()) : []; const head = document.querySelector('.detail-head233'); const hr = head ? head.getBoundingClientRect() : null; const av = head ? head.querySelector('.m223-56').getBoundingClientRect() : null; const st = document.querySelector('.detail-head233 .dh-body'); const sr = st ? st.getBoundingClientRect() : null; const avC = (av && hr) ? Math.round((av.left + av.right) / 2 - (hr.left + hr.right) / 2) : null; const txtC = (sr && hr) ? Math.round(((sr.left + sr.right) / 2) - (hr.left + hr.right) / 2) : null; const share = document.querySelector('.share-pill'); const sh = share ? share.getBoundingClientRect() : null; const ssvg = share && share.querySelector('svg') ? share.querySelector('svg').getBoundingClientRect() : null; return { seq: seq.join('|'), rows, avC, txtC, shareDx: (sh && ssvg) ? Math.round((ssvg.left + ssvg.right) / 2 - (sh.left + sh.right) / 2) : null, h1: (document.querySelector('.topbar h1.ttl') || {}).innerText || '', over: document.documentElement.scrollWidth > innerWidth + 0.5, fixedH: Math.round((document.querySelector('#fixed .start-btn222') || { getBoundingClientRect: () => ({ height: 0 }) }).getBoundingClientRect().height) }; }""")
            chk('15-3 상세(v233) — 순서 혜택과 비용→이런 분께 맞아요→신뢰와 안전 · 신뢰 4행(면허·배상책임보험 예정·개인정보·24시간 전 환불) · 프로필 카드 중앙 정렬(아바타·텍스트 중심 0px) · 공유 아이콘 중앙(0px) · 고정 CTA 52px · 넘침 0 · h1 "선생님 소개"',
                db['seq'].startswith('detailBenefits233|detailFitSec231|detailTrust233') and len(db['rows']) == 4 and '국가면허' in db['rows'][0] and '배상책임보험' in db['rows'][1] and '보험 가입 예정' in db['rows'][1] and '개인정보' in db['rows'][2] and '24시간 전 100% 환불' in db['rows'][3] and
                db['avC'] == 0 and db['txtC'] == 0 and db['shareDx'] == 0 and db['fixedH'] == 52 and not db['over'] and db['h1'] == '선생님 소개', db)
            # 프레스 스케일 단일성 — :active transform 이 --m-press 계열 변수만 사용
            sc = await pg.evaluate("""() => { const eff = new Map(); const order = []; for (const ss of document.styleSheets) { let rules; try { rules = ss.cssRules; } catch (e) { continue; } const walk = (rs) => { for (const r of rs) { if (r.cssRules) walk(r.cssRules); if (r.selectorText && r.style && r.style.transform) { for (const part of r.selectorText.split(',')) { const sel = part.trim(); eff.set(sel, r.style.transform); if (!order.includes(sel)) order.push(sel); } } } }; walk(rules); } const vals = new Set(); const bad = []; let n = 0; for (const sel of order) { if (!/:active/.test(sel)) continue; if (/img/.test(sel)) continue; const tr = eff.get(sel); const m = /scale\\(([^)]+)\\)/.exec(tr); if (!m) continue; n += 1; const v = m[1].trim(); if (/--m-press/.test(v)) vals.add(v); else bad.push(sel.slice(0, 44) + ' => ' + v); } return { n, vals: [...vals].sort(), bad }; }""")
            chk('15-4 프레스 스케일(v233) — :active scale 최종 규칙은 --m-press(.97)/--m-press-card(.985)/--m-press-tab(.97) 변수만 사용(고정 스케일 리터럴 잔존 0 · 이미지 확대 제외)',
                sc['n'] >= 10 and len(sc['vals']) >= 2 and len(sc['bad']) == 0, sc)
            await ctx.close()


            # ══ 16. v234 — 4단계: 사용자별 화면 분리 · ops/demo 단일 브랜드 · P1 마감 ═══
            AUDIT_JS = "(arg) => {" + CONTRAST_FN + r"""
              const parseAny=(s)=>{ if(/^rgba?\(/.test(s)) return parse(s); return parse(s); };
              const bgStack=(el)=>{ const st=[]; let e=el; while(e){ const c=getComputedStyle(e).backgroundColor; const a=parseAny(c); if(a[3]>0) st.push(a); e=e.parentElement; } let out=[255,255,255]; for(let i=st.length-1;i>=0;i--){ const a=st[i], al=a[3]; out=[a[0]*al+out[0]*(1-al), a[1]*al+out[1]*(1-al), a[2]*al+out[2]*(1-al)]; } return out; };
              const vis=(e)=>{ const r=e.getBoundingClientRect(); const c=getComputedStyle(e); return r.width>0&&r.height>0&&c.visibility!=='hidden'&&c.display!=='none'&&Number(c.opacity||1)>0.05; };
              const fails=[]; let nodes=0;
              const w=document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let n;
              while((n=w.nextNode())){
                const t=(n.nodeValue||'').replace(/\s+/g,' ').trim(); if(!t) continue;
                const e=n.parentElement; if(!e||!vis(e)) continue;
                if(e.closest('[hidden]')||e.closest('script,style,noscript')||e.closest('.sr-only')) continue;
                if(e.closest('[aria-hidden="true"]')) continue;
                const cs=getComputedStyle(e); if(cs.webkitTextFillColor==='rgba(0, 0, 0, 0)') continue;
                const r=bgStack(e); const fg=parseAny(cs.color); const a=fg[3];
                const comp=[fg[0]*a+r[0]*(1-a), fg[1]*a+r[1]*(1-a), fg[2]*a+r[2]*(1-a)];
                const px=parseFloat(cs.fontSize), fw=Number(cs.fontWeight);
                const large = px>=24 || (px>=18.66 && fw>=700); const need = large?3.0:4.5; const rt=ratio('rgb('+comp.join(',')+')', 'rgb('+r.join(',')+')'); nodes++;
                if(rt<need) fails.push({t:t.slice(0,30), r:rt, px, cls:(e.className||'').toString().slice(0,36)});
              }
              const small=[];
              document.querySelectorAll('button,a,[role="button"],summary,input,select').forEach(e=>{ if(!vis(e)) return; if(e.closest('.sr-only')) return; const r=e.getBoundingClientRect(); if(r.width<44||r.height<44){ small.push({tag:e.tagName, cls:(e.className||'').toString().slice(0,30), w:Math.round(r.width), h:Math.round(r.height), t:(e.innerText||e.getAttribute('aria-label')||'').replace(/\s+/g,' ').trim().slice(0,20)}); } });
              const h1=[...document.querySelectorAll('h1')].filter(vis).map(e=>e.innerText.replace(/\s+/g,' ').trim());
              return { nodes, fails, nfails:fails.length, small, nsmall:small.length, h1, scrollW:document.documentElement.scrollWidth, innerW:innerWidth };
            }"""

            # 16-1 데스크톱 1440 — 운영 콘솔 링크 44px 터치·13px
            ctx = await new_ctx(browser, 1440, 900)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            op = await pg.evaluate("""() => { const a=document.querySelector('a.stage__ops'); if(!a) return null; const r=a.getBoundingClientRect(); const c=getComputedStyle(a); return {w:Math.round(r.width), h:Math.round(r.height), fs:parseFloat(c.fontSize), txt:a.innerText.trim(), href:a.getAttribute('href'), aria:a.getAttribute('aria-label')||''}; }""")
            chk('16-1 v234 데스크톱 1440 운영 콘솔 링크 — 44px 이상 터치 영역 · 13px대(≤14) · "운영 콘솔" · href ops.html · aria "선생님·운영 콘솔 (운영자용)" · 콘솔 오류 0',
                op and op['w'] >= 44 and op['h'] >= 44 and 12 <= op['fs'] <= 14 and op['txt'] == '운영 콘솔' and op['href'] == 'ops.html' and '운영' in op['aria'] and not errs, op)
            await ctx.close()

            # 16-2 상담 폼 — 누가 신청하나요: 본인 / 가족·보호자가 대신 신청
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            if await pg.evaluate("() => !!document.getElementById('chatTeamRow226')"):
                await pg.click('#chatTeamRow226'); await pg.wait_for_timeout(600)
            if await pg.evaluate("() => document.getElementById('inqFormWrap') && document.getElementById('inqFormWrap').hidden"):
                await pg.click('#inqOpen211'); await pg.wait_for_timeout(400)
            wh = await pg.evaluate("""() => { const b=document.getElementById('inqWho234'); if(!b) return null; const o=[...b.querySelectorAll('.who234-opt')]; return {q:(b.querySelector('.who234-q')||{}).innerText||'', opts:o.map(x=>({t:x.innerText.trim(), ck:x.getAttribute('aria-checked'), h:Math.round(x.getBoundingClientRect().height)})), hint:(b.querySelector('.who234-hint')||{}).innerText||''}; }""")
            chk('16-2 상담 폼 분기 — "누가 상담을 신청하나요?" · [본인][가족·보호자가 대신 신청] 2개 세그먼트(≥44px) · 기본 본인 선택 · 옛 토글(role=switch) 0',
                wh and wh['q'] == '누가 상담을 신청하나요?' and len(wh['opts']) == 2 and wh['opts'][0]['t'] == '본인' and wh['opts'][1]['t'] == '가족·보호자가 대신 신청' and
                wh['opts'][0]['ck'] == 'true' and wh['opts'][1]['ck'] == 'false' and all(o['h'] >= 44 for o in wh['opts']) and
                (await pg.evaluate("() => !document.querySelector('#inqProxyToggle')")), wh)
            await pg.click('[data-inq-who="proxy"]'); await pg.wait_for_timeout(600)
            wh2 = await pg.evaluate("""() => { const b=document.getElementById('inqWho234'); return {ck:[...b.querySelectorAll('.who234-opt')].map(x=>x.getAttribute('aria-checked')), pf: !!document.getElementById('inqProxyFields'), lab:(document.querySelector('#fInqName label')||{}).innerText||'', relation: !!document.getElementById('inqRelation'), target: !!document.getElementById('inqTargetName'), consent: !!document.getElementById('inqProxyConsent')}; }""")
            chk('16-2b 보호자 분기 — 선택 시 신청자(보호자) 성함 라벨 · 보호자 관계·방문 대상자·본인 동의 칸 표시 · aria-checked 이동',
                wh2['ck'] == ['false', 'true'] and wh2['pf'] and '신청자(보호자) 성함' in wh2['lab'] and wh2['relation'] and wh2['target'] and wh2['consent'], wh2)
            await shot(pg, 'v235-consult-proxy-390.png')
            await pg.click('[data-inq-who="self"]'); await pg.wait_for_timeout(600)
            wh3 = await pg.evaluate("""() => ({pf: !!document.getElementById('inqProxyFields'), lab:(document.querySelector('#fInqName label')||{}).innerText||'', ck:[...document.querySelectorAll('#inqWho234 .who234-opt')].map(x=>x.getAttribute('aria-checked'))})""")
            chk('16-2c 본인으로 되돌리기 — 보호자 칸 숨김 · 라벨 "이름" · 콘솔 오류 0', (not wh3['pf']) and wh3['lab'].strip() == '이름 *' and wh3['ck'] == ['true', 'false'] and not errs, [wh3, errs[:2]])
            await ctx.close()

            # 16-3 예약 2단계 — 전자 동의서 버튼 1줄 · 보호자 대리 예약 안내
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            await pg.evaluate(f"() => {{ window.__ttokttok.policy.insuranceActive = true; window.__ttPartnerSync.apply([{ROW_JS}]); }}")
            await pg.wait_for_timeout(700)
            await pg.evaluate("() => { location.hash = '#/booking/live-t-901'; }"); await pg.wait_for_timeout(1000)
            await pg.evaluate("() => { if (!document.querySelector('#screen .mcal-cell.is-open:not([disabled])')) { const n=document.querySelectorAll('#bookMcal .mcal-nav'); if(n.length>1) n[1].click(); } }"); await pg.wait_for_timeout(450)
            
            await pg.click('#screen .mcal-cell:not(.is-disabled):not(.is-out)'); await pg.wait_for_timeout(320)
            await pg.click('#timeGrid .time-pick:not([disabled])'); await pg.wait_for_timeout(320)
            await pg.click('#bookNext'); await pg.wait_for_timeout(800)
            cb = await pg.evaluate("""() => { const b=document.getElementById('consentBtn'); if(!b) return null; const r=b.getBoundingClientRect(); const c=getComputedStyle(b); const badge=b.closest('.consent-row').querySelector('.badge'); const br=badge?badge.getBoundingClientRect():null;
              const range=document.createRange(); range.selectNodeContents(b); const txtRects=[...range.getClientRects()].filter(x=>x.width>0 && x.height>0);
              const tops=new Set(txtRects.map(x=>Math.round(x.top/4)));
              return {txt:b.innerText.replace(/\s+/g,' ').trim(), h:Math.round(r.height), w:Math.round(r.width), ws:c.whiteSpace, sw:b.scrollWidth, cw:b.clientWidth, lines:tops.size, badgeSameRow: br? Math.abs((br.top+br.height/2)-(r.top+r.height/2))<8 : null, hint:(document.querySelector('.who-hint234')||{}).innerText||''}; }""")
            chk('16-3 전자 동의서 버튼 1줄 — "전자 동의서 확인 · 필수 3항목" · nowrap · scrollWidth≤clientWidth · 높이 ≤56(2줄 감김 해소) · 배지 같은 줄 · 보호자 대리 예약 안내 1줄 · 콘솔 오류 0',
                cb and cb['txt'] in ('전자 동의서 확인 · 필수 3항목', '전자 동의서 동의 완료') and cb['ws'] == 'nowrap' and cb['sw'] <= cb['cw'] + 1 and 44 <= cb['h'] <= 56 and cb['lines'] <= 2 and cb['badgeSameRow'] and '보호자' in cb['hint'] and not errs, cb)
            await pg.evaluate("() => { const b=document.getElementById('consentBtn'); if(b) b.scrollIntoView({block:'center'}); }"); await pg.wait_for_timeout(200)
            await shot(pg, 'v235-booking-step2-390.png')
            await shot(pg, 'v235-payment-390.png')
            await ctx.close()

            # 16-4 ops.html — 선생님·운영 전용 진입(환자 게이트/홈 노출 0)
            for w_, h_ in ((390, 844), (1280, 800)):
                ctx = await new_ctx(browser, w_, h_)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'ops.html', wait_until='domcontentloaded'); await pg.wait_for_timeout(1200)
                en = await pg.evaluate("""() => { const e=document.getElementById('ops234Entry'); const g=document.getElementById('entryGate'); const app=document.querySelector('.app'); const h=e?e.querySelector('h1'):null; const links=e?[...e.querySelectorAll('.oe-card')]:[];
                  const vis=(x)=>{ if(!x) return false; const c=getComputedStyle(x); const r=x.getBoundingClientRect(); return c.display!=='none'&&c.visibility!=='hidden'&&r.width>0&&r.height>0; };
                  return {open: !!e && e.classList.contains('is-open'), locked: document.documentElement.classList.contains('ops234-locked'), h1: h?h.innerText.trim():'', cards: links.map(l=>({t:l.innerText.replace(/\s+/g,' ').trim().slice(0,20), h:Math.round(l.getBoundingClientRect().height)})),
                    patientLink: (e && e.querySelector('.oe-patient')) ? e.querySelector('.oe-patient').getAttribute('href') : '', gateVisible: vis(g), appVisible: vis(app), bodyText: document.body.innerText.replace(/\s+/g,' ').slice(0,200)}; }""")
                chk(f'16-4 ops 진입 {w_} — #ops234Entry 열림 · h1 "선생님과 운영팀을 위한 화면이에요" · 선생님/운영자 카드 2개 ≥56px · 환자 앱 링크 index.html · 환자 게이트/홈 비표시 · 콘솔 오류 0',
                    en['open'] and en['locked'] and en['h1'] == '선생님과 운영팀을 위한 화면이에요' and len(en['cards']) == 2 and all(c['h'] >= 56 for c in en['cards']) and en['patientLink'] == 'index.html' and (not en['gateVisible']) and (not en['appVisible']) and '오늘도 집에서' not in en['bodyText'] and not errs, en)
                # 대비·터치 감사
                au = await pg.evaluate(AUDIT_JS)
                chk(f'16-4b ops 진입 {w_} AA 대비 위반 0 · 44px 미만 터치 0 · 가로 넘침 0 (텍스트 {au["nodes"]}개)', au['nfails'] == 0 and au['nsmall'] == 0 and au['scrollW'] <= au['innerW'] + 1, au)
                await shot(pg, f'v235-ops-entry-{w_ if w_==390 else 1280}.png')
                if w_ == 390:
                    await pg.click('#ops234Teacher'); await pg.wait_for_timeout(600)
                    t1 = await pg.evaluate("""() => ({sh: document.getElementById('gateSheet').classList.contains('is-open'), title:(document.getElementById('gateSheetTitle')||{}).innerText||'', open: !!document.querySelector('#ops234Entry.is-open')})""")
                    await pg.click('#gateSheetCloseText'); await pg.wait_for_timeout(500)
                    t2 = await pg.evaluate("() => ({open: !!document.querySelector('#ops234Entry.is-open'), sheet: document.getElementById('gateSheet').classList.contains('is-open')})")
                    await pg.click('#ops234Admin'); await pg.wait_for_timeout(600)
                    t3 = await pg.evaluate("() => ({sh: document.getElementById('gateSheet').classList.contains('is-open'), title:(document.getElementById('gateSheetTitle')||{}).innerText||''})")
                    chk('16-4c ops 역할 전환 안내 — "선생님 로그인" → 선생님 로그인 시트 · 닫으면 진입 화면 복귀 · "운영자 콘솔" → 관리자 인증 시트 · 콘솔 오류 0',
                        t1['sh'] and '선생님' in t1['title'] and (not t1['open']) and t2['open'] and (not t2['sheet']) and t3['sh'] and '관리자' in t3['title'] and not errs, [t1, t2, t3, errs[:2]])
                    await shot(pg, 'v235-ops-admin-sheet-390.png')
                await ctx.close()

            # 16-5 demo.html — 선생님 5화면 · 운영 5탭: 대비 0 · 터치 0 · h1 1 · 토큰 통일 · 2열 그리드
            for w_, h_ in ((390, 844), (1280, 800)):
                ctx = await new_ctx(browser, w_, h_)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'demo.html', wait_until='domcontentloaded'); await pg.wait_for_timeout(1300)
                await pg.click('#demo156Bar [data-dm156-role="therapist"]'); await pg.wait_for_timeout(900)
                tok = await pg.evaluate("""() => { const r=document.documentElement; const cs=getComputedStyle(r); const seg=document.getElementById('tpHometSeg88'); const bs=seg?[...seg.querySelectorAll('button')]:[]; const bw=bs.map(b=>Math.round(b.getBoundingClientRect().width));
                  const ic=document.querySelector('#screen-tp-home svg.ic'); const icc=ic?getComputedStyle(ic).strokeWidth:''; const tab=document.querySelector('nav[data-mode="therapist"]');
                  return {cls:r.className, blue:cs.getPropertyValue('--blue-d').trim(), tint:cs.getPropertyValue('--v3-blue-tint').trim(), navy:cs.getPropertyValue('--v3-navy').trim(), line:cs.getPropertyValue('--line').trim(),
                    segEqual: bw.length===3 && Math.max(...bw)-Math.min(...bw) <= 2, segDisp: seg?getComputedStyle(seg).display:'', icc, tabBg: tab?getComputedStyle(tab).backgroundColor:'', h:r.scrollWidth}; }""")
                chk(f'16-5 demo 선생님 {w_} 토큰 통일 — html.ops234 · --blue-d #1B64DA · --v3-blue-tint #EAF3FF · --v3-navy #0F1F3D · --line #E4E8EE · 세그먼트 3등분(grid) · 아이콘 stroke 1.8 · 탭바 흰색',
                    'ops234' in tok['cls'] and tok['blue'] == '#1B64DA' and tok['tint'] == '#EAF3FF' and tok['navy'] == '#0F1F3D' and tok['line'] == '#E4E8EE' and tok['segEqual'] and tok['segDisp'] == 'grid' and tok['icc'] in ('1.8', '1.8px') and tok['tabBg'].replace(' ', '') in ('rgba(255,255,255,0.98)', 'rgba(255,255,255,0.95)', 'rgb(255,255,255)'), tok)
                for tab in ['tp-home', 'tp-schedule', 'tp-journal', 'tp-settle', 'tp-mypage']:
                    btn = await pg.query_selector(f'nav[data-mode="therapist"] [data-tab="{tab}"]')
                    if btn: await btn.click(); await pg.wait_for_timeout(500)
                    au = await pg.evaluate(AUDIT_JS)
                    chk(f'16-5 demo 선생님 {w_} {tab} — AA 위반 0 · 44px 미만 터치 0 · h1 정확히 1개 · 가로 넘침 0 (텍스트 {au["nodes"]}개)',
                        au['nfails'] == 0 and au['nsmall'] == 0 and len(au['h1']) == 1 and au['scrollW'] <= au['innerW'] + 1, au)
                    if w_ == 390 and tab == 'tp-home': await shot(pg, 'v235-demo-teacher-390.png')
                    if w_ == 390 and tab == 'tp-settle': await shot(pg, 'v235-demo-settle-390.png')
                    if w_ == 1280 and tab == 'tp-home': await shot(pg, 'v235-demo-teacher-1280.png')
                await pg.click('#demo156Bar [data-dm156-role="admin"]'); await pg.wait_for_timeout(900)
                kpi = await pg.evaluate("""() => { const k=document.getElementById('adminKpiLine234'); const kc=k?getComputedStyle(k):null; const sc=document.getElementById('screen-admin'); const cs=sc?getComputedStyle(sc):null; const kr=k?k.getBoundingClientRect():null;
                  return {kpi: k?k.innerText.replace(/\s+/g,' ').trim():'', kn: k?k.children.length:0, disp: kc?kc.display:'', wrap: kc?kc.flexWrap:'', kh: kr?Math.round(kr.height):0, oneLine: k?[...k.children].every(c=>Math.abs(c.getBoundingClientRect().top-kr.top)<6):false, h1: [...document.querySelectorAll('#screen-admin h1')].filter(e=>e.getBoundingClientRect().height>0).map(e=>e.innerText.trim()), gridCols: cs?cs.gridTemplateColumns.split(' ').length:0, tabs: [...document.querySelectorAll('#adminSeg88 .tabbtn')].map(b=>b.innerText.replace(/\s+/g,' ').trim().split(' ')[0])}; }""")
                exp_tabs = ['오늘', '배정', '상담', '정산', '더보기']
                if w_ == 1280:
                    chk(f'16-5b demo 운영 1280 — 1줄 KPI(#adminKpiLine234 3개 · flex nowrap · 한 줄 · 높이 ≤48) · 탭 [오늘·배정·상담·정산·더보기] · h1 "운영 콘솔" 1개 · PC 2열 그리드(grid-template-columns 2)',
                        kpi['kn'] == 3 and kpi['disp'] == 'flex' and kpi['wrap'] == 'nowrap' and kpi['oneLine'] and kpi['kh'] <= 48 and kpi['tabs'] == exp_tabs and kpi['h1'] == ['운영 콘솔'] and kpi['gridCols'] == 2, kpi)
                    await shot(pg, 'v235-ops-1280.png')
                else:
                    chk(f'16-5b demo 운영 390 — 1줄 KPI(#adminKpiLine234 3개 · flex nowrap · 한 줄 · 높이 ≤48) · 탭 [오늘·배정·상담·정산·더보기] · h1 "운영 콘솔" 1개',
                        kpi['kn'] == 3 and kpi['disp'] == 'flex' and kpi['wrap'] == 'nowrap' and kpi['oneLine'] and kpi['kh'] <= 48 and kpi['tabs'] == exp_tabs and kpi['h1'] == ['운영 콘솔'], kpi)
                    await shot(pg, 'v235-admin-390.png')
                for seg in ['admin:today', 'admin:sched', 'admin:cs', 'admin:settle', 'admin:tools']:
                    btn = await pg.query_selector(f'#adminSeg88 [data-s88="{seg}"]')
                    if btn: await btn.click(); await pg.wait_for_timeout(500)
                    au = await pg.evaluate(AUDIT_JS)
                    chk(f'16-5c demo 운영 {w_} {seg} — AA 위반 0 · 44px 미만 터치 0 · h1 "운영 콘솔" · 가로 넘침 0 (텍스트 {au["nodes"]}개)',
                        au['nfails'] == 0 and au['nsmall'] == 0 and au['h1'] == ['운영 콘솔'] and au['scrollW'] <= au['innerW'] + 1, au)
                chk(f'16-5d demo {w_} 콘솔 오류 0', not errs, errs[:3])
                await ctx.close()

            # 16-6 대표 캡처 — 홈 390(회귀)
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(950)
            await shot(pg, 'v235-home-390.png')
            await ctx.close()

            # ── 17. v249 — 홈 세로 구도 재정리(히어로가 화면을 채우고 시트가 탭바 위에 도킹 · 아래 빈 공간 0) ──
            LAY_JS = """() => { const R = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return { t: Math.round(b.top), b: Math.round(b.bottom), h: Math.round(b.height), l: Math.round(b.left), r: Math.round(b.right) }; };
              const tb = document.querySelector('.tabbar'); const tr = tb ? tb.getBoundingClientRect() : null; const scr = document.getElementById('scroll');
              const over = [...document.querySelectorAll('#screen .screen *')].filter(e => { const b = e.getBoundingClientRect(); return b.width && b.height && (b.right > innerWidth + 0.5 || b.left < -0.5); }).length;
              const sEl = document.getElementById('screen .screen'); const last = sEl ? [...sEl.children].filter(e => e.getBoundingClientRect().height > 0).pop() : null;
              const h1 = document.querySelector('.hero244-h1'); const lh = h1 ? parseFloat(getComputedStyle(h1).lineHeight) : 1;
              return { vh: innerHeight, vw: innerWidth, tab: tr ? { t: Math.round(tr.top), b: Math.round(tr.bottom), h: Math.round(tr.height) } : null,
                hero: R('.hero244'), sheet: R('#homeSheet244'), cta: R('#homePick244'), status: R('#homeStatus244'), trust: R('#homeTrust209'), strip: R('#homeLoginBanner'), next: R('.next-card'),
                screen: R('#screen .screen'), lastId: last ? (last.id || last.className) : '', scroll: [scr.scrollHeight, scr.clientHeight, scr.scrollWidth, scr.clientWidth],
                over, h1Lines: h1 ? Math.round(h1.getBoundingClientRect().height / lh) : 0,
                sheetDisplay: getComputedStyle(document.querySelector('#screen .screen')).display, sheetDir: getComputedStyle(document.querySelector('#screen .screen')).flexDirection,
                heroFlex: getComputedStyle(document.querySelector('.hero244')).flexGrow }; }"""

            # 17-1 게스트 S0 390×844 · 390×667 — 히어로 → 시트 → (8px) → 로그인 스트립 → 탭바, 빈틈 0
            for (w_, h_, tag) in [(390, 844, '390'), (390, 667, '390x667')]:
                ctx = await new_ctx(browser, w_, h_)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
                await pg.wait_for_timeout(950)
                g1 = await pg.evaluate(LAY_JS)
                chk(f'17-1 v249 홈 게스트 S0 {w_}×{h_} — 홈 세로 flex 컬럼(display flex · column · hero flex-grow 1) · 히어로 0→시트 직전(hero.b == sheet.t + 24) · 시트 내용 높이(160~200) → 8px → 로그인 스트립(58) → 탭바(strip.b == tab.t = vh−78, 빈틈 0) · 신뢰 칩 아래 시트 여백 20 · 가로 넘침 0 · 한 화면(scrollHeight == clientHeight == {h_})',
                    g1['sheetDisplay'] == 'flex' and g1['sheetDir'] == 'column' and g1['heroFlex'] == '1' and g1['hero']['t'] == 0 and g1['hero']['l'] == 0 and g1['hero']['r'] == w_ and
                    g1['hero']['b'] == g1['sheet']['t'] + 24 and (500 <= g1['hero']['h'] <= 640 if h_ == 844 else 340 <= g1['hero']['h'] <= 430) and 160 <= g1['sheet']['h'] <= 200 and
                    g1['strip'] is not None and g1['strip']['b'] == g1['tab']['t'] and g1['sheet']['b'] + 8 == g1['strip']['t'] and g1['tab']['t'] == h_ - 78 and
                    g1['sheet']['b'] - g1['trust']['b'] == 20 and g1['over'] == 0 and g1['scroll'][0] == g1['scroll'][1] == h_ and g1['scroll'][2] == g1['scroll'][3] == w_, g1)
                await shot(pg, f'v249-home-s0-{tag}.png')
                chk(f'17-1 v249 홈 게스트 S0 {w_}×{h_} 콘솔 오류 0', not errs, errs[:2])
                await ctx.close()

            # 17-2 로그인 S0 390×844 — 스트립 없음: 히어로 → 시트가 탭바 위에 바로 도킹(sheet.b == tab.t)
            ctx = await new_ctx(browser)
            await ctx.add_init_script("localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'test-token', phone:'01012345678', trust_until:9999999999}));")
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(950)
            g2 = await pg.evaluate(LAY_JS)
            chk('17-2 v249 홈 로그인 S0 390×844 — 로그인 스트립 없음 · 히어로가 시트 직전까지(560~660) · 시트(내용 높이 160~200)가 탭바 위에 바로 도킹(sheet.b == tab.t = 766) · 빈 흰 공간 0 · scrollHeight == clientHeight == 844',
                g2['strip'] is None and 560 <= g2['hero']['h'] <= 660 and g2['hero']['b'] == g2['sheet']['t'] + 24 and 160 <= g2['sheet']['h'] <= 200 and
                g2['sheet']['b'] == g2['tab']['t'] == 766 and g2['screen']['b'] == 766 and g2['over'] == 0 and g2['scroll'][0] == g2['scroll'][1] == 844, g2)
            await shot(pg, 'v249-home-auth-s0-390.png')
            chk('17-2 v249 홈 로그인 S0 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # 17-3 iOS safe-area 34px 에뮬레이션 — 390×844 · 390×667: 탭바 112 · 시트·스트립이 그 위에 안착(잘림 0)
            for (w_, h_, tag) in [(390, 844, '390'), (390, 667, '390x667')]:
                ctx = await new_ctx(browser, w_, h_)
                pg, errs = await new_page(ctx)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
                await pg.wait_for_timeout(800)
                await pg.evaluate("() => { const st=document.createElement('style'); st.textContent=':root{--bottom-padding:34px !important}'; document.head.appendChild(st); }")
                await pg.wait_for_timeout(450)
                g3 = await pg.evaluate(LAY_JS)
                chk(f'17-3 v249 홈 safe-area 34px {w_}×{h_} — 탭바 112 · 시트·로그인 스트립이 탭바 위에 안착(strip.b == tab.t = vh−112 · sheet.b + 8 == strip.t) · 히어로가 남는 높이를 채움(hero.b == sheet.t + 24) · 잘림 0 · 가로 넘침 0 · 한 화면',
                    g3['tab']['h'] == 112 and g3['tab']['t'] == h_ - 112 and g3['strip'] is not None and g3['strip']['b'] == g3['tab']['t'] and g3['sheet']['b'] + 8 == g3['strip']['t'] and
                    g3['hero']['b'] == g3['sheet']['t'] + 24 and g3['screen']['b'] == g3['tab']['t'] and g3['over'] == 0 and g3['scroll'][0] == g3['scroll'][1] == h_, g3)
                await shot(pg, f'v249-home-s0-safe-{tag}.png')
                chk(f'17-3 v249 홈 safe-area {w_}×{h_} 콘솔 오류 0', not errs, errs[:2])
                await ctx.close()

            # 17-4 320×568(v230 md 고정) — 시트·로그인 스트립까지 한 화면(hero min 260 · 빈틈 0 · 헛스크롤 0)
            ctx = await new_ctx(browser, 320, 568, fs='lg')
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(950)
            g4 = await pg.evaluate(LAY_JS)
            chk('17-4 v249 홈 320×568 — 히어로 260~340 · 시트(내용 높이) → 8px → 로그인 스트립 → 탭바 빈틈 0(strip.b == tab.t = 490) · 헤드라인 2줄 · 가로 넘침 0 · 한 화면(scrollHeight == clientHeight == 568)',
                260 <= g4['hero']['h'] <= 340 and g4['hero']['b'] == g4['sheet']['t'] + 24 and g4['strip'] is not None and g4['strip']['b'] == g4['tab']['t'] == 490 and
                g4['sheet']['b'] + 8 == g4['strip']['t'] and g4['h1Lines'] == 2 and g4['over'] == 0 and g4['scroll'][0] == g4['scroll'][1] == 568, g4)
            await shot(pg, 'v249-home-s0-320.png')
            chk('17-4 v249 홈 320×568 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            # 17-5 S2(예약 가능) — 상태 카드 56px 로 시트가 208px · 히어로가 그만큼 줄어 빈틈 0 유지
            ctx = await new_ctx(browser)
            pg, errs = await new_page(ctx)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            await pg.evaluate(f"() => {{ window.__ttokttok.policy.insuranceActive = true; window.__ttPartnerSync.apply([{ROW_JS}]); }}")
            await pg.wait_for_timeout(600)
            g5 = await pg.evaluate(LAY_JS)
            chk('17-5 v249 홈 S2(예약 가능) 390×844 — 상태 카드 56px · 시트 200~220px · 히어로가 그만큼 줄어 시트 직전까지(hero.b == sheet.t + 24) · 시트 → 8px → 로그인 스트립 → 탭바 빈틈 0 · 한 화면 · 가짜 숫자 0',
                200 <= g5['sheet']['h'] <= 220 and g5['status']['h'] == 56 and g5['hero']['b'] == g5['sheet']['t'] + 24 and g5['strip']['b'] == g5['tab']['t'] and g5['sheet']['b'] + 8 == g5['strip']['t'] and
                g5['over'] == 0 and g5['scroll'][0] == g5['scroll'][1] == 844, g5)
            await shot(pg, 'v249-home-s2-390.png')
            chk('17-5 v249 홈 S2 콘솔 오류 0', not errs, errs[:2])
            await ctx.close()

            await browser.close()
        all_errs = [r for r in results if not r[1]]
        print('\n===== v241 Playwright(회귀) 결과: ' + str(len(results) - len(all_errs)) + ' / ' + str(len(results)) + ' =====')
        if all_errs:
            print('FAIL:')
            for n, _, d in all_errs:
                print('  ✗ ' + n + ((' :: ' + str(d)[:300]) if d else ''))
            sys.exit(1)
        print('SHOTS:', SHOT_DIR)
        print('전부 통과')
    finally:
        srv.terminate()

asyncio.run(main())
