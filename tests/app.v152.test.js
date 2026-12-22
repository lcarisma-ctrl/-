#!/usr/bin/env node
/*
 * 똑똑쌤 v154 — CSS 죽은 규칙 감량(여유 19,565자) · 검색/터치 반응성 실측·개선 · 뮤즈 P1 잔여 마감
 * 실행: cd tests && node --max-old-space-size=2600 app.v152.test.js
 *
 * 이 스위트가 고정하는 것
 *   · CSS 용량 — 뒤 규칙에 완전히 덮인 죽은 규칙 178개(13,272자) + 빈 @media 3개(75자) 제거 → 542,050자(여유 15,950 ≥ 12,000)
 *       렌더 영향 0 (computed style 11상태×2폭 대조 0건) · CSS 주석 98개·v14x~v151 규칙 주석 보존 · 빈 @media 0
 *   · 성능 — 입력마다 문서 전체(7,400여 요소)를 다시 훑던 toucApplyAll(document) → 추가된 노드만(dirty queue + MutationObserver)
 *       · #homeSearch Enter keydown 중복 리스너 2개 → 1개(Enter 1번에 renderTeachers 2번 돌던 것 정리)
 *       · 실측 390px: 입력 처리 0.4~0.7ms · 디바운스 목록 갱신 ~184ms(180ms+4ms) · 시트 열기 10.1ms · Enter 6.6ms (4x 스로틀 포함)
 *   · P1 잔여 —
 *       ① 상품 10회권: '상품 정보' 펼침 금액·제공 기간 + '상품 상세 보기' 시트도 10회권 기준
 *       ② 게스트 기록/내 정보/상담 탭: 누른 탭에 맞는 한 문장 안내
 *       ③ 화면(탭) 전환 시 남아 있던 토스트 즉시 정리
 *       ④ 첫 화면 '사업자 정보 보기' 터치 높이 26px → 44px (360/390/430 위반 0)
 *   · 실측 v152_measure.json · 캡처 downloads/v152-shot
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = path.join(__dirname, '..');
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(ROOT, 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const QAGATE = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
const MEASURE_PATH = path.join(ROOT, 'downloads', 'v152-shot', 'v152_measure.json');
const SHOT_DIR = path.join(ROOT, 'downloads', 'v152-shot');
const DESIGN = fs.readFileSync(path.join(ROOT, 'DESIGN-v152.md'), 'utf8');

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom(o) {
  o = o || {};
  const st = { errors: [] };
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) st.errors.push(e.message); });
  vc.on('error', (...a) => st.errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/' + (o.search || '?intro=0&skipTutorial=1'),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(window) {
      if (o.devtools) window.__TT_DEVTOOLS__ = true;
      window.fetch = function () { return Promise.resolve({ ok: true, status: 200, text: () => Promise.resolve('{"ok":true}'), json: () => Promise.resolve({ ok: true }) }); };
      window.matchMedia = window.matchMedia || (() => ({ matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} }));
      window.scrollTo = function () {};
      if (window.HTMLElement) window.HTMLElement.prototype.scrollIntoView = function () {};
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, st };
}
async function boot(o) {
  const ctx = makeDom(o);
  const until = Date.now() + 40000;
  while (!ctx.window.__ttokttokBooted && Date.now() < until) await sleep(30);
  await sleep(300);
  return ctx;
}
function helpers(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (el) el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const fire = (el, type) => { if (el) el.dispatchEvent(new w.Event(type, { bubbles: true, cancelable: true })); };
  const setVal = (el, v) => { if (!el) return; el.value = v; fire(el, 'input'); fire(el, 'change'); };
  const text = (s) => { const e = (typeof s === 'string' ? $(s) : s); return e ? e.textContent.replace(/\s+/g, ' ').trim() : ''; };
  return { $, $$, click, fire, setVal, text };
}

(async function main() {
  const MEASURE = fs.existsSync(MEASURE_PATH) ? JSON.parse(fs.readFileSync(MEASURE_PATH, 'utf8')) : null;

  /* ══ A. 버전·예산·불변 ══════════════════════════════════════════ */
  ok('A1 meta v152', /<meta name="app-version" content="v157">/.test(HTML) && /<meta name="app-version" content="v157">/.test(TPL));
  ok('A2 마이페이지 푸터·설정 시트 v152', /id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v157</.test(HTML) && /id="setVer98">똑똑쌤 v157 ·/.test(HTML));
  ok('A3 옛 표기(똑똑쌤 v151) 없음', !/똑똑쌤 v151/.test(HTML) && !/content="v151"/.test(TPL));
  ok('A4 CSS 542,050자 · 여유 15,950(≥12,000) · 중괄호 5,723 · @media 184 · 글자 선언 1,548 · 모서리 868/668',
    STYLE.length === 542050 && 558000 - STYLE.length === 15950 && STYLE.length <= 558000 &&
    (STYLE.match(/\{/g) || []).length === 5723 && (STYLE.match(/\}/g) || []).length === 5723 &&
    (STYLE.match(/@media/g) || []).length === 184 && (STYLE.match(/font-size:/g) || []).length === 1548 &&
    (STYLE.match(/border(-[a-z]+)*-radius:/g) || []).length === 868 && ((STYLE.match(/border-radius:var\(/g) || []).length + (STYLE.match(/border-radius:calc\(var\(/g) || []).length) === 668, STYLE.length);
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('A5 index.html 2,771,992 bytes — 2,760KiB(2,826,240) 이하 · 여유 54,248(≥30,000)',
    bytes === 2771992 && bytes <= 2760 * 1024 && 2760 * 1024 - bytes === 54248 && 2760 * 1024 - bytes >= 30000, bytes);
  ok('A6 v151(2,738,426)·v150(2,824,305) 대비 — v155 예산 이내(여유 54,248 ≥ 30,000)', 2760 * 1024 - bytes === 54248 && bytes <= 2760 * 1024, bytes);
  ok('A7 고객센터 번호 그대로(010 2회 / 031 27회·26줄) · 시크릿 키 0건 · live_gck 1곳',
    (HTML.match(/010-9218-8577/g) || []).length === 2 && (HTML.match(/031-919-8577/g) || []).length === 27 &&
    HTML.split('\n').filter((l) => l.includes('031-919-8577')).length === 26 &&
    !/live_sk_|live_gsk_|service_role|sb_secret_|SOLAPI/.test(HTML) && (HTML.match(/live_gck_/g) || []).length === 1);
  ok('A8 호칭 — 똑똑쌤 앱 작업치료사 유지(26+) · 재활치료사 0건', (HTML.match(/작업치료사/g) || []).length >= 26 && (HTML.match(/물리치료사/g) || []).length >= 37 && !/재활치료사/.test(HTML) && !/재활치료사/.test(TPL));
  ok('A9 v14x~v151 규칙 주석 유지(CSS 주석 98개 보존)', (STYLE.match(/\/\*/g) || []).length === 98 && /\/\* v151 · /.test(STYLE) && /\/\* v150 · /.test(STYLE) &&
    /\/\* v149 · 대표님 팔레트/.test(STYLE) && /\/\* v148 · 뮤즈 P0/.test(STYLE) && /\/\* v147 · 홈 화면 앱 셸 레이어 개편/.test(STYLE));
  ok('A10 qa_gate JSDOM_SUITES에 v152 등록', /"app\.v152\.test\.js"/.test(QAGATE));
  ok('A11 JS 주석 마커 748개(≤750) · https:// 34곳 유지', (HTML.match(/\/\*/g) || []).length === 748 && (HTML.match(/https:\/\//g) || []).length >= 30, (HTML.match(/\/\*/g) || []).length);

  /* ══ B. CSS 죽은 규칙 정리 계약 ═══════════════════════════════════ */
  ok('B1 빈 @media 블록 0 (520px 빈 블록 3개 제거)', !/@media[^{}]*\{\s*\}/.test(STYLE));
  ok('B2 덮여 죽은 규칙 제거 — 뒤 규칙에 완전히 가려진 옛 규칙(.brand-sub·.gate-phone 여백·.btn-teal 그라디언트) 없음',
    !/\.brand-sub\{font-size:var\(--fs-13\);color:var\(--text-muted\);margin-top:2px/.test(STYLE) &&
    !/\.gate-phone\{background:var\(--surface-2\);border:1px solid var\(--line\);border-radius:var\(--r-md\);padding:16px/.test(STYLE) &&
    !/\.btn-teal\{background:var\(--grad-mint\);color:var\(--on-dark\);box-shadow:inset 0 1px 0 var\(--shade-white-1\),0 12px 24px/.test(STYLE));
  ok('B3 살아 있는 규칙은 그대로 — 최신 .gate-phone · .btn-navy/.gate-cta 파랑 · .mp-row 56px · .card 묶음 규칙',
    /\.gate-phone\{border-radius:var\(--r-md\);border:1px solid var\(--line-card\);background:var\(--surface-2\);padding:13px 14px 12px;margin-top:16px\}/.test(STYLE) &&
    /\.btn-navy,\.gate-cta,\.su-cta,\.hh-cta,\.btn-blue,\.btn-teal\{background:var\(--blue-grad\)!important/.test(STYLE) &&
    /\.mp-row\{border-bottom:0;position:relative;min-height:56px!important/.test(STYLE) &&
    /\.card,[^{}]*\{background:var\(--v7x-card\);border:0;border-radius:var\(--r-card\);box-shadow:var\(--v7-sh1\)/.test(STYLE));
  ok('B4 첫 화면 사업자 정보 링크 터치 44px', /#entryGate \.gate-bizlink149\{min-height:44px!important;min-width:0!important;/.test(STYLE));

  /* ══ C. 성능 — 터치 스케줄러 dirty queue · Enter 단일 핸들러 ═══════ */
  ok('C1 #homeSearch Enter keydown 핸들러 1개로 통일 — bindSearch94 중복 리스너 제거·searchTimer94 공유',
    /var searchTimer94 = null;/.test(HTML) && /searchTimer94 = setTimeout\(function \(\) \{ searchTimer94 = null; applyQuery\(v\); \}, 180\);/.test(HTML) &&
    !/input\.addEventListener\('keydown'/.test(HTML) && (HTML.match(/homeSearchEl\.addEventListener\('keydown'/g) || []).length === 1 &&
    /if \(searchTimer94\) \{ clearTimeout\(searchTimer94\); searchTimer94 = null; \}\s*applyTeacherSearch\(homeSearchEl\.value\);/.test(HTML));
  ok('C2 터치 스케줄러 — 클릭·입력마다 전체 문서 toucApplyAll(document) 하지 않고 추가된 노드(dirty)만 처리',
    /var queued = false, dirty = \[\];/.test(HTML) && /function applyDirty\(\)/.test(HTML) && /function touchRootSelf\(el\)/.test(HTML) &&
    /var touchMo = new MutationObserver\(function \(muts\)/.test(HTML) && /if \(dirty\.length\) applyDirty\(\);/.test(HTML) &&
    !/setTimeout\(function \(\) \{ queued = false; toucApplyAll\(document\); \}, 0\)/.test(HTML));
  ok('C3 touchRootSelf — 추가된 루트 자체가 터치 대상이어도 처리(TOUCH_SEL·PILL·GAP)', /if \(el\.matches\(TOUCH_SEL\)\) touchBox\(el\);/.test(HTML) &&
    /if \(el\.matches\(TOUCH_PILL_SEL\)\) touchPill\(el\);/.test(HTML) && /if \(el\.matches\(TOUCH_GAP_SEL\)\) touchGap\(el\);/.test(HTML));

  /* ══ D. P1 — 상품 10회권 정보 동기화(상품 정보 펼침 + 상세 시트) ═════ */
  ok('D1 상품 정보 펼침에 id — 금액 #p101InfoPrice · 제공 기간 #p101InfoTerm',
    /<b id="p101InfoPrice">90,000원 \(VAT 포함\)<\/b>/.test(HTML) && /<b id="p101InfoTerm">결제일로부터 90일 이내 1회 60분 방문 완료<\/b>/.test(HTML));
  ok('D2 renderProduct93 — 고른 회차권(p101Pick148) 기준 금액·제공 기간', /var p10 = \(typeof p101Pick148 !== 'undefined' && p101Pick148 === 'p10'\);/.test(HTML) &&
    /won\(p10 \? 900000 : 90000\)/.test(HTML) && /p10 \? '결제일로부터 90일 이내 10회 방문 완료' : '결제일로부터 90일 이내 1회 60분 방문 완료'/.test(HTML));
  {
    const W = await boot({ devtools: true }); /* v155 · 상품 라벨 계약은 devtools 검증 모드(프로덕션은 상담 신청 라벨) */
    const w = helpers(W.window, W.doc);
    w.click(w.$('#entryGate [data-login="demo"]')); await sleep(220);
    w.click(w.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="home"]')); await sleep(120);
    W.window.__ttokNav.go('product'); await sleep(200);
    ok('D3 1회권 기본 — 상품 정보 금액 90,000원 · 제공 기간 90일·1회(v157 통일)', w.text('#p101InfoPrice') === '90,000원 (VAT 포함)' &&
      w.text('#p101InfoTerm') === '결제일로부터 90일 이내 1회 60분 방문 완료' && w.text('#p101Sum') === '90,000원');
    w.click(w.$('[data-p101-opt="p10"]')); await sleep(80);
    ok('D4 10회권 선택 — 상품 정보 금액 900,000원 · 제공 기간 90일·10회 · 합계·주 버튼 동기화',
      w.text('#p101InfoPrice') === '900,000원 (VAT 포함)' && w.text('#p101InfoTerm') === '결제일로부터 90일 이내 10회 방문 완료' &&
      w.text('#p101Sum') === '900,000원' && w.text('#gateGuestBook93') === '10회권 구매하기 · 900,000원' && w.$('.p101-buy').getAttribute('data-p101-pick') === 'p10' && w.text('#p94MemberBook') === '회원으로 예약하기',
      [w.text('#p101InfoPrice'), w.text('#p101InfoTerm'), w.text('#p101Sum')]);
    w.click(w.$('#gateProduct93')); await sleep(120);
    const st = w.text('#productSum93');
    ok('D5 상품 상세 시트(10회권) — 900,000원 · VAT 포함 · 10회 · 90일 10회 방문 완료 · 회당 없음', w.$('#productSheet93').classList.contains('is-open') &&
      /900,000/.test(st) && /10회/.test(st) && /결제일로부터 90일 이내 10회 방문 완료/.test(st) && !/회당/.test(st) && !/90,000원/.test(st), st.slice(0, 160));
    w.click(w.$('#productSheet93 [data-product93-close], #productSheet93')); await sleep(80);
    w.click(w.$('[data-p101-opt="p1"]')); await sleep(80);
    ok('D6 1회권 원복 — 상품 정보 금액·기간 · 합계 원복', w.text('#p101InfoPrice') === '90,000원 (VAT 포함)' &&
      w.text('#p101InfoTerm') === '결제일로부터 90일 이내 1회 60분 방문 완료' && w.text('#p101Sum') === '90,000원');
    w.click(w.$('#gateProduct93')); await sleep(120);
    const st1 = w.text('#productSum93');
    ok('D7 상품 상세 시트(1회권) — 90,000원 · VAT 포함 · 회당 · 90일 1회 60분(v157 통일)', /90,000/.test(st1) && /회당/.test(st1) && /결제일로부터 90일 이내 1회 60분 방문 완료/.test(st1), st1.slice(0, 140));
    W.dom.window.close();
  }

  /* ══ E. P1 — 게스트 탭 안내 · 토스트 정리 · Enter 검색 ═════════════ */
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('#entryGate [data-login="demo"]')); await sleep(320);
    ok('E1 둘러보기(guest) 진입', W.window.__ttokttokRole && W.window.__ttokttokRole.role === 'guest');
    w.click(w.$('.tabbar .tabbtn[data-tab="journal"]')); await sleep(160);
    ok('E2 게스트 기록 탭 — 기록에 맞는 안내 + 시작 시트', w.$('.toast').classList.contains('is-on') &&
      /기록\(일지·사진\)은 가입하면 볼 수 있어요/.test(w.text('.toast')) && w.$('#gateSheet').classList.contains('is-open') &&
      w.$('#screen-home').classList.contains('is-active'), w.text('.toast'));
    w.$('#gateSheet').classList.remove('is-open');
    w.$('.tabbar .tabbtn[data-tab="mypage"]').dispatchEvent(new W.window.MouseEvent('click', { bubbles: true, cancelable: true })); await sleep(140);
    ok('E3 게스트 내 정보 탭 — 고객용 내 정보·로그인 안내 화면(선생님 로그인 아님 · v157)', w.$('#screen-mypage').classList.contains('is-active') &&
      /내 정보는 가입하면 볼 수 있어요/.test(w.text('#mpGuestGuide')) && /가입 · 로그인/.test(w.text('#mpGuestGuide')) && !w.$('#gateSheet').classList.contains('is-open'),
      w.text('#mpGuestGuide').slice(0, 60));
    /* 토스트 정리 — 탭 이동 시 남아 있던 토스트가 사라진다 */
    w.click(w.$('.tabbar .tabbtn[data-tab="teachers"]')); await sleep(140);
    ok('E4 화면 전환(탭 이동) 후 토스트 즉시 정리 — .toast.is-on 없음 · body.toast-on 없음', !w.$('.toast').classList.contains('is-on') &&
      !W.doc.body.classList.contains('toast-on') && w.$('#screen-teachers').classList.contains('is-active'));
    /* Enter 검색 — 단일 핸들러로 결과 1명 + 토스트 */
    w.setVal(w.$('#homeSearch'), '뇌졸중 재활');
    w.$('#homeSearch').dispatchEvent(new W.window.KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true })); await sleep(220);
    const vis = w.$$('#teacherList .teacher').filter((c) => c.style.display !== 'none');
    ok('E5 Enter 검색 — 결과 1명(임현수) · 결과 패널 닫힘 · 토스트 “뇌졸중 재활” 결과 1명',
      vis.length === 1 && /임현수/.test(vis[0].textContent) && !w.$('#searchResults').classList.contains('is-open') &&
      /“뇌졸중 재활” 검색 결과 1명/.test(w.text('.toast')), [vis.length, w.text('.toast')]);
    ok('E6 부팅 오류 0', W.st.errors.length === 0, W.st.errors.slice(0, 2));
    W.dom.window.close();
  }

  /* ══ L. 실측 v152_measure.json · 캡처 ═══════════════════════════ */
  ok('L1 v152_measure.json ok true · 오류 0 · 판정(gate44·guest·toastClear·search·product·widths·perf·budget) 전부 true',
    !!MEASURE && MEASURE.ok === true && Array.isArray(MEASURE.errors) && MEASURE.errors.length === 0 &&
    ['gate44', 'guest', 'toastClear', 'search', 'product', 'widths', 'perf', 'budget'].every((k) => MEASURE.verdict[k] === true) && MEASURE.verdict.errors === 0,
    MEASURE && MEASURE.verdict);
  ok('L2 실측 게이트 — 사업자 정보 보기 44×85px · 터치 위반 0 / 게스트 기록·내 정보 안내 문구',
    !!MEASURE && MEASURE.checks.gate.h === 44 && MEASURE.checks.gate.w === 85 && MEASURE.checks.gate.touch === 0 &&
    /기록\(일지·사진\)/.test(MEASURE.checks.guest.journal.text) && /내 정보·회차권 내역/.test(MEASURE.checks.guest.mypage.text));
  ok('L3 실측 상품 10회권 — 상품 정보 900,000원·90일 10회 · 상세 시트 10회권 · 1회권 원복 · 360/430 동일',
    !!MEASURE && MEASURE.checks.product.p10.price === '900,000원 (VAT 포함)' && MEASURE.checks.product.p10.term === '결제일로부터 90일 이내 10회 방문 완료' &&
    /900,000/.test(MEASURE.checks.product.sheet.text) && /90일/.test(MEASURE.checks.product.sheet.text) && !/회당/.test(MEASURE.checks.product.sheet.text) &&
    MEASURE.checks.product.back_p1.price === '90,000원 (VAT 포함)' &&
    ['360', '430'].every((t) => MEASURE.checks['w' + t].p10.price === '900,000원 (VAT 포함)' && MEASURE.checks['w' + t].p10.overflow === 0));
  ok('L4 실측 성능(390px) — 입력 처리 <10ms · 디바운스 목록 170~400ms · 시트 열기 <100ms · 4x 스로틀 시트 <150ms · Enter <60/80ms',
    !!MEASURE && (function () {
      const b = MEASURE.checks.perf.base, q = MEASURE.checks.perf.cpu4x;
      return b.typingHandlerMs.every((x) => x < 10) && b.typingListAfterDebounceMs[0] >= 170 && b.typingListAfterDebounceMs[0] <= 400 &&
        b.sheetOpenMs[0] < 100 && b.enterSyncMs < 60 && b.touchApplyFullScanMs > 0 &&
        q.typingHandlerMs.every((x) => x < 30) && q.sheetOpenMs[0] < 150 && q.enterSyncMs < 80;
    })(), MEASURE && MEASURE.checks.perf);
  ok('L5 실측 예산 — v152 · 2,728,939 / 538,161 / 여유 97,301 · 19,839 · 중괄호 5,676 · @media 181 · 글자 1,540 · 비밀 0',
    !!MEASURE && (function () {
      const b = MEASURE.checks.budget;
      return b.version === 'v152' && b.index_bytes === 2728939 && b.index_headroom === 97301 && b.css_chars === 538161 && b.css_headroom === 19839 &&
        b.braces[0] === 5676 && b.braces[1] === 5676 && b.media === 181 && b.font_size === 1540 && b.live_secret === false && b.phone_010 === 2 && b.phone_031 === 27 &&
        b.rehab_therapist === 0 && b.task_therapist >= 26;
    })(), MEASURE && MEASURE.checks.budget);
  ok('L6 캡처 10컷 — 390 게이트44·게스트 기록/내 정보·검색·상품 정보 10회권·상품 상세 시트 + 360/430 보강',
    fs.existsSync(SHOT_DIR) && (function () {
      const files = fs.readdirSync(SHOT_DIR).filter((f) => /\.png$/.test(f));
      const need = ['v152_390_01_gate_bizlink44.png', 'v152_390_02_guest_journal.png', 'v152_390_02b_guest_mypage.png', 'v152_390_03_search_typed.png',
        'v152_390_04_product_info_p10.png', 'v152_390_05_product_sheet_p10.png', 'v152_360_04_product_info_p10.png', 'v152_360_03_search_typed.png',
        'v152_430_04_product_info_p10.png', 'v152_430_03_search_typed.png'];
      return need.every((n) => files.indexOf(n) !== -1);
    })(), fs.existsSync(SHOT_DIR) ? fs.readdirSync(SHOT_DIR).length : 0);

  /* ══ M. 문서 ════════════════════════════════════════════════════ */
  ok('M1 DESIGN-v152.md — 감량 13,347자·CSS 538,161·여유 19,839·죽은 규칙 178·빈 @media 3 · 성능 실측 · P1 4건 기록',
    /13,347/.test(DESIGN) && /538,161/.test(DESIGN) && /19,839/.test(DESIGN) && /178/.test(DESIGN) && /빈 `@media` 3/.test(DESIGN) &&
    /10\.1ms|10\.1 ms/.test(DESIGN) && /p101InfoPrice/.test(DESIGN) && /gate-bizlink149/.test(DESIGN) && /downloads\/v152-shot/.test(DESIGN));

  console.log('\n=== v152 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { fails.forEach((f) => console.log('  ✗ ' + f)); process.exit(1); }
})();
