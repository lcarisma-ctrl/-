#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""똑똑쌤 v238 검증 — 문토(Munto) 벤치마크 P0 5건 + 풀프레임 + 운영 콘솔 탭 배지 (Playwright Chromium).

검증 축:
  A  산출물 HTTP 200 · meta v241 (index·ops·demo) · 옛 v237 meta 0
  B  홈 390 — 중립 캔버스(--bg #F2F2F2) · 분야 섹션 헤더 3단(.sec-head 18 Bold + 13 부제 + 더보기 44px) · 더보기 → 찾기
  C  찾기 빈 상태(.empty-state) — 44pt tint 원형 아이콘 → 제목 17 Bold → 안내 14 --cap → 단일 CTA 48px + 보조 텍스트 링크 · 풀프레임 · AA · 캡처 v241-empty-state-390.png
  D  관리 > 일정/기록 상태 필터 칩 + 개수 (다크 필 #191F28 + 흰 글자 · 44px · tabular-nums) · 필터 동작 · 풀프레임 헤어라인 리스트 · 빈 상태 · 캡처 v241-records-chips-390.png
  E  마이 > 예약 내역 — 마이 행 → 관리>일정 칩 · 예약 내역 시트 칩/필터 · 캡처 v241-my-bookings-chips-390.png
  F  #/settings 설정 전용 화면 — 4그룹 · 현재 버전 v245 · 뒤로가기 · 4밴드 풀프레임(반경 0 · 헤어라인) · 기존 시트 진입 · 게스트 · 캡처 v241-settings-390.png
  G  ops demo 390 하단 탭 배지 — 캡슐 안쪽 16px 숫자 배지 · 아이콘/글자 겹침 0 · 넘침 0
  H  390/768/1280 가로 넘침 0 · 콘솔 오류 0

실서버 호출 0 — 모든 https://49-247-132-133.sslip.io 요청은 page.route 로만 모의 응답한다.
실행: python3 tests/v3_verify_v238_p0.py
"""
import asyncio
import json
import os
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8935
BASE = f'http://127.0.0.1:{PORT}/'
SHOT_DIR = os.environ.get('V238_P0_SHOT_DIR') or '/workspace/downloads/v249-verify'
try:
    os.makedirs(SHOT_DIR, exist_ok=True)
except Exception:
    SHOT_DIR = os.path.join(ROOT, 'artifacts', 'v249-verify')
    os.makedirs(SHOT_DIR, exist_ok=True)

syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.async_api import async_playwright

WD_FALSE = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true });"
AUTH_SEED = "localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'test-token-238', phone:'01012345678', trust_until:9999999999}));"

results = []


def chk(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    print(('PASS ' if cond else 'FAIL ') + name + (' — ' + str(detail)[:1600] if detail and not cond else ''), flush=True)


def make_bookings():
    return [
        {"id": "BK261230-1", "partnerId": "A", "planId": "once", "dateIso": "2026-12-31", "time": "23:30", "addr": "파주시 와동동", "status": "confirmed",
         "createdAt": "2026-12-29T10:00:00+09:00", "updatedAt": "2026-12-29T11:00:00+09:00", "amount": 90000, "paymentStatus": "paid"},
        {"id": "BK261230-2", "partnerId": "A", "planId": "eval", "dateIso": "2027-01-03", "time": "11:00", "addr": "파주시 와동동", "status": "requested",
         "createdAt": "2026-12-30T09:00:00+09:00", "updatedAt": "2026-12-30T09:00:00+09:00", "amount": 0, "paymentStatus": "free"},
        {"id": "BK261229-3", "partnerId": "A", "planId": "once", "dateIso": "2026-12-28", "time": "10:00", "addr": "파주시 와동동", "status": "completed",
         "createdAt": "2026-12-20T09:00:00+09:00", "updatedAt": "2026-12-28T11:00:00+09:00", "amount": 90000, "paymentStatus": "paid"},
        {"id": "BK261228-4", "partnerId": "A", "planId": "once", "dateIso": "2026-12-26", "time": "10:00", "addr": "파주시 와동동", "status": "canceled",
         "createdAt": "2026-12-20T09:00:00+09:00", "updatedAt": "2026-12-25T11:00:00+09:00", "amount": 0, "paymentStatus": "free"},
        {"id": "BK261227-5", "partnerId": "A", "planId": "once", "dateIso": "2026-12-24", "time": "10:00", "addr": "파주시 와동동", "status": "noshow",
         "createdAt": "2026-12-20T09:00:00+09:00", "updatedAt": "2026-12-24T11:00:00+09:00", "amount": 0, "paymentStatus": "free"},
    ]


def make_records():
    return [
        {"kind": "journal", "visitDate": "2026-12-28", "at": "2026-12-28T11:00:00+09:00", "teacherName": "김하늘", "painNrs": 3, "condition": 4,
         "activities": ["보행 훈련"], "note": "계단 오르기 연습", "nextFocus": "무릎 굽힘"},
        {"kind": "assessment", "phase": "eval", "date": "2026-12-26", "at": "2026-12-26T11:00:00+09:00", "teacherName": "김하늘",
         "scores": {"pain": 4, "motion": 5, "balance": 6, "adl": 5}, "goals": ["계단 오르기"]},
        {"kind": "goal", "date": "2026-12-26", "at": "2026-12-26T11:30:00+09:00", "goals": [{"title": "계단 오르기", "score": 2}], "memo": "주 2회"},
    ]


class Mock:
    def __init__(self):
        self.records = make_records()

    async def route(self, r):
        u = r.request.url
        if '/api/records' in u:
            body = {'ok': True, 'records': self.records}
        elif '/api/reviews' in u:
            body = {'ok': True, 'items': [], 'summary': {'count': 0, 'avgStars': 0}}
        elif '/api/teachers/approved' in u or '/api/teachers' in u:
            body = {'ok': True, 'items': []}
        elif '/api/intake/mine' in u:
            body = {'ok': True, 'items': [], 'freeEvalUsed': False}
        elif '/api/admin/session' in u:
            body = {'ok': True, 'admin': True, 'phone': '01000000000'}
        else:
            body = {'ok': True, 'items': [], 'messages': [], 'records': [], 'summary': {'count': 0, 'avgStars': 0}}
        return await r.fulfill(status=200, content_type='application/json', body=json.dumps(body, ensure_ascii=False))


async def new_page(browser, w, h, mobile=True, login=False, state=None, demo=False):
    kw = dict(viewport={'width': w, 'height': h}, locale='ko-KR', timezone_id='Asia/Seoul', device_scale_factor=2)
    if mobile:
        kw.update(is_mobile=True, has_touch=True)
    ctx = await browser.new_context(**kw)
    await ctx.add_init_script(WD_FALSE)
    if login and not demo:
        await ctx.add_init_script(AUTH_SEED)
        if state is not None:
            await ctx.add_init_script("localStorage.setItem('ttokttok_v3_state_v1', JSON.stringify(%s));" % json.dumps(state, ensure_ascii=False))
    pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    mock = Mock()
    await pg.route('**/*sslip.io/**', mock.route)
    return ctx, pg, errs, mock


async def shot(pg, name):
    try:
        await pg.screenshot(path=os.path.join(SHOT_DIR, name))
    except Exception as e:
        print('shot fail', name, e)


OVERFLOW_JS = """() => {
  const se = document.scrollingElement || document.documentElement;
  const vw = window.innerWidth;
  const wide = [...document.querySelectorAll('#screen *')].filter(e => { if (e.closest('.chips244') || e.closest('.peek225-track') || e.closest('.peek225-sr') || e.closest('.cat225') || e.closest('.status-chips') || e.closest('.tabline225')) return false; const r = e.getBoundingClientRect(); return e.offsetParent !== null && r.width > 0 && r.right > vw + 1; }).slice(0, 3).map(e => e.tagName + '.' + String(e.className || '').slice(0, 30));
  return { docOver: Math.max(0, se.scrollWidth - vw), bodyOver: Math.max(0, document.body.scrollWidth - vw), scrollW: document.getElementById('scroll') ? Math.max(0, document.getElementById('scroll').scrollWidth - document.getElementById('scroll').clientWidth) : 0, wide, vw };
}"""

CONTRAST_FN = """
const parse = (s) => (s.match(/\\d+(\\.\\d+)?/g) || [0,0,0]).map(Number);
const lum = (rgb) => { const a = rgb.slice(0,3).map(v => { v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); }); return 0.2126*a[0]+0.7152*a[1]+0.0722*a[2]; };
const ratio = (fg, bg) => { const L1 = lum(parse(fg)), L2 = lum(parse(bg)); return Math.round(((Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05))*100)/100; };
const bgOf = (el) => { let e = el; while (e) { const c = getComputedStyle(e).backgroundColor; if (c && c !== 'rgba(0, 0, 0, 0)' && c !== 'transparent' && !/rgba\\(.*,\\s*0\\)$/.test(c)) return c; e = e.parentElement; } return 'rgb(255, 255, 255)'; };
"""


async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    all_errs = []
    try:
        # ── A. 산출물 ───────────────────────────────────────────────
        for f in ('index.html', 'ops.html', 'demo.html'):
            try:
                with urllib.request.urlopen(BASE + f, timeout=8) as r:
                    body = r.read().decode('utf-8', 'replace')
                    chk(f'A HTTP 200 · {f} · meta v249', r.status == 200 and '<meta name="app-version" content="v249">' in body and '<meta name="app-version" content="v237">' not in body, r.status)
            except Exception as e:
                chk(f'A HTTP 200 · {f}', False, str(e))

        async with async_playwright() as pw:
            br = await pw.chromium.launch()

            # ── B. 홈 390 — 캔버스 · 섹션 헤더 3단 ────────────────────
            ctx, pg, errs, mock = await new_page(br, 390, 844, mobile=True)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1300)
            h = await pg.evaluate("""() => {
              const q = (s) => document.querySelector(s); const cs = (e) => getComputedStyle(e);
              const head = q('.sheet244-head'); const h2 = head ? head.querySelector('h2') : null; const p = head ? head.querySelector('p') : null;
              const app = q('#appRoot'); const scr = document.getElementById('scroll');
              return { bg: cs(document.body).backgroundColor, appBg: app ? cs(app).backgroundColor : '', scrBg: scr ? cs(scr).backgroundColor : '',
                h3: h2 ? h2.innerText.trim() : '', h3Fs: h2 ? cs(h2).fontSize : '', h3Fw: h2 ? cs(h2).fontWeight : '', h3Color: h2 ? cs(h2).color : '',
                p: p ? p.innerText.trim() : '', pFs: p ? cs(p).fontSize : '', pColor: p ? cs(p).color : '',
                cap: cs(document.documentElement).getPropertyValue('--cap').trim() || '', cardBg: q('.card') ? cs(q('.card')).backgroundColor : '', cardBd: q('.card') ? cs(q('.card')).borderTopColor : '',
                chipDark: cs(document.documentElement).getPropertyValue('--chip-dark').trim(), lineSoft: cs(document.documentElement).getPropertyValue('--line-soft').trim(), bgVar: cs(document.documentElement).getPropertyValue('--bg').trim(),
                headH: head ? Math.round(head.getBoundingClientRect().height) : 0, btn: q('#homePick244') ? q('#homePick244').innerText.trim() : '', btnH: q('#homePick244') ? Math.round(q('#homePick244').getBoundingClientRect().height) : 0, btnBg: q('#homePick244') ? cs(q('#homePick244')).backgroundColor : '', chipN: document.querySelectorAll('#homeSheet244 .cond-chip244').length, btnN: document.querySelectorAll('#homeSheet244 .btn').length };
            }""")
            chk('B1 v241 풀프레임 캔버스 토큰 — --bg #F2F4F6(8px 섹션 디바이더) · --chip-dark #191F28 · --line-soft #ECEEF1 · 문서 배경 rgb(242,244,246)',
                h['bgVar'].lower() == '#f2f4f6' and h['chipDark'].lower() == '#191f28' and h['lineSoft'].lower() == '#eceef1' and h['bg'] == 'rgb(242, 244, 246)', h)
            chk('B2 홈 오버랩 시트(v249) — 질문 문구·분야 칩 0(시트 머리 없음 · 군더더기 0) · 버튼 "예약하기" 하나(54px · Toss 블루 rgb(27,100,218)) · 시트 안 .btn 1개',
                h['headH'] == 0 and h['h3'] == '' and h['p'] == '' and h['chipN'] == 0 and h['btnN'] == 1 and h['btn'] == '예약하기' and h['btnH'] == 54 and h['btnBg'] == 'rgb(27, 100, 218)', h)
            pk = await pg.evaluate("""() => { const q=(s)=>document.querySelector(s); const cs=(e)=>getComputedStyle(e); const i0=q('.hero244-img');
              return { bg: cs(q('.hero244')).backgroundColor, imgBg: cs(i0).backgroundColor, imgFilter: cs(i0).filter, loading: i0.getAttribute('loading'), decoding: i0.getAttribute('decoding'), fp: i0.getAttribute('fetchpriority'), src: (i0.currentSrc || i0.getAttribute('src') || ''), dataSrc: !!i0.getAttribute('data-src'), natural: [i0.naturalWidth, i0.naturalHeight], complete: i0.complete }; }""")
            chk('B5 홈 A안 히어로 사진 로딩(v245) — assets/hero-home-v244.jpg 로드(natural 780×1040 · complete) · loading=eager · decoding=sync · fetchpriority=high · data-src 0 · 히어로 배경 #182234(rgb(24,34,52))',
                pk['bg'] == 'rgb(24, 34, 52)' and pk['loading'] == 'eager' and pk['decoding'] == 'sync' and pk['fp'] == 'high' and 'hero-home-v244.jpg' in pk['src'] and (not pk['dataSrc']) and pk['complete'] and pk['natural'] == [780, 1040], pk)
            ov = await pg.evaluate(OVERFLOW_JS)
            chk('B3 홈 390 가로 넘침 0 · 콘솔 오류 0', ov['docOver'] == 0 and ov['bodyOver'] == 0 and ov['scrollW'] == 0 and not ov['wide'] and not errs, [ov, errs[:2]])
            await shot(pg, 'v241-home-390.png')
            await pg.click('#homePick244')
            await pg.wait_for_timeout(600)
            b4 = await pg.evaluate("() => ({ hash: location.hash, on: document.getElementById('sheetWrap').classList.contains('on'), fields: document.querySelectorAll('#findTabs225 .ffield247').length, all: document.querySelector('#findTabs225 [data-cond=\"전체\"]') ? document.querySelector('#findTabs225 [data-cond=\"전체\"]').getAttribute('aria-current') : '' })")
            chk('B4 홈 주 버튼 「예약하기」(v249 · 대표님 확정) → #/find(시트 없음) · 분야 카드 그리드 6장 · 전체 활성', (not b4['on']) and b4['hash'] == '#/find' and b4['fields'] == 6 and b4['all'] == 'true', b4)
            await pg.evaluate("() => { location.hash = '#/home'; }")
            await pg.wait_for_timeout(500)
            await pg.evaluate("() => { location.hash = '#/find'; }")
            await pg.wait_for_timeout(700)

            # ── C. 찾기 빈 상태 .empty-state ─────────────────────────
            await pg.fill('#findQ', '무릎')
            await pg.wait_for_timeout(600)
            es = await pg.evaluate("""() => {
              const q = (s) => document.querySelector(s); const cs = (e) => getComputedStyle(e);
              const e = q('#findS0SearchEmpty228'); if (!e) return { missing: true };
              const ic = e.querySelector('.es-ic'); const h3 = e.querySelector('h3'); const p = e.querySelector('p'); const cta = e.querySelector('.es-cta'); const links = [...e.querySelectorAll('.es-link')];
              const r = e.getBoundingClientRect();
              return { cls: e.className, ic: ic ? [Math.round(ic.getBoundingClientRect().width), Math.round(ic.getBoundingClientRect().height)] : null, icRad: ic ? cs(ic).borderRadius : '', icBg: ic ? cs(ic).backgroundColor : '', icFg: ic ? cs(ic).color : '',
                h3: h3 ? h3.innerText.trim() : '', h3Fs: h3 ? cs(h3).fontSize : '', h3Fw: h3 ? cs(h3).fontWeight : '', h3Color: h3 ? cs(h3).color : '',
                p: p ? p.innerText.trim() : '', pFs: p ? cs(p).fontSize : '', pColor: p ? cs(p).color : '',
                cta: cta ? cta.innerText.trim() : '', ctaH: cta ? Math.round(cta.getBoundingClientRect().height) : 0, ctaW: cta ? Math.round(cta.getBoundingClientRect().width) : 0, ctaBg: cta ? cs(cta).backgroundColor : '', ctaFg: cta ? cs(cta).color : '',
                links: links.map(b => ({ t: b.innerText.trim(), h: Math.round(b.getBoundingClientRect().height), c: cs(b).color })),
                box: [Math.round(r.left), Math.round(r.right), Math.round(r.width)], rad: cs(e).borderTopLeftRadius, bg: cs(e).backgroundColor, bt: cs(e).borderTopWidth + ' ' + cs(e).borderTopColor, bb: cs(e).borderBottomWidth + ' ' + cs(e).borderBottomColor,
                nCta: e.querySelectorAll('.es-cta').length, nCard: e.querySelectorAll('.card').length, txt: e.innerText.replace(/\\s+/g, ' ').trim() };
            }""")
            chk('C1 찾기 검색 0건 = .empty-state 규격 — 44pt tint 원형 아이콘(#EAF3FF·#1B64DA) → 제목 17px 700 → 안내 --cap → 단일 CTA 1개(높이 ≥48 · 풀폭) → 보조 텍스트 링크 2개(≥44px)',
                not es.get('missing') and 'empty-state' in es['cls'] and es['ic'] == [44, 44] and es['icRad'] == '50%' and es['icBg'] == 'rgb(234, 243, 255)' and es['icFg'] == 'rgb(27, 100, 218)' and
                15.5 <= float(es['h3Fs'].replace('px', '')) <= 17.0 and es['h3Fw'] == '700' and es['h3'] == "'무릎' 검색 결과가 없어요" and
                es['p'].startswith('지금은 합류 선생님 확인 중이라') and es['pColor'] in ('rgb(78, 89, 104)', 'rgb(91, 107, 128)') and es['nCta'] == 1 and es['cta'] == '합류 소식 받기' and es['ctaH'] >= 48 and es['ctaW'] >= 300 and
                [l['t'] for l in es['links']] == ['상담 신청하기', '검색어 지우기'] and all(l['h'] >= 44 for l in es['links']) and es['nCard'] == 0, es)
            chk('C2 빈 상태 풀프레임 — 좌우 0~390 · 반경 0 · 흰 배경 · 1px --line-soft 상하 경계', es['box'][0] == 0 and es['box'][1] == 390 and es['rad'] == '0px' and es['bg'] == 'rgb(255, 255, 255)' and es['bt'] == '1px rgb(236, 238, 241)' and es['bb'] == '1px rgb(236, 238, 241)', es)
            ct = await pg.evaluate("(sel) => { " + CONTRAST_FN + """
              const e = document.querySelector(sel); const h3 = e.querySelector('h3'), p = e.querySelector('p'), cta = e.querySelector('.es-cta'), lk = e.querySelector('.es-link');
              return { title: ratio(getComputedStyle(h3).color, bgOf(h3)), desc: ratio(getComputedStyle(p).color, bgOf(p)), cta: ratio(getComputedStyle(cta).color, bgOf(cta)), link: ratio(getComputedStyle(lk).color, bgOf(lk)) };
            }""", '#findS0SearchEmpty228')
            chk('C3 빈 상태 WCAG AA ≥4.5:1 — 제목 · 안내 · CTA · 보조 링크', all(v >= 4.5 for v in ct.values()), ct)
            await shot(pg, 'v241-empty-state-390.png')
            await pg.click('#findS0SearchEmpty228 [data-act="clearq"]')
            await pg.wait_for_timeout(400)
            # 분야 빈 상태(S0) — 1 CTA + 1 보조 링크
            await pg.click('#findConds225 [data-cond="소아 재활"]' if await pg.query_selector('#findConds225 [data-cond="소아 재활"]') else '#screen [data-cond="소아 재활"]')
            await pg.wait_for_timeout(500)
            ec = await pg.evaluate("() => { const e = document.getElementById('findEmptyCond225'); if (!e) return { missing: true }; return { cls: e.className, h3: e.querySelector('h3').innerText.trim(), cta: e.querySelectorAll('.es-cta').length, link: e.querySelectorAll('.es-link').length, ic: Math.round(e.querySelector('.es-ic').getBoundingClientRect().width) }; }")
            chk('C4 분야 빈 상태(S0) — .empty-state · 제목 "소아 재활 선생님은 아직 없어요" · 단일 CTA 1 + 보조 링크 1 · 44pt 아이콘', (not ec.get('missing')) and 'empty-state' in ec['cls'] and ec['h3'] == '소아 재활 선생님은 아직 없어요' and ec['cta'] == 1 and ec['link'] == 1 and ec['ic'] == 44, ec)
            ov = await pg.evaluate(OVERFLOW_JS)
            chk('C5 찾기 빈 상태 390 가로 넘침 0 · 콘솔 오류 0', ov['docOver'] == 0 and not ov['wide'] and not errs, [ov, errs[:2]])

            # C6/C7. 찾기 분야 칩 행 — 마스크(검은 띠) 제거 · 가시성 · 캡처
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded')
            await pg.wait_for_timeout(900)
            await pg.click('#findTabs225 [data-cond="전체"]')
            await pg.wait_for_timeout(500)
            tl = await pg.evaluate("() => { " + CONTRAST_FN + """
              const q=(s)=>document.querySelector(s); const cs=(e)=>getComputedStyle(e); const t=q('#findTabs225');
              const tab=cs(t); const btns=[...t.querySelectorAll('.ffield247')]; const on=q('#findTabs225 [data-cond="전체"]');
              const b0 = btns[0]; const lb0 = b0 ? b0.querySelector('.ff-tx247 b') : null; const sb0 = b0 ? b0.querySelector('.ff-tx247 small') : null;
              return { cls:t.className, mask: tab.maskImage || 'none', wmask: tab.webkitMaskImage || 'none',
                onT: on ? on.innerText.trim() : '', onColor: on ? cs(on).color : '', onBg: on ? cs(on).backgroundColor : '', onFw: on ? cs(on).fontWeight : '', onRatio: on ? ratio(cs(on).color, bgOf(on)) : 0,
                offT: b0 ? b0.innerText.replace(/\\s+/g,' ').trim() : '', offColor: lb0 ? cs(lb0).color : '', offRatio: lb0 ? ratio(cs(lb0).color, bgOf(lb0)) : 0,
                subRatio: sb0 ? ratio(cs(sb0).color, bgOf(sb0)) : 0, subFs: sb0 ? cs(sb0).fontSize : '',
                bg: tab.backgroundColor, h: b0 ? Math.round(b0.getBoundingClientRect().height) : 0, navH: Math.round(t.getBoundingClientRect().height), n: t.querySelectorAll('button').length,
                cols: q('#findFieldGrid247') ? cs(q('#findFieldGrid247')).gridTemplateColumns.split(' ').length : 0 }; }""")
            chk('C6 찾기 분야 탐색(v249) — mask-image none(검은 띠 0) · 전체 토글 선택(흰 글씨 on #1B64DA · AA ≥4.5) · 비선택 카드 라벨·서브(12px) AA ≥4.5 · 카드 높이 ≥44 · 3열 그리드 · 버튼 7개(전체+6분야)',
                tl['mask'] in ('none', '') and tl['wmask'] in ('none', '') and tl['onT'] == '전체' and tl['onColor'] == 'rgb(255, 255, 255)' and tl['onBg'] == 'rgb(27, 100, 218)' and tl['onFw'] in ('600', '700') and
                tl['offT'].startswith('뇌졸중·신경계') and tl['onRatio'] >= 4.5 and tl['offRatio'] >= 4.5 and tl['subRatio'] >= 4.5 and tl['subFs'] == '12px' and tl['h'] >= 44 and tl['cols'] == 3 and tl['n'] == 7, tl)
            await shot(pg, 'v241-find-chips-390.png')
            await pg.evaluate("() => { const s=document.getElementById('scroll'); s.scrollTop = 9999; }")
            await pg.wait_for_timeout(400)
            sc = await pg.evaluate("() => { const t=document.getElementById('findTabs225'); const r=t.getBoundingClientRect(); return { st: document.getElementById('scroll').scrollTop, mask: getComputedStyle(t).maskImage || 'none', wmask: getComputedStyle(t).webkitMaskImage || 'none', top: Math.round(r.top) }; }")
            ov = await pg.evaluate(OVERFLOW_JS)
            chk('C7 찾기 스크롤(최대까지) — 칩 행 마스크 none 유지(스크롤 오버레이 0) · 가로 넘침 0 · 콘솔 오류 0', sc['mask'] in ('none', '') and sc['wmask'] in ('none', '') and sc['st'] >= 0 and ov['docOver'] == 0 and not ov['wide'] and not errs, [sc, ov, errs[:2]])
            all_errs += errs
            await ctx.close()

            # ── D/E/F. 로그인 상태 — 관리 칩 · 기록 · 마이 · 설정 ──────
            state = {"v": 1, "bookings": make_bookings(), "passes": [], "points": 0, "recentSearch": [], "coupons": [], "cards": [], "favs": [],
                     "profile": {"name": "홍길동", "addr": "파주시 와동동"}}
            ctx, pg, errs, mock = await new_page(br, 390, 844, mobile=True, login=True, state=state)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1400)

            # D. 관리 > 일정 — 상태 필터 칩 + 개수
            sg = await pg.evaluate("""() => {
              const q = (s) => document.querySelector(s); const cs = (e) => getComputedStyle(e);
              const chips = [...document.querySelectorAll('#manageBkChips238 .status-chip')];
              const on = q('#manageBkChips238 .status-chip.is-on'); const off = q('#manageBkChips238 .status-chip:not(.is-on)'); const num = on ? on.querySelector('.status-chip-n') : null;
              const list = q('#manageUpList238'); const row = list ? list.querySelector('.ff-row') : null; const lr = list ? list.getBoundingClientRect() : null;
              return { n: chips.length, texts: chips.map(c => c.innerText.replace(/\\s+/g, ' ').trim()), hs: chips.map(c => Math.round(c.getBoundingClientRect().height)),
                onBg: on ? cs(on).backgroundColor : '', onFg: on ? cs(on).color : '', onFw: on ? cs(on).fontWeight : '', onSel: on ? on.getAttribute('aria-selected') : '', role: q('#manageBkChips238') ? q('#manageBkChips238').getAttribute('role') : '',
                offBg: off ? cs(off).backgroundColor : '', offFg: off ? cs(off).color : '', numFv: num ? cs(num).fontVariantNumeric : '', numColor: num ? cs(num).color : '',
                listBox: lr ? [Math.round(lr.left), Math.round(lr.right)] : null, rowBd: row ? cs(row).borderBottomWidth + ' ' + cs(row).borderBottomColor : '', listBd: list ? cs(list).borderBottomWidth + ' ' + cs(list).borderBottomColor : '', rowBg: row ? cs(row).backgroundColor : '',
                rowRad: row ? cs(row).borderTopLeftRadius : '', rows: document.querySelectorAll('#manageSchedule .ff-row').length,
                calRad: q('#manageCalCard') ? cs(q('#manageCalCard')).borderTopLeftRadius : '', calW: q('#manageCalCard') ? Math.round(q('#manageCalCard').getBoundingClientRect().width) : 0,
                cardInList: document.querySelectorAll('#manageSchedule .ff-list .card').length,
                cards: document.querySelectorAll('#manageSchedule .card').length };
            }""")
            chk('D1 관리>일정 상태 필터 칩 + 개수 — 전체 5 · 예정 2 · 완료 1 · 취소·노쇼 2 (role=tablist) · 모두 높이 ≥44px · 선택=다크 필 #191F28 + 흰 글자 700 · 개수 tabular-nums',
                sg['n'] == 4 and sg['texts'] == ['전체 5', '예정 2', '완료 1', '취소·노쇼 2'] and sg['role'] == 'tablist' and all(h >= 44 for h in sg['hs']) and
                sg['onBg'] == 'rgb(25, 31, 40)' and sg['onFg'] == 'rgb(255, 255, 255)' and sg['onFw'] == '700' and sg['onSel'] == 'true' and sg['offBg'] == 'rgb(255, 255, 255)' and
                'tabular-nums' in sg['numFv'] and sg['numColor'] == 'rgba(255, 255, 255, 0.84)', sg)
            chk('D2 관리>일정 풀프레임(v241) — 달력 밴드 반경 0 · 폭 390 · 목록 .ff-list 좌우 0~390 · 1px --line-soft 헤어라인 · 흰 배경 · 반경 0 · 카드 안 카드 0 · 행 4(다음 방문 카드와 중복 제외 → 다가오는 목록 1 + 지난 3)',
                sg['calRad'] == '0px' and sg['calW'] == 390 and sg['listBox'] == [0, 390] and (sg['rowBd'] == '1px rgb(236, 238, 241)' or sg['listBd'] == '1px rgb(236, 238, 241)') and sg['rowBg'] == 'rgb(255, 255, 255)' and sg['rowRad'] == '0px' and sg['cardInList'] == 0 and sg['rows'] == 4, sg)
            await pg.wait_for_timeout(200)
            await shot(pg, 'v241-records-chips-390.png')

            # 필터 동작
            flt = {}
            for key in ('done', 'canceled', 'upcoming', 'all'):
                await pg.click(f'#manageBkChips238 [data-bkchip="{key}"]')
                await pg.wait_for_timeout(350)
                flt[key] = await pg.evaluate("""() => ({
                  on: ((document.querySelector('#manageBkChips238 .status-chip.is-on') || {}).innerText || '').replace(/\\s+/g, ' ').trim(),
                  n: document.querySelectorAll('#manageSchedule .ff-row').length,
                  rows: [...document.querySelectorAll('#manageSchedule .ff-row')].map(r => r.innerText.replace(/\\s+/g, ' ').trim().slice(0, 40)),
                  head: (document.querySelector('#manageSchedule .sec-head h3') || {}).innerText || '',
                  save: (JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}') || {}).manageBkFilter || ''
                })""")
            chk('D3 칩 필터 동작 — 완료 1건("완료된 방문" · 방문 완료) · 취소·노쇼 2건 · 예정 2건 · 전체 5건(기본 목록 행 4: 다음 방문 카드와 중복 1건 제외) · 선택 칩 1개 · localStorage 저장',
                flt['done']['on'] == '완료 1' and flt['done']['n'] == 1 and flt['done']['head'] == '완료된 방문' and flt['done']['rows'][0].startswith('방문 재활 1회') and '방문 완료' in flt['done']['rows'][0] and flt['done']['save'] == 'done' and
                flt['canceled']['on'] == '취소·노쇼 2' and flt['canceled']['n'] == 2 and flt['upcoming']['on'] == '예정 2' and flt['upcoming']['n'] == 2 and
                flt['all']['on'] == '전체 5' and flt['all']['n'] == 4, flt)

            # 키보드 이동
            await pg.focus('#manageBkChips238 .status-chip.is-on')
            await pg.keyboard.press('ArrowRight')
            await pg.wait_for_timeout(400)
            kb = await pg.evaluate("() => ({ on: ((document.querySelector('#manageBkChips238 .status-chip.is-on') || {}).innerText || '').replace(/\\s+/g, ' ').trim(), focus: document.activeElement ? document.activeElement.getAttribute('data-bkchip') : '' })")
            chk('D4 칩 키보드 좌우 이동 — ArrowRight 로 다음 상태(예정 2) 선택 · 포커스 이동', kb['on'] == '예정 2' and kb['focus'] == 'upcoming', kb)
            await pg.click('#manageBkChips238 [data-bkchip="all"]')
            await pg.wait_for_timeout(350)
            ov = await pg.evaluate(OVERFLOW_JS)
            chk('D5 관리>일정 390 가로 넘침 0 · 콘솔 오류 0', ov['docOver'] == 0 and ov['bodyOver'] == 0 and ov['scrollW'] == 0 and not ov['wide'] and not errs, [ov, errs[:2]])

            # D6. 관리 > 기록 — 기록 종류 칩 + 풀프레임 · 빈 상태
            await pg.click('#msegLogs')
            await pg.wait_for_timeout(1100)
            lg = await pg.evaluate("""() => {
              const q = (s) => document.querySelector(s); const cs = (e) => getComputedStyle(e);
              const chips = [...document.querySelectorAll('#manageLogChips238 .status-chip')];
              const list = q('#recordsList238'); const row = list ? list.querySelector('.rcard') : null; const lr = list ? list.getBoundingClientRect() : null;
              return { texts: chips.map(c => c.innerText.replace(/\\s+/g, ' ').trim()), hs: chips.map(c => Math.round(c.getBoundingClientRect().height)), onBg: chips[0] ? cs(chips[0]).backgroundColor : '',
                rows: document.querySelectorAll('#recordsList238 .rcard').length, listBox: lr ? [Math.round(lr.left), Math.round(lr.right)] : null, rowBd: row ? cs(row).borderBottomWidth + ' ' + cs(row).borderBottomColor : '', rowRad: row ? cs(row).borderTopLeftRadius : '',
                kinds: [...document.querySelectorAll('#recordsList238 .rcard')].map(r => r.getAttribute('data-record-kind')) };
            }""")
            chk('D6 관리>기록 상태 필터 칩 — 전체 3 · 방문 일지 1 · 컨디션 체크 1 · 운동 목표 1 · 44px · 다크 필 · 기록 3건 · .ff-list 좌우 0~390 · 헤어라인 행(반경 0)',
                lg['texts'] == ['전체 3', '방문 일지 1', '컨디션 체크 1', '운동 목표 1'] and all(h >= 44 for h in lg['hs']) and lg['onBg'] == 'rgb(25, 31, 40)' and lg['rows'] == 3 and lg['listBox'] == [0, 390] and
                lg['rowBd'] == '1px rgb(236, 238, 241)' and lg['rowRad'] == '0px' and lg['kinds'] == ['assessment', 'journal', 'goal'], lg)
            await pg.click('#manageLogChips238 [data-logchip="journal"]')
            await pg.wait_for_timeout(400)
            lj = await pg.evaluate("() => ({ on: ((document.querySelector('#manageLogChips238 .status-chip.is-on') || {}).innerText || '').replace(/\\s+/g, ' ').trim(), kinds: [...document.querySelectorAll('#recordsList238 .rcard')].map(r => r.getAttribute('data-record-kind')) })")
            chk('D7 기록 칩 필터 — 방문 일지 1건만 표시', lj['on'] == '방문 일지 1' and lj['kinds'] == ['journal'], lj)
            await pg.click('#manageLogChips238 [data-logchip="all"]')
            await pg.wait_for_timeout(350)

            # 기록 0건 → .empty-state
            mock.records = []
            await pg.evaluate("() => { const b = document.querySelector('#recordsServer [data-act=\"recrefresh\"]'); if (b) b.click(); }")
            await pg.wait_for_timeout(900)
            re_ = await pg.evaluate("""() => { const q = (s) => document.querySelector(s); const cs = (e) => getComputedStyle(e); const e = q('#recordsEmpty238'); if (!e) return { missing: true, txt: (q('#recordsServer') || {}).innerText || '' };
              const ic = e.querySelector('.es-ic'), h3 = e.querySelector('h3'), p = e.querySelector('p'), cta = e.querySelector('.es-cta'); const r = e.getBoundingClientRect();
              return { cls: e.className, ic: ic ? [Math.round(ic.getBoundingClientRect().width), Math.round(ic.getBoundingClientRect().height)] : null, icBg: ic ? cs(ic).backgroundColor : '',
                h3: h3.innerText.trim(), h3Fs: cs(h3).fontSize, h3Fw: cs(h3).fontWeight, pColor: cs(p).color, cta: cta ? cta.innerText.trim() : '', ctaH: cta ? Math.round(cta.getBoundingClientRect().height) : 0,
                nCta: e.querySelectorAll('.es-cta').length, links: e.querySelectorAll('.es-link').length, box: [Math.round(r.left), Math.round(r.right)], rad: cs(e).borderTopLeftRadius, bg: cs(e).backgroundColor }; }""")
            chk('D8 기록 0건 빈 상태 .empty-state — 44pt tint 원형 아이콘 · 제목 17px 700 "선생님이 남긴 기록이 아직 없어요" · 안내 --cap · 단일 CTA "새로고침"(≥48) · 풀프레임 · 카드 0',
                not re_.get('missing') and 'empty-state' in re_['cls'] and re_['ic'] == [44, 44] and re_['icBg'] == 'rgb(234, 243, 255)' and re_['h3'] == '선생님이 남긴 기록이 아직 없어요' and re_['h3Fw'] == '700' and 15.5 <= float(re_['h3Fs'].replace('px', '')) <= 17.0 and
                re_['pColor'] in ('rgb(78, 89, 104)', 'rgb(91, 107, 128)') and re_['cta'] == '새로고침' and re_['ctaH'] >= 48 and re_['nCta'] == 1 and re_['links'] == 0 and re_['box'] == [0, 390] and re_['rad'] == '0px' and re_['bg'] == 'rgb(255, 255, 255)', re_)

            # ── E. 마이 > 예약 내역 ─────────────────────────────────────
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            my = await pg.evaluate("""() => { const q = (s) => document.querySelector(s);
              const foot = q('#myFootLinks249');
              return { gear: !!q('#mySettingsBtn238'), gearH: q('#mySettingsBtn238') ? Math.round(q('#mySettingsBtn238').getBoundingClientRect().height) : 0,
                faqRow: !!q('#myFaqRow229'), more: !!q('#myMore227'),
                legal: !!q('.my-legal240 .legal') && document.querySelector('.my-legal240 .legal').innerText.includes('의료기관이 아니며'),
                heads: [...document.querySelectorAll('#myGroups240 .menu-head.my-gh240')].map(h => h.innerText.trim()),
                foot: foot ? [...foot.querySelectorAll('button')].map(b => b.innerText.trim()) : [],
                setBand: [...document.querySelectorAll('#myGroups240 .menu-head')].some(h => h.innerText.trim() === '설정'),
                moreMenu: !!q('#myMoreMenu'),
                bookingsRow: !!q('#myRehabList [data-act="bookings"], [data-act="bookings"]') }; }""")
            chk('E1 마이(v249) — 상단 설정 진입(톱니 #mySettingsBtn238 ≥44px) · 하단 중복(FAQ 행 · 더 알아보기) 0 · 설정 밴드·공지 details 0 · 그룹 헤더 3(내 재활·고객센터·선생님이신가요?) · 최하단 한 줄 링크(공지사항 | 약관·환불 | 사업자 정보) · 의료기관 고지 유지',
                my['gear'] and my['gearH'] >= 44 and (not my['faqRow']) and (not my['more']) and my['legal'] and my['heads'] == ['내 재활', '고객센터', '선생님이신가요?'] and my['foot'] == ['공지사항', '약관·환불', '사업자 정보'] and (not my['setBand']) and (not my['moreMenu']), my)
            await pg.click('#myRehabList [data-act="bookings"]' if await pg.query_selector('#myRehabList [data-act="bookings"]') else '[data-act="bookings"]')
            await pg.wait_for_timeout(800)
            mb = await pg.evaluate("""() => { const q = (s) => document.querySelector(s);
              return { hash: location.hash, chips: !!q('#manageBkChips238'), texts: [...document.querySelectorAll('#manageBkChips238 .status-chip')].map(c => c.innerText.replace(/\\s+/g, ' ').trim()), tab: (q('#manageSeg .is-on, #manageSeg [aria-selected="true"]') || {}).innerText || '' }; }""")
            chk('E2 마이 > 예약 내역 행 → 관리>일정(상태 필터 칩 + 개수 표시) · 예약 탭 활성', mb['hash'] == '#/records' and mb['chips'] and mb['texts'] == ['전체 5', '예정 2', '완료 1', '취소·노쇼 2'] and '일정' in mb['tab'], mb)

            # 예약 내역 시트(완료 화면 '예약 내역 보기' 경로) — 칩 + 풀프레임 행 + 필터
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/done', wait_until='domcontentloaded')
            await pg.wait_for_timeout(800)
            await pg.click('#screen [data-act="bookings"]')
            await pg.wait_for_timeout(600)
            sh = await pg.evaluate("""() => { const q = (s) => document.querySelector(s); const cs = (e) => getComputedStyle(e);
              const chips = [...document.querySelectorAll('#bookingsChips238 .status-chip')]; const list = q('#bookingsList238'); const row = list ? list.querySelector('.bk-card') : null; const lr = list ? list.getBoundingClientRect() : null;
              return { open: q('#sheetWrap').classList.contains('on'), title: (q('#sheetTitle') || {}).innerText || '', texts: chips.map(c => c.innerText.replace(/\\s+/g, ' ').trim()), hs: chips.map(c => Math.round(c.getBoundingClientRect().height)),
                onBg: chips[0] ? cs(chips[0]).backgroundColor : '', onFg: chips[0] ? cs(chips[0]).color : '', rows: document.querySelectorAll('#bookingsList238 .bk-card').length,
                rowBg: row ? cs(row).backgroundColor : '', rowRad: row ? cs(row).borderTopLeftRadius : '', rowBd: row ? cs(row).borderBottomWidth + ' ' + cs(row).borderBottomColor : '', rowL: row ? Math.round(row.getBoundingClientRect().left) : 0,
                sheetL: Math.round(q('#sheetBody').getBoundingClientRect().left), nCard: q('#sheetBody').querySelectorAll('.card.bk-card').length }; }""")
            chk('E3 예약 내역 시트 상태 필터 칩 + 개수 — 전체 5 · 예정 2 · 완료 1 · 취소·노쇼 2 (44px · 다크 필) · 풀프레임 행(시트 좌측과 같은 x · 반경 0 · 헤어라인) · 카드 0',
                sh['open'] and sh['title'] == '예약 내역' and sh['texts'] == ['전체 5', '예정 2', '완료 1', '취소·노쇼 2'] and all(h >= 44 for h in sh['hs']) and sh['onBg'] == 'rgb(25, 31, 40)' and sh['onFg'] == 'rgb(255, 255, 255)' and
                sh['rows'] == 5 and sh['rowBg'] == 'rgba(0, 0, 0, 0)' and sh['rowRad'] == '0px' and sh['rowBd'] == '1px rgb(236, 238, 241)' and sh['rowL'] <= sh['sheetL'] + 1 and sh['nCard'] == 0, sh)
            await shot(pg, 'v241-my-bookings-chips-390.png')
            await pg.click('#bookingsChips238 [data-bkfilter="upcoming"]')
            await pg.wait_for_timeout(450)
            shf = await pg.evaluate("() => ({ on: ((document.querySelector('#bookingsChips238 .status-chip.is-on') || {}).innerText || '').replace(/\\s+/g, ' ').trim(), rows: document.querySelectorAll('#bookingsList238 .bk-card').length, empty: !!document.getElementById('bookingsEmpty238') })")
            chk('E4 예약 내역 시트 칩 필터 — 예정 2건만 표시', shf['on'] == '예정 2' and shf['rows'] == 2 and not shf['empty'], shf)
            await pg.click('#bookingsChips238 [data-bkfilter="canceled"]')
            await pg.wait_for_timeout(400)
            shf2 = await pg.evaluate("() => ({ rows: document.querySelectorAll('#bookingsList238 .bk-card').length, on: ((document.querySelector('#bookingsChips238 .status-chip.is-on') || {}).innerText || '').replace(/\\s+/g, ' ').trim() })")
            chk('E5 예약 내역 시트 칩 필터 — 취소·노쇼 2건', shf2['on'] == '취소·노쇼 2' and shf2['rows'] == 2, shf2)
            await pg.evaluate("() => { const b = document.getElementById('sheetClose'); if (b) b.click(); }")
            await pg.wait_for_timeout(450)

            # ── F. #/settings 설정 전용 화면 ────────────────────────────
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded')
            await pg.wait_for_timeout(800)
            await pg.click('#mySettingsBtn238')
            await pg.wait_for_timeout(800)
            st = await pg.evaluate("""() => {
              const q = (s) => document.querySelector(s); const cs = (e) => getComputedStyle(e);
              const groups = [...document.querySelectorAll('#screen .set-group')];
              const bands = [...document.querySelectorAll('#screen .set-band')];
              const rows = [...document.querySelectorAll('#screen .set-row')];
              const heads = groups.map(g => { const h = g.querySelector('.sec-head h3'), p = g.querySelector('.sec-head p'); return { h: h ? h.innerText.trim() : '', fs: h ? cs(h).fontSize : '', fw: h ? cs(h).fontWeight : '', p: p ? p.innerText.trim() : '', pColor: p ? cs(p).color : '' }; });
              const bandInfo = bands.map(b => { const r = b.getBoundingClientRect(); const c = cs(b); return { l: Math.round(r.left), r: Math.round(r.right), rad: c.borderTopLeftRadius, bg: c.backgroundColor, bt: c.borderTopWidth + ' ' + c.borderTopColor, bb: c.borderBottomWidth + ' ' + c.borderBottomColor, cards: b.querySelectorAll('.card').length }; });
              const ver = q('#setVerRow238'); const leaves = rows.map(r => r.innerText.replace(/\\s+/g, ' ').trim());
              const rowInfo = rows.slice(0, 6).map(r => { const c = cs(r); return { h: Math.round(r.getBoundingClientRect().height), bb: c.borderBottomWidth + ' ' + c.borderBottomColor, bg: c.backgroundColor }; });
              return { hash: location.hash, h1: (q('#screen .topbar h1') || {}).innerText || '', back: !!q('#screen [data-act="back"]'), backH: q('#screen [data-act="back"]') ? Math.round(q('#screen [data-act="back"]').getBoundingClientRect().height) : 0,
                groups: heads, bands: bandInfo, nRows: rows.length, minRowH: Math.min(...rows.map(r => Math.round(r.getBoundingClientRect().height))), rowInfo,
                ver: ver ? ver.innerText.replace(/\\s+/g, ' ').trim() : '', verV: (q('#setVerVal238') || {}).innerText || '', leaves, tabbar: getComputedStyle(document.getElementById('tabbar')).display,
                scrollW: Math.max(0, document.getElementById('scroll').scrollWidth - document.getElementById('scroll').clientWidth), docOver: Math.max(0, document.documentElement.scrollWidth - window.innerWidth),
                footer: (q('.set-footer-legal') || {}).innerText || '', oss: !!q('#setOss238'), cardsInBands: document.querySelectorAll('.set-band .card').length };
            }""")
            chk('F1 #/settings 진입 — 톱니 클릭 → 해시 #/settings · 제목 "설정" · 뒤로 버튼 ≥44 · 하단 탭바 숨김(몰입 화면)',
                st['hash'] == '#/settings' and st['h1'] == '설정' and st['back'] and st['backH'] >= 44 and st['tabbar'] == 'none', st)
            chk('F2 3그룹 리스트(v249) — 계정/보안 · 알림 · 앱 정보 (각 .sec-head 제목 16.5px 700 + 12.5 --cap 부제) · 예약·결제·공지·FAQ·전화·약관·환불·사업자 정보 그룹 0',
                [g['h'] for g in st['groups']] == ['계정/보안', '알림', '앱 정보'] and all(16.0 <= float(g['fs'].replace('px', '')) <= 17.0 and g['fw'] == '700' and g['pColor'] == 'rgb(91, 107, 128)' for g in st['groups']), st['groups'])
            chk('F3 현재 버전 v249 명시 — "현재 버전 v249" 행(정적) · v237 표기 0 · 설정 행 8(계정 5 · 알림 1 · 앱 정보 2) · 모든 행 높이 ≥44px(50px) · 행 사이 1px --line-soft 헤어라인',
                st['ver'] == '현재 버전 v249' and st['verV'] == 'v249' and st['nRows'] == 8 and st['minRowH'] >= 44 and st['rowInfo'][0]['bb'] == '1px rgb(236, 238, 241)' and all('v237' not in x for x in st['leaves']), [st['ver'], st['nRows'], st['minRowH'], st['rowInfo']])
            chk('F4 풀프레임 3밴드 — 각 밴드 좌우 0~390 · 반경 0 · 흰 배경 · 상하 1px --line-soft · 밴드 안 카드 0(card-in-card 금지) · 가로 넘침 0',
                len(st['bands']) == 3 and all(b['l'] == 0 and b['r'] == 390 and b['rad'] == '0px' and b['bg'] == 'rgb(255, 255, 255)' and b['bt'] == '1px rgb(236, 238, 241)' and b['bb'] == '1px rgb(236, 238, 241)' and b['cards'] == 0 for b in st['bands']) and
                st['cardsInBands'] == 0 and st['docOver'] == 0 and st['scrollW'] == 0, st['bands'])
            chk('F5 기존 경로 유지 — 회원 탈퇴(leave) · 로그아웃 · 계정 삭제 안내 페이지 링크 · 오픈소스 라이선스 아코디언 · 법정 문구(의료기관 아님 · 사업자등록번호) · 설정에 사업자 정보·약관·환불 행 없음(마이 최하단 링크로)',
                any('회원 탈퇴' in x for x in st['leaves']) and any('로그아웃' in x for x in st['leaves']) and any('계정 삭제 안내 페이지' in x for x in st['leaves']) and
                st['oss'] and '의료기관이 아니며' in st['footer'] and '사업자등록번호' in st['footer'] and not any('사업자 정보' in x for x in st['leaves']) and not any('취소·환불' in x for x in st['leaves']) and not any('이용약관' in x for x in st['leaves']), st['leaves'])
            await shot(pg, 'v241-settings-390.png')

            # 시트 진입 (알림 설정) + 설정 화면 중복 행 0
            await pg.click('#screen .set-row[data-act="notiset"]')
            await pg.wait_for_timeout(450)
            t = await pg.evaluate("() => ({ open: document.getElementById('sheetWrap').classList.contains('on'), title: (document.getElementById('sheetTitle') || {}).innerText || '' })")
            chk('F6 설정 행 → 알림 설정 시트 연결', t['open'] and '알림 설정' in t['title'], t)
            await pg.evaluate("() => { const b = document.getElementById('sheetClose'); if (b) b.click(); }")
            await pg.wait_for_timeout(400)
            chk('F6b 설정 화면에 예약 내역·결제 내역·공지사항·자주 묻는 질문·전화로 답변받기·약관·환불·사업자 정보 행 0(마이·최하단 링크로 단일화)',
                await pg.evaluate("() => !document.querySelector('#screen [data-act=\"bookings\"]') && !document.querySelector('#screen [data-act=\"payments\"]') && !document.querySelector('#screen [data-act=\"notices\"]') && !document.querySelector('#screen [data-act=\"gofaq\"]') && !document.querySelector('#screen [data-act=\"callback\"]') && !document.querySelector('#screen [data-act=\"policy\"]') && !document.querySelector('#screen [data-act=\"terms\"]') && !document.querySelector('#screen [data-act=\"biz\"]')"))

            # 뒤로가기 → 마이 → 최하단 한 줄 링크 '사업자 정보' → 시트
            await pg.click('#screen [data-act="back"]')
            await pg.wait_for_timeout(600)
            bk = await pg.evaluate("() => location.hash")
            chk('F8 설정 뒤로가기 → 마이(#/my)', bk == '#/my', bk)
            await pg.evaluate("() => { const s = document.getElementById('scroll'); s.scrollTop = s.scrollHeight; }"); await pg.wait_for_timeout(300)
            await pg.click('#myFootLinks249 [data-act="biz"]')
            await pg.wait_for_timeout(450)
            biz = await pg.evaluate("() => ({ open: document.getElementById('sheetWrap').classList.contains('on'), title: (document.getElementById('sheetTitle') || {}).innerText || '', body: document.getElementById('sheetBody').innerText.replace(/\\s+/g, ' ') })")
            chk('F7 사업자 정보(마이 최하단 링크) → 시트 열림 — 대표 임현수 · 사업자등록번호 225-05-54959 · 통신판매업 신고 보존', biz['open'] and '사업자' in biz['title'] and '225-05-54959' in biz['body'] and '임현수' in biz['body'], biz)
            await pg.evaluate("() => { const b = document.getElementById('sheetClose'); if (b) b.click(); }")
            await pg.wait_for_timeout(400)
            ov = await pg.evaluate(OVERFLOW_JS)
            chk('F9 설정·마이 390 가로 넘침 0 · 콘솔 오류 0', ov['docOver'] == 0 and ov['bodyOver'] == 0 and not ov['wide'] and not errs, [ov, errs[:2]])
            all_errs += errs
            await ctx.close()

            # ── F10. 게스트 #/settings 직접 진입 ─────────────────────────
            ctx, pg, errs, mock = await new_page(br, 390, 844, mobile=True)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/settings', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1000)
            gst = await pg.evaluate("""() => { const q = (s) => document.querySelector(s); const rows = [...document.querySelectorAll('#screen .set-row')].map(r => r.innerText.replace(/\\s+/g, ' ').trim());
              return { h1: (q('#screen .topbar h1') || {}).innerText || '', groups: [...document.querySelectorAll('#screen .set-group h3')].map(h => h.innerText.trim()), n: rows.length, login: rows.some(x => x.includes('로그인')), del: rows.some(x => x.includes('계정 삭제 안내 페이지')), ver: (q('#setVerRow238') || {}).innerText.replace(/\\s+/g, ' ').trim(),
                over: Math.max(0, document.getElementById('scroll').scrollWidth - document.getElementById('scroll').clientWidth) }; }""")
            chk('F10 게스트 #/settings 직접 진입 — 3그룹(계정/보안·알림·앱 정보) · 로그인 행 · 계정 삭제 안내 페이지 · 현재 버전 v249 · 넘침 0 · 콘솔 오류 0',
                gst['h1'] == '설정' and gst['groups'] == ['계정/보안', '알림', '앱 정보'] and gst['login'] and gst['del'] and gst['ver'] == '현재 버전 v249' and gst['over'] == 0 and not errs, [gst, errs[:2]])
            await pg.click('#screen .set-row[data-act="login"]')
            await pg.wait_for_timeout(500)
            lg_ = await pg.evaluate("() => { const el = document.getElementById('authSheet'); return { open: !!el && el.hidden === false, cls: el ? el.className : '', title: (document.getElementById('authTitle') || {}).innerText || '' }; }")
            chk('F11 게스트 로그인 행 → 로그인 인증 시트 열림(#authSheet 노출)', lg_['open'], lg_)
            all_errs += errs
            await ctx.close()

            # ── G. ops demo 390 하단 탭 배지 ────────────────────────────
            ctx, pg, errs, mock = await new_page(br, 390, 844, mobile=True, demo=True)
            await pg.goto(BASE + 'demo.html', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1400)
            await pg.click('#demo156Bar [data-dm156-role="admin"]')
            await pg.wait_for_timeout(1000)
            bd = await pg.evaluate("""() => { const nav = document.getElementById('adminSeg88'); const nr = nav.getBoundingClientRect();
              const inter = (a, b) => Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left)) * Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));
              return [...nav.querySelectorAll('.tabbtn')].map(btn => { const br = btn.getBoundingClientRect(); const b = btn.querySelector('.s88-badge'); if (!b || b.offsetParent === null) return null;
                const r = b.getBoundingClientRect(); const ic = btn.querySelector('.tab-ico').getBoundingClientRect(); const tw = document.createTreeWalker(btn, NodeFilter.SHOW_TEXT); let tr = null, n;
                while ((n = tw.nextNode())) { if (n.textContent.trim()) { const rg = document.createRange(); rg.selectNodeContents(n); const rr = rg.getBoundingClientRect(); if (rr.width > 0) { tr = rr; break; } } }
                const full = b.querySelector('.bd-full'); const mini = b.querySelector('.bd-mini');
                return { t: b.innerText.trim(), box: [Math.round(r.left), Math.round(r.top), Math.round(r.width), Math.round(r.height)], pos: getComputedStyle(b).position, fs: getComputedStyle(b).fontSize,
                  insideTab: r.left >= br.left - 0.5 && r.right <= br.right + 0.5 && r.top >= br.top - 0.5 && r.bottom <= br.bottom + 0.5,
                  insideNav: r.left >= nr.left - 0.5 && r.right <= nr.right + 0.5 && r.top >= nr.top - 0.5 && r.bottom <= nr.bottom + 0.5,
                  ovIcon: Math.round(inter(r, ic)), ovText: tr ? Math.round(inter(r, tr)) : 0,
                  fullHidden: full ? getComputedStyle(full).display === 'none' : null, miniShown: mini ? getComputedStyle(mini).display !== 'none' : null }; }).filter(Boolean); }""")
            chk('G1 ops 390 하단 탭 배지 — 2개(3 · 1) 숫자 배지 16×16 · 10px · 캡슐(탭·내비) 안쪽 · 아이콘/글자 겹침 0px² · 절대 위치 유지 · 캡슐 밖 넘침 0',
                len(bd) == 2 and [b['t'] for b in bd] == ['3', '1'] and all(b['insideTab'] and b['insideNav'] and b['ovIcon'] == 0 and b['ovText'] == 0 and b['pos'] == 'absolute' and b['fs'] == '10px' and
                b['box'][2] == 16 and b['box'][3] == 16 and (b['fullHidden'] is None or (b['fullHidden'] and b['miniShown'])) for b in bd) and bd[0]['fullHidden'] and bd[0]['miniShown'], bd)
            ov = await pg.evaluate(OVERFLOW_JS)
            chk('G2 demo 390 가로 넘침 0 · 콘솔 오류 0', ov['docOver'] == 0 and not ov['wide'] and not errs, [ov, errs[:2]])
            all_errs += errs
            await ctx.close()

            # ── H. 768 / 1280 가로 넘침 ────────────────────────────────
            for w_, h_ in ((768, 1024), (1280, 900)):
                ctx, pg, errs, mock = await new_page(br, w_, h_, mobile=False, login=True, state=state)
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded')
                await pg.wait_for_timeout(1100)
                o1 = await pg.evaluate(OVERFLOW_JS)
                c1 = await pg.evaluate("""() => { const q = (s) => document.querySelector(s); const chips = [...document.querySelectorAll('#manageBkChips238 .status-chip')]; const list = q('#manageUpList238'); const lr = list ? list.getBoundingClientRect() : null;
                  return { texts: chips.map(c => c.innerText.replace(/\\s+/g, ' ').trim()), hs: Math.min(...chips.map(c => Math.round(c.getBoundingClientRect().height))), listW: lr ? Math.round(lr.width) : 0 }; }""")
                await pg.goto(BASE + 'index.html?intro=0&gate=0#/settings', wait_until='domcontentloaded')
                await pg.wait_for_timeout(900)
                o2 = await pg.evaluate(OVERFLOW_JS)
                s2 = await pg.evaluate("""() => { const b = document.querySelector('#screen .set-band'); const r = b.getBoundingClientRect(); const app = document.querySelector('.app__screen, .phone, .app'); return { bandL: Math.round(r.left), bandR: Math.round(r.right), nBang: document.querySelectorAll('#screen .set-band').length, ver: (document.getElementById('setVerRow238') || {}).innerText.replace(/\\s+/g, ' ').trim(), over: document.getElementById('scroll') ? Math.max(0, document.getElementById('scroll').scrollWidth - document.getElementById('scroll').clientWidth) : -1 }; }""")
                chk(f'H {w_} 관리·설정 — 가로 넘침 0 · 칩 4개(44px) · 기록 목록 폭 > 0 · 설정 3밴드 · 현재 버전 v249 · 콘솔 오류 0',
                    o1['docOver'] == 0 and o1['scrollW'] == 0 and o1['bodyOver'] == 0 and not o1['wide'] and c1['texts'] == ['전체 5', '예정 2', '완료 1', '취소·노쇼 2'] and c1['hs'] >= 44 and c1['listW'] > 0 and
                    o2['docOver'] == 0 and o2['scrollW'] == 0 and not o2['wide'] and s2['nBang'] == 3 and s2['ver'] == '현재 버전 v249' and not errs, [w_, o1, c1, o2, s2, errs[:2]])
                all_errs += errs
                await ctx.close()

            # home 1280 넘침
            ctx, pg, errs, mock = await new_page(br, 1280, 900, mobile=False)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1100)
            o3 = await pg.evaluate(OVERFLOW_JS)
            chk('H 1280 홈 — 가로 넘침 0 · 풀블리드 히어로 + 오버랩 시트 표시 · 콘솔 오류 0', o3['docOver'] == 0 and o3['scrollW'] == 0 and not o3['wide'] and await pg.evaluate("() => !!document.querySelector('.hero244') && !!document.querySelector('.sheet244')") and not errs, [o3, errs[:2]])
            all_errs += errs
            await ctx.close()

            await br.close()
    finally:
        try:
            srv.terminate()
        except Exception:
            pass

    passed = sum(1 for _, ok, _ in results if ok)
    total = len(results)
    print('\n===== v241 P0 verify: %d / %d =====' % (passed, total), flush=True)
    fails = [r for r in results if not r[1]]
    if fails:
        print('FAIL:')
        for n, _, d in fails:
            print('  ✗', n, '—', str(d)[:300])
        sys.exit(1)
    print('전부 통과')
    sys.exit(0)


if __name__ == '__main__':
    asyncio.run(main())
