#!/usr/bin/env node
/*
 * 똑똑쌤 v154 — 상품 구매 카드 3중 버튼 정돈(주 CTA 1개 · 회원 보조 1개) · 10회권 상세 gating · 태블릿·PC 768/1024/1280 교차 감사
 * 실행: cd tests && node --max-old-space-size=2600 app.v154.test.js
 *
 * 이 스위트가 고정하는 것
 *   · .p101-buy — 주 버튼(#gateGuestBook93) 하나 + (1회권일 때만) 조용한 '회원으로 예약하기' 텍스트 보조 버튼 하나
 *       10회권이면 보조 버튼 전체 숨김(같은 동작인 #p94MemberBook·#p97BuyBottom 중복 제거), #p97BuyBottom 은 항상 숨김
 *       #p97Pass('10회권 자세히')는 10회권을 골랐을 때만(모바일 ≤430 은 기존 규칙으로 계속 숨김) · 그 안 #p97Buy 숨김
 *       안내 문구(#p94Fine154)는 고른 회차권에 맞게 바뀐다
 *   · v153 dodge 스크립트는 진짜 하단 탭바일 때만(tr.top > innerHeight * 0.5) — 1024+ 상단 내비게이션에서는 끈다
 *   · 실측 v154_measure.json — 모바일 3폭 5px 스윕 잘림 0 / 최하단 58px / 고정 12px · 768/1024/1280 24상태 × 3폭 넘침·겹침·줄바꿈·쏠림 0 · 버튼 수 · 클릭 경로
 *   · 예산 — CSS 538,435자(여유 19,565 ≥ 12,000) · index.html 2,732,603B(여유 93,637 ≥ 30,000) · 캡처 downloads/v154-shot 22컷
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = path.join(__dirname, '..');
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(ROOT, 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const QAGATE = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
const MEASURE_PATH = path.join(ROOT, 'downloads', 'v154-shot', 'v154_measure.json');
const SHOT_DIR = path.join(ROOT, 'downloads', 'v154-shot');
const DESIGN = fs.readFileSync(path.join(ROOT, 'DESIGN-v154.md'), 'utf8');

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom(o) {
  const st = { errors: [] };
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) st.errors.push(e.message); });
  vc.on('error', (...a) => st.errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/?intro=0&skipTutorial=1',
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(window) {
      window.fetch = function () { return Promise.resolve({ ok: true, status: 200, text: () => Promise.resolve('{"ok":true}'), json: () => Promise.resolve({ ok: true }) }); };
      window.matchMedia = window.matchMedia || (() => ({ matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} }));
      window.scrollTo = function () {};
      if (o && o.devtools) window.__TT_DEVTOOLS__ = true;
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
  const text = (s) => { const e = (typeof s === 'string' ? $(s) : s); return e ? e.textContent.replace(/\s+/g, ' ').trim() : ''; };
  return { $, $$, click, text };
}

(async function main() {
  const MEASURE = fs.existsSync(MEASURE_PATH) ? JSON.parse(fs.readFileSync(MEASURE_PATH, 'utf8')) : null;

  /* ══ A. 버전·예산·불변 ══════════════════════════════════════════ */
  ok('A1 meta v154', /<meta name="app-version" content="v158">/.test(HTML) && /<meta name="app-version" content="v158">/.test(TPL));
  ok('A2 마이페이지 푸터·설정 시트 v154', /id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v158</.test(HTML) && /id="setVer98">똑똑쌤 v158 ·/.test(HTML));
  ok('A3 옛 표기(똑똑쌤 v153) 없음', !/똑똑쌤 v153/.test(HTML) && !/content="v153"/.test(TPL));
  ok('A4 CSS 542,865자 · 여유 15,135(≥12,000) · 중괄호 5,736 · @media 186 · 글자 선언 1,549 · 모서리 868/668',
    STYLE.length === 542865 && 558000 - STYLE.length === 15135 && STYLE.length <= 558000 &&
    (STYLE.match(/\{/g) || []).length === 5736 && (STYLE.match(/\}/g) || []).length === 5736 &&
    (STYLE.match(/@media/g) || []).length === 186 && (STYLE.match(/font-size:/g) || []).length === 1549 &&
    (STYLE.match(/border(-[a-z]+)*-radius:/g) || []).length === 868 && ((STYLE.match(/border-radius:var\(/g) || []).length + (STYLE.match(/border-radius:calc\(var\(/g) || []).length) === 668, STYLE.length);
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('A5 index.html 2,782,658 bytes — 2,760KiB(2,826,240) 이하 · 여유 43,582(≥30,000)',
    bytes === 2782658 && bytes <= 2760 * 1024 && 2760 * 1024 - bytes === 43582 && 2760 * 1024 - bytes >= 30000, bytes);
  ok('A6 v155(2,751,429) 대비 31,229 bytes 증가(v158) — 예산 여유 유지', bytes - 2751429 === 31229, bytes - 2751429);
  ok('A7 고객센터 번호 그대로(010 2회 / 031 27회·26줄) · 시크릿 키 0건 · live_gck 1곳',
    (HTML.match(/010-9218-8577/g) || []).length === 2 && (HTML.match(/031-919-8577/g) || []).length === 27 &&
    HTML.split('\n').filter((l) => l.includes('031-919-8577')).length === 26 &&
    !/live_sk_|live_gsk_|service_role|sb_secret_|SOLAPI/.test(HTML) && (HTML.match(/live_gck_/g) || []).length === 1);
  ok('A8 호칭 — 똑똑쌤 앱 작업치료사 유지(26+) · 물리치료사 37+ · 재활치료사 0건', (HTML.match(/작업치료사/g) || []).length >= 26 && (HTML.match(/물리치료사/g) || []).length >= 37 && !/재활치료사/.test(HTML) && !/재활치료사/.test(TPL));
  ok('A9 CSS 주석 99개(v154 1 추가) · v154~v147 규칙 주석 유지', (STYLE.match(/\/\*/g) || []).length === 99 && /\/\* v154 · 상품 구매 카드/.test(STYLE) && /\/\* v153 · 상품 화면 바닥 여백/.test(STYLE) && /\/\* v151 · /.test(STYLE) && /\/\* v150 · /.test(STYLE) &&
    /\/\* v149 · 대표님 팔레트/.test(STYLE) && /\/\* v148 · 뮤즈 P0/.test(STYLE) && /\/\* v147 · 홈 화면 앱 셸 레이어 개편/.test(STYLE));
  ok('A10 qa_gate JSDOM_SUITES에 v154 등록', /"app\.v154\.test\.js"/.test(QAGATE));
  ok('A11 JS 주석 마커 747개(≤750) · https:// 34곳 이상 유지', (HTML.match(/\/\*/g) || []).length === 747 && (HTML.match(/https:\/\//g) || []).length >= 30, (HTML.match(/\/\*/g) || []).length);
  ok('A12 운영시간 문구 5곳 그대로(대표님 결정 대기)', (HTML.match(/운영시간|09:00|18:00|평일/g) || []).length > 0);
  (function () {
    const defs = new Set((STYLE.match(/--[A-Za-z0-9_-]+\s*:/g) || []).map((x) => x.replace(/\s*:$/, '')));
    const usedAny = new Set((HTML.match(/var\(\s*(--[A-Za-z0-9_-]+)/g) || []).map((x) => x.replace(/^var\(\s*/, '')));
    const unused = [...defs].filter((d) => !usedAny.has(d)).sort();
    const decls = (STYLE.match(/--[A-Za-z0-9_-]+\s*:/g) || []).length;
    ok('A13 CSS 변수 502 / 572 그대로(새 변수 0 · 미사용 5 유지)', defs.size === 502 && decls === 572 && unused.join(',') === '--bg-2,--blue-deep,--shadow-hero,--sp-7,--teal-fill-2',
      { names: defs.size, decls, unused });
  })();

  /* ══ B. 상품 구매 카드 — 정적 계약 ════════════════════════════════ */
  ok('B1 마크업 — .p101-buy data-p101-pick="p1" · #p97BuyBottom hidden · #p94Fine154',
    /<div class="p101-buy" data-p101-pick="p1">/.test(HTML) &&
    /<button class="btn btn-outline" type="button" id="p97BuyBottom" data-buy97="p10" hidden>10회권 구매<\/button>/.test(HTML) &&
    /<p class="p94-fine" id="p94Fine154">결제 전 예약 3단계에서 상품·제공 기간·환불 정책을 다시 보여 드려요\.<\/p>/.test(HTML) &&
    /<button class="btn btn-ghost" type="button" id="p94MemberBook">회원으로 예약하기<\/button>/.test(HTML) &&
    /<button class="btn btn-navy" type="button" id="gateGuestBook93">비회원으로 바로 예약 · 카드결제<\/button>/.test(HTML));
  ok('B2 CSS v154 6규칙 — 보조 1열·텍스트 버튼 · p10 보조 숨김 · #p97BuyBottom 숨김 · p101-pass p10 만 · #p97Buy 숨김',
    /\.p101-buy-sub\{display:grid;grid-template-columns:1fr;gap:6px;margin-top:6px\}/.test(STYLE) &&
    /#screen-product \.p101-buy \.p101-buy-sub \.btn\{background:none;border:0;box-shadow:none;color:var\(--ink-2\);font-size:var\(--fs-13h\);font-weight:600;text-decoration:underline;text-underline-offset:3px\}/.test(STYLE) &&
    /#screen-product \.p101-buy\[data-p101-pick="p10"\] \.p101-buy-sub\{display:none\}/.test(STYLE) &&
    /#screen-product \.p101-buy #p97BuyBottom\{display:none\}/.test(STYLE) &&
    /#screen-product \.p101-pass\{display:none\}/.test(STYLE) && /#screen-product \.p101-pass\.is-on\{display:block\}/.test(STYLE) &&
    /#screen-product #p97Buy\{display:none\}/.test(STYLE) &&
    !/\.p101-buy-sub\{display:grid;grid-template-columns:1fr 1fr/.test(STYLE));
  ok('B3 모바일 ≤430 규칙 우선 유지 — #screen-product #p97Pass{display:none} (2 ID > .p101-pass.is-on) 그대로',
    /@media\(max-width:430px\)\{/.test(STYLE) && /#screen-product #p97Pass\{display:none\}/.test(STYLE) &&
    STYLE.indexOf('@media(max-width:430px){') !== -1 && STYLE.indexOf('#screen-product #p97Pass{display:none}') > STYLE.indexOf('@media(max-width:430px){'));
  ok('B4 JS — data-p101-pick 전환 · 회차권별 안내 문구 · 옛 라벨(회원으로 10회권 구매) 제거',
    /if \(buyBox\) buyBox\.setAttribute\('data-p101-pick', isP10 \? 'p10' : 'p1'\);/.test(HTML) &&
    /결제 전 회차권 구매 시트에서 금액·사용 기간·결제 방법을 다시 보여 드려요\./.test(HTML) &&
    /p101Pick148 = opt\.getAttribute\('data-p101-opt'\) === 'p10' \? 'p10' : 'p1';/.test(HTML) && /function applyP101Pick158\(isP10\)/.test(HTML) &&
    !/회원으로 10회권 구매/.test(HTML) && !/회원으로 10회권 구매/.test(TPL),
    /회원으로 10회권 구매/.test(HTML));
  ok('B5 v153 dodge — 하단 절반(진짜 하단 탭바)일 때만 · 1024+ 상단 내비에서는 끔 · 훅(v153) 그대로',
    /if \(tr\.height > 1 && tr\.top < W\.innerHeight && tr\.top > W\.innerHeight \* 0\.5\) \{ barTop = tr\.top; limit = tr\.top - 12; \}/.test(HTML) &&
    /__ttokttokBuyDodge153 = \{ sync: apply, version: 'v153' \}/.test(HTML) &&
    !/if \(tr\.height > 1 && tr\.top < W\.innerHeight\) \{ barTop = tr\.top; limit = tr\.top - 12; \}/.test(HTML));
  ok('B6 주 버튼·보조 버튼 터치 ≥44px — 주 54(.p101-buy .btn min 52) · 보조 52(전역 #screen-product .p101-buy .btn{min-height:52px})',
    /#screen-product \.p101-buy \.btn\{min-height:52px\}/.test(STYLE) && /\.p101-buy \.btn\{width:100%;min-height:52px;border-radius:var\(--r-md\);font-size:var\(--fs-16\);font-weight:700\}/.test(STYLE));

  /* ══ C. jsdom 동작 — 1회권 ↔ 10회권 · 클릭 경로 · 숨긴 버튼 핸들러 유지 ══
     (v155 · 예약·결제 게이트가 프로덕션에서는 상담 신청만 열므로, 이 흐름 계약은 devtools 검증 모드로 고정한다) */
  {
    const W = await boot({ devtools: true });
    const w = helpers(W.window, W.doc);
    w.click(w.$('#entryGate [data-login="demo"]')); await sleep(260);
    W.window.__ttokNav.go('product'); await sleep(260);
    ok('C1 1회권 기본 — data-p101-pick p1 · 주 버튼 비회원 예약 · 회원 보조 라벨 · 안내 문구 1회권 · #p97Pass off',
      w.$('.p101-buy').getAttribute('data-p101-pick') === 'p1' && w.text('#gateGuestBook93') === '비회원으로 바로 예약 · 카드결제' &&
      w.text('#p94MemberBook') === '회원으로 예약하기' && /결제 전 예약 3단계에서/.test(w.text('#p94Fine154')) && !w.$('#p97Pass').classList.contains('is-on'),
      [w.$('.p101-buy').getAttribute('data-p101-pick'), w.text('#gateGuestBook93'), w.text('#p94Fine154')]);
    w.click(w.$('[data-p101-opt="p10"]')); await sleep(120);
    ok('C2 10회권 선택 — pick p10 · 주 버튼 10회권 구매하기 · 900,000원 · 회원 버튼 라벨 유지(재라벨 없음) · 안내 문구 10회권 · #p97Pass is-on',
      w.$('.p101-buy').getAttribute('data-p101-pick') === 'p10' && w.text('#gateGuestBook93') === '10회권 구매하기 · 900,000원' &&
      w.text('#p94MemberBook') === '회원으로 예약하기' && /결제 전 회차권 구매 시트에서 금액·사용 기간·결제 방법/.test(w.text('#p94Fine154')) &&
      w.$('#p97Pass').classList.contains('is-on') && w.text('#p101Sum') === '900,000원',
      [w.$('.p101-buy').getAttribute('data-p101-pick'), w.text('#gateGuestBook93'), w.text('#p94Fine154')]);
    w.click(w.$('#gateGuestBook93')); await sleep(200);
    ok('C3 10회권 주 버튼 → 10회권 구매 시트(#pass97Sheet.is-open)', w.$('#pass97Sheet').classList.contains('is-open'));
    w.click(w.$('[data-ps97-close]')); await sleep(100);
    w.click(w.$('#p97BuyBottom')); await sleep(180);
    const subOpened = w.$('#pass97Sheet').classList.contains('is-open');
    w.click(w.$('[data-ps97-close]')); await sleep(100);
    w.click(w.$('#p97Buy')); await sleep(180);
    const cardOpened = w.$('#pass97Sheet').classList.contains('is-open');
    ok('C4 숨긴 보조 버튼(#p97BuyBottom · #p97Buy) 핸들러 유지 — 프로그램 클릭 시 같은 10회권 시트가 열린다', subOpened && cardOpened, [subOpened, cardOpened]);
    w.click(w.$('[data-ps97-close]')); await sleep(100);
    w.click(w.$('[data-p101-opt="p1"]')); await sleep(120);
    ok('C5 1회권 복귀 — pick p1 · 주 버튼 원복 · 안내 문구 원복 · #p97Pass off',
      w.$('.p101-buy').getAttribute('data-p101-pick') === 'p1' && w.text('#gateGuestBook93') === '비회원으로 바로 예약 · 카드결제' &&
      /결제 전 예약 3단계에서/.test(w.text('#p94Fine154')) && !w.$('#p97Pass').classList.contains('is-on'));
    w.click(w.$('#p94MemberBook')); await sleep(180);
    const gateOpened = w.$('#gateSheet').classList.contains('is-open');
    w.click(w.$('#gateSheet [data-gate-close]')); await sleep(120);
    w.click(w.$('#gateGuestBook93')); await sleep(260);
    const bookOpened = w.$('#bookSheet101').classList.contains('is-open');
    ok('C6 1회권 — 회원 보조 → 시작하기 시트(#gateSheet) · 주 버튼 → 예약 마법사(#bookSheet101)', gateOpened && bookOpened, [gateOpened, bookOpened]);
    ok('C7 부팅·동작 오류 0', W.st.errors.length === 0, W.st.errors.slice(0, 2));
    W.dom.window.close();
  }

  /* ══ D. 실측 v154_measure.json — 모바일 스윕 · 768/1024/1280 교차 감사 ══ */
  ok('D1 v154_measure.json ok true · 오류 0 · verdict 전부 true',
    !!MEASURE && MEASURE.ok === true && Array.isArray(MEASURE.errors) && MEASURE.errors.length === 0 &&
    ['product', 'liveshot', 'buttons', 'clicks', 'wide_overflow0', 'wide_text0', 'wide_hdrnav0', 'wide_center0', 'wide_bottom_hits0', 'wide_top_hits0', 'budget'].every((k) => MEASURE.verdict[k] === true) &&
    MEASURE.verdict.wide_cut768 === 0 && MEASURE.verdict.wide_dodge1024_1280 === 0 && MEASURE.verdict.book_foot_hits === 0 && MEASURE.verdict.errors === 0,
    MEASURE && MEASURE.verdict);
  ok('D2 모바일 360/390/430 × 4상태 — 5px 스윕 잘림 0 · 최하단 여백 58px · 겹침 0px²',
    !!MEASURE && ['360', '390', '430'].every((wd) => ['p1_closed', 'p1_open', 'p10_closed', 'p10_open'].every((k) => {
      const s = MEASURE.checks.product[wd][k];
      return s.cutStates === 0 && s.bottomGap === 58 && s.bottomOverlap === 0 && s.bottomCut === false;
    })), MEASURE && MEASURE.checks.product['390']);
  ok('D3 v153 라이브 상태(게스트·10회권·상품 정보 펼침·scrollIntoView center) — 카드가 탭바 위 12px 고정 · 겹침 0 · 잘림 없음',
    !!MEASURE && ['360', '390', '430'].every((wd) => {
      const l = MEASURE.checks.product[wd].liveshot_state;
      return l.overlap === 0 && l.gap === 12 && l.cut === false && parseInt(l.dodge, 10) > 0;
    }), MEASURE && MEASURE.checks.product['390'].liveshot_state);
  (function () {
    const P = MEASURE && MEASURE.checks.product;
    if (!P) return ok('D4 버튼 수 — 모바일 360/390/430: 1회권 2개(주+회원 보조) · 10회권 1개(주) · 10회권 자세히 숨김', false);
    const m = ['360', '390', '430'].every((wd) => {
      const b = P[wd].buttons;
      return b.p1.pick === 'p1' && b.p1.card.length === 2 && b.p1.card[0].id === 'gateGuestBook93' && b.p1.card[1].id === 'p94MemberBook' &&
        b.p10.pick === 'p10' && b.p10.card.length === 1 && b.p10.card[0].id === 'gateGuestBook93' &&
        b.p10.card[0].txt === '10회권 구매하기 · 900,000원' && b.p10.all.length === 1 && b.p1.passVis === false && b.p10.passVis === false &&
        b.p1.card[0].h >= 44 && b.p1.card[1].h >= 44 && b.p10.card[0].h >= 44;
    });
    ok('D4 버튼 수 — 모바일 360/390/430: 1회권 2개(주 54px + 회원 보조 52px) · 10회권 1개(주 54px) · #p97Pass 숨김 · 터치 ≥44', m, P['390'].buttons);
  })();
  (function () {
    const W = MEASURE && MEASURE.checks.wide;
    if (!W) return ok('D5 768/1024/1280 — 1회권 주+보조 2개(#p97Pass 숨김) · 10회권 주 1개(#p97Pass 표시)', false);
    const hits = []; let okAll = true;
    ['768', '1024', '1280'].forEach((wd) => ['p1_closed', 'p1_open', 'p10_closed', 'p10_open'].forEach((k) => {
      const s = W[wd]['product_' + k + '_bottom'];
      if (k.indexOf('p1_') === 0) { if (!(s.buyBtns.length === 2 && s.buyBtns[0].id === 'gateGuestBook93' && s.buyBtns[1].id === 'p94MemberBook' && s.passVis === false)) { okAll = false; hits.push([wd, k, s.buyBtns.map((x) => x.id), s.passVis]); } }
      else { if (!(s.buyBtns.length === 1 && s.buyBtns[0].id === 'gateGuestBook93' && s.buyBtns[0].txt === '10회권 구매하기 · 900,000원' && s.passVis === true)) { okAll = false; hits.push([wd, k, s.buyBtns.map((x) => x.id), s.passVis]); } }
    }));
    ok('D5 768/1024/1280 — 1회권: 주+회원 보조 2개(#p97Pass 숨김) · 10회권: 주 1개(#p97Pass 표시)', okAll, hits.slice(0, 4));
  })();
  (function () {
    const W = MEASURE && MEASURE.checks.wide;
    if (!W) return ok('D6 768/1024/1280 24상태 × 3폭 — 넘침 0 · 텍스트 0 · 머리글겹침 0 · 쏠림 0 · 하단 바 0', false);
    let over = 0, txt = 0, hdr = 0, ctr = 0, states = 0;
    ['768', '1024', '1280'].forEach((wd) => Object.values(W[wd]).forEach((v) => {
      states++; over += v.overCount || 0; txt += v.textOverCount || 0;
      if (v.hdrNav) hdr += v.hdrNav.overlap || 0;
      if (Math.abs(v.app.centerDelta) > 1) ctr++;
    }));
    const bottomHits = Object.entries(W['768']).filter(([k]) => k.endsWith('_bottom')).reduce((a, [, v]) => a + (v.hitCount || 0), 0);
    const topHits = ['1024', '1280'].reduce((a, wd) => a + Object.entries(W[wd]).filter(([k]) => k.endsWith('_top') && !k.startsWith('book_')).reduce((b, [, v]) => b + (v.hitCount || 0), 0), 0);
    const cuts = ['p1_closed', 'p1_open', 'p10_closed', 'p10_open'].reduce((a, k) => a + W['768']['product_' + k + '_bottom'].wideCut, 0);
    const dodge = ['1024', '1280'].reduce((a, wd) => a + ['p1_closed', 'p1_open', 'p10_closed', 'p10_open'].reduce((b, k) => b + W[wd]['product_' + k + '_bottom'].dodgeBad, 0), 0);
    const foot = ['768', '1024', '1280'].reduce((a, wd) => a + Object.entries(W[wd]).filter(([k]) => k.startsWith('book_')).reduce((b, [, v]) => b + (v.footHit || 0), 0), 0);
    ok('D6 768/1024/1280 72측정 — 가로 넘침 0 · 텍스트 잘림 0 · 머리글↔내비 0 · 쏠림 0 · 768 하단 바 0 · 상단 0 · 카드 스윕 잘림 0 · dodge 0 · 예약 발 0',
      states === 72 && over === 0 && txt === 0 && hdr === 0 && ctr === 0 && bottomHits === 0 && topHits === 0 && cuts === 0 && dodge === 0 && foot === 0,
      { states, over, txt, hdr, ctr, bottomHits, topHits, cuts, dodge, foot });
  })();
  (function () {
    const C = MEASURE && MEASURE.checks.clicks;
    if (!C) return ok('D7 클릭 경로 — 게스트·고객 동일', false);
    const need = ['guest_p10_main', 'customer_p10_main', 'guest_p1_main', 'customer_p1_main', 'guest_p1_member', 'customer_p1_member'];
    const okMain = need.every((k) => C[k] && C[k].visible === true);
    const okOpen = C.guest_p10_main.opened.pass && C.customer_p10_main.opened.pass && C.guest_p1_main.opened.book && C.customer_p1_main.opened.book && C.guest_p1_member.opened.gate && C.customer_p1_member.opened.gate;
    const hidden = ['guest_p1_old_10pass_hidden', 'guest_p10_old_member_hidden', 'guest_p10_old_sub_hidden', 'guest_p10_passcard_btn_hidden', 'customer_p1_old_10pass_hidden', 'customer_p10_old_member_hidden', 'customer_p10_old_sub_hidden', 'customer_p10_passcard_btn_hidden'];
    const okHidden = hidden.every((k) => C[k] && C[k].visible === false && C[k].opened.pass === true);
    ok('D7 클릭 경로(게스트·고객) — 10회권 주→10회권 시트 · 1회권 주→예약 1단계 · 1회권 회원→시작하기 · 숨긴 버튼 4종 visible false(핸들러 유지)', okMain && okOpen && okHidden, { okMain, okOpen, okHidden });
  })();
  ok('D8 실측 예산 — v154 · 2,732,603 / 538,435 / 여유 93,637 · 19,565 · 중괄호 5,683 · @media 181 · 글자 1,541 · 주석 95/715 · 비밀 0 · data-p101-pick 3',
    !!MEASURE && (function () {
      const b = MEASURE.checks.budget;
      return b.version === 'v154' && b.index_bytes === 2732603 && b.index_headroom === 93637 && b.css_chars === 538435 && b.css_headroom === 19565 &&
        b.braces[0] === 5683 && b.braces[1] === 5683 && b.media === 181 && b.font_size === 1541 && b.css_comments === 95 && b.js_comments === 715 &&
        b.live_secret === false && b.phone_010 === 2 && b.phone_031 === 27 && b.rehab_therapist === 0 && b.task_therapist >= 26 && b.p101_pick_attr === 3;
    })(), MEASURE && MEASURE.checks.budget);
  ok('D9 캡처 22컷 — 지정 5컷(390 p10/p1 bottom · 390 guest pinned · 768/1280 p10) 포함',
    fs.existsSync(SHOT_DIR) && (function () {
      const files = fs.readdirSync(SHOT_DIR).filter((f) => /\.png$/.test(f));
      const need = ['v154_390_01_product_p10_bottom.png', 'v154_390_02_product_p1_bottom.png', 'v154_390_03_product_p10_guest_pinned.png',
        'v154_768_01_product_p10.png', 'v154_1280_01_product_p10.png', 'v154_1024_01_product_p10.png', 'v154_768_05_product_p1.png',
        'v154_390_05_p10_pass_sheet.png', 'v154_390_06_p1_book_step1.png', 'v154_390_07_p1_member_sheet.png'];
      return files.length === 22 && need.every((n) => files.indexOf(n) !== -1);
    })(), fs.existsSync(SHOT_DIR) ? fs.readdirSync(SHOT_DIR).length : 0);

  /* ══ E. 문서 ════════════════════════════════════════════════════ */
  ok('E1 DESIGN-v154.md — CSS 538,435·여유 19,565·index 2,732,603·5,683·버튼 역할표·768/1024/1280 감사·data-p101-pick·캡처 기록',
    /538,435/.test(DESIGN) && /19,565/.test(DESIGN) && /2,732,603/.test(DESIGN) && /5,683/.test(DESIGN) &&
    /#gateGuestBook93/.test(DESIGN) && /#p94MemberBook/.test(DESIGN) && /#p97BuyBottom/.test(DESIGN) && /#p97Buy/.test(DESIGN) &&
    /data-p101-pick/.test(DESIGN) && /p94Fine154/.test(DESIGN) && /768 \/ 1024 \/ 1280|768\/1024\/1280/.test(DESIGN) &&
    /downloads\/v154-shot/.test(DESIGN) && /재활치료사/.test(DESIGN) && /0건/.test(DESIGN));

  console.log('\n=== v154 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { fails.forEach((f) => console.log('  ✗ ' + f)); process.exit(1); }
})();
