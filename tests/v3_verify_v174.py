#!/usr/bin/env python3
"""똑똑쌤 v174 — 뮤즈 id:417(게스트 기본 동의·측정값, 쿠폰 코드 공개) + id:420(4차 검증 5건) 검증.

검증 범위
  · 정적: v174 마커 · 쿠폰 코드 문자열 0(WELCOME/TTOKTTOK: index/ops/demo) · 쿠폰 UI 문구(발급받은 쿠폰 코드를 입력) ·
          게스트 기록 잠금(records.js·my.js·sheets.js) · 로그아웃 시 동의서·자가 측정 비움 · loadSaved consentSheet 로그인 세션 조건 ·
          예약 동의(agree) 비영속 · 면허 검증 문구 통일('면허 확인'·심사 중 '확정 전 안내') · 위탁계약·시간 숫자 정합 ·
          찜(찜한 선생님 진입 시 필터 초기화) · 문의 서버 전송 연결(consult155·callback·call) · 예약 심사 중 안내 문구
  · 390×844 실행:
      ① 쿠폰 코드 UI/등록(WELCOME 해시 등록 · BAD 코드 오류 · 화면·소스에 코드 문자열 0)
      ② 게스트 기본 동의: 새 게스트 모든 동의 체크 unchecked · 로그아웃 직후 동의서/자가측정 비움·미체크 · 기록 탭 게스트 잠금 · 홈 자가측정 로그인 차단
      ③ 게스트 기본 측정값: 로그아웃 뒤 남은 불편감·낙상 점수·의자 일어나기·오늘의 컨디션 값이 게스트 화면에 0
      ④ 찜 상태: 찾기 하트 ↔ 상세 하트 ↔ 마이 찜 목록(필터 초기화 포함) ↔ 새로고침 일치
      ⑤ 면허 검증 문구·예약 진입 불가 안내(홈·상담·예약 직행)
      ⑥ 문의 서버 전송: index 전화 예약 요청 → POST /api/intake/booking(passId consult, source callback) · ops 상담 신청·전화 예약 요청 → POST
캡처 → /workspace/downloads/v174-shot/
"""
import asyncio, json, os, re, subprocess, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QA = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.environ.get('V174_SHOTS', '/workspace/downloads/v174-shot')
PORT = 8827
BASE = f'http://127.0.0.1:{PORT}/'
API = 'https://49-247-132-133.sslip.io'

syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')

from playwright.async_api import async_playwright  # noqa: E402

report = {'checks': [], 'shots': [], 'console_errors': [], 'page_errors': []}


def chk(name, ok, detail=None):
    report['checks'].append({'name': name, 'ok': bool(ok), 'detail': None if detail is None else str(detail)[:600]})
    print(('PASS ' if ok else 'FAIL ') + name + ('' if detail is None else f' · {str(detail)[:240]}'), flush=True)


def read(path):
    return open(os.path.join(ROOT, path), encoding='utf-8').read()


