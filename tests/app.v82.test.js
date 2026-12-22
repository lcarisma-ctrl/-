#!/usr/bin/env node
/* 똑똑쌤 v82 — 선생님 등급·인증 배지 · 등급별 정산 파라미터 · 다온더케어 벤치마킹 UX
 *  1) 환자 결제액은 회당 90,000원 정찰제 — 등급이 달라도 같다(수당만 달라진다).
 *  2) 관리자가 등급(일반·인증·마스터) 배지와 인증 사유를 부여하고, 등급별 기본 수당·마스터
 *     우수 인센티브를 조정할 수 있다(기기 저장·변경 이력, 원장은 덮지 않는다).
 *  3) 환자 화면(카드·상세 시트)은 등급 배지·인증 사유·경력·면허·응답률을 보여 주고 수당은 감춘다.
 *  4) 첫 화면: 두 갈래 큰 카드(직접 찾기 / 1:1 맞춤 추천) + 전화·카톡 빠른 상담 + 우리동네 가로 슬라이드.
 *  5) 평가지 리포트는 0~10점 게이지 바 + 한 줄 요약으로 시각화한다.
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
        if (/\/api\/intake\/booking$/.test(u)) return reply(200, { ok: true, id: 'BK-TEST-82' });
        if (/\/api\/intake\/teacher$/.test(u)) return reply(200, { ok: true, id: 'TC-TEST-82' });
        if (/\/api\/intake\/list/.test(u)) return reply(200, { ok: true, count: 0, items: [] });
        if (/\/api\/otp\//.test(u)) return reply(200, { ok: true, verified: true, token: 't', expires_in: 1800 });
        return reply(404, { ok: false, error: 'not_mocked' });
      };
      window.matchMedia = window.matchMedia || (() => ({ matches: false, addEventListener() {}, removeEventListener() {} }));
      if (o.seed) Object.keys(o.seed).forEach((k) => window.localStorage.setItem(k, o.seed[k]));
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

function ges(v) { return v; }

async function run() {
  ok('V82-01 meta v89', /<meta name="app-version" content="v157">/.test(HTML));
  const cssLen = (HTML.match(/<style>([\s\S]*?)<\/style>/) || [, ''])[1].length;
  ok('V82-02 CSS·HTML 예산(v82 절 포함)', cssLen <= 557500 && Buffer.byteLength(HTML, 'utf8') <= 2760 * 1024, cssLen + '/' + Buffer.byteLength(HTML, 'utf8'));

  /* ---------- 1. 등급 모델 ---------- */
  const A = makeDom();
  await boot(A.window);
  await sleep(200);
  const a = H(A.window, A.doc);
  const F = A.window.__ttokttokFees80 || A.window.__ttokttokFees80;
  ok('V82-03 부트 오류 0', A.errors.length === 0, A.errors.slice(0, 2).join(' | '));
  const G = F.gradeList();
  ok('V82-04 등급 3단계(일반·인증·마스터)', G.length === 3 && G.map((g) => g.label).join(',') === '일반,인증,마스터', JSON.stringify(G.map((g) => g.label)));
  const byKey = {}; G.forEach((g) => { byKey[g.key] = g; });
  ok('V82-05 기본 수당 일반 60,000 · 인증 70,000 · 마스터 70,000',
    byKey.standard.pay === 60000 && byKey.verified.pay === 70000 && byKey.master.pay === 70000,
    JSON.stringify([byKey.standard.pay, byKey.verified.pay, byKey.master.pay]));
  ok('V82-06 마스터 우수 인센티브 월 50,000', byKey.master.incentive === 50000, String(byKey.master.incentive));
  ok('V82-07 등급 수당 + 수수료 + 운영 ≤ 90,000(정찰제) · 인증·마스터는 꽉 참',
    G.every((g) => g.pay + F.get('platformFee') + F.get('operatingCost') <= F.get('consumerUnit')) &&
    byKey.verified.pay + 15000 + 5000 === 90000 && byKey.master.pay + 15000 + 5000 === 90000,
    JSON.stringify(G.map((g) => [g.label, g.pay + 15000 + 5000])));
  ok('V82-08 환자 결제액 고정 90,000 · 수당 상한 70,000',
    F.get('consumerUnit') === 90000 && F.get('payoutMax') === 70000 && F.get('payoutMin') === 60000,
    JSON.stringify([F.get('consumerUnit'), F.get('payoutMax')]));
  ok('V82-09 회차권 가격은 그대로(1·4·8·12회)',
    F.passOf('p1').price === 90000 && F.passOf('p4').price === 360000 && F.passOf('p8').price === 720000 && F.passOf('p12').price === 1080000,
    JSON.stringify(F.passList().map((x) => x.price)));

  /* ---------- 2. 카드·시트 표시 ---------- */
  a.click(a.$('.tabbtn[data-tab="teachers"]'));
  await sleep(150);
  const cards = a.$$('#teacherList .teacher');
  ok('V82-10 선생님 카드 14명에 등급 배지(대표·샘플은 배지 없이 8장)', cards.length === 14 && a.$$('#teacherList .gb82').length === 8, String(a.$$('#teacherList .gb82').length));
  /* v89 · 처음 화면은 5명만 보이고 나머지는 '더 보기'로 펼친다 */
  ok('V82-10b v89 미리보기 5명 + 더 보기 버튼', a.$('#teacherList').classList.contains('t88-collapsed') &&
    !!a.$('#teacherMore88') && a.$('#teacherMore88').hidden === false, String(a.$$('#teacherList .teacher').length));
  const parkCard = a.$('#teacherList [data-teacher="park"]');
  const kimCard = a.$('#teacherList [data-teacher="kim"]');
  ok('V82-11 박서준 마스터 · 김도현 일반', /마스터/.test(parkCard.textContent) && /일반/.test(kimCard.textContent),
    parkCard.textContent.replace(/\s+/g, ' ').slice(0, 60));
  ok('V82-12 면허 배지도 그대로(등급과 따로 · 면허 확인한 8명)', a.$$('#teacherList .lic').length === 8 && /면허 확인/.test(parkCard.textContent),
    String(a.$$('#teacherList .lic').length));
  ok('V82-13 환자 카드에는 수당·정산이 없다', !/회당 수당|수수료|정산/.test(a.text('#teacherList')));
  a.click(a.$('#teacherList [data-teacher="park"]'));
  await sleep(120);
  ok('V82-14 상세 시트 등급·인증 사유 블록', !!a.$('#teacherGradeBlock82') && /마스터/.test(a.text('#teacherGradeBlock82')) && /표준 평가/.test(a.text('#teacherGradeReason')),
    a.text('#teacherGradeBlock82').slice(0, 100));
  ok('V82-15 경력 연수·면허·응답률 표시', /경력 연수/.test(a.text('#teacherGradeBlock82')) && /18년/.test(a.text('#teacherGradeBlock82')) &&
    /면허·자격/.test(a.text('#teacherGradeBlock82')) && /응답률/.test(a.text('#teacherGradeBlock82')));
  ok('V82-16 시트에는 수당 금액이 없다', !/60,000원|70,000원 수당|회당 수당/.test(a.text('#teacherSheetBody')));
  ok('V82-17 미확인 선생님에 "인증 완료" 단정 없음', !/인증 완료/.test(a.text('#teacherSheetBody')));

  /* ---------- 3. 등급 저장(관리자 부여) ---------- */
  const G2 = A.window.__ttGrade82Probe;
  ok('V82-18 등급 저장 키(ttokttok_teacher_grade_v1)', /ttokttok_teacher_grade_v1/.test(HTML) && !!A.window.__ttGrade82);
  const entry = A.window.__ttGrade82.set('kim', 'verified', '표준 평가·치료 교육 이수 · 경력 4년');
  ok('V82-19 등급 변경 즉시 반영(일반→인증)', entry && entry.grade === 'verified' && entry.pay === 70000, JSON.stringify(entry));
  a.click(a.$('.tabbtn[data-tab="teachers"]'));
  await sleep(150);
  ok('V82-20 카드 배지도 바뀐다', /인증/.test(a.$('#teacherList [data-teacher="kim"]').textContent));
  const saved = JSON.parse(A.window.localStorage.getItem('ttokttok_teacher_grade_v1') || '{}');
  ok('V82-21 기기 저장 + 변경 이력', saved.kim && saved.kim.grade === 'verified' && Array.isArray(saved._history) && saved._history[0].to === 'verified');
  const B = makeDom({ seed: { 'ttokttok_teacher_grade_v1': A.window.localStorage.getItem('ttokttok_teacher_grade_v1') } });
  await boot(B.window);
  await sleep(200);
  const b = H(B.window, B.doc);
  b.click(b.$('.tabbtn[data-tab="teachers"]'));
  await sleep(150);
  ok('V82-22 새로 열어도 등급 유지', /인증/.test(b.$('#teacherList [data-teacher="kim"]').textContent));
  const bad = B.window.__ttGrade82.set('kim', 'platinum', 'x');
  ok('V82-23 알 수 없는 등급은 일반으로 되돌린다', bad.grade === 'standard', JSON.stringify(bad));

  /* ---------- 4. 관리자 콘솔 ---------- */
  const seedAdmin = { 'ttokttok_admin_session_v1': JSON.stringify({ token: 'admin.token', phone: '010-****-8577', trust_until: Math.floor(Date.now() / 1000) + 86400 }) };
  const C = makeDom({ seed: seedAdmin, adminOk: true });
  await boot(C.window);
  await sleep(1700);
  const c = H(C.window, C.doc);
  c.click(c.$('#adminOpen80'));
  await sleep(300);
  ok('V82-30 관리자 등급·수당 카드', !!c.$('#adminGradeFee82') && /등급별 기본 수당/.test(c.text('#adminGradeFee82')));
  const pays = ['standard', 'verified', 'master'].map((k) => c.$('#ag82Pay_' + k));
  ok('V82-31 등급 3개 수당 입력 + 마스터 인센티브', pays.every((el) => !!el) && !!c.$('#ag82Inc_master') &&
    pays[0].value === '60000' && pays[1].value === '70000' && pays[2].value === '70000' && c.$('#ag82Inc_master').value === '50000',
    pays.map((el) => el && el.value).join(','));
  ok('V82-32 미리보기 합계가 90,000(정찰제)', /90,000원/.test(c.text('#ag82Preview')) && c.$$('#ag82Preview .ag82-prow').length === 3);
  c.set(c.$('#ag82Pay_standard'), '60000');
  c.set(c.$('#ag82Pay_verified'), '65000');
  c.click(c.$('#ag82PaySave'));
  await sleep(200);
  const Fc = C.window.__ttokttokFees80;
  ok('V82-33 등급 수당 저장이 설정에 반영', Fc.gradePayOf('verified') === 65000 && /조정 이력|저장/.test(c.text('#adminGradeFee82')), String(Fc.gradePayOf('verified')));
  c.set(c.$('#ag82Pay_verified'), '70000');
  c.click(c.$('#ag82PaySave'));
  await sleep(200);
  ok('V82-34 저장 뒤 미리보기 합계 다시 90,000', /90,000원/.test(c.text('#ag82Preview')));
  const rows = c.$$('#adminGradeList82 .ag82-trow');
  ok('V82-35 선생님 14명 등급 부여 목록', rows.length === 14 && !!c.$('[data-ag82-grade="park"]') && !!c.$('[data-ag82-reason="park"]'));
  c.set(c.$('[data-ag82-grade="han"]'), 'verified');
  c.set(c.$('[data-ag82-reason="han"]'), '표준 평가 교육 이수 · 응답률 96%');
  c.click(c.$('[data-ag82-save="han"]'));
  await sleep(200);
  ok('V82-36 관리자 화면에서 등급 부여 저장', /인증/.test(c.text('[data-ag82-row="han"]')) &&
    /표준 평가 교육 이수/.test((c.$('[data-ag82-reason="han"]') || {}).value || ''),
    c.text('[data-ag82-row="han"]').slice(0, 60) + ' / ' + ((c.$('[data-ag82-reason="han"]') || {}).value || ''));
  ok('V82-37 변경 이력 목록', /등급 변경 이력/.test(c.text('#adminGradeHist82')) && /인증/.test(c.text('#adminGradeHist82')));
  c.set(c.$('[data-ag82-reason="oh"]'), '<img src=x onerror=alert(1)>');
  c.click(c.$('[data-ag82-save="oh"]'));
  await sleep(150);
  const ohRow = c.$('[data-ag82-row="oh"]');
  ok('V82-38 인증 사유는 글자로만 저장(XSS 없음)', !ohRow.querySelector('img') && /<img/.test((c.$('[data-ag82-reason="oh"]') || {}).value || ''),
    ohRow.textContent.slice(0, 60));

  /* ---------- 5. 규칙 페이지 ---------- */
  c.click(c.$('#adminBack80') || c.$('.tabbtn[data-tab="mypage"]'));
  await sleep(80);
  c.click(c.$('#bookSheet101 [data-open-rules]'));
  await sleep(120);
  const rt = c.text('#rulesBody');
  ok('V82-40 규칙: 숨은 비용 없는 정찰제', /정찰제/.test(rt) && /숨은 비용/.test(rt));
  /* v155 · 고객 화면 규칙에서 내부 정산(등급별 수당·인센티브·소급 정산)을 빼고 고객 안내만 남긴다 */
  ok('V82-41 규칙(고객용): 내부 정산표 없음 · 정찰제 안내', !/선생님 정산 기준/.test(rt) && !/기본 수당/.test(rt) && !/수수료/.test(rt) && /정찰제/.test(rt));
  ok('V82-42 규칙: 결제액은 등급과 무관', /결제 금액이 달라지지 않/.test(rt) && /90,000원/.test(rt));
  ok('V82-43 규칙: 우수 치료사 인센티브(내부 재원) 없음', !/우수 치료사 인센티브/.test(rt) && !/똑똑쌤 몫/.test(rt));
  ok('V82-44 규칙: 선생님별 한시 할인은 없어졌다', !/한시 할인/.test(rt));
  ok('V82-45 규칙: 이미 결제한 회차 금액은 바뀌지 않는다', /이미 결제한 회차의 금액은 바뀌지 않습니다/.test(rt));

  /* ---------- 6. 첫 화면 ---------- */
  const H2 = makeDom();
  await boot(H2.window);
  await sleep(400);
  const h = H(H2.window, H2.doc);
  ok('V82-50 첫 화면 두 갈래 카드(직접 찾기 / 1:1 맞춤 추천)',
    h.$$('.h82-split .h82-card').length === 2 && /선생님 직접 찾기/.test(h.text('.h82-split')) && /1:1 맞춤 추천/.test(h.text('.h82-split')));
  ok('V82-51 두 카드는 다른 길로 간다', h.$('.h82-split .h82-card').getAttribute('data-go') === 'teachers' && !!h.$('.h82-split .h82-card.is-primary').getAttribute('data-book'));
  ok('V82-52 카톡 상담은 우측 아래 FAB', !!h.$('#kakaoFab94') && h.$('#kakaoFab94').getAttribute('href') === 'https://pf.kakao.com/_RiTxmX/chat');
  ok('V82-53 우리동네 선생님 가로 슬라이드', h.$$('#h82NearTrack .h82-tcard').length === 4 && /우리동네 선생님/.test(h.text('.h82-near-head')));
  const nearText = h.text('#h82NearTrack');
  ok('V82-54 가로 카드에 경력·응답률·등급', /경력 \d+년/.test(nearText) && /응답률/.test(nearText) && h.$$('#h82NearTrack .gb82').length === 4, nearText.slice(0, 90));
  /* v99 · 홈 바로가기는 두 칸으로 줄였다(중복·상담 버튼 제거) */
  ok('V82-55 퀵 메뉴는 한 칸(v101 · 찾기는 하단 탭)', h.$$('.h81-quick .h81-q').length === 1);
  ok('V82-56 탭바가 글자를 덮지 않게 아래 여백', h.$('#homeSimple81').classList.contains('has-tabpad82'));
  ok('V82-57 가격은 상품 페이지에서만 노출', !/90,000원/.test(h.text('.h81-sub')) && /90,000원/.test(h.text('#screen-product')));
  h.click(h.$('[data-h87-consult]') || h.$('#h94QuickChat'));
  await sleep(80);
  /* v119 · 채팅 탭은 없앴다 — 상담은 예약 상세·담당 선생님 화면의 대화 버튼과 카톡 FAB */
  ok('V82-58 상담 진입점은 대화 버튼·카톡 FAB', !h.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="chat"]') && !!h.$('#kakaoFab94') &&
    /data-chat-teacher/.test(HTML));
  h.click(h.$$('#callSheet [data-call-close]')[0]);
  await sleep(80);
  
  await sleep(80);
  /* v87 · 홈 '카톡 상담'은 카카오톡 채널(새 창)로 나가는 링크가 됐다 — 1:1 상담은 앱 상담함으로. */
  ok('V82-59 카톡 상담은 카카오톡 채널 링크', (function () { const a = h.$('#kakaoFab94'); return !!a && a.tagName === 'A' && a.getAttribute('href') === 'https://pf.kakao.com/_RiTxmX/chat'; })());
  h.click(h.$$('.h82-split .h82-card')[0]);
  await sleep(150);
  ok('V82-60 직접 찾기 → 선생님 화면', h.$('#screen-teachers').classList.contains('is-active') || !h.$('#teacherList').hidden);

  /* ---------- 7. 평가지 게이지 ---------- */
  const J = makeDom();
  await boot(J.window);
  await sleep(260);
  const j = H(J.window, J.doc);
  j.click(j.$('.tabbtn[data-tab="journal"]'));
  await sleep(200);
  ok('V82-70 고객 평가 카드에 게이지 4개', j.$$('#as81GuardianBody .as82-gauge').length === 4, String(j.$$('#as81GuardianBody .as82-gauge').length));
  const gsum = j.text('#as82Summary');
  ok('V82-71 한 줄 요약(통증 7→4 등)', /통증 .*7→4/.test(gsum) && /좋아졌어요/.test(gsum), gsum);
  ok('V82-72 게이지 접근성 이름', (j.$$('#as81GuardianBody .as82-gauge')[0].getAttribute('aria-label') || '').indexOf('10점') !== -1);
  ok('V82-73 게이지 폭이 점수와 같다', (j.$$('#as81GuardianBody .as82-gauge > i')[0].getAttribute('style') || '').indexOf('40%') !== -1,
    j.$$('#as81GuardianBody .as82-gauge > i')[0].getAttribute('style'));
  j.click(j.$('#as81GuardianOpen') || j.$('[data-as81-open]') || j.$('#as81GuardianCard'));
  await sleep(120);
  const histOpen = j.$('#assessHistorySheet') && j.$('#assessHistorySheet').classList.contains('is-open');
  ok('V82-74 평가 기록 시트도 게이지', !histOpen || j.$$('#as81HistoryBody .as82-gauge').length >= 8,
    String(j.$$('#as81HistoryBody .as82-gauge').length));

  /* ---------- 8. 선생님 화면 ---------- */
  const T = makeDom();
  await boot(T.window);
  await sleep(240);
  const t = H(T.window, T.doc);
  t.click(t.$('.tabbtn[data-tab="tp-mypage"]'));
  await sleep(120);
  ok('V82-80 선생님 화면 등급 카드', !!t.$('#tpGrade82') && /내 등급/.test(t.text('#tpGrade82')));
  ok('V82-81 정찰제·구성 안내(수당+수수료+운영)', /정찰제/.test(t.text('#tpGrade82')) && /똑똑쌤 수수료/.test(t.text('#tpGrade82')) && /운영·결제/.test(t.text('#tpGrade82')));
  ok('V82-82 희망 수당 슬라이더·한시 할인은 없어졌다', !t.$('#tpPayRange80') && !t.$('#tpPromoOn80'));
  ok('V82-83 등급 조건 안내', /표준 평가/.test(t.text('#tpGrade82')) && /인센티브/.test(t.text('#tpGrade82')));

  /* ---------- 8-2. 구역 탭(일지·정산) ---------- */
  ok('V82-84 일지 구역 탭 3개(요약·회차 기록·평가·인쇄)', j.$$('#journalSeg82 [data-jseg]').length === 3 && j.$$('#screen-journal .jp82').length >= 6);
  const sumOn = j.$$('#screen-journal .jp82.is-on').map((x) => x.getAttribute('data-jp'));
  ok('V82-85 기본은 요약 구역만', sumOn.length > 0 && sumOn.every((x) => x === 'summary'), sumOn.join(','));
  j.click(j.$('[data-jseg="record"]'));
  await sleep(60);
  const recOn = j.$$('#screen-journal .jp82.is-on').map((x) => x.getAttribute('data-jp'));
  ok('V82-86 탭을 누르면 그 구역만 보인다', recOn.length > 0 && recOn.every((x) => x === 'record') &&
    j.$('[data-jseg="record"]').getAttribute('aria-selected') === 'true' && j.$('[data-jseg="summary"]').getAttribute('aria-selected') === 'false', recOn.join(','));
  const A2 = makeDom({ seed: seedAdmin, adminOk: true });
  await boot(A2.window);
  await sleep(1700);
  const a2 = H(A2.window, A2.doc);
  a2.click(a2.$('#adminOpen80'));
  await sleep(300);
  ok('V82-87 관리자 구역 탭 6개(전체·등급·정산·포인트·예치금·계약)', a2.$$('#adminSeg82 [data-aseg]').length === 6);
  ok('V82-88 기본은 정산 대장 구역', a2.$$('#adminAll80 .ag82-pane.is-on').length === 1 &&
    a2.$('#adminAll80 .ag82-pane.is-on').getAttribute('data-ap') === 'settle');
  a2.click(a2.$('[data-aseg="fee"]'));
  await sleep(120);
  ok('V82-89 구역 전환 — 등급·수당만 보이고 등급 목록이 있다', a2.$('#adminAll80 .ag82-pane.is-on').getAttribute('data-ap') === 'fee' &&
    !!a2.$('#adminGradeFee82') && a2.$$('#adminGradeList82 .ag82-trow').length === 14);
  a2.click(a2.$('[data-aseg="overview"]'));
  await sleep(120);
  ok('V82-90 전체 현황 카드가 실제로 그려진다(빈 화면 아님)', (a2.$('#adminAllCards80') || {}).children.length >= 6,
    String(((a2.$('#adminAllCards80') || {}).children || []).length));

  /* ---------- 9. 네트워크·개인정보 ---------- */
  const hosts = A.state.calls.map((x) => x.url).filter((u) => !/ttokttok\.test|49-247-132-133\.sslip\.io/.test(u));
  ok('V82-90 외부 요청 없음(OTP 서버 제외)', hosts.length === 0, hosts.slice(0, 2).join(' | '));
  // v92 · 신고증 발급으로 정식 신고번호·센터 번호로 갱신
  ok('V82-91 사업자 문의 번호·신고 문구는 공개 값', /031-919-8577/.test(HTML) && /통신판매업 신고 제 2026-경기파주-4962 호/.test(HTML) &&
    /225-05-54959/.test(HTML));
  const D = makeDom({ seed: { 'ttokttok_teacher_grade_v1': '{broken' } });
  await boot(D.window);
  await sleep(200);
  const d2 = H(D.window, D.doc);
  d2.click(d2.$('.tabbtn[data-tab="teachers"]'));
  await sleep(150);
  ok('V82-92 손상된 등급 저장도 앱이 멈추지 않는다', D.errors.length === 0 && d2.$$('#teacherList .teacher').length === 14,
    D.errors.slice(0, 1).join(''));

  console.log('\n=== v82 jsdom: ' + pass + ' 통과 / ' + fail + ' 실패 ===');
  if (fail) { console.log('FAILURES:'); fails.forEach((f) => console.log(' - ' + f)); process.exitCode = 1; }
}

run().catch((e) => { console.error(e); process.exitCode = 1; });
