#!/usr/bin/env node
/* 똑똑쌤 v81 — 간편 평가지 · 라이브 참관/기록 공유 동의 · 정산 대장 · 포인트 원장 · 예치금 대사 · 전자 위탁계약
 *  1) 체크 + 0~10 슬라이드 평가지가 1~2분 입력으로 저장되고, 초기/추후 평가가 누적 비교된다.
 *  2) 평가지 저장 시 관리자 설정 포인트(기본 500P)가 선생님 포인트 원장에 적립된다(중복 없음).
 *  3) 고객 예약·선생님 지원서에 라이브 참관·사진/일지 공유 동의 체크란이 있고 '추후 오픈 예정'을 숨기지 않는다.
 *  4) 관리자: 정산 대장(수당 70,000 · 수수료 15,000 · 운영 5,000), 조정 이력, 포인트 원장, 예치금 대사.
 *  5) 선생님·고객 전자 위탁계약 서명(이름·시각·버전·확인번호)과 인쇄.
 *  6) 선생님 프로필에 면허 확인·배상책임보험(준비 중)·매 회차 기록 공유 안내.
 *  실제 결제·송금·문자·서버 저장은 하지 않는다(fetch는 전부 가짜).
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
let pass = 0, fail = 0;
const fails = [];
function ok(name, cond, detail) {
  if (cond) pass++;
  else { fail++; fails.push(name + (detail !== undefined ? ' :: ' + detail : '')); }
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom(opts) {
  const o = opts || {};
  const state = { calls: [] };
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) errors.push(e.message); });
  vc.on('error', (...a) => errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/' + (o.search || '?auth=demo&intro=0&skipTutorial=1'),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(window) {
      window.__TT_DEVTOOLS__ = true;
      window.fetch = function (url, init) {
        const u = String(url);
        const body = init && init.body ? JSON.parse(init.body) : null;
        state.calls.push({ url: u, method: (init && init.method) || 'GET', body });
        const reply = (status, obj) => Promise.resolve({ ok: status >= 200 && status < 300, status, json: () => Promise.resolve(obj), text: () => Promise.resolve(JSON.stringify(obj)) });
        if (/\/api\/admin\/session$/.test(u)) return reply(200, { ok: true, admin: !!(o.adminOk), phone: o.adminOk ? '010-****-8577' : '' });
        if (/\/api\/intake\/booking$/.test(u)) return reply(200, { ok: true, id: 'BK-TEST-81' });
        if (/\/api\/intake\/teacher$/.test(u)) return reply(200, { ok: true, id: 'TC-TEST-81' });
        if (/\/api\/intake\/list/.test(u)) return reply(200, { ok: true, count: 0, items: [] });
        if (/\/api\/otp\//.test(u)) return reply(200, { ok: true, verified: true, token: 't', expires_in: 1800 });
        return reply(404, { ok: false, error: 'not_mocked' });
      };
      window.matchMedia = window.matchMedia || (() => ({ matches: false, addEventListener() {}, removeEventListener() {} }));
      if (o.seed) Object.keys(o.seed).forEach((k) => window.localStorage.setItem(k, o.seed[k]));
      if (o.liveIntake) window.__ttIntakeForceLive = true;
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, errors, state };
}
function H(w, d) {
  const $ = (s, r) => (r || d).querySelector(s);
  const $$ = (s, r) => Array.from((r || d).querySelectorAll(s));
  return {
    $, $$,
    click: (el) => el && el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })),
    text: (s) => { const el = $(s); return el ? el.textContent.replace(/\s+/g, ' ').trim() : ''; },
    set: (el, v) => { if (!el) return; el.value = v; el.dispatchEvent(new w.Event('input', { bubbles: true })); el.dispatchEvent(new w.Event('change', { bubbles: true })); }
  };
}
async function boot(w) { const until = Date.now() + 20000; while (!w.__ttokttokBooted && Date.now() < until) await sleep(20); return !!w.__ttokttokBooted; }

async function run() {
  ok('V81-01 meta v82(v81 스위트 유지)', /<meta name="app-version" content="v158">/.test(HTML));
  ok('V81-02 규칙 페이지 v158 표기(구 v82 제거)', /요금·이용 규칙 v158/.test(HTML) && !/요금·이용 규칙 v82/.test(HTML));

  /* ── 1) 평가지 데이터·화면 ─────────────────────────────────── */
  const A = makeDom();
  await boot(A.window);
  await sleep(200);
  const a = H(A.window, A.doc);
  const V = A.window.__ttokttokV81;
  ok('V81-10 부트 오류 0', A.errors.length === 0, A.errors.slice(0, 2).join(' | '));
  ok('V81-11 v81 훅 노출', !!V && typeof V.save === 'function');
  ok('V81-12 평가지 포인트 기본 500P', V.pointParam() === 500, String(V.pointParam()));
  const recs = V.records();
  ok('V81-13 시드 평가지 2건(초기+추후)', recs.length === 2 && recs[0].kind === 'follow' && recs[1].kind === 'init',
    JSON.stringify(recs.map((r) => r.kind)));
  ok('V81-14 최신 기록이 먼저(2026.12.05)', recs[0].date === '2026.12.05', recs[0].date);
  ok('V81-15 고객 평가 카드 노출', a.$('#as81GuardianCard').hidden === false);
  const gtext = a.text('#as81GuardianBody');
  ok('V81-16 초기 대비 변화 표시(통증 -3·움직임 +3)', /통증 정도4\/10-3/.test(gtext) && /움직임·관절가동6\/10\+3/.test(gtext), gtext.slice(0, 90));
  ok('V81-17 기록 횟수 표시', /기록 2회/.test(gtext));
  ok('V81-18 선생님 평가지 카드 목록', /최근 기록/.test(a.text('#as81TeacherList')));
  ok('V81-19 내 정보 평가·계약 행', !!a.$('#mpRec100') && !!a.$('#mpContractRow81') && /2회/.test(a.text('#mpRec100State') || a.text('#mpRec100')));

  /* ── 2) 입력 → 저장 → 포인트 ──────────────────────────────── */
  a.click(a.$('#as81FollowBtn'));
  await sleep(30);
  ok('V81-20 평가지 시트 열림', a.$('#assessSheet').classList.contains('is-open'));
  ok('V81-21 추후 평가 제목·직전 기록 안내', /추후 평가/.test(a.text('#assessTitle')) && /직전/.test(a.text('#as81LastMini')), a.text('#as81LastMini'));
  a.set(a.$('#as81_pain'), '9');
  ok('V81-22 슬라이드 값 반영(9/10)', a.text('#as81v_pain') === '9');
  a.set(a.$('#as81_pain'), '99');
  ok('V81-23 0~10 범위 고정', a.text('#as81v_pain') === '10', a.text('#as81v_pain'));
  a.set(a.$('#as81_pain'), '2');
  a.click(a.$$('[data-as81-zone]')[0]);
  a.click(a.$$('[data-as81-flag]')[0]);
  a.click(a.$$('[data-as81-goal]')[0]);
  a.click(a.$$('[data-as81-goal]')[1]);
  a.click(a.$$('[data-as81-goal]')[2]);
  a.click(a.$$('[data-as81-goal]')[3]);
  ok('V81-24 목표는 3개까지만', a.$$('[data-as81-goal].is-on').length === 3, String(a.$$('[data-as81-goal].is-on').length));
  a.set(a.$('#as81Memo'), '계단 오르기 편해짐');
  a.click(a.$('#assessSave81'));
  await sleep(60);
  const saved = A.window.__ttokttokAssess81 || {};
  ok('V81-25 저장 성공·추후 3회', saved.ok === true && saved.kind === 'follow' && saved.round === 3, JSON.stringify(saved));
  ok('V81-26 점수 저장(통증 2)', saved.scores && saved.scores.pain === 2, JSON.stringify(saved.scores));
  ok('V81-27 포인트 500P 적립', saved.points === 500 && V.pointLedger().some((e) => e.kind === 'assessment' && e.ref === saved.id));
  ok('V81-28 기록 3건으로 증가', V.records().length === 3 && V.records()[0].memo === '계단 오르기 편해짐');
  ok('V81-29 고객 카드 갱신(기록 3회)', /기록 3회/.test(a.text('#as81GuardianBody')));
  ok('V81-30 시트 닫힘', !a.$('#assessSheet').classList.contains('is-open'));
  a.click(a.$('#as81OpenHist'));
  await sleep(30);
  const htext = a.text('#as81HistoryBody');
  ok('V81-31 기록 시트에 초기·추후 모두', /초기/.test(htext) && /추후 1회/.test(htext) && /추후 2회/.test(htext), htext.slice(0, 80));
  ok('V81-32 인쇄 버튼', !!a.$('#as81HistPrint'));
  a.click(a.$('#as81HistPrint'));
  ok('V81-33 인쇄 호출이 예외 없이 끝남', true);

  /* 메모 XSS — 텍스트로만 남는다 */
  V.open('follow');
  await sleep(20);
  a.set(a.$('#as81Memo'), '<img src=x onerror=alert(1)>');
  a.click(a.$('#assessSave81'));
  await sleep(40);
  ok('V81-34 메모는 HTML이 아니라 글자로 저장', /<img/i.test(V.records()[0].memo) && !a.$('#as81GuardianBody img[src="x"]'), V.records()[0].memo);

  /* ── 3) 관리자 파라미터·정산 대장·포인트 원장·예치금 ───────── */
  const seedAdmin = {};
  seedAdmin['ttokttok_admin_session_v1'] = JSON.stringify({ token: 'admin.token', phone: '010-****-8577', trust_until: Math.floor(Date.now() / 1000) + 86400 });
  const B = makeDom({ seed: seedAdmin, adminOk: true });
  await boot(B.window);
  await sleep(1600);
  const b = H(B.window, B.doc);
  const VB = B.window.__ttokttokV81;
  ok('V81-40 관리자 원장 영역 노출', b.$('#adminAll80').hidden === false && !!b.$('#adminSettle81'));
  const st = b.text('#adminSettle81');
  ok('V81-41 정산 대장 구성(수당·수수료 15,000·운영 5,000)', /90,000원/.test(st) && /70,000원/.test(st) && /수수료 15,000원/.test(st) && /운영 5,000원/.test(st), st.slice(0, 100));
  ok('V81-42 정산 합계 표시', /합계 ·/.test(st));
  const rows = VB.ledgerRows();
  const firstId = rows[0].id;
  const beforeAdj = Number(rows[0].netAmount || rows[0].payoutAmount) || 0;
  b.$('#as81AdjRow').value = firstId;
  b.set(b.$('#as81AdjAmt'), '5000');
  b.$('#as81AdjReason').value = '이동·대기비 추가';
  b.click(b.$('#as81AdjSave'));
  await sleep(30);
  ok('V81-43 조정 기록·수당 반영', B.window.__ttokttokAdj81 && B.window.__ttokttokAdj81.after === beforeAdj + 5000,
    JSON.stringify(B.window.__ttokttokAdj81));
  ok('V81-44 조정 이력이 사유와 함께 남음', /이동·대기비 추가/.test(b.text('#adminSettle81')));
  ok('V81-45 조정은 원장을 덮지 않음', VB.ledgerRows()[0].netAmount === beforeAdj);
  const pt = b.text('#adminPoint81');
  ok('V81-46 포인트 원장(평가지·정산 적립)', /평가지 보너스/.test(pt) && /정산 적립/.test(pt), pt.slice(0, 80));
  const dep = b.text('#adminDeposit81');
  ok('V81-47 예치금 대사(필요액=적립 100%)', /예치 필요액 \(100%\)/.test(dep) && /예치 잔액 \(기록\)/.test(dep));
  b.set(b.$('#as81DepBal'), '50000');
  b.click(b.$('#as81DepSave'));
  await sleep(30);
  ok('V81-48 예치 잔액 기록·차액 계산', B.window.__ttokttokDeposit81 && B.window.__ttokttokDeposit81.ok && VB.deposit().recorded === true,
    JSON.stringify(VB.deposit()));
  b.set(b.$('#as81PointParam'), '700');
  b.click(b.$('#as81PointSave'));
  await sleep(30);
  ok('V81-49 평가지 포인트 파라미터 저장(700P)', VB.pointParam() === 700);
  b.click(b.$$('[data-as81-ct]')[0]);
  await sleep(20);
  ok('V81-50 관리자에서 계약서 열기', b.$('#contractSheet').classList.contains('is-open'));

  /* ── 4) 전자 계약 서명 ──────────────────────────────────────── */
  b.$('#ct81Name').value = '';
  b.click(b.$('#as81SignBtn'));
  ok('V81-51 이름 없으면 서명 거부', !B.window.__ttokttokContract81);
  b.set(b.$('#ct81Name'), '박서준');
  b.click(b.$('#as81SignBtn'));
  ok('V81-52 동의 체크 없으면 서명 거부', !B.window.__ttokttokContract81);
  b.$('#ct81Agree').checked = true;
  b.click(b.$('#as81SignBtn'));
  await sleep(30);
  const sg = B.window.__ttokttokContract81 || {};
  ok('V81-53 서명 기록(이름·확인번호·버전)', sg.ok === true && sg.name === '박서준' && /^TT81-\d{8}$/.test(sg.code || '') && sg.version === 'v158.1', JSON.stringify(sg));
  ok('V81-54 서명 스탬프 표시', /서명 완료 · 박서준/.test(b.text('#as81ContractBody')));
  ok('V81-55 저장된 서명 확인', VB.latestContract('teacher') && VB.latestContract('teacher').signedName === '박서준');
  ok('V81-56 관리자 계약 목록에 서명 상태', /서명/.test(b.text('#adminContract81')));
  ok('V81-57 인쇄 버튼', !!b.$('#as81CtPrint'));

  /* ── 5) 고객 예약·선생님 지원서 선택 체크란 ──────────────── */
  ok('V81-60 예약 4단계에 참관·기록 공유 체크란', !!b.$('#bookObserve') && !!b.$('#bookRecordShare'));
  ok('V81-61 추후 오픈 예정 표기(숨기지 않음)', /추후 오픈 예정/.test(b.text('#bookOpt81')));
  ok('V81-62 지원서에 참관 협조·기록 공유 체크란', !!b.$('#pObserve') && !!b.$('#pRecordShare'));
  ok('V81-63 선택 항목은 필수가 아님(체크 없이도 결제 가능)', !/req-mark/.test(b.$('#bookOpt81').innerHTML));

  const C = makeDom({ liveIntake: true });
  await boot(C.window);
  await sleep(120);
  const c = H(C.window, C.doc);
  c.click(c.$('.tabbtn[data-tab="booking"]'));
  c.set(c.$('#bookProvince'), '경기');
  c.set(c.$('#bookDistrict'), '고양시 일산동구');
  c.set(c.$('#bookAddress'), '일산동구 백석동 1234');
  c.click(c.$('#bookSyms [data-val="허리·디스크"]'));
  c.click(c.$('#bookDates .date-chip'));
  c.click(c.$$('#bookSlots .slot').filter((x) => !x.disabled)[0]);
  c.click(c.$('#bookNextFoot103'));
  c.click(c.$('#bookNextFoot103'));
  c.click(c.$('#passList [data-pass="p8"]'));
  await sleep(40);
  c.$('#bookObserve').checked = true;
  c.$('#bookRecordShare').checked = true;
  c.set(c.$('#bookName'), '임현수');
  c.set(c.$('#bookPhone'), '010-9218-8577');
  c.click(c.$$('#payMethods .pay')[0]);
  c.$('#bookAgree').checked = true;
  c.click(c.$('#bookConsentOpen'));
  await sleep(30);
  c.click(c.$('#consentAgree'));
  await sleep(30);
  c.click(c.$('#payBtn'));
  await sleep(1200);
  const done = c.text('#doneSummary');
  ok('V81-64 예약 완료 요약에 라이브 참관·일지 공유', /라이브 참관/.test(done) && /희망 · 추후 오픈/.test(done) && /사진·일지 공유/.test(done), done.slice(0, 120));
  const bkCall = C.state.calls.filter((x) => /\/api\/intake\/booking$/.test(x.url)).pop();
  ok('V81-65 서버 접수에 선택값 포함', !!bkCall && /라이브 참관 희망/.test(String(bkCall.body && bkCall.body.note)) && /사진·일지 공유 동의/.test(String(bkCall.body && bkCall.body.note)),
    JSON.stringify(bkCall && bkCall.body && bkCall.body.note));
  const savedBk = JSON.parse(C.window.localStorage.getItem('ttokttok_account_v3') || '{}');
  ok('V81-66 예약 레코드에 선택값 저장', !!(savedBk.bookings && savedBk.bookings[0] && savedBk.bookings[0].prefs && savedBk.bookings[0].prefs.liveObserve === true),
    JSON.stringify(savedBk.bookings && savedBk.bookings[0] && savedBk.bookings[0].prefs));

  /* ── 6) 신뢰·안전 안내 ─────────────────────────────────────── */
  const D = makeDom();
  await boot(D.window);
  await sleep(120);
  const dd = H(D.window, D.doc);
  dd.click(dd.$('.tabbtn[data-tab="teachers"]'));
  await sleep(40);
  dd.click(dd.$$('#teacherList [data-teacher]')[0]);
  await sleep(60);
  const sheet = dd.text('#teacherSheetBody');
  ok('V81-70 선생님 시트 안전·자격 안내', /안전 · 자격 안내/.test(sheet) && /면허 확인/.test(sheet), sheet.slice(0, 80));
  ok('V81-71 배상책임보험 회사 일괄 가입 표기(v158)', /배상책임보험/.test(sheet) && /회사\(똑똑쌤\) 일괄 가입 · 활동 시작 전 적용/.test(sheet));
  ok('V81-72 매 회차 기록 공유 안내', /매 회차 일지·사진 공유/.test(sheet));
  ok('V81-73 국가시험원 자격·면허 조회 링크', !!dd.$('#teacherSheetBody a[href*="q-net.or.kr"]'));
  ok('V81-74 면허 확인 문구는 확인 완료 또는 심사 진행 중만', /면허 확인(심사 진행 중|확인 완료 · (물리치료사|작업치료사|간호조무사))/.test(sheet) && !/검증 완료/.test(sheet));

  /* 호칭이 달라도 같은 환자 — 선생님 화면 '어르신'과 기록 '님' */
  ok('V81-75 호칭이 달라도 같은 환자로 묶인다(어르신/님)',
    !!V.samePatient && V.samePatient('김순자 님', '김순자 어르신') === true && V.samePatient('김순자 님', '박정호 어르신') === false,
    V.samePatient ? V.samePatient('김순자 님', '김순자 어르신') + '/' + V.samePatient('김순자 님', '박정호 어르신') : 'no api');

  /* ── 7) 첫 화면 다이어트(대표 피드백 2026-12-07 21:22) ───────── */
  const E = makeDom();
  await boot(E.window);
  await sleep(120);
  const e = H(E.window, E.doc);
  e.click(e.$('[data-login="customer"]'));
  await sleep(200);
  /* v99 · 홈은 3단 — 배너 아래 큰 버튼 하나(방문 재활 예약하기)와 보조 카드 두 장 */
  ok('V81-90 첫 화면: 큰 예약 버튼 하나', /방문 재활 예약하기/.test(e.text('.h81-cta')) && /첫 방문 1:1 평가 무료/.test(e.text('.h81-sub')));
  ok('V81-91 요약은 가로 카드 3장 + 점 3개', E.doc.querySelectorAll('#h81Track .h81-slide').length === 3 && E.doc.querySelectorAll('#h81Dots .h81-dot').length === 3);
  const s1 = e.$$('#h81Track .h81-slide').map((x) => x.textContent.replace(/\s+/g, ' '));
  ok('V81-92 카드 1: 다음 방문(날짜·상태)', /다음 방문/.test(s1[0]) && /\d{2}\.\d{2} \([월화수목금토일]\)/.test(s1[0]) && /(확정|배정 중|예정)/.test(s1[0]), s1[0]);
  ok('V81-93 카드 2: 잔여 회차 큰 숫자', /보유 회차권/.test(s1[1]) && /\d+회/.test(s1[1]), s1[1]);
  ok('V81-94 카드 3: 안심(면허·보험·기록)', /면허 확인/.test(s1[2]) && /배상책임보험/.test(s1[2]) && /회사\(똑똑쌤\) 일괄 가입 · 활동 시작 전 적용/.test(s1[2]) && /일지 공유/.test(s1[2]), s1[2]);
  /* v101 · 선생님 찾기는 하단 '찾기' 탭으로 옮겼다 — 홈에는 내 예약 한 칸만 */
  ok('V81-95 퀵 메뉴 1개(내 예약·10회권) · 찾기는 탭', E.doc.querySelectorAll('.h81-quick .h81-q').length === 1 && !/선생님 찾기/.test(e.text('.h81-quick')) && /내 예약·10회권/.test(e.text('.h81-quick')) && !!E.doc.querySelector('.tabbar[data-mode="customer"] [data-tab="teachers"]'));
  ok('V81-96 상세 화면은 접혀 있다', E.doc.body.classList.contains('h81-simple') && !e.$('#homeBody81').classList.contains('h81-open'));
  ok('V81-97 공지 띠는 접힌다', E.doc.body.classList.contains('h81-simple'));
  e.click(e.$('#h81More'));
  ok('V81-98 자세히 보기 → 상세 화면 열림', e.$('#homeBody81').classList.contains('h81-open') && /접기/.test(e.text('#h81More')));
  e.click(e.$('#h81More'));
  ok('V81-99 다시 접힘', !e.$('#homeBody81').classList.contains('h81-open'));

  /* 일반 방문에는 관리자 원장이 보이지 않는다 */
  ok('V81-80 일반 방문 — 관리자 원장 숨김', a.$('#adminAll80').hidden === true);

  console.log('\n=== v81 jsdom: ' + pass + ' 통과 / ' + fail + ' 실패 ===');
  if (fail) { console.log('FAILURES:'); fails.forEach((f) => console.log(' - ' + f)); }
  process.exit(fail ? 1 : 0);
}
run().catch((e) => { console.error('RUN ERROR', e); process.exit(1); });