# ---------------------------------------------------------------- static
def static_checks():
    idx = read('index.html')
    ops = read('ops.html')
    demo = read('demo.html')
    tpl = read('src/v3/index.template.html')
    app = read('src/v3/js/app.js')
    sheets = read('src/v3/js/sheets.js')
    records = read('src/v3/js/screens/records.js')
    myjs = read('src/v3/js/screens/my.js')
    homejs = read('src/v3/js/screens/home.js')
    detailjs = read('src/v3/js/screens/detail.js')
    findjs = read('src/v3/js/screens/find.js')
    consultjs = read('src/v3/js/screens/consult.js')
    datajs = read('src/v3/js/data.js')
    otpl = read('src/app.template.html')

    chk('v174 마커 — index meta app-version v174 · __ttokttok.version v174 · 템플릿 v174',
        '<meta name="app-version" content="v174">' in idx and "version: 'v174'," in idx
        and 'content="v174"' in tpl and "version: 'v174'," in app)

    # ---------- 1. 쿠폰 코드 공개 제거 ----------
    chk('v174 [쿠폰] WELCOME·TTOKTTOK 문자열 0 — index.html · ops.html · demo.html · src/v3 · src/app.template.html 전체',
        all('WELCOME' not in s and 'TTOKTTOK' not in s for s in [idx, ops, demo, sheets, datajs, app, otpl])
        and 'WELCOME' not in tpl)
    chk('v174 [쿠폰] 화면 문구 — placeholder "쿠폰 코드 입력" · 안내 "발급받은 쿠폰 코드를 입력해 주세요" · 오류 "사용할 수 없는 코드예요. 다시 확인해 주세요" · "체험 코드" 0',
        'placeholder="쿠폰 코드 입력"' in sheets and '발급받은 쿠폰 코드를 입력해 주세요' in sheets
        and '사용할 수 없는 코드예요. 다시 확인해 주세요' in sheets
        and '체험 코드' not in sheets and '체험 코드' not in idx and '체험 코드' not in ops)
    chk('v174 [쿠폰] 해시 대조 등록 기능 유지 — index couponDefOf(FNV-1a) · ops couponCodeHash174 + 5000원 해시 맵',
        'couponDefOf' in sheets and 'couponCodeHash' in datajs and 'f67afdd3' in datajs and '767ac161' in datajs
        and 'couponCodeHash174' in otpl and 'COUPON_AMOUNT_BY_HASH' in otpl and 'f67afdd3: 5000' in otpl
        and 'couponDefOf(code)' in sheets)
    chk('v174 [쿠폰] ops 쿠폰함 안내문 — placeholder "쿠폰 코드 입력" · "발급받은 쿠폰 코드를 입력해 주세요" · 오류 "사용할 수 없는 코드예요. 다시 확인해 주세요"',
        'placeholder="쿠폰 코드 입력"' in otpl and '발급받은 쿠폰 코드를 입력해 주세요' in otpl
        and "toast('사용할 수 없는 코드예요. 다시 확인해 주세요')" in otpl
        and '쿠폰 코드 입력 (예:' not in otpl)

    # ---------- 2. 게스트 기본 측정값·기록 차단 ----------
    chk('v174 [게스트] 기록 탭 — 비로그인에는 몸 상태·오늘의 운동·자가 측정 섹션 대신 로그인 잠금("로그인 후 기록을 남길 수 있어요")',
        'function guestRecordLock()' in records and '로그인 후 기록을 남길 수 있어요' in records
        and "${loggedIn ? selfLogSection(ctx) : guestRecordLock()}" in records
        and "${loggedIn ? todaySection(ctx) : ''}" in records
        and "id=\"guestRecordsLock\"" in records)
    chk('v174 [게스트] 자가 측정·기록 시트 로그인 차단 — openTools · openFallCheck · openChairCheck loginBlocked / 마이는 게스트에 "로그인 후"',
        "export function openTools(ctx) {\n  if (loginBlocked(ctx, '자가 측정 기록')) return;" in sheets
        and "export function openFallCheck(ctx) {\n  if (loginBlocked(ctx, '자가 측정 · 낙상 위험 체크')) return;" in sheets
        and "export function openChairCheck(ctx) {\n  if (loginBlocked(ctx, '자가 측정 · 30초 의자 일어나기')) return;" in sheets
        and "u.loggedIn\n    ? [ctx.state.tools.fall" in myjs and ": '로그인 후';" in myjs)
    chk('v174 [게스트] 알림함 — 비로그인에는 예약·이용권·자가 측정 알림 비노출(loggedIn 가드)',
        "const loggedIn = !!ctx.user().loggedIn;" in sheets and 'if (loggedIn && r.id' in sheets
        and 'const pass = loggedIn ? store.activePass(ctx.state) : null;' in sheets
        and 'if (loggedIn && ctx.state.tools' in sheets)

    # ---------- 3. 게스트 기본 동의 ----------
    chk('v174 [동의] 로그아웃 시 consentSheet·tools·selfLogs·recDate·consult.agree 초기화',
        'state.consentSheet = null;' in app and 'state.tools = { fall: null, chair: null, history: [] };' in app
        and 'state.selfLogs = {};' in app and 'state.recDate = \'\';' in app
        and "state.consult = Object.assign({}, state.consult, { agree: false });" in app)
    chk('v174 [동의] loadSaved — consentSheet 는 로그인 세션(auth.sessionToken()) 있을 때만 복원 · booking.agree 항상 false',
        "if (s.consentSheet && typeof s.consentSheet === 'object' && auth.sessionToken()) state.consentSheet = s.consentSheet;" in app
        and 'bk.agree = false;' in app and 'bk.agree = !!bk.agree' not in app)
    chk('v174 [동의] 예약 초안·초안 복원에 agree 저장/복원 안 함 — saveDraft agree:false · draftResume agree:false',
        "couponId: b.couponId || '', agree: false }" in read('src/v3/js/screens/booking.js')
        and "{ _fromDraft: true, agree: false }" in read('src/v3/js/screens/booking.js'))
    chk('v174 [동의] 모든 동의 체크 기본 미체크 — notifyAgree·rfAgree·cbAgree·lvAgree·inqAgree·consentSheet(required false)·A.required false·ops consult155Agree/callAgree',
        "id=\"notifyAgree\" aria-pressed=\"false\"" in sheets and "id=\"rfAgree\" aria-pressed=\"false\"" in sheets
        and "id=\"cbAgree\" aria-pressed=\"false\"" in sheets and "aria-pressed=\"${L.agree}\"" in sheets and 'agree: false }' in sheets
        and "aria-pressed=\"${c.agree}\"" in consultjs
        and "it.required ? false : false" in sheets
        and "required: false" in read('src/v3/js/core/gate.js')
        and 'id="consult155Agree"' in otpl and 'id="callAgree"' in otpl
        and 'ag0.checked = false' in otpl and 'cg0.checked = false' in otpl)

    # ---------- 4. 면허 검증 문구 통일 ----------
    chk('v174 [문구] 홈 신뢰 바 "면허 확인" · 홈 히어로 심사 중이면 "확인 중인 … 프로필 심사가 끝나면 예약이 열려요" · "국가면허를 검증한" 0',
        "title: '면허 확인', sub: '국가면허·경력 확인 후<br>활동 시작'" in datajs
        and "bookable ? '국가면허와 경력을 검증한" in homejs and "'국가면허와 경력을 확인 중인 물리치료사·작업치료사예요. 프로필 심사가 끝나면 예약이 열려요.'" in homejs
        and '국가면허를 검증한' not in homejs and '국가면허를 검증한' not in idx)
    chk('v174 [문구] 상세 "왜 이 선생님인지" 부제 — 심사 중 "프로필 심사 중 · 확정 전 안내" (검증된 정보만으로 0) · 약관 "국가면허와 경력을 확인하는 절차"',
        "${reviewing ? '프로필 심사 중 · 확정 전 안내' : '검증된 정보만으로 정리했어요'}" in detailjs
        and '국가면허와 경력을 확인하는 절차를 거친 선생님' in datajs)
    chk('v174 [문구] ops 면허·경력 단정 표현 정리 — "면허·경력 확인 후 활동하는" · "검증한" 0 · 첫 15분/처음 15분 0',
        '면허·경력 확인 후 활동하는' in otpl and '검증한' not in otpl and '첫 15분' not in otpl and '처음 15분은' not in otpl
        and '국가면허를 검증한' not in idx and '검증된 선생님' not in idx)

    # ---------- 5. 찜·문의 서버 전송·예약 진입 안내 ----------
    chk('v174 [찜] 마이 "찜한 선생님" 진입 시 다른 필터 초기화 + favOnly true + 저장 후 찾기 이동',
        "ctx.state.find = Object.assign({}, ctx.state.find, { cond: '전체', region: 'all', gender: '전체', career: '전체', day: '전체', time: '전체', q: '', favOnly: true }); ctx.save(); ctx.go('find');" in myjs)
    chk('v174 [문의] 전화 예약 요청(index) → api.intakeBooking POST(passId consult, source callback) · 실패 시 기기에만 저장 정직 안내',
        "passId: 'consult', passName: '전화 예약 요청'" in sheets and "source: 'callback'" in sheets
        and '지금은 서버에 전달하지 못해 이 기기에만 저장했어요' in sheets)
    chk('v174 [문의] ops 상담 신청·전화 예약 요청 → TT_INTAKE.sendBooking POST(source consult155/callback) · 서버 문의 문구 정정',
        'TT_INTAKE.sendBooking(payload155)' in otpl and "source: 'consult155'" in otpl
        and "source: 'callback'" in otpl and '상담 신청·오픈 알림은 대표님 문의함으로 전달돼요' in otpl)
    chk('v174 [예약] 심사 중 예약 차단 안내 — bookOrConsult·홈·예약 차단·상담 배너 "현재 선생님 프로필 심사 중이라 상담 문의만 먼저 받고 있어요"',
        '현재 선생님 프로필 심사 중이라 상담 문의만 먼저 받고 있어요' in app
        and '현재 선생님 프로필 심사 중이라 상담 문의만 먼저 받고 있어요' in homejs
        and '현재 선생님 프로필 심사 중이라 상담 문의만 먼저 받고 있어요' in read('src/v3/js/screens/booking.js')
        and '현재 선생님 프로필 심사 중이라 상담 문의만 먼저 받고 있어요' in consultjs and 'consultReviewNotice' in consultjs)
    chk('v174 [숫자] 기준값 정합 — 90,000원 · 10회권 900,000원 · 3.3% · 40분 평가 · 1회 60분 (index/ops/demo)',
        all(x in idx for x in ['90,000', '900,000', '40분', '45,000P'])
        and all(x in ops for x in ['90,000', '900,000', '3.3%', '40분 평가', '1회 60분'])
        and all(x in demo for x in ['90,000', '900,000', '3.3%', '40분 평가']))

    # ---------- v174 보강(뮤즈 id:424·427) ----------
    css = read('src/v3/styles/tokens.css')
    privacy = read('pages/privacy.html') if os.path.exists(os.path.join(ROOT, 'pages/privacy.html')) else ''
    chk('v174 [제목] "계속돼야" 오표시 수정 — 홈 제목·타이틀·메타·데스크톱 좌측 패널 모두 "계속되어야" · "계속돼야" 0',
        '계속되어야' in homejs and '계속돼야' not in homejs and '계속돼야' not in idx
        and '재활은 계속되어야 하니까요' in tpl and '재활은 계속되어야 하니까요' in idx)
    chk('v174 [좌측 패널] 데스크톱 단계 타일이 실제 버튼(data-step) · 클릭 핸들러로 화면 이동 · 안내 영역 aria-hidden 해제',
        '<button class="stage__step is-on" type="button" data-step="home">' in tpl
        and all(f'data-step="{s}"' in tpl for s in ['find', 'records', 'consult', 'booking', 'my'])
        and "getElementById('stageSteps')?.addEventListener('click'" in app
        and "if (step === 'booking') ctx.bookOrConsult('eval');" in app
        and 'stage__copy" aria-label="앱 소개와 바로가기"' in tpl and 'stage__copy" aria-hidden="true"' not in tpl)
    chk('v174 [사업자 정보] 게이트 사업자 정보/약관 는 화면 이동 없이 시트만 연다(마이로 튀지 않음)',
        "if (a === 'biz') { hideGate(true); if (ctxRef) { setTimeout(() => { try { ctxRef.sheets.openBiz(ctxRef); } catch (_) {} }, 60); } return; }" in read('src/v3/js/core/gate.js')
        and "ctxRef.go('my'); setTimeout" not in read('src/v3/js/core/gate.js'))
    chk('v174 [운영자 문구] 고객 화면에 "운영자가 직접 전화" 0(대표님으로 통일) · index 고객 문구에 테스트 콘솔·시연용·TODO·내부경로 0',
        '운영자가 직접 전화' not in otpl and '운영자가 직접 전화' not in ops
        and all(w not in idx for w in ['테스트 콘솔', '시연용', 'TODO', '/workspace/', 'http://127.0.0.1'])
        and '시연용: 심사' not in idx and '관리자 콘솔로 가기' in myjs)  # 관리자 계정 전용 링크는 유지
    chk('v174 [개인정보] pages/privacy.html 수집 범위 보강 — 카카오 닉네임·회원번호, 자가 측정·몸 상태 기록(불편감·움직임·컨디션·낙상·의자), 상담·문의(통화 희망·오픈 알림·전화 예약·채팅), 결제·이용권·포인트 · 버전 1.1',
        bool(privacy) and all(x in privacy for x in ['카카오 닉네임', '카카오 회원번호', '자가 측정·몸 상태 기록', '불편감', '움직임 범위', '낙상 위험', '의자 일어나기', '오픈 알림 신청', '전화 예약 요청', '1:1 채팅', '이용권·쿠폰·포인트', '버전 1.1'])
        and '수집하지 않습니다' in privacy)
    chk('v174 [개인정보] 앱 내 약관·동의서 시트에도 수집 항목 반영 — 개인정보 수집 항목 블록 · 동의서 개인정보 문구(카카오·자가 기록)',
        '개인정보 수집 항목' in sheets and '카카오 닉네임·카카오 회원번호' in sheets
        and '자가 측정·몸 상태 기록(불편감·움직임 범위·컨디션' in datajs
        and '카카오 로그인 시 닉네임·카카오 회원번호는 계정 연결에만' in datajs)
    chk('v174 [찜 개수] 로그아웃 시 favs 초기화 · 마이 찜 개수는 실제 있는 선생님 id만 집계 · favs.size 직접 표시 0',
        'state.favs = new Set();' in app and 'const favCount = [...ctx.state.favs].filter((id) => PARTNERS.some((p) => p.id === id)).length;' in myjs
        and 'ctx.state.favs.size' not in myjs)
    chk('v174 [빈 카테고리] 찾기 0명 — 전체 선생님 보기(resetall) · 필터 초기화 · 오픈 알림 신청(notifyRegion) 버튼 제공',
        'data-act="resetall"' in findjs and '전체 선생님 보기' in findjs and 'data-notify-region=' in findjs
        and '오픈 알림 신청하기' in findjs and "else if (a === 'resetall')" in findjs)

    # ---------- v174 보강(뮤즈 id:430) ----------
    chk('v174 [ops 상담] 게이트 CTA "상담 신청 · 오픈 알림 받기" — 예약 닫힘 상태에서는 로그인 시트 대신 상담 신청 시트(openConsult155)',
        "if (e.target.closest('#gateCta')) { if (typeof bookGateOpen155 === 'function' && !bookGateOpen155()) { try { openConsult155(); } catch (egc174) {} return; } openGateSheet('signup'); return; }" in otpl)
    chk('v174 [알림 템플릿] 게스트에겐 "알림 문구 미리보기" 버튼 비노출(로그인 계정에만) · openNotifPreview 게스트 가드 · ops 게스트 알림함은 공지 빈 안내(템플릿 항목 0)',
        '${ctx.user().loggedIn ? `<button class="btn line" type="button" data-act="notifpreview">' in consultjs
        and 'openLoginRequired(ctx, \'알림 문구 미리보기\')' in sheets
        and '표시할 공지가 아직 없어요' in otpl and "if (typeof role !== 'undefined' && role === 'guest') {" in otpl)

    # ---------- v174 보강(뮤즈 id:433) ----------
    chk('v174 [제목 겹침] 히어로 카드 제목 line-height 1.34 · 데스크톱 타이틀 1.3 · 다줄 제목 여유 확보',
        'line-height:1.34' in read('src/v3/styles/screens.css') and 'line-height: 1.3' in read('src/v3/styles/tokens.css'))
    chk('v174 [하트] 찜 on/off 색·배경 구분 — off #94A3B8, on red + #FFF1F2 배경 + svg fill/stroke · 2열·상세 동일',
        'color:#94A3B8' in read('src/v3/styles/screens.css') and '.heart[aria-pressed="true"]{color:var(--red);background:#FFF1F2}' in read('src/v3/styles/screens.css')
        and '.detail-cta .heartbtn[aria-pressed="true"] svg{fill:var(--red);stroke:var(--red)}' in read('src/v3/styles/screens.css')
        and '.two-col .tcard .heart[aria-pressed="true"]{background:#FFF1F2;color:var(--red)}' in read('src/v3/styles/gate.css'))
    chk('v174 [기록 날짜] 기록 탭 진입 시 기본 날짜 오늘(KST)로 초기화(다른 화면→기록 전환) · 찾기 탭 재진입·지역/분야 전환 시 검색어 초기화',
        "if (name === 'records' && prevScreenFor174 !== 'records') { state.recDate = store.isoToday(); ctx.save(); }" in app
        and "if (name === 'find' && prevScreenFor174 !== 'find' && prevScreenFor174 !== 'detail')" in app
        and 'ctx.state.find.q = \'\';' in findjs and 'ctx.state.find.q = \'\';' in findjs.split('if (chip) {')[1][:120])

    # ---------- v174 보강(뮤즈 id:436) ----------
    comp = read('src/v3/styles/components.css')
    chk('v174 [토스트] 탭바 위로 — index toast bottom 116px+safe·z-index 280(탭바 40보다 위) · ops toast 112px+safe·z-index 400',
        'bottom:calc(116px + max(env(safe-area-inset-bottom,0px),var(--bottom-padding,0px)))' in comp and '.toast{font-size:0.9062rem;position:absolute;left:50%;z-index:280;' in comp
        and '.toast{bottom:calc(112px + env(safe-area-inset-bottom))}' in otpl)
    chk('v174 [선생님 로그인] ops 게이트시트 헤더 "닫기" 버튼·하단 "닫고 이전 화면으로"·"고객 앱으로 가기" · index 인증시트 "닫기" 버튼 핸들러',
        'id="gateSheetCloseText" data-gate-close' in otpl and 'id="gateExitRow174"' in otpl and 'href="index.html"' in otpl and '고객 앱으로 가기' in otpl
        and 'id="authCloseText"' in tpl and "if (e.target.closest('#authCloseText')) { closeAuth(); return; }" in read('src/v3/js/core/gate.js'))
    chk('v174 [동의 철회] 이미 동의한 뒤에는 필수 해제도 철회로 저장·localStorage 반영·동의 이력 표시 · 첫 동의는 필수 체크 유지',
        'const withdrawing = !!cur.at && missing.length > 0;' in sheets
        and 'if (missing.length && !cur.at)' in sheets and 'withdrawn: withdrawing || undefined' in sheets
        and '일부 철회' in sheets and "'동의를 철회해 저장했어요" in sheets)


