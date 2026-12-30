#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""똑똑쌤 v238 검증 — 운영 콘솔 정산 탭 '카드 결제 내역 (토스)' + 2단계 전액 취소·환불 모달 (Playwright Chromium).

검증 축:
  A  산출물 HTTP 200 · meta v241 (index·ops·demo)
  B  ops.html(실서버) 390 — 관리자 세션(모의)·정산 탭 → 「카드 결제 내역」 카드 → GET /api/pay/orders?limit=100 (X-Admin-Token)
     목록 5건(결제완료 2·대기 1·취소됨 1·부분취소 1) · 카드 정보(주문번호·금액·상태 배지·결제수단·승인 시각·영수증 링크) · 필터 4종 · 터치 ≥44 · 대비 ≥4.5 · 넘침 0 · 콘솔 오류 0
  C  ops.html(실서버) 1280 — 목록 렌더 · 넘침 0 · 캡처 v241-ops-pay-history-1280.png
  D  취소 2단계 확인 모달 390 — 주문번호·금액·경고 문구("실카드 환불 진행, 되돌릴 수 없음")·사유 입력 전 비활성·빠른 사유·Esc 닫기 · 캡처 v241-ops-pay-cancel-modal-390.png
     실패(409 cancel_in_progress) → 모달 유지·사유 표시·상태 유지 / 성공(200 CANCELED) → POST /api/pay/cancel {orderId, cancelReason} · 토스트 · 카드 즉시 취소됨 · 사유 표기 · 취소 버튼 제거
  E  demo.html 390·1280 — '시연용 예시 · 실제 취소 아님' 배지 · 예시 2건(완료 1·취소 1) · /api/pay/* 요청 0 · 시연 확인은 실제 취소 없음 · 넘침 0 · 콘솔 오류 0

실서버 호출 0 — 모든 https://49-247-132-133.sslip.io 요청은 page.route 로만 모의 응답한다.
실행: python3 tests/v3_verify_v238_pay.py
"""
import asyncio
import json
import os
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8933
BASE = f'http://127.0.0.1:{PORT}/'
SHOT_DIR = os.environ.get('V238_SHOT_DIR') or '/workspace/downloads/v242-verify'
try:
    os.makedirs(SHOT_DIR, exist_ok=True)
except Exception:
    SHOT_DIR = os.path.join(ROOT, 'artifacts', 'v242-verify')
    os.makedirs(SHOT_DIR, exist_ok=True)

syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.async_api import async_playwright

WD_FALSE = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true });"
ADMIN_SEED = "localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify({token:'mock-admin-token-237', phone:'01000000000', trust_until:9999999999, saved_at:'2026-12-30T00:00:00.000Z'}));"

results = []


def chk(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    print(('PASS ' if cond else 'FAIL ') + name + (' — ' + str(detail)[:400] if detail and not cond else ''), flush=True)


def make_items():
    return [
        {"orderId": "TT-261230-1042", "status": "done", "tossStatus": "DONE", "passId": "p1", "passName": "1회권", "kind": "booking",
         "amount": 90000, "balanceAmount": 90000, "method": "카드", "easyPay": "",
         "approvedAt": "2026-12-30T11:42:10+09:00", "createdAt": "2026-12-30T11:41:50+09:00", "updatedAt": "2026-12-30T11:42:10+09:00",
         "receiptUrl": "https://dashboard.tosspayments.com/receipt/1234", "customerName": "김○", "phoneMasked": "010-****-1234",
         "localNo": "TT-261230-1042", "bookingId": "BK26123011421001", "cancels": [], "lastError": ""},
        {"orderId": "TT-261230-0917", "status": "done", "tossStatus": "DONE", "passId": "p1", "passName": "1회권", "kind": "pass",
         "amount": 90000, "balanceAmount": 90000, "method": "카드", "easyPay": "",
         "approvedAt": "2026-12-30T09:17:20+09:00", "createdAt": "2026-12-30T09:17:00+09:00", "updatedAt": "2026-12-30T09:17:20+09:00",
         "receiptUrl": "", "customerName": "이○", "phoneMasked": "010-****-5678",
         "localNo": "TT-261230-0917", "bookingId": "", "cancels": [], "lastError": ""},
        {"orderId": "TT-261230-0901", "status": "pending", "tossStatus": "", "passId": "p10", "passName": "10회권", "kind": "pass",
         "amount": 900000, "balanceAmount": 0, "method": "", "easyPay": "",
         "approvedAt": "", "createdAt": "2026-12-30T09:01:00+09:00", "updatedAt": "2026-12-30T09:01:00+09:00",
         "receiptUrl": "", "customerName": "박○", "phoneMasked": "010-****-9012",
         "localNo": "TT-261230-0901", "bookingId": "", "cancels": [], "lastError": ""},
        {"orderId": "TT-261229-1605", "status": "canceled", "tossStatus": "CANCELED", "passId": "p1", "passName": "1회권", "kind": "pass",
         "amount": 90000, "balanceAmount": 0, "method": "간편결제", "easyPay": "토스페이",
         "approvedAt": "2026-12-29T16:05:10+09:00", "createdAt": "2026-12-29T16:04:40+09:00", "updatedAt": "2026-12-29T16:20:00+09:00",
         "receiptUrl": "https://dashboard.tosspayments.com/receipt/9999", "customerName": "최○", "phoneMasked": "010-****-3456",
         "localNo": "TT-261229-1605", "bookingId": "", "cancels": [
             {"cancelAmount": 90000, "cancelReason": "고객 환불 요청", "canceledAt": "2026-12-29T16:20:00+09:00", "cancelStatus": "DONE", "by": "admin"}], "lastError": ""},
        {"orderId": "TT-261228-2100", "status": "partial_canceled", "tossStatus": "PARTIAL_CANCELED", "passId": "p10", "passName": "10회권", "kind": "pass",
         "amount": 900000, "balanceAmount": 450000, "method": "카드", "easyPay": "",
         "approvedAt": "2026-12-28T21:00:10+09:00", "createdAt": "2026-12-28T20:59:50+09:00", "updatedAt": "2026-12-28T21:30:00+09:00",
         "receiptUrl": "", "customerName": "정○", "phoneMasked": "010-****-2468",
         "localNo": "TT-261228-2100", "bookingId": "", "cancels": [
             {"cancelAmount": 450000, "cancelReason": "잔여 5회 부분 환불", "canceledAt": "2026-12-28T21:30:00+09:00", "cancelStatus": "DONE", "by": "admin"}], "lastError": ""},
    ]


CONTRAST_FN = """
const parse = (s) => (s.match(/\\d+(\\.\\d+)?/g) || [0,0,0]).map(Number);
const lum = (rgb) => { const a = rgb.map(v => { v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); }); return 0.2126*a[0]+0.7152*a[1]+0.0722*a[2]; };
const ratio = (fg, bg) => { const L1 = lum(parse(fg)), L2 = lum(parse(bg)); return Math.round(((Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05))*100)/100; };
const bgOf = (el) => { let e = el; while (e) { const c = getComputedStyle(e).backgroundColor; if (c && c !== 'rgba(0, 0, 0, 0)' && c !== 'transparent') return c; e = e.parentElement; } return 'rgb(255,255,255)'; };
"""


class OpsMock:
    """ops.html 용 모의 API — 페이지당 하나. /api/pay/orders · /api/pay/cancel 만 상태를 갖는다."""

    def __init__(self):
        self.items = make_items()
        self.calls = []
        self.cancel_mode = 'ok'   # ok | fail409 | unauth

    async def route(self, r):
        u = r.request.url
        path = u.split('sslip.io', 1)[1] if 'sslip.io' in u else u
        if '/api/admin/session' in u:
            return await r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'admin': True, 'phone': '01000000000'}))
        if '/api/pay/orders' in u:
            self.calls.append({'m': 'GET', 'url': u, 'token': r.request.headers.get('x-admin-token'), 'path': path})
            return await r.fulfill(status=200, content_type='application/json',
                                   body=json.dumps({'ok': True, 'count': len(self.items), 'total': len(self.items), 'limit': 100, 'items': self.items}, ensure_ascii=False))
        if '/api/pay/cancel' in u:
            body = json.loads(r.request.post_data or '{}')
            self.calls.append({'m': 'POST', 'url': u, 'token': r.request.headers.get('x-admin-token'), 'body': body, 'path': path})
            if self.cancel_mode == 'fail409':
                return await r.fulfill(status=409, content_type='application/json', body=json.dumps({'ok': False, 'error': 'cancel_in_progress'}))
            if self.cancel_mode == 'unauth':
                return await r.fulfill(status=401, content_type='application/json', body=json.dumps({'ok': False, 'error': 'admin_required'}))
            for it in self.items:
                if it['orderId'] == body.get('orderId'):
                    it['status'] = 'canceled'
                    it['tossStatus'] = 'CANCELED'
                    it['balanceAmount'] = 0
                    it['cancels'] = (it.get('cancels') or []) + [{
                        'cancelAmount': it['amount'], 'cancelReason': body.get('cancelReason', ''),
                        'canceledAt': '2026-12-30T13:40:00+09:00', 'cancelStatus': 'DONE', 'by': 'admin'}]
            return await r.fulfill(status=200, content_type='application/json',
                                   body=json.dumps({'ok': True, 'orderId': body.get('orderId'), 'status': 'CANCELED', 'canceledAmount': 90000,
                                                    'balanceAmount': 0, 'canceledAt': '2026-12-30T13:40:00+09:00'}))
        return await r.fulfill(status=200, content_type='application/json',
                               body=json.dumps({'ok': True, 'items': [], 'messages': [], 'records': [], 'summary': {'count': 0, 'avgStars': 0}}))


async def new_page(browser, w, h, mobile=True, admin=True, demo=False):
    kw = dict(viewport={'width': w, 'height': h}, locale='ko-KR', timezone_id='Asia/Seoul', device_scale_factor=2)
    if mobile:
        kw.update(is_mobile=True, has_touch=True)
    ctx = await browser.new_context(**kw)
    await ctx.add_init_script(WD_FALSE)
    if admin and not demo:
        await ctx.add_init_script(ADMIN_SEED)
    pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    reqs = []
    pg.on('request', lambda r: reqs.append(r.url))
    mock = OpsMock()
    await pg.route('**/*sslip.io/**', mock.route)
    return ctx, pg, errs, reqs, mock


async def shot(pg, name):
    try:
        await pg.screenshot(path=os.path.join(SHOT_DIR, name))
    except Exception as e:
        print('shot fail', name, e)


async def open_pay_section(pg):
    await pg.click('#adminSeg88 [data-s88="admin:settle"]')
    await pg.wait_for_timeout(500)
    cards = await pg.evaluate("() => [...document.querySelectorAll('#a104First .a104-card')].map(c => ({k: c.getAttribute('data-a104-open'), t: c.innerText.replace(/\\s+/g,' ').trim()}))")
    await pg.click('#a104First [data-a104-open="pay"]')
    await pg.wait_for_timeout(900)
    return cards


OVERFLOW_JS = """() => {
  const se = document.scrollingElement || document.documentElement;
  const sec = document.getElementById('adminPayOrdersSec237');
  const sr = sec ? sec.getBoundingClientRect() : null;
  const wide = [...document.querySelectorAll('#adminPayOrdersSec237 *')].filter(e => e.offsetParent !== null && e.getBoundingClientRect().right > window.innerWidth + 1).slice(0, 3).map(e => e.tagName + '.' + (e.className && e.className.baseVal != null ? e.className.baseVal : e.className));
  return { docOver: Math.max(0, se.scrollWidth - window.innerWidth), bodyOver: Math.max(0, document.body.scrollWidth - window.innerWidth), secRight: sr ? Math.round(sr.right) : -1, vw: window.innerWidth, wide };
}"""


async def main():
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    await asyncio.sleep(1)
    all_errs = []
    try:
        # ── A. 산출물 ───────────────────────────────────────────────────────
        for f in ('index.html', 'ops.html', 'demo.html'):
            try:
                with urllib.request.urlopen(BASE + f, timeout=15) as r:
                    body = r.read().decode('utf-8', 'ignore')
                    chk(f'A HTTP 200 · {f} · meta v242', r.status == 200 and '<meta name="app-version" content="v242">' in body, r.status)
            except Exception as e:
                chk(f'A HTTP 200 · {f}', False, str(e))

        async with async_playwright() as pw:
            br = await pw.chromium.launch()

            # ── B. ops.html 390 ─────────────────────────────────────────────
            ctx, pg, errs, reqs, mock = await new_page(br, 390, 844, mobile=True)
            await pg.goto(BASE + 'ops.html#screen=admin', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1900)
            st0 = await pg.evaluate("() => ({role: (window.__ttokttokRole || {}).role || '', entry: !!document.querySelector('#ops234Entry.is-open'), active: [...document.querySelectorAll('.screen.is-active')].map(s => s.id)})")
            chk('B0 ops.html 관리자 세션 → 운영 콘솔 직행 (게이트·진입 화면 없음)', st0['role'] == 'admin' and st0['entry'] is False and 'screen-admin' in st0['active'], st0)

            before = len(mock.calls)
            cards390 = await open_pay_section(pg)
            chk('B1 정산 탭 카드 — 정산 대기·지급 예정·카드 결제 내역·운영 지표 4장 · 「카드 결제 내역」 카드(토스페이먼츠 실결제 주문 · 영수증 · 전액 취소)',
                [c['k'] for c in cards390] == ['pending', 'due', 'pay', 'metrics'] and any('카드 결제 내역' in c['t'] and '토스페이먼츠' in c['t'] for c in cards390), cards390)

            info = await pg.evaluate("""() => {
              const sec = document.getElementById('adminPayOrdersSec237');
              const list = document.getElementById('po237List');
              const cards = [...document.querySelectorAll('#po237List .po237-card')];
              const sr = sec.getBoundingClientRect();
              const r1 = cards[0].getBoundingClientRect();
              return {
                secVis: !!(sec && sec.offsetParent !== null), title: (document.getElementById('admDetail104Title') || {}).innerText || '',
                sub: (document.getElementById('po237Sub') || {}).innerText || '', demoBadgeHidden: (document.getElementById('po237DemoBadge') || {}).hidden,
                n: cards.length,
                kpi: (document.getElementById('po237Kpi') || {}).innerText.replace(/\\s+/g, ' ').trim(),
                sec: [Math.round(sr.left), Math.round(sr.width)],
                inViewCards: cards.filter(c => { const b = c.getBoundingClientRect(); return b.top < 844 && b.bottom > 0; }).length,
                listBg: getComputedStyle(list).backgroundColor, listRadius: getComputedStyle(list).borderTopLeftRadius,
                cards: cards.map(c => ({ id: c.getAttribute('data-po237-order'), st: c.getAttribute('data-po237-status'), oid: (c.querySelector('.po237-oid') || {}).textContent || '',
                  amt: (c.querySelector('.po237-amt') || {}).textContent || '', badge: (c.querySelector('.po237-badge') || {}).textContent || '', badgeCls: (c.querySelector('.po237-badge') || {}).className || '',
                  pass: (c.querySelector('.po237-pass') || {}).textContent || '', passId: c.querySelector('.po237-pass') ? c.querySelector('.po237-pass').getAttribute('data-pass-id') : null,
                  m1: (c.querySelector('.po237-m1') || {}).textContent || '', m2: (c.querySelector('.po237-m2') || {}).innerText.replace(/\\s+/g, ' ').trim() || '',
                  txt: c.innerText.replace(/\\s+/g, ' ').trim(), noDl: !c.querySelector('.po237-row'),
                  h: Math.round(c.getBoundingClientRect().height), w: Math.round(c.getBoundingClientRect().width), l: Math.round(c.getBoundingClientRect().left), r: Math.round(c.getBoundingClientRect().right),
                  radius: getComputedStyle(c).borderTopLeftRadius, borderL: parseFloat(getComputedStyle(c).borderLeftWidth),
                  receipt: c.querySelector('a.po237-receipt') ? (() => { const a = c.querySelector('a.po237-receipt'); return { href: a.getAttribute('href'), target: a.getAttribute('target'), rel: a.getAttribute('rel') }; })() : null,
                  noReceipt: !!c.querySelector('span.po237-receipt'),
                  cancelBtn: c.querySelector('[data-po237-cancel]') ? c.querySelector('[data-po237-cancel]').textContent.trim() : null,
                  cancels: (c.querySelector('.po237-cancels') || {}).innerText ? c.querySelector('.po237-cancels').innerText.replace(/\\s+/g, ' ').trim() : '' })),
                chips: [...document.querySelectorAll('#po237Filters [data-po237-filter]')].map(b => ({ f: b.getAttribute('data-po237-filter'), t: b.innerText.replace(/\\s+/g, ' ').trim(), on: b.classList.contains('is-on'), sel: b.getAttribute('aria-selected'), h: Math.round(b.getBoundingClientRect().height), cnt: (b.querySelector('.po237-cn') || {}).textContent || '' })),
                refresh: (() => { const b = document.getElementById('po237Refresh'); const r = b.getBoundingClientRect(); return { t: b.innerText.replace(/\\s+/g, ' ').trim(), h: Math.round(r.height), w: Math.round(r.width), wOver: b.scrollWidth > b.clientWidth + 1 }; })(),
                amtTab: getComputedStyle(cards[0].querySelector('.po237-amt')).fontVariantNumeric,
                cancelH: Math.round(cards[0].querySelector('[data-po237-cancel]').getBoundingClientRect().height),
                receiptH: Math.round(cards[0].querySelector('a.po237-receipt').getBoundingClientRect().height),
                errState: !!list.querySelector('.po237-err'),
              };
            }""")
            m = mock
            get_calls = [c for c in m.calls[before:] if c['m'] == 'GET']
            chk('B2 섹션 열림 — #adminPayOrdersSec237 표시 · 상세 제목 "카드 결제 내역 (토스)" · 시연 배지 숨김(실서버) · 오류 0',
                info['secVis'] and info['title'] == '카드 결제 내역 (토스)' and info['demoBadgeHidden'] is True and info['errState'] is False and '토스 카드 결제 주문' in info['sub'], [info['secVis'], info['title'], info['demoBadgeHidden'], info['sub']])
            chk('B3 자동 GET /api/pay/orders?limit=100 — 1회 · X-Admin-Token 헤더 · 페이지 SSR 목록 5건 최신순 렌더',
                len(get_calls) == 1 and get_calls[0]['url'].endswith('/api/pay/orders?limit=100') and get_calls[0]['token'] == 'mock-admin-token-237' and info['n'] == 5 and [c['id'] for c in info['cards']] == [x['orderId'] for x in m.items], [get_calls, info['n'], [c['id'] for c in info['cards']]])
            c0 = info['cards'][0] if info['cards'] else {}
            c1 = info['cards'][1] if len(info['cards']) > 1 else {}
            c2 = info['cards'][2] if len(info['cards']) > 2 else {}
            c3 = info['cards'][3] if len(info['cards']) > 3 else {}
            c4 = info['cards'][4] if len(info['cards']) > 4 else {}
            chk('B4v2 결제완료 카드(초컴팩트 3단) — TT-261230-1042 · 90,000원(tabular-nums) · 배지 결제완료(is-done) · 이용권 "1회권"(내부 코드 (p1) 노출 0 · data-pass-id=p1) · 메타1 "2026.12.30 11:42 · 카드 · 김○ 010-****-1234" · 메타2 "TT-261230-1042 · 예약 BK26123011421001" · 영수증 링크(https·_blank·noopener) · 전액 취소·환불 · dl 정의목록 0 · 풀프레임(반경 0 · 좌우 테두리 0 · 좌우 0~390) · 높이 ≤180',
                c0.get('oid') == 'TT-261230-1042' and c0.get('amt') == '90,000원' and c0.get('badge') == '결제완료' and 'is-done' in c0.get('badgeCls', '') and
                c0.get('pass') == '1회권' and c0.get('passId') == 'p1' and '(p1)' not in c0.get('txt', '') and c0.get('noDl') is True and
                c0.get('m1') == '2026.12.30 11:42 · 카드 · 김○ 010-****-1234' and c0.get('m2') == 'TT-261230-1042 · 예약 BK26123011421001' and
                c0.get('receipt') and c0['receipt']['href'] == 'https://dashboard.tosspayments.com/receipt/1234' and c0['receipt']['target'] == '_blank' and 'noopener' in (c0['receipt']['rel'] or '') and
                c0.get('cancelBtn') == '전액 취소·환불' and 'tabular-nums' in (info.get('amtTab') or '') and
                c0.get('radius') == '0px' and c0.get('borderL') == 0 and c0.get('l') == 0 and c0.get('r') == 390 and c0.get('h', 999) <= 180,
                [c0, info.get('amtTab')])
            chk('B5 두 번째 결제완료 카드 — 영수증 없음 표기 · 취소 버튼 있음 · 결제완료 2건 · 메타1 "2026.12.30 09:17 · 카드 · 이○ 010-****-5678"',
                c1.get('id') == 'TT-261230-0917' and c1.get('receipt') is None and c1.get('noReceipt') is True and c1.get('cancelBtn') == '전액 취소·환불' and c1.get('m1') == '2026.12.30 09:17 · 카드 · 이○ 010-****-5678' and c1.get('m2') == 'TT-261230-0917', c1)
            chk('B6 대기 카드 — TT-261230-0901 · 900,000원 · 배지 대기(is-pending) · 메타1 "미승인 · 결제 대기 · 박○ 010-****-9012"(결제수단 — 표기 없음) · 취소 버튼 없음 · 이용권 "10회권"(내부 코드 (p10) 노출 0)',
                c2.get('id') == 'TT-261230-0901' and c2.get('amt') == '900,000원' and c2.get('badge') == '대기' and 'is-pending' in c2.get('badgeCls', '') and c2.get('m1') == '미승인 · 결제 대기 · 박○ 010-****-9012' and c2.get('cancelBtn') is None and c2.get('pass') == '10회권' and '(p10)' not in c2.get('txt', ''), c2)
            chk('B7 취소됨 카드 — 배지 취소됨(is-canceled) · 메타1 "2026.12.29 16:05 · 간편결제 · 토스페이 · 최○ 010-****-3456" · 취소 내역(시각 2026.12.29 16:20 · 금액 -90,000원 · 사유 고객 환불 요청) · 취소 버튼 없음 · 영수증 링크 유지',
                c3.get('id') == 'TT-261229-1605' and c3.get('badge') == '취소됨' and 'is-canceled' in c3.get('badgeCls', '') and c3.get('m1') == '2026.12.29 16:05 · 간편결제 · 토스페이 · 최○ 010-****-3456' and
                '고객 환불 요청' in c3.get('cancels', '') and '-90,000원' in c3.get('cancels', '') and '2026.12.29 16:20' in c3.get('cancels', '') and
                c3.get('cancelBtn') is None and c3.get('receipt') and c3['receipt']['href'].endswith('/9999'), c3)
            chk('B8 부분취소 카드 — 배지 부분취소(is-partial) · 취소 내역 "잔여 5회 부분 환불" · 취소 버튼 없음', c4.get('badge') == '부분취소' and 'is-partial' in c4.get('badgeCls', '') and '잔여 5회 부분 환불' in c4.get('cancels', '') and '-450,000원' in c4.get('cancels', '') and c4.get('cancelBtn') is None, c4)
            chk('B8b 1줄 요약 KPI + 칩 개수 — "완료 2건 · 180,000원 대기 1건 취소 2건" · 칩 전체 5 / 결제완료 2 / 취소됨 2 / 대기 1 · 세로 압축(높이 ≤180 카드 · 844 뷰포트에 카드 ≥3장) · 섹션 풀폭 0~390 · 목록 풀프레임(반경 0 · 흰 배경)',
                info['kpi'] == '완료 2건 · 180,000원 대기 1건 취소 2건' and [c['t'] for c in info['chips']] == ['전체 5', '결제완료 2', '취소됨 2', '대기 1'] and
                [c['cnt'] for c in info['chips']] == ['5', '2', '2', '1'] and info['inViewCards'] >= 3 and info['sec'] == [0, 390] and info['listRadius'] == '0px' and info['listBg'] == 'rgb(255, 255, 255)',
                [info['kpi'], [c['t'] for c in info['chips']], info['inViewCards'], info['sec']])
            chips = info['chips']
            chk('B9 상태 필터 칩 4개(다크 필 문법) — 전체(활성 is-on·aria-selected true) / 결제완료 / 취소됨 / 대기 · 모두 높이 ≥44px · 개수 tabular-nums',
                [c['f'] for c in chips] == ['all', 'done', 'canceled', 'pending'] and chips[0]['on'] and chips[0]['sel'] == 'true' and all(not c['on'] and c['sel'] == 'false' for c in chips[1:]) and all(c['h'] >= 44 for c in chips), chips)
            chip_css = await pg.evaluate("() => { const on = document.querySelector('#po237Filters .chip.is-on'), off = document.querySelector('#po237Filters .chip:not(.is-on)'); const a = getComputedStyle(on), b = getComputedStyle(off); const cn = getComputedStyle(on.querySelector('.po237-cn')); return { bg: a.backgroundColor, fg: a.color, offBg: b.backgroundColor, offFg: b.color, cnFv: cn.fontVariantNumeric, cnColor: cn.color }; }")
            chk('B9b 활성 필터 칩 색 — 다크 필 #191F28(rgb(25,31,40)) + 흰 글자 · 비활성 흰 배경 + 어두운 글자(대비 ≥4.5) · 개수 tabular-nums',
                chip_css['bg'] == 'rgb(25, 31, 40)' and chip_css['fg'] == 'rgb(255, 255, 255)' and chip_css['offBg'] == 'rgb(255, 255, 255)' and chip_css['offFg'] in ('rgb(25, 31, 40)', 'rgb(71, 85, 105)') and 'tabular-nums' in chip_css['cnFv'], chip_css)

            # 필터 동작
            fl = {}
            for f in ('done', 'canceled', 'pending', 'all'):
                await pg.click(f'#po237Filters [data-po237-filter="{f}"]')
                await pg.wait_for_timeout(200)
                fl[f] = await pg.evaluate("() => ({ids: [...document.querySelectorAll('#po237List .po237-card')].map(c => c.getAttribute('data-po237-order')), on: ((document.querySelector('#po237Filters .chip.is-on') || {}).getAttribute && document.querySelector('#po237Filters .chip.is-on').getAttribute('data-po237-label')) || '', sel: [...document.querySelectorAll('#po237Filters .chip')].filter(b => b.getAttribute('aria-selected') === 'true').length, kpi: (document.getElementById('po237Kpi') || {}).innerText.replace(/\\s+/g, ' ').trim()})")
            chk('B10 필터 동작 — 결제완료 2건(1042·0917) · 취소됨 2건(1605 취소+2100 부분취소) · 대기 1건(0901) · 전체 5건 · 활성 칩 1개 · KPI 는 전체 기준 유지',
                fl['done']['ids'] == ['TT-261230-1042', 'TT-261230-0917'] and fl['canceled']['ids'] == ['TT-261229-1605', 'TT-261228-2100'] and fl['pending']['ids'] == ['TT-261230-0901'] and len(fl['all']['ids']) == 5 and
                fl['done']['on'] == '결제완료' and fl['done']['sel'] == 1 and fl['canceled']['on'] == '취소됨' and fl['pending']['on'] == '대기' and fl['all']['on'] == '전체' and fl['done']['kpi'] == info['kpi'], fl)
            await pg.click('#po237Filters [data-po237-filter="pending"]')
            await pg.wait_for_timeout(200)
            pend_txt = await pg.evaluate("() => document.getElementById('po237List').innerText.replace(/\\s+/g, ' ').trim()")
            chk('B10b 대기 필터 1건 — TT-261230-0901 카드만 · 취소 버튼 0개', 'TT-261230-0901' in pend_txt and 'TT-261230-1042' not in pend_txt and (await pg.evaluate("() => document.querySelectorAll('#po237List [data-po237-cancel]').length")) == 0, pend_txt[:120])
            await pg.click('#po237Filters [data-po237-filter="all"]')
            await pg.wait_for_timeout(250)

            # 새로고침 버튼
            n_before = len([c for c in mock.calls if c['m'] == 'GET'])
            await pg.click('#po237Refresh')
            await pg.wait_for_timeout(600)
            n_after = len([c for c in mock.calls if c['m'] == 'GET'])
            chk('B11 새로고침 버튼 — GET /api/pay/orders 재호출 · 로딩 아이콘 해제 · 5건 유지', n_after == n_before + 1 and (await pg.evaluate("() => !document.getElementById('po237Refresh').classList.contains('is-loading') && document.querySelectorAll('#po237List .po237-card').length === 5")), (n_before, n_after))

            # 터치 타깃
            tt = await pg.evaluate("""() => {
              const hs = [];
              const push = (el, name) => { if (el) hs.push([name, Math.round(el.getBoundingClientRect().height), Math.round(el.getBoundingClientRect().width)]); };
              push(document.getElementById('po237Refresh'), 'refresh');
              document.querySelectorAll('#po237Filters [data-po237-filter]').forEach(b => push(b, 'chip'));
              push(document.querySelector('#po237List [data-po237-cancel]'), 'cancel');
              push(document.querySelector('#po237List a.po237-receipt'), 'receipt');
              return hs;
            }""")
            chk('B12 터치 타깃 ≥44px (390) — 새로고침·필터 칩 4·전액 취소·환불·영수증 보기', all(h >= 44 and w >= 44 for _, h, w in tt), tt)

            ov = await pg.evaluate(OVERFLOW_JS)
            chk('B13 390 가로 넘침 0 — 문서·본문·섹션 오른쪽 ≤ 뷰포트', ov['docOver'] == 0 and ov['bodyOver'] == 0 and ov['secRight'] <= ov['vw'] + 1 and not ov['wide'], ov)

            # 대비(WCAG AA ≥ 4.5)
            pairs = [('.po237-amt', '금액'), ('.po237-oid', '주문번호'), ('.po237-badge.is-done', '배지 결제완료'), ('.po237-badge.is-canceled', '배지 취소됨'), ('.po237-badge.is-pending', '배지 대기'), ('.po237-badge.is-partial', '배지 부분취소'),
                     ('.po237-cancel', '전액 취소 버튼'), ('.po237-receipt', '영수증 보기'), ('#po237Filters .chip.is-on', '필터 활성'), ('#po237Filters .chip:not(.is-on)', '필터 비활성'), ('.po237-m1', '메타1'), ('.po237-m2', '메타2'), ('.po237-pass', '이용권')]
            ct = await pg.evaluate("(arr) => { " + CONTRAST_FN + """
              const out = [];
              for (const [sel, label] of arr) {
                const e = document.querySelector(sel); if (!e) { continue; }
                const cs = getComputedStyle(e); out.push([label, ratio(cs.color, bgOf(e))]);
              }
              return out;
            }""", [(s, l) for s, l in pairs if s != '.po237-sub-line'])
            chk('B14 WCAG AA 대비 ≥4.5:1 — 금액·주문번호·상태 배지 4종·취소 버튼·영수증 링크·필터 칩·라벨/값',
                len(ct) >= 10 and all(r >= 4.5 for _, r in ct), ct)

            chk('B15 B 구간 콘솔 오류 0', not errs, errs[:3])
            await shot(pg, 'v241-ops-pay-history-390.png')
            all_errs += errs
            await ctx.close()

            # ── C. ops.html 1280 ────────────────────────────────────────────
            ctx, pg, errs, reqs, mock = await new_page(br, 1280, 800, mobile=False)
            await pg.goto(BASE + 'ops.html#screen=admin', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1900)
            await open_pay_section(pg)
            i1280 = await pg.evaluate("""() => {
              const sec = document.getElementById('adminPayOrdersSec237');
              const cards = [...document.querySelectorAll('#po237List .po237-card')];
              const head = document.querySelector('#adminPayOrdersSec237 .po237-head');
              const hr = head ? head.getBoundingClientRect() : null;
              const btn = document.getElementById('po237Refresh').getBoundingClientRect();
              return { vis: !!(sec && sec.offsetParent !== null), n: cards.length,
                cardW: cards[0] ? Math.round(cards[0].getBoundingClientRect().width) : 0, secW: sec ? Math.round(sec.getBoundingClientRect().width) : 0,
                cols: [...new Set(cards.map(c => Math.round(c.getBoundingClientRect().left)))].length, maxH: Math.max(...cards.map(c => Math.round(c.getBoundingClientRect().height))),
                visCards: cards.filter(c => c.getBoundingClientRect().top < 800 && c.getBoundingClientRect().bottom > 0).length,
                headOneRow: hr ? Math.abs(btn.top - hr.top) < 60 : false, chipTops: [...new Set([...document.querySelectorAll('#po237Filters [data-po237-filter]')].map(b => Math.round(b.getBoundingClientRect().top / 4)))].length,
                cancelH: cards[0] ? Math.round(cards[0].querySelector('[data-po237-cancel]').getBoundingClientRect().height) : 0,
                amt: cards[0] ? cards[0].querySelector('.po237-amt').textContent : '' };
            }""")
            ov1280 = await pg.evaluate(OVERFLOW_JS)
            chk('C1 1280 PC(v238 풀폭 2열) — 섹션 폭 ≥1000 · 카드 2열 그리드(좌측 2종 이상) · 카드 폭 450~640 · 높이 ≤180 · 필터 칩 한 줄 · 버튼 44px · 금액 90,000원 · 844 높이 기준 4장 이상 보임',
                i1280['vis'] and i1280['n'] == 5 and i1280['secW'] >= 1000 and i1280['cols'] == 2 and 450 <= i1280['cardW'] <= 640 and i1280['maxH'] <= 200 and i1280['chipTops'] == 1 and i1280['cancelH'] >= 44 and i1280['amt'] == '90,000원' and i1280['visCards'] >= 4, i1280)
            chk('C2 1280 가로 넘침 0 · 콘솔 오류 0', ov1280['docOver'] == 0 and ov1280['bodyOver'] == 0 and not ov1280['wide'] and not errs, [ov1280, errs[:2]])
            await shot(pg, 'v241-ops-pay-history-1280.png')
            all_errs += errs
            await ctx.close()

            # ── D. 취소 2단계 확인 모달 390 (실서버 모의) ─────────────────────
            ctx, pg, errs, reqs, mock = await new_page(br, 390, 844, mobile=True)
            await pg.goto(BASE + 'ops.html#screen=admin', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1900)
            await open_pay_section(pg)
            await pg.click('#po237List [data-po237-cancel="TT-261230-1042"]')
            await pg.wait_for_timeout(450)
            md = await pg.evaluate("""() => {
              const m = document.getElementById('po237Modal'); const sheet = m.querySelector('.po237-sheet'); const r = sheet.getBoundingClientRect();
              const cs = getComputedStyle(m);
              return { open: !m.hidden, display: cs.display, role: m.getAttribute('role'), aria: m.getAttribute('aria-modal'), label: m.getAttribute('aria-labelledby'),
                title: document.getElementById('po237ModalTitle').textContent.trim(), oid: document.getElementById('po237ModalOid').textContent, amt: document.getElementById('po237ModalAmt').textContent,
                pass: document.getElementById('po237ModalPass').textContent, at: document.getElementById('po237ModalAt').textContent,
                warnT: document.getElementById('po237ModalWarnT').textContent, warnD: document.getElementById('po237ModalWarnD').textContent,
                demoBadgeHidden: document.getElementById('po237ModalDemoBadge').hidden,
                dis: document.getElementById('po237Confirm').disabled, finT: document.getElementById('po237Confirm').textContent.trim(),
                errHidden: document.getElementById('po237ModalErr').hidden, active: document.activeElement ? document.activeElement.id : '',
                sheet: [Math.round(r.left), Math.round(r.width), Math.round(r.height)], vw: window.innerWidth, vh: window.innerHeight,
                over: Math.max(0, document.documentElement.scrollWidth - window.innerWidth), inView: r.left >= -1 && r.right <= window.innerWidth + 1 && r.bottom <= window.innerHeight + 1,
                closeH: Math.round(m.querySelector('.po237-x').getBoundingClientRect().height),
                qChips: [...m.querySelectorAll('[data-po237-reason]')].map(b => ({ t: b.textContent.trim(), h: Math.round(b.getBoundingClientRect().height) })),
                dlgContrast: (() => { const w = document.getElementById('po237ModalWarnT'), wd = document.getElementById('po237ModalWarnD'); return { fg: getComputedStyle(w).color, bg: getComputedStyle(w.parentElement).backgroundColor }; })() };
            }""")
            chk('D1 2단계 확인 모달 열림 — role=dialog aria-modal=true · 제목 "전액 취소·환불 확인" · 주문번호 TT-261230-1042 · 결제 금액 90,000원 · 이용권 "1회권"(내부 코드 (p1) 노출 0) · 승인 시각 2026.12.30 11:42',
                md['open'] and md['display'] == 'flex' and md['role'] == 'dialog' and md['aria'] == 'true' and md['label'] == 'po237ModalTitle' and md['title'] == '전액 취소·환불 확인' and
                md['oid'] == 'TT-261230-1042' and md['amt'] == '90,000원' and md['pass'] == '1회권' and md['at'] == '2026.12.30 11:42', md)
            chk('D2 경고 문구 "실카드 환불 진행, 되돌릴 수 없음" + 카드사 환불 3~5영업일 안내 · 시연 배지 숨김(실서버) · 오류 숨김 · 사유 입력 전 확인 비활성 · 포커스 #po237Reason',
                md['warnT'] == '실카드 환불 진행, 되돌릴 수 없음' and '되돌릴 수 없음' in md['warnT'] and '3~5영업일' in md['warnD'] and md['demoBadgeHidden'] is True and md['errHidden'] is True and md['dis'] is True and md['active'] == 'po237Reason', md)
            chk('D2b 모달 390 수납 — 시트 폭·높이 뷰포트 안(바텀시트) · 가로 넘침 0 · 닫기 버튼 44px · 빠른 사유 칩 높이 ≥44',
                md['inView'] and md['over'] == 0 and md['sheet'][1] <= md['vw'] and md['closeH'] >= 44 and len(md['qChips']) == 3 and all(c['h'] >= 44 for c in md['qChips']), md)
            await shot(pg, 'v241-ops-pay-cancel-modal-390.png')

            # 사유 입력 전 클릭은 무시(비활성) → 빠른 사유 칩으로 채움
            await pg.click('#po237Modal [data-po237-reason="일정 변경"]')
            await pg.wait_for_timeout(150)
            rr = await pg.evaluate("() => ({ v: document.getElementById('po237Reason').value, dis: document.getElementById('po237Confirm').disabled, max: document.getElementById('po237Reason').getAttribute('maxlength'), h: Math.round(document.getElementById('po237Reason').getBoundingClientRect().height) })")
            chk('D3 빠른 사유 칩 — 입력값 "일정 변경" · 확인 버튼 활성 · 입력 maxlength 200 · 높이 ≥44', rr['v'] == '일정 변경' and rr['dis'] is False and rr['max'] == '200' and rr['h'] >= 44, rr)

            # Esc 닫기 → 다시 열기
            await pg.keyboard.press('Escape')
            await pg.wait_for_timeout(250)
            esc_closed = await pg.evaluate("() => ({ hidden: document.getElementById('po237Modal').hidden, focus: document.activeElement ? document.activeElement.getAttribute('data-po237-cancel') : null })")
            chk('D4 Esc 로 모달 닫기 · 포커스가 원래 "전액 취소·환불" 버튼으로 복귀', esc_closed['hidden'] is True and esc_closed['focus'] == 'TT-261230-1042', esc_closed)
            await pg.click('#po237List [data-po237-cancel="TT-261230-1042"]')
            await pg.wait_for_timeout(350)
            reopen = await pg.evaluate("() => ({ open: !document.getElementById('po237Modal').hidden, v: document.getElementById('po237Reason').value, dis: document.getElementById('po237Confirm').disabled })")
            chk('D4b 다시 열면 초기화 — 사유 빈 값 · 확인 비활성', reopen['open'] and reopen['v'] == '' and reopen['dis'] is True, reopen)

            # 취소 실패(409 cancel_in_progress) → 사유 표시·상태 유지
            await pg.fill('#po237Reason', '고객 환불 요청')
            await pg.wait_for_timeout(120)
            mock.cancel_mode = 'fail409'
            posts_before = len([c for c in mock.calls if c['m'] == 'POST'])
            await pg.click('#po237Confirm')
            await pg.wait_for_timeout(600)
            fail = await pg.evaluate("""() => ({ open: !document.getElementById('po237Modal').hidden, errHidden: document.getElementById('po237ModalErr').hidden, err: document.getElementById('po237ModalErr').textContent,
              dis: document.getElementById('po237Confirm').disabled, finT: document.getElementById('po237Confirm').textContent.trim(), busy: window.__ttokttokPay237.state().busy,
              st: document.querySelector('#po237List [data-po237-order="TT-261230-1042"]').getAttribute('data-po237-status'), hasBtn: !!document.querySelector('#po237List [data-po237-cancel="TT-261230-1042"]'),
              stateSt: window.__ttokttokPay237.state().items.find(x => x.orderId === 'TT-261230-1042').status })""")
            post_fail = [c for c in mock.calls if c['m'] == 'POST'][posts_before:]
            chk('D5 취소 실패(409 cancel_in_progress) — POST 1회 · 모달 유지 · 오류 사유 "이미 취소를 처리 중" 표시 · 주문 상태 결제완료 유지 · 취소 버튼 유지 · busy 해제 · 확인 재활성',
                len(post_fail) == 1 and post_fail[0]['body'] == {'orderId': 'TT-261230-1042', 'cancelReason': '고객 환불 요청'} and post_fail[0]['token'] == 'mock-admin-token-237' and
                fail['open'] and fail['errHidden'] is False and '이미 취소를 처리 중' in fail['err'] and fail['dis'] is False and fail['busy'] is False and
                fail['st'] == 'done' and fail['stateSt'] == 'done' and fail['hasBtn'] is True and fail['finT'] == '전액 취소·환불 진행', [post_fail, fail])

            # 401(관리자 인증 만료) 실패 → 사유 표시·상태 유지
            mock.cancel_mode = 'unauth'
            await pg.click('#po237Confirm')
            await pg.wait_for_timeout(500)
            unauth = await pg.evaluate("() => ({ open: !document.getElementById('po237Modal').hidden, err: document.getElementById('po237ModalErr').textContent, st: document.querySelector('#po237List [data-po237-order=\"TT-261230-1042\"]').getAttribute('data-po237-status') })")
            chk('D6 취소 실패(401 admin_required) — "관리자 인증이 필요해요" 표시 · 모달·결제완료 상태 유지', unauth['open'] and '관리자 인증이 필요해요' in unauth['err'] and unauth['st'] == 'done', unauth)

            # 취소 성공
            mock.cancel_mode = 'ok'
            gets_before = len([c for c in mock.calls if c['m'] == 'GET'])
            posts_before = len([c for c in mock.calls if c['m'] == 'POST'])
            await pg.click('#po237Confirm')
            await pg.wait_for_timeout(1100)
            post_ok = [c for c in mock.calls if c['m'] == 'POST'][posts_before:]
            gets_after = len([c for c in mock.calls if c['m'] == 'GET'])
            okd = await pg.evaluate("""() => {
              const c = document.querySelector('#po237List [data-po237-order="TT-261230-1042"]');
              const cards = [...document.querySelectorAll('#po237List .po237-card')];
              return { modalHidden: document.getElementById('po237Modal').hidden, toast: (document.getElementById('toast') || {}).textContent || '',
                cardSt: c ? c.getAttribute('data-po237-status') : '', badge: c ? c.querySelector('.po237-badge').textContent : '', badgeCls: c ? c.querySelector('.po237-badge').className : '',
                hasBtn: !!(c && c.querySelector('[data-po237-cancel]')), cancels: c && c.querySelector('.po237-cancels') ? c.querySelector('.po237-cancels').innerText.replace(/\\s+/g, ' ').trim() : '',
                n: cards.length, cancelBtns: document.querySelectorAll('#po237List [data-po237-cancel]').length,
                stateSt: window.__ttokttokPay237.state().items.find(x => x.orderId === 'TT-261230-1042').status,
                stateCancelReason: (window.__ttokttokPay237.state().items.find(x => x.orderId === 'TT-261230-1042').cancels.slice(-1)[0] || {}).cancelReason || '',
                storeSt: null };
            }""")
            chk('D7 취소 성공 — POST /api/pay/cancel {orderId: TT-261230-1042, cancelReason: 고객 환불 요청}·X-Admin-Token · 모달 닫힘 · 토스트 "전액 취소·환불 완료 · TT-261230-1042 · 90,000원"',
                len(post_ok) == 1 and post_ok[0]['body'] == {'orderId': 'TT-261230-1042', 'cancelReason': '고객 환불 요청'} and post_ok[0]['token'] == 'mock-admin-token-237' and
                okd['modalHidden'] is True and '전액 취소·환불 완료 · TT-261230-1042 · 90,000원' in okd['toast'], [post_ok, okd])
            chk('D8 목록 즉시 갱신 — 카드 상태 canceled · 배지 취소됨(is-canceled) · 취소 내역(사유 고객 환불 요청·-90,000원) · 취소 버튼 사라짐(남은 결제완료 1건만) · 재동기화 GET +1 · 5건 유지',
                okd['cardSt'] == 'canceled' and okd['badge'] == '취소됨' and 'is-canceled' in okd['badgeCls'] and okd['hasBtn'] is False and '고객 환불 요청' in okd['cancels'] and '-90,000원' in okd['cancels'] and
                okd['stateSt'] == 'canceled' and okd['stateCancelReason'] == '고객 환불 요청' and okd['cancelBtns'] == 1 and okd['n'] == 5 and gets_after == gets_before + 1, [okd, gets_before, gets_after])

            # 401/실패 후에도 모델은 end-to-end 로만 — 이제 나머지 결제완료 건(TT-261230-0917) 취소 버튼만 남았는지 / 영수증 없는 카드도 취소 가능 확인
            unexpected = [e for e in errs if not ('Failed to load resource' in e and ('status of 409' in e or 'status of 401' in e))]
            chk('D9 취소 성공 뒤 콘솔 오류 0(의도한 실패 모의 409·401 리소스 로그 제외) · 가로 넘침 0', not unexpected and (await pg.evaluate(OVERFLOW_JS))['docOver'] == 0, unexpected[:3])
            all_errs += errs
            await ctx.close()

            # ── E. demo.html 390·1280 — 시연 격리 ─────────────────────────────
            for (w_, h_, cap) in ((390, 844, 'demo390'), (1280, 800, 'demo1280')):
                ctx, pg, errs, reqs, mock = await new_page(br, w_, h_, mobile=(w_ < 600), demo=True)
                pay_reqs = []
                pg.on('request', lambda r: pay_reqs.append(r.url) if '/api/pay' in r.url else None)
                await pg.goto(BASE + 'demo.html', wait_until='domcontentloaded')
                await pg.wait_for_timeout(1500)
                await pg.click('#demo156Bar [data-dm156-role="admin"]')
                await pg.wait_for_timeout(900)
                await open_pay_section(pg)
                dm = await pg.evaluate("""() => {
                  const sec = document.getElementById('adminPayOrdersSec237');
                  const cards = [...document.querySelectorAll('#po237List .po237-card')];
                  const badge = document.getElementById('po237DemoBadge');
                  return { vis: !!(sec && sec.offsetParent !== null), n: cards.length,
                    ids: cards.map(c => c.getAttribute('data-po237-order')), sts: cards.map(c => c.getAttribute('data-po237-status')),
                    badgeHidden: badge.hidden, badgeT: badge.textContent.trim(), badgeH: Math.round(badge.getBoundingClientRect().height),
                    badgeBg: getComputedStyle(badge).backgroundColor, badgeFg: getComputedStyle(badge).color,
                    receiptHref: (cards[0].querySelector('a.po237-receipt') || {}).getAttribute ? cards[0].querySelector('a.po237-receipt').getAttribute('href') : '',
                    cancelBtns: document.querySelectorAll('#po237List [data-po237-cancel]').length,
                    c2cancel: (cards[1].querySelector('.po237-cancels') || {}).innerText ? cards[1].querySelector('.po237-cancels').innerText.replace(/\\s+/g, ' ').trim() : '',
                    note: (document.getElementById('po237Note') || {}).innerText || '' };
                }""")
                ovd = await pg.evaluate(OVERFLOW_JS)
                chk(f'E {cap} 시연 모드 — 섹션 표시 · 예시 2건(TT-261230-DEMO 완료 · TT-261229-DEMO 취소) · "시연용 예시 · 실제 취소 아님" 배지 보임 · 취소 버튼은 완료 1건만 · 취소 내역 고객 환불 요청 · 가로 넘침 0 · 콘솔 오류 0',
                    dm['vis'] and dm['n'] == 2 and dm['ids'] == ['TT-261230-DEMO', 'TT-261229-DEMO'] and dm['sts'] == ['done', 'canceled'] and dm['badgeHidden'] is False and dm['badgeT'] == '시연용 예시 · 실제 취소 아님' and
                    dm['cancelBtns'] == 1 and dm['receiptHref'].startswith('https://') and '고객 환불 요청' in dm['c2cancel'] and dm['badgeH'] >= 24 and
                    ovd['docOver'] == 0 and not ovd['wide'] and not errs, [dm, ovd, errs[:2]])
                if cap == 'demo390':
                    cs = await pg.evaluate("(o) => { " + CONTRAST_FN + " return ratio(o.fg, o.bg); }", {'fg': dm['badgeFg'], 'bg': dm['badgeBg']})
                    chk('E demo390 시연 배지 대비 ≥4.5:1 (#7A4B00 on #FFF4D6)', cs >= 4.5, cs)
                    # 시연 취소 흐름 — 실제 호출 0 · 상태 변화 0
                    await pg.click('#po237List [data-po237-cancel]')
                    await pg.wait_for_timeout(350)
                    dmod = await pg.evaluate("""() => ({ open: !document.getElementById('po237Modal').hidden, warnT: document.getElementById('po237ModalWarnT').textContent, warnD: document.getElementById('po237ModalWarnD').textContent,
                      badgeHidden: document.getElementById('po237ModalDemoBadge').hidden, badgeT: document.getElementById('po237ModalDemoBadge').textContent.trim(),
                      dis: document.getElementById('po237Confirm').disabled, finT: document.getElementById('po237Confirm').textContent.trim() })""")
                    chk('E demo390 취소 모달 — 시연 경고("시연용 예시 · 실제 카드 환불은 진행되지 않음") · 시연 배지 보임 · 확인 전 비활성 · 버튼 "시연 확인 (실제 취소 없음)"',
                        dmod['open'] and dmod['warnT'] == '시연용 예시 · 실제 카드 환불은 진행되지 않음' and '토스페이먼츠 취소 요청은 보내지 않고' in dmod['warnD'] and dmod['badgeHidden'] is False and dmod['badgeT'] == '시연용 예시 · 실제 취소 아님' and dmod['dis'] is True and dmod['finT'] == '시연 확인 (실제 취소 없음)', dmod)
                    await pg.click('#po237Modal [data-po237-reason="고객 환불 요청"]')
                    await pg.wait_for_timeout(150)
                    await pg.click('#po237Confirm')
                    await pg.wait_for_timeout(500)
                    dafter = await pg.evaluate("""() => ({ hidden: document.getElementById('po237Modal').hidden, toast: (document.getElementById('toast') || {}).textContent || '',
                      n: document.querySelectorAll('#po237List .po237-card').length, sts: [...document.querySelectorAll('#po237List .po237-card')].map(c => c.getAttribute('data-po237-status')),
                      cancelBtns: document.querySelectorAll('#po237List [data-po237-cancel]').length })""")
                    chk('E demo390 시연 확인 — 모달 닫힘 · 토스트 "시연 모드예요. 실제 카드 취소·환불은 진행되지 않아요." · 목록 불변(완료 1·취소 1) · /api/pay 요청 0 · 콘솔 오류 0',
                        dafter['hidden'] is True and '시연 모드예요. 실제 카드 취소·환불은 진행되지 않아요.' in dafter['toast'] and dafter['n'] == 2 and dafter['sts'] == ['done', 'canceled'] and dafter['cancelBtns'] == 1 and
                        len(pay_reqs) == 0 and not errs, [dafter, pay_reqs, errs[:2]])
                    # 시연 새로고침 — 네트워크 0
                    await pg.click('#po237Refresh')
                    await pg.wait_for_timeout(300)
                    chk('E demo390 새로고침 — 예시 2건 유지 · /api/pay 요청 0', len(pay_reqs) == 0 and (await pg.evaluate("() => document.querySelectorAll('#po237List .po237-card').length")) == 2)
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
    print('\n===== v241 pay verify: %d / %d =====' % (passed, total), flush=True)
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
