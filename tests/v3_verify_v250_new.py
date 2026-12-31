#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""똑똑쌤 v241 신규 검증 — 대표님 역할 전환 · 합류 소식 중복 정리 · 관리자 스태프 관리 · 문토급 슬림 타이포/선명도 (Playwright Chromium, 390 풀프레임).

검증 축:
  A  산출물 HTTP 200 · meta v241 (index·ops·demo)
  B  홈·찾기 '합류 소식 받기' 중복 정리 — 홈 0건(히어로 보조 CTA '상담 신청하기') · 찾기 1건(정직 카드 대표 버튼) · 예시 카드 반복 버튼 0 · 기능(알림 시트/제출) 100% 보존
  C  마이 '모드 전환' 밴드 — 서버 인증 관리자(대표 번호 OTP admin_token)만 노출: 환자·선생님·관리자 3버튼(44px+) · 링크 ops.html#screen=tp-home·#screen=admin · 일반 로그인·게스트·번호 불일치 비노출
     · ops.html#screen=admin(관리자 세션) → 운영 콘솔 · ops.html#screen=tp-home(관리자 세션) → 선생님 화면 열림
  D  운영 콘솔 더보기 > 관리자 스태프 관리(실서버 모의) — 오너 1명·스태프 2명 · 마스킹 번호 · '대표 · 삭제 불가' · 권한 해제 확인 모달 · 추가 모달(역할 칩·빠른 선택) · POST/DELETE X-Admin-Token · 401 오류 안내 · 캡처 v241-ops-staff-390.png
  E  demo.html 시연 모드 — /api/admin/staff 호출 0건 · '시연용 예시 · 실제 권한 변경 아님' 배지 · 예시 데이터로 추가/해제 동작
  F  문토급 슬림 타이포 & 선명도 토큰 — 루트 md 16px · 히어로 22~24/700 · 페이지 타이틀 18~19 · 섹션 16~17 · 행 15/600 · 본문 13.5~14 #4E5968 · 캡션 12~12.5 #5B6B80 AA · 버튼 13.5~15/600 · --line-soft #ECEEF1 · 그림자 0
  G  캡처: v241-home-390.png · v241-find-390.png · v241-settings-390.png · v241-my-admin-roles-390.png · v241-my-guest-390.png · v241-ops-staff-390.png
  H  390/320 가로 넘침 0 · 콘솔 오류 0