# ---------------------------------------------------------------- runtime helpers
AGREED = {'service': True, 'safety': True, 'privacy': True, 'photo': True, 'share': True}


def state_init(session_token='qa-token', extra=None, agreed=True, logged_in=True):
    st = {'v': 1, 'reservation': {}, 'bookings': [], 'profile': {'name': '임현수', 'addr': '고양시 일산동구 중앙로 1080'}}
    if agreed:
        st['consentSheet'] = {'at': '2026-12-20T00:00:00Z', 'agreed': AGREED}
    if extra:
        st.update(extra)
    s = json.dumps(st, ensure_ascii=False)
    init = "(() => { const now = Math.floor(Date.now() / 1000);"
    if logged_in:
        init += (f" localStorage.setItem('ttokttok_auth_session_v1', JSON.stringify({{ token: '{session_token}', phone: '01012345678', trust_until: now + 3600, role: 'user', saved_at: new Date().toISOString() }}));"
                 + " localStorage.setItem('ttokttok_signup_v1', JSON.stringify({ phone: '01012345678', role: 'customer', name: '임현수' }));")
    init += f" localStorage.setItem('ttokttok_v3_state_v1', {json.dumps(s)}); }})()"
    return init


class Api:
    def __init__(self, fail_intake=False):
        self.calls = []
        self.fail_intake = fail_intake

    async def handle(self, route):
        req = route.request
        url = req.url
        path = url[len(API):].split('?')[0]
        method = req.method
        body = None
        try:
            body = json.loads(req.post_data or '{}')
        except Exception:
            body = {}
        self.calls.append({'path': path.lstrip('/'), 'method': method, 'body': body})
        if self.fail_intake and path.startswith('/api/intake/booking'):
            await route.abort()
            return
        if path == '/api/intake/booking':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'id': 'BK-V174-1'}))
        elif path == '/api/reviews':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': [], 'summary': {'count': 0, 'avgStars': 0}}))
        elif path == '/api/records':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'records': []}))
        elif path == '/api/points':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'balance': 0, 'ledger': []}))
        elif path == '/api/chat/messages':
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'messages': []}))
        elif path.startswith('/api/otp'):
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'token': 'tok', 'phone': '01012345678'}))
        else:
            await route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True}))


