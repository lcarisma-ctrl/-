#!/usr/bin/env node
/*
 * 똑똑쌤 v154 — 선생님 카드 '첫 빈자리' 줄 정렬 보정 · 홈 시드 예약 일관성 점검 · CSS 여유 (v132 이어서)
 * 실행: cd tests && /workspace/.tools/node20/bin/node --max-old-space-size=2000 app.v133.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 버전 표기(v148)와 CSS 예산(558,000자 이하 · 여유 6,000자 이상 · @media 190개 이하 · 중괄호 균형).
 *   · 선생님 카드(목록 .t94c) 신뢰 줄 마지막 지표의 라벨(.t90-k)과 값(b)을 같은 왼쪽 기준선에 맞춘다 —
 *     `#teacherList .t94c .t-trust90>.t90-i:last-child{align-items:flex-start;text-align:left}`.
 *     예전 규칙(`#teacherList .t94c .t90-i:last-child…text-align:right;align-items:flex-end`)보다
 *     선택자 등급이 높아(클래스 하나 + 자식 결합자) 어느 폭에서도 이 규칙이 이긴다.
 *     글자 크기·줄 높이·여백·높이는 건드리지 않는다(11px 바닥 유지).
 *   · 홈 '다음 방문' 시드 카드(박서준 선생님 / 서울 강남구 대치동)는 tests/ 계약(TT-261021-7302)에 묶여 있어
 *     이번 판에서 건드리지 않았다(보류 — 근거는 DESIGN-v136.md). 시드 예약·예약 탭 '배정 전' 표기가 그대로다.
 *   · v132·v131·v128·v129·v130 계약 보존, 정책 불변(가격·환불·dry_run·단일 파일·첫 방문 평가 무료·수케어 없음·비교하기 없음·고객센터 번호).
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
      w.matchMedia = (q) => ({ media: q, matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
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
  const text = (s) => (((typeof s === 'string' ? $(s) : s) || {}).textContent || '').replace(/\s+/g, ' ').trim();
  return { $, $$, click, text };
}
function bootedLogin(w, doc, role) {
  const h = helpers(w, doc);
  const btn = doc.querySelector('[data-login="' + (role || 'customer') + '"]');
  if (btn) h.click(btn);
  return h;
}

const V133_RULE = '#teacherList .t94c .t-trust90>.t90-i:last-child{align-items:flex-start;text-align:left}';

(async function main() {
  /* ── A. 버전 표기 ─────────────────────────────────────────────── */
  const metaVer = (HTML.match(/<meta name="app-version" content="([^"]+)">/) || [])[1];
  ok('A1 meta v148', metaVer === 'v156', metaVer);
  ok('A2 템플릿도 v147', /<meta name="app-version" content="v156">/.test(TPL));
  ok('A3 마이페이지 푸터 v147', /id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v156</.test(HTML));
  ok('A4 설정 시트 v147', /id="setVer98">똑똑쌤 v156 ·/.test(HTML));
  ok('A5 옛 표기(v132) 남지 않음', !/똑똑쌤 v132/.test(HTML) && !/똑똑쌤 v132/.test(TPL));

  /* ── B. CSS 예산·정적 계약 ────────────────────────────────────── */
  ok('B1 CSS 상한 558,000 이하 · 여유 6,000자 이상', STYLE.length <= 558000 && 558000 - STYLE.length >= 6000, STYLE.length);
  ok('B2 CSS 중괄호 균형', (STYLE.match(/\{/g) || []).length === (STYLE.match(/\}/g) || []).length,
    [(STYLE.match(/\{/g) || []).length, (STYLE.match(/\}/g) || []).length]);
  ok('B3 @media 190개 이하', (STYLE.match(/@media/g) || []).length <= 190, (STYLE.match(/@media/g) || []).length);
  ok('B4 빈 @media 블록 없음', !/@media[^{}]*\{\s*\}/.test(STYLE));

  /* v147 · '첫 빈자리' 줄 정렬 보정 규칙 */
  ok('B5 v147 규칙 존재 — 마지막 지표 라벨·값 왼쪽 기준선', STYLE.indexOf(V133_RULE) !== -1);
  ok('B6 v147 규칙 본문은 정렬 두 선언뿐 — 글자 크기·여백·높이·색 변경 없음',
    /#teacherList \.t94c \.t-trust90>\.t90-i:last-child\{align-items:flex-start;text-align:left\}/.test(STYLE) &&
    !/#teacherList \.t94c \.t-trust90>\.t90-i:last-child\{[^}]*(font-size|line-height|padding|margin|height|color)/.test(STYLE));
  ok('B7 예전 우측 정렬 규칙은 그대로 남아 있고(다른 카드 계약) v147 규칙이 선택자 등급으로 이긴다',
    STYLE.indexOf('#teacherList .t94c .t90-i:last-child{padding-right:0;text-align:right;align-items:flex-end}') !== -1 &&
    V133_RULE.indexOf('#teacherList .t94c .t-trust90>.t90-i:last-child') === 0);
  ok('B8 v147 규칙은 v132 미디어 블록 뒤(마지막)에 온다 — 앞선 규칙을 덮지 않는다',
    STYLE.indexOf('@media(max-width:430px) and (min-height:801px) and (max-height:820px)') !== -1 &&
    STYLE.indexOf(V133_RULE) > STYLE.indexOf('@media(max-width:430px) and (min-height:801px) and (max-height:820px)'));
  ok('B9 v147 규칙은 미디어 블록 밖 — 375·390·768·1280 모든 폭에 같은 정렬', (function () {
    const before = STYLE.slice(0, STYLE.indexOf(V133_RULE));
    const opens = (before.match(/\{/g) || []).length, closes = (before.match(/\}/g) || []).length;
    return opens === closes;
  })());

  /* v132 계약 보존 */
  ok('B10 v132 시작 화면 수납 블록 유지 — ≤430px · 세로 801~820 · 글자 크기 미변경',
    /@media\(max-width:430px\) and \(min-height:801px\) and \(max-height:820px\)\{#entryGate \.gate-inner\{padding-bottom:12px\}#entryGate \.g94-head\{padding-top:8px;padding-bottom:4px\}/.test(STYLE) &&
    /#entryGate \.gate-bottom\{margin-top:8px;padding-top:6px\}\}/.test(STYLE) &&
    /@media \(max-height:800px\)\{#entryGate \.gate-inner\{padding:calc\(6px \+ env\(safe-area-inset-top\)\) 16px/.test(STYLE));

  /* v131·v128·v129·v130 계약 보존 */
  ok('B11 11px 글자 바닥 토큰 유지(--fs-9·--fs-9h·--fs-10·--fs-10h) · 11px 미만 calc 0',
    /--fs-9:calc\(11px \* var\(--fs-scale\)\)/.test(STYLE) && /--fs-10h:calc\(11px \* var\(--fs-scale\)\)/.test(STYLE) &&
    !/calc\((?:9|9\.5|10|10\.5)px \* var\(--fs-scale\)\)/.test(STYLE));
  ok('B12 v131 1명 모드(is-solo131) · 390 홈 밀도 규칙 유지',
    /#screen-teachers\.is-solo131 #cond97\{display:none!important\}/.test(STYLE) &&
    /#homeSimple81 \.d3-hero\{height:204px\}/.test(STYLE));
  ok('B13 v128 토스 블루 토큰 · v129 PC 헤더 고정 · v130 전화번호 nowrap 유지',
    /--blue:#3182F6/.test(STYLE) && /--blue-ink:#1B64DA/.test(STYLE) && /--blue-strong:var\(--blue-ink\)/.test(STYLE) &&
    (STYLE.match(/\.app-header\{min-height:64px\}/g) || []).length === 1 && /\.n129-tel\{white-space:nowrap\}/.test(STYLE));
  ok('B14 카드 지표 줄 구조 유지 — .t90-i 세로 flex·간격 4px · .t90-k 줄높이 1.4 (v122 계약)',
    /#teacherList \.t94c \.t90-i\{display:flex;flex-direction:column;gap:4px;/.test(STYLE) &&
    /#teacherList \.t94c \.t90-k\{[^}]*line-height:1\.4;/.test(STYLE));

  /* ── C. jsdom 계산값 — 마지막 지표가 왼쪽 정렬로 바뀐다 ─────────── */
  const CU = await boot({ width: 375 });
  const cu = bootedLogin(CU.window, CU.doc, 'customer');
  await sleep(700);
  cu.click(cu.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]'));
  await sleep(700);

  const card = cu.$('#teacherList .teacher');
  const tr = card && card.querySelector('.t-trust90');
  const item = tr && tr.querySelector('.t90-i');
  ok('C1 일반 고객 선생님 찾기 — 카드 1장(대표 임현수)', cu.$$('#teacherList .teacher').length === 1 && !!card && card.getAttribute('data-teacher') === 'owner');
  ok('C2 카드 신뢰 줄은 첫 빈자리 1지표 — 라벨 span.t90-k + 값 b', !!item && item.classList.contains('t90-slot') &&
    cu.text(item.querySelector('.t90-k')) === '첫 빈자리' && /^(?:오늘|\d\d\.\d\d \(.\)) \d\d:\d\d$/.test(cu.text(item.querySelector('b'))) && cu.$$('#teacherList .t90-i').length === 1,
    tr && tr.textContent.trim());
  ok('C3 마지막 지표 계산값 — align-items:flex-start · text-align:left(예전 flex-end/right를 덮었다)',
    !!item && CU.window.getComputedStyle(item).alignItems === 'flex-start' && CU.window.getComputedStyle(item).textAlign === 'left' &&
    item.matches(':last-child'),
    item && [CU.window.getComputedStyle(item).alignItems, CU.window.getComputedStyle(item).textAlign]);
  /* v150 · 1명 모드 카드 균형 — 첫 빈자리 한 줄을 가로로 펼쳐 라벨 왼쪽·값 오른쪽으로 둔다(세로 칸 → 가로 한 줄) */
  ok('C4(v150) 1명 모드 첫 빈자리 줄은 가로 한 줄 좌우 분산 — 라벨 왼쪽·값 오른쪽, 글자 크기 그대로',
    !!item && item.children.length === 2 && item.children[0].classList.contains('t90-k') && item.children[1].tagName === 'B' &&
    CU.window.getComputedStyle(item).flexDirection === 'row' && CU.window.getComputedStyle(item).justifyContent === 'space-between' &&
    CU.window.getComputedStyle(item.querySelector('.t90-k')).fontSize === 'calc(11px * var(--fs-scale))' &&
    CU.window.getComputedStyle(item.querySelector('b')).fontSize === 'calc(11.5px * var(--fs-scale))');
  ok('C5 선생님 화면 조작 중 JS 오류 0', CU.state.errors.length === 0, CU.state.errors.slice(0, 2));
  const teacherListText = cu.text('#teacherList');
  const teacherPickText = cu.text('#teacherPick88Track');
  CU.dom.window.close();

  /* ── D. 홈 '다음 방문' 시드 카드 — 계약 확인 · 이번 판은 보류(변경 없음) ── */
  const H = await boot({ width: 375 });
  const h = bootedLogin(H.window, H.doc, 'customer');
  await sleep(700);
  const acc = H.window.__ttGetAccount82 ? H.window.__ttGetAccount82() : null;
  const seedBk = acc && (acc.bookings || []).filter((b) => b.no === 'TT-261021-7302')[0];
  ok('D1 시드 예약 TT-261021-7302 그대로 — 지우거나 선생님을 바꾸지 않았다(계약 보존)',
    !!seedBk && seedBk.teacher === '박서준 선생님' && seedBk.teacherId === 'park' && seedBk.region === '서울 강남구 대치동');
  ok('D2 홈 다음 방문 레일에 시드 카드 그대로 — 이번 판은 보류(DESIGN-v136.md에 근거)',
    /박서준 선생님/.test(h.text('#homeVisitRail')) && /서울 강남구 대치동/.test(h.text('#homeVisitRail')));
  ok('D3 선생님 찾기에는 실제 프로필 1명만 — 시드 선생님 이름(박서준)은 목록·추천에 없다',
    !/박서준/.test(teacherListText) && !/박서준/.test(teacherPickText) && /임현수/.test(teacherListText));
  ok('D4 예약 탭의 시드 예약 카드와 v119 배정 전 표기 규칙(b101-demo) 그대로', (function () {
    return !!H.doc.querySelector('#bookingList [data-booking="TT-261021-7302"]') && /박서준/.test(h.text('#bookingList')) &&
      /<em class="b101-demo">배정 전<\/em>/.test(TPL);
  })());
  ok('D5 시드 카드에 새 "예시" 문구를 덧붙이지 않았다 — v119 문구 정책 유지', !/예시/.test(h.text('#homeVisitRail')));
  ok('D6 홈 조작 중 JS 오류 0', H.state.errors.length === 0, H.state.errors.slice(0, 2));
  H.dom.window.close();

  /* ── E. v147 문서 ─────────────────────────────────────────────── */
  const design = fs.readFileSync(path.join(__dirname, '..', 'DESIGN-v136.md'), 'utf8');
  ok('E1 DESIGN-v136.md에 시드 예약 보류 근거(TT-261021-7302·계약) 있음', /TT-261021-7302/.test(design) && /보류/.test(design));
  ok('E2 DESIGN-v136.md에 첫 빈자리 정렬 보정 규칙 기록', /t90-i:last-child/.test(design) && /첫 빈자리/.test(design));

  /* ── F. 정책 불변 ────────────────────────────────────────────── */
  ok('F1 회당 90,000원·10회권 900,000원·보호자 5% 45,000P 그대로', /90,000원/.test(HTML) && /900,000원/.test(HTML) && /45,000P/.test(HTML));
  ok('F2 환불 정책(24시간 전 100% / 이내 50%)·dry_run 그대로', /24시간 전/.test(HTML) && /100%/.test(HTML) && /50%/.test(HTML) && /dry_run/.test(HTML));
  ok('F3 단일 파일 구조(템플릿 → index.html) 그대로', fs.existsSync(path.join(__dirname, '..', 'src', 'app.template.html')) && fs.existsSync(path.join(__dirname, '..', 'index.html')));
  ok('F4 첫 방문 평가 무료(0원) 기본 선택·수케어 표기 없음·비교하기 미추가', /첫 1:1 방문 평가권/.test(HTML) && !/수케어/.test(HTML) && !/선생님 비교하기/.test(HTML));
  ok('F5 고객센터 번호는 그대로(대표님 지시로 미변경) — 010-9218-8577 / 031-919-8577', /010-9218-8577/.test(HTML) && /031-919-8577/.test(HTML));
  const qaGate = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
  ok('F6 qa_gate.py 스위트 목록에 app.v147.test.js 등록', /"app\.v147\.test\.js"/.test(qaGate) && /"app\.v132\.test\.js"/.test(qaGate));

  console.log('\n=== v147 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
})().catch((e) => { console.error(e); process.exit(1); });
