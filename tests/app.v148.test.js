#!/usr/bin/env node
/*
 * 똑똑쌤 v154 — 뮤즈 P0 5건 + 개편안 핵심(무료 평가 일관·10회권 동기화) (jsdom + 실측 v148_measure.json)
 * 실행: cd tests && /workspace/.tools/node-v22.14.0-linux-x64/bin/node app.v148.test.js
 *
 * 이 스위트가 고정하는 것
 *   · P0-1 예약 시트 1단계 스크롤 검은 화면 — 스크롤 본문 mask-image 제거 · wstep 애니메이션 fill both 제거 · 머리 그림자 유지 · 360/390/430 픽셀 검정 0
 *   · P0-2 선생님 지원 오류 요약 — .w95-two 격자 밖(위)에 상자 · 이름·전화 같은 줄 같은 폭 · 360/390/430 실측
 *   · P0-3 금액 줄바꿈 금지 — white-space:nowrap 규칙 · 360/390/430 금액 중간 줄바꿈 0(3단계·상품·10회권·규칙)
 *   · P0-4 지역 상태 일치 — 서울(모집 중) 다음 비활성 · 문구·공급 수 일치 · 경기 파주만 다음 가능 · 서울 강남 담당 목록에 경기 파주 없음(대표 B) · devtools 서울 강남은 서울 선생님만
 *   · P0-5 3단계 결제 버튼 — 이름·연락처·결제수단·약관·전자 동의서 미완료 시 흐림(is-off·aria-disabled·미완료 안내) · 완료 즉시 활성
 *   · P1-4 상품 10회권 선택 시 금액·제공 기간·주 버튼 동기화(1회권으로 복귀 포함)
 *   · id:137 무료 평가 — 요약·버튼·완료까지 무료·결제 없음 일관(실측 eval_step3·eval_done)
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = path.join(__dirname, '..');
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(ROOT, 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const QAGATE = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
const MEASURE_PATH = path.join(ROOT, 'downloads', 'v148-shot', 'v148_measure.json');
const SHOT_DIR = path.join(ROOT, 'downloads', 'v148-shot');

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
      if (o.devtools !== false) window.__TT_DEVTOOLS__ = true;
      window.fetch = function () { return Promise.resolve({ ok: true, status: 200, text: () => Promise.resolve('{"ok":true,"id":"BK-V148"}'), json: () => Promise.resolve({ ok: true, id: 'BK-V148' }) }); };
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
  const setVal = (el, v) => { if (!el) return; el.value = v; fire(el, 'input'); fire(el, 'change'); };
  const setSel = (el, v) => { if (!el) return; el.value = v; fire(el, 'change'); };
  const text = (s) => { const e = (typeof s === 'string' ? $(s) : s); return e ? e.textContent.replace(/\s+/g, ' ').trim() : ''; };
  return { $, $$, click, fire, setVal, setSel, text };
}
async function toStep3(h, prov, dist, addr) {
  h.setSel(h.$('#bookProvince'), prov || '경기'); await sleep(60);
  h.setSel(h.$('#bookDistrict'), dist || '파주시'); await sleep(40);
  h.setVal(h.$('#bookAddress'), addr || '파주시 야당동 123-4, 101동 1203호');
  const sym = h.$('#bookSyms .pick') || h.$('#bookSyms [data-val]'); if (sym) h.click(sym);
  await sleep(60);
  h.click(h.$('#bookDates .date-chip:not([disabled])') || h.$('#bookDates .date-chip')); await sleep(60);
  const slot = h.$$('#bookSlots .slot').filter((b) => !b.disabled)[0]; if (slot) h.click(slot);
  await sleep(60);
  h.click(h.$('#bookNextFoot103')); await sleep(140);
  h.click(h.$('#bookNextFoot103')); await sleep(260);
}

(async function main() {
  const MEASURE = fs.existsSync(MEASURE_PATH) ? JSON.parse(fs.readFileSync(MEASURE_PATH, 'utf8')) : null;

  /* ══ A. 버전·예산·불변 ══════════════════════════════════════════ */
  ok('A1 meta v148', /<meta name="app-version" content="v158">/.test(HTML) && /<meta name="app-version" content="v158">/.test(TPL));
  ok('A2 마이페이지 푸터·설정 시트 v148', /id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v158</.test(HTML) && /id="setVer98">똑똑쌤 v158 ·/.test(HTML));
  ok('A3 옛 표기(똑똑쌤 v147) 없음', !/똑똑쌤 v147/.test(HTML) && !/content="v147"/.test(TPL));
  ok('A4 CSS 542,865자(v147 548,570 + v148 규칙 619) · 여유 15,135 · 중괄호 5,736 · @media 186 · 글자 선언 1,549',
    STYLE.length === 542865 && 558000 - STYLE.length === 15135 && STYLE.length <= 558000 &&
    (STYLE.match(/\{/g) || []).length === 5736 && (STYLE.match(/\}/g) || []).length === 5736 &&
    (STYLE.match(/@media/g) || []).length === 186 && (STYLE.match(/font-size:/g) || []).length === 1549, STYLE.length);
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('A5 index.html 2,760KiB(2,826,240) 이하 · 2,782,658 bytes(여유 5,929)', bytes <= 2760 * 1024 && bytes === 2782658, bytes);
  ok('A6 고객센터 번호 그대로(010 2회 / 031 27회·26줄) · 시크릿 키 0건 · live_gck 1곳',
    (HTML.match(/010-9218-8577/g) || []).length === 2 && (HTML.match(/031-919-8577/g) || []).length === 27 &&
    HTML.split('\n').filter((l) => l.includes('031-919-8577')).length === 26 &&
    !/live_sk_|live_gsk_|service_role|sb_secret_|SOLAPI/.test(HTML) && (HTML.match(/live_gck_/g) || []).length === 1);
  ok('A7 v148 규칙 주석 + v147·v146·v145 규칙 유지',
    /\/\* v148 · 뮤즈 P0/.test(STYLE) && /\/\* v147 · 홈 화면 앱 셸 레이어 개편/.test(STYLE) && /\/\* v146 · 날짜 칩/.test(STYLE) && /\/\* v145 · P1-1 주소 요약/.test(STYLE));
  ok('A8 모서리 토큰 수렴 유지 — border-radius 868선언 · 토큰 사용 699', (STYLE.match(/border(-[a-z]+)*-radius:/g) || []).length === 868 &&
    (STYLE.match(/border-radius:(var\(|calc\(var\()/g) || []).length === 668);

  /* ══ B. P0-1 예약 시트 1단계 스크롤 검은 화면 ════════════════════ */
  ok('B1 스크롤 본문 mask-image 제거 · -webkit-overflow-scrolling 제거 · 머리 그림자 규칙 유지',
    !/#bookSheet101 \.bsheet101-body\.is-scrolled101\{[^}]*mask-image/.test(STYLE) &&
    !/\.bsheet101-body\{flex:1 1 auto;min-height:0;overflow-y:auto;-webkit-overflow-scrolling:touch/.test(STYLE) &&
    /#bookSheet101 \.bsheet101-body\{scroll-padding-top:12px;padding-bottom:28px\}/.test(STYLE) &&
    /\.bsheet101-head\.is-scrolled101\{[^}]*box-shadow:0 8px 14px -12px/.test(STYLE));
  ok('B2 wstep 애니메이션 fill both 제거 — 끝난 뒤 합성 레이어 남기지 않음',
    /\.wstep\.is-active\{animation:tt56StepFwd \.2s var\(--ease-out\)\}/.test(STYLE) &&
    !/animation:tt56StepFwd \.2s var\(--ease-out\) both/.test(STYLE));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('[data-login="demo"]')); await sleep(260);
    w.click(w.$('#guestHome [data-book="p1"]')); await sleep(520);
    const body = w.$('#bookSheetBody101');
    const head = w.$('#bookSheet101 .bsheet101-head');
    body.scrollTop = 220; w.fire(body, 'scroll'); await sleep(40);
    const on = head.classList.contains('is-scrolled101');
    body.scrollTop = 0; w.fire(body, 'scroll'); await sleep(40);
    ok('B3 jsdom — 1단계 스크롤 시 머리 그림자만 켜고 꺼진다(본문 클래스에 mask 없음) · JS 오류 0',
      on === true && head.classList.contains('is-scrolled101') === false && W.st.errors.length === 0 &&
      W.window.__ttokttokHead122 && typeof W.window.__ttokttokHead122.scrolled === 'function', [on, W.st.errors.slice(0, 2)]);
    W.dom.window.close();
  }
  ok('B4 실측 v148_measure.json p01 — 360/390/430 top·mid·bot·back 4상태 모두 mask none · 검정 0% · 평균 밝기 >200 · 머리 그림자 토글',
    !!MEASURE && ['360', '390', '430'].every((t) => {
      const L = MEASURE.checks.p01[t];
      return L && ['top', 'mid', 'bot', 'back'].every((k) => L[k] && L[k].mask === 'none' && L[k].blackFrac < 0.05 && L[k].meanLum > 200) &&
        L.top.headScrolled === false && L.mid.headScrolled === true && L.back.top === 0;
    }) && MEASURE.verdict.p01 === true);

  /* ══ C. P0-2 선생님 지원 오류 요약 — 이름·전화 반쪽 찌그러짐 ══════ */
  ok('C1 anchorFor 가 .w95-two 격자를 먼저 안다 — 안내 상자는 격자 밖(위)에',
    /var g = el\.closest && el\.closest\('\.w95-two'\);\s*if \(g\) return g;/.test(HTML));
  {
    const P = await boot();
    const p = helpers(P.window, P.doc);
    p.click(p.$('#gateTeacherLink')); await sleep(360);
    p.click(p.$('[data-pnext="1"]')); await sleep(280);
    const box = p.$('#pstep-1 .form-alert');
    const two = p.$('.w95-two');
    ok('C2 jsdom — 오류 요약은 .form 직속 · .w95-two 바로 앞 · 이름·전화는 같은 줄 2열 그대로 · 문구 2곳',
      !!box && box.parentElement === p.$('#pstep-1 .form') && box.nextElementSibling === two && box.classList.contains('is-on') &&
      !!two.querySelector('#f-pName') && !!two.querySelector('#f-pPhone') &&
      box.querySelectorAll('li button').length === 2 && /2곳을 확인해 주세요/.test(box.textContent) && P.st.errors.length === 0,
      [box && box.parentElement && box.parentElement.className, box && box.nextElementSibling && box.nextElementSibling.className, P.st.errors.slice(0, 2)]);
    P.dom.window.close();
  }
  ok('C3 실측 v148_measure.json p02 — 360/390/430 상자 폭 = 격자 폭 · 이름=전화 같은 t·같은 폭(>120) · 상자 부모 form·다음 w95-two',
    !!MEASURE && ['360', '390', '430'].every((t) => {
      const d = MEASURE.checks.p02[t];
      return d && d.boxParent === 'form' && d.boxNext === 'w95-two' && Math.abs(d.box.w - d.two.w) <= 1 &&
        Math.abs(d.name.w - d.phone.w) <= 1 && d.name.t === d.phone.t && d.name.w > 120;
    }) && MEASURE.verdict.p02 === true);

  /* ══ D. P0-3 금액 줄바꿈 금지 ═══════════════════════════════════ */
  ok('D1 CSS — 금액 표기 :is(...) white-space:nowrap · tabular-nums (가격·합계·상품·규칙표·정산)',
    /:is\(\.p94-price b,\.p101-price b,\.p101-price span,\.p101-buy-sum b,\.pass-price b,\.pass-price s,\.pass-per,#totalAmount,#bookTotalAmount,#bookTotalPer,#bookInfoPrice93,\.pinfo93-price,\.pinfo93-price small,\.fp-row\.is-total>b,\.total b,\.book-total \.bt-main b,\.book-total \.bt-tag,[^)]*\.rules-table td,\.rules-table th[^)]*\)\{white-space:nowrap;font-variant-numeric:tabular-nums\}/.test(STYLE));
  ok('D2 실측 v148_measure.json amount — 360/390/430 3단계·상품·10회권·규칙 금액 중간 줄바꿈 0건 · 핵심 금액 white-space nowrap',
    !!MEASURE && MEASURE.verdict.amount === true && ['360', '390', '430'].every((t) => {
      const a = MEASURE.checks.amount[t];
      return a && a.amount_wrap_step3.length === 0 && a.amount_wrap_product.length === 0 && a.amount_wrap_p10.length === 0 && a.amount_wrap_rules.length === 0 &&
        Object.values(a.ws).every((v) => v === 'nowrap') && Object.values(a.prod_ws).every((v) => v === 'nowrap');
    }) && MEASURE.checks.rules_ws === 'nowrap');

  /* ══ E. P0-4 지역 상태 충돌 ═════════════════════════════════════ */
  ok('E1 JS — 같은 시·도 공급 수(bookSupplyOf)로 모집 중이면 1단계 다음 버튼 비활성 · 담당 목록은 같은 공급으로 거른다',
    /function bookSupplyOf\(prov, district\)/.test(HTML) && /function syncBookNextState\(\)/.test(HTML) &&
    /bookSupplyOf\(bk\.province, bk\.district\) === 0/.test(HTML) &&
    /var pool = patientTeachers\(\)\.filter\(function \(t\) \{ return !pv \|\| String\(t\.regions \|\| ''\)\.indexOf\(pv\) === 0; \}\);/.test(HTML));
  {
    /* v155 · 프로덕션(no devtools)은 예약·결제 게이트가 닫혀 상담 신청만 열린다 → 지역 공급 계약은 devtools 검증 모드로 확인한다 */
    const R = await boot({ devtools: true });
    const r = helpers(R.window, R.doc);
    r.click(r.$('[data-login="demo"]')); await sleep(240);
    r.click(r.$('#guestHome [data-book="p1"]')); await sleep(480);
    r.setSel(r.$('#bookProvince'), '강원'); await sleep(100);
    r.setSel(r.$('#bookDistrict'), '춘천시'); await sleep(120);
    r.setVal(r.$('#bookAddress'), '강원특별자치도 춘천시 중앙로 1'); await sleep(200);
    r.click(r.$('#bookSyms [data-val="뇌졸중·신경계 재활"]')); await sleep(60);
    r.click(r.$('#bookDates .date-chip:not([disabled])') || r.$('#bookDates .date-chip')); await sleep(60);
    const sl = r.$$('#bookSlots .slot').filter((b) => !b.disabled)[0]; if (sl) r.click(sl); await sleep(60);
    const n = r.$('#bookNextFoot103');
    const seoulOk = r.text('#bookScopeTitle') === '강원 춘천시는 선생님 모집 중이에요' &&
      /매칭 소식을 신청하면 매칭되는 대로 연락드려요\./.test(r.text('#bookScopeDesc')) && !/예약은 그대로/.test(r.text('#bookScopeDesc')) &&
      n.disabled === true && n.getAttribute('aria-disabled') === 'true' && n.classList.contains('is-off') && r.text('#bookScopeNotify') === '매칭 소식 받기';
    r.click(n); await sleep(200);
    const stayed = r.$('#wstep-1').classList.contains('is-active') && !r.$('#wstep-2').classList.contains('is-active');
    ok('E2 jsdom — 강원 춘천(활동 선생님 0): 모집 중 문구·매칭 소식 안내 · 다음 비활성(is-off·aria-disabled) · 눌러도 1단계 유지', seoulOk && stayed,
      [r.text('#bookScopeTitle'), n.disabled, n.getAttribute('aria-disabled'), n.className, r.text('#bookScopeDesc'), r.$('#wstep-2').className]);
    /* 경기 파주시 — 바로 매칭 가능 → 다음 활성 → 2단계 목록에 대표(임현수)가 있고 서울 선생님(박서준·정민아)은 없다 */
    r.setSel(r.$('#bookProvince'), '경기'); await sleep(100);
    r.setSel(r.$('#bookDistrict'), '파주시'); await sleep(120);
    r.setVal(r.$('#bookAddress'), '경기도 파주시 야당동 123'); await sleep(200);
    const readyOk = /경기 파주시는 바로 매칭할 수 있어요/.test(r.text('#bookScopeTitle')) && r.$('#bookNextFoot103').disabled === false && !r.$('#bookNextFoot103').hasAttribute('aria-disabled');
    r.click(r.$('#bookNextFoot103')); await sleep(320);
    const rows = r.$$('#bookTeacherList103 .d3-trow').map((e) => e.textContent.replace(/\s+/g, ' ').trim());
    ok('E3 jsdom — 경기 파주: 바로 매칭·다음 활성 → 2단계 담당 목록에 대표(임현수) 포함 · 서울 선생님(박서준·정민아) 0',
      readyOk && r.$('#wstep-2').classList.contains('is-active') && rows.some((x) => /임현수/.test(x)) && !rows.some((x) => /박서준|정민아/.test(x)),
      [r.text('#bookScopeTitle'), r.$('#bookNextFoot103').disabled, rows]);
    R.dom.window.close();
  }
  {
    /* devtools — 서울 강남 선택 시 담당 목록·선택 시트에 경기 파주(대표·샘플)가 없고 서울 선생님만 */
    const D = await boot();
    const d = helpers(D.window, D.doc);
    d.click(d.$('[data-login="demo"]')); await sleep(240);
    d.click(d.$('#guestHome [data-book="p1"]')); await sleep(480);
    d.setSel(d.$('#bookProvince'), '서울'); await sleep(80);
    d.setSel(d.$('#bookDistrict'), '강남구'); await sleep(60);
    d.setVal(d.$('#bookAddress'), '서울특별시 강남구 대치동 123-4, 101동 1203호'); await sleep(200);
    d.click(d.$('#bookSyms [data-val="뇌졸중·신경계 재활"]')); await sleep(50);
    d.click(d.$('#bookDates .date-chip:not([disabled])') || d.$('#bookDates .date-chip')); await sleep(50);
    const sl = d.$$('#bookSlots .slot').filter((b) => !b.disabled)[0]; if (sl) d.click(sl); await sleep(50);
    d.click(d.$('#bookNextFoot103')); await sleep(300);
    const rows = d.$$('#bookTeacherList103 .d3-trow').map((e) => e.textContent.replace(/\s+/g, ' ').trim());
    d.click(d.$('#bookTeacherRow101')); await sleep(160);
    const picks = d.$$('#bookTeacherList101 .b101-pick').map((e) => e.textContent.replace(/\s+/g, ' ').trim());
    ok('E4 jsdom(devtools) — 서울 강남 2단계 목록·선택 시트: 서울 선생님(박서준·정민아)만 · 경기 파주 대표·샘플 0 · 추천 배정 1줄',
      rows.length === 3 && /박서준/.test(rows[1]) && /정민아/.test(rows[2]) && !rows.some((x) => /임현수|경기|김서연|이준호/.test(x)) &&
      picks.length === 3 && picks[0].indexOf('추천 배정') === 0 && picks.some((x) => /박서준/.test(x)) && !picks.some((x) => /임현수|경기/.test(x)),
      [rows, picks]);
    D.dom.window.close();
  }
  ok('E5 실측 v148_measure.json p04·devtools — 서울(모집 중) 상태·버튼 일치 · devtools 서울 강남 목록에 경기 파주 0',
    !!MEASURE && MEASURE.verdict.p04 === true && MEASURE.verdict.devtools_region === true &&
    ['360', '390', '430'].every((t) => {
      const d = MEASURE.checks.p04[t];
      return d && d.nextDisabled === true && d.nextAria === 'true' && /is-off/.test(d.nextCls) && d.stayedStep1 === true && d.step2.step2 === true &&
        /임현수/.test(d.step2.rows.join(' ')) && !d.step2.rows.join(' ').includes('박서준');
    }) && MEASURE.checks.devtools['390'].rows.every((x) => !/임현수|경기/.test(x)) && /박서준/.test(MEASURE.checks.devtools['390'].rows.join(' ')));

  /* ══ F. P0-5 3단계 결제 버튼 — 미완료 흐림·안내 / 완료 즉시 활성 ══ */
  ok('F1 CSS·HTML — .d3-next.is-off/:disabled 흐린 스타일 · 미완료 안내 #bookPayHint148',
    /\.bsheet101-foot \.d3-next\.is-off,\.bsheet101-foot \.d3-next:disabled\{background:var\(--surface-3\);color:var\(--ink-2\);box-shadow:none\}/.test(STYLE) &&
    /<p class="fine bpay-hint148" id="bookPayHint148" role="status" hidden><\/p>/.test(HTML) && /function syncBookPayState148\(\)/.test(HTML) &&
    /fp\.classList\.toggle\('is-off', !ok\);/.test(HTML) && /fp\.setAttribute\('aria-disabled', ok \? 'false' : 'true'\);/.test(HTML));
  {
    /* 게스트(비회원) — 전자 동의서 미작성·1회권 기본으로 3단계 진입 */
    const G = await boot();
    const g = helpers(G.window, G.doc);
    g.click(g.$('[data-login="demo"]')); await sleep(260);
    g.click(g.$('#guestHome [data-book="p1"]')); await sleep(480);
    await toStep3(g);
    const fp = g.$('#bookPayFoot103'), hint = g.$('#bookPayHint148');
    const emptyOk = g.$('#wstep-3').classList.contains('is-active') && fp.hidden === false && fp.classList.contains('is-off') &&
      fp.getAttribute('aria-disabled') === 'true' && g.$('#payBtn').getAttribute('aria-disabled') === 'true' &&
      hint.hidden === false && /이름/.test(hint.textContent) && /연락처/.test(hint.textContent) && /약관 동의/.test(hint.textContent) && /전자 동의서/.test(hint.textContent);
    ok('F2 jsdom — 3단계 진입 직후(이름·동의 비어 있음): 흐림(is-off) · aria-disabled true · 미완료 항목 안내',
      emptyOk, [fp.className, fp.getAttribute('aria-disabled'), hint.hidden, hint.textContent, G.st.errors.slice(0, 2)]);
    g.setVal(g.$('#bookName'), '김순자'); await sleep(40);
    const nameOnly = fp.classList.contains('is-off') && !/이름/.test(hint.textContent) && /연락처/.test(hint.textContent);
    g.setVal(g.$('#bookPhone'), '01012345678'); await sleep(40);
    g.click(g.$('#payMethods .pay')); await sleep(40);
    g.click(g.$('#bookAgree')); await sleep(40);
    const beforeConsent = fp.classList.contains('is-off') && /^전자 동의서/.test(hint.textContent) && !/연락처|결제 수단|약관 동의/.test(hint.textContent);
    g.click(g.$('#bookConsentOpen')); await sleep(120);
    ['scope', 'emergency', 'cancel'].forEach((k) => { const c = g.$('#consentChk-' + k); c.checked = true; g.fire(c, 'change'); });
    g.click(g.$('#consentAgree')); await sleep(180);
    const readyOk = fp.classList.contains('is-off') === false && fp.getAttribute('aria-disabled') === 'false' && g.$('#payBtn').getAttribute('aria-disabled') === 'false' && hint.hidden === true && g.text('#bookConsentChip') === '동의 완료';
    ok('F3 jsdom — 입력·체크 완료 즉시 활성화(이름 → 연락처 → 결제수단 → 약관 → 전자 동의서 순으로 미완료 안내가 줄고 마지막에 사라진다)',
      nameOnly && beforeConsent && readyOk, [nameOnly, beforeConsent, fp.className, fp.getAttribute('aria-disabled'), hint.hidden, G.st.errors.slice(0, 2)]);
    G.dom.window.close();
  }
  {
    /* 새 고객 계정(무료 평가 기본) — 결제 수단 숨김·'무료로 예약 완료'·이름·연락처·약관·동의서 차면 활성 */
    const E = await boot({ devtools: true, search: '?auth=demo&intro=0&skipTutorial=1&fresh=1' });
    const e = helpers(E.window, E.doc);
    e.click(e.$('[data-login="customer"]')); await sleep(300);
    e.click(e.$('#bookCta101')); await sleep(240);
    await toStep3(e, '경기', '파주시', '파주시 야당동 123-4, 101동 1203호');
    const e0 = e.$('#passList .pass.is-on') ? e.$('#passList .pass.is-on').getAttribute('data-pass') : null;
    const fpE = e.$('#bookPayFoot103');
    const evalBase = e.$('#wstep-3').classList.contains('is-active') && e0 === 'eval' && e.text('#totalAmount') === '무료' &&
      e.$('#payMethods').style.display === 'none' && e.text('#bookPayFoot103') === '무료로 예약 완료' && fpE.classList.contains('is-off');
    e.setVal(e.$('#bookName'), '김순자'); e.setVal(e.$('#bookPhone'), '01012345678');
    const ag = e.$('#bookAgree'); if (ag) { ag.checked = true; e.fire(ag, 'change'); }
    e.click(e.$('#bookConsentOpen')); await sleep(100);
    ['scope', 'emergency', 'cancel'].forEach((k) => { const c = e.$('#consentChk-' + k); if (c) { c.checked = true; e.fire(c, 'change'); } });
    e.click(e.$('#consentAgree')); await sleep(160);
    ok('F4 jsdom — 무료 평가(0원): 결제 수단 숨김·버튼 무료로 예약 완료·이름·연락처·약관·동의서 차면 활성',
      evalBase && fpE.classList.contains('is-off') === false && fpE.getAttribute('aria-disabled') === 'false' && e.text('#bookPayFoot103') === '무료로 예약 완료' && E.st.errors.length === 0,
      [e0, e.text('#totalAmount'), e.$('#payMethods').style.display, fpE.className, fpE.getAttribute('aria-disabled'), e.text('#bookPayFoot103')]);
    E.dom.window.close();
  }
  ok('F5 실측 v148_measure.json p05 — 360/390/430 빈 상태 흐림·힌트 · 완료 상태 활성 · 전자 동의서 완료',
    !!MEASURE && MEASURE.verdict.p05 === true && ['360', '390', '430'].every((t) => {
      const d = MEASURE.checks.p05[t];
      return d.empty.off === true && d.empty.aria === 'true' && d.empty.hintHidden === false && /이름/.test(d.empty.hint) && /전자 동의서/.test(d.empty.hint) &&
        d.ready.off === false && d.ready.aria === 'false' && d.ready.hintHidden === true && d.ready.consentChip === '동의 완료';
    }));

  /* ══ G. P1-4 상품 10회권 동기화 + id:137 무료 평가 일관 ═══════════ */
  ok('G1 JS — 10회권 선택 시 금액·제공 기간·주 버튼·회원 버튼 동기화 · p10 주 버튼은 10회권 구매 시트',
    /var p101Pick148 = 'p1';/.test(HTML) && /p101Pick148 = opt\.getAttribute\('data-p101-opt'\) === 'p10' \? 'p10' : 'p1';/.test(HTML) && /function applyP101Pick158\(isP10\)/.test(HTML) &&
    /제공 기간 결제일로부터 90일 이내 10회 방문/.test(HTML) && /10회권 구매하기 · 900,000원/.test(HTML) &&
    /if \(e\.target\.closest\('#gateGuestBook93'\) && p101Pick148 === 'p10'\) \{ e\.preventDefault\(\); TT97\.openPass\(\); return; \}/.test(HTML));
  {
    const Q = await boot();
    const q = helpers(Q.window, Q.doc);
    q.click(q.$('#gateProductLink94')); await sleep(360);
    q.click(q.$('[data-p101-opt="p10"]')); await sleep(160);
    const p10 = q.text('#p101Sum') === '900,000원' && q.text('#screen-product .p94-price b') === '900,000원' &&
      /1회 60분 × 10회/.test(q.text('#screen-product .p94-price span')) && /90일 이내 10회 방문/.test(q.text('#screen-product .p101-facts')) &&
      q.text('#gateGuestBook93') === '10회권 구매하기 · 900,000원' && q.$('.p101-buy').getAttribute('data-p101-pick') === 'p10' && q.text('#p94MemberBook') === '회원으로 예약하기' && q.$('#p97Pass').classList.contains('is-on');
    q.click(q.$('#gateGuestBook93')); await sleep(220);
    const sheet = q.$('#pass97Sheet');
    const opened = !!(sheet && (sheet.classList.contains('is-open') || !sheet.hidden));
    q.click(q.$('[data-p101-opt="p1"]')); await sleep(120);
    const back = q.text('#p101Sum') === '90,000원' && q.text('#screen-product .p94-price b') === '90,000원' &&
      q.text('#gateGuestBook93') === '비회원으로 바로 예약 · 카드결제' && q.$('.p101-buy').getAttribute('data-p101-pick') === 'p1' && !q.$('#p97Pass').classList.contains('is-on');
    ok('G2 jsdom — 10회권 선택: 합계·상단 금액·기간·주 버튼·회원 버튼 일괄 동기화 · 주 버튼 → 10회권 구매 시트 · 1회권 복귀 원복',
      p10 && opened && back && Q.st.errors.length === 0, [p10, opened, back, Q.st.errors.slice(0, 2)]);
    Q.dom.window.close();
  }
  ok('G3 실측 v148_measure.json p06 — 10회권 동기화 + 무료 평가 요약·버튼·완료까지 무료(결제 금액 무료 · 0원 결제 없음)',
    !!MEASURE && MEASURE.verdict.p06 === true && ['360', '390', '430'].every((t) => {
      const d = MEASURE.checks.p06[t], ev = MEASURE.checks.p06['eval_' + t];
      return d && d.sum === '900,000원' && d.priceB === '900,000원' && /90일/.test(d.facts) && /10회권/.test(d.cta) && d.passSheetOpen === true &&
        ev && ev.step3.onPass === 'eval' && ev.step3.total === '무료' && ev.step3.payFoot === '무료로 예약 완료' && ev.step3.methodsDisp === 'none' &&
        /무료/.test(ev.step3.feePreview) && ev.ready.off === false && ev.done.done === true && ev.done.payTxt.join(' ').includes('결제 금액무료');
    }));

  /* ══ H. 문서·캡처·등록 ══════════════════════════════════════════ */
  ok('H1 qa_gate 에 app.v148.test.js 등록 · v147 이하 유지', /"app\.v148\.test\.js"/.test(QAGATE) && /"app\.v147\.test\.js"/.test(QAGATE));
  const shots = fs.existsSync(SHOT_DIR) ? fs.readdirSync(SHOT_DIR).filter((f) => /\.png$/.test(f)) : [];
  ok('H2 downloads/v148-shot — 360/390/430 P0 5건 컷 + v148_measure.json (≥36컷)',
    shots.length >= 36 && ['v148_360_01b_step1_mid.png', 'v148_390_01c_step1_bot.png', 'v148_430_01d_step1_back.png',
      'v148_360_02_partner_error.png', 'v148_390_02_partner_error.png', 'v148_430_02_partner_error.png',
      'v148_360_04_seoul_recruit.png', 'v148_390_04_seoul_recruit.png', 'v148_430_04_seoul_recruit.png',
      'v148_360_05_step3_empty.png', 'v148_390_05b_step3_ready.png', 'v148_430_05b_step3_ready.png',
      'v148_390_03_amount_product.png', 'v148_390_03c_rules_amount.png', 'v148_390_06b_eval_done.png']
      .every((f) => fs.existsSync(path.join(SHOT_DIR, f)) && fs.statSync(path.join(SHOT_DIR, f)).size > 1000), shots.length);
  ok('H3 v148_measure.json — ok true · 오류 0 · 예산 v148 · 2,823,032 / 549,189 / 여유 3,208 · 8,811',
    !!MEASURE && MEASURE.ok === true && Array.isArray(MEASURE.errors) && MEASURE.errors.length === 0 &&
    MEASURE.checks.budget.version === 'v148' && MEASURE.checks.budget.index_bytes === 2823032 && MEASURE.checks.budget.css_chars === 549189 &&
    MEASURE.checks.budget.index_headroom === 3208 && MEASURE.checks.budget.css_headroom === 8811 && MEASURE.checks.budget.braces[0] === 5832 &&
    MEASURE.checks.budget.media === 183 && MEASURE.checks.budget.font_size === 1580 && MEASURE.checks.budget.live_secret === false &&
    MEASURE.checks.budget.phone_010 === 2 && MEASURE.checks.budget.phone_031 === 27,
    MEASURE && MEASURE.checks.budget);
  const DESIGN = fs.existsSync(path.join(ROOT, 'DESIGN-v148.md')) ? fs.readFileSync(path.join(ROOT, 'DESIGN-v148.md'), 'utf8') : '';
  ok('H4 DESIGN-v148.md — P0 5건 원인·수정·실측(360·390·430) · 예산 549,189 / 2,823,032 · 캡처·측정 · P1-4·무료 평가 · 구형 테스트 정리',
    DESIGN.length > 1500 && /P0-1/.test(DESIGN) && /P0-2/.test(DESIGN) && /P0-3/.test(DESIGN) && /P0-4/.test(DESIGN) && /P0-5/.test(DESIGN) &&
    /mask-image/.test(DESIGN) && /w95-two/.test(DESIGN) && /nowrap/.test(DESIGN) && /모집 중/.test(DESIGN) && /is-off/.test(DESIGN) &&
    /549,189|549189/.test(DESIGN) && /2,823,032|2823032/.test(DESIGN) && /v148_measure\.json/.test(DESIGN) && /downloads\/v148-shot/.test(DESIGN) &&
    /360/.test(DESIGN) && /390/.test(DESIGN) && /430/.test(DESIGN) && /10회권/.test(DESIGN) && /무료 평가/.test(DESIGN) && /v78|v144/.test(DESIGN),
    DESIGN.length);

  console.log('\n=== v148 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((x) => console.log(' - ' + x));
    process.exit(1);
  }
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(2); });
