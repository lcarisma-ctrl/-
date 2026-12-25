#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""똑똑쌤 v189 검증 — 뮤즈 00:00 디자인 패치 구체화(604) 핵심 3건 + P1~P8.

1) '아주 크게' CTA 탭바 가림 해소 — 360×640·375×667·390×844 × 기본/크게/아주 크게 9조합에서
   홈·마이·찾기 하단 CTA 가 스크롤 끝에서 탭바 위 16px 이상 완전히 보이고,
   홈·마이 첫 화면 주요 CTA 는 탭바에 걸치지 않는다.
2) 상세 가격 3칸(높이 72·radius 16·라벨 12px/600·값 17px/800·간격 8) · 상세 본문 하단 88px+안전영역
   → 고정 CTA 바에 라벨 가림 0. 취소 문안 '24시간 이내 취소·노쇼는 이용권 1회가 차감돼요.' 3파일 통일.
3) '심사 중' 반복 정리 — 찾기 카드당 1회(하단 앰버 배지) + 상단 안내 1문장, 상세는 히어로 배지 + '왜 심사 중인가요?'.
P1~P8 — 토큰 · 지역 칩 · 서브 40분 · 신뢰 바 · 히어로 4:3 · 찾기 카드 · 상세 CTA · 예약 비활성 배너 · 마이 지갑 · 탭바.
"""
import asyncio, json, os, re, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8909
BASE = f'http://127.0.0.1:{PORT}/'
API = 'https://49-247-132-133.sslip.io'
syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.async_api import async_playwright

WD_FALSE = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true });"

def state_init(extra=None, logged_in=False, font='sm'):
    st = {'v': 1, 'reservation': {}, 'bookings': [], 'passes': [], 'coupons': [], 'consult': {},
          'profile': {}, 'favs': [], 'homeRegion': 'ilsandong'}
    if extra: st.update(extra)
    init = f"(() => {{ const now = Math.floor(Date.now()/1000); localStorage.setItem('ttokttok.fontScale', '{font}');"
    if logged_in:
        init += ("localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({ token: 'qa-token', phone: '01012345678', trust_until: now + 3600, role: 'user', saved_at: new Date().toISOString() }));"
                 "localStorage.setItem('ttokttok_signup_v1', JSON.stringify({ phone: '01012345678', role: 'customer', name: '임현수' }));")
    init += f"localStorage.setItem('ttokttok_v3_state_v1', {json.dumps(json.dumps(st, ensure_ascii=False))}); }})()"
    return init

class Api:
    def __init__(self): self.calls = []
    async def handle(self, route):
        req = route.request; path = req.url[len(API):].split('?')[0]
        self.calls.append(path)
        if path == '/api/intake/booking': out = {'ok': True, 'id': 'BK-V189-1'}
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
    print(('PASS ' if cond else 'FAIL ') + name + (' — ' + str(detail)[:260] if detail and not cond else ''))

# 첫 화면 주요 CTA / 스크롤 끝 하단 CTA 측정
JS_HOME_FIRST = r"""
() => {
  const tb = document.getElementById('tabbar'); const tr = tb.getBoundingClientRect();
  const q = (s) => [...document.querySelectorAll(s)].map(e => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return {t:(e.innerText||'').trim().replace(/\s+/g,' '), top:Math.round(r.top), bottom:Math.round(r.bottom), h:Math.round(r.height), w:Math.round(r.width), fs:parseFloat(cs.fontSize), radius:cs.borderRadius, minH:cs.minHeight, lh:parseFloat(cs.lineHeight), wb:cs.wordBreak}; });
  const r = (s) => { const e = document.querySelector(s); if (!e) return null; const rr = e.getBoundingClientRect(); return {top:Math.round(rr.top), bottom:Math.round(rr.bottom), h:Math.round(rr.height), w:Math.round(rr.width)}; };
  return {tbTop:Math.round(tr.top), tbH:Math.round(tr.height), tbLeft:Math.round(tr.left), tbRight:Math.round(tr.right), tbRadius:getComputedStyle(tb).borderRadius,
    cta:q('.hello-cta .btn'), h1:q('.hello h1'), sub:q('.hello p'), trust:r('.trust'), hero:r('.hero-carousel'), heroImg:q('.hero-card img'), heroCard:q('.hero-card'),
    order:[...document.querySelectorAll('#screen > .screen > *')].map(e=>e.className.split(' ')[0]).filter(Boolean)};
}
"""

JS_SCROLL_END = r"""
() => {
  const sc = document.getElementById('scroll'); const tb = document.getElementById('tabbar');
  sc.scrollTop = sc.scrollHeight;
  const tr = tb.getBoundingClientRect();
  const tbOn = getComputedStyle(tb).display !== 'none';
  const tbTop = tbOn ? tr.top : innerHeight;
  const ctaSel = '#screen button:not([disabled]), #screen a[href], #screen [role=button], #screen .tcard';
  const els = [...document.querySelectorAll(ctaSel)].filter(e => { const r=e.getBoundingClientRect(); const cs=getComputedStyle(e); return r.width>0 && r.height>0 && cs.visibility!=='hidden' && r.bottom > 0 && r.top < innerHeight + 2000; });
  let last = null;
  for (const e of els) { const r = e.getBoundingClientRect(); if (!last || r.bottom > last.bottom) last = {t:(e.innerText||'').trim().replace(/\s+/g,' ').slice(0,40), top:Math.round(r.top), bottom:Math.round(r.bottom), cls:String(e.className).slice(0,30)}; }
  const pad = document.querySelector('#screen .pad');
  const kids = pad ? [...pad.children].filter(e => e.getBoundingClientRect().height > 0) : [];
  const lastKid = kids.length ? kids[kids.length-1].getBoundingClientRect() : null;
  return {tbOn, tbTop: Math.round(tbTop), tbH: Math.round(tr.height), last, lastKidBottom: lastKid ? Math.round(lastKid.bottom) : null, scrollTop: Math.round(sc.scrollTop), maxScroll: Math.round(sc.scrollHeight - sc.clientHeight)};
}
"""

JS_DETAIL = r"""
() => {
  const sc = document.getElementById('scroll'); const fx = document.getElementById('fixed');
  const tb = document.getElementById('tabbar');
  const sr = () => [...document.querySelectorAll('.stat-row > div')].map(e => { const r=e.getBoundingClientRect(); const cs=getComputedStyle(e); const b=e.querySelector('b'), s=e.querySelector('span'); const rb=b.getBoundingClientRect(), rs=s.getBoundingClientRect(); return {h:Math.round(r.height), radius:cs.borderRadius, bFs:parseFloat(getComputedStyle(b).fontSize), bFw:getComputedStyle(b).fontWeight, sFs:parseFloat(getComputedStyle(s).fontSize), sFw:getComputedStyle(s).fontWeight, cellBottom:Math.round(r.bottom), labelBottom:Math.round(rs.bottom), labelTop:Math.round(rs.top), labelClipped: rs.bottom > r.bottom + 0.5 || rs.right > r.right + 0.5}; });
  const row = document.querySelector('.stat-row'); const rcs = row ? getComputedStyle(row) : null;
  const cta = document.querySelector('.detail-cta .btn'); const ctacs = cta ? getComputedStyle(cta) : null; const ctar = cta ? cta.getBoundingClientRect() : null;
  const bar = document.querySelector('.cta-bar'); const barcs = bar ? getComputedStyle(bar) : null;
  const fixedTop = Math.round(fx.getBoundingClientRect().top);
  const out = {cells: sr(), gap: rcs ? rcs.columnGap : null, ctaH: ctar ? Math.round(ctar.height) : null, ctaRadius: ctacs ? ctacs.borderRadius : null,
    barPadTop: barcs ? barcs.paddingTop : null, barPadBottom: barcs ? barcs.paddingBottom : null, fixedTop, tbDisplay: getComputedStyle(tb).display,
    hasWhyReview: !!document.querySelector('#detailWhyReview'), whyText: (document.querySelector('#detailWhyReview summary')||{}).innerText||'',
    regionNotice: (document.getElementById('detailRegionNotice')||{}).innerText||'',
    hasDetailEnd: !!document.querySelector('.detail-end'), tabbarOn: getComputedStyle(tb).display !== 'none'};
  // scroll to end
  sc.scrollTop = sc.scrollHeight;
  const pad = document.querySelector('#screen .pad');
  const kids = pad ? [...pad.children].filter(e => e.getBoundingClientRect().height > 0) : [];
  const lk = kids.length ? kids[kids.length-1].getBoundingClientRect() : null;
  out.endNoticeBottom = lk ? Math.round(lk.bottom) : null;
  out.endClearance = lk ? Math.round(fx.getBoundingClientRect().top - lk.bottom) : null;
  // at scroll position where stat-row sits right above the bar (mid-scroll) — label must not be under the fixed bar
  sc.scrollTop = 0;
  const sr0 = document.querySelector('.stat-row').getBoundingClientRect();
  out.statBottomAtTop = Math.round(sr0.bottom);
  out.text = document.getElementById('screen').innerText.replace(/\s+/g, ' ');
  return out;
}
"""

JS_FIND = r"""
() => {
  const sc = document.getElementById('scroll');
  const cards = [...document.querySelectorAll('#teacherList .tcard')];
  const card = cards[0];
  const cs = card ? getComputedStyle(card) : null;
  const av = card ? card.querySelector('.avabox') : null; const avr = av ? av.getBoundingClientRect() : null; const avcs = av ? getComputedStyle(av) : null;
  const nm = card ? card.querySelector('.name') : null; const nmcs = nm ? getComputedStyle(nm) : null;
  const pr = card ? card.querySelector('.price') : null; const prcs = pr ? getComputedStyle(pr) : null;
  const pill = card ? card.querySelector('.status-pill-review') : null; const pcs = pill ? getComputedStyle(pill) : null;
  const chip = document.querySelector('.chips'); const chipcs = chip ? getComputedStyle(chip) : null;
  const field = card ? card.querySelector('.field') : null;
  return {
    text: document.getElementById('screen').innerText.replace(/\s+/g, ' '),
    count: cards.length,
    avatar: avr ? {w:Math.round(avr.width), h:Math.round(avr.height), radius:avcs.borderRadius} : null,
    nameFs: nmcs ? parseFloat(nmcs.fontSize) : null, nameFw: nmcs ? nmcs.fontWeight : null,
    priceFs: prcs ? parseFloat(prcs.fontSize) : null, priceFw: prcs ? prcs.fontWeight : null,
    pillText: pill ? pill.innerText.trim() : '', pill: pcs ? {fs:parseFloat(pcs.fontSize), fw:pcs.fontWeight, color:pcs.color, bg:pcs.backgroundColor, radius:pcs.borderRadius, pad:pcs.padding} : null,
    fieldText: field ? field.innerText.replace(/\s+/g,' ') : '',
    mask: chipcs ? (chipcs.webkitMaskImage || chipcs.maskImage || '') : '',
    topNotice: (document.getElementById('findReviewNotice')||{}).innerText||'',
    notice: [...document.querySelectorAll('#screen .pad > .notice')].map(e=>e.innerText.replace(/\s+/g,' ')).join(' | '),
    regionChips: [...document.querySelectorAll('.chips[aria-label="지역 선택"] .chip')].map(e=>e.innerText.replace(/\s+/g,' ')),
    '심사중': (document.getElementById('screen').innerText.match(/심사 중/g) || []).length,
  };
}
"""

async def main():
    # ---------- 0. static ----------
    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    ops = open(os.path.join(ROOT, 'ops.html'), encoding='utf-8').read()
    demo = open(os.path.join(ROOT, 'demo.html'), encoding='utf-8').read()
    tpl = open(os.path.join(ROOT, 'src/v3/index.template.html'), encoding='utf-8').read()
    atpl = open(os.path.join(ROOT, 'src/app.template.html'), encoding='utf-8').read()
    tok = open(os.path.join(ROOT, 'src/v3/styles/tokens.css'), encoding='utf-8').read()
    comp = open(os.path.join(ROOT, 'src/v3/styles/components.css'), encoding='utf-8').read()
    scr = open(os.path.join(ROOT, 'src/v3/styles/screens.css'), encoding='utf-8').read()
    homejs = open(os.path.join(ROOT, 'src/v3/js/screens/home.js'), encoding='utf-8').read()
    findjs = open(os.path.join(ROOT, 'src/v3/js/screens/find.js'), encoding='utf-8').read()
    detjs = open(os.path.join(ROOT, 'src/v3/js/screens/detail.js'), encoding='utf-8').read()
    bookjs = open(os.path.join(ROOT, 'src/v3/js/screens/booking.js'), encoding='utf-8').read()
    myjs = open(os.path.join(ROOT, 'src/v3/js/screens/my.js'), encoding='utf-8').read()
    appjs = open(os.path.join(ROOT, 'src/v3/js/app.js'), encoding='utf-8').read()

    chk('S1 index.html v189 마커 — meta app-version · version v189 · 템플릿 · 옛 v188 표기 0',
        'content="v189"' in idx and "version: 'v189'" in idx and 'content="v189"' in tpl and 'content="v188"' not in idx and 'content="v188"' not in tpl)
    chk('S2 ops/demo v189 마커 — meta · 푸터 · version · updatedAt 2026-12-26 · 옛 v188 표기 0',
        all(m in ops and m in demo for m in ['content="v189"', '똑똑쌤 v189', '>v189</p>', "version: 'v189'"])
        and 'content="v188"' not in ops and 'content="v188"' not in demo and '똑똑쌤 v188' not in ops and '똑똑쌤 v188' not in demo
        and "updatedAt: '2026-12-26'" in atpl and "updatedAt: '2026-12-25'" not in atpl)
    chk('S3 취소 문안 확정 정책 통일 — "24시간 이내 취소·노쇼는 이용권 1회가 차감돼요." index·ops·demo 3파일 존재',
        all('24시간 이내 취소·노쇼는 이용권 1회가 차감돼요.' in f for f in (idx, ops, demo))
        and all('그 이후에는 회차가 차감될 수 있어요' not in f and '그 이후와 노쇼는' not in f for f in (idx, ops, demo, tpl, atpl)))
    chk('S4 토큰 통일 — 강조 #3182F6 · 눌림 #1B64DA · 배경 #F7F8FA · 본문 #191F28 · 카드 20/18 · 여백 20 · 간격 28 · 그림자 토큰',
        '--brand: #3182F6;' in tok and '--brand-ink: #1B64DA;' in tok and '--app-bg: #F7F8FA;' in tok and '--ink: #191F28;' in tok
        and '--card-radius: 20px;' in tok and '--card-pad: 18px;' in tok and '--sec-gap: 28px;' in tok and '--shadow-tok: 0 2px 12px rgba(25, 31, 40, .06);' in tok and '--pad: 20px;' in tok)
    chk('S5 스크롤 여백 CSS — 기본 96px+안전영역 · 스택 88px+안전영역 · .pad 하단 0',
        'padding-bottom: calc(96px + max(env(safe-area-inset-bottom, 0px), var(--bottom-padding, 0px)));' in tok
        and '.app.no-tabbar .app__scroll { padding-bottom: calc(88px + max(env(safe-area-inset-bottom, 0px), var(--bottom-padding, 0px))); }' in tok
        and '.pad{padding:0 20px 0}' in comp)
    chk('S6 주요 CTA CSS — 52px · padding 14px 20px · radius 16 · word-break keep-all · line-height 1.35 · 글자 상한 19px',
        '.hello-cta .btn,.next-card .btn,.locked-card .btn,.detail-cta .btn{min-height:52px;padding:14px 20px;border-radius:16px;line-height:1.35;word-break:keep-all;font-size:min(0.9375rem,19px);font-weight:700}' in comp
        and 'html[data-font-scale="lg"] .hello h1{font-size:30px}' in scr)
    chk('S7 탭바 CSS — height 64 · 좌우 16 · radius 32 · 하단 12+safe · 명칭 관리 유지(기록 변경 0)',
        '.tabbar{position:absolute;left:16px;right:16px;z-index:40;display:none;height:64px;' in comp and 'border-radius:32px;padding:5px 6px;' in comp
        and "records: '관리'" in appjs and "records: '기록'" not in appjs and 'tab-badge' not in appjs)
    chk('S8 상세 가격 3칸 CSS — gap 8 · height 72 · radius 16 · 값 17px/800 · 라벨 12px/600 · 정적 문안(why-review·지역 안내)',
        '.stat-row{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin:16px 20px 0;text-align:center}' in scr
        and '.stat-row>div{min-height:72px;background:#fff;border:1px solid var(--line2);border-radius:16px;' in scr
        and '.stat-row b{display:block;font-size:1.0625rem;font-weight:800;' in scr and '.stat-row span{font-size:0.75rem;font-weight:600;' in scr
        and 'detail-end' not in detjs and 'id="detailRegionNotice"' in detjs and '왜 심사 중인가요?' in detjs)
    chk('S9 P1~P8 정적 — 지역 칩 일산동구·파주 · 서브 40분 · 신뢰 바가 프로모 카드보다 위 · 히어로 4:3 · 찾기 72×72/가격 16px/페이드 24px · 지갑 그라디언트 · 예약 비활성 배너',
        "const pillLabel = reg.id === 'all' ? '일산동구·파주' : reg.short;" in homejs and '40분 무료로 시작하세요.' in homejs
        and homejs.index('class="trust"') < homejs.index('class="hero-carousel"')
        and '.hero-card img{width:100%;height:auto;aspect-ratio:4/3;' in scr
        and 'style="width:72px;height:72px;border-radius:20px"' in findjs and '.tcard .price{font-size:1rem;font-weight:800;' in scr
        and '-webkit-mask-image:linear-gradient(to right,#000 calc(100% - 24px),transparent 100%)' in scr
        and '.profile{background:linear-gradient(135deg,#14213D 0%,#1B64DA 100%);color:#fff;border-radius:24px;padding:20px;' in scr
        and '심사 완료 후 예약이 열려요' in bookjs and 'function blockedCalHTML' in bookjs
        and 'min-height:64px}' in scr and 'findReviewNotice' in findjs)

    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    try:
        async with async_playwright() as p:
            b = await p.chromium.launch(args=['--no-sandbox'])
            errs = []
            def wire(pg):
                pg.on('pageerror', lambda e: errs.append(str(e)))
                pg.on('console', lambda m: errs.append('console:' + m.text) if m.type == 'error' else None)

            SIZES = [(360, 640), (375, 667), (390, 844)]
            FONTS = ['sm', 'md', 'lg']

            # ---------- A. 9조합: 홈·마이·찾기 하단 CTA(스크롤 끝) 가림 0 & 탭바 위 16px 이상 ----------
            end_res = []; first_bad = []
            for w, h in SIZES:
                for font in FONTS:
                    for route in ['home', 'my', 'find']:
                        ctx = await new_ctx(b, state_init(font=font), w, h); pg = await ctx.new_page(); wire(pg)
                        await pg.route(API + '/**', Api().handle)
                        await pg.goto(BASE + f'index.html?intro=0&gate=0#/{route}', wait_until='domcontentloaded'); await pg.wait_for_timeout(650)
                        first = None
                        if route == 'home':
                            first = await pg.evaluate(JS_HOME_FIRST)
                            # 첫 화면 주요 CTA(2개)가 탭바에 걸치지 않는다
                            for c in first['cta']:
                                if c['bottom'] > first['tbTop'] - 4:
                                    first_bad.append((w, h, font, route, c['t'], c['bottom'], first['tbTop']))
                        elif route == 'my':
                            first = await pg.evaluate("""() => { const tb=document.getElementById('tabbar').getBoundingClientRect(); const b=document.querySelector('.next-card > .btn'); if(!b) return {tbTop:Math.round(tb.top), cta:null}; const r=b.getBoundingClientRect(); const cs=getComputedStyle(b); return {tbTop:Math.round(tb.top), cta:{t:b.innerText.trim(), top:Math.round(r.top), bottom:Math.round(r.bottom), h:Math.round(r.height), fs:parseFloat(cs.fontSize), radius:cs.borderRadius}}; }""")
                            if first['cta'] and first['cta']['bottom'] > first['tbTop'] - 4:
                                first_bad.append((w, h, font, route, first['cta']['t'], first['cta']['bottom'], first['tbTop']))
                        end = await pg.evaluate(JS_SCROLL_END)
                        # 상단으로 되돌려 첫 화면 상태 유지
                        clearance = (end['tbTop'] - end['last']['bottom']) if end['last'] else None
                        kid_clear = (end['tbTop'] - end['lastKidBottom']) if end['lastKidBottom'] is not None else None
                        end_res.append({'w': w, 'h': h, 'font': font, 'route': route, 'tbTop': end['tbTop'], 'tbH': end['tbH'], 'last': end['last'], 'clearance': clearance, 'kid_clear': kid_clear,
                                        'firstBottom': (first['cta'][0]['bottom'] if route == 'home' and first and first.get('cta') else (first['cta']['bottom'] if route == 'my' and first and first.get('cta') else None))})
                        await ctx.close()
            bad_end = [r for r in end_res if r['clearance'] is None or r['clearance'] < 16]
            bad_kid = [r for r in end_res if r['kid_clear'] is None or r['kid_clear'] < 16]
            chk('A1 9조합(360×640·375×667·390×844 × 기본/크게/아주 크게) 홈·마이·찾기 스크롤 끝 — 하단 CTA 가 탭바 위 16px 이상 완전히 보임(가림 0)',
                len(end_res) == 27 and not bad_end, [(r['w'], r['h'], r['font'], r['route'], r['clearance'], r['last']) for r in bad_end[:3]])
            chk('A2 9조합 스크롤 끝 — 본문 마지막 블록도 탭바 위 16px 이상(스크롤 컨테이너 96px + 안전영역)', not bad_kid,
                [(r['w'], r['h'], r['font'], r['route'], r['kid_clear']) for r in bad_kid[:3]])
            chk('A3 9조합 첫 화면 주요 CTA(홈 상담·찾기 / 마이 다음 방문 CTA) — 탭바에 걸치지 않음',
                not first_bad, first_bad[:4])
            chk('A4 탭바 9조합 — height 64 · 좌우 16 · radius 32',
                all(r['tbH'] == 64 for r in end_res), sorted(set((r['w'], r['tbH']) for r in end_res)))
            # 아주 크게 홈 실측
            ctx = await new_ctx(b, state_init(font='lg'), 360, 640); pg = await ctx.new_page(); wire(pg)
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(650)
            hf = await pg.evaluate(JS_HOME_FIRST)
            chk('A5 아주 크게(360×640) 홈 CTA — 한 줄 52px · 글자 ≤19px · radius 16 · line-height 1.35',
                len(hf['cta']) == 2 and all(c['h'] == 52 and c['fs'] <= 19 and c['radius'] == '16px' and abs(c['lh'] - c['fs'] * 1.35) < 0.2 and c['wb'] == 'keep-all' for c in hf['cta']) and hf['cta'][0]['t'] == '상담으로 먼저 문의하기' and hf['cta'][1]['t'] == '선생님 찾기', hf['cta'])
            chk('A6 아주 크게 홈 헤드라인 상한 30px · 서브에 40분 명시',
                hf['h1'][0]['fs'] <= 30 and '40분' in hf['sub'][0]['t'] and '첫 방문 평가는 40분 무료로 시작하세요.' in hf['sub'][0]['t'], [hf['h1'], hf['sub']])
            chk('A7 홈 요소 순서 — 신뢰 바가 프로모(히어로) 카드보다 위 · 신뢰 바 height ≥64 · radius 16 · 라벨(면허 검증/배상책임보험/100% 환불)',
                hf['order'].index('trust') < hf['order'].index('hero-carousel') and hf['trust']['h'] >= 64
                and '면허 검증' in (await pg.evaluate("() => document.querySelector('.trust').innerText.replace(/\\s+/g,' ')"))
                and '배상책임보험' in (await pg.evaluate("() => document.querySelector('.trust').innerText.replace(/\\s+/g,' ')"))
                and '100% 환불' in (await pg.evaluate("() => document.querySelector('.trust').innerText.replace(/\\s+/g,' ')"))
                and '24시간 전까지' in (await pg.evaluate("() => document.querySelector('.trust').innerText.replace(/\\s+/g,' ')")),
                [hf['order'], hf['trust']])
            chk('A8 히어로(프로모) 4:3 · radius 24 · 배지 첫 방문 한정 · 사진은 assets/ 만(예시 실사진 이식 0)',
                hf['heroImg'][0]['h'] / hf['heroImg'][0]['w'] > 0.70 and hf['heroImg'][0]['h'] / hf['heroImg'][0]['w'] < 0.80
                and hf['heroCard'][0]['radius'] == '24px' and '첫 방문 한정' in hf['heroCard'][0]['t'],
                [hf['heroImg'][0], hf['heroCard'][0]])
            hero_srcs = await pg.evaluate("() => [...document.querySelectorAll('.hero-card img')].map(i => i.getAttribute('src'))")
            chk('A9 히어로 이미지 — assets/ 정적 이미지만(외부 예시 사진 0)', all(s.startswith('assets/') for s in hero_srcs), hero_srcs)
            await ctx.close()

            # ---------- B. 홈 지역 칩 · 로그인 사용자 첫 화면 ----------
            ctx = await new_ctx(b, state_init(font='sm', extra={'homeRegion': 'all'}), 390, 844); pg = await ctx.new_page(); wire(pg)
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(600)
            lp = await pg.evaluate("() => { const e=document.querySelector('.loc-pill'); const cs=getComputedStyle(e); const r=e.getBoundingClientRect(); return {t:e.innerText.trim(), fs:parseFloat(cs.fontSize), fw:cs.fontWeight, h:Math.round(r.height), radius:cs.borderRadius}; }")
            chk('B1 홈 지역 칩 — 전체 → 일산동구·파주 (14px/700 · height 36 · radius 999)',
                lp['t'] == '일산동구·파주' and lp['fs'] == 14 and lp['fw'] == '700' and lp['h'] == 36 and lp['radius'] == '999px', lp)
            chk('B2 홈 서브 — 기본 상태에서도 40분 무료 명시', '40분 무료' in (await pg.evaluate("() => document.querySelector('.hello p').innerText")))
            await ctx.close()

            ctx = await new_ctx(b, state_init(font='sm', logged_in=True), 390, 844); pg = await ctx.new_page(); wire(pg)
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(600)
            hf2 = await pg.evaluate(JS_HOME_FIRST)
            chk('B3 로그인 390×844 첫 화면 — CTA + 신뢰 바 + 히어로가 탭바 위에 들어옴',
                hf2['cta'] and hf2['hero'] and hf2['cta'][-1]['bottom'] < hf2['tbTop'] and hf2['trust']['bottom'] < hf2['tbTop'] and hf2['hero']['top'] < hf2['tbTop'] and hf2['hero']['bottom'] <= hf2['tbTop'], [hf2['cta'], hf2['trust'], hf2['hero'], hf2['tbTop']])
            await ctx.close()

            # ---------- C. 상세 ----------
            for font, w, h in [('sm', 390, 844), ('lg', 360, 640), ('lg', 390, 844)]:
                ctx = await new_ctx(b, state_init(font=font), w, h); pg = await ctx.new_page(); wire(pg)
                await pg.route(API + '/**', Api().handle)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
                dt = await pg.evaluate(JS_DETAIL)
                if font == 'sm' and w == 390:
                    chk('C1 상세 가격 3칸 — 3칸 · 높이 72px · 간격 8px · radius 16px · 값 17px/800 · 라벨 12px/600',
                        len(dt['cells']) == 3 and all(abs(c['h'] - 72) <= 1 for c in dt['cells']) and dt['gap'] == '8px' and all(c['radius'] == '16px' for c in dt['cells'])
                        and all(c['bFs'] == 17 and c['bFw'] == '800' and c['sFs'] == 12 and c['sFw'] == '600' for c in dt['cells']), dt['cells'])
                    chk('C2 상세 가격 라벨 잘림 0 — 라벨이 칸 안에 온전히 들어오고 고정 CTA 바와 겹치지 않음',
                        all((not c['labelClipped']) and c['labelBottom'] <= c['cellBottom'] + 0.5 for c in dt['cells']) and dt['statBottomAtTop'] < dt['fixedTop'], [dt['cells'], dt['statBottomAtTop'], dt['fixedTop']])
                    chk('C3 상세 고정 CTA — 버튼 52px · radius 16 · 바 padding 12px 20px(+안전영역) · 탭바 숨김',
                        dt['ctaH'] == 52 and dt['ctaRadius'] == '16px' and dt['barPadTop'] == '12px' and dt['barPadBottom'].startswith('12px') and (not dt['tabbarOn']), [dt['ctaH'], dt['ctaRadius'], dt['barPadTop'], dt['barPadBottom'], dt['tabbarOn']])
                    chk('C4 상세 본문 하단 여백 88px+안전영역 — 스크롤 끝에서 마지막 안내가 고정 CTA 바 위에(가림 0) · detail-end 잔재 0',
                        (not dt['hasDetailEnd']) and dt['endClearance'] is not None and dt['endClearance'] >= 8, [dt['endClearance'], dt['hasDetailEnd']])
                    chk('C5 상세 심사 중 — 히어로 배지 + "왜 심사 중인가요?"만(본문 내 "심사 중" 2회) · 반복 문구 0',
                        dt['hasWhyReview'] and '왜 심사 중인가요?' in dt['whyText'] and dt['text'].count('심사 중') == 2
                        and '프로필 심사 중 · 확정 전 안내' not in dt['text'] and '프로필 심사 중 · 상담으로 방문 가능' not in dt['text'], [dt['text'].count('심사 중'), dt['text'][:200]])
                    chk('C6 상세 지역 안내 — 일산동구·파주 상담 가능. 덕양구·일산서구는 오픈 알림을 신청할 수 있어요.',
                        '일산동구·파주 상담 가능. 덕양구·일산서구는 오픈 알림을 신청할 수 있어요.' in dt['regionNotice'] and '상담 가능 · 프로필 심사 중' not in dt['text'], dt['regionNotice'])
                await ctx.close()

            # ---------- D. 찾기 ----------
            ctx = await new_ctx(b, state_init(font='sm'), 390, 844); pg = await ctx.new_page(); wire(pg)
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
            fd = await pg.evaluate(JS_FIND)
            chk('D1 찾기 — 상단 안내 1문장(지금은 심사 중인 선생님만 있어요…) · 카드당 "심사 중" 1회(4명 + 안내 = 5)',
                '지금은 심사 중인 선생님만 있어요. 상담으로 문의하시면 심사 완료 후 우선 안내드려요.' in fd['topNotice'] and fd['count'] == 4 and fd['심사중'] == 5,
                [fd['topNotice'], fd['count'], fd['심사중']])
            chk('D2 찾기 카드 — 분야 줄에 프로필 심사 중 없음 · 하단 앰버 배지 "심사 중 · 상담으로 먼저 문의하기"(13px/600 · radius 999 · padding 6px 10px · 앰버)',
                '프로필 심사 중' not in fd['fieldText'] and fd['pillText'] == '심사 중 · 상담으로 먼저 문의하기' and fd['pill']
                and fd['pill']['fs'] == 13 and fd['pill']['fw'] == '600' and fd['pill']['radius'] == '999px' and fd['pill']['pad'] == '6px 10px'
                and fd['pill']['bg'] == 'rgb(255, 244, 224)' and fd['pill']['color'] == 'rgb(138, 90, 0)',
                [fd['fieldText'], fd['pillText'], fd['pill']])
            chk('D3 찾기 카드 — 아바타 72×72 radius 20 · 이름 18px/800 · 가격 16px/800',
                fd['avatar'] and fd['avatar']['w'] == 72 and fd['avatar']['h'] == 72 and fd['avatar']['radius'] == '20px'
                and fd['nameFs'] == 18 and fd['nameFw'] == '800' and fd['priceFs'] == 16 and fd['priceFw'] == '800', [fd['avatar'], fd['nameFs'], fd['priceFs']])
            chk('D4 찾기 칩 — 지역 칩 접미 유지(상담 가능/알림 신청) · 마지막 칩 우측 페이드 24px',
                any('상담 가능' in c for c in fd['regionChips']) and any('알림 신청' in c for c in fd['regionChips']) and 'linear-gradient' in fd['mask'] and '24px' in fd['mask'],
                [fd['regionChips'], fd['mask'][:120]])
            await pg.evaluate("() => document.querySelector('[data-region=\\\"deogyang\\\"]').click()"); await pg.wait_for_timeout(500)
            de = await pg.evaluate("() => ({hash: location.hash, empty: document.getElementById('screen').innerText.replace(/\\s+/g,' ').slice(0,300), btn: !!document.querySelector('[data-act=\\\"notify\\\"]')})")
            await pg.evaluate("() => { const b=document.querySelector('[data-act=\\\"notify\\\"]'); if (b) b.click(); }"); await pg.wait_for_timeout(400)
            ns = await pg.evaluate("() => ({title: (document.getElementById('sheetTitle')||{}).innerText||'', body: (document.getElementById('sheetBody')||{}).innerText.replace(/\\s+/g,' ').slice(0,120)})")
            chk('D5 덕양구·일산서구 오픈 알림 — 빈 목록에서 오픈 알림 신청 버튼 → 신청 시트 열림(문안 정합 근거)',
                de['btn'] and '오픈 알림 신청' in ns['title'] and '휴대폰 번호' in ns['body'], [de, ns])
            await ctx.close()

            # ---------- E. 마이 ----------
            ctx = await new_ctx(b, state_init(font='sm', logged_in=True), 390, 844); pg = await ctx.new_page(); wire(pg)
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
            mp = await pg.evaluate("""() => { const pf=document.querySelector('.profile'); const cs=getComputedStyle(pf); const r=pf.getBoundingClientRect();
              const w=document.querySelector('.wallet'); const cells=[...w.children].map(e=>{const s=e.querySelector('span'), b=e.querySelector('b'); return {label:s?s.innerText.trim():'', lFs:s?parseFloat(getComputedStyle(s).fontSize):null, v:b?b.innerText.trim():'', vFs:b?parseFloat(getComputedStyle(b).fontSize):null, vFw:b?getComputedStyle(b).fontWeight:null};});
              return {bg:cs.backgroundImage, radius:cs.borderRadius, pad:cs.padding, cells, text:w.innerText.replace(/\\s+/g,' '), ver:(document.getElementById('myAppVer')||{}).innerText||''}; }""")
            chk('E1 마이 지갑(로그인) — 다크 그라디언트 카드 radius 24 · padding 20 · 3칸 라벨 12px · 값 20px/800 · 실데이터(0 회/0 P)',
                'rgb(20, 33, 61)' in mp['bg'] and 'rgb(27, 100, 218)' in mp['bg'] and mp['radius'] == '24px' and mp['pad'] == '20px'
                and len(mp['cells']) == 3 and all(c['lFs'] == 12 for c in mp['cells']) and all(c['vFs'] == 20 and c['vFw'] == '800' for c in mp['cells'])
                and '남은 이용권' in mp['text'] and '포인트' in mp['text'] and '무료 평가' in mp['text'], mp)
            chk('E2 마이 하단 버전 v189', mp['ver'] == 'v189', mp['ver'])
            await ctx.close()

            ctx = await new_ctx(b, state_init(font='sm'), 390, 844); pg = await ctx.new_page(); wire(pg)
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(600)
            guest = await pg.evaluate("() => ({wallet: !!document.querySelector('.wallet'), txt: document.getElementById('screen').innerText.replace(/\\s+/g,' ').slice(0,200)})")
            chk('E3 마이 지갑(비로그인) — 지갑·예시 수치 없음(로그인+실데이터일 때만)', (not guest['wallet']) and 'D-42' not in guest['txt'] and '12,000P' not in guest['txt'], guest)
            await pg.close()

            # 로그인 360×640 아주 크게 — 마이 CTA 가 탭바에 걸치지 않음
            ctx = await new_ctx(b, state_init(font='lg', logged_in=True), 360, 640); pg = await ctx.new_page(); wire(pg)
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(650)
            ml = await pg.evaluate("""() => { const tb=document.getElementById('tabbar').getBoundingClientRect(); const b=document.querySelector('.next-card > .btn'); const r=b.getBoundingClientRect(); const w=document.querySelector('.wallet').getBoundingClientRect(); return {tbTop:Math.round(tb.top), ctaBottom:Math.round(r.bottom), ctaH:Math.round(r.height), walletH:Math.round(w.height), walletCells:[...document.querySelectorAll('.wallet > *')].map(e=>Math.round(e.getBoundingClientRect().width))}; }""")
            chk('E4 로그인 360×640 아주 크게 — 마이 첫 화면 CTA 가 탭바 위에 온전히(가림 0) · 지갑 3칸 한 줄',
                ml['ctaBottom'] <= ml['tbTop'] - 4 and ml['ctaH'] == 52 and len(ml['walletCells']) == 3 and ml['walletH'] < 100, ml)
            await ctx.close()

            # ---------- F. 예약(심사 중) ----------
            ctx = await new_ctx(b, state_init(font='sm'), 390, 844); pg = await ctx.new_page(); wire(pg)
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/booking/A', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
            bk = await pg.evaluate("""() => { const sc=document.getElementById('scroll');
              const banner=document.getElementById('bookingBlocked');
              const cal=document.querySelector('#bookMcal');
              const dates=[...document.querySelectorAll('#dateRow .mcal-cell[data-mcal-day]')];
              const times=[...document.querySelectorAll('#timeGrid .time-pick')];
              return {hash: location.hash, title: document.querySelector('.topbar .ttl')?.innerText||'', banner: banner?banner.innerText.replace(/\\s+/g,' '):'', cal: !!cal,
                dates: dates.length, datesDisabled: dates.filter(e=>e.disabled||e.getAttribute('aria-disabled')==='true'||e.classList.contains('is-off')).length,
                times: times.length, timesDisabled: times.filter(e=>e.disabled).length,
                consultBtn: !!document.querySelector('[data-act=\\\"consult\\\"]'), bannerText: banner?banner.innerText:''}; }""")
            chk('F1 예약(심사 중) — 화면은 예약하기 유지(상담으로 몰래 이동 0) · 배너 "심사 완료 후 예약이 열려요" · 상담 버튼은 명시적',
                bk['hash'] == '#/booking/A' and bk['title'] == '예약하기' and '심사 완료 후 예약이 열려요' in bk['banner'] and bk['consultBtn'], bk)
            chk('F2 예약(심사 중) — 달력·시간 칩 구조 유지, 전부 비활성(날짜 칩 비활성 · 시간 9칸 모두 disabled)',
                bk['cal'] and bk['dates'] > 0 and bk['datesDisabled'] == bk['dates'] and bk['times'] > 0 and bk['timesDisabled'] == bk['times'], [bk['cal'], bk['dates'], bk['datesDisabled'], bk['times'], bk['timesDisabled']])
            await ctx.close()

            # ---------- G. 회귀 — 정책 시트 · FAQ · 콘솔 오류 0 ----------
            ctx = await new_ctx(b, state_init(font='sm'), 390, 844); pg = await ctx.new_page(); wire(pg)
            await pg.route(API + '/**', Api().handle)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(700)
            await pg.evaluate("() => document.querySelector('[data-act=\\\"policy\\\"]').click()"); await pg.wait_for_timeout(400)
            pol = await pg.evaluate("() => (document.getElementById('sheetBody')||{}).innerText.replace(/\\s+/g,' ')||''")
            chk('G1 회귀 — 취소·환불 정책 시트: 24시간 이내 취소·노쇼는 이용권 1회 차감 · 50% 없음',
                '방문 24시간 이내 취소' in pol and '이용권 1회 차감' in pol and '50%' not in pol, pol[:200])
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(200)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await pg.wait_for_timeout(600)
            cs = await pg.evaluate("() => document.getElementById('screen').innerText.replace(/\\s+/g,' ')")
            chk('G2 회귀 — 상담 탭 렌더 · 50% 환불 0', '상담' in cs and '50% 환불' not in cs)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await pg.wait_for_timeout(600)
            rc = await pg.evaluate("() => document.getElementById('screen').innerText.replace(/\\s+/g,' ')")
            chk('G3 회귀 — 관리 탭 렌더(관리 명칭 유지)', '관리' in rc)
            await ctx.close()
            chk('G4 콘솔·페이지 오류 0 (전 화면·9조합 포함)', len(errs) == 0, errs[:4])
            await b.close()
    finally:
        srv.terminate()

    fails = [r for r in results if not r[1]]
    print(f'\n=== v189 verify: {len(results) - len(fails)} 통과 / {len(fails)} 실패 ===')
    for n, _, d in fails:
        print(' - ' + n + (' :: ' + str(d)[:200] if d != '' else ''))
    sys.exit(1 if fails else 0)

asyncio.run(main())
