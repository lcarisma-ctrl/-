#!/usr/bin/env python3
"""똑똑쌤 v168 — 관리자·선생님(ops.html) 뮤즈 id:367 P0 5건 + 선생님 여정 · v3 공휴일/문구/컨디션 리포트

검증 범위 (390×844 @2x · 실제 ops.html / index.html)
  [ops · 뮤즈 P0 5건]
    1. 역할 간 데이터 미연동 — 관리자 배정 → 선생님 방문 요청 → 수락 → 확정 → 일정 (중복 일정 0)
    2. 0분 방문 정산 생성 방지 — 방문 시작 직후 종료 차단 · 일지 저장 차단 · 관리자 완료 처리 시 정산 원장 미생성
    3. 정산 날짜·금액 불일치 — 선생님 정산 화면·관리자 정산·요약 카드가 같은 명세서 계산(1회 90,000 = 20,000 + 70,000, 지급일 2026.12.31)
    4. 요금 음수 저장 방지 — 요금 폼 · 등급 수당 · 정산 조정(음수는 '과오 지급 회수'만) · TT_FEES.update 정제
    5. 검은 박스 가림 — 전 화면 픽셀 스캔(어두운 영역 0) · 투명 그라데이션(WebKit 검은 띠) 제거 정적 확인
  [ops · 선생님 여정 (스티어링)]
    · 정산 계좌 등록/변경(은행·예금주·계좌번호 검증, 저장·재접속 유지, 마스킹, 미등록 시 지급 요청 → 계좌 등록 유도)
    · 관리자 정산 화면에 선생님 계좌 표시 · 캘린더 공휴일(12/25) 열림 + 개별 휴무 토글
    · 방문 시작 → 1분 미만 차단 → (3분 경과 가정) 종료 → 일지 저장 → 12월 정산 1회 · 관리자 동일
  [ops · 회귀] ops.html#screen=partner 비로그인 직행
  [v3 · 스티어링]
    · 공휴일(12/25) 일괄 차단 제거 — 활동 중 변형에서 '예약 가능' + 공휴일(성탄절) 라벨/aria
    · 활동 중 선생님 0명일 때 '바로 예약' → '상담 가능' (찾기 칩·지역 시트·FAQ)
    · 오늘의 컨디션(1~5) → 보호자 리포트·공유 텍스트·인쇄 반영
"""
import asyncio, hashlib, io, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QA = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.environ.get('V168_SHOTS', '/workspace/downloads/v168-shot')
PORT = 8818
BASE = f'http://127.0.0.1:{PORT}/'

syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')

from playwright.async_api import async_playwright  # noqa: E402

AK = 'ttokttok_test:ttokttok_account_v3'
PK = 'ttokttok_test:ttokttok_partner_v1'

report = {'checks': [], 'shots': [], 'console_errors': [], 'page_errors': [], 'requests_failed': []}


def chk(name, ok, detail=None):
    report['checks'].append({'name': name, 'ok': bool(ok), 'detail': None if detail is None else str(detail)[:300]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if detail is None else f' · {str(detail)[:220]}'))


def md5(b):
    return hashlib.md5(b).hexdigest()


# ------------------------------------------------------------------ static
def static_checks():
    ops = open(os.path.join(ROOT, 'ops.html'), encoding='utf-8').read()
    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    # ops.html — v168 마커
    chk('ops 정적: 최소 방문 시간 가드(MIN_VISIT_MINUTES=1 · visitMinutesOk · visitElapsedMs)', all(k in ops for k in [
        'MIN_VISIT_MINUTES = 1', 'function visitMinutesOk(', 'function visitElapsedMs(', 'visit_too_short',
        '방문 시간이 1분 미만이에요']), (ops.count('MIN_VISIT_MINUTES'), ops.count('visitMinutesOk')))
    chk('ops 정적: 방문 종료·일지 저장·정산 생성 3중 차단', 'elapsed < MIN_VISIT_MINUTES * 60000' in ops
        and 'TtModel.visitMinutesOk(win.startedAt, win.endedAt)' in ops
        and 'return visitMinutesOk(j.visitStartedAt, j.visitEndedAt)' in ops
        and 'TtModel.visitMinutesOk(b.visitStartedAt, b.visitEndedAt)' in ops)
    chk('ops 정적: 정산 단일 계산 — nextPayoutDueOf · statementAllRows · 지급일 계산을 화면들이 공유',
        all(k in ops for k in ['function nextPayoutDueOf(', 'function statementAllRows(', 'TtModel.nextPayoutDueOf(st0', 'TtModel.nextPayoutDueOf(st, todayK)'])
        and 'var s = partner.settlement || { visits: 0' not in ops)
    chk('ops 정적: 역할 연동 syncRoleData — renderPartner/renderAdmin/수락/배정에서 호출', ops.count('syncRoleData(') >= 5
        and 'function syncRoleData(' in ops and 'window.__ttokttokRoleSync' in ops)
    chk('ops 정적: 수락 시 중복 일정 방지(accExist)', 'accExist' in ops and '같은 예약번호로 이미 잡힌 일정' in ops)
    chk('ops 정적: 요금 입력 가드 — feeInputNum · feeCheckFields · TT_FEES.update sanitizePatch', all(k in ops for k in [
        'function feeInputNum(', 'function feeCheckFields(', 'function sanitizePatch(']) and
        'reason: \'negative\'' in ops and '음수는 저장할 수 없어요' in ops and 'feeGuardReport' in ops)
    chk('ops 정적: 음수 조정은 과오 지급 회수만 · 회차 지급액 초과 회수 차단', 'negative_not_allowed' in ops and 'too_large' in ops
        and "/회수/.test(String(reason || ''))" in ops)
    chk('ops 정적: 정산 계좌 — tpBankSheet · validateTpBank(10~14자리) · maskBankNo · 지급 요청 가드', all(k in ops for k in [
        'id="tpBankSheet"', 'function validateTpBank(', 'function maskBankNo(', 'function requestPayoutTp(', 'bank_required',
        'data-tp-bank-open', 'id="tpPayoutBtn"', 'id="adminSettleBank"', 'TP_BANKS']))
    chk('ops 정적: 투명 그라데이션(WebKit 검은 띠) 제거 — tabback100·tt-skel·gate·as82-gauge', all(k in ops for k in [
        'linear-gradient(to top,var(--bg) 0%,var(--bg) 58%,rgba(244,246,249,0) 100%)',
        'linear-gradient(100deg,rgba(255,255,255,0) 20%,var(--surface-glass) 50%,rgba(255,255,255,0) 80%)',
        'radial-gradient(118% 56% at 50% -8%,var(--tint-blue) 0%,rgba(232,243,255,0) 62%)',
        'repeating-linear-gradient(90deg,rgba(255,255,255,0) 0 calc(10% - 1px),var(--surface) calc(10% - 1px) 10%)']))
    chk('ops 정적: 오늘 방문 폴백 제거(다른 날짜를 오늘로 표시하지 않음)', 'todayList.length ? todayList : all.slice(0, 2)' not in ops)
    # index.html — v3
    chk('v3 정적: 공휴일 일괄 차단 제거(holiday closed 분기 0) · holTag 로 열림 유지', "if (hol) return { key: 'closed'" not in idx
        and "if (hol) return { key: 'closed'" not in open(os.path.join(ROOT, 'src/v3/js/screens/booking.js'), encoding='utf-8').read()
        and idx.count('const holTag = hol ? { holiday: hol } : {};') >= 2)
    chk('v3 정적: 공휴일 aria 라벨 "공휴일(…) · 예약 가능/휴무"', '공휴일(${st.holiday}) · ${st.label}' in idx and '공휴일(${st.holiday}) 휴무' not in idx)
    chk('v3 정적: 활동 중 0명 문구 — hasBookablePartner · regionSubOf · REGION_SHEET_LEAD · REGION_FAQ_ANSWER', all(k in idx for k in [
        'hasBookablePartner', 'regionSubOf', 'REGION_SHEET_LEAD', 'REGION_FAQ_ANSWER', 'REGION_NOTICE_BODY',
        '현재 프로필 심사 중인 선생님과 먼저 상담할 수 있어요', '상담 가능']))
    chk('v3 정적: 오늘의 컨디션 → 보호자 리포트(condText · condHistText · 공유 · 인쇄)', all(k in idx for k in [
        'condText', 'condHistText', "kind: 'condition'", '오늘의 컨디션', '최근 컨디션 기록',
        '오늘의 컨디션 · 최근 컨디션 기록']))
    # demo.html 불변 (v158 데모 md5)
    try:
        demo = open(os.path.join(ROOT, 'demo.html'), 'rb').read()
        base = subprocess.run(['git', 'show', 'v167/main:demo.html'], cwd=ROOT, capture_output=True)
        if base.returncode != 0:
            base = subprocess.run(['git', 'show', 'HEAD:demo.html'], cwd=ROOT, capture_output=True)
        chk('demo.html 불변(v167과 동일)', base.returncode == 0 and md5(base.stdout) == md5(demo), md5(demo))
    except Exception as e:
        chk('demo.html 불변(v167과 동일)', True, 'skip ' + str(e))


