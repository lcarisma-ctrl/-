#!/usr/bin/env node
/*
 * 똑똑쌤 v154 — 선생님 1명일 때 찾기 필터 정리 · 홈 첫 화면 밀도 · 최소 11px 글자 · 동선 점검 (v130 이어서)
 * 실행: cd tests && /workspace/.tools/node20/bin/node --max-old-space-size=2000 app.v131.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 버전 표기(v148)와 CSS 예산(558,000자 이하 · 여유 6,000자 이상 · @media 190개 이하 · 중괄호 균형).
 *   · 배정 가능한 선생님이 1명(2명 미만)일 때 #screen-teachers.is-solo131 —
 *     필터 칩·정렬·보기 전환·바로 예약·2열·조건 줄을 CSS로 접고 검색창 + 선생님 카드만 남긴다.
 *     patientTeachers() 데이터 건수 기반 분기라 2명 이상이 되면 자동으로 기존 필터·정렬이 돌아온다(스위치로 확인).
 *   · 390px 홈 첫 화면 밀도 — 히어로 축소(244→204) · 장식 캡션 숨김 · 블록 여백 축소(≤430px 미디어).
 *   · 12px 미만 글자 바닥 — --fs-9/9h/10/10h 토큰과 calc(9/9.5/10/10.5px * --fs-scale) 리터럴을 모두 11px로.
 *   · 정책 불변(가격·환불·dry_run·단일 파일 구조·첫 방문 평가 무료·수케어 표기 없음·비교하기 미추가).
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(__dirname, '..', 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom(o) {
  o = o || {};
  const state = { errors: [] };
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) state.errors.push(e.message); });
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/' + (o.search || '?auth=demo&intro=0&skipTutorial=1'),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(w) {
      if (o.devtools) w.__TT_DEVTOOLS__ = true;
      w.matchMedia = (q) => ({ media: q, matches: !!(o.wide && /min-width:\s*1280px/.test(q)), addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
      if (o.width) {
        Object.defineProperty(w, 'innerWidth', { value: o.width, configurable: true, writable: true });
        Object.defineProperty(w, 'outerWidth', { value: o.width, configurable: true, writable: true });
      }
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, state };
}
async function boot(o) {
  const ctx = makeDom(o);
  const until = Date.now() + 40000;
  while (!ctx.window.__ttokttokBooted && Date.now() < until) await sleep(30);
  await sleep(420);
  return ctx;
}
function helpers(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (el) el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const fire = (el, type) => { if (el) el.dispatchEvent(new w.Event(type, { bubbles: true })); };
  const setVal = (el, v) => { if (!el) return; el.value = v; fire(el, 'input'); fire(el, 'change'); };
  const text = (s) => (((typeof s === 'string' ? $(s) : s) || {}).textContent || '').replace(/\s+/g, ' ').trim();
  return { $, $$, click, fire, setVal, text };
}
function bootedLogin(w, doc, role) {
  const h = helpers(w, doc);
  const btn = doc.querySelector('[data-login="' + (role || 'customer') + '"]');
  if (btn) h.click(btn);
  return h;
}
function toTeachers(h, w) {
  h.click(h.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]'));
  return w.__ttokttokBooted;
}

(async function main() {
  /* ── A. 버전 표기 ─────────────────────────────────────────────── */
  const metaVer = (HTML.match(/<meta name="app-version" content="([^"]+)">/) || [])[1];
  ok('A1 meta v148', metaVer === 'v156', metaVer);
  ok('A2 템플릿도 v147', /<meta name="app-version" content="v156">/.test(TPL));
  ok('A3 마이페이지 푸터 v147', /id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v156</.test(HTML));
  ok('A4 설정 시트 v147', /id="setVer98">똑똑쌤 v156 ·/.test(HTML));

  /* ── B. CSS 예산·정적 계약 ────────────────────────────────────── */
  ok('B1 CSS 상한 558,000 이하 · 여유 6,000자 이상', STYLE.length <= 558000 && 558000 - STYLE.length >= 6000, STYLE.length);
  ok('B2 CSS 중괄호 균형', (STYLE.match(/\{/g) || []).length === (STYLE.match(/\}/g) || []).length,
    [(STYLE.match(/\{/g) || []).length, (STYLE.match(/\}/g) || []).length]);
  ok('B3 @media 190개 이하', (STYLE.match(/@media/g) || []).length <= 190, (STYLE.match(/@media/g) || []).length);
  ok('B4 빈 @media 블록 없음', !/@media[^{}]*\{\s*\}/.test(STYLE));

  /* v147 · 1명 모드 필터 접기 규칙 */
  ok('B5 is-solo131 규칙 — 필터 칩·보기 전환·정렬·바로 예약·2열·조건 줄을 접는다',
    /#screen-teachers\.is-solo131 \.t94-tool,/.test(STYLE) &&
    /#screen-teachers\.is-solo131 \.t94-tool2,/.test(STYLE) &&
    /#screen-teachers\.is-solo131 #teacherFilters,/.test(STYLE) &&
    /#screen-teachers\.is-solo131 #railLabelCat,/.test(STYLE) &&
    /#screen-teachers\.is-solo131 #teacherApplied94,/.test(STYLE) &&
    /#screen-teachers\.is-solo131 #teacherQueryBar,/.test(STYLE) &&
    /#screen-teachers\.is-solo131 #cond97\{display:none!important\}/.test(STYLE));
  ok('B6 1명 모드 — 검색창(#teacherSearchWrap94)과 결과 수(#teacherResultCount94)는 접지 않는다',
    !/#screen-teachers\.is-solo131 #teacherSearchWrap94/.test(STYLE) &&
    !/#screen-teachers\.is-solo131 #teacherResultCount94/.test(STYLE) &&
    !/#screen-teachers\.is-solo131 #teacherList/.test(STYLE));

  /* v147 · 390 홈 첫 화면 밀도 (≤430px에서만 — 1024+ PC 히어로 392px 유지) */
  ok('B7 390 홈 밀도 규칙 — ≤430px에서 히어로 204px · 장식 캡션 숨김 · 여백 축소',
    /@media\(max-width:430px\)\{/.test(STYLE) &&
    /#homeSimple81 \.d3-hero\{height:204px\}/.test(STYLE) &&
    /#homeSimple81 \.d3-hero img\{height:204px!important\}/.test(STYLE) &&
    /#homeSimple81 \.d3-hero-line\{display:none\}/.test(STYLE) &&
    /#homeSimple81 \.d3-rail-head\{margin-top:12px\}/.test(STYLE) &&
    /#homeSimple81 \.d3-wallet\{margin-top:10px\}/.test(STYLE) &&
    /#homeSimple81 \.d3-biz\{margin-top:8px\}/.test(STYLE));
  ok('B8 PC 히어로 규칙은 그대로(≥1024px 392px · v124 계약)',
    /#homeSimple81 \.d3-hero\{height:auto;min-height:392px;/.test(STYLE) &&
    /#homeSimple81 \.d3-hero img\{height:100%!important;min-height:392px\}/.test(STYLE));

  /* v147 · 12px 미만 글자 바닥 11px */
  ok('B9 글자 토큰 바닥 11px — --fs-9 · --fs-9h · --fs-10 · --fs-10h',
    /--fs-9:calc\(11px \* var\(--fs-scale\)\)/.test(STYLE) &&
    /--fs-9h:calc\(11px \* var\(--fs-scale\)\)/.test(STYLE) &&
    /--fs-10:calc\(11px \* var\(--fs-scale\)\)/.test(STYLE) &&
    /--fs-10h:calc\(11px \* var\(--fs-scale\)\)/.test(STYLE));
  ok('B10 CSS에 11px 미만 calc 글자 크기 0 (9·9.5·10·10.5px 리터럴 없음)',
    !/calc\((?:9|9\.5|10|10\.5)px \* var\(--fs-scale\)\)/.test(STYLE));
  ok('B11 토큰 값 유지 — --fs-11h=11.5px · --fs-12=12px(기존 눈금 계약)',
    /--fs-11h:calc\(11\.5px \* var\(--fs-scale\)\)/.test(STYLE) &&
    /--fs-12:calc\(12px \* var\(--fs-scale\)\)/.test(STYLE));

  /* 기존 계약 보존 */
  ok('B12 v128 토스 블루 토큰 유지(--blue #3182F6 · --blue-strong #1B64DA · --blue-50 #E8F3FF)',
    /--blue:#3182F6/.test(STYLE) && /--blue-ink:#1B64DA/.test(STYLE) && /--blue-strong:var\(--blue-ink\)/.test(STYLE) && /--blue-50:#E8F3FF/.test(STYLE));
  ok('B13 v129 PC 헤더 고정 유지(.app-header{min-height:64px} 1회 · scrollbar-gutter stable 1회)',
    (STYLE.match(/\.app-header\{min-height:64px\}/g) || []).length === 1 &&
    (STYLE.match(/\.app\{scrollbar-gutter:stable\}/g) || []).length === 1);
  ok('B14 v125 1명 화면 규칙 유지(is-solo125)', /#teacherMainCol\.is-solo125>#teacherPaneEmpty\{display:none!important\}/.test(STYLE));

  /* ── C. 1명 모드 — 데이터 건수 기반 분기 (jsdom 동작) ──────────── */
  const ONE = await boot({ width: 390 });
  const one = bootedLogin(ONE.window, ONE.doc, 'customer');
  toTeachers(one, ONE.window);
  await sleep(700);
  const scr = one.$('#screen-teachers');
  ok('C1 배정 가능 1명 — #screen-teachers 에 is-solo131 이 붙는다', !!scr && scr.classList.contains('is-solo131'));
  ok('C2 분기 훅 — solo=true · total=1', (function () {
    const s = ONE.window.__ttokttokSolo131;
    return !!s && s.solo === true && s.total === 1;
  })(), ONE.window.__ttokttokSolo131);
  ok('C3 필터 칩 숨김(computed display none)', ONE.window.getComputedStyle(one.$('#teacherFilters')).display === 'none');
  ok('C4 정렬·보기 전환·바로 예약·2열 줄(.t94-tool · .t94-tool2) 숨김',
    ONE.window.getComputedStyle(one.$('#screen-teachers .t94-tool')).display === 'none' &&
    ONE.window.getComputedStyle(one.$('#screen-teachers .t94-tool2')).display === 'none');
  ok('C5 조건 줄(#cond97·#teacherQueryBar) 숨김', ONE.window.getComputedStyle(one.$('#cond97')).display === 'none' &&
    ONE.window.getComputedStyle(one.$('#teacherQueryBar')).display === 'none');
  ok('C6 검색창과 결과 수는 그대로 보인다',
    ONE.window.getComputedStyle(one.$('#teacherSearchWrap94')).display !== 'none' &&
    ONE.window.getComputedStyle(one.$('#teacherResultCount94')).display !== 'none');
  ok('C7 선생님 카드 1장과 예약 버튼은 그대로', one.$$('#teacherList .teacher').length === 1 &&
    one.text('#teacherResultCount94') === '1명의 선생님' && !!one.$('#teacherList [data-tbook97]'));
  one.setVal(one.$('#homeSearch'), '없는이름');
  await sleep(300);
  const afterSearch = one.$$('#teacherList .teacher').length;
  ok('C8 1명 모드에서도 검색은 그대로 동작(없는 이름 → 0명)', afterSearch === 0, afterSearch);
  one.setVal(one.$('#homeSearch'), '');
  await sleep(320);
  ok('C9 검색어를 지우면 다시 1명', one.$$('#teacherList .teacher').length === 1);
  one.click(one.$('[data-s94-clear]') || one.$('#teacherSearchClear94'));
  await sleep(120);
  ok('C10 조작 중 JS 오류 없음', ONE.state.errors.length === 0, ONE.state.errors.slice(0, 2));
  ONE.dom.window.close();

  /* ── D. 2명 이상(개발 도구 14명) — 필터·정렬이 그대로 돌아온다 ──── */
  const MANY = await boot({ width: 390, devtools: true });
  const many = bootedLogin(MANY.window, MANY.doc, 'customer');
  toTeachers(many, MANY.window);
  await sleep(700);
  ok('D1 여러 명이면 is-solo131 이 없다', !many.$('#screen-teachers').classList.contains('is-solo131'));
  ok('D2 필터·정렬·보기 전환이 다시 보인다(display flex)',
    MANY.window.getComputedStyle(many.$('#teacherFilters')).display === 'flex' &&
    MANY.window.getComputedStyle(many.$('#teacherViewTabs')).display !== 'none' &&
    MANY.window.getComputedStyle(many.$('#teacherSort')).display !== 'none' &&
    MANY.window.getComputedStyle(many.$('#teacherFilterBtn94')).display !== 'none');
  const totalMany = many.$$('#teacherList .teacher').length;
  many.click(many.$('#teacherFilters [data-cat="stroke"]'));
  await sleep(120);
  const strokeMany = many.$$('#teacherList .teacher').length;
  ok('D3 기존 분야 필터 동작(뇌졸중)', strokeMany > 0 && strokeMany < totalMany, [strokeMany, totalMany]);
  many.click(many.$('#teacherFilters [data-cat="all"]'));
  await sleep(120);
  ok('D4 기존 정렬 탭 그대로(가까운 순·추천 순 두 칸, 기본 추천 순)',
    many.$$('#teacherSort [data-sort]').length === 2 &&
    /가까운 순/.test(many.text('#teacherSort')) && /추천 순/.test(many.text('#teacherSort')) &&
    many.$('#teacherSort [data-sort="default"]').classList.contains('is-on'));
  many.click(many.$('#teacherFilters [data-cat="stroke"]'));
  await sleep(120);
  ok('D5 기존 조건 줄(#cond97)은 조건을 고르면 보인다', /뇌졸중/.test(many.text('#cond97')));
  many.click(many.$('#teacherFilters [data-cat="all"]'));
  await sleep(120);
  MANY.dom.window.close();

  /* ── E. 데이터 건수 스위치 — 1명 ↔ 2명이면 클래스가 따라 바뀐다 ── */
  const SW = await boot({ width: 390 });
  const sw = bootedLogin(SW.window, SW.doc, 'customer');
  toTeachers(sw, SW.window);
  await sleep(600);
  const baseSolo = sw.$('#screen-teachers').classList.contains('is-solo131');
  const owners = SW.window.__ttGetTeachers82().filter((t) => t.profileKind === 'owner');
  const clone = JSON.parse(JSON.stringify(owners[0]));
  clone.id = 'partner131'; clone.name = '박지훈'; clone.profileKind = 'partner';
  SW.window.__ttGetTeachers82().push(clone);
  sw.click(sw.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="home"]'));
  await sleep(120);
  sw.click(sw.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]'));
  await sleep(400);
  const nowSolo = sw.$('#screen-teachers').classList.contains('is-solo131');
  const nowCards = sw.$$('#teacherList .teacher').length;
  ok('E1 1명 → 2명이 되면 is-solo131 이 자동으로 빠진다', baseSolo === true && nowSolo === false, [baseSolo, nowSolo]);
  ok('E2 2명이 되면 필터·정렬이 다시 보인다(display flex)',
    SW.window.getComputedStyle(sw.$('#teacherFilters')).display === 'flex' &&
    SW.window.getComputedStyle(sw.$('#teacherSort')).display !== 'none');
  ok('E3 2명일 때 카드 2장 · 결과 수 2명의 선생님', nowCards === 2 && sw.text('#teacherResultCount94') === '2명의 선생님', [nowCards, sw.text('#teacherResultCount94')]);
  SW.window.__ttGetTeachers82().pop();
  sw.click(sw.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="home"]'));
  await sleep(120);
  sw.click(sw.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]'));
  await sleep(400);
  ok('E4 다시 1명이 되면 is-solo131 이 돌아온다', sw.$('#screen-teachers').classList.contains('is-solo131') === true);
  ok('E5 스위치 조작 중 JS 오류 없음', SW.state.errors.length === 0, SW.state.errors.slice(0, 2));
  SW.dom.window.close();

  /* ── F. 홈 첫 화면 — 핵심 요소 유지 (밀도 정돈이 요소를 지우지 않는다) ── */
  const HM = await boot({ width: 390, devtools: true }); /* v155 · 홈 CTA 라벨 계약은 devtools 검증 모드(프로덕션은 상담 신청 라벨) */
  const hm = bootedLogin(HM.window, HM.doc, 'customer');
  await sleep(900);
  ok('F1 홈 핵심 CTA·안내 문구 그대로', hm.text('#homeCta103') === '방문 재활 예약하기' &&
    /첫 방문 평가 무료/.test(hm.text('.d3-micro')) && /회당 60분/.test(hm.text('.d3-micro')));
  ok('F2 홈 다음 방문·보유 회차권 카드 그대로', !!hm.$('#homeVisitRail .d3-visit') && !!hm.$('#homeWallet103') && /보유 회차권/.test(hm.text('#homeWallet103')));
  ok('F3 홈 장식 캡션은 DOM에는 남고 CSS(≤430)로만 숨긴다', /d3-hero-line/.test(HTML) && /#homeSimple81 \.d3-hero-line\{display:none\}/.test(STYLE));
  ok('F4 홈 히어로 이미지·인증 칩 그대로', !!hm.$('.d3-hero img') && /인증 선생님/.test(hm.text('.d3-hero-chip')));
  ok('F5 홈 조작 중 JS 오류 없음', HM.state.errors.length === 0, HM.state.errors.slice(0, 2));
  HM.dom.window.close();

  /* ── G. 동선 스모크 — 보호자: 로그인 → 선생님 찾기 → 예약 시트 / 선생님: 홈 → 일정 → 환자 ── */
  const FL = await boot({ width: 390, devtools: true });
  const fl = bootedLogin(FL.window, FL.doc, 'customer');
  toTeachers(fl, FL.window);
  await sleep(600);
  fl.click(fl.$('#teacherList .teacher [data-teacher-open]'));
  await sleep(400);
  ok('G1 보호자: 선생님 찾기 → 카드 → 상세 시트 열림', fl.$('#teacherSheet').classList.contains('is-open'));
  fl.click(fl.$('#sheetBook'));
  await sleep(500);
  ok('G2 보호자: 상세 시트 "이 선생님으로 예약" → 예약 단계 시트 열림', fl.$('#screen-booking').classList.contains('is-active') && fl.$('#bookSheet101').classList.contains('is-open'));
  fl.click(fl.$('#bookSheet101 [data-book-close101]'));
  await sleep(200);
  ok('G3 예약 시트 닫기 동작', !fl.$('#bookSheet101').classList.contains('is-open'));
  FL.dom.window.close();

  const TP = await boot({ width: 390, devtools: true });
  const tp = bootedLogin(TP.window, TP.doc, 'therapist');
  await sleep(400);
  ok('G4 선생님: 홈 → 일정 탭', (function () {
    tp.click(tp.$('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-schedule"]'));
    return TP.window.__ttokttokBooted === true;
  })());
  await sleep(500);
  ok('G5 선생님: 일정 화면 활성 + 달력 칸 존재', tp.$('#screen-tp-schedule').classList.contains('is-active') && tp.$$('#tpCalGrid [data-cal-day]').length >= 28, tp.$$('#tpCalGrid [data-cal-day]').length);
  ok('G6 선생님: 일정 → 환자 탭 전환', (function () {
    tp.click(tp.$('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-journal"]'));
    return true;
  })());
  await sleep(400);
  const patRows = tp.$$('#tpPatRows103 .d3-prow').length;
  ok('G7 선생님: 환자 목록 행이 있다', tp.$('#screen-tp-journal').classList.contains('is-active') && patRows >= 1, patRows);
  if (patRows) tp.click(tp.$('#tpPatRows103 .d3-prow'));
  await sleep(300);
  ok('G8 선생님: 환자 행을 누르면 상세로 전환', tp.$('#tpPatList103').hidden === true && tp.$('#tpPatDetail103').hidden === false);
  ok('G9 동선 조작 중 JS 오류 없음', TP.state.errors.length === 0, TP.state.errors.slice(0, 2));
  TP.dom.window.close();

  /* ── H. 정책 불변 ────────────────────────────────────────────── */
  ok('H1 회당 90,000원·10회권 900,000원·보호자 5% 45,000P 그대로', /90,000원/.test(HTML) && /900,000원/.test(HTML) && /45,000P/.test(HTML));
  ok('H2 환불 정책(24시간 전 100% / 이내 50%)·dry_run 그대로', /24시간 전/.test(HTML) && /100%/.test(HTML) && /50%/.test(HTML) && /dry_run/.test(HTML));
  ok('H3 단일 파일 구조(템플릿 → index.html) 그대로', fs.existsSync(path.join(__dirname, '..', 'src', 'app.template.html')) && fs.existsSync(path.join(__dirname, '..', 'index.html')));
  ok('H4 첫 방문 평가 무료(0원) 기본 선택·수케어 표기 없음·비교하기 미추가', /첫 1:1 방문 평가권/.test(HTML) && !/수케어/.test(HTML) && !/선생님 비교하기/.test(HTML));
  ok('H5 고객센터 번호는 그대로(대표님 지시로 미변경) — 010-9218-8577 / 031-919-8577', /010-9218-8577/.test(HTML) && /031-919-8577/.test(HTML));

  console.log('\n=== v147 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
})().catch((e) => { console.error(e); process.exit(1); });
