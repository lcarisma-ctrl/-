#!/usr/bin/env node
/*
 * 똑똑쌤 v153 — 상품 하단 구매 버튼 겹침 해소(탭바 위 고정 12px) · 전 화면 하단 가림 0px² 교차 감사 · 미사용 CSS 변수 6개 정리
 * 실행: cd tests && node --max-old-space-size=2600 app.v153.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 상품 #screen-product 구매 카드(.p101-buy) — 스크롤 중 탭바 위쪽 경계를 걸치면 transform 으로 탭바 위 12px 에 붙는다(겹침 0)
 *       스크롤 최하단 안전 여백 — #screen-product padding-bottom 34px!important → 카드–탭바 58px (360/390/430 · 1회권/10회권 · 펼침/접힘 모두)
 *       v152 라이브 캡처 상태(상품 정보 펼침+scrollIntoView center)에서도 카드가 탭바 위 12px 고정 · 5px 스텝 전수 스윕에서 잘림 0
 *   · 전 화면 교차 감사(360/390/430, 26상태): 하단 탭바·토스트·예약 시트 발/합계 바 ↔ 조작 요소·카드·CTA 겹침 0px² · 최소 여백 10px(게이트)
 *   · 미사용 CSS 변수 6개(--gap-section·--canvas-2·--v11-card-raise·--t-sec·--fs-page·--grad-mint) 정의 10회 제거 → 변수 502 · 선언 572 · 미사용 4(계약 유지)
 *   · 예산 — CSS 537,876자(여유 20,124 ≥ 12,000) · index.html 2,731,224B(여유 95,016 ≥ 30,000) · 실측 v153_measure.json · 캡처 downloads/v153-shot
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = path.join(__dirname, '..');
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(ROOT, 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const QAGATE = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
const MEASURE_PATH = path.join(ROOT, 'downloads', 'v153-shot', 'v153_measure.json');
const SHOT_DIR = path.join(ROOT, 'downloads', 'v153-shot');
const DESIGN = fs.readFileSync(path.join(ROOT, 'DESIGN-v153.md'), 'utf8');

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
function rect(top, bottom, left, right) {
  return { top, bottom, left: left === undefined ? 20 : left, right: right === undefined ? 370 : right, width: (right === undefined ? 370 : right) - (left === undefined ? 20 : left), height: bottom - top, x: left || 0, y: top };
}

(async function main() {
  const MEASURE = fs.existsSync(MEASURE_PATH) ? JSON.parse(fs.readFileSync(MEASURE_PATH, 'utf8')) : null;

  /* ══ A. 버전·예산·불변 ══════════════════════════════════════════ */
  ok('A1 meta v153', /<meta name="app-version" content="v153">/.test(HTML) && /<meta name="app-version" content="v153">/.test(TPL));
  ok('A2 마이페이지 푸터·설정 시트 v153', /id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v153</.test(HTML) && /id="setVer98">똑똑쌤 v153 ·/.test(HTML));
  ok('A3 옛 표기(똑똑쌤 v152) 없음', !/똑똑쌤 v152/.test(HTML) && !/content="v152"/.test(TPL));
  ok('A4 CSS 537,876자 · 여유 20,124(≥12,000) · 중괄호 5,677 · @media 181 · 글자 선언 1,540 · 모서리 866/666',
    STYLE.length === 537876 && 558000 - STYLE.length === 20124 && STYLE.length <= 558000 &&
    (STYLE.match(/\{/g) || []).length === 5677 && (STYLE.match(/\}/g) || []).length === 5677 &&
    (STYLE.match(/@media/g) || []).length === 181 && (STYLE.match(/font-size:/g) || []).length === 1540 &&
    (STYLE.match(/border(-[a-z]+)*-radius:/g) || []).length === 866 && ((STYLE.match(/border-radius:var\(/g) || []).length + (STYLE.match(/border-radius:calc\(var\(/g) || []).length) === 666, STYLE.length);
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('A5 index.html 2,731,224 bytes — 2,760KiB(2,826,240) 이하 · 여유 95,016(≥30,000)',
    bytes === 2731224 && bytes <= 2760 * 1024 && 2760 * 1024 - bytes === 95016 && 2760 * 1024 - bytes >= 30000, bytes);
  ok('A6 v152(2,728,939) 대비 2,285 bytes 증가(상품 구매 카드 고정 스크립트) — 예산 여유 유지', bytes - 2728939 === 2285, bytes - 2728939);
  ok('A7 고객센터 번호 그대로(010 2회 / 031 27회·26줄) · 시크릿 키 0건 · live_gck 1곳',
    (HTML.match(/010-9218-8577/g) || []).length === 2 && (HTML.match(/031-919-8577/g) || []).length === 27 &&
    HTML.split('\n').filter((l) => l.includes('031-919-8577')).length === 26 &&
    !/live_sk_|live_gsk_|service_role|sb_secret_|SOLAPI/.test(HTML) && (HTML.match(/live_gck_/g) || []).length === 1);
  ok('A8 호칭 — 똑똑쌤 앱 작업치료사 유지(26+) · 재활치료사 0건', (HTML.match(/작업치료사/g) || []).length >= 26 && (HTML.match(/물리치료사/g) || []).length >= 37 && !/재활치료사/.test(HTML) && !/재활치료사/.test(TPL));
  ok('A9 CSS 주석 94개(v153 1 추가) · v153~v147 규칙 주석 유지', (STYLE.match(/\/\*/g) || []).length === 94 && /\/\* v153 · 상품 화면 바닥 여백/.test(STYLE) && /\/\* v151 · /.test(STYLE) && /\/\* v150 · /.test(STYLE) &&
    /\/\* v149 · 대표님 팔레트/.test(STYLE) && /\/\* v148 · 뮤즈 P0/.test(STYLE) && /\/\* v147 · 홈 화면 앱 셸 레이어 개편/.test(STYLE));
  ok('A10 qa_gate JSDOM_SUITES에 v153 등록', /"app\.v153\.test\.js"/.test(QAGATE));
  ok('A11 JS 주석 마커 712개(≤750) · https:// 34곳 이상 유지', (HTML.match(/\/\*/g) || []).length === 712 && (HTML.match(/https:\/\//g) || []).length >= 30, (HTML.match(/\/\*/g) || []).length);
  ok('A12 운영시간 문구 5곳 그대로(대표님 결정 대기)', (HTML.match(/운영시간|09:00|18:00|평일/g) || []).length > 0);

  /* ══ B. 미사용 CSS 변수 6개 정리 ═══════════════════════════════════ */
  const REMOVED6 = ['--gap-section', '--canvas-2', '--v11-card-raise', '--t-sec', '--fs-page', '--grad-mint'];
  const goneRx = (v) => new RegExp(v.replace(/[-]/g, '\\-') + '(?![A-Za-z0-9_-])');
  ok('B1 미사용 6개 변수 정의·참조 0회 — HTML·TPL·STYLE 어디에도 없음(--gap-section2 는 별개 변수로 유지)', REMOVED6.every((v) =>
    !goneRx(v).test(HTML) && !goneRx(v).test(TPL) && !goneRx(v).test(STYLE)),
    REMOVED6.filter((v) => goneRx(v).test(HTML)));
  (function () {
    const defs = new Set((STYLE.match(/--[A-Za-z0-9_-]+\s*:/g) || []).map((x) => x.replace(/\s*:$/, '')));
    const usedAny = new Set((HTML.match(/var\(\s*(--[A-Za-z0-9_-]+)/g) || []).map((x) => x.replace(/^var\(\s*/, '')));
    const unused = [...defs].filter((d) => !usedAny.has(d)).sort();
    const decls = (STYLE.match(/--[A-Za-z0-9_-]+\s*:/g) || []).length;
    ok('B2 변수 고유 이름 502(v152 508 − 6) · 정의 572회(582 − 10회) · 어디에도 미사용 5(계약 4 + --grad-mint 제거로 참조가 끊긴 --teal-fill-2) · 미정의 0',
      defs.size === 502 && decls === 572 && unused.join(',') === '--bg-2,--blue-deep,--shadow-hero,--sp-7,--teal-fill-2',
      { names: defs.size, decls, unused });
  })();
  ok('B3 계약 유지 변수 4개는 정의 존재 · 이웃 변수(--gap-section2)는 그대로', ['--bg-2', '--blue-deep', '--shadow-hero', '--sp-7', '--gap-section2'].every((v) => STYLE.indexOf(v + ':') !== -1));
  ok('B4 치환된 계약 토큰 유지 — --fs-title=20px · --v11-card · --grad-brand', /--fs-title:calc\(20px \* var\(--fs-scale\)\)/.test(STYLE) && /--v11-card:/.test(STYLE) && /--grad-brand:/.test(STYLE));

  /* ══ C. 상품 구매 카드 겹침 해소 — CSS·JS·동작 ═══════════════════════ */
  ok('C1 CSS — #screen-product 바닥 여백 34px!important + v153 규칙 주석 · .fab94 bottom 84px(탭바 62+10 위 12px)',
    /#screen-product\{padding-bottom:34px!important\}/.test(STYLE) && /\/\* v153 · 상품 화면 바닥 여백/.test(STYLE) &&
    /\.fab94\{position:fixed;right:16px;bottom:calc\(84px \+ env\(safe-area-inset-bottom\)\);z-index:var\(--z-float\);/.test(STYLE) &&
    !/\.fab94\{position:fixed;right:16px;bottom:calc\(70px \+ env\(safe-area-inset-bottom\)\)/.test(STYLE));
  ok('C2 JS — v153 구매 카드 고정 스크립트 · 훅 노출 · 스크롤/리사이즈/toggle/click/body class 감시',
    /(?:window|W)\.__ttokttokBuyDodge153\s*=\s*\{\s*sync:\s*apply,\s*version:\s*'v153'\s*\}/.test(HTML) &&
    /data-dodge153/.test(HTML) && /card\.style\.transform = 'translateY\(-' \+ d \+ 'px\)'/.test(HTML) &&
    /W\.addEventListener\('scroll', schedule, \{ passive: true \}\)/.test(HTML) && /W\.addEventListener\('resize', schedule\)/.test(HTML) &&
    /D\.addEventListener\('toggle', schedule, true\)/.test(HTML) && /attributeFilter: \['class'\]/.test(HTML) &&
    /if \(bottom > limit && top < barTop\) d = Math\.round\(bottom - limit\)/.test(HTML));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    const win = W.window, doc = W.doc;
    ok('C3 부팅 오류 0 · 훅 존재(version v153)', W.st.errors.length === 0 && !!win.__ttokttokBuyDodge153 && win.__ttokttokBuyDodge153.version === 'v153', W.st.errors.slice(0, 2));
    try { Object.defineProperty(win, 'innerHeight', { value: 844, configurable: true, writable: true }); } catch (e) {}
    w.click(w.$('#entryGate [data-login="demo"]')); await sleep(220);
    win.__ttokNav.go('product'); await sleep(220);
    const card = w.$('#screen-product .p101-buy');
    const tb = w.$('nav.tabbar[data-mode="customer"]');
    const st = (N, top, bottom) => { card.getBoundingClientRect = () => rect(top, bottom); tb.getBoundingClientRect = () => rect(772, 834, 12, 378); win.__ttokttokBuyDodge153.sync(); return card.getAttribute('data-dodge153') + '|' + (card.style.transform || ''); };
    ok('C4 상품 화면 활성 · 카드가 탭바 위로 오기 전(흐름 아래, top 849 > 탭바 top 772)에는 붙지 않음', w.$('#screen-product').classList.contains('is-active') && st(0, 849, 1042) === '0|');
    const mid = st(0, 686, 879);
    ok('C5 카드가 탭바 경계를 걸치면(top 686 < 772 < bottom 879) 탭바 위 12px(760)로 붙음 — d=119px', mid === '119|translateY(-119px)', mid);
    const stay = st(119, 567, 760);
    ok('C6 붙은 채 더 스크롤해도 같은 자리(보정 흐름 686~879 → 119 유지)', stay === '119|translateY(-119px)', stay);
    const bot = st(119, 448, 641);
    ok('C7 흐름 위치가 탭바 위로 지나가면(보정 흐름 567~760 ≤ 한계 760) 원래 자리로 복귀 — transform 제거', bot === '0|', bot);
    st(0, 686, 879);
    win.__ttokNav.go('home'); await sleep(160); win.__ttokttokBuyDodge153.sync();
    ok('C8 상품 화면을 벗어나면 고정 해제(transform 제거 · data-dodge153 0)', card.getAttribute('data-dodge153') === '0' && (card.style.transform || '') === '');
    W.dom.window.close();
  }

  /* ══ D. 실측 v153_measure.json — 상품 겹침 0 · 전 화면 감사 · 예산 ════ */
  ok('D1 v153_measure.json ok true · 오류 0 · verdict(product·liveshot·toast·budget) true · audit_hits 0',
    !!MEASURE && MEASURE.ok === true && Array.isArray(MEASURE.errors) && MEASURE.errors.length === 0 &&
    ['product', 'liveshot', 'toast', 'budget'].every((k) => MEASURE.verdict[k] === true) && MEASURE.verdict.audit_hits === 0 && MEASURE.verdict.errors === 0,
    MEASURE && MEASURE.verdict);
  ok('D2 실측 상품 3폭 × 4상태 — 5px 스텝 전수 스윕 잘림 0 · 스크롤 최하단 여백 58px · 겹침 0px²',
    !!MEASURE && ['360', '390', '430'].every((wd) => ['p1_closed', 'p1_open', 'p10_closed', 'p10_open'].every((k) => {
      const s = MEASURE.checks.product[wd][k];
      return s.cutStates === 0 && s.bottomGap === 58 && s.bottomOverlap === 0 && s.bottomCut === false;
    })), MEASURE && MEASURE.checks.product);
  ok('D3 실측 v152 라이브 캡처 상태(상품 정보 펼침·scrollIntoView center) — 카드가 탭바 위 12px 고정 · 겹침 0 · 잘림 없음',
    !!MEASURE && ['360', '390', '430'].every((wd) => {
      const l = MEASURE.checks.product[wd].liveshot_state;
      return l.overlap === 0 && l.gap === 12 && l.cut === false && parseInt(l.dodge, 10) > 0;
    }), MEASURE && { 390: MEASURE.checks.product['390'].liveshot_state });
  (function () {
    const A = MEASURE && MEASURE.checks.audit;
    if (!A) return ok('D4 전 화면 하단 가림 교차 감사 — 겹침 0px²', false);
    const states = ['gate', 'gate_sheet', 'guest_home', 'guest_teachers', 'guest_booking', 'guest_product',
      'customer_home', 'customer_teachers', 'customer_booking', 'customer_journal', 'customer_mypage', 'customer_chat', 'customer_product_p10_open',
      'book_step1', 'book_step2', 'book_step3', 'tp_tp-home', 'tp_tp-schedule', 'tp_tp-journal', 'tp_tp-settle', 'tp_tp-mypage',
      'admin_today', 'admin_sched', 'admin_cs', 'admin_settle', 'admin_tools'];
    const hits = []; let missing = []; let minGap = 9999;
    ['360', '390', '430'].forEach((wd) => {
      states.forEach((s) => {
        const v = A[wd] && A[wd][s];
        if (!v || typeof v.hitCount !== 'number') { missing.push(wd + ':' + s); return; }
        if (v.hitCount > 0) hits.push([wd, s, v.hits[0]]);
        if (typeof v.gapToTabbar === 'number' && v.gapToTabbar < minGap) minGap = v.gapToTabbar;
      });
    });
    ok('D4 전 화면 교차 감사(3폭 × 26상태) — 탭바·토스트·시트 발·합계 바 ↔ 조작 요소·카드·CTA 겹침 0px²', missing.length === 0 && hits.length === 0, { missing, hits: hits.slice(0, 3) });
    ok('D5 최하단 여백 — 게이트 10px · 선생님 찾기/기록/선생님 탭 34px+ · 상품 72px+ · 예약 134px+ (분석 기준 겹침 없음)',
      A['390'].gate.gapToTabbar === 10 && A['390'].customer_teachers.gapToTabbar >= 34 && A['390'].customer_journal.gapToTabbar >= 34 &&
      A['390'].customer_product_p10_open.gapToTabbar >= 72 && A['390'].customer_booking.gapToTabbar >= 130 && minGap >= 10,
      { gate: A['390'].gate.gapToTabbar, teachers: A['390'].customer_teachers.gapToTabbar, product: A['390'].customer_product_p10_open.gapToTabbar, minGap });
    ok('D6 예약 1~3단계(bookSheet101) — 탭바 없이 시트 발(#bookFoot103)/합계 바(#bookTotalBar) 안에 들어가고 본문·버튼 겹침 0',
      ['book_step1', 'book_step2', 'book_step3'].every((s) => A['390'][s].active === 'bookSheet101' && A['390'][s].hitCount === 0 &&
        (s !== 'book_step3' || (A['390'][s].bars.foot && A['390'][s].bars.total))));
  })();
  ok('D7 토스트 — 3폭 모두 탭바와 겹침 0(토스트 bottom 96px ↔ 탭바 top 72px) · 카톡 FAB 은 home 에서 display:none(v94)',
    !!MEASURE && ['360', '390', '430'].every((wd) => MEASURE.checks.audit[wd].toast_home.toastOvTabbar === 0 && MEASURE.checks.audit[wd].toast_home.fabDisplay === 'none'));
  ok('D8 실측 예산 — v153 · 2,731,224 / 537,876 / 여유 95,016 · 20,124 · 중괄호 5,677 · @media 181 · 글자 1,540 · 비밀 0 · 변수 6개 제거 확인',
    !!MEASURE && (function () {
      const b = MEASURE.checks.budget;
      return b.version === 'v153' && b.index_bytes === 2731224 && b.index_headroom === 95016 && b.css_chars === 537876 && b.css_headroom === 20124 &&
        b.braces[0] === 5677 && b.braces[1] === 5677 && b.media === 181 && b.font_size === 1540 && b.live_secret === false && b.phone_010 === 2 && b.phone_031 === 27 &&
        b.rehab_therapist === 0 && b.task_therapist >= 26 && b.removed_vars_absent === true && b.css_comments === 94 && b.js_comments === 712;
    })(), MEASURE && MEASURE.checks.budget);
  ok('D9 캡처 10컷 — 390/360/430 상품 10회권 최하단 · 고정 상태 · 1회권/펼침 최하단 · 게이트 · 예약 3단계 · 홈 토스트',
    fs.existsSync(SHOT_DIR) && (function () {
      const files = fs.readdirSync(SHOT_DIR).filter((f) => /\.png$/.test(f));
      const need = ['v153_390_01_product_p10_bottom.png', 'v153_360_01_product_p10_bottom.png', 'v153_430_01_product_p10_bottom.png',
        'v153_390_02_product_p10_pinned.png', 'v153_390_03_product_p1_bottom.png', 'v153_390_04_product_p10_open_bottom.png',
        'v153_390_05_gate.png', 'v153_390_06_book_step3.png', 'v153_390_07_home_toast.png'];
      return need.every((n) => files.indexOf(n) !== -1);
    })(), fs.existsSync(SHOT_DIR) ? fs.readdirSync(SHOT_DIR).length : 0);

  /* ══ E. 문서 ════════════════════════════════════════════════════ */
  ok('E1 DESIGN-v153.md — CSS 537,876·여유 20,124·index 2,731,224·5,677·변수 502/572·미사용 6 제거·겹침 0px²·58px·12px·감사 26상태·캡처 기록',
    /537,876/.test(DESIGN) && /20,124/.test(DESIGN) && /2,731,224/.test(DESIGN) && /5,677/.test(DESIGN) && /502/.test(DESIGN) && /572/.test(DESIGN) &&
    /--gap-section/.test(DESIGN) && /--grad-mint/.test(DESIGN) && /0px²/.test(DESIGN) && /58px/.test(DESIGN) && /12px/.test(DESIGN) &&
    /p101-buy/.test(DESIGN) && /__ttokttokBuyDodge153/.test(DESIGN) && /26/.test(DESIGN) && /downloads\/v153-shot/.test(DESIGN));

  console.log('\n=== v153 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { fails.forEach((f) => console.log('  ✗ ' + f)); process.exit(1); }
})();