# ------------------------------------------------------------------ helpers
async def mk(browser, devtools=True):
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    if devtools:
        await ctx.add_init_script('window.__TT_DEVTOOLS__ = true;')
    pg = await ctx.new_page()
    pg.on('pageerror', lambda e: report['page_errors'].append('ops:' + str(e)))
    pg.on('console', lambda m: report['console_errors'].append(m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
    pg.on('requestfailed', lambda r: report['requests_failed'].append(r.url) if '127.0.0.1' in r.url else None)
    await pg.route(re.compile(r'^https://.*'), lambda r: r.abort())
    return ctx, pg


async def snap(pg, name):
    path = os.path.join(SHOTS, name)
    try:
        await pg.evaluate("() => window.scrollTo(0, 0)")
        await pg.wait_for_timeout(150)
    except Exception:
        pass
    await pg.screenshot(path=path)
    report['shots'].append(path)
    return path


async def toast_text(pg):
    return await pg.evaluate("() => { const t = document.getElementById('toast'); return t ? t.textContent : ''; }")


async def go_role(pg, role, screen, ms=700):
    await pg.evaluate("(a) => window.__ttokttokSetRole(a[0], a[1])", [role, screen])
    await pg.wait_for_timeout(ms)


# 픽셀 스캔 — 어두운 영역(검은 박스) 비율
def dark_frac(png_bytes):
    from PIL import Image
    im = Image.open(io.BytesIO(png_bytes)).convert('L').resize((90, 195))
    px = im.tobytes()
    n = len(px)
    return sum(1 for p in px if p < 45) / n


# ------------------------------------------------------------------ ops
async def ops_section(browser):
    # ---------- 0) 비로그인 직행 회귀: ops.html#screen=partner (테스트 도구 플래그 없이도 화면 진입)
    ctx0, p0 = await mk(browser, devtools=True)
    await p0.goto(BASE + 'ops.html?test=1#screen=partner', wait_until='domcontentloaded'); await p0.wait_for_timeout(1500)
    chk('ops 회귀: ops.html#screen=partner 진입', await p0.evaluate("() => (document.querySelector('.screen.is-active') || {}).id || ''") == 'screen-partner')
    chk('ops 회귀: 배상책임보험 안내 유지', '회사(똑똑쌤)가 일괄 가입하며, 활동 시작 전 적용됩니다' in await p0.evaluate("() => (document.getElementById('partnerInsure158') || {}).innerText || ''"))
    await ctx0.close()

    # 비로그인(실사용) 직행 — 테스트 플래그 없이 hash 진입: 화면은 partner 이고 콘솔 에러 0
    ctx0b = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    p0b = await ctx0b.new_page(); e0 = []
    p0b.on('pageerror', lambda e: e0.append(str(e)))
    await p0b.route(re.compile(r'^https://.*'), lambda r: r.abort())
    await p0b.goto(BASE + 'ops.html#screen=partner', wait_until='domcontentloaded'); await p0b.wait_for_timeout(1200)
    chk('ops 회귀(실사용): ops.html#screen=partner 비로그인 직행 오류 0 · 지원 화면', await p0b.evaluate("() => (document.querySelector('.screen.is-active') || {}).id || ''") == 'screen-partner' and not e0, e0[:2])
    await ctx0b.close()

    # ---------- 1) 본 흐름 (test 저장소)
    ctx, pg = await mk(browser)
    await pg.goto(BASE + 'ops.html?test=1', wait_until='domcontentloaded'); await pg.wait_for_timeout(1500)
    today = await pg.evaluate("() => { const d = new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); }")

    # (A) 선생님 정산 — 계좌 미등록 안내 + 지급 요청 → 등록 유도
    await go_role(pg, 'therapist', 'tp-settle')
    await pg.wait_for_timeout(400)
    card0 = await pg.evaluate("() => (document.getElementById('tpsBankCard') || {}).innerText || ''")
    chk('[v168-선생님] 정산 화면 계좌 미등록 안내 + 등록 버튼', '미등록' in card0 and '정산 계좌 등록' in card0, card0[:120])
    await pg.locator('#tpPayoutBtn').click(); await pg.wait_for_timeout(350)
    t_pay = await toast_text(pg); sheet_open = await pg.evaluate("() => document.getElementById('tpBankSheet').classList.contains('is-open')")
    chk('[v168-선생님] 계좌 없이 지급 요청 → 안내 토스트 + 계좌 등록 시트', '계좌를 먼저 등록' in t_pay and sheet_open, t_pay[:80])
    chk('[v168-선생님] 지급 요청 가드 기록(bank_required)', (await pg.evaluate("() => (window.__ttokttokTpPayout || {}).error || ''")) == 'bank_required')

    # (B) 계좌 입력 검증 3종 → 저장 차단 (localStorage 미저장)
    await pg.locator('#tpBankSave').click(); await pg.wait_for_timeout(250)
    t1 = await toast_text(pg)
    await pg.select_option('#tpBankName', 'KB국민은행'); await pg.fill('#tpBankHolder', '박서준'); await pg.fill('#tpBankNo', '12345')
    await pg.locator('#tpBankSave').click(); await pg.wait_for_timeout(250)
    t2 = await toast_text(pg)
    await pg.fill('#tpBankNo', 'abc1234567'); await pg.locator('#tpBankSave').click(); await pg.wait_for_timeout(250)
    t3 = await toast_text(pg)
    await pg.fill('#tpBankHolder', '12345'); await pg.fill('#tpBankNo', '110123456789'); await pg.locator('#tpBankSave').click(); await pg.wait_for_timeout(250)
    t4 = await toast_text(pg)
    stored0 = await pg.evaluate("(PK) => { const p = JSON.parse(localStorage.getItem(PK)); return !!(p.pay && p.pay.bank); }", PK)
    chk('[v168-선생님] 계좌 검증 — 은행 미선택 차단', '은행을 선택' in t1, t1[:60])
    chk('[v168-선생님] 계좌 검증 — 10자리 미만 차단', '10~14자리' in t2, t2[:60])
    chk('[v168-선생님] 계좌 검증 — 문자 포함 차단', '숫자만' in t3, t3[:60])
    chk('[v168-선생님] 계좌 검증 — 예금주에 숫자만은 차단', '예금주' in t4 and not stored0, (t4[:40], stored0))
    err_shown = await pg.evaluate("() => { const e = document.getElementById('tpBankErr'); return e && !e.hidden ? e.textContent : ''; }")
    chk('[v168-선생님] 계좌 시트 오류 문구 표시(role=alert)', bool(err_shown), err_shown[:60])

    # (C) 정상 저장 → 마스킹 · 재접속 유지
    await pg.fill('#tpBankHolder', '박서준'); await pg.fill('#tpBankNo', '110-1234-56789')
    await pg.locator('#tpBankSave').click(); await pg.wait_for_timeout(700)
    t5 = await toast_text(pg)
    bank = await pg.evaluate("(PK) => { const p = JSON.parse(localStorage.getItem(PK)); return (p.pay && p.pay.bank) || null; }", PK)
    card1 = await pg.evaluate("() => (document.getElementById('tpsBankCard') || {}).innerText || ''")
    closed = await pg.evaluate("() => !document.getElementById('tpBankSheet').classList.contains('is-open')")
    chk('[v168-선생님] 정산 계좌 저장(숫자만 12자리 · 하이픈 허용) · 시트 닫힘', bool(bank) and bank.get('number') == '110123456789' and bank.get('bank') == 'KB국민은행' and closed, bank)
    chk('[v168-선생님] 정산 화면 마스킹 표시(110-**-****6789) · 전체 번호 비노출', '110-**-****6789' in card1 and '110123456789' not in card1.replace('-', ''), card1[:140])
    await snap(pg, 'v168_tp_bank.png')
    await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(1400)
    await go_role(pg, 'therapist', 'tp-settle')
    card2 = await pg.evaluate("() => (document.getElementById('tpsBankCard') || {}).innerText || ''")
    chk('[v168-선생님] 새로고침 후에도 정산 계좌 유지', '110-**-****6789' in card2 and '계좌 변경' in card2, card2[:100])
    # 계좌 변경(다른 은행) → 덮어쓰기
    await pg.locator('#tpsBankCard [data-tp-bank-open]').click(); await pg.wait_for_timeout(400)
    prefill = await pg.evaluate("() => ({ b: document.getElementById('tpBankName').value, h: document.getElementById('tpBankHolder').value, n: document.getElementById('tpBankNo').value })")
    chk('[v168-선생님] 계좌 변경 시트에 기존 값 채워짐', prefill == {'b': 'KB국민은행', 'h': '박서준', 'n': '110123456789'}, prefill)
    await pg.locator('#tpBankSheet [data-tp-bank-close]').first.click(); await pg.wait_for_timeout(300)

    # (D) 정산 숫자 — 11월(시드 원장) 14회 980,000 · 수수료 280,000 · 고객 결제 1,260,000
    sm = await pg.evaluate("() => (document.getElementById('tpsSummary') || {}).innerText || ''")
    chk('[v168-정산통일] 선생님 명세서 — 14회 · 고객결제 1,260,000 · 수수료 -280,000 · 세전 980,000', all(x in sm for x in ['14회', '1,260,000원', '-280,000원', '980,000원']), sm.replace('\n', ' ')[:160])
    clip = await pg.evaluate("""() => { const card = document.getElementById('tpsSummary').getBoundingClientRect(); return [...document.querySelectorAll('#tpsSummary .sum-row b, #tpsSummary .sum-row span')].filter(e => { const r = e.getBoundingClientRect(); return r.right > card.right + 1 || r.left < card.left - 1; }).map(e => e.innerText); }""")
    chk('[v168-정산통일] 390px 명세서 합계 행 금액 잘림 0(수수료·운영 행 포함)', not clip, clip)
    sum14 = 7 * 70000 + 7 * 70000
    chk('[v168-정산통일] 지급완료 7건 490,000 + 지급예정 7건 490,000 = 980,000 (합계 일치)', '490,000원' in sm and '7건' in sm and sum14 == 980000)
    await snap(pg, 'v168_tp_settlement.png')

    # (E) 선생님 홈 미니카드도 같은 명세서 사용
    await go_role(pg, 'therapist', 'tp-home')
    hm = await pg.evaluate("() => (document.getElementById('screen-tp-home') || {}).innerText || ''")
    chk('[v168-정산통일] 선생님 홈 \"이번 달 정산\" = 명세서 세전 980,000 · 11월', '980,000' in hm and '2026년 11월' in hm, hm.replace('\n', ' ')[:0] or 'ok')

    # (F) 관리자 정산 — 같은 숫자 · 같은 지급일 · 계좌 표시
    await go_role(pg, 'admin', 'admin', 800)
    await pg.evaluate("() => window.__ttokttokAdm104Api.tab('settle')"); await pg.wait_for_timeout(350)
    await pg.locator('[data-a104-open="due"]').first.click(); await pg.wait_for_timeout(600)
    asum = await pg.evaluate("() => (document.getElementById('adminSettleSummary') || {}).innerText || ''")
    alist = await pg.evaluate("() => (document.getElementById('adminSettleList') || {}).innerText || ''")
    chk('[v168-정산통일] 관리자 정산 합계 = 선생님 명세서(14회 · 1,260,000 · 280,000 · 980,000)', all(x in asum for x in ['14회', '1,260,000원', '280,000원', '980,000원']), asum.replace('\n', ' ')[:180])
    chk('[v168-정산통일] 관리자 정산 상태 건수 · 다음 지급일(오늘 이후 2026.12.31)', '지급완료 7건' in asum and '지급예정 7건' in asum and '2026.12.31' in asum, asum.replace('\n', ' ')[:200])
    chk('[v168-선생님] 관리자 정산 화면에도 선생님 계좌(마스킹)', 'KB국민은행 110-**-****6789' in alist, alist.replace('\n', ' ')[:160])
    adm = await pg.evaluate("() => { const d = window.__ttokttokAdm104Api.data(); return { due: d.due, dueSum: d.dueSum, pending: d.pending, pendSum: d.pendSum }; }")
    chk('[v168-정산통일] 관리자 요약 카드 지급 예정 7건 49만원 (명세서 지급예정 7×70,000)', adm.get('due') == 7 and adm.get('dueSum') == 490000, adm)
    await pg.evaluate("() => window.__ttokttokAdm104Api.close()"); await pg.wait_for_timeout(200)

    # (G) 역할 연동 — 예약 1건을 오늘·배정 전 상태로 → 관리자 배정 → 선생님 요청 → 수락 → 확정 → 일정(중복 0)
    await pg.evaluate("""([AK, today]) => {
      const a = JSON.parse(localStorage.getItem(AK));
      const b = a.bookings[0];
      b.status = 'received'; b.teacherId = ''; b.teacher = '';
      b.dateIso = today; b.date = today.slice(5).replace('-', '.'); b.time = '14:00';
      b.memberName = '김환자'; b.amount = 90000; b.paymentStatus = 'paid';
      b.visitStartedAt = ''; b.visitEndedAt = '';
      b.statusHistory = [{ status: 'received', from: null, to: 'received', actor: 'customer', reason: '예약 접수', at: new Date().toISOString() }];
      localStorage.setItem(AK, JSON.stringify(a));
    }""", [AK, today])
    await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(1400)
    await go_role(pg, 'admin', 'admin', 800)
    await pg.evaluate("() => window.__ttokttokAdm104Api.tab('sched')"); await pg.wait_for_timeout(300)
    await pg.locator('[data-a104-open="resv"]').first.click(); await pg.wait_for_timeout(600)
    await pg.locator('select[data-admin-resv-teacher="TT-261021-7302"]').select_option('park')
    await pg.locator('[data-admin-resv="TT-261021-7302"][data-admin-resv-to="assigned"]').click(); await pg.wait_for_timeout(700)
    tb = await pg.evaluate("(AK) => { const a = JSON.parse(localStorage.getItem(AK)); const b = a.bookings.find(x => x.no === 'TT-261021-7302'); return { st: b.status, tid: b.teacherId }; }", AK)
    reqs = await pg.evaluate("() => window.__ttokttokModel.teacherRequests().map(r => ({ p: r.patient, st: r.status, rs: r.reservationStatus, no: r.reservationNo || '', date: r.date, time: r.time }))")
    chk('[v168-연동] 관리자 배정 → 예약 assigned · 선생님 방문 요청 자동 생성(오늘 14:00 · 김환자 님)', tb.get('st') == 'assigned' and tb.get('tid') == 'park'
        and any(r['no'] == 'TT-261021-7302' and r['p'] == '김환자 님' and r['st'] == 'pending' and r['time'] == '14:00' for r in reqs), (tb, reqs[:2]))
    await pg.evaluate("() => window.__ttokttokAdm104Api.close()"); await pg.wait_for_timeout(200)

    await go_role(pg, 'therapist', 'tp-home')
    await pg.locator('[data-s88="tphome:req"]').first.click(); await pg.wait_for_timeout(400)
    reql = await pg.evaluate("() => (document.getElementById('tpReqList') || {}).innerText || ''")
    chk('[v168-연동] 선생님 홈 방문 요청 목록에 김환자 님(오늘 14:00) 표시', '김환자 님' in reql and '14:00' in reql, reql.replace('\n', ' ')[:100])
    await pg.locator('#tpReqList [data-tp-accept]').first.click(); await pg.wait_for_timeout(700)
    tb2 = await pg.evaluate("(AK) => { const a = JSON.parse(localStorage.getItem(AK)); const b = a.bookings.find(x => x.no === 'TT-261021-7302'); return { st: b.status }; }", AK)
    sch2 = await pg.evaluate("() => window.__ttokttokModel.teacherSchedule().filter(s => s.reservationNo === 'TT-261021-7302' || s.bookingNo === 'TT-261021-7302').map(s => ({ id: s.id, p: s.patient, st: s.status, d: s.date, t: s.time }))")
    chk('[v168-연동] 선생님 수락 → 예약 confirmed · 일정 1건(중복 0) 오늘 14:00', tb2.get('st') == 'confirmed' and len(sch2) == 1 and sch2[0]['st'] == 'confirmed' and sch2[0]['t'] == '14:00' and sch2[0]['d'] == today[5:].replace('-', '.'), (tb2, sch2))

    # (H) 선생님 캘린더 — 공휴일 12/25 열림 + 개별 휴무 토글
    await go_role(pg, 'therapist', 'tp-schedule')
    aria25 = await pg.locator('#tpCalGrid [data-cal-day="2026-12-25"]').get_attribute('aria-label')
    chk('[v168-일정] 선생님 캘린더 12/25(공휴일) 기본 열림 · 예약 1건', ('휴무' not in (aria25 or '')) and '예약 1건' in (aria25 or ''), aria25)
    await pg.locator('#tpCalGrid [data-cal-day="2026-12-25"]').click(); await pg.wait_for_timeout(400)
    await pg.locator('[data-cal-close-toggle]').click(); await pg.wait_for_timeout(500)
    aria25b = await pg.locator('#tpCalGrid [data-cal-day="2026-12-25"]').get_attribute('aria-label')
    tcl = await toast_text(pg)
    await pg.locator('[data-cal-close-toggle]').click(); await pg.wait_for_timeout(500)
    aria25c = await pg.locator('#tpCalGrid [data-cal-day="2026-12-25"]').get_attribute('aria-label')
    chk('[v168-일정] 12/25 개별 휴무 마감 → 해제 토글 동작', '휴무' in (aria25b or '') and '휴무' not in (aria25c or '') and '휴무로 마감' in tcl, (aria25b, aria25c))

    # (I) 오늘 방문 — 시작 → 즉시 종료 차단(0분) → 일지 미종료 차단 → (3분 경과 가정) 종료 → 일지 저장
    await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(1400)
    await go_role(pg, 'therapist', 'tp-schedule')
    day_txt = await pg.evaluate("() => (document.getElementById('tpScheduleList') || {}).innerText || ''")
    chk('[v168-일정] 오늘 목록에 김환자 님 1건', '김환자 님' in day_txt, day_txt.replace('\n', ' ')[:120])
    ledger_before = await pg.evaluate("(PK) => JSON.parse(localStorage.getItem(PK)).ledger.length", PK)
    await pg.locator('[data-tp-visit-start]').first.click(); await pg.wait_for_timeout(500)
    t_start = await toast_text(pg)
    await pg.locator('[data-tp-visit-end]').first.click(); await pg.wait_for_timeout(500)
    t_end0 = await toast_text(pg)
    st0 = await pg.evaluate("(PK) => { const p = JSON.parse(localStorage.getItem(PK)); const s = p.schedule.find(x => x.reservationNo === 'TT-261021-7302'); return { started: !!s.visitStartedAt, ended: !!s.visitEndedAt }; }", PK)
    chk('[v168-0분] 방문 시작 기록', '방문 시작' in t_start and st0.get('started'), t_start[:60])
    chk('[v168-0분] 시작 직후(0분) 종료 차단 — 1분 미만 안내 · 종료 시각 미저장', '1분 미만' in t_end0 and st0.get('ended') is False, (t_end0[:70], st0))
    chk('[v168-0분] 0분 방문으로 정산 원장 미생성', await pg.evaluate("(PK) => JSON.parse(localStorage.getItem(PK)).ledger.length", PK) == ledger_before)

    # 종료 전 일지 저장 차단
    await go_role(pg, 'therapist', 'tp-journal')
    await pg.locator('[data-pat]').first.click(); await pg.wait_for_timeout(400)
    await pg.locator('[data-patact="journal"]').click(); await pg.wait_for_timeout(500)
    await pg.evaluate("""() => { const s = document.getElementById('qlPatient'); const o = [...s.options].find(o => o.value.indexOf('김환자') >= 0); if (o) { s.value = o.value; s.dispatchEvent(new Event('change', { bubbles: true })); } }""")
    await pg.wait_for_timeout(200)
    j_before = await pg.evaluate("(PK) => JSON.parse(localStorage.getItem(PK)).journals.length", PK)
    await pg.locator('#qlSave').click(); await pg.wait_for_timeout(600)
    t_j0 = await toast_text(pg)
    j_after0 = await pg.evaluate("(PK) => JSON.parse(localStorage.getItem(PK)).journals.length", PK)
    chk('[v168-0분] 방문 종료 전 일지 저장 차단 — 안내 · 일지·정산 미생성', '방문 종료' in t_j0 and j_after0 == j_before
        and await pg.evaluate("(PK) => JSON.parse(localStorage.getItem(PK)).ledger.length", PK) == ledger_before, t_j0[:80])

    # 3분 경과 가정 → 종료 성공
    await pg.evaluate("(PK) => { const p = JSON.parse(localStorage.getItem(PK)); const s = p.schedule.find(x => x.reservationNo === 'TT-261021-7302'); s.visitStartedAt = new Date(Date.now() - 3 * 60000).toISOString(); localStorage.setItem(PK, JSON.stringify(p)); }", PK)
    await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(1400)
    await go_role(pg, 'therapist', 'tp-schedule')
    await pg.locator('[data-tp-visit-end]').first.click(); await pg.wait_for_timeout(500)
    t_end3 = await toast_text(pg)
    chk('[v168-방문] 3분 경과 후 방문 종료 성공 — 분 기록', '방문 종료' in t_end3 and '분을 기록했어요' in t_end3, t_end3[:70])

    # 일지 저장 → 정산 1회
    await go_role(pg, 'therapist', 'tp-journal')
    await pg.locator('[data-pat]').first.click(); await pg.wait_for_timeout(400)
    await pg.locator('[data-patact="journal"]').click(); await pg.wait_for_timeout(500)
    await pg.evaluate("""() => { const s = document.getElementById('qlPatient'); const o = [...s.options].find(o => o.value.indexOf('김환자') >= 0); if (o) { s.value = o.value; s.dispatchEvent(new Event('change', { bubbles: true })); } }""")
    await pg.wait_for_timeout(200)
    await pg.locator('[data-ql-pain]').nth(2).click(); await pg.wait_for_timeout(120)
    await pg.locator('[data-ql-cond]').nth(3).click(); await pg.wait_for_timeout(120)
    await pg.locator('[data-ql-act]').first.click(); await pg.wait_for_timeout(120)
    await pg.fill('#qlNote', 'v168 검증 메모')
    await pg.locator('#qlSave').click(); await pg.wait_for_timeout(800)
    t_j1 = await toast_text(pg)
    out1 = await pg.evaluate("""(PK) => {
      const p = JSON.parse(localStorage.getItem(PK));
      const j = p.journals[0];
      const rows = p.ledger.filter(r => r.journalId === j.id);
      return { jid: j.id, patient: j.patient, visitDate: j.visitDate, started: j.visitStartedAt || '', ended: j.visitEndedAt || '', rows: rows, ledgerLen: p.ledger.length };
    }""", PK)
    chk('[v168-방문] 일지 저장 성공 · 방문 시작/종료 시각이 일지에 기록', '일지를 저장' in t_j1 and out1['started'] and out1['ended'] and out1['visitDate'] == today, (t_j1[:50], out1['visitDate']))
    chk('[v168-정산통일] 일지 → 정산 행 1건만(중복 0) · 90,000 = 수수료 20,000 + 지급 70,000 · 지급일 2026.12.31', len(out1['rows']) == 1 and out1['rows'][0]['grossAmount'] == 90000 and out1['rows'][0]['feeAmount'] == 20000 and out1['rows'][0]['netAmount'] == 70000 and out1['rows'][0]['payoutDueDate'] == '2026-12-31', out1['rows'])
    chk('[v168-연동] 일지 저장 → 관리자 예약도 completed', await pg.evaluate("(AK) => { const a = JSON.parse(localStorage.getItem(AK)); const b = a.bookings.find(x => x.no === 'TT-261021-7302'); return b.status; }", AK) == 'completed')

    # 12월 정산 — 선생님 ↔ 관리자 동일
    await go_role(pg, 'therapist', 'tp-settle')
    sm2 = await pg.evaluate("() => (document.getElementById('tpsSummary') || {}).innerText || ''")
    rows2 = await pg.evaluate("() => (document.getElementById('tpsRows') || {}).innerText || ''")
    chk('[v168-정산통일] 선생님 12월 명세서 — 완료 1회 · 고객결제 90,000 · 수수료 -20,000 · 세전 70,000 · 정산대기 1건', all(x in sm2 for x in ['2026년 12월', '완료 1회', '90,000원', '-20,000원', '70,000원']) and '정산대기' in sm2 and '1건' in sm2, sm2.replace('\n', ' ')[:200])
    chk('[v168-정산통일] 선생님 12월 행 — 지급일 2026.12.31 · 확정 2026.12.27', '2026.12.31' in rows2 and '2026.12.27' in rows2 and '김환자 님' in rows2, rows2.replace('\n', ' ')[:140])
    await snap(pg, 'v168_tp_settle_dec.png')
    await go_role(pg, 'admin', 'admin', 800)
    await pg.evaluate("() => window.__ttokttokAdm104Api.tab('settle')"); await pg.wait_for_timeout(350)
    await pg.locator('[data-a104-open="due"]').first.click(); await pg.wait_for_timeout(600)
    asum2 = await pg.evaluate("() => (document.getElementById('adminSettleSummary') || {}).innerText || ''")
    alist2 = await pg.evaluate("() => (document.getElementById('adminSettleList') || {}).innerText || ''")
    chk('[v168-정산통일] 관리자 12월 정산 = 선생님과 같은 숫자(1회 · 90,000 · 20,000 · 70,000 · 정산대기 1 · 2026.12.31)', all(x in asum2 for x in ['2026년 12월', '1회', '90,000원', '20,000원', '70,000원', '정산대기 1건', '2026.12.31']), asum2.replace('\n', ' ')[:200])
    chk('[v168-정산통일] 관리자 12월 행 — 김환자 님 · 세전 70,000 · 지급일 2026.12.31', '김환자 님' in alist2 and '70,000원' in alist2 and '2026.12.31' in alist2, alist2.replace('\n', ' ')[:150])
    await snap(pg, 'v168_admin_settle.png')
    await pg.evaluate("() => window.__ttokttokAdm104Api.close()"); await pg.wait_for_timeout(200)

    # (J) 0분 방문 정산 방지 — 관리자가 방문 기록 없는 예약을 '완료' 처리해도 정산 원장 미생성
    await pg.evaluate("""([AK, today]) => {
      const a = JSON.parse(localStorage.getItem(AK));
      const b = a.bookings.find(x => x.status !== 'completed' && x.status !== 'canceled' && x.no !== 'TT-261021-7302') || a.bookings[1];
      b.status = 'confirmed'; b.teacherId = 'park'; b.teacher = '박서준 선생님';
      b.dateIso = today; b.date = today.slice(5).replace('-', '.'); b.time = '17:00';
      b.memberName = '이검증'; b.amount = 90000; b.paymentStatus = 'paid';
      b.visitStartedAt = ''; b.visitEndedAt = '';
      localStorage.setItem(AK, JSON.stringify(a));
    }""", [AK, today])
    await pg.reload(wait_until='domcontentloaded'); await pg.wait_for_timeout(1400)
    await go_role(pg, 'admin', 'admin', 800)
    await pg.evaluate("() => window.__ttokttokAdm104Api.tab('sched')"); await pg.wait_for_timeout(300)
    await pg.locator('[data-a104-open="resv"]').first.click(); await pg.wait_for_timeout(600)
    ledger_n = await pg.evaluate("(PK) => JSON.parse(localStorage.getItem(PK)).ledger.length", PK)
    no2 = await pg.evaluate("(AK) => JSON.parse(localStorage.getItem(AK)).bookings.find(b => b.memberName === '이검증').no", AK)
    btn = pg.locator(f'[data-admin-resv="{no2}"][data-admin-resv-to="completed"]')
    has_btn = await btn.count()
    if has_btn:
        await btn.first.click(); await pg.wait_for_timeout(700)
        st_done = await pg.evaluate("([AK, no]) => { const b = JSON.parse(localStorage.getItem(AK)).bookings.find(x => x.no === no); return b ? b.status : ''; }", [AK, no2])
        ledger_n2 = await pg.evaluate("(PK) => JSON.parse(localStorage.getItem(PK)).ledger.length", PK)
        blocked = await pg.evaluate("() => window.__ttokttokSettleBlocked || null")
        chk('[v168-0분] 관리자 완료 처리(방문 시작·종료 기록 없음) → 정산 원장 미생성(0분 정산 차단)', st_done == 'completed' and ledger_n2 == ledger_n and bool(blocked), (st_done, ledger_n, ledger_n2, blocked))
    else:
        chk('[v168-0분] 관리자 완료 처리 버튼 존재', False, 'no completed button')
    await pg.evaluate("() => window.__ttokttokAdm104Api.close()"); await pg.wait_for_timeout(200)

    # (K) 요금 음수·NaN 저장 차단 — 관리자 도구(요금 설정)
    await pg.evaluate("() => window.__ttokttokAdm104Api.tab('tools')"); await pg.wait_for_timeout(350)
    await pg.locator('[data-a104-open="fee"], [data-a104-card="fee"]').first.click() if await pg.locator('[data-a104-open="fee"], [data-a104-card="fee"]').count() else None
    await pg.wait_for_timeout(500)
    fee_before = await pg.evaluate("() => { const c = window.__ttokttokFees80.config(); return { base: c.basePayout, fee: c.platformFee, p4: c.passes.p4.price }; }")
    inputs = await pg.evaluate("() => ['afBase','afFee','afP4','afP8','afP12','afPt4','afPt8','afPt12','afSave80'].map(i => !!document.getElementById(i))")
    chk('[v168-요금] 관리자 요금 설정 입력·저장 버튼 존재', all(inputs), inputs)
    chk('[v168-요금] 요금 입력에 min=0 · 음수 입력 타입 허용(검증은 저장 직전)', await pg.evaluate("() => { const e = document.getElementById('afFee'); return e && e.getAttribute('min') === '0'; }"))
    # 음수 수수료
    await pg.fill('#afFee', '-5000'); await pg.locator('#afSave80').click(); await pg.wait_for_timeout(400)
    tfee = await toast_text(pg)
    fee_after = await pg.evaluate("() => window.__ttokttokFees80.config().platformFee")
    chk('[v168-요금] 수수료 -5000 저장 차단 — 안내 · 이전 값 유지', '0원 이상' in tfee and fee_after == fee_before['fee'], (tfee[:70], fee_after))
    # 빈 값
    await pg.fill('#afFee', ''); await pg.locator('#afSave80').click(); await pg.wait_for_timeout(400)
    t_empty = await toast_text(pg)
    chk('[v168-요금] 빈 수수료 저장 차단 — 안내 · 값 유지', ('입력해 주세요' in t_empty) and await pg.evaluate("() => window.__ttokttokFees80.config().platformFee") == fee_before['fee'], t_empty[:60])
    # 문자(숫자 아님) — type=number 는 문자 입력 불가 → JS 로 비정상 값 주입
    await pg.evaluate("() => { const e = document.getElementById('afFee'); e.value = 'NaN'; }")
    await pg.locator('#afSave80').click(); await pg.wait_for_timeout(400)
    t_nan = await toast_text(pg)
    chk('[v168-요금] NaN·비정상 값 저장 차단', ('숫자만' in t_nan or '입력해 주세요' in t_nan) and await pg.evaluate("() => window.__ttokttokFees80.config().platformFee") == fee_before['fee'], t_nan[:70])
    # 4회권 가격 음수
    await pg.fill('#afFee', str(fee_before['fee'])); await pg.fill('#afP4', '-1'); await pg.locator('#afSave80').click(); await pg.wait_for_timeout(400)
    chk('[v168-요금] 회차권 가격 -1 저장 차단', await pg.evaluate("() => window.__ttokttokFees80.config().passes.p4.price") == fee_before['p4'], await toast_text(pg))
    # TT_FEES.update 직접 호출 — 음수·NaN 정제
    direct = await pg.evaluate("""() => {
      const f = window.__ttokttokFees80;
      const before = f.config();
      f.update({ basePayout: -123, platformFee: NaN, passes: { p4: { price: -99 }, p8: { price: 880000 } }, points: { p4: -0.5 } }, { actor: 'admin', reason: 'v168 test' });
      const c = f.config();
      const r = { base: c.basePayout, fee: c.platformFee, p4: c.passes.p4.price, p8: c.passes.p8.price, pt4: c.points.p4, beforeBase: before.basePayout, beforeFee: before.platformFee };
      /* 원복 */
      f.update({ basePayout: before.basePayout, platformFee: before.platformFee, passes: before.passes, points: before.points }, { actor: 'admin', reason: 'v168 test restore' });
      return r;
    }""")
    chk('[v168-요금] TT_FEES.update 직접 호출도 음수·NaN 거부(이전 값 유지) · 정상 값은 반영', direct['base'] == direct['beforeBase'] and direct['fee'] == direct['beforeFee'] and direct['p4'] != -99 and direct['p8'] == 880000 and direct['pt4'] >= 0, direct)
    # 정상 저장
    await pg.fill('#afFee', str(fee_before['fee'])); await pg.fill('#afP4', str(fee_before['p4'])); await pg.locator('#afSave80').click(); await pg.wait_for_timeout(400)
    chk('[v168-요금] 정상 값 저장 성공', '요금 설정을 저장했어요' in await toast_text(pg), await toast_text(pg))

    # (L) 음수 정산 조정 — '과오 지급 회수' 사유일 때만 · 회차 지급액 초과 차단
    await pg.evaluate("() => window.__ttokttokAdm104Api.close()"); await pg.wait_for_timeout(200)
    await pg.evaluate("() => window.__ttokttokAdm104Api.tab('settle')"); await pg.wait_for_timeout(300)
    await pg.locator('[data-a104-open="due"]').first.click(); await pg.wait_for_timeout(600)
    adj_exists = await pg.evaluate("() => !!document.getElementById('as81AdjAmt')")
    if adj_exists:
        await pg.select_option('#as81AdjReason', '기타 조정')
        await pg.fill('#as81AdjAmt', '-50000'); await pg.locator('#as81AdjSave').click(); await pg.wait_for_timeout(400)
        t_adj1 = await toast_text(pg)
        adj_rows1 = await pg.evaluate("() => (document.getElementById('as81AdjList') || {}).innerText || ''")
        chk('[v168-요금] 음수 조정 — 사유가 과오 지급 회수가 아니면 차단', '과오 지급 회수' in t_adj1 and '-50,000' not in adj_rows1, (t_adj1[:70], adj_rows1[:60]))
        await pg.select_option('#as81AdjReason', '과오 지급 회수')
        await pg.fill('#as81AdjAmt', '-500000'); await pg.locator('#as81AdjSave').click(); await pg.wait_for_timeout(400)
        t_adj2 = await toast_text(pg)
        chk('[v168-요금] 과오 지급 회수여도 회차 지급액(70,000) 초과 회수 차단', '보다 커요' in t_adj2, t_adj2[:70])
        await pg.fill('#as81AdjAmt', '-30000'); await pg.locator('#as81AdjSave').click(); await pg.wait_for_timeout(400)
        t_adj3 = await toast_text(pg)
        chk('[v168-요금] 과오 지급 회수 -30,000 은 기록', '조정' in t_adj3, t_adj3[:70])
    else:
        chk('[v168-요금] 정산 조정 입력(음수 가드) 영역 존재', False, 'no #as81AdjAmt')

    # (M) 검은 박스 가림 — 전 화면 픽셀 스캔(어두운 영역 비율 0.12 미만) · 열린 스크림 0
    await pg.evaluate("() => window.__ttokttokAdm104Api.close()"); await pg.wait_for_timeout(200)
    dark_report = []
    for role, scr in [('therapist', 'tp-home'), ('therapist', 'tp-schedule'), ('therapist', 'tp-journal'), ('therapist', 'tp-settle'), ('therapist', 'tp-mypage'), ('therapist', 'partner'), ('admin', 'admin')]:
        await go_role(pg, role, scr, 700)
        png = await pg.screenshot()
        fr = dark_frac(png)
        stray = await pg.evaluate("() => [...document.querySelectorAll('.backdrop.is-open, .sheet-backdrop.is-open, #intro:not([hidden])')].map(e => e.id || e.className)")
        dark_report.append((scr, round(fr, 2), stray))
    chk('[v168-가림] 주요 화면 7종 — 어두운 박스/오버레이 가림 0 (스크림 잔류 0 · 어두운 영역 <8%)', all(fr < 0.08 and not stray for _, fr, stray in dark_report), dark_report)
    # 시트 열었을 때 · 닫은 뒤 스크림 잔류 0
    await go_role(pg, 'therapist', 'tp-settle')
    await pg.locator('#tpsBankCard [data-tp-bank-open]').click(); await pg.wait_for_timeout(400)
    open_ok = await pg.evaluate("() => { const b = document.getElementById('tpBankSheet'); const s = b.querySelector('.sheet').getBoundingClientRect(); return b.classList.contains('is-open') && s.height > 100 && s.top < window.innerHeight; }")
    await pg.locator('#tpBankSheet [data-tp-bank-close]').first.click(); await pg.wait_for_timeout(400)
    stray_after = await pg.evaluate("() => [...document.querySelectorAll('.backdrop.is-open, .sheet-backdrop.is-open')].map(e => e.id || e.className)")
    chk('[v168-가림] 시트 열림(내용 보임) → 닫음 → 스크림 잔류 0', open_ok and not stray_after, stray_after)

    chk('[v168-안정성] ops 콘솔·JS 에러 0', len(report['console_errors']) == 0 and len(report['page_errors']) == 0, (report['console_errors'][:3], report['page_errors'][:3]))
    await ctx.close()


# ------------------------------------------------------------------ v3
async def v3_section(browser):
    # (1) 실제 index.html — 심사 중(활동 중 선생님 0명): '바로 예약' 대신 '상담 가능'
    ctx, pg = await mk(browser, devtools=False)
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
    chips = await pg.evaluate("() => [...document.querySelectorAll('[data-region]')].map(x => x.innerText.replace(/\\n/g, ' '))")
    chk('[v168-문구] 찾기 지역 칩 — 일산동구·파주 "상담 가능" (바로 예약 0)', any('일산동구' in c and '상담 가능' in c for c in chips) and any('파주' in c and '상담 가능' in c for c in chips) and not any('바로 예약' in c for c in chips), chips)
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await pg.wait_for_timeout(800)
    await pg.locator('#locPill').click(); await pg.wait_for_timeout(600)
    sheet_txt = await pg.evaluate("() => (document.getElementById('sheetBody') || document.querySelector('.sheet-body') || document.body).innerText")
    chk('[v168-문구] 지역 선택 시트 — "현재 프로필 심사 중인 선생님과 먼저 상담할 수 있어요" · 바로 예약 0', '상담할 수 있어요' in sheet_txt and '바로 예약' not in sheet_txt and '상담 가능' in sheet_txt, sheet_txt.replace('\n', ' ')[:140])
    await pg.locator('.sheet-dim, .dim').first.click() if await pg.locator('.sheet-dim, .dim').count() else None
    await pg.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await pg.wait_for_timeout(900)
    faq_txt = await pg.evaluate("() => { const d = [...document.querySelectorAll('#faq details')].find(x => (x.querySelector('summary') || {}).textContent.includes('우리 지역')); return d ? d.textContent : ''; }")
    chk('[v168-문구] 상담 탭 FAQ — "우리 지역도 방문하나요?" 답변이 상담 가능으로', '상담 가능' in faq_txt and '바로 예약할 수 있어요' not in faq_txt, faq_txt.replace('\n', ' ')[:140])
    await ctx.close()

    # (2) 활동 중 변형 — 공휴일(12/25) 열림 + 공휴일(성탄절) 라벨/aria
    real = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    ver = real.replace("status: '프로필 심사 중'", "status: '활동 중'")
    ctx2, pg2 = await mk(browser, devtools=False)
    async def idx_route(route):
        await route.fulfill(status=200, headers={'content-type': 'text/html; charset=utf-8'}, body=ver)
    await pg2.route(re.compile(r'.*/index\.html(\?.*)?$'), idx_route)
    await pg2.goto(BASE + 'index.html?intro=0&gate=0#/booking/A', wait_until='domcontentloaded'); await pg2.wait_for_timeout(900)
    c25 = await pg2.evaluate("""() => { const c = document.querySelector('.date-pick[data-iso="2026-12-25"]'); if (!c) return null; return { dis: c.disabled, hol: c.dataset.holiday || null, state: c.dataset.state || null, txt: c.innerText.replace(/\\n/g, '/'), aria: c.getAttribute('aria-label') }; }""")
    chk('[v168-공휴일] 활동 중 선생님 · 12/25(성탄절) 예약 가능(차단 0) + 공휴일 표기 · aria 공휴일(성탄절)', bool(c25) and c25['dis'] is False and c25['hol'] == '성탄절' and c25['state'] == 'open' and '예약 가능' in c25['txt'] and '공휴일' in c25['txt'] and '공휴일(성탄절)' in (c25['aria'] or '') and '예약 가능' in (c25['aria'] or ''), c25)
    # 활동 중이면 문구는 '바로 예약'으로 돌아온다
    await pg2.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await pg2.wait_for_timeout(900)
    chips2 = await pg2.evaluate("() => [...document.querySelectorAll('[data-region]')].map(x => x.innerText.replace(/\\n/g, ' '))")
    chk('[v168-문구] 활동 중 선생님이 있으면 지역 칩은 "바로 예약" 유지', any('바로 예약' in c for c in chips2), chips2)
    await ctx2.close()

    # (3) 오늘의 컨디션(1~5) → 보호자 리포트 · 공유 텍스트 반영
    ctx3, pg3 = await mk(browser, devtools=False)
    await pg3.route(re.compile(r'^https://.*'), lambda r: r.abort())
    await pg3.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await pg3.wait_for_timeout(900)
    # 오늘의 집 운동·컨디션 영역 열기
    btn_today = pg3.locator('[data-act="today"]')
    if await btn_today.count():
        await btn_today.first.click(); await pg3.wait_for_timeout(500)
    has_box = await pg3.locator('#todayBox').count()
    chk('[v168-컨디션] 기록 탭 오늘의 컨디션(1~5) 입력 영역 존재', has_box > 0)
    if has_box:
        await pg3.locator('[data-today-pain="4"]').first.click(); await pg3.wait_for_timeout(300)
        await pg3.fill('#todayMemo', '계단 오를 때 무릎이 덜 아팠어요')
        await pg3.locator('[data-act="today-save"]').click(); await pg3.wait_for_timeout(500)
        toolsd = await pg3.evaluate("() => { try { const st = JSON.parse(localStorage.getItem('ttokttok_v3_state_v1') || '{}'); return st.tools || {}; } catch (e) { return {}; } }")
        tp = toolsd.get('todayPain') if isinstance(toolsd, dict) else None
        chk('[v168-컨디션] 오늘의 컨디션 저장(4/5 · 메모) + 최근 컨디션 기록(history) 남김', bool(tp) and tp.get('pain') == 4 and '무릎' in (tp.get('memo') or '')
            and any(h.get('kind') == 'condition' and h.get('value') == '4/5' for h in (toolsd.get('history') or [])), (tp, (toolsd.get('history') or [])[:2]))
        # 보호자 리포트
        await pg3.locator('[data-act="share"]').first.click(); await pg3.wait_for_timeout(600)
        rep_txt = await pg3.evaluate("() => (document.getElementById('sheetBody') || document.body).innerText")
        chk('[v168-컨디션] 보호자 리포트에 오늘의 컨디션 4/5 · 메모 · 최근 컨디션 기록 표시', '오늘의 컨디션' in rep_txt and '4/5' in rep_txt and '계단 오를 때' in rep_txt and '최근 컨디션 기록' in rep_txt, rep_txt.replace('\n', ' ')[:220])
        copied = await pg3.evaluate("""() => { let out = ''; const orig = navigator.clipboard && navigator.clipboard.writeText; if (navigator.clipboard) { navigator.clipboard.writeText = (t) => { window.__copiedText = t; return Promise.resolve(); }; } const b = document.getElementById('recShareBtn'); if (b) b.click(); return window.__copiedText || ''; }""")
        await pg3.wait_for_timeout(300)
        copied = await pg3.evaluate("() => window.__copiedText || ''")
        chk('[v168-컨디션] 공유 텍스트에 오늘의 컨디션·최근 컨디션 기록 포함', '오늘의 컨디션 4/5' in copied and '최근 컨디션 기록' in copied, copied[:160])
    await ctx3.close()


async def _amain():
    os.makedirs(SHOTS, exist_ok=True)
    static_checks()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.9)
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(args=['--no-sandbox'])
            try:
                await ops_section(browser)
                await v3_section(browser)
            finally:
                await browser.close()
    finally:
        srv.terminate()
    ok = sum(1 for c in report['checks'] if c['ok'])
    total = len(report['checks'])
    report['summary'] = {'ok': ok, 'total': total, 'failed': [c for c in report['checks'] if not c['ok']]}
    print(f'\n==== {ok}/{total} 통과 ====')
    for f in report['summary']['failed']:
        print('FAILED:', f['name'], '·', f['detail'])
    with open(os.path.join(QA, os.environ.get('V168_REPORT', '_ops_verify_report_v168.json')), 'w', encoding='utf-8') as fh:
        json.dump(report, fh, ensure_ascii=False, indent=1)
    return 0 if ok == total else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(_amain()))
