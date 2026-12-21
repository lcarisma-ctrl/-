#!/usr/bin/env node
/*
 * 똑똑쌤 v146 — 날짜 칩 여백 · 첫 화면 P2 마감 (jsdom + 실측 v146_measure.json)
 * 실행: cd tests && /workspace/.tools/node-v22.14.0-linux-x64/bin/node app.v146.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 날짜 칩 — 원형 알약(999px) 대신 둥근 카드(12px) · 폭 57px · 날짜 15px · 좌우 여백 ≥ 7.5px(실측 7.9)
 *       360·375·390 모두 5개 완전 노출 · 칩 안 글자 넘침 0 · 페이지 가로 넘침 0 (7일 스트립 스크롤은 유지)
 *   · 첫 화면 조용한 링크 4개 — CSS 자체가 최소 높이 44px · 360/375/390 한 줄 · 단어 중간 끊김 0
 *   · 첫 화면 사업자 푸터 — 사업자번호·전화·신고번호·신고기관이 하이픈에서 끊기지 않는다(.nb 5개) · 4줄 · 화면 안에 들어온다
 *   · 예약 3단계 "방문 상품" 라벨 한 줄 · "(VAT 포함)" 중간 줄바꿈 금지 · '열 수 었어요' 오타 0
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = path.join(__dirname, '..');
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(ROOT, 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const QAGATE = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
const MEASURE_PATH = path.join(ROOT, 'downloads', 'v146-shot', 'v146_measure.json');
const SHOT_DIR = path.join(ROOT, 'downloads', 'v146-shot');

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
      window.__TT_DEVTOOLS__ = true;
      window.fetch = function () { return Promise.resolve({ ok: false, status: 404, text: () => Promise.resolve('{}') }); };
      window.matchMedia = window.matchMedia || (() => ({ matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} }));
      window.scrollTo = function () {};
      const FIXED = new Date('2026-12-01T01:00:00.000Z').getTime();
      const RealDate = window.Date;
      function FixedDate(...args) { return args.length ? new RealDate(...args) : new RealDate(FIXED); }
      FixedDate.prototype = RealDate.prototype;
      FixedDate.now = () => FIXED;
      FixedDate.parse = RealDate.parse;
      FixedDate.UTC = RealDate.UTC;
      window.Date = FixedDate;
      if (o.seed) Object.keys(o.seed).forEach((k) => window.localStorage.setItem(k, o.seed[k]));
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, st };
}
async function boot(o) {
  const ctx = makeDom(o);
  const until = Date.now() + 40000;
  while (!ctx.window.__ttokttokBooted && Date.now() < until) await sleep(30);
  await sleep(320);
  return ctx;
}
function helpers(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (el) el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const fire = (el, type) => { if (el) el.dispatchEvent(new w.Event(type, { bubbles: true })); };
  const type = (el, v) => { if (!el) return; el.value = v; fire(el, 'input'); };
  const text = (s) => { const e = (typeof s === 'string' ? $(s) : s); return e ? e.textContent.replace(/\s+/g, ' ').trim() : ''; };
  return { $, $$, click, fire, type, text };
}

(async function main() {
  const MEASURE = fs.existsSync(MEASURE_PATH) ? JSON.parse(fs.readFileSync(MEASURE_PATH, 'utf8')) : null;

  /* ══ A. 버전·예산·불변 ══════════════════════════════════════════ */
  ok('A1 meta v146', /<meta name="app-version" content="v146">/.test(HTML) && /<meta name="app-version" content="v146">/.test(TPL));
  ok('A2 마이페이지 푸터·설정 시트 v146', /id="mpVer121">검증된 재활 선생님이 집으로 · 똑똑쌤 v146</.test(HTML) && /id="setVer98">똑똑쌤 v146 ·/.test(HTML));
  ok('A3 옛 표기(똑똑쌤 v145) 없음', !/똑똑쌤 v145/.test(HTML) && !/content="v145"/.test(TPL));
  ok('A4 CSS 541,750자(v145 541,307 + v146 규칙 443) · 여유 16,250 · 중괄호 5,755 · @media 179 · 글자 선언 1,564(15px 상향 미적용)',
    STYLE.length === 541750 && 558000 - STYLE.length === 16250 && STYLE.length <= 558000 &&
    (STYLE.match(/\{/g) || []).length === 5755 && (STYLE.match(/\}/g) || []).length === 5755 &&
    (STYLE.match(/@media/g) || []).length === 179 && (STYLE.match(/font-size:/g) || []).length === 1564, STYLE.length);
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('A5 index.html 2,760KiB(2,826,240) 이하 · 2,809,857 bytes(여유 16,383)', bytes <= 2760 * 1024 && bytes === 2809857, bytes);
  ok('A6 고객센터 번호 그대로(010 2회 / 031 27회·26줄) · 시크릿 키 0건 · live_gck 1곳',
    (HTML.match(/010-9218-8577/g) || []).length === 2 && (HTML.match(/031-919-8577/g) || []).length === 27 &&
    HTML.split('\n').filter((l) => l.includes('031-919-8577')).length === 26 &&
    !/live_sk_|live_gsk_|service_role|sb_secret_|SOLAPI/.test(HTML) && (HTML.match(/live_gck_/g) || []).length === 1);
  ok('A7 v146 규칙 주석 + v145·v144 규칙 유지',
    /\/\* v146 · 날짜 칩/.test(STYLE) && /\/\* v146 · 첫 화면 조용한 링크/.test(STYLE) && /\/\* v146 · 예약 3단계/.test(STYLE) &&
    /\/\* v145 · P1-1 주소 요약/.test(STYLE) && /\/\* v144 · P0-2 결제 버튼 단일화/.test(STYLE));
  ok('A8 v146 규칙은 390×844·1280 기본값을 건드리지 않는다 — 기본 바로가기 패딩·법적 고지 토큰 그대로',
    /#entryGate \.gate-legal\{font-size:calc\(11px \* var\(--fs-scale\)\);line-height:1\.45;/.test(STYLE) &&
    /#entryGate \.g94-q\{[^}]*padding:8px 11px/.test(STYLE));

  /* ══ B. 날짜 칩 — 둥근 카드 · 폭 57 · 15px · 여백 ═══════════════ */
  ok('B1 CSS — 둥근 카드(--d3-chip 12px) · 폭 57px · 좌우 패딩 4px · 날짜 15px(-.03em) · tabular-nums 유지',
    /#bookDates\.d3-dates \.date-chip\{width:57px;border-radius:var\(--d3-chip\)!important;padding:5px 4px!important\}/.test(STYLE) &&
    /#bookDates\.d3-dates \.date-chip b\{font-size:var\(--fs-15\);letter-spacing:-\.03em\}/.test(STYLE) &&
    /#bookDates\.d3-dates \.date-chip b\{font-size:var\(--fs-16\);font-weight:800;letter-spacing:-\.02em;font-variant-numeric:tabular-nums\}/.test(STYLE) &&
    /--d3-chip:var\(--r-sm\)/.test(STYLE) && /--r-sm:12px/.test(STYLE));
  ok('B2 CSS — 높이 72px·가로 스크롤 스트립(gap 8px)은 그대로 · body .date-chip 의 옛 규칙(66px·알약)은 남되 더 높은 특정도가 이긴다',
    /#bookDates\.d3-dates \.date-chip\{ flex:none;width:56px;height:72px;min-height:72px;padding:0;border:0;border-radius:var\(--d3-chip\);/.test(STYLE) &&
    /\.d3-dates\{display:flex;gap:8px;overflow-x:auto;/.test(STYLE) &&
    /body \.date-chip\{width:66px;padding:5px 2px!important;border-radius:var\(--r-pill\)!important\}/.test(STYLE));
  ok('B3 실측 — 360·375·390 날짜 칩: 폭 57 · 높이 72 · 모서리 12px · 날짜 15px · tabular-nums · 글자↔테두리 좌우 7.9px(≥7.5) · 글자 넘침 0',
    !!MEASURE && ['360', '375', '390'].every((t) => {
      const D = MEASURE.checks.dates[t];
      return !!D && D.chips.length === 7 && D.chips.every((c) =>
        c.rect.w === 57 && c.rect.h === 72 && c.radius === '12px' && c.fsB === '15px' && c.fontVar === 'tabular-nums' &&
        c.gapL >= 7.5 && c.gapR >= 7.5 && c.gapLspan >= 10 && c.gapRspan >= 10 &&
        c.padL === '4px' && c.padR === '4px' && c.scrollOverX === 0 && c.scrollOverY === 0);
    }), MEASURE && MEASURE.checks.dates);
  ok('B4 실측 — 360·375·390 모두 날짜 칩 5개 완전 노출 · 페이지 가로 넘침 0 · 스트립 간격 8px(7일 스트립은 의도된 가로 스크롤 447px)',
    !!MEASURE && ['360', '375', '390'].every((t) => {
      const D = MEASURE.checks.dates[t];
      return D.fullyVisible >= 5 && D.pageOver === 0 && D.wrap.gap === '8px' && D.wrap.scrollW === 447 &&
        D.wrap.clientW === D.wrap.rect.w && D.wrap.rect.w >= 320;
    }), MEASURE && MEASURE.checks.dates);

  /* ── jsdom — 날짜 칩 7개·선택·3단계 라벨 ───────────────────────── */
  const G = await boot();
  const g = helpers(G.window, G.doc);
  ok('B5 부팅 오류 0 · 첫 화면 열림', G.st.errors.length === 0 && g.$('#entryGate').classList.contains('is-open'), G.st.errors.slice(0, 2));
  g.click(g.$("#entryGate [data-login='demo']"));
  await sleep(450);
  g.click(g.$('#guestHome [data-book="p1"]'));
  await sleep(600);
  ok('B6 예약 1단계 날짜 칩 7개 · 날짜 라벨 형식 · 선택 1개', !!g.$('#bookSheet101') && g.$('#bookSheet101').classList.contains('is-open') &&
    g.$$('#bookDates .date-chip').length === 7 &&
    g.$$('#bookDates .date-chip b').every((b) => /^\d{1,2}\.\d{2}$/.test(b.textContent.trim())) &&
    g.$$('#bookDates .date-chip.is-on').length === 0, g.$$('#bookDates .date-chip').length);
  g.click(g.$('#bookDates .date-chip'));
  await sleep(80);
  ok('B7 날짜 선택 시 is-on 1개', g.$$('#bookDates .date-chip.is-on').length === 1);

  /* ══ C. 첫 화면 조용한 링크 44px · 푸터 줄바꿈 ══════════════════ */
  ok('C1 CSS — 조용한 링크 버튼 최소 높이 44px(JS 보정과 별개로 CSS 자체가 보장)',
    /#entryGate \.g68-quiet button\{min-height:44px\}/.test(STYLE) &&
    /#entryGate \.g68-quiet button\{font-size:calc\(12\.5px \* var\(--fs-scale\)\);font-weight:700;color:var\(--v7x-ink-2\);padding:0 8px;min-height:40px\}/.test(STYLE) &&
    /#entryGate \.g68-quiet\{flex-wrap:wrap;row-gap:0\}/.test(STYLE));
  ok('C2 실측 — 360·375·390 조용한 링크 4개(로그인·둘러보기·선생님 로그인·선생님 지원) 한 줄 · 높이 44px · 폭 ≥44px · nowrap · 넘침 0',
    !!MEASURE && ['360', '375', '390'].every((t) => {
      const Gt = MEASURE.checks.gate[t];
      return !!Gt && Gt.btns.length === 4 && Gt.btns.map((b) => b.txt).join('|') === '로그인|둘러보기|선생님 로그인|선생님 지원' &&
        Gt.navRows === 1 && Gt.nav.scrollW <= Gt.nav.clientW &&
        Gt.btns.every((b) => b.rect.h >= 44 && b.rect.w >= 44 && b.minH === '44px' && b.ws === 'nowrap' && b.scrollOver === 0);
    }), MEASURE && MEASURE.checks.gate);
  ok('C3 실측 — 점 구분자는 390에서만 보이고(3개) 360·375에서는 숨김(v66 계약 유지)',
    !!MEASURE && MEASURE.checks.gate['360'].dots.every((d) => d.disp === 'none') &&
    MEASURE.checks.gate['375'].dots.every((d) => d.disp === 'none') &&
    MEASURE.checks.gate['390'].dots.every((d) => d.disp === 'block'));
  ok('C4 실측 — 사업자 푸터 4줄 · 사업자번호·전화·신고번호·신고기관 통째로 한 줄 · 하이픈 중간 끊김 0 · .nb 5개',
    !!MEASURE && ['360', '375', '390'].every((t) => {
      const Gt = MEASURE.checks.gate[t];
      return Gt.bizLines.length === 4 && Gt.bizBrokenHyphen === false && Gt.bizTextHasSpans === 5 &&
        Gt.bizIntact.bizNo && Gt.bizIntact.phone && Gt.bizIntact.mailOrder && Gt.bizIntact.agency;
    }), MEASURE && MEASURE.checks.gate && MEASURE.checks.gate['360'].bizLines);
  ok('C5 실측 — 첫 화면이 360·375·390 화면 안에 들어온다(법적 고지 하단 ≤ vh · 세로 넘침 0 · 가로 넘침 0 · 신뢰줄 2줄 이내)',
    !!MEASURE && ['360', '375', '390'].every((t) => {
      const Gt = MEASURE.checks.gate[t];
      return Gt.legal.rect.b <= Gt.vh && Gt.gateInnerScroll <= Gt.vh && Gt.docOver === 0 && Gt.gateOver === 0 && Gt.trust.lines <= 2;
    }), MEASURE && MEASURE.checks.gate && ['360', '390'].map((t) => ({ b: MEASURE.checks.gate[t].legal.rect.b, vh: MEASURE.checks.gate[t].vh })));
  ok('C6 JS — bizInfoHtml146 이 .nb(줄바꿈 금지)로 감싸고 applyBizInfo 는 #gateBizInfo 만 innerHTML 로 넣는다',
    /function bizInfoHtml146\(\)/.test(HTML) && /\[TT_BIZ\.bizNo, TT_BIZ\.address, TT_BIZ\.phone\]\.forEach/.test(HTML) &&
    /else if \(sel === '#gateBizInfo'\) el\.innerHTML = bizInfoHtml146\(\);/.test(HTML) && /\.nb\{white-space:nowrap\}/.test(STYLE));
  const bizEl = g.$('#gateBizInfo');
  const bizTxt = bizEl ? bizEl.textContent : '';
  const bizNbs = bizEl ? Array.from(bizEl.querySelectorAll('.nb')).map((x) => x.textContent) : [];
  ok('C7 jsdom — 첫 화면 #gateBizInfo 에 .nb 5개(사업자번호·주소·전화·신고번호·신고기관) · 문구는 원문 그대로(바뀐 글자 0)',
    bizEl && bizNbs.length === 5 && bizNbs.indexOf('225-05-54959') >= 0 && bizNbs.indexOf('031-919-8577') >= 0 &&
    bizNbs.some((x) => /경기도 파주시 와석순환로515번길 10, 111동 4603호/.test(x)) &&
    bizNbs.some((x) => x === '제 2026-경기파주-4962 호') && bizNbs.some((x) => x === '(신고기관: 경기도 파주시)') &&
    /^상호 똑똑쌤 · 대표 임현수 · 사업자등록번호 225-05-54959 · 사업장 경기도 파주시 와석순환로515번길 10, 111동 4603호 · 문의 031-919-8577 · lcarisma@naver.com · 통신판매업 신고 제 2026-경기파주-4962 호 \(신고기관: 경기도 파주시\)$/.test(bizTxt) &&
    G.window.__ttokttokBiz82 && G.window.__ttokttokBiz82.text === bizTxt, [bizNbs, bizTxt.slice(0, 60)]);
  const qbtns = g.$$('#entryGate .g68-quiet button');
  ok('C8 jsdom — 조용한 링크 4개 라벨 그대로(로그인·둘러보기·선생님 로그인·선생님 지원) · 신뢰줄 원문 그대로',
    qbtns.length === 4 && qbtns.map((b) => b.textContent.trim()).join('|') === '로그인|둘러보기|선생님 로그인|선생님 지원' &&
    g.text('#gateTrust92') === '특허 제10-2490501호 보유 · 지식경제부(현 산업통상자원부) 국가 R&D 사업 연구원 출신이 직접 개발', qbtns.map((b) => b.textContent.trim()));

  /* ══ D. 예약 3단계 '방문 상품' 라벨 · 오타 교정 ═══════════════════ */
  ok('D1 CSS — #b101PassT 한 줄 고정(nowrap·flex 0 0 auto)',
    /#b101PassT\{white-space:nowrap;flex:0 0 auto\}/.test(STYLE));
  ok('D2 JS — "(VAT 포함)" 은 .nb 로 감싸 중간 줄바꿈 금지(비회원·회원 문구 모두)',
    /s3\.innerHTML = guest \? '1:1 방문 운동 60분 지도 · 90,000원 <span class="nb">\(VAT 포함\)<\/span>' : '첫 평가 무료 · 회당 90,000원 <span class="nb">\(VAT 포함\)<\/span>';/.test(HTML));
  ok('D3 오타 교정 — "대화를 열 수 었어요" 0건 · "대화를 열 수 있어요" 있음',
    !/열 수 었어요/.test(HTML) && /담당 선생님이 배정되면 대화를 열 수 있어요\./.test(HTML));
  /* 3단계까지 진행해 라벨·부제 확인 */
  g.type(g.$('#bookAddress'), '경기도 파주시 와석순환로515번길 10, 111동 4603호');
  await sleep(90);
  g.click(g.$('#bookSyms .pick'));
  g.click(g.$('#bookDates .date-chip'));
  await sleep(80);
  const slotBtn = g.$$('#bookSlots button:not([disabled])')[0];
  if (slotBtn) g.click(slotBtn);
  await sleep(80);
  g.click(g.$('#bookNextFoot103'));
  await sleep(220);
  g.click(g.$('#bookNextFoot103'));
  await sleep(400);
  ok('D4 jsdom — 비회원 3단계 "방문 상품" · 부제에 "(VAT 포함)" .nb 스팬 · 문구는 그대로',
    g.$('#wstep-3').classList.contains('is-active') && g.text('#b101PassT') === '방문 상품' &&
    !!g.$('#b101PassSub .nb') && g.text('#b101PassSub') === '1:1 방문 운동 60분 지도 · 90,000원 (VAT 포함)',
    [g.text('#b101PassT'), g.text('#b101PassSub'), g.$('#b101PassSub') ? g.$('#b101PassSub').innerHTML : '']);
  ok('D5 실측 — 360·390 3단계 "방문 상품" 라벨 1줄 · nowrap', !!MEASURE &&
    ['360', '390'].every((t) => MEASURE.checks.step3[t].label === '방문 상품' && MEASURE.checks.step3[t].lines === 1 && MEASURE.checks.step3[t].ws === 'nowrap'),
    MEASURE && MEASURE.checks.step3);
  G.dom.window.close();

  /* ══ E. 실측 v146_measure.json (360·390·375) ════════════════════ */
  ok('E1 v146_measure.json — ok true · 오류 0 · 버전 v146 · 예산 일치(2,809,857 / 541,750 / 여유 16,250)',
    !!MEASURE && MEASURE.ok === true && Array.isArray(MEASURE.errors) && MEASURE.errors.length === 0 &&
    MEASURE.checks.budget.version === 'v146' && MEASURE.checks.budget.index_bytes === 2809857 &&
    MEASURE.checks.budget.css_chars === 541750 && MEASURE.checks.budget.css_headroom === 16250 &&
    MEASURE.checks.budget.live_secret === false && MEASURE.checks.budget.phone_010 === 2 && MEASURE.checks.budget.phone_031 === 27 &&
    MEASURE.checks.budget.braces[0] === 5755 && MEASURE.checks.budget.braces[1] === 5755 && MEASURE.checks.budget.media === 179 &&
    MEASURE.checks.budget.font_size === 1564, MEASURE && MEASURE.checks.budget);
  ok('E2 360·390 8개 상태(첫 화면·홈·찾기·예약 1단계 날짜/시간·2단계·3단계·고객센터) — 가로 넘침 0 · 잘린 라벨 0 · 44px 미만 조작 요소 0',
    !!MEASURE && ['360', '390'].every((t) => Object.keys(MEASURE.checks.layout[t]).length === 8 &&
      Object.values(MEASURE.checks.layout[t]).every((L) => L.over === 0 && L.clipped.length === 0 && L.touchViolCount === 0)),
    MEASURE && MEASURE.checks.layout);
  ok('E3 v146_measure.json 판정 전부 true(레이아웃·게이트·날짜·3단계·예산) · 오류 0',
    !!MEASURE && Object.values(MEASURE.verdict).every((v) => v === true || v === 0));

  /* ══ F. 문서·캡처·등록 ══════════════════════════════════════════ */
  ok('F1 qa_gate 에 app.v146.test.js 등록 · app.v145.test.js 유지', /"app\.v146\.test\.js"/.test(QAGATE) && /"app\.v145\.test\.js"/.test(QAGATE));
  const shots = fs.existsSync(SHOT_DIR) ? fs.readdirSync(SHOT_DIR).filter((f) => /\.png$/.test(f)) : [];
  ok('F2 downloads/v146-shot — 360·390 핵심 컷 + 375 컷(20컷 이상) · 날짜 칩·첫 화면 컷 포함',
    shots.length >= 20 &&
    ['v146_360_01_gate.png', 'v146_360_04_step1_dates.png', 'v146_360_05_step1_dates_on.png', 'v146_360_08_step3.png',
      'v146_390_01_gate.png', 'v146_390_04_step1_dates.png', 'v146_390_05_step1_dates_on.png', 'v146_390_08_step3.png',
      'v146_375_01_gate.png', 'v146_375_04_step1_dates.png'].every((f) => fs.existsSync(path.join(SHOT_DIR, f)) && fs.statSync(path.join(SHOT_DIR, f)).size > 1000),
    shots.length);
  const DESIGN = fs.existsSync(path.join(ROOT, 'DESIGN-v146.md')) ? fs.readFileSync(path.join(ROOT, 'DESIGN-v146.md'), 'utf8') : '';
  ok('F3 DESIGN-v146.md — 원인·수정·실측(360·390) · 예산 541,750 / 2,809,857 · 캡처·측정 파일 기록',
    DESIGN.length > 800 && /날짜 칩/.test(DESIGN) && /44px/.test(DESIGN) && /541,750|541750/.test(DESIGN) &&
    /2,809,857|2809857/.test(DESIGN) && /16,250|16250/.test(DESIGN) && /v146_measure\.json/.test(DESIGN) &&
    /downloads\/v146-shot/.test(DESIGN) && /360/.test(DESIGN) && /390/.test(DESIGN), DESIGN.length);

  console.log('\n=== v146 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((x) => console.log(' - ' + x));
    process.exit(1);
  }
})().catch((e) => { console.error(e); process.exit(1); });
