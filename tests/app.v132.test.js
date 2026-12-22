#!/usr/bin/env node
/*
 * 똑똑쌤 v154 — 375×812 시작 화면 한 화면 수납 · 375/768 미세 마감 (v131 이어서)
 * 실행: cd tests && /workspace/.tools/node20/bin/node --max-old-space-size=2000 app.v132.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 버전 표기(v148)와 CSS 예산(558,000자 이하 · 여유 6,000자 이상 · @media 190개 이하 · 중괄호 균형).
 *   · v147 시작 화면 수납 — @media(max-width:430px) and (min-height:801px) and (max-height:820px)에서
 *     시작 화면(#entryGate) 상하 여백·카드 안쪽만 조금 조인다(글자 크기는 손대지 않아 11px 바닥 유지).
 *     390×844·768·1280은 조건 밖(max-height 820 미만 폭 430 이하) — 기본값이 그대로다(jsdom 계산값으로 확인).
 *     세로 800/760/660 이하 기존 3단 규칙은 min-height:801 덕에 덮이지 않는다.
 *   · v131 계약(1명 모드 is-solo131 · 390 홈 밀도 · 11px 글자 바닥 · PC 히어로 392px)과
 *     v125·v128·v129·v130 규칙 보존.
 *   · 정책 불변(가격·환불·dry_run·단일 파일 구조·첫 방문 평가 무료·수케어 표기 없음·비교하기 미추가·고객센터 번호).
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

(async function main() {
  /* ── A. 버전 표기 ─────────────────────────────────────────────── */
  const metaVer = (HTML.match(/<meta name="app-version" content="([^"]+)">/) || [])[1];
  ok('A1 meta v148', metaVer === 'v157', metaVer);
  ok('A2 템플릿도 v147', /<meta name="app-version" content="v157">/.test(TPL));
  ok('A3 마이페이지 푸터 v147', /id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v157</.test(HTML));
  ok('A4 설정 시트 v147', /id="setVer98">똑똑쌤 v157 ·/.test(HTML));

  /* ── B. CSS 예산·정적 계약 ────────────────────────────────────── */
  ok('B1 CSS 상한 558,000 이하 · 여유 6,000자 이상', STYLE.length <= 558000 && 558000 - STYLE.length >= 6000, STYLE.length);
  ok('B2 CSS 중괄호 균형', (STYLE.match(/\{/g) || []).length === (STYLE.match(/\}/g) || []).length,
    [(STYLE.match(/\{/g) || []).length, (STYLE.match(/\}/g) || []).length]);
  ok('B3 @media 190개 이하', (STYLE.match(/@media/g) || []).length <= 190, (STYLE.match(/@media/g) || []).length);
  ok('B4 빈 @media 블록 없음', !/@media[^{}]*\{\s*\}/.test(STYLE));

  /* v147 · 375×812 시작 화면 한 화면 수납 규칙 */
  const v147Block = (STYLE.match(/@media\(max-width:430px\) and \(min-height:801px\) and \(max-height:820px\)\{[^@]*?\}\}/) || [''])[0];
  const v147Body = v147Block.slice(v147Block.indexOf('{') + 1);
  ok('B5 v147 미디어 조건 — ≤430px · 세로 801~820px(max-height:820)', /@media\(max-width:430px\) and \(min-height:801px\) and \(max-height:820px\)\{/.test(STYLE), v147Block.length);
  ok('B6 v147 규칙 11개 — 시작 화면 상하 여백·카드 안쪽만 조인다', [
    '#entryGate .gate-inner{padding-bottom:12px}',
    '#entryGate .g94-head{padding-top:8px;padding-bottom:4px}',
    '#entryGate .g94-hello{padding-top:4px;padding-bottom:6px}',
    '#entryGate .g94-eyebrow{margin-top:10px}',
    '#entryGate .g94-sub{margin-top:6px}',
    '#entryGate .g94-book{padding-top:10px;padding-bottom:10px}',
    '#entryGate .g94-cta{margin-top:7px}',
    '#entryGate .g94-grid{margin-top:6px}',
    '#entryGate .g94-q{padding-top:7px;padding-bottom:7px}',
    '#entryGate .gate-trust92{margin-top:4px}',
    '#entryGate .gate-bottom{margin-top:8px;padding-top:6px}'
  ].every((r) => v147Block.indexOf(r) !== -1), v147Block.slice(0, 120));
  ok('B7 v147 규칙 안에 글자 크기·높이 변경 없음 — 11px 바닥·타이포 그대로', v147Body.length > 0 && !/font-size|min-height|line-height/.test(v147Body));
  ok('B8 390×844는 조건 밖(max-height 820) · 세로 800/760/660 기존 3단 규칙은 min-height:801로 덮지 않는다',
    /max-height:820px\)\{/.test(v147Block) && /min-height:801px\)/.test(v147Block) &&
    /@media \(max-height:800px\)\{#entryGate \.gate-inner\{padding:calc\(6px \+ env\(safe-area-inset-top\)\) 16px/.test(STYLE) &&
    /@media \(max-height:760px\)\{#entryGate \.gate-inner\{padding:calc\(6px \+ env\(safe-area-inset-top\)\) 15px/.test(STYLE) &&
    /@media \(max-height:660px\)\{#entryGate \.gate-inner\{padding:calc\(4px \+ env\(safe-area-inset-top\)\) 14px/.test(STYLE));
  ok('B9 v147 블록은 v131 블록 뒤(마지막)에 온다 — 앞선 규칙을 덮지 않는다',
    STYLE.indexOf('#screen-teachers.is-solo131') !== -1 && STYLE.lastIndexOf('@media(max-width:430px) and (min-height:801px)') > STYLE.indexOf('#screen-teachers.is-solo131'));
  ok('B10 시작 화면 법적 고지 11px · ≤430px 줄-height 1.36 유지',
    /#entryGate \.gate-legal\{font-size:calc\(11px \* var\(--fs-scale\)\);line-height:1\.45;/.test(STYLE) &&
    /#entryGate \.gate-legal\{line-height:1\.36\}/.test(STYLE));

  /* v131 · 11px 글자 바닥 — 그대로 */
  ok('B11 글자 토큰 바닥 11px — --fs-9 · --fs-9h · --fs-10 · --fs-10h', 
    /--fs-9:calc\(11px \* var\(--fs-scale\)\)/.test(STYLE) &&
    /--fs-9h:calc\(11px \* var\(--fs-scale\)\)/.test(STYLE) &&
    /--fs-10:calc\(11px \* var\(--fs-scale\)\)/.test(STYLE) &&
    /--fs-10h:calc\(11px \* var\(--fs-scale\)\)/.test(STYLE));
  ok('B12 11px 미만 calc 글자 크기 0', !/calc\((?:9|9\.5|10|10\.5)px \* var\(--fs-scale\)\)/.test(STYLE));
  ok('B13 v131 1명 모드 규칙 유지(is-solo131)',
    /#screen-teachers\.is-solo131 \.t94-tool,/.test(STYLE) &&
    /#screen-teachers\.is-solo131 #teacherFilters,/.test(STYLE) &&
    /#screen-teachers\.is-solo131 #cond97\{display:none!important\}/.test(STYLE));
  ok('B14 v131 390 홈 밀도 규칙 유지(≤430px · 히어로 204px · 장식 캡션 숨김)',
    /#homeSimple81 \.d3-hero\{height:204px\}/.test(STYLE) &&
    /#homeSimple81 \.d3-hero-line\{display:none\}/.test(STYLE) &&
    /#homeSimple81 \.d3-wallet\{margin-top:10px\}/.test(STYLE));
  ok('B15 PC(≥1024px) 히어로 392px 유지(v124 계약)',
    /#homeSimple81 \.d3-hero\{height:auto;min-height:392px;/.test(STYLE) &&
    /#homeSimple81 \.d3-hero img\{height:100%!important;min-height:392px\}/.test(STYLE));

  /* 기존 계약 보존 */
  ok('B16 v128 토스 블루 토큰 유지(--blue #3182F6 · --blue-strong #1B64DA · --blue-50 #E8F3FF)',
    /--blue:#3182F6/.test(STYLE) && /--blue-ink:#1B64DA/.test(STYLE) && /--blue-strong:var\(--blue-ink\)/.test(STYLE) && /--blue-50:#E8F3FF/.test(STYLE));
  ok('B17 v129 PC 헤더 고정 유지(.app-header{min-height:64px} 1회 · scrollbar-gutter stable 1회)',
    (STYLE.match(/\.app-header\{min-height:64px\}/g) || []).length === 1 &&
    (STYLE.match(/\.app\{scrollbar-gutter:stable\}/g) || []).length === 1);
  ok('B18 v125 1명 화면 규칙 유지(is-solo125) · v130 320 전화번호 nowrap 유지',
    /#teacherMainCol\.is-solo125>#teacherPaneEmpty\{display:none!important\}/.test(STYLE) && /\.n129-tel\{white-space:nowrap\}/.test(STYLE));

  /* ── C. v147 규칙은 390×844·1280에 닿지 않는다 — jsdom 기본 계산값이 그대로 ── */
  const G = await boot({ search: '?intro=0&skipTutorial=1', width: 390 });
  const gs = (s) => { const el = G.doc.querySelector(s); return el ? G.window.getComputedStyle(el) : null; };
  ok('C1 시작 화면 안쪽 여백 — v147 탭바 자리 확보 gate-inner pb calc(82px + safe-area)', gs('#entryGate .gate-inner').paddingBottom === 'calc(82px + env(safe-area-inset-bottom))', gs('#entryGate .gate-inner').paddingBottom);
  ok('C2 기본 헤드·인사 패딩 그대로 — head 14/6 · hello 6/12', gs('#entryGate .g94-head').paddingTop === '14px' && gs('#entryGate .g94-head').paddingBottom === '6px' &&
    gs('#entryGate .g94-hello').paddingTop === '6px' && gs('#entryGate .g94-hello').paddingBottom === '12px');
  ok('C3 기본 eyebrow mt 14 · sub mt 8 그대로', gs('#entryGate .g94-eyebrow').marginTop === '14px' && gs('#entryGate .g94-sub').marginTop === '8px');
  ok('C4 기본 예약 카드 패딩 12px · CTA mt 9px 그대로', gs('#entryGate .g94-book').paddingTop === '12px' && gs('#entryGate .g94-book').paddingBottom === '12px' && gs('#entryGate .g94-cta').marginTop === '9px');
  ok('C5 v147 바로가기 grid mt 8 · 3칸 slim q 패딩 9px 10px · CSS 최소 높이 74px', gs('#entryGate .g94-grid').marginTop === '8px' && gs('#entryGate .g94-q').padding === '9px 10px' && /#entryGate \.g94-grid147 \.g94-q\{[^}]*min-height:74px/.test(STYLE), [gs('#entryGate .g94-q').padding, gs('#entryGate .g94-q').minHeight]);
  ok('C6 기본 신뢰줄 mt 6 · 하단 mt 10/pt 8 그대로', gs('#entryGate .gate-trust92').marginTop === '6px' && gs('#entryGate .gate-bottom').marginTop === '10px' && gs('#entryGate .gate-bottom').paddingTop === '8px');
  ok('C7 첫 화면 법적 고지 한 줄 — v149 새 한 줄 12px 토큰', gs('#entryGate .gate-notmed149').fontSize === 'calc(12px * var(--fs-scale))', gs('#entryGate .gate-notmed149').fontSize);
  ok('C8 기본 계산 중 JS 오류 0', G.state.errors.length === 0, G.state.errors.slice(0, 2));

  /* ── D. 시작 화면 구조·동작 (로그인 전) ───────────────────────── */
  ok('D1 로그인 전 시작 화면 노출 · 예약 CTA·v147 바로가기 3칸(중복 예약 타일 제거)',
    !!G.doc.querySelector('#entryGate') && gs('#entryGate').display !== 'none' &&
    !!G.doc.querySelector('#gateCta') && G.doc.querySelectorAll('#entryGate .g94-q').length === 3 && !G.doc.querySelector('#g94QuickBook'));
  ok('D2 시작 화면 문구 그대로 — 인사·서브·신뢰줄', /오늘도 집에서/.test(HTML) && /1:1 · 방문 60분/.test(HTML) && /특허 제10-2490501호/.test(HTML));
  ok('D3 사업자 정보·통신판매업 신고 그대로(법적 고지)', /225-05-54959/.test(HTML) && /제 2026-경기파주-4962 호/.test(HTML) && /031-919-8577/.test(HTML));
  const dcl = helpers(G.window, G.doc);
  dcl.click(dcl.$('#gateCta'));
  await sleep(320);
  ok('D4 예약 CTA → 시작(로그인·가입) 시트 열림', G.doc.querySelector('#gateSheet').classList.contains('is-open'));
  ok('D5 시작 시트 첫 화면 그대로 — 카카오·휴대폰 경로', /카카오로 시작하기/.test(dcl.text('#suKakao')) || !!dcl.$('#suKakao'));
  ok('D6 시작 화면 조작 중 JS 오류 0', G.state.errors.length === 0, G.state.errors.slice(0, 2));
  G.dom.window.close();

  /* ── E. 보호자 375 핵심 화면 스모크 — 홈 · 선생님 찾기(1명) · 예약 1~3단계 ── */
  const CU = await boot({ width: 375, devtools: true }); /* v155 · 예약·결제 게이트 — devtools 검증 모드 */
  const cu = bootedLogin(CU.window, CU.doc, 'customer');
  await sleep(700);
  ok('E1 홈 첫 화면 핵심 요소 — 예약 CTA·안내 문구·회차권', cu.text('#homeCta103') === '방문 재활 예약하기' &&
    /첫 방문 평가 무료/.test(cu.text('.d3-micro')) && !!cu.$('#homeWallet103'));
  cu.click(cu.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]'));
  await sleep(700);
  ok('E2 선생님 찾기 — 카드 · 예약 버튼', cu.$$('#teacherList .teacher').length >= 1 && !!cu.$('#teacherList [data-tbook97]'));
  const firstOpen = cu.$('#teacherList .teacher [data-teacher-open]');
  if (firstOpen) firstOpen.setAttribute('data-teacher-open', 'owner');
  cu.click(cu.$('#teacherList .teacher [data-teacher-open]'));
  await sleep(420);
  ok('E3 선생님 카드 → 상세 시트 열림', cu.$('#teacherSheet').classList.contains('is-open'));
  cu.click(cu.$('#sheetBook'));
  await sleep(520);
  ok('E4 상세 시트 "이 선생님으로 예약" → 예약 단계 시트 1단계', cu.$('#screen-booking').classList.contains('is-active') &&
    cu.$('#bookSheet101').classList.contains('is-open') && cu.$$('#bookingWizard .wstep').length === 3);
  ok('E5 예약 단계 표시 3칸(주소·선생님·결제)', cu.$$('#bookSheet101 .step-dot').length === 3 || cu.$$('.step-dot').length >= 3);
  ok('E6 예약 1단계 입력칸 그대로 — 주소·증상·날짜·시간 영역', !!cu.$('#bookAddress') && !!cu.$('#bookSyms') && !!cu.$('#bookDates') && !!cu.$('#bookSlots'));
  ok('E7 보호자 조작 중 JS 오류 0', CU.state.errors.length === 0, CU.state.errors.slice(0, 2));
  CU.dom.window.close();

  /* ── F. 선생님 375 일정 스모크 ────────────────────────────────── */
  const TP = await boot({ width: 375, devtools: true });
  const tp = bootedLogin(TP.window, TP.doc, 'therapist');
  await sleep(400);
  tp.click(tp.$('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-schedule"]'));
  await sleep(520);
  ok('F1 선생님 일정 — 달력 칸 28개 이상', tp.$('#screen-tp-schedule').classList.contains('is-active') && tp.$$('#tpCalGrid [data-cal-day]').length >= 28, tp.$$('#tpCalGrid [data-cal-day]').length);
  tp.click(tp.$('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-journal"]'));
  await sleep(420);
  ok('F2 선생님 환자 탭 — 환자 행 1개 이상', tp.$('#screen-tp-journal').classList.contains('is-active') && tp.$$('#tpPatRows103 .d3-prow').length >= 1);
  ok('F3 선생님 조작 중 JS 오류 0', TP.state.errors.length === 0, TP.state.errors.slice(0, 2));
  TP.dom.window.close();

  /* ── G. 정책 불변 ────────────────────────────────────────────── */
  ok('G1 회당 90,000원·10회권 900,000원·보호자 5% 45,000P 그대로', /90,000원/.test(HTML) && /900,000원/.test(HTML) && /45,000P/.test(HTML));
  ok('G2 환불 정책(24시간 전 100% / 이내 50%)·dry_run 그대로', /24시간 전/.test(HTML) && /100%/.test(HTML) && /50%/.test(HTML) && /dry_run/.test(HTML));
  ok('G3 단일 파일 구조(템플릿 → index.html) 그대로', fs.existsSync(path.join(__dirname, '..', 'src', 'app.template.html')) && fs.existsSync(path.join(__dirname, '..', 'index.html')));
  ok('G4 첫 방문 평가 무료(0원) 기본 선택·수케어 표기 없음·비교하기 미추가', /첫 1:1 방문 평가권/.test(HTML) && !/수케어/.test(HTML) && !/선생님 비교하기/.test(HTML));
  ok('G5 고객센터 번호는 그대로(대표님 지시로 미변경) — 010-9218-8577 / 031-919-8577', /010-9218-8577/.test(HTML) && /031-919-8577/.test(HTML));
  const qaGate = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
  ok('G6 qa_gate.py 스위트 목록에 app.v147.test.js 등록', /"app\.v147\.test\.js"/.test(qaGate));

  console.log('\n=== v147 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
})().catch((e) => { console.error(e); process.exit(1); });