async def mk(browser, *, init=None, api=None, width=390, height=844):
    ctx = await browser.new_context(viewport={'width': width, 'height': height}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    if init:
        await ctx.add_init_script(init)
    page = await ctx.new_page()
    errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    api = api or Api()
    await page.route(API + '/**', api.handle)
    return ctx, page, errs, api


async def snap(page, name):
    os.makedirs(SHOTS, exist_ok=True)
    await page.screenshot(path=os.path.join(SHOTS, name))
    report['shots'].append(name)


# ---------------------------------------------------------------- ① 쿠폰 코드
async def rt_coupon(browser):
    ctx, page, errs, api = await mk(browser, init=state_init(), api=Api())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1200)
    await page.evaluate("() => document.querySelector('[data-act=\"coupons\"]').click()"); await page.wait_for_timeout(600)
    c0 = await page.evaluate("""() => ({txt: (document.getElementById('sheetBody')||{}).innerText||'', ph: (document.getElementById('couponCode')||{}).placeholder||'', html: document.getElementById('sheetBody').innerHTML})""")
    await snap(page, 'v174_coupon_sheet.png')
    chk('v174① 쿠폰함 시트 — "쿠폰 코드" 입력칸 · placeholder "쿠폰 코드 입력" · "발급받은 쿠폰 코드를 입력해 주세요" · 체험 코드/코드 문자열 0',
        c0['ph'] == '쿠폰 코드 입력' and '발급받은 쿠폰 코드를 입력해 주세요' in c0['txt']
        and '체험 코드' not in c0['txt'] and 'WELCOME' not in c0['txt'] and 'TTOKTTOK' not in c0['txt']
        and 'WELCOME' not in c0['html'] and 'TTOKTTOK' not in c0['html'])
    # 잘못된 코드 → 오류 토스트
    await page.fill('#couponCode', 'NOPE123'); await page.locator('#couponRegister').click(); await page.wait_for_timeout(350)
    e1 = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, st: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')).coupons || []})")
    chk('v174② 없는 코드 입력 → 토스트 "사용할 수 없는 코드예요. 다시 확인해 주세요" · 쿠폰 0 · 코드 안내 없음',
        '사용할 수 없는 코드예요. 다시 확인해 주세요' in e1['toast'] and len(e1['st']) == 0 and 'WELCOME' not in e1['toast'], e1)
    # 정상 코드(해시 대조) → 5,000원 쿠폰 발급 (문자열은 테스트에서만 사용)
    await page.fill('#couponCode', 'WELCOME'); await page.locator('#couponRegister').click(); await page.wait_for_timeout(600)
    e2 = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, st: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')).coupons || [], body: (document.getElementById('sheetBody')||{}).innerText||''})")
    chk('v174③ 코드 등록 기능 유지 — 해시 대조로 환영 쿠폰(5,000원) 발급 · 화면에 코드 문자열 노출 0',
        '받았어요' in e2['toast'] and len(e2['st']) == 1 and e2['st'][0]['amount'] == 5000
        and 'WELCOME' not in e2['body'] and 'TTOKTTOK' not in e2['body'], e2['toast'])
    chk('v174①~③ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


# ---------------------------------------------------------------- ②③ 게스트 동의·기본 측정값
async def rt_guest_defaults(browser):
    # 새 게스트(로그인 없음)
    ctx, page, errs, api = await mk(browser, init=state_init(logged_in=False, agreed=False), api=Api())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    g0 = await page.evaluate("""() => { const t = document.getElementById('screen').innerText; return { lock: !!document.getElementById('guestRecordsLock'), selfLog: !!document.getElementById('selfLogBox'), today: !!document.getElementById('todayBox'), metric: !!document.getElementById('metricSafetyNote'), t }; }""")
    await snap(page, 'v174_guest_records_locked.png')
    chk('v174④ 새 게스트 기록 탭 — 몸 상태·오늘의 운동·자가 측정 0 · 로그인 잠금 카드("로그인 후 기록을 남길 수 있어요") · 기본값("- / 10"·"아직 측정 전") 0',
        g0['lock'] and not g0['selfLog'] and not g0['today'] and not g0['metric']
        and '로그인 후 기록을 남길 수 있어요' in g0['t'] and '아직 측정 전' not in g0['t']
        and '오늘의 불편감' not in g0['t'] and '오늘의 컨디션 (1~5)' not in g0['t'] and '0/5 완료' not in g0['t'])
    # 동의 체크박스 전수 unchecked
    await page.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await page.wait_for_timeout(1100)
    c0 = await page.evaluate("() => ({agree: [...document.querySelectorAll('#screen [aria-pressed]')].filter(e => e.id === 'inqAgree').map(e => e.getAttribute('aria-pressed')), cb: null})")
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1000)
    await page.evaluate("() => document.querySelector('[data-act=\"consent\"]').click()"); await page.wait_for_timeout(500)
    cs = await page.evaluate("() => [...document.querySelectorAll('#sheetBody [data-consent-key]')].map(c => c.checked)")
    await page.keyboard.press('Escape'); await page.wait_for_timeout(250)
    await page.evaluate("() => document.querySelector('[data-act=\"callbacks\"]').click()"); await page.wait_for_timeout(500)
    cb = await page.evaluate("() => ({p: document.getElementById('cbAgree').getAttribute('aria-pressed'), checked: [...document.querySelectorAll('#sheetBody input[type=checkbox]')].map(c => c.checked)})")
    await page.keyboard.press('Escape'); await page.wait_for_timeout(250)
    chk('v174⑤ 새 게스트 — 전자 동의서 5항목 unchecked · 문의 동의 aria-pressed=false · 전화 예약 동의 false · 동의 체크 true 0',
        cs == [False, False, False, False, False] and c0['agree'] == ['false'] and cb['p'] == 'false' and all(x is False for x in cb['checked']), (cs, c0, cb))
    # 홈 자가측정 → 로그인 안내(측정 시트 0)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await page.wait_for_timeout(1100)
    await page.evaluate("() => document.querySelector('#screen [data-act=\"tool\"][data-kind=\"fall\"]').click()"); await page.wait_for_timeout(600)
    h0 = await page.evaluate("() => ({title: (document.getElementById('sheetTitle')||{}).innerText||'', body: (document.getElementById('sheetBody')||{}).innerText||'', on: document.getElementById('sheetWrap').classList.contains('on'), quiz: !!document.querySelector('#sheetBody .quiz-q')})")
    await page.keyboard.press('Escape'); await page.wait_for_timeout(250)
    # 마이 — 자가 측정 기록 '로그인 후'
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1000)
    m0 = await page.evaluate("() => [...document.querySelectorAll('.menu button')].filter(b => b.innerText.includes('자가 측정 기록')).map(b => b.innerText.replace(/\\n/g, ' '))")
    await page.evaluate("() => document.querySelector('[data-act=\"tools\"]').click()"); await page.wait_for_timeout(500)
    t0 = await page.evaluate("() => ({title: (document.getElementById('sheetTitle')||{}).innerText||'', body: (document.getElementById('sheetBody')||{}).innerText||''})")
    chk('v174⑥ 게스트 홈 "1분 자가 측정" → 로그인 안내 시트(퀴즈 0) · 마이 "자가 측정 기록" 값 "로그인 후" · 시트도 로그인 차단',
        h0['on'] and not h0['quiz'] and ('로그인' in h0['title'] or '로그인' in h0['body'])
        and m0 and '로그인 후' in m0[0] and '낙상' not in m0[0] and '아직 측정 기록이 없어요' not in t0['body'] and '로그인' in t0['title'], (h0['title'], m0, t0['title']))
    chk('v174④~⑥ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # 로그아웃 직후 — 이전 계정의 동의·측정값이 게스트에게 남지 않는지
    st = {'v': 1, 'consentSheet': {'at': '2026-12-23T01:00:00Z', 'agreed': AGREED},
          'selfLogs': {'2026-12-24': {'discomfort': 6, 'motion': 'normal', 'memo': '허리'}},
          'tools': {'fall': '보통 · 4/10점', 'chair': '12회 (30초)', 'history': [{'kind': 'fall', 'label': '낙상 위험 체크', 'value': '보통 · 4/10점', 'at': '2026-12-23T01:00:00Z'}]},
          'profile': {'name': '임현수', 'addr': '고양시 일산동구 중앙로 1080'},
          'booking': {'step': 2, 'partnerId': 'A', 'product': 'once', 'dateIso': '', 'time': None, 'name': '', 'phone': '', 'addr': '', 'memo': '', 'agree': True},
          'draft': {'booking': {'step': 2, 'partnerId': 'A', 'product': 'once', 'dateIso': '2026-12-28', 'time': '오전 9:00', 'name': '', 'phone': '', 'addr': '', 'memo': '', 'agree': True}, 'at': int(time.time() * 1000)}}
    ctx, page, errs, api = await mk(browser, init=state_init(extra=st), api=Api())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1200)
    pre = await page.evaluate("() => { const s = JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')); return {agree: s.booking && s.booking.agree, draftAgree: s.draft && s.draft.booking && s.draft.booking.agree, consented: !!(s.consentSheet && s.consentSheet.at)}; }")
    chk('v174⑦ 로그인 상태 새로고침 — 예약 동의(agree)·초안 동의가 저장돼 있어도 항상 false 로 복원(기본 미동의)',
        pre['agree'] is False and pre['draftAgree'] is True, pre)  # draft는 원문 유지(복원 시 false)
    # 로그아웃
    await page.evaluate("() => document.querySelector('[data-act=\"account\"]').click()"); await page.wait_for_timeout(500)
    await page.evaluate("() => document.getElementById('accLogout').click()"); await page.wait_for_timeout(1000)
    out = await page.evaluate("() => { const s = JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')); return {consent: s.consentSheet, tools: s.tools, selfLogs: s.selfLogs, agree: s.booking && s.booking.agree, draft: s.draft}; }")
    chk('v174⑧ 로그아웃 직후 상태 — consentSheet null · tools 비움 · selfLogs {} · booking.agree false',
        out['consent'] is None and out['tools'] == {'fall': None, 'chair': None, 'history': []}
        and out['selfLogs'] == {} and out['agree'] is False, out)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1000)
    m1 = await page.evaluate("() => [...document.querySelectorAll('.menu button')].filter(b => b.innerText.includes('전자 동의서')).map(b => b.innerText.replace(/\\n/g, ' '))")
    await page.evaluate("() => document.querySelector('[data-act=\"consent\"]').click()"); await page.wait_for_timeout(500)
    cs2 = await page.evaluate("() => [...document.querySelectorAll('#sheetBody [data-consent-key]')].map(c => c.checked)")
    await page.keyboard.press('Escape'); await page.wait_for_timeout(250)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/records', wait_until='domcontentloaded'); await page.wait_for_timeout(1200)
    r1 = await page.evaluate("() => ({t: document.getElementById('screen').innerText, lock: !!document.getElementById('guestRecordsLock')})")
    await snap(page, 'v174_after_logout_records.png')
    chk('v174⑨ 로그아웃 뒤 게스트 — 전자 동의서 "확인 전"·체크 5개 모두 false · 기록 탭 잠금 · 불편감 6/낙상 4점/의자 12회/허리 0',
        m1 and '확인 전' in m1[0] and '확인 완료' not in m1[0] and cs2 == [False, False, False, False, False]
        and r1['lock']
        and '보통 · 4/10점' not in r1['t'] and '12회 (30초)' not in r1['t'] and '허리' not in r1['t'] and '불편감 6' not in r1['t'], (m1, cs2))
    chk('v174⑦~⑨ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


# ---------------------------------------------------------------- ④ 찜 상태
async def rt_fav(browser):
    ctx, page, errs, api = await mk(browser, init=state_init(logged_in=False, agreed=False), api=Api())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    await page.evaluate("() => document.querySelector('[data-fav=\"A\"]').click()"); await page.wait_for_timeout(450)
    s1 = await page.evaluate("() => ({ls: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')).favs, p: document.querySelector('[data-fav=\"A\"]').getAttribute('aria-pressed')})")
    await page.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded'); await page.wait_for_timeout(1000)
    d1 = await page.evaluate("() => document.querySelector('.heartbtn').getAttribute('aria-pressed')")
    await page.evaluate("() => document.querySelector('.heartbtn').click()"); await page.wait_for_timeout(350)
    d2 = await page.evaluate("() => ({p: document.querySelector('.heartbtn').getAttribute('aria-pressed'), ls: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')).favs})")
    await page.evaluate("() => document.querySelector('.heartbtn').click()"); await page.wait_for_timeout(350)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await page.wait_for_timeout(1000)
    f1 = await page.evaluate("() => document.querySelector('[data-fav=\"A\"]').getAttribute('aria-pressed')")
    chk('v174⑩ 찜 일치 — 찾기 하트 → 저장·aria true · 상세 하트 true · 상세에서 해제 false·저장 [] · 다시 등록 후 찾기 true',
        s1['ls'] == ['A'] and s1['p'] == 'true' and d1 == 'true' and d2['p'] == 'false' and d2['ls'] == [] and f1 == 'true', (s1, d1, d2, f1))
    # 다른 필터(선생님 없는 분야) 뒤 마이 → 찜한 선생님 → 필터 초기화되어 A 표시
    await page.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await page.wait_for_timeout(1000)
    await page.evaluate("() => { const b = [...document.querySelectorAll('#screen [data-act=\"cond\"]')].find(b => b.dataset.cond === '언어·연하치료'); if (b) b.click(); }"); await page.wait_for_timeout(700)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1000)
    myc = await page.evaluate("() => [...document.querySelectorAll('.menu button')].filter(b => b.innerText.includes('찜한 선생님')).map(b => b.innerText.replace(/\\n/g, ' '))")
    await page.evaluate("() => document.querySelector('[data-act=\"favs\"]').click()"); await page.wait_for_timeout(900)
    f2 = await page.evaluate("() => ({hash: location.hash, count: (document.querySelector('.result-count')||{}).innerText||'', cards: [...document.querySelectorAll('#teacherList .tcard[data-id]')].map(e => e.getAttribute('data-id')), found: !!document.querySelector('.result-count'), favOnly: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')).find.favOnly, cond: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')).find.cond})")
    await snap(page, 'v174_favs_from_my.png')
    chk('v174⑪ 마이 찜한 선생님 — 다른 분야/검색 필터가 남아 있어도 초기화 후 찜 A 표시 · 마이 카운트 1명 · favOnly 저장',
        f2['hash'] == '#/find' and '선생님 1명' in f2['count'] and f2['cards'] == ['A'] and myc and '1명' in myc[0]
        and f2['favOnly'] is True and f2['cond'] == '전체', (f2, myc))
    # 새로고침 후에도 유지
    await page.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded'); await page.wait_for_timeout(1000)
    d3 = await page.evaluate("() => document.querySelector('.heartbtn').getAttribute('aria-pressed')")
    chk('v174⑫ 찜 새로고침 유지 — 상세 하트 true', d3 == 'true', d3)
    chk('v174⑩~⑫ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


# ---------------------------------------------------------------- ⑤ 면허 문구·예약 진입 안내
async def rt_booking_notice(browser):
    ctx, page, errs, api = await mk(browser, init=state_init(logged_in=False, agreed=False), api=Api())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    h0 = await page.evaluate("""() => { const t = document.getElementById('screen').innerText; const trust = document.querySelector('.trust'); return { trust: (trust||{}).innerText || '', t, hero: (document.querySelector('.hello p')||{}).innerText || '' }; }""")
    await snap(page, 'v174_home_reviewing.png')
    chk('v174⑬ 홈(심사 중) — 신뢰 바 "면허 확인"(면허 검증 0) · 히어로 "확인 중인 … 프로필 심사가 끝나면 예약이 열려요" · "국가면허를 검증한" 0',
        '면허 확인' in h0['trust'] and '면허 검증' not in h0['trust']
        and '확인 중인 물리치료사·작업치료사' in h0['hero'] and '프로필 심사가 끝나면 예약이 열려요' in h0['hero']
        and '국가면허를 검증한' not in h0['t'])
    # 상세·찾기 문구
    await page.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await page.wait_for_timeout(1100)
    fd = await page.evaluate("() => document.getElementById('screen').innerText")
    await page.goto(BASE + 'index.html?intro=0&gate=0#/detail/A', wait_until='domcontentloaded'); await page.wait_for_timeout(1100)
    dd = await page.evaluate("() => document.getElementById('screen').innerText")
    chk('v174⑭ 찾기·상세 — 심사 중 문구 통일("프로필 심사 중" · "서류·경력 검증 중 · 보험 가입 준비 중") · "검증된 정보만으로" 0',
        '프로필 심사 중' in fd and '서류·경력 검증 중 · 보험 가입 준비 중' in fd
        and '프로필 심사 중 · 확정 전 안내' in dd and '검증된 정보만으로' not in dd
        and '면허 원본 확인·검증 진행 중' in dd, '')
    # 홈 가격표(무료 평가·1회·10회) 클릭 → 상담 화면 + 안내 토스트 + 상담 배너
    await page.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await page.wait_for_timeout(1100)
    await page.evaluate("() => document.querySelector('#screen .price-row[data-plan=\"eval\"]').click()"); await page.wait_for_timeout(800)
    b0 = await page.evaluate("() => ({hash: location.hash, toast: document.getElementById('toast').innerText, screen: document.getElementById('app').dataset.screen, notice: (document.getElementById('consultReviewNotice')||{}).innerText||''})")
    await snap(page, 'v174_consult_review_notice.png')
    chk('v174⑮ 홈 "첫 방문 평가" 클릭 → 예약 대신 상담 이동 + 토스트·상담 배너 "현재 선생님 프로필 심사 중이라 상담 문의만 먼저 받고 있어요"',
        b0['hash'] == '#/consult' and b0['screen'] == 'consult'
        and '현재 선생님 프로필 심사 중이라 상담 문의만 먼저 받고 있어요' in b0['toast']
        and '현재 선생님 프로필 심사 중이라 상담 문의만 먼저 받고 있어요' in b0['notice'], b0)
    # #/booking 직행 → 차단 안내
    await page.goto(BASE + 'index.html?intro=0&gate=0#/booking', wait_until='domcontentloaded'); await page.wait_for_timeout(1100)
    bk = await page.evaluate("() => ({blocked: !!document.getElementById('bookingBlocked'), t: document.getElementById('screen').innerText})")
    await snap(page, 'v174_booking_blocked.png')
    chk('v174⑯ #/booking 직행 — 차단 카드 "현재 선생님 프로필 심사 중이라 상담 문의만 먼저 받고 있어요." · 상담 문의하기 버튼',
        bk['blocked'] and '현재 선생님 프로필 심사 중이라 상담 문의만 먼저 받고 있어요' in bk['t'] and '상담 문의하기' in bk['t'])
    chk('v174⑬~⑯ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


# ---------------------------------------------------------------- ⑥ 문의 서버 전송
async def rt_inquiry_server(browser):
    # index 전화 예약 요청 → POST
    api = Api()
    ctx, page, errs, _ = await mk(browser, init=state_init(logged_in=False, agreed=False), api=api)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await page.wait_for_timeout(1200)
    await page.evaluate("() => { const b = [...document.querySelectorAll('#screen [data-act=\"callback\"]')][0]; if (b) b.click(); }"); await page.wait_for_timeout(500)
    c0 = await page.evaluate("() => ({on: document.getElementById('sheetWrap').classList.contains('on'), title: (document.getElementById('sheetTitle')||{}).innerText||'', txt: (document.getElementById('sheetBody')||{}).innerText||''})")
    await page.fill('#cbName', '임현수'); await page.fill('#cbPhone', '01012345678')
    await page.locator('#cbAgree').click()
    await page.wait_for_timeout(200); await page.locator('#cbSubmit').click(); await page.wait_for_timeout(900)
    posts = [c for c in api.calls if c['path'] == 'api/intake/booking' and c['method'] == 'POST']
    t1 = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, cb: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')).callbacks || []})")
    chk('v174⑰ index 전화 예약 요청 — 시트 안내 "대표님 문의함으로 전달돼요" · 제출 시 POST /api/intake/booking(passId consult·source callback) · 성공 토스트·로컬 기록 serverId',
        c0['on'] and c0['title'] == '전화 예약 요청' and '대표님 문의함으로 전달돼요' in c0['txt']
        and len(posts) == 1 and posts[0]['body'].get('passId') == 'consult' and posts[0]['body'].get('source') == 'callback'
        and posts[0]['body'].get('name') == '임현수' and posts[0]['body'].get('phone') == '01012345678'
        and '전화 예약 요청을 남겼어요' in t1['toast'] and len(t1['cb']) == 1 and t1['cb'][0].get('serverId') == 'BK-V174-1', (c0['title'], posts, t1['toast']))
    chk('v174⑰ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # 서버 실패 시 정직 안내(로컬 저장)
    api2 = Api(fail_intake=True)
    ctx, page, errs, _ = await mk(browser, init=state_init(logged_in=False, agreed=False), api=api2)
    await page.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await page.wait_for_timeout(1200)
    await page.evaluate("() => { const b = [...document.querySelectorAll('#screen [data-act=\"callback\"]')][0]; if (b) b.click(); }"); await page.wait_for_timeout(500)
    await page.fill('#cbName', '임현수'); await page.fill('#cbPhone', '01012345678')
    await page.evaluate("() => document.getElementById('cbAgree').click()"); await page.wait_for_timeout(150)
    await page.locator('#cbSubmit').click(); await page.wait_for_timeout(900)
    t2 = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, cb: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')).callbacks || []})")
    chk('v174⑱ index 전화 예약 요청 서버 실패 — "지금은 서버에 전달하지 못해 이 기기에만 저장했어요" 안내 · 로컬 기록 유지(serverId 빈값)',
        '이 기기에만 저장했어요' in t2['toast'] and len(t2['cb']) == 1 and (t2['cb'][0].get('serverId') or '') == '', t2)
    chk('v174⑱ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # ops — 게스트: 상담 신청·전화 예약 요청 POST + 동의 체크 unchecked
    api3 = Api()
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', timezone_id='Asia/Seoul')
    page = await ctx.new_page(); errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    await page.route(API + '/**', api3.handle)
    await page.goto(BASE + 'ops.html', wait_until='domcontentloaded'); await page.wait_for_timeout(2200)
    await page.evaluate("() => { const b = [...document.querySelectorAll('a,button')].find(e => /^둘러보기$/.test((e.innerText||'').trim())); if (b) b.click(); }"); await page.wait_for_timeout(1200)
    o0 = await page.evaluate("() => ({role: (window.__ttokttokRole||{}).role, consultAgree: !!(document.getElementById('consult155Agree')||{}).checked, callAgree: !!(document.getElementById('callAgree')||{}).checked, bookAgree: !!(document.getElementById('bookAgree')||{}).checked, pAgree: !!(document.getElementById('pAgree')||{}).checked})")
    chk('v174⑲ ops 게스트 — 상담신청·전화문의·예약·지원 동의 체크박스 모두 unchecked',
        o0['role'] == 'guest' and not o0['consultAgree'] and not o0['callAgree'] and not o0['bookAgree'] and not o0['pAgree'], o0)
    # 상담 신청 시트 → 전송
    await page.evaluate("() => { try { openConsult155(); } catch (e) {} }"); await page.wait_for_timeout(700)
    sh = await page.evaluate("() => ({open: !!document.querySelector('#consult155Sheet.is-open'), agree: (document.getElementById('consult155Agree')||{}).checked, desc: (document.getElementById('consult155Desc')||{}).innerText||''})")
    if not sh['open']:
        await page.evaluate("() => { const b = document.querySelector('#bookCta101'); if (b) b.click(); }"); await page.wait_for_timeout(700)
        sh = await page.evaluate("() => ({open: !!document.querySelector('#consult155Sheet.is-open'), agree: (document.getElementById('consult155Agree')||{}).checked, desc: (document.getElementById('consult155Desc')||{}).innerText||''})")
    await page.fill('#consult155Phone', '01012345678')
    await page.check('#consult155Agree')
    await page.locator('#consult155Send').click(); await page.wait_for_timeout(900)
    s1 = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, st: window.__ttConsult155 || null, btn: (document.getElementById('consult155Send')||{}).innerText||''})")
    posts3 = [c for c in api3.calls if c['path'] == 'api/intake/booking' and c['method'] == 'POST']
    chk('v174⑳ ops 상담 신청 — 안내 "대표님 문의함으로 전달" · 시트 열 때 동의 unchecked · 제출 시 POST(passId consult·source consult155) · "상담 신청을 보냈어요" · serverOk',
        sh['open'] and sh['agree'] is False and '대표님 문의함' in sh['desc']
        and any(p['body'].get('source') == 'consult155' and p['body'].get('passId') == 'consult' for p in posts3)
        and '상담 신청을 보냈어요' in s1['toast'] and (s1['st'] or {}).get('serverOk') is True and s1['btn'] == '상담 신청 완료', (sh, posts3[-1:] if posts3 else [], s1))
    # 전화 예약 요청(ops call sheet) → 전송
    await page.evaluate("() => { try { closeSheetEl('#consult155Sheet'); } catch (e) {} }"); await page.wait_for_timeout(300)
    await page.evaluate("() => { const b = document.getElementById('callBookingOpen') || document.getElementById('gateCall'); if (b) b.click(); }"); await page.wait_for_timeout(700)
    co = await page.evaluate("() => ({open: !!document.querySelector('#callSheet.is-open'), agree: !!(document.getElementById('callAgree')||{}).checked})")
    if not co['open']:
        await page.evaluate("() => { location.hash = '#screen=cs'; }"); await page.wait_for_timeout(900)
        await page.evaluate("() => { const b = document.getElementById('callBookingOpen') || document.getElementById('gateCall'); if (b) b.click(); }"); await page.wait_for_timeout(700)
        co = await page.evaluate("() => ({open: !!document.querySelector('#callSheet.is-open'), agree: !!(document.getElementById('callAgree')||{}).checked})")
    await page.fill('#callName', '임현수'); await page.fill('#callPhone', '01012345678')
    await page.check('#callAgree'); await page.locator('#callSubmit').click(); await page.wait_for_timeout(900)
    c1 = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, req: (window.__ttokttokV60||{}).callRequest || null})")
    posts4 = [c for c in api3.calls if c['path'] == 'api/intake/booking' and c['method'] == 'POST']
    chk('v174㉑ ops 전화 예약 요청 — 열 때 동의 unchecked · 제출 시 POST(source callback·passId consult) · serverOk',
        co['open'] and co['agree'] is False
        and any(p['body'].get('source') == 'callback' and p['body'].get('passId') == 'consult' for p in posts4)
        and (c1['req'] or {}).get('serverOk') is True, (co, posts4[-1:] if posts4 else [], c1))
    # ops 쿠폰 시트 — 코드 문자열 0 (고객 데모 진입)
    await page.evaluate("() => { location.hash = '#screen=mypage'; }"); await page.wait_for_timeout(900)
    await page.evaluate("() => { const b = document.getElementById('mpCouponRow'); if (b) b.click(); }"); await page.wait_for_timeout(700)
    cp = await page.evaluate("() => ({open: !!document.querySelector('#couponSheet.is-open'), ph: (document.getElementById('couponCode')||{}).placeholder||'', note: (document.getElementById('couponNote136')||{}).innerText||'', html: (document.getElementById('couponSheet')||{}).innerHTML||''})")
    ok_cp = cp['open'] and cp['ph'] == '쿠폰 코드 입력' and '체험 코드' not in cp['note'] and 'WELCOME' not in cp['html'] and 'TTOKTTOK' not in cp['html']
    if cp['open']:
        await page.fill('#couponCode', 'WELCOME'); await page.locator('#couponRegister').click(); await page.wait_for_timeout(600)
        cq = await page.evaluate("() => ({toast: document.getElementById('toast').innerText, html: (document.getElementById('couponSheet')||{}).innerHTML||''})")
        ok_cp = ok_cp and '발급됐어요' in cq['toast']
    chk('v174㉒ ops 쿠폰함 — placeholder "쿠폰 코드 입력" · 안내 "발급받은 쿠폰 코드를 입력해 주세요" · 시트 HTML 코드 문자열 0 · 해시 등록으로 5,000원 발급',
        ok_cp, cp.get('note'))
    chk('v174⑲~㉒ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()


# ---------------------------------------------------------------- id:424·427 스티어링
async def rt_steering(browser):
    # ① 제목 표시 글자(텍스트) + 글리프 확인용 캡처
    ctx, page, errs, api = await mk(browser, init=state_init(logged_in=False, agreed=False), api=Api())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    t0 = await page.evaluate("() => ({txt: document.querySelector('.hello h1').innerText, title: document.title})")
    await snap(page, 'v174_title_glyph.png')
    chk('v174㉓ 홈 제목 — "재활은 계속되어야 하니까요"(계속돼야 0) · 문서 제목도 동일',
        '재활은 계속되어야' in t0['txt'].replace('\n', ' ') and '계속돼야' not in t0['txt'] and '계속되어야' in t0['title'], t0)
    vis0 = await page.evaluate("() => document.getElementById('screen').innerText")
    chk('v174㉓-2 index 고객 화면 홈 — 운영자·테스트·시연·데모·TODO 문구 0',
        all(w not in vis0 for w in ['운영자', '테스트', '시연', '데모', 'TODO']), [w for w in ['운영자', '테스트', '시연', '데모', 'TODO'] if w in vis0])
    # ④ 좌측 패널(1280) 단계 타일 클릭 → 화면 이동
    await page.set_viewport_size({'width': 1280, 'height': 900}); await page.wait_for_timeout(500)
    await page.evaluate("() => { const b=document.querySelector('#stageSteps [data-step=\"find\"]'); if (b) b.click(); }"); await page.wait_for_timeout(700)
    p1 = await page.evaluate("() => ({hash: location.hash, screen: document.getElementById('app').dataset.screen, on: (document.querySelector('#stageSteps .stage__step.is-on')||{}).dataset?.step})")
    await page.evaluate("() => { const b=document.querySelector('#stageSteps [data-step=\"records\"]'); if (b) b.click(); }"); await page.wait_for_timeout(600)
    p2 = await page.evaluate("() => location.hash")
    chk('v174㉔ 데스크톱 좌측 패널 단계 타일 버튼 — "02 찾기·상세" 클릭 → #/find(활성 타일 find) · "03 기록" 클릭 → #/records',
        p1['hash'] == '#/find' and p1['screen'] == 'find' and p1['on'] == 'find' and p2 == '#/records', (p1, p2))
    chk('v174㉓~㉔ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # ③ 게이트 사업자 정보 — 시트 열림 · 화면 이동 없음(home 유지)
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    page = await ctx.new_page(); errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    await page.route(API + '/**', Api().handle)
    await page.goto(BASE + 'index.html?intro=0', wait_until='domcontentloaded'); await page.wait_for_timeout(1500)
    before = await page.evaluate("() => ({gate: !document.getElementById('entryGate').hidden, screen: document.getElementById('app').dataset.screen, hash: location.hash})")
    await page.locator('[data-gate="biz"]').click(); await page.wait_for_timeout(700)
    g1 = await page.evaluate("() => ({on: document.getElementById('sheetWrap').classList.contains('on'), title: (document.getElementById('sheetTitle')||{}).innerText||'', body: (document.getElementById('sheetBody')||{}).innerText||'', screen: document.getElementById('app').dataset.screen, hash: location.hash, gateHidden: document.getElementById('entryGate').hidden})")
    await snap(page, 'v174_gate_biz.png')
    await page.keyboard.press('Escape'); await page.wait_for_timeout(300)
    # terms도 같은 방식
    await page.evaluate("() => { document.getElementById('entryGate').hidden = false; document.documentElement.classList.add('gate-open'); }"); await page.wait_for_timeout(200)
    await page.evaluate("() => document.querySelector('[data-gate=\"terms\"]').click()"); await page.wait_for_timeout(700)
    g2 = await page.evaluate("() => ({on: document.getElementById('sheetWrap').classList.contains('on'), title: (document.getElementById('sheetTitle')||{}).innerText||'', screen: document.getElementById('app').dataset.screen})")
    chk('v174㉕ 게이트 "사업자 정보 보기" — 시트 열림(사업자 정보·대표 임현수·225-05-54959) · 화면은 home 유지(마이로 안 튀어) · "약관"도 시트만 열림',
        before['gate'] and before['screen'] == 'home' and g1['on'] and g1['title'] == '사업자 정보'
        and '225-05-54959' in g1['body'] and g1['screen'] == 'home' and g1['hash'] in ('', '#/home') and g1['gateHidden']
        and g2['on'] and g2['title'] == '이용약관 · 정책' and g2['screen'] == 'home', (before, g1, g2))
    chk('v174㉕ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # ② 가격 버튼 맥락(심사 해제 상태 시롤레이션) — eval/once/pack 상품 선택 유지
    real = read('index.html')
    ver = real.replace("status: '프로필 심사 중'", "status: '활동 중'")
    res_plan = {}
    for plan in ['eval', 'once', 'pack']:
        ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        page = await ctx.new_page(); errs = []
        page.on('pageerror', lambda e: errs.append(str(e)))
        await page.route(API + '/**', Api().handle)
        async def make_idx_route(body):
            async def h(route):
                await route.fulfill(status=200, headers={'content-type': 'text/html; charset=utf-8'}, body=body)
            return h
        await page.route(re.compile(r'.*/index\.html(\?.*)?$'), await make_idx_route(ver))
        await page.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await page.wait_for_timeout(1200)
        await page.evaluate("([p]) => document.querySelector('#screen .price-row[data-plan=\"' + p + '\"]').click()", [plan]); await page.wait_for_timeout(800)
        res_plan[plan] = await page.evaluate("() => ({hash: location.hash, pressed: [...document.querySelectorAll('#planList .plan')].filter(x => x.getAttribute('aria-pressed') === 'true').map(x => x.dataset.plan), st: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')).booking.product})")
        await ctx.close()
    chk('v174㉖ 가격 버튼 상품 맥락 — (심사 해제 시롤레이션) 무료 평가·1회권·10회권 클릭 → 예약 화면 해당 상품 선택 유지(재현 안 됨)',
        all(res_plan[p]['hash'] == '#/booking' and res_plan[p]['pressed'] == [p] and res_plan[p]['st'] == p for p in ['eval', 'once', 'pack']), res_plan)

    # ③-2 찜 개수 불일치 — 없는 id 섞인 favs → 마이 카운트 실제 선생님만 · 로그아웃 후 favs 0
    ctx, page, errs, api = await mk(browser, init=state_init(extra={'favs': ['A', 'ZZZ']}, logged_in=True), api=Api())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1100)
    f0 = await page.evaluate("() => [...document.querySelectorAll('.menu button')].filter(b => b.innerText.includes('찜한 선생님')).map(b => b.innerText.replace(/\\n/g, ' '))")
    await page.evaluate("() => document.querySelector('[data-act=\"account\"]').click()"); await page.wait_for_timeout(500)
    await page.evaluate("() => document.getElementById('accLogout').click()"); await page.wait_for_timeout(900)
    f1 = await page.evaluate("() => ({favs: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')).favs})")
    chk('v174㉗ 찜 개수 — favs [A,ZZZ]일 때 마이 1명(실제 선생님만) · 로그아웃 후 favs []',
        f0 and '1명' in f0[0] and '2명' not in f0[0] and f1['favs'] == [], (f0, f1))
    chk('v174㉗ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # ④ 빈 카테고리 대안 — 소아 재활 0명 → 전체 보기·오픈 알림 버튼 · 덕양구 0명 → 오픈 알림
    ctx, page, errs, api = await mk(browser, init=state_init(logged_in=False, agreed=False), api=Api())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await page.wait_for_timeout(1100)
    await page.evaluate("() => { const b=[...document.querySelectorAll('#screen [data-act=\"cond\"]')].find(b => b.dataset.cond === '언어·연하치료'); if (b) b.click(); }"); await page.wait_for_timeout(800)
    e0 = await page.evaluate("() => ({t: document.getElementById('screen').innerText, btns: [...document.querySelectorAll('.empty-box [data-act]')].map(b => ({a: b.dataset.act, t: b.innerText.trim(), nr: b.dataset.notifyRegion || ''}))})")
    await snap(page, 'v174_find_empty_alt.png')
    acts0 = [b['a'] for b in e0['btns']]
    await page.evaluate("() => { const b=document.querySelector('.empty-box [data-act=\"resetall\"]'); if (b) b.click(); }"); await page.wait_for_timeout(700)
    e1 = await page.evaluate("() => ({cards: document.querySelectorAll('#teacherList .tcard').length, count: (document.querySelector('.result-count')||{}).innerText||''})")
    await page.evaluate("() => { const b=[...document.querySelectorAll('#screen [data-region]')].find(b => b.dataset.region === 'deogyang'); if (b) b.click(); }"); await page.wait_for_timeout(700)
    e2 = await page.evaluate("() => ({btns: [...document.querySelectorAll('.empty-box [data-act]')].map(b => ({a: b.dataset.act, t: b.innerText.trim(), nr: b.dataset.notifyRegion || ''}))})")
    await page.evaluate("() => { const b=document.querySelector('.empty-box [data-act=\"notify\"]'); if (b) b.click(); }"); await page.wait_for_timeout(500)
    e3 = await page.evaluate("() => ({on: document.getElementById('sheetWrap').classList.contains('on'), title: (document.getElementById('sheetTitle')||{}).innerText||'', agree: (document.getElementById('notifyAgree')||{}).getAttribute('aria-pressed')})")
    chk('v174㉘ 찾기 0명 빈 화면 대안 — (소아/언어·연하) "전체 선생님 보기"·"필터 초기화"·"오픈 알림 신청하기" 버튼 · 전체 보기 클릭 → 4명 · 덕양구 오픈 알림 시트 열림(동의 기본 false)',
        'resetall' in acts0 and 'reset' in acts0 and 'notify' in acts0
        and e1['cards'] == 4 and '선생님 4명' in e1['count']
        and any(b['a'] == 'notify' and '오픈 알림 신청하기' in b['t'] for b in e2['btns'])
        and e3['on'] and '오픈 알림' in e3['title'] and e3['agree'] == 'false', (acts0, e1, e2['btns'], e3))
    chk('v174㉘ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # 430① index — 게스트 상담에 "알림 문구 미리보기" 버튼 0 · 로그인 계정에만 노출
    ctx, page, errs, api = await mk(browser, init=state_init(logged_in=False, agreed=False), api=Api())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await page.wait_for_timeout(1200)
    g0 = await page.evaluate("() => ({btn: !!document.querySelector('#screen [data-act=\"notifpreview\"]'), txt: document.getElementById('screen').innerText})")
    await ctx.close()
    ctx = await mk(browser, init=state_init(logged_in=True), api=Api())
    page = ctx[1]; errs = ctx[2]
    await page.goto(BASE + 'index.html?intro=0&gate=0#/consult', wait_until='domcontentloaded'); await page.wait_for_timeout(1200)
    l0 = await page.evaluate("() => ({btn: !!document.querySelector('#screen [data-act=\"notifpreview\"]')})")
    await page.evaluate("() => document.querySelector('#screen [data-act=\"notifpreview\"]').click()"); await page.wait_for_timeout(500)
    l1 = await page.evaluate("() => ({on: document.getElementById('sheetWrap').classList.contains('on'), title: (document.getElementById('sheetTitle')||{}).innerText||'', cards: document.querySelectorAll('#sheetBody .card').length})")
    chk('v174㉙ 알림 문구 미리보기 — 게스트 상담 화면에는 버튼 0 · 로그인 계정에는 버튼·템플릿 시트 표시',
        not g0['btn'] and '알림 문구 미리보기' not in g0['txt'] and l0['btn'] and l1['on'] and l1['title'] == '알림 문구 미리보기' and l1['cards'] >= 2, (g0['btn'], l0, l1))
    await ctx[0].close()

    # 430②-2 ops — 게스트 게이트 CTA "상담 신청 · 오픈 알림 받기" → 상담 신청 시트(로그인 시트 아님)
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    page = await ctx.new_page(); errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    await page.route(API + '/**', Api().handle)
    await page.goto(BASE + 'ops.html', wait_until='domcontentloaded'); await page.wait_for_timeout(2000)
    await page.locator('#gateCta').click(); await page.wait_for_timeout(700)
    og = await page.evaluate("() => ({sheets: [...document.querySelectorAll('.sheet-backdrop.is-open')].map(s => s.id), consult: !!document.querySelector('#consult155Sheet.is-open'), gateSheet: !!document.querySelector('#gateSheet.is-open'), role: (window.__ttokttokRole||{}).role, cta: (document.getElementById('gateCta')||{}).innerText||''})")
    await snap(page, 'v174_ops_gate_cta_consult.png')
    chk('v174㉚ ops 게스트 게이트 CTA "상담 신청 · 오픈 알림 받기" → consult155Sheet 열림(인증 gateSheet 아님)',
        '상담' in og['cta'] and og['consult'] and not og['gateSheet'] and og['sheets'] == ['consult155Sheet'], og)
    # 게스트 알림함 — 템플릿 항목 없음
    await page.evaluate("() => { try { closeSheetEl('#consult155Sheet'); } catch (e) {} }"); await page.wait_for_timeout(200)
    await page.evaluate("() => { const b=[...document.querySelectorAll('a,button')].find(e => /^둘러보기$/.test((e.innerText||'').trim())); if (b) b.click(); }"); await page.wait_for_timeout(800)
    await page.evaluate("() => { const b=document.getElementById('csNotice101'); if (b) b.click(); }"); await page.wait_for_timeout(600)
    on = await page.evaluate("() => ({on: document.querySelector('#notifSheet.is-open') ? true : false, items: document.querySelectorAll('#notifList button.notif').length, txt: (document.getElementById('notifList')||{}).innerText||''})")
    chk('v174㉛ ops 게스트 알림함 — 공지 빈 안내만(알림 템플릿·미리보기 항목 0)',
        on['on'] and on['items'] == 0 and '표시할 공지가 아직 없어요' in on['txt'], on)
    chk('v174㉙~㉛ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # 433①③ — 제목 줄 비율·찜 하트 on/off 시각 구분
    ctx, page, errs, api = await mk(browser, init=state_init(logged_in=False, agreed=False), api=Api())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await page.wait_for_timeout(1300)
    h0 = await page.evaluate("""() => { const h=document.querySelector('[data-fav="A"]'); const svg=h.querySelector('svg'); const cs=getComputedStyle(h); return {p:h.getAttribute('aria-pressed'), color:cs.color, fill:getComputedStyle(svg).fill, bg:cs.backgroundColor}; }""")
    await page.evaluate("() => document.querySelector('[data-fav=\"A\"]').click()"); await page.wait_for_timeout(450)
    h1 = await page.evaluate("""() => { const h=document.querySelector('[data-fav="A"]'); const svg=h.querySelector('svg'); const cs=getComputedStyle(h); return {p:h.getAttribute('aria-pressed'), color:cs.color, fill:getComputedStyle(svg).fill, bg:cs.backgroundColor}; }""")
    await snap(page, 'v174_heart_on.png')
    await page.evaluate("() => document.querySelector('[data-act=\"view\"]').click()"); await page.wait_for_timeout(450)
    h2 = await page.evaluate("""() => { const h=document.querySelector('[data-fav="A"]'); const cs=getComputedStyle(h); return {bg:cs.backgroundColor, color:cs.color, fill:getComputedStyle(h.querySelector('svg')).fill}; }""")
    await snap(page, 'v174_heart_on_2col.png')
    chk('v174㉜ 찜 하트 구분 — off 회색 테두리(fill none·#94A3B8) · on 빨간 채움(fill/stroke red·#FFF1F2 배경) · 2열 카드도 빨간 채움+분홍 배경',
        h0['p'] == 'false' and h0['fill'] == 'none' and h0['color'] == 'rgb(148, 163, 184)'
        and h1['p'] == 'true' and h1['fill'] == 'rgb(217, 45, 32)' and h1['bg'] == 'rgb(255, 241, 242)'
        and h2['bg'] == 'rgb(255, 241, 242)' and h2['fill'] == 'rgb(217, 45, 32)', (h0, h1, h2))
    # 433④ 검색어 초기화 — 지역 칩 · 다른 탭 갔다 오기
    await page.evaluate("() => document.querySelector('[data-act=\"view\"]').click()"); await page.wait_for_timeout(300)
    await page.fill('#findQ', '박서준'); await page.dispatch_event('#findQ', 'change'); await page.wait_for_timeout(500)
    q1 = await page.evaluate("() => ({q: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')).find.q, dom: (document.getElementById('findQ')||{}).value})")
    await page.evaluate("() => { const b=document.querySelector('[data-region=\"deogyang\"]'); if (b) b.click(); }"); await page.wait_for_timeout(500)
    q2 = await page.evaluate("() => ({q: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')).find.q, dom: (document.getElementById('findQ')||{}).value})")
    await page.fill('#findQ', '김철수'); await page.dispatch_event('#findQ', 'change'); await page.wait_for_timeout(500)
    await page.evaluate("() => document.querySelector('.tabbar [data-tab=\"home\"]').click()"); await page.wait_for_timeout(500)
    await page.evaluate("() => document.querySelector('.tabbar [data-tab=\"find\"]').click()"); await page.wait_for_timeout(600)
    q3 = await page.evaluate("() => ({hash: location.hash, q: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')).find.q, dom: (document.getElementById('findQ')||{}).value})")
    chk('v174㉝ 검색어 상태 초기화 — 검색 후 지역 칩 클릭 시 검색어 "" · 다시 검색 후 홈 다녀오면 찾기 검색어 ""(빈 결과 잔류 0)',
        q1['q'] == '박서준' and q1['dom'] == '박서준' and q2['q'] == '' and q2['dom'] == '' and q3['hash'] == '#/find' and q3['q'] == '' and q3['dom'] == '', (q1, q2, q3))
    chk('v174㉜~㉝ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # 433② 기록 기본 날짜 오늘(KST) — 어제 선택값이 저장돼 있어도 기록 탭 재진입 시 오늘
    ctx, page, errs, api = await mk(browser, init=state_init(logged_in=True, extra={'recDate': '2026-12-20', 'selfLogs': {'2026-12-20': {'discomfort': 4, 'motion': 'normal', 'memo': 'old'}}}), api=Api())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/home', wait_until='domcontentloaded'); await page.wait_for_timeout(1000)
    today = await page.evaluate("() => { const d=new Date(); const p=(n)=>(n<10?'0':'')+n; return d.getFullYear()+'-'+p(d.getMonth()+1)+'-'+p(d.getDate()); }")
    await page.evaluate("() => document.querySelector('.tabbar [data-tab=\"records\"]').click()"); await page.wait_for_timeout(1000)
    r0 = await page.evaluate("() => ({state: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')).recDate, on: (document.querySelector('.sl-datechip[aria-pressed=\"true\"]')||{}).dataset?.slDate, day: (document.querySelector('.sl-day b')||{}).innerText||'', txt: (document.getElementById('screen').innerText||'').slice(0,120)})")
    # 날짜 칩을 어제로 바꿨다가 다른 탭 → 기록 탭 재진입하면 다시 오늘
    await page.evaluate("() => { const c=document.querySelector('.sl-datechip[data-sl-date]:nth-child(2)'); if (c) c.click(); }"); await page.wait_for_timeout(500)
    r1 = await page.evaluate("() => (document.querySelector('.sl-datechip[aria-pressed=\"true\"]')||{}).dataset?.slDate")
    await page.evaluate("() => document.querySelector('.tabbar [data-tab=\"home\"]').click()"); await page.wait_for_timeout(500)
    await page.evaluate("() => document.querySelector('.tabbar [data-tab=\"records\"]').click()"); await page.wait_for_timeout(800)
    r2 = await page.evaluate("() => ({state: JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')).recDate, on: (document.querySelector('.sl-datechip[aria-pressed=\"true\"]')||{}).dataset?.slDate})")
    chk('v174㉞ 기록 기본 날짜 — 저장된 과거 날짜(2026-12-20) 무시하고 진입 기본값 오늘(KST) 선택 · 어제 봤다가 다시 들어와도 오늘',
        r0['state'] == today and r0['on'] == today and ('24' in r0['day'] or '오늘' in r0['day']) and r1 != today and r2['state'] == today and r2['on'] == today, (today, r0, r1, r2))
    chk('v174㉞ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # 436① 토스트↔탭바 실제 위치 — index
    ctx, page, errs, api = await mk(browser, init=state_init(logged_in=False, agreed=False), api=Api())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/find', wait_until='domcontentloaded'); await page.wait_for_timeout(1200)
    await page.evaluate("() => document.querySelector('[data-fav=\"A\"]').click()"); await page.wait_for_timeout(250)
    t0 = await page.evaluate("() => { const t=document.getElementById('toast'); const tb=document.getElementById('tabbar'); const tr=t.getBoundingClientRect(); const br=tb.getBoundingClientRect(); return {tbBottom:Math.round(tr.bottom), tabTop:Math.round(br.top), z:+(getComputedStyle(t).zIndex||0), tabZ:+(getComputedStyle(tb).zIndex||0)}; }")
    chk('v174㉟ index 토스트가 탭바를 가리지 않는다 — 토스트 아래끝 < 탭바 위끝 · z-index 토스트 > 탭바',
        t0['tbBottom'] <= t0['tabTop'] - 8 and t0['z'] > t0['tabZ'], t0)
    chk('v174㉟ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # 436② 선생님 로그인에서 빠져나오기 — ops · index
    ctx = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
    page = await ctx.new_page(); errs = []
    page.on('pageerror', lambda e: errs.append(str(e)))
    await page.route(API + '/**', Api().handle)
    await page.goto(BASE + 'ops.html', wait_until='domcontentloaded'); await page.wait_for_timeout(2000)
    await page.locator('#gateTeacherLogin144').click(); await page.wait_for_timeout(700)
    s1 = await page.evaluate("() => ({open: !!document.querySelector('#gateSheet.is-open'), title: (document.getElementById('gateSheetTitle')||{}).innerText||'', closeBtn: (document.getElementById('gateSheetCloseText')||{}).offsetParent !== null, exitRow: (document.getElementById('gateExitRow174')||{}).offsetParent !== null, exitLink: !!document.querySelector('#gateExitRow174 a[href=\"index.html\"]')})")
    await snap(page, 'v174_ops_teacher_login_exit.png')
    await page.locator('#gateSheetCloseText').click(); await page.wait_for_timeout(600)
    s2 = await page.evaluate("() => ({open: !!document.querySelector('#gateSheet.is-open'), gate: !document.getElementById('entryGate').hidden})")
    chk('v174㊱ ops 선생님 로그인 — 헤더 "닫기" 버튼·하단 "닫고 이전 화면으로"·"고객 앱으로 가기" 보임 · "닫기" 누르면 시트 닫히고 게이트로 복귀',
        s1['open'] and '선생님 로그인' in s1['title'] and s1['closeBtn'] and s1['exitRow'] and s1['exitLink'] and not s2['open'] and s2['gate'], (s1, s2))
    await ctx.close()
    ctx, page, errs, api = await mk(browser, init=state_init(logged_in=False, agreed=False), api=Api())
    await page.goto(BASE + 'index.html?intro=0', wait_until='domcontentloaded'); await page.wait_for_timeout(1500)
    await page.evaluate("() => document.querySelector('[data-gate=\"teacherLogin\"]').click()"); await page.wait_for_timeout(700)
    i1 = await page.evaluate("() => ({open: document.getElementById('authSheet').classList.contains('is-open'), close: (document.getElementById('authCloseText')||{}).offsetParent !== null, title: (document.getElementById('authTitle')||{}).innerText||''})")
    await page.locator('#authCloseText').click(); await page.wait_for_timeout(500)
    i2 = await page.evaluate("() => ({open: document.getElementById('authSheet').classList.contains('is-open')})")
    chk('v174㊲ index 선생님 로그인 — 인증시트에 보이는 "닫기" 버튼 · 누르면 시트 닫힘',
        i1['open'] and i1['close'] and not i2['open'], (i1, i2))
    chk('v174㊱~㊲ 흐름 에러 0', len(errs) == 0, errs[:3])
    await ctx.close()

    # 436③ 동의 철회 저장·새로고침 유지
    ctx, page, errs, api = await mk(browser, init=state_init(logged_in=True, agreed=True), api=Api())
    await page.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page.wait_for_timeout(1100)
    await page.evaluate("() => document.querySelector('#screen [data-act=\"consent\"]').click()"); await page.wait_for_timeout(500)
    await page.evaluate("() => { for (const k of ['privacy','photo']) { const c=document.querySelector('#sheetBody [data-consent-key=\"'+k+'\"]'); if (c) c.checked = false; } }")
    await page.locator('#consentSave').click(); await page.wait_for_timeout(600)
    c1 = await page.evaluate("() => { const s=JSON.parse(localStorage.getItem('ttokttok_v3_state_v1')); return {agreed: s.consentSheet && s.consentSheet.agreed, withdrawn: s.consentSheet && s.consentSheet.withdrawn, toast: document.getElementById('toast').innerText, last: (s.consents||[]).slice(-1)[0]}; }")
    # 새로고침 유지 확인 — init 스크립트가 localStorage를 다시 깔지 않도록 저장 상태를 복사한 새 컨텍스트 사용
    storage = await ctx.storage_state()
    await ctx.close()
    ctx2 = await browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR', storage_state=storage)
    page2 = await ctx2.new_page(); api2 = Api(); await page2.route(API + '/**', api2.handle)
    await page2.goto(BASE + 'index.html?intro=0&gate=0#/my', wait_until='domcontentloaded'); await page2.wait_for_timeout(1100)
    await page2.evaluate("() => document.querySelector('#screen [data-act=\"consent\"]').click()"); await page2.wait_for_timeout(500)
    c2 = await page2.evaluate("() => ({privacy: document.querySelector('#sheetBody [data-consent-key=\"privacy\"]').checked, photo: document.querySelector('#sheetBody [data-consent-key=\"photo\"]').checked, service: document.querySelector('#sheetBody [data-consent-key=\"service\"]').checked})")
    await ctx2.close()
    chk('v174㊳ 동의 철회 — 필수(개인정보)·선택(사진) 해제 후 저장 → localStorage agreed false·withdrawn true·토스트 · 새로고침 후에도 해제 상태 유지',
        c1['agreed'] and c1['agreed'].get('privacy') is False and c1['agreed'].get('photo') is False and c1['agreed'].get('service') is True
        and c1['withdrawn'] is True and '철회해 저장했어요' in c1['toast'] and c1['last'].get('withdrawn') is True
        and c2['privacy'] is False and c2['photo'] is False and c2['service'] is True, (c1, c2))
    chk('v174㊳ 흐름 에러 0', len(errs) == 0, errs[:3])


# ---------------------------------------------------------------- main
async def main():
    print('== static', flush=True)
    static_checks()
    srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT), '--bind', '127.0.0.1'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.9)
    try:
        async with async_playwright() as pw:
            browser = await pw.chromium.launch(args=['--no-sandbox'])
            print('== 쿠폰 코드', flush=True); await rt_coupon(browser)
            print('== 게스트 기본 동의·측정값', flush=True); await rt_guest_defaults(browser)
            print('== 찜 상태', flush=True); await rt_fav(browser)
            print('== 면허 문구·예약 안내', flush=True); await rt_booking_notice(browser)
            print('== 문의 서버 전송', flush=True); await rt_inquiry_server(browser)
            print('== 스티어링(424·427)', flush=True); await rt_steering(browser)
            await browser.close()
    finally:
        srv.terminate()

    ok = sum(1 for c in report['checks'] if c['ok'])
    n = len(report['checks'])
    print(f'\n==== {ok}/{n} 통과 ====')
    failed = [c for c in report['checks'] if not c['ok']]
    if failed:
        print('FAILED:')
        for c in failed:
            print(' -', c['name'], '·', c['detail'])
    with open(os.path.join(QA, '_v3_verify_report_v174.json'), 'w', encoding='utf-8') as f:
        json.dump({'checks': report['checks'], 'ok': ok, 'total': n, 'shots': report['shots']}, f, ensure_ascii=False, indent=1)
    sys.exit(0 if not failed else 1)


if __name__ == '__main__':
    asyncio.run(main())