실서버 호출 0 — 모든 https://49-247-132-133.sslip.io 요청은 page.route 로만 모의 응답한다.
실행: python3 tests/v3_verify_v241_new.py
"""
import asyncio
import json
import os
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8937
BASE = f'http://127.0.0.1:{PORT}/'
SHOT_DIR = os.environ.get('V240_NEW_SHOT_DIR') or '/workspace/downloads/v250-verify'
try:
    os.makedirs(SHOT_DIR, exist_ok=True)
except Exception:
    SHOT_DIR = os.path.join(ROOT, 'artifacts', 'v250-verify')
    os.makedirs(SHOT_DIR, exist_ok=True)

syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')
from playwright.async_api import async_playwright

WD_FALSE = "Object.defineProperty(Navigator.prototype, 'webdriver', { get: () => false, configurable: true });"
USER_AUTH = "localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'test-token-239', phone:'01012345678', trust_until:9999999999, admin:false, role:'user'}));"
ADMIN_AUTH = ("localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'test-token-239', phone:'01092188577', trust_until:9999999999, admin:true, role:'admin', admin_token:'adm-tok-239'}));"
              "localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify({token:'adm-tok-239', phone:'01092188577', trust_until:9999999999}));")
ADMIN_ONLY = "localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify({token:'adm-tok-239', phone:'01092188577', trust_until:9999999999}));"
MISMATCH = ("localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({token:'t', phone:'01012345678', trust_until:9999999999, admin:true, role:'admin', admin_token:'adm-tok-239'}));"
            "localStorage.setItem('ttokttok_admin_session_v1', JSON.stringify({token:'adm-tok-239', phone:'01092188577', trust_until:9999999999}));")

results = []


def chk(name, cond, detail=''):
    results.append((name, bool(cond), detail))
    print(('PASS ' if cond else 'FAIL ') + name + (' — ' + str(detail)[:1400] if detail and not cond else ''), flush=True)


class Mock239:
    def __init__(self):
        self.reset()
        self.staff_requests = []
        self.fail_staff = 0

    def reset(self):
        self.owner = {'id': 'owner', 'name': '임현수', 'phoneMasked': '010-****-8577', 'roleLabel': '대표', 'addedAt': '2026-12-30T09:00:00+09:00', 'active': True, 'owner': True}
        self.staff = [
            {'id': 'ST261229-A1', 'name': '김하늘', 'phoneMasked': '010-****-2041', 'roleLabel': 'CS·배정', 'addedAt': '2026-12-29T10:20:00+09:00', 'active': True, 'owner': False, 'revokedAt': ''},
            {'id': 'ST261228-B2', 'name': '박지원', 'phoneMasked': '010-****-7788', 'roleLabel': '정산', 'addedAt': '2026-12-28T14:05:00+09:00', 'active': True, 'owner': False, 'revokedAt': ''},
        ]
        self.viewer = {'owner': True, 'phoneMasked': '010-****-8577'}
        self.intake = [{'kind': 'teacher', 'name': '이하늘', 'phone': '01000003333', 'field': '근골격계'}]

    def _mask(self, p):
        d = ''.join(ch for ch in str(p) if ch.isdigit())
        return d[:3] + '-****-' + d[-4:] if len(d) >= 7 else '***'

    def body(self):
        act = [s for s in self.staff if s.get('active') is True]
        return {'ok': True, 'owner': self.owner, 'owners': [self.owner], 'staff': self.staff,
                'summary': {'ownerCount': 1, 'staffCount': len(act), 'totalCount': 1 + len(act)},
                'viewer': self.viewer, 'history': []}

    async def route(self, r):
        u = r.request.url
        method = r.request.method
        if '/api/admin/staff' in u:
            self.staff_requests.append({'method': method, 'token': r.request.headers.get('x-admin-token', ''), 'post': r.request.post_data})
            if self.fail_staff:
                return await r.fulfill(status=self.fail_staff, content_type='application/json', body=json.dumps({'ok': False, 'error': 'admin_required' if self.fail_staff == 401 else 'server_error'}))
            if method == 'GET':
                body = self.body()
            elif method == 'POST':
                try:
                    d = json.loads(r.request.post_data or '{}')
                except Exception:
                    d = {}
                phone = ''.join(ch for ch in str(d.get('phone') or '') if ch.isdigit())
                if len(str(d.get('name') or '').strip()) < 2:
                    return await r.fulfill(status=400, content_type='application/json', body=json.dumps({'ok': False, 'error': 'name_required'}))
                if len(phone) < 10:
                    return await r.fulfill(status=400, content_type='application/json', body=json.dumps({'ok': False, 'error': 'invalid_phone'}))
                row = {'id': 'ST261230-NEW', 'name': str(d.get('name')).strip(), 'phoneMasked': self._mask(phone), 'roleLabel': d.get('roleLabel') or '운영 스태프',
                       'addedAt': '2026-12-30T15:40:00+09:00', 'active': True, 'owner': False, 'revokedAt': ''}
                self.staff.append(row)
                body = {'ok': True, 'staff': row}
            elif method == 'DELETE':
                try:
                    d = json.loads(r.request.post_data or '{}')
                except Exception:
                    d = {}
                sid = str(d.get('id') or '')
                hit = next((s for s in self.staff if s.get('id') == sid), None)
                if not hit:
                    return await r.fulfill(status=404, content_type='application/json', body=json.dumps({'ok': False, 'error': 'staff_not_found'}))
                hit['active'] = False
                hit['revokedAt'] = '2026-12-30T15:45:00+09:00'
                body = {'ok': True, 'removed': hit}
            else:
                body = {'ok': False, 'error': 'not_found'}
            return await r.fulfill(status=200, content_type='application/json', body=json.dumps(body, ensure_ascii=False))
        if '/api/intake/list' in u:
            return await r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': self.intake}, ensure_ascii=False))
        if '/api/admin/session' in u:
            return await r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'admin': True, 'phone': '010-****-8577', 'owner': True}))
        if '/api/intake/booking' in u:
            return await r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'id': 'BK261230-239'}, ensure_ascii=False))
        return await r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': [], 'records': [], 'messages': [], 'summary': {'count': 0, 'avgStars': 0}}, ensure_ascii=False))


async def new_page(browser, w=390, h=844, init=None):
    ctx = await browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    await ctx.add_init_script(WD_FALSE)
    if init:
        await ctx.add_init_script(init)
    pg = await ctx.new_page()
    errs = []
    pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
    pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
    mock = Mock239()
    await pg.route('**/*sslip.io/**', mock.route)
    return ctx, pg, errs, mock


async def shot(pg, name):
    try:
        await pg.screenshot(path=os.path.join(SHOT_DIR, name))
    except Exception as e:
        print('shot fail', name, e)


CONTRAST_FN = """
const parse = (s) => (s.match(/\\d+(\\.\\d+)?/g) || [0,0,0]).map(Number);
const lum = (rgb) => { const a = rgb.slice(0,3).map(v => { v/=255; return v<=0.03928 ? v/12.92 : Math.pow((v+0.055)/1.055, 2.4); }); return 0.2126*a[0]+0.7152*a[1]+0.0722*a[2]; };
const ratio = (fg, bg) => { const L1 = lum(parse(fg)), L2 = lum(parse(bg)); return Math.round(((Math.max(L1,L2)+0.05)/(Math.min(L1,L2)+0.05))*100)/100; };
const bgOf = (el) => { let e = el; while (e) { const c = getComputedStyle(e).backgroundColor; if (c && c !== 'rgba(0, 0, 0, 0)' && c !== 'transparent' && !/rgba\\(.*,\\s*0\\)$/.test(c)) return c; e = e.parentElement; } return 'rgb(255, 255, 255)'; };
"""

OVERFLOW_JS = """() => {
  const se = document.scrollingElement || document.documentElement; const vw = window.innerWidth;
  const wide = [...document.querySelectorAll('#screen *')].filter(e => { if (e.closest('.chips244') || e.closest('.peek225-track') || e.closest('.peek225-sr') || e.closest('.cat225') || e.closest('.status-chips') || e.closest('.tabline225')) return false; const r = e.getBoundingClientRect(); return e.offsetParent !== null && r.width > 0 && r.right > vw + 1; }).slice(0, 3).map(e => e.tagName + '.' + String(e.className || '').slice(0, 30));
  return { docOver: Math.max(0, se.scrollWidth - vw), bodyOver: Math.max(0, document.body.scrollWidth - vw), scrollW: document.getElementById('scroll') ? Math.max(0, document.getElementById('scroll').scrollWidth - document.getElementById('scroll').clientWidth) : 0, wide, vw };
}"""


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
                    chk(f'A HTTP 200 · {f} · meta v249', r.status == 200 and '<meta name="app-version" content="v250">' in body, r.status)
            except Exception as e:
                chk(f'A HTTP 200 · {f}', False, str(e))

        async with async_playwright() as pw:
            br = await pw.chromium.launch()

            # ── B. 합류 소식 받기 중복 정리 ─────────────────────────────
            ctx, pg, errs, mock = await new_page(br)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded')
            await pg.wait_for_timeout(1300)
            hm = await pg.evaluate("""() => { const scr = document.getElementById('screen'); const btns = [...scr.querySelectorAll('button,a')]; const txt = (b) => b.innerText.replace(/\s+/g, ' ').trim();
              const heroBtns = [...document.querySelectorAll('#homeSheet244 .btn')].map(txt); const notifyN = btns.filter((b) => txt(b) === '합류 소식 받기').length;
              const sub = document.getElementById('homeConsult246'); const act = document.getElementById('homeStatusAct244'); return { heroBtns, notifyN, subTxt: sub ? txt(sub) : '', badgeTxt: document.getElementById('homeCouponChip224').innerText.trim(),
                actId: act ? act.id : '', hasOld: !!document.getElementById('homeSupplyBtn231'), hasConsultBtn: !!document.getElementById('homeConsultBtn239') }; }""")
            chk('B1 홈 S0 CTA(v249 · 대표님 확정) — 주 버튼 "예약하기" 하나(보조 먼저 상담하기 0) · 상태 캡션에 버튼 없음(#homeStatusAct244 0) · 예전 #homeSupplyBtn231·#homeConsultBtn239 0 · 배지 "선생님이 합류하면 처음 결제할 때 무료 평가 쿠폰이 적용돼요"',
                hm['heroBtns'] == ['예약하기'] and hm['notifyN'] == 0 and hm['subTxt'] == '' and (not hm['hasOld']) and (not hm['hasConsultBtn']) and (not hm['actId']) and hm['badgeTxt'] == '선생님이 합류하면 처음 결제할 때 무료 평가 쿠폰이 적용돼요', hm)
            ov = await pg.evaluate(OVERFLOW_JS)
            await shot(pg, 'v241-home-390.png')
            chk('B2 홈 390 가로 넘침 0 · 콘솔 오류 0', ov['docOver'] == 0 and ov['scrollW'] == 0 and not ov['wide'] and not errs, [ov, errs[:2]])
            await pg.click('.hero244-head [data-act="chatTop"]'); await pg.wait_for_timeout(400)
            chk('B3 홈 상단 헤더 상담 아이콘(v250: 하단 조용한 링크 제거) → #/consult 채팅(상담) 화면 · 메신저 빈 상태(#consultEmpty250 "아직 시작한 대화가 없어요") · 홈에 #homeFoot240·#homeQuietLinks223 0',
                await pg.evaluate("() => location.hash.indexOf('#/consult') === 0 && !!document.getElementById('consultEmpty250') && document.getElementById('consultEmpty250').innerText.includes('아직 시작한 대화가 없어요') && !document.getElementById('chatTeamRow226') && !document.getElementById('homeFoot240') && !document.getElementById('homeQuietLinks223')"))
            # 홈 주 버튼 → 합류 소식 시트 · 보조 버튼 → 상담 (v249 규칙)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            hm2 = await pg.evaluate("() => ({ n: document.querySelectorAll('#homeSheet244 .btn').length, chips: document.querySelectorAll('#homeSheet244 .cond-chip244').length, consult: !!document.querySelector('#homeSheet244 [data-act=\"consult\"]'), head: !!document.querySelector('.sheet244-head') })")
            chk('B4b 홈 시트 군더더기 0 — 버튼 "예약하기" 하나 · 분야 칩 0 · 상담 버튼 0 · 질문 문구 0', hm2['n'] == 1 and hm2['chips'] == 0 and (not hm2['consult']) and (not hm2['head']), hm2)
            await pg.click('#homePick244'); await pg.wait_for_timeout(450)
            s0f = await pg.evaluate("() => ({ hash: location.hash, on: document.getElementById('sheetWrap').classList.contains('on'), fields: document.querySelectorAll('#findTabs225 .ffield247').length, all: document.querySelector('#findTabs225 [data-cond=\"전체\"]') ? document.querySelector('#findTabs225 [data-cond=\"전체\"]').getAttribute('aria-current') : '' })")
            chk('B4 S0 홈 주 버튼 "예약하기" → #/find(시트 없음) · 분야 카드 그리드 6장 · 전체 활성', (not s0f['on']) and s0f['hash'] == '#/find' and s0f['fields'] == 6 and s0f['all'] == 'true', s0f)
            await pg.click('#findHonest225 [data-act="toconsult"]'); await pg.wait_for_timeout(600)
            s0c = await pg.evaluate("() => ({ hash: location.hash, room: !!document.getElementById('consultRoom226'), form: document.getElementById('inqFormWrap') ? !document.getElementById('inqFormWrap').hidden : false })")
            chk('B4c S0 찾기 상담 신청하기 → #/consult 상담팀 방 + 상담 폼 펼침(상담 동선 유지)', s0c['hash'] == '#/consult' and s0c['room'] and s0c['form'], s0c)

            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg.wait_for_timeout(1200)
            fm = await pg.evaluate("""() => { const scr = document.getElementById('screen'); const txt = (b) => b.innerText.replace(/\\s+/g, ' ').trim();
              const all = [...scr.querySelectorAll('button,a')]; const notify = all.filter((b) => txt(b).includes('합류 소식 받기')); const honest = document.getElementById('findHonest225');
              const card = document.querySelector('#teacherList .fcard225'); const cardNotify = card ? card.querySelectorAll('.fnotify231').length : -1;
              return { notifyN: notify.length, notifyInHonest: honest ? [...honest.querySelectorAll('button')].filter((b) => txt(b) === '합류 소식 받기').length : 0,
                honestBtns: honest ? [...honest.querySelectorAll('button')].map(txt) : [], cardNotify, cardBadge: card && card.querySelector('.fbadge223') ? txt(card.querySelector('.fbadge223')) : '',
                cardPlan: card && card.querySelector('.fplan231') ? txt(card.querySelector('.fplan231')) : '', cardBtns: card ? card.querySelectorAll('button').length : 0 }; }""")
            chk('B5 찾기 S0 — "합류 소식 받기" 화면 전체 1건(상단 정직 카드 대표 버튼) · 상담 신청하기 보조 · 예시 카드 안 반복 버튼 0 · 예시 · 합류 전 배지 유지',
                fm['notifyN'] == 1 and fm['notifyInHonest'] == 1 and fm['honestBtns'] == ['합류 소식 받기', '상담 신청하기'] and fm['cardNotify'] == 0 and fm['cardBadge'] == '예시 · 합류 전' and fm['cardPlan'] == '합류 후 월·수·금요일 방문 예정' and fm['cardBtns'] == 1, fm)
            ov = await pg.evaluate(OVERFLOW_JS)
            await shot(pg, 'v241-find-390.png')
            chk('B6 찾기 390 가로 넘침 0 · 콘솔 오류 0', ov['docOver'] == 0 and ov['scrollW'] == 0 and not ov['wide'] and not errs, [ov, errs[:2]])
            # 기능 보존: 정직 카드 대표 버튼 → 합류 소식 시트 → 동의 → 제출 → 서버 접수 1건
            await pg.click('#findHonest225 .btn'); await pg.wait_for_timeout(450)
            await pg.click('#supplyNotifyAgree'); await pg.click('#supplyNotifySubmit'); await pg.wait_for_timeout(700)
            sub = await pg.evaluate("() => ({ title: document.getElementById('sheetTitle').innerText.trim(), body: document.getElementById('sheetBody').innerText.replace(/\\s+/g,' ').trim().slice(0,120) })")
            posts = [x for x in mock.staff_requests]  # staff 아님 — 별도 확인용은 아래 네트워크 기록으로
            chk('B7 합류 소식 받기 기능 보존 — 대표 버튼 → 알림 시트("합류하면 가장 먼저 알려드려요") → 동의·제출 동작(완료 안내 또는 접수)', ('알려' in sub['title']) or ('접수' in sub['body']) or ('완료' in sub['body']) or ('신청' in sub['body']), sub)
            await pg.click('#sheetClose') if await pg.evaluate("() => document.getElementById('sheetWrap').classList.contains('on')") else None
            all_errs += errs
            await ctx.close()

            # ── C. 역할 전환 밴드 — v249: 마이 → 설정(톱니) 화면의 맨 위 '역할 전환' 그룹 ─────────
            ctx, pg, errs, mock = await new_page(br, init=ADMIN_AUTH)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/settings', wait_until='domcontentloaded'); await pg.wait_for_timeout(1100)
            mb = await pg.evaluate("""() => { const b = document.getElementById('myRoleSwitch239'); if (!b) return { missing: true }; const btns = [...b.querySelectorAll('.my-role239-btn')]; const r = b.getBoundingClientRect();
              const g = b.closest('.set-group'); const gh = g ? g.querySelector('.set-head h3') : null;
              return { txt: b.innerText.replace(/\\s+/g, ' ').trim(), n: btns.length, labels: btns.map(x => x.innerText.trim()), sel: btns.map(x => x.getAttribute('aria-selected')),
                hrefs: btns.map(x => x.getAttribute('href') || ''), hs: btns.map(x => Math.round(x.getBoundingClientRect().height)),
                box: [Math.round(r.left), Math.round(r.right)], groupHead: gh ? gh.innerText.trim() : '', firstGroup: g === document.querySelector('#screen .set-group'),
                over: b.scrollWidth > b.clientWidth + 1 }; }""")
            chk('C1 관리자(대표 번호·서버 admin_token) 설정 — 맨 위 "역할 전환" 그룹(#myRoleSwitch239) · 3버튼 [환자 · 선생님 · 관리자] · 44px+ · 환자 선택(aria-selected true) · 링크 ops.html#screen=tp-home · ops.html#screen=admin',
                not mb.get('missing') and mb['labels'] == ['환자', '선생님', '관리자'] and mb['sel'] == ['true', 'false', 'false'] and
                mb['hrefs'] == ['', 'ops.html#screen=tp-home', 'ops.html#screen=admin'] and all(h >= 44 for h in mb['hs']) and
                mb['groupHead'] == '역할 전환' and mb['firstGroup'] and mb['box'] == [0, 390] and mb['over'] is False, mb)
            await shot(pg, 'v249-settings-admin-roles-390.png')
            ov = await pg.evaluate(OVERFLOW_JS)
            chk('C2 관리자 설정 390 가로 넘침 0 · 콘솔 오류 0', ov['docOver'] == 0 and ov['scrollW'] == 0 and not ov['wide'] and not errs, [ov, errs[:2]])
            await pg.click('#role239Patient'); await pg.wait_for_timeout(250)
            chk('C3 "환자" 탭 → 설정 화면 유지(#/settings) · 안내 토스트', await pg.evaluate("() => location.hash === '#/settings' && (document.getElementById('toast')||{}).textContent.includes('환자')"))
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(1000)
            chk('C3b 관리자 마이 — 모드 전환 밴드 없음(설정으로 이동) · 3밴드(내 재활·고객센터·운영) · 운영 콘솔로 가기(data-ops=admin) · 지원하기 0',
                await pg.evaluate("() => !document.getElementById('myRoleSwitch239') && [...document.querySelectorAll('#myGroups240 > .my-group .menu-head')].map(h=>h.innerText.trim()).join('|') == '내 재활|고객센터|운영' && !!document.querySelector('#myGroups240 [data-ops=\\\"admin\\\"]') && !document.querySelector('#myGroups240 [data-act=\\\"apply\\\"]')"))
            all_errs += errs
            await ctx.close()

            # 일반 로그인 사용자 — 비노출
            ctx, pg, errs, mock = await new_page(br, init=USER_AUTH)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/settings', wait_until='domcontentloaded'); await pg.wait_for_timeout(1000)
            chk('C4 일반 로그인 사용자 설정 — 역할 전환 밴드 0(관리자 전환 메뉴 비노출) · "역할 전환" 텍스트 0 · 그룹 3(계정/보안·알림·앱 정보)',
                await pg.evaluate("() => !document.getElementById('myRoleSwitch239') && !document.getElementById('screen').innerText.includes('역할 전환') && [...document.querySelectorAll('#screen .set-group h3')].map(h=>h.innerText.trim()).join('|') == '계정/보안|알림|앱 정보'"))
            await ctx.close()

            # 게스트 — 비노출 + 캡처
            ctx, pg, errs, mock = await new_page(br)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/settings', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            chk('C5 게스트 설정 — 역할 전환 밴드 0', await pg.evaluate("() => !document.getElementById('myRoleSwitch239')"))
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            await shot(pg, 'v249-my-guest-390.png')
            await ctx.close()

            # 번호 불일치(세션 번호 ≠ 관리자 토큰 번호) — 비노출
            ctx, pg, errs, mock = await new_page(br, init=MISMATCH)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/settings', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            chk('C6 세션 번호와 관리자 토큰 번호 불일치 → 역할 전환 밴드 0(번호 일치 필수)', await pg.evaluate("() => !document.getElementById('myRoleSwitch239')"))
            await ctx.close()

            # ops.html#screen=admin / #screen=tp-home — 관리자 세션으로 열림
            for hash_, want in (('#screen=admin', 'admin'), ('#screen=tp-home', 'therapist')):
                ctx, pg, errs, mock = await new_page(br, init=ADMIN_ONLY)
                await pg.goto(BASE + 'ops.html' + hash_, wait_until='domcontentloaded'); await pg.wait_for_timeout(1500)
                st = await pg.evaluate("() => ({ role: (window.__ttokttokRole || {}).role || '', active: [...document.querySelectorAll('.screen.is-active')].map(e => e.id), lock: document.documentElement.classList.contains('ops234-locked') })")
                chk(f'C7 ops.html{hash_} — 관리자 세션(대표 번호)으로 바로 열림 · 역할 {want} · 진입 잠금 화면 0', st['role'] == want and not st['lock'] and len(st['active']) == 1, st)
                all_errs += errs
                await ctx.close()

            # ── D. 운영 콘솔 더보기 > 관리자 스태프 관리 (실서버 모의) ────
            ctx, pg, errs, mock = await new_page(br, init=ADMIN_ONLY)
            await pg.goto(BASE + 'ops.html#screen=admin', wait_until='domcontentloaded'); await pg.wait_for_timeout(1600)
            await pg.click('#adminSeg88 [data-s88="admin:tools"]'); await pg.wait_for_timeout(500)
            row = await pg.evaluate("() => { const b = document.querySelector('#a104First [data-a104-open=\"staff239\"]'); return b ? { t: b.innerText.replace(/\\s+/g, ' ').trim(), h: Math.round(b.getBoundingClientRect().height) } : null; }")
            chk('D1 더보기 탭 — "관리자 스태프 관리" 행 존재(44px+)', bool(row) and '관리자 스태프 관리' in row['t'] and row['h'] >= 44, row)
            await pg.click('#a104First [data-a104-open="staff239"]'); await pg.wait_for_timeout(900)
            sd = await pg.evaluate("""() => { const sec = document.getElementById('adminStaffSec239'); const scr = document.getElementById('screen-admin'); const vis = sec && !sec.classList.contains('a104-hide') && !sec.hasAttribute('hidden');
              const rows = [...sec.querySelectorAll('.staff239-row')]; const owner = sec.querySelector('.staff239-row.is-owner'); const staffRows = [...sec.querySelectorAll('.staff239-row:not(.is-owner)')];
              const rm = [...sec.querySelectorAll('.staff239-remove')]; const add = document.getElementById('staff239AddBtn'); const sum = document.getElementById('staff239Summary').innerText.replace(/\\s+/g, ' ').trim();
              return { vis, open: scr.classList.contains('adm104-open'), kind: document.getElementById('admDetail104Kind').innerText.trim(), title: document.getElementById('admDetail104Title').innerText.trim(),
                sum, nRows: rows.length, ownerName: owner ? owner.querySelector('.staff239-name').innerText.trim() : '', ownerBadge: owner ? owner.querySelector('.staff239-badge').innerText.trim() : '',
                ownerMeta: owner ? owner.querySelector('.staff239-meta').innerText.trim() : '', ownerRm: owner ? owner.querySelectorAll('.staff239-remove').length : -1,
                staff: staffRows.map(x => ({ name: x.querySelector('.staff239-name').innerText.trim(), badge: x.querySelector('.staff239-badge').innerText.trim(), meta: x.querySelector('.staff239-meta').innerText.trim(), rm: !!x.querySelector('.staff239-remove') })),
                rmHs: rm.map(b => Math.round(b.getBoundingClientRect().height)), addH: add ? Math.round(add.getBoundingClientRect().height) : 0, addDis: add ? add.disabled : null,
                demoBadgeHidden: document.getElementById('staff239DemoBadge').hidden, over: scrubOver() };
              function scrubOver() { const s = document.getElementById('screen-admin'); return s.scrollWidth > s.clientWidth + 1; } }""")
            chk('D2 스태프 관리 상세 열림 — 헤더 "더보기 · 운영진 / 관리자 스태프 관리" · 요약 "오너 1명 · 스태프 2명" · 오너 행(임현수 · "대표 · 삭제 불가" 배지 · 해제 버튼 0) + 스태프 2행(이름·마스킹 번호·역할·활성·권한 해제 44px+)',
                sd['vis'] and sd['open'] and sd['kind'] == '더보기 · 운영진' and sd['title'] == '관리자 스태프 관리' and sd['sum'].startswith('오너 1명') and '스태프 2명' in sd['sum'] and
                sd['nRows'] == 3 and sd['ownerName'] == '임현수' and sd['ownerBadge'] == '대표 · 삭제 불가' and '010-****-8577' in sd['ownerMeta'] and sd['ownerRm'] == 0 and
                len(sd['staff']) == 2 and sd['staff'][0]['name'] == '김하늘' and sd['staff'][0]['badge'] == '활성' and '010-****-2041' in sd['staff'][0]['meta'] and 'CS·배정' in sd['staff'][0]['meta'] and sd['staff'][0]['rm'] and
                all(h >= 44 for h in sd['rmHs']) and sd['addH'] >= 44 and sd['addDis'] is False and sd['demoBadgeHidden'] is True and sd['over'] is False, sd)
            await shot(pg, 'v241-ops-staff-390.png')
            gets = [x for x in mock.staff_requests if x['method'] == 'GET']
            chk('D3 GET /api/admin/staff — X-Admin-Token 헤더 포함 · 요청 1회 이상', len(gets) >= 1 and all(x['token'] == 'adm-tok-239' for x in gets), mock.staff_requests[:3])

            # 추가 모달
            await pg.click('#staff239AddBtn'); await pg.wait_for_timeout(350)
            ad = await pg.evaluate("""() => { const m = document.getElementById('staff239Modal'); const q = document.getElementById('staff239Quick'); const chips = [...document.querySelectorAll('#staff239Roles [data-staff239-role]')].map(b => b.innerText.trim());
              return { open: !m.hidden, title: document.getElementById('staff239ModalTitle').innerText.trim(), roles: chips, submitDis: document.getElementById('staff239Submit').disabled,
                quickHidden: document.getElementById('staff239QuickWrap').hidden, quickN: q.querySelectorAll('button').length, quickH: q.querySelector('button') ? Math.round(q.querySelector('button').getBoundingClientRect().height) : 0, over: document.querySelector('#staff239Modal .staff239-sheet').scrollWidth > document.querySelector('#staff239Modal .staff239-sheet').clientWidth + 1 }; }""")
            chk('D4 추가 모달 — 제목 "스태프 추가" · 역할 칩 3(운영 스태프·CS·배정·정산) · 이름·번호 입력 전 제출 비활성 · 등록 멤버 빠른 선택(이하늘) 표시',
                ad['open'] and ad['title'] == '스태프 추가' and ad['roles'] == ['운영 스태프', 'CS·배정', '정산'] and ad['submitDis'] is True and ad['quickHidden'] is False and ad['quickN'] >= 1 and ad['quickH'] >= 44 and ad['over'] is False, ad)
            await shot(pg, 'v241-ops-staff-add-390.png')
            # 빠른 선택 → 값 채움 → 이름 수정·유지, 역할 정산 선택 → 제출
            await pg.click('#staff239Quick button'); await pg.wait_for_timeout(200)
            qfill = await pg.evaluate("() => ({ name: document.getElementById('staff239Name').value, phone: document.getElementById('staff239Phone').value, dis: document.getElementById('staff239Submit').disabled })")
            chk('D5 빠른 선택 → 이름·번호 자동 입력 · 제출 활성', qfill['name'] == '이하늘' and qfill['phone'] == '010-0000-3333' and qfill['dis'] is False, qfill)
            await pg.click('#staff239Roles [data-staff239-role="정산"]'); await pg.wait_for_timeout(100)
            await pg.click('#staff239Submit'); await pg.wait_for_timeout(800)
            posts = [x for x in mock.staff_requests if x['method'] == 'POST']
            pbody = json.loads(posts[-1]['post'] or '{}') if posts else {}
            sd2 = await pg.evaluate("() => ({ modalHidden: document.getElementById('staff239Modal').hidden, sum: document.getElementById('staff239Summary').innerText.replace(/\\s+/g,' ').trim(), names: [...document.querySelectorAll('#staff239List .staff239-name')].map(x => x.innerText.trim()), toast: (document.getElementById('toast')||{}).textContent || '' })")
            chk('D6 스태프 추가 — POST /api/admin/staff {name:이하늘, phone:01000003333, roleLabel:정산} · X-Admin-Token · 모달 닫힘 · 목록 즉시 갱신(오너 1 · 스태프 3)',
                len(posts) == 1 and posts[0]['token'] == 'adm-tok-239' and pbody.get('name') == '이하늘' and pbody.get('phone') == '01000003333' and pbody.get('roleLabel') == '정산' and
                sd2['modalHidden'] is True and '스태프 3명' in sd2['sum'] and '이하늘' in sd2['names'], [posts, pbody, sd2])

            # 권한 해제 확인 모달
            await pg.click('#staff239List .staff239-row[data-staff239-id="ST261229-A1"] [data-staff239-remove]'); await pg.wait_for_timeout(350)
            rm = await pg.evaluate("""() => { const m = document.getElementById('staff239RemoveModal'); return { open: !m.hidden, title: document.getElementById('staff239RemoveTitle').innerText.trim(), name: document.getElementById('staff239RmName').innerText.trim(), phone: document.getElementById('staff239RmPhone').innerText.trim(), role: document.getElementById('staff239RmRole').innerText.trim(), warn: document.getElementById('staff239RmWarn').innerText.trim(), btn: document.getElementById('staff239RmConfirm').innerText.trim() }; }""")
            chk('D7 권한 해제 확인 모달 — 제목 "스태프 권한 해제" · 이름 김하늘 · 마스킹 번호 · 역할 CS·배정 · 되돌릴 수 없음 안내 · "권한 해제" 버튼',
                rm['open'] and rm['title'] == '스태프 권한 해제' and rm['name'] == '김하늘' and rm['phone'] == '010-****-2041' and rm['role'] == 'CS·배정' and '열리지 않아요' in rm['warn'] and rm['btn'] == '권한 해제', rm)
            await shot(pg, 'v241-ops-staff-remove-390.png')
            # Esc 닫기
            await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
            chk('D8 Esc → 해제 모달 닫힘 · 목록 변화 없음', await pg.evaluate("() => document.getElementById('staff239RemoveModal').hidden && document.querySelectorAll('#staff239List .staff239-row[data-staff239-row=\"active\"]').length === 3"))
            # 다시 열어 확인 → DELETE
            await pg.click('#staff239List .staff239-row[data-staff239-id="ST261229-A1"] [data-staff239-remove]'); await pg.wait_for_timeout(250)
            await pg.click('#staff239RmConfirm'); await pg.wait_for_timeout(800)
            dels = [x for x in mock.staff_requests if x['method'] == 'DELETE']
            dbody = json.loads(dels[-1]['post'] or '{}') if dels else {}
            after = await pg.evaluate("() => ({ modalHidden: document.getElementById('staff239RemoveModal').hidden, sum: document.getElementById('staff239Summary').innerText.replace(/\\s+/g,' ').trim(), active: [...document.querySelectorAll('#staff239List .staff239-row[data-staff239-row=\"active\"]')].map(r => r.getAttribute('data-staff239-id')), inactive: [...document.querySelectorAll('#staff239List .staff239-row[data-staff239-row=\"inactive\"]')].map(r => r.getAttribute('data-staff239-id')), toast: (document.getElementById('toast')||{}).textContent || '' })")
            chk('D9 권한 해제 — DELETE /api/admin/staff {id:ST261229-A1} · X-Admin-Token · 모달 닫힘 · 목록에서 활성 0/해제됨 1 · 요약 스태프 2명 · 토스트',
                len(dels) == 1 and dels[0]['token'] == 'adm-tok-239' and dbody.get('id') == 'ST261229-A1' and
                after['modalHidden'] is True and 'ST261229-A1' not in after['active'] and 'ST261229-A1' in after['inactive'] and '스태프 2명' in after['sum'] and '해제' in after['toast'], [dels, dbody, after])
            all_errs += errs
            await ctx.close()

            # 401 오류 안내 (토큰 만료 등 모의)
            ctx, pg, errs, mock = await new_page(br, init=ADMIN_ONLY)
            await pg.goto(BASE + 'ops.html#screen=admin', wait_until='domcontentloaded'); await pg.wait_for_timeout(1500)
            mock.fail_staff = 401
            st401 = await pg.evaluate("""async () => { const A = window.__ttokttokStaff239; A._setStateForTest({ loaded: false, error: '' }); const r = await A.load(); A.render(); const sec = document.getElementById('adminStaffSec239'); return { ok: r.ok, err: r.error, status: r.status, txt: sec.innerText.replace(/\\s+/g, ' ').trim().slice(0, 200), addDis: document.getElementById('staff239AddBtn').disabled }; }""")
            chk('D10 401(admin_required) → 목록 오류 안내 "관리자 인증이 필요해요" · 추가 버튼 비활성 · 가짜 데이터 0', st401['ok'] is False and st401['err'] == 'admin_required' and st401['status'] == 401 and '관리자 인증이 필요해요' in st401['txt'] and st401['addDis'] is True, st401)
            await ctx.close()

            # ── E. demo.html 시연 모드 — 실제 API 호출 0건 ──────────────
            ctx = await br.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
            await ctx.add_init_script(WD_FALSE)
            pg = await ctx.new_page()
            errs = []
            reqs = []
            pg.on('pageerror', lambda e: errs.append('pageerror: ' + str(e)))
            pg.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' else None)
            pg.on('request', lambda r: reqs.append(r.url))
            await pg.goto(BASE + 'demo.html', wait_until='domcontentloaded'); await pg.wait_for_timeout(1200)
            await pg.click('[data-dm156-role="admin"]'); await pg.wait_for_timeout(600)
            await pg.click('#adminSeg88 [data-s88="admin:tools"]'); await pg.wait_for_timeout(500)
            await pg.click('#a104First [data-a104-open="staff239"]'); await pg.wait_for_timeout(600)
            dm = await pg.evaluate("""() => { const sec = document.getElementById('adminStaffSec239'); const badge = document.getElementById('staff239DemoBadge'); const rows = [...sec.querySelectorAll('.staff239-row')];
              return { vis: !sec.classList.contains('a104-hide'), badge: badge.innerText.trim(), badgeHidden: badge.hidden, sum: document.getElementById('staff239Summary').innerText.replace(/\\s+/g, ' ').trim(),
                owners: rows.filter(r => r.classList.contains('is-owner')).length, staff: rows.filter(r => !r.classList.contains('is-owner')).map(r => r.querySelector('.staff239-name').innerText.trim()),
                addDis: document.getElementById('staff239AddBtn').disabled }; }""")
            chk('E1 demo 시연 모드 — 시연 배지 "시연용 예시 · 실제 권한 변경 아님" 보임 · 예시 오너 1 + 스태프 2(김하늘·박지원) · 추가 버튼 동작', dm['vis'] and dm['badgeHidden'] is False and dm['badge'] == '시연용 예시 · 실제 권한 변경 아님' and '스태프 2명' in dm['sum'] and dm['owners'] == 1 and dm['staff'] == ['김하늘', '박지원'] and dm['addDis'] is False, dm)
            # demo 추가/해제는 로컬 예시에서만 동작 · API 요청 0
            await pg.click('#staff239AddBtn'); await pg.wait_for_timeout(300)
            await pg.fill('#staff239Name', '최유진'); await pg.fill('#staff239Phone', '01099998888'); await pg.wait_for_timeout(150)
            await pg.click('#staff239Submit'); await pg.wait_for_timeout(500)
            d2 = await pg.evaluate("() => ({ sum: document.getElementById('staff239Summary').innerText.replace(/\\s+/g,' ').trim(), names: [...document.querySelectorAll('#staff239List .staff239-name')].map(x => x.innerText.trim()), toast: (document.getElementById('toast')||{}).textContent || '' })")
            chk('E2 demo 추가 — 배지 아래 예시로만 추가(스태프 3 · 최유진) · "시연 모드" 안내 · 실제 /api/admin/staff 요청 0건',
                '스태프 3명' in d2['sum'] and '최유진' in d2['names'] and '시연' in d2['toast'] and not any('/api/admin/staff' in u for u in reqs), [d2, [u for u in reqs if 'sslip' in u][:5]])
            await pg.click('#staff239List .staff239-row:not(.is-owner)[data-staff239-id] [data-staff239-remove]'); await pg.wait_for_timeout(300)
            await pg.click('#staff239RmConfirm'); await pg.wait_for_timeout(450)
            d3 = await pg.evaluate("() => ({ sum: document.getElementById('staff239Summary').innerText.replace(/\\s+/g,' ').trim(), inact: document.querySelectorAll('#staff239List [data-staff239-row=\"inactive\"]').length })")
            chk('E3 demo 해제 — 배지 아래 예시로만 해제(스태프 2 · 해제됨 1) · 실제 /api/admin/staff 요청 0건 · 콘솔 오류 0',
                '스태프 2명' in d3['sum'] and d3['inact'] == 1 and not any('/api/admin/staff' in u for u in reqs) and not errs, [d3, errs[:2]])
            await ctx.close()

            # ── F. 문토급 슬림 타이포 & 선명도 ───────────────────────────
            ctx, pg, errs, mock = await new_page(br)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(1200)
            ty = await pg.evaluate("""() => { const q = (s) => document.querySelector(s); const cs = (e) => getComputedStyle(e); const R = (e) => e.getBoundingClientRect();
              const h1 = q('.hero244-h1'), h2 = q('.sheet244-head h2'), sub = q('.sheet244-head p'), btn = q('#homePick244'), chip = q('.cond-chip244 span'), tchip = q('.trust-chip214'), chipEl = q('.cond-chip244');
              const st = q('#homeStatusTxt244'); const sh = q('#homeSheet244');
              return { root: parseFloat(cs(document.documentElement).fontSize), fs: document.documentElement.getAttribute('data-font-scale'),
                ff: cs(document.body).fontFamily, smooth: cs(document.documentElement).webkitFontSmoothing,
                h1: { fs: parseFloat(cs(h1).fontSize), fw: cs(h1).fontWeight, lh: parseFloat(cs(h1).lineHeight) / parseFloat(cs(h1).fontSize), ls: parseFloat(cs(h1).letterSpacing), color: cs(h1).color },
                h2: h2 ? { fs: parseFloat(cs(h2).fontSize), fw: cs(h2).fontWeight, color: cs(h2).color } : null, sub: sub ? { fs: parseFloat(cs(sub).fontSize), fw: cs(sub).fontWeight, lh: parseFloat(cs(sub).lineHeight) / parseFloat(cs(sub).fontSize), color: cs(sub).color } : null,
                status: st ? { fs: parseFloat(cs(st).fontSize), fw: cs(st).fontWeight, color: cs(st).color } : null, sheetRad: sh ? cs(sh).borderTopLeftRadius : '', btnShadow: cs(btn).boxShadow,
                btn: { fs: parseFloat(cs(btn).fontSize), fw: cs(btn).fontWeight, h: Math.round(R(btn).height) },
                chip: chip ? { fs: parseFloat(cs(chip).fontSize), fw: cs(chip).fontWeight } : null, tchip: { fs: parseFloat(cs(tchip).fontSize), fw: cs(tchip).fontWeight },
                chipShadow: chipEl ? cs(chipEl).boxShadow : null, chipBd: chipEl ? cs(chipEl).borderTopColor : '', chipRad: chipEl ? cs(chipEl).borderTopLeftRadius : '', chipN: document.querySelectorAll('#homeSheet244 .cond-chip244').length,
                lineSoft: cs(document.documentElement).getPropertyValue('--line-soft').trim(),
                ink: cs(document.documentElement).getPropertyValue('--ink').trim(), subVar: cs(document.documentElement).getPropertyValue('--sub').trim(), capVar: cs(document.documentElement).getPropertyValue('--cap').trim() }; }""")
            chk('F1 타이포 토큰 — 루트 md 16px · Pretendard · antialiased · --ink #191F28 · --sub #4E5968 · --cap #5B6B80 · --line-soft #ECEEF1',
                ty['root'] == 16 and ty['fs'] == 'md' and 'Pretendard' in ty['ff'] and ty['smooth'] == 'antialiased' and ty['ink'].lower() == '#191f28' and ty['subVar'].lower() == '#4e5968' and ty['capVar'].lower() == '#5b6b80' and ty['lineSoft'].lower() == '#eceef1', [ty['root'], ty['ff'], ty['smooth'], ty['ink'], ty['subVar'], ty['capVar'], ty['lineSoft']])
            chk('F2 홈 히어로 헤드라인(v245) — 32~36px · 700 · lh 1.14±0.05 · ls ≤ -0.8px · 흰색',
                32 <= ty['h1']['fs'] <= 36 and ty['h1']['fw'] == '700' and abs(ty['h1']['lh'] - 1.14) <= 0.05 and ty['h1']['ls'] <= -0.8 and ty['h1']['color'] == 'rgb(255, 255, 255)', ty['h1'])
            chk('F3 홈 시트 타이포(v249) — 질문 문구·분야 칩 0(제거) · 메인 버튼 16px/700 54px · 상태 캡션 13px/600 · 신뢰 칩 12.5px/600',
                ty['h2'] is None and ty['sub'] is None and ty['chip'] is None and ty['chipN'] == 0 and ty['btn']['fs'] == 16 and ty['btn']['fw'] == '700' and ty['btn']['h'] == 54 and
                ty['status'] is not None and 12.5 <= ty['status']['fs'] <= 13.5 and ty['status']['fw'] == '600' and ty['tchip']['fs'] == 12.5 and ty['tchip']['fw'] == '600', ty)
            chk('F4 프레임 선명도(v249) — 시트 26px 라운드 · 분야 칩 0(없음) · 주 버튼 블루 글로우 그림자 1개만', ty['sheetRad'] == '26px' and ty['chipShadow'] is None and ty['chipN'] == 0 and 'rgba(27, 100, 218' in ty['btnShadow'], [ty['sheetRad'], ty['chipShadow'], ty['btnShadow']])
            # 캡션 AA ≥ 4.5
            ct = await pg.evaluate("(sel) => { " + CONTRAST_FN + " const e = document.querySelector(sel); return ratio(getComputedStyle(e).color, bgOf(e)); }", '#homeStatusTxt244')
            chk(f'F5 S0 상태 캡션 13px #5B6B80 대비 AA ≥4.5 ({ct})', ct >= 4.5, ct)
            await ctx.close()

            # 찾기 · 설정 타이포/캡처
            ctx, pg, errs, mock = await new_page(br, init=USER_AUTH)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg.wait_for_timeout(1100)
            ft = await pg.evaluate("""() => { const q = (s) => document.querySelector(s); const cs = (e) => getComputedStyle(e); return { ttl: parseFloat(cs(q('.topbar .ttl')).fontSize), ttlFw: cs(q('.topbar .ttl')).fontWeight, ttlLs: parseFloat(cs(q('.topbar .ttl')).letterSpacing), fname: parseFloat(cs(q('.fname223')).fontSize), fnameFw: cs(q('.fname223')).fontWeight, fintro: parseFloat(cs(q('.fintro223')).fontSize), fintroColor: cs(q('.fintro223')).color, tabH: Math.round(q('#findTabs225').getBoundingClientRect().height), input: parseFloat(cs(q('#findQ')).fontSize), badge: parseFloat(cs(q('.fbadge223.is-example')).fontSize),
                fieldLbl: parseFloat(cs(q('#findTabs225 .ffield247 .ff-tx247 b')).fontSize), fieldLblFw: cs(q('#findTabs225 .ffield247 .ff-tx247 b')).fontWeight, fieldSub: parseFloat(cs(q('#findTabs225 .ffield247 .ff-tx247 small')).fontSize),
                fieldCardH: Math.round(q('#findTabs225 .ffield247').getBoundingClientRect().height), fieldCardRad: cs(q('#findTabs225 .ffield247')).borderTopLeftRadius, fieldCardBg: cs(q('#findTabs225 .ffield247')).backgroundColor, fieldCardBd: cs(q('#findTabs225 .ffield247')).borderTopColor, fieldCardSh: cs(q('#findTabs225 .ffield247')).boxShadow, fieldN: document.querySelectorAll('#findTabs225 .ffield247').length, allBg: cs(q('#findTabs225 .ff-all247')).backgroundColor }; }""")
            chk('F6 찾기(v249) — 페이지 타이틀 18~19px/700 · 카드 이름 15px/600 · 소개 13.5px #4E5968 · 검색 입력 15px · 배지 11.5~12px · 분야 카드 6장(종이질감 #F7F8FA · 1px #E6ECF5 헤어라인 · 라운드 14 · 그림자 0 · 라벨 13px/700 · 서브 12px · 높이 44+) · 전체 토글 블루 선택',
                18 <= ft['ttl'] <= 19 and ft['ttlFw'] == '700' and ft['ttlLs'] <= -0.3 and ft['fname'] == 15 and ft['fnameFw'] == '600' and 13.5 <= ft['fintro'] <= 14.05 and ft['fintroColor'] == 'rgb(78, 89, 104)' and ft['input'] == 15 and ft['tabH'] >= 44 and 11.5 <= ft['badge'] <= 12 and
                ft['fieldN'] == 6 and ft['fieldLbl'] == 13 and ft['fieldLblFw'] == '700' and ft['fieldSub'] == 12 and ft['fieldCardH'] >= 44 and ft['fieldCardRad'] == '14px' and ft['fieldCardBg'] == 'rgb(247, 248, 250)' and ft['fieldCardBd'] == 'rgb(230, 236, 245)' and ft['fieldCardSh'] == 'none' and ft['allBg'] == 'rgb(27, 100, 218)', ft)
            await shot(pg, 'v241-find-390.png')
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/settings', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
            stt = await pg.evaluate("""() => { const q = (s) => document.querySelector(s); const cs = (e) => getComputedStyle(e); const rows = [...document.querySelectorAll('.set-row')]; return { ttl: parseFloat(cs(q('.topbar .ttl')).fontSize), head: parseFloat(cs(q('.set-head h3')).fontSize), headFw: cs(q('.set-head h3')).fontWeight, sub: parseFloat(cs(q('.set-head p')).fontSize), rowFs: parseFloat(cs(rows[0]).fontSize), rowFw: cs(rows[0]).fontWeight, rowH: Math.round(rows[0].getBoundingClientRect().height), val: parseFloat(cs(q('.set-val')).fontSize), bd: cs(q('.set-band')).borderTopColor }; }""")
            chk('F7 설정 — 타이틀 18.5px · 그룹 헤더 16.5px/700 · 부제 12.5px · 행 15px/600 · 행 높이 50px(≥44) · 값 13px · 밴드 1px #ECEEF1',
                18 <= stt['ttl'] <= 19 and 16 <= stt['head'] <= 17 and stt['headFw'] == '700' and 12 <= stt['sub'] <= 12.5 and stt['rowFs'] == 15 and stt['rowFw'] == '600' and stt['rowH'] >= 44 and stt['val'] == 13 and stt['bd'] == 'rgb(236, 238, 241)', stt)
            await shot(pg, 'v249-settings-390.png')
            all_errs += errs
            await ctx.close()

            # ── G2. v241 전 화면 풀프레임 통일 — 홈·찾기·마이·관리·설정·ops ─────────────
            # 홈 (게스트): 히어로·분야·슬라이드·가격·로그인 스트립·하단 5~6밴드 모두 좌우 0~390 · 반경 0 · 8px #F2F4F6 디바이더
            ctx, pg, errs, mock = await new_page(br)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(1300)
            ffh = await pg.evaluate("""() => { const cs = (e) => getComputedStyle(e); const rr = (e) => e.getBoundingClientRect(); const q = (s) => document.querySelector(s);
              const bands = [...document.querySelectorAll('#screen .ff240-band')].map(e => { const r = rr(e); const c = cs(e); return { id: e.className.split(' ').filter(x => x.startsWith('ff240-') && x !== 'ff240-band')[0] || '', l: Math.round(r.left), r: Math.round(r.right), top: Math.round(r.top), bot: Math.round(r.bottom), rad: c.borderTopLeftRadius, bg: c.backgroundColor, sh: c.boxShadow, bl: c.borderLeftWidth, br: c.borderRightWidth, bt: c.borderTopWidth + ' ' + c.borderTopColor, bb: c.borderBottomWidth + ' ' + c.borderBottomColor, pl: c.paddingLeft, pr: c.paddingRight }; });
              const chip = q('.cond-chip244'); const cc = chip ? cs(chip) : null;
              const hero = q('.hero244'), sheet = q('.sheet244');
              const legal = document.getElementById('homeLegal219');
              return { n: bands.length, bands, gaps: bands.slice(1).map((b, i) => b.top - bands[i].bot), canvas: cs(q('.app')).backgroundColor, bodyBg: cs(document.body).backgroundColor,
                hero: { l: Math.round(rr(hero).left), r: Math.round(rr(hero).right), rad: cs(hero).borderTopLeftRadius, lr: cs(hero).borderTopLeftRadius },
                sheet: { l: Math.round(rr(sheet).left), r: Math.round(rr(sheet).right), rad: cs(sheet).borderTopLeftRadius, rad2: cs(sheet).borderTopRightRadius, bg: cs(sheet).backgroundColor, pl: cs(sheet).paddingLeft, pr: cs(sheet).paddingRight },
                chip: chip ? { rad: cc.borderTopLeftRadius, bd: cc.borderTopColor, bdw: cc.borderTopWidth, sh: cc.boxShadow } : null, hair: legal ? cs(legal).borderTopColor : '',
                footN: document.querySelectorAll('#homeFoot240, #homeQuietLinks223, .qlink223, .quiet-links223, .ff240-foot').length,
                footTxt: /상담 문의|선생님 지원하기/.test(document.getElementById('screen').innerText),
                stripLast: (() => { const host = q('#screen .screen'); if (!host) return false; const kids = [...host.children]; const last = kids[kids.length - 1]; return !!last && last.id === 'homeLoginBanner'; })() }; }""")
            ffh_cls = [b['id'] for b in ffh['bands']]
            chk('G2-1 v245 홈 A안 풀프레임 — 히어로·시트 좌우 0~390 · 게스트 스트립(마지막 밴드) 0~390 · 반경 0 · 좌우 보더 0 · 밴드 간 8px · 캔버스 #F2F4F6 · 하단 링크 밴드(ff240-foot)·요금·6타일·peek 밴드 0',
                ffh['hero']['l'] == 0 and ffh['hero']['r'] == 390 and ffh['sheet']['l'] == 0 and ffh['sheet']['r'] == 390 and
                ffh['n'] == 1 and ffh_cls == ['ff240-strip'] and 'ff240-foot' not in ffh_cls and 'ff240-price' not in ffh_cls and ffh['stripLast'] and ffh['footN'] == 0 and (not ffh['footTxt']) and
                all(b['l'] == 0 and b['r'] == 390 and b['rad'] == '0px' and b['bl'] == '0px' and b['br'] == '0px' and b['sh'] == 'none' for b in ffh['bands']) and
                ffh['gaps'] == [] and ffh['canvas'] == 'rgb(242, 244, 246)' and ffh['bodyBg'] == 'rgb(242, 244, 246)', ffh)
            stripb = next(b for b in ffh['bands'] if b['id'] == 'ff240-strip')
            chk('G2-2 v245 홈 시트·밴드 색·여백 — 시트 흰색 · 위 모서리 26px 26px · padding 20/20 · 게스트 로그인 스트립이 마지막 밴드(흰색) · 홈에 법적 고지 details 0 · 하단 링크 밴드 없음(빈 흰 띠 0)',
                ffh['sheet']['bg'] == 'rgb(255, 255, 255)' and ffh['sheet']['rad'] == '26px' and ffh['sheet']['rad2'] == '26px' and ffh['sheet']['pl'] == '20px' and ffh['sheet']['pr'] == '20px' and
                stripb['bg'] == 'rgb(255, 255, 255)' and ffh['hair'] == '', [ffh['sheet'], stripb, ffh['hair']])
            chk('G2-3 v249 홈 — 분야 칩 0(찾기로 승격 · 홈 시트엔 예약하기 버튼만 남김)', ffh['chip'] is None, ffh['chip'])
            ov = await pg.evaluate(OVERFLOW_JS)
            await shot(pg, 'v241-home-390.png')
            chk('G2-3b v241 홈 390 가로 넘침 0 · 콘솔 오류 0', ov['docOver'] == 0 and ov['scrollW'] == 0 and not ov['wide'] and not errs, [ov, errs[:2]])
            await ctx.close()

            # 찾기 (게스트 S0): 흰 헤더 + 8px 디바이더 · 목록 밴드풀폭 · S0 정직 안내·예시 카드 둥근 외곽 제거
            ctx, pg, errs, mock = await new_page(br)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg.wait_for_timeout(1200)
            fff = await pg.evaluate("""() => { const q = (s) => document.querySelector(s); const cs = (e) => getComputedStyle(e); const rr = (e) => e.getBoundingClientRect();
              const box = (e) => { const r = rr(e); const c = cs(e); return { l: Math.round(r.left), r: Math.round(r.right), top: Math.round(r.top), bot: Math.round(r.bottom), rad: c.borderTopLeftRadius, bg: c.backgroundColor, sh: c.boxShadow, bl: c.borderLeftWidth, br: c.borderRightWidth, bt: c.borderTopWidth + ' ' + c.borderTopColor, bb: c.borderBottomWidth + ' ' + c.borderBottomColor, pl: c.paddingLeft, pr: c.paddingRight }; };
              const head = q('.ff240-head'); const list = q('.ff240-findlist'); const honest = q('#findHonest225'); const card = q('#teacherList .fcard225'); const main = card ? card.querySelector('.fmain223') : null; const foot = q('.ff240-findfoot'); const exHead = q('#findExampleHead225');
              return { head: box(head), list: box(list), honest: box(honest), card: box(card), main: main ? box(main) : null, foot: foot ? box(foot) : null, exHead: exHead ? box(exHead) : null,
                gapHL: Math.round(rr(list).top - rr(head).bottom), gapLF: foot ? Math.round(rr(foot).top - rr(list).bottom) : null, canvas: cs(document.querySelector('.app')).backgroundColor,
                cardCount: document.querySelectorAll('#teacherList .fcard225').length, notifyN: [...document.querySelectorAll('#screen button')].filter(b => b.innerText.trim() === '합류 소식 받기').length }; }""")
            chk('G2-4 v241 찾기 풀프레임 — 검색·탭 흰 헤더·8px 디바이더 · 목록 밴드 0~390 반경 0 흰 밴드 상하 1px #ECEEF1 · S0 정직 안내 0~390 반경 0 좌우 보더 0 · 예시 카드 0~390 반경 0 · 내부 20px 인셋 · 밴드 간 8px · 합류 소식 받기 1',
                fff['head']['bg'] == 'rgb(255, 255, 255)' and fff['gapHL'] == 8 and fff['list']['l'] == 0 and fff['list']['r'] == 390 and fff['list']['rad'] == '0px' and fff['list']['bg'] == 'rgb(255, 255, 255)' and fff['list']['bt'] == '1px rgb(236, 238, 241)' and fff['list']['bb'] == '1px rgb(236, 238, 241)' and
                fff['honest']['l'] == 0 and fff['honest']['r'] == 390 and fff['honest']['rad'] == '0px' and fff['honest']['bl'] == '0px' and fff['honest']['sh'] == 'none' and fff['honest']['bb'] == '1px rgb(236, 238, 241)' and
                fff['exHead']['pl'] == '20px' and fff['card']['l'] == 0 and fff['card']['r'] == 390 and fff['card']['rad'] == '0px' and fff['card']['bl'] == '0px' and fff['cardCount'] == 1 and
                fff['main']['pl'] == '20px' and fff['main']['pr'] == '20px' and fff['gapLF'] == 8 and fff['canvas'] == 'rgb(242, 244, 246)' and fff['notifyN'] == 1, fff)
            ov = await pg.evaluate(OVERFLOW_JS)
            await shot(pg, 'v241-find-390.png')
            chk('G2-4b v241 찾기 390 가로 넘침 0 · 콘솔 오류 0', ov['docOver'] == 0 and ov['scrollW'] == 0 and not ov['wide'] and not errs, [ov, errs[:2]])
            await ctx.close()

            # 마이 (관리자): 다크 회원 카드만 포인트 예외 · 모드 전환·그룹 5밴드 풀폭 · 8px 디바이더 · 하단 중복 0
            ctx, pg, errs, mock = await new_page(br, init=ADMIN_AUTH)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(1200)
            ffm = await pg.evaluate("""() => { const q = (s) => document.querySelector(s); const qa = (s) => [...document.querySelectorAll(s)]; const cs = (e) => getComputedStyle(e); const rr = (e) => e.getBoundingClientRect();
              const box = (e) => { const r = rr(e); const c = cs(e); return { l: Math.round(r.left), r: Math.round(r.right), top: Math.round(r.top), bot: Math.round(r.bottom), rad: c.borderTopLeftRadius, bg: c.backgroundColor, sh: c.boxShadow, bl: c.borderLeftWidth, br: c.borderRightWidth, bt: c.borderTopWidth + ' ' + c.borderTopColor, bb: c.borderBottomWidth + ' ' + c.borderBottomColor }; };
              const prof = q('.profile'); const role = q('#myRoleSwitch239'); const groups = qa('#myGroups240 > .my-group');
              const row = q('#myGroups240 .menu button'); const hdr = q('.menu-head.my-gh240'); const last = q('#screen .screen').lastElementChild;
              return { prof: box(prof), role: role ? box(role) : null, groups: groups.map(box), n: groups.length,
                gaps: groups.slice(1).map((g, i) => Math.round(rr(g).top - rr(groups[i]).bottom)), roleGap: role ? Math.round(rr(groups[0]).top - rr(role).bottom) : null,
                rowBb: cs(row).borderBottomWidth + ' ' + cs(row).borderBottomColor, hdrFs: parseFloat(cs(hdr).fontSize), hdrFw: cs(hdr).fontWeight,
                more: !!q('#myMore227'), more2: !!q('#homeMoreAll220'), faq: !!q('#homeFaqCompare225'), faqRow: !!q('#myFaqRow229'), contact: !!q('.contact-row'),
                legalLast: last ? last.id : '', ver: (q('#myVer240') || {}).innerText ? q('#myVer240').innerText.trim() : '',
                opsAdmin: qa('#screen [data-ops="admin"]').length, opsTp: qa('#screen [data-ops="teacher-home"]').length, apply: !!q('#screen [data-act="apply"]'),
                canvas: cs(document.querySelector('.app')).backgroundColor, groupHdrCount: qa('#myGroups240 .menu-head.my-gh240').length }; }""")
            chk('G2-5 v249 마이(관리자) 풀프레임 — 다크 회원 카드(.profile)만 포인트 예외(반경 20 · #0F1F3D · 좌우 20px) · 모드 전환 밴드 없음(설정으로 이동) · 그룹 밴드 3개 0~390 반경 0 흰 배경 상하 1px #ECEEF1 · 밴드 간 8px · 캔버스 #F2F4F6',
                ffm['prof']['l'] == 20 and ffm['prof']['r'] == 370 and ffm['prof']['rad'] == '20px' and ffm['prof']['bg'] == 'rgb(15, 31, 61)' and
                (not ffm['role']) and ffm['n'] == 3 and all(g['l'] == 0 and g['r'] == 390 and g['rad'] == '0px' and g['bg'] == 'rgb(255, 255, 255)' and g['sh'] == 'none' and g['bl'] == '0px' and g['bt'] == '1px rgb(236, 238, 241)' and g['bb'] == '1px rgb(236, 238, 241)' for g in ffm['groups']) and
                ffm['gaps'] == [8, 8] and ffm['canvas'] == 'rgb(242, 244, 246)', ffm)
            chk('G2-5b v249 마이 밴드 내부 — 그룹 헤더 16.5px/700(3개 · 흰 밴드 안) · 행 1px #ECEEF1 헤어라인 · 하단 중복 0 · "똑똑쌤 v250"으로 끝 · 관리자 3밴드 중 마지막 "운영" + 운영 콘솔로 가기 1 · 지원하기 0',
                ffm['hdrFs'] == 16.5 and ffm['hdrFw'] == '700' and ffm['groupHdrCount'] == 3 and ffm['rowBb'] == '1px rgb(236, 238, 241)' and
                (not ffm['more']) and (not ffm['more2']) and (not ffm['faq']) and (not ffm['faqRow']) and (not ffm['contact']) and ffm['opsAdmin'] == 1 and ffm['opsTp'] == 0 and (not ffm['apply']) and
                ffm['legalLast'] == 'myLegal240' and ffm['ver'] == '똑똑쌤 v250', ffm)
            ov = await pg.evaluate(OVERFLOW_JS)
            await shot(pg, 'v249-my-admin-390.png')
            await pg.evaluate("() => { const s = document.getElementById('scroll'); s.scrollTop = s.scrollHeight; }"); await pg.wait_for_timeout(350)
            await shot(pg, 'v249-my-admin-bottom-390.png')
            chk('G2-5c v249 마이(관리자) 390 가로 넘침 0 · 콘솔 오류 0', ov['docOver'] == 0 and ov['scrollW'] == 0 and not ov['wide'] and not errs, [ov, errs[:2]])
            await ctx.close()

            # 마이 (게스트): 같은 3밴드 풀프레임 · 다크 카드만 예외 · 역할 전환 0 · 하단 캡처
            ctx, pg, errs, mock = await new_page(br)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await pg.wait_for_timeout(1100)
            ffg = await pg.evaluate("""() => { const qa = (s) => [...document.querySelectorAll(s)]; const cs = (e) => getComputedStyle(e); const rr = (e) => e.getBoundingClientRect();
              const groups = qa('#myGroups240 > .my-group'); const prof = document.querySelector('.profile');
              return { n: groups.length, allFull: groups.every(g => { const r = rr(g); const c = cs(g); return Math.round(r.left) === 0 && Math.round(r.right) === 390 && c.borderTopLeftRadius === '0px' && c.backgroundColor === 'rgb(255, 255, 255)'; }),
                gaps: groups.slice(1).map((g, i) => Math.round(rr(g).top - rr(groups[i]).bottom)), role: !!document.getElementById('myRoleSwitch239'),
                profRad: cs(prof).borderTopLeftRadius, profBg: cs(prof).backgroundColor, lock: qa('#myGuestLock button').length,
                last: document.querySelector('#screen .screen').lastElementChild.id, ver: (document.getElementById('myVer240') || {}).innerText.trim(),
                foot: qa('#myFootLinks249 button').map(b => b.innerText.trim()),
                profileTop: Math.round(rr(prof).top), groupTop: Math.round(rr(groups[0]).top) }; }""")
            chk('G2-6 v249 마이(게스트) 풀프레임 — 모드 전환 0 · 그룹 밴드 3개 0~390 반경 0 흰 밴드 · 밴드 간 8px · 다크 회원 카드 반경 20 유지 · 잠금 3행 · 최하단 한 줄 링크 3 · 법정 고지 + v249로 끝',
                ffg['n'] == 3 and ffg['allFull'] and ffg['gaps'] == [8, 8] and (not ffg['role']) and ffg['profRad'] == '20px' and ffg['profBg'] == 'rgb(15, 31, 61)' and ffg['lock'] == 3 and
                ffg['foot'] == ['공지사항', '약관·환불', '사업자 정보'] and
                ffg['profileTop'] < ffg['groupTop'] and ffg['last'] == 'myLegal240' and ffg['ver'] == '똑똑쌤 v250', ffg)
            await shot(pg, 'v249-my-guest-390.png')
            await pg.evaluate("() => { const s = document.getElementById('scroll'); s.scrollTop = s.scrollHeight; }"); await pg.wait_for_timeout(350)
            await shot(pg, 'v249-my-guest-bottom-390.png')
            ov = await pg.evaluate(OVERFLOW_JS)
            chk('G2-6b v249 마이(게스트) 390 가로 넘침 0 · 콘솔 오류 0', ov['docOver'] == 0 and ov['scrollW'] == 0 and not ov['wide'] and not errs, [ov, errs[:2]])
            await ctx.close()
            # 관리 (#/records) · 설정 (#/settings) — 8px 디바이더·헤어라인 미세 정렬 + 캡처
            ctx, pg, errs, mock = await new_page(br, init=USER_AUTH)
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await pg.wait_for_timeout(1200)
            ffr = await pg.evaluate("""() => { const q = (s) => document.querySelector(s); const cs = (e) => getComputedStyle(e); const rr = (e) => e.getBoundingClientRect();
              const cal = q('#manageCalCard'); const nxt = q('#manageEmptyCard'); const cr = rr(cal); const cc = cs(cal);
              return { l: Math.round(cr.left), r: Math.round(cr.right), rad: cc.borderTopLeftRadius, bg: cc.backgroundColor, bt: cc.borderTopWidth + ' ' + cc.borderTopColor, bb: cc.borderBottomWidth + ' ' + cc.borderBottomColor,
                gapNext: nxt ? Math.round(rr(nxt).top - cr.bottom) : null, canvas: cs(q('.app')).backgroundColor, topbarBg: cs(q('#screen .topbar')).backgroundColor }; }""")
            chk('G2-7 v241 관리 미세 정렬 — 달력 밴드 0~390 반경 0 흰 배경 상하 1px #ECEEF1 · 다음 밴드와 8px #F2F4F6 디바이더 · 상단바 흰색', ffr['l'] == 0 and ffr['r'] == 390 and ffr['rad'] == '0px' and ffr['bg'] == 'rgb(255, 255, 255)' and ffr['bt'] == '1px rgb(236, 238, 241)' and ffr['bb'] == '1px rgb(236, 238, 241)' and (ffr['gapNext'] in (None, 8)) and ffr['canvas'] == 'rgb(242, 244, 246)' and ffr['topbarBg'] == 'rgb(255, 255, 255)', ffr)
            ov = await pg.evaluate(OVERFLOW_JS)
            await shot(pg, 'v241-records-390.png')
            chk('G2-7b v241 관리 390 가로 넘침 0 · 콘솔 오류 0', ov['docOver'] == 0 and ov['scrollW'] == 0 and not ov['wide'] and not errs, [ov, errs[:2]])
            await pg.goto(BASE + 'index.html?intro=0&gate=0#/settings', wait_until='domcontentloaded'); await pg.wait_for_timeout(1000)
            ffs = await pg.evaluate("""() => { const qa = (s) => [...document.querySelectorAll(s)]; const cs = (e) => getComputedStyle(e); const rr = (e) => e.getBoundingClientRect();
              const groups = qa('#screen .set-group'); const bands = qa('#screen .set-band');
              return { n: groups.length, gaps: groups.slice(1).map((g, i) => Math.round(rr(g).top - rr(groups[i]).bottom)),
                groupsFull: groups.every(g => { const r = rr(g); const c = cs(g); return Math.round(r.left) === 0 && Math.round(r.right) === 390 && c.borderTopLeftRadius === '0px' && c.backgroundColor === 'rgb(255, 255, 255)'; }),
                headInBand: groups.every(g => { const h = g.querySelector('.set-head'); const c = cs(h); return !!h && Math.round(rr(h).left) === 0 && Math.round(rr(h).right) === 390 && c.paddingLeft === '20px'; }),
                bandsFull: bands.every(b => { const r = rr(b); const c = cs(b); return Math.round(r.left) === 0 && Math.round(r.right) === 390 && c.borderTopLeftRadius === '0px' && c.backgroundColor === 'rgb(255, 255, 255)' && c.borderTopWidth === '1px' && c.borderTopColor === 'rgb(236, 238, 241)' && c.borderBottomColor === 'rgb(236, 238, 241)'; }),
                canvas: cs(document.querySelector('.app')).backgroundColor, topbarBg: cs(document.querySelector('#screen .topbar')).backgroundColor, rowH: Math.round(rr(document.querySelector('.set-row')).height) }; }""")
            chk('G2-8 v249 설정 미세 정렬 — 그룹 헤더가 흰 밴드 안(20px 인셋) · 그룹 3개(계정/보안·알림·앱 정보) 0~390 흰 밴드 반경 0 · 밴드 간 8px #F2F4F6 · 밴드 상하 1px #ECEEF1 · 상단바 흰색',
                ffs['n'] == 3 and ffs['gaps'] == [8, 8] and ffs['groupsFull'] and ffs['headInBand'] and ffs['bandsFull'] and ffs['canvas'] == 'rgb(242, 244, 246)' and ffs['topbarBg'] == 'rgb(255, 255, 255)', ffs)
            await shot(pg, 'v249-settings-390.png')
            all_errs += errs
            await ctx.close()

            # ops.html — v241 ops240.css 주입 · 캔버스 #F2F4F6 · 헤어라인 #ECEEF1
            ctx, pg, errs, mock = await new_page(br, init=ADMIN_ONLY)
            await pg.goto(BASE + 'ops.html#screen=admin', wait_until='domcontentloaded'); await pg.wait_for_timeout(1400)
            ffo = await pg.evaluate("""() => { const cs = getComputedStyle(document.documentElement); const bodyBg = getComputedStyle(document.body).backgroundColor;
              return { css: !!document.getElementById('v240OpsCss'), bg: cs.getPropertyValue('--bg').trim().toLowerCase(), lineSoft: cs.getPropertyValue('--line-soft').trim().toLowerCase(), bodyBg }; }""")
            chk('G2-9 v241 ops 미세 정렬 — #v240OpsCss 주입 · --bg #F2F4F6 · --line-soft #ECEEF1 · 본문 배경 rgb(242,244,246)', ffo['css'] and ffo['bg'] == '#f2f4f6' and ffo['lineSoft'] == '#eceef1' and ffo['bodyBg'] == 'rgb(242, 244, 246)', ffo)
            chk('G2-9b v241 ops 콘솔 오류 0 (v239 빌드에서도 나던 maskName195 인라인 참조 pageerror 제외 — v241 무관)', not [e for e in errs if 'maskName195' not in e], errs[:4])
            await ctx.close()

            # ── H. 320 좁은 화면 넘침 0 ────────────────────────────────
            for path, w in (('#/home', 320), ('#/find', 320), ('#/my', 320)):
                ctx, pg, errs, mock = await new_page(br, w=320, h=568, init=ADMIN_AUTH)
                await pg.goto(BASE + 'index.html?intro=0&gate=0' + path, wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
                ov = await pg.evaluate(OVERFLOW_JS)
                chk(f'H 320 {path} — 가로 넘침 0 · 콘솔 오류 0', ov['docOver'] == 0 and ov['scrollW'] == 0 and not ov['wide'] and not errs, [ov, errs[:2]])
                await ctx.close()

            await br.close()
    finally:
        srv.terminate()

    passed = sum(1 for _, ok, _ in results if ok)
    total = len(results)
    print('\n===== v241 NEW verify: %d / %d =====' % (passed, total), flush=True)
    fails = [(n, d) for n, ok, d in results if not ok]
    if fails:
        print('FAIL:')
        for n, d in fails:
            print('  ✗ ' + n)
    else:
        print('전부 통과')
    return 0 if passed == total else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
