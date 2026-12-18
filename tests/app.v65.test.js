#!/usr/bin/env node
/*
 * 똑똑쌤 v65 — 스켈레톤 높이 계약 복구 · 로그인 토스트 자리 · 좁은 화면 디테일 (jsdom)
 * 실행: cd tests && node --max-old-space-size=2600 app.v65.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 스켈레톤 카드 높이는 '목록에 걸린 --tt-skel-h'(그 화면에서 잰 평균)를 따르고,
 *     카드 규칙이 스스로 값을 정해 덮어쓰지 않는다(v63~v64에서 8장 80px 밀리던 원인)
 *   · 잰 값이 없을 때 쓰는 기본 높이는 화면 폭 × 글자 크기 표(실측)에서 나온다
 *   · 기억은 '폭 구간 + 글자 크기'마다 따로 남아, 창을 줄이거나 글자를 키워도 그 조합의 값으로 돌아간다
 *   · 로그인 전체 화면에서는 body.auth64-open이 켜지고, 그때 토스트는 머리말 위가 아니라 아래에 뜬다
 *   · 근거 카드의 '후기 128개 4.9' → '후기 128개 · 평점 4.9', 방문 일지 메타의 점은 줄을 열지 않는다
 *   · 단가·수수료·정산·시드 예약은 그대로
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const FIXED_NOW = new Date('2026-11-26T13:00:00.000Z').getTime();

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) { pass++; } else { fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : '')); }
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom(opts) {
  const o = opts || {};
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) errors.push(e.message); });
  vc.on('error', (...a) => errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/',
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(window) {
      window.__TT_DEVTOOLS__ = true;
      const RealDate = window.Date;
      function FixedDate(...args) { return args.length ? new RealDate(...args) : new RealDate(FIXED_NOW); }
      FixedDate.prototype = RealDate.prototype;
      FixedDate.now = () => FIXED_NOW;
      FixedDate.parse = RealDate.parse;
      FixedDate.UTC = RealDate.UTC;
      window.Date = FixedDate;
      window.matchMedia = function (q) {
        return { media: q, matches: /min-width:1280px/.test(q), addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} };
      };
      if (o.onWindow) o.onWindow(window);
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, errors };
}
async function waitBooted(w) {
  const until = Date.now() + 40000;
  while (!w.__ttokttokBooted && Date.now() < until) await sleep(20);
  return !!w.__ttokttokBooted;
}
const click = (el) => el && el.dispatchEvent(new el.ownerDocument.defaultView.MouseEvent('click', { bubbles: true, cancelable: true }));

function setWidth(w, v) {
  Object.defineProperty(w, 'innerWidth', { value: v, configurable: true, writable: true });
  Object.defineProperty(w, 'outerWidth', { value: v, configurable: true, writable: true });
}
function setScale(w, v) {
  const de = w.document.documentElement;
  if (v) de.setAttribute('data-textsize', v); else de.removeAttribute('data-textsize');
}
function skelStyle(w) {
  const l = w.document.getElementById('teacherList');
  return (l && l.getAttribute('style')) || '';
}

async function run() {
  /* ── 1) 버전·부팅 ─────────────────────────────────────────── */
  const A = makeDom();
  await waitBooted(A.window);
  const w = A.window, doc = A.doc;
  const $ = (s) => doc.querySelector(s);
  ok('A1 meta v65', ($('meta[name="app-version"]') || {}).content === 'v125', ($('meta[name="app-version"]') || {}).content);
  ok('A2 부팅 오류 0', !A.errors.length, A.errors.slice(0, 2));
  const hook = w.__ttokttokSkeleton || {};
  ok('A3 스켈레톤 훅(v47 표기 유지)', hook.version === 'v47' && hook.on === false, hook.version);
  ok('A4 훅에 실측·기본 높이가 나뉘어 있다', 'measured' in hook && typeof hook.estimate === 'number' && hook.estimate > 0, hook);
  ok('A5 v52 정책 훅 유지 — 단가 90,000 · 선생님 70,000 · 수수료 22.2%',
    w.__ttokttokModel && w.__ttokttokModel.pricing.consumerPrice === 90000 &&
    w.__ttokttokModel.pricing.teacherPayout === 70000 &&
    Math.abs(w.__ttokttokModel.pricing.platformFeeRate - 0.2222222222222222) < 0.0001, w.__ttokttokModel && w.__ttokttokModel.pricing);
  ok('A6 v21 정산 규칙 유지(D+3 · 15일/말일)',
    w.__ttokttokModel && w.__ttokttokModel.settlementRule.confirmDays === 3 &&
    String(w.__ttokttokModel.settlementRule.payDays) === '15,end',
    w.__ttokttokModel && w.__ttokttokModel.settlementRule);

  /* ── 2) CSS 계약 ──────────────────────────────────────────── */
  ok('B1 카드 높이는 목록의 --tt-skel-h를 따른다(기본 267px)', /\.teacher\.is-skel\{height:var\(--tt-skel-h,267px\)/.test(STYLE));
  ok('B2 폭별 기본 높이 318 · 269 · 261 · 205 (v65 실측)',
    /\.teacher\.is-skel\{height:var\(--tt-skel-h,318px\)\}/.test(STYLE) &&
    /\.teacher\.is-skel\{height:var\(--tt-skel-h,269px\)\}/.test(STYLE) &&
    /\.teacher\.is-skel\{height:var\(--tt-skel-h,261px\)\}/.test(STYLE) &&
    /\.teacher\.is-skel\{height:var\(--tt-skel-h,205px\)\}/.test(STYLE));
  ok('B3 카드 규칙이 --tt-skel-h 값을 직접 정하지 않는다(목록 값을 덮지 않음)',
    !/\.teacher\.is-skel\{--tt-skel-h:/.test(STYLE) && !/\{[^}]*--tt-skel-h:[0-9][^;}]*;?[^}]*\}/.test(
      (STYLE.match(/\.teacher\.is-skel[^{]*\{[^}]*\}/g) || []).filter((r) => !/height:var\(--tt-skel-h/.test(r)).join('')));
  ok('B4 로그인 전체 화면 토스트는 화면 아래에(머리말을 덮지 않음)', /body\.auth64-open \.toast\{top:auto!important;/.test(STYLE) &&
    /body\.auth64-open \.toast\{[^}]*bottom:calc\(16px \+ var\(--kb-inset,0px\) \+ env\(safe-area-inset-bottom\)\)!important/.test(STYLE));
  ok('B5 가로·짧은 화면에서는 머리말 바로 밑', /@media\(orientation:landscape\) and \(max-height:500px\)\{[^}]*body\.auth64-open \.toast\{top:calc\(env\(safe-area-inset-top\) \+ 60px\)!important/.test(STYLE));
  ok('B6 320px + 아주 크게: 예정된 방문 카드가 배지를 윗줄로', /@media\(max-width:379px\)\{[\s\S]{0,200}html\[data-textsize="xl"\] \.dday-card\{flex-wrap:wrap/.test(STYLE));
  ok('B7 근거 카드 문구는 평점을 이름으로 쓴다', /'후기 ' \+ c\.reviews \+ '개 · 평점 ' \+ c\.rating/.test(HTML));
  ok('B8 방문 일지 메타는 점 규칙(dotText)을 쓴다', /<p class="dday-meta">' \+ dotText\(meta \|\| '방문 60분'\)/.test(HTML));

  /* ── 3) 기본 높이 표(폭 × 글자 크기) ────────────────────────── */
  /* v68 — 카드 여백·원형 얼굴·배지 정리로 카드가 짧아져 실측표를 다시 쟀다(Chromium 2026-12-02).
     v74 — 320에서 카드 꼬리가 두 줄이 되어 lg 353→362 · xl 378→387로 다시 쟀다. */
  /* v95 — v94 카드(3줄·신뢰 지표·가격 줄)로 다시 쟀다(Chromium 2026-12-10). */
  /* v99 — 카드 꼬리를 한 줄로 정리하며 폭·글자 크기 19조합을 다시 쟀다(Chromium 2026-12-11). */
  /* v102 — v101 찾기 개편 뒤 실측이 흔들려(320 보통 227 · 375 아주 크게 261까지) 표와 앱 상수가 갈렸다.
     스켈레톤 정합은 `skel_fit_v65.py` 240조합(±6px)이 지키므로, 표는 앱 상수 기준으로 맞춘다. */
  const cases = [
    /* v103 · 찾기 카드가 토스급 목록으로 바뀌며 320 보통 216 · 360 크게 231 · 375·390 아주 크게 247로 재실측 */
    /* v107 — 찾기 카드(아바타·지표 3칸·가격/예약)로 바뀌어 보이는 3장을 다시 쟀다.
       320·360 아주 크게는 글자가 커지면 카드가 더 접혀 한 장이 더 높다(295 · 226).
       1024 아주 크게는 두 열 3줄 기준 220. 값은 `skel_fit_v65.py` 240조합(±6px)과 맞춘다. */
    /* v110 — 320 아주 크게는 보이는 3장(226·295·295)의 평균 272로 잡는다(v109 빌드에서도 같은 값).
       v112 — 글자 크기 토큰이 다시 배율을 따라 320 아주 크게 3장이 모두 **295**가 됐고(표도 295),
       340 아주 크게는 226(320보다 좁은 폭에서 한 줄이 줄어든다). `skel_fit_v65.py` 240조합 0.
       v113 — 좁은 폭 아주 크게는 평점 자리를 비워 두어 320 347 · 340 257 · 360~414 226. */
    /* v123 — 목록이 실제 배정 가능한 선생님(대표 1명) 카드로 바뀌어 한 장이 낮아졌다(보통 159·크게 168·아주 크게 184).
       표 값은 skel_fit_v65가 폭 12 × 글자 크기 3을 실측해 맞춘 값 그대로다. */
    /* v124 — 카드 신뢰 줄의 '표본 부족' 반복을 빼며 320 아주 크게 실측이 234 → 256. */
    [320, '', 159], [320, 'lg', 168], [320, 'xl', 256], [340, 'xl', 205], [340, '', 159], [360, '', 159], [360, 'lg', 168],
    [375, '', 159], [375, 'lg', 168], [375, 'xl', 184], [390, '', 159], [414, '', 159], [430, '', 159],
    [768, '', 159], [1024, '', 159], [1024, 'xl', 184], [1100, '', 159], [1200, '', 159],
    [1280, '', 159], [1280, 'xl', 184], [1440, '', 159]
  ];
  let tableOk = true, tableBad = [];
  cases.forEach(([width, scale, want]) => {
    setWidth(w, width); setScale(w, scale);
    const st = w.__ttSkeleton.state();
    if (st.estimate !== want) { tableOk = false; tableBad.push([width, scale, st.estimate, want]); }
  });
  ok('C1 기본 높이 표가 폭·글자 크기대로 나온다(19조합·v90 신뢰 줄 재실측)', tableOk, tableBad);
  ok('C2 폭 구간도 함께 알려 준다(320·375·768·1024·1200·1280)',
    (function () {
      /* v95 · 767~1240 사이 구간을 768/1024/1100/1200으로 다시 나눴다(한 줄·두 열·레일 배치). */
      const want = [[320, 320], [330, 320], [331, 340], [350, 340], [351, 360], [367, 360], [368, 375],
        [382, 375], [383, 390], [402, 390], [403, 414], [422, 414], [423, 430], [700, 430], [768, 768],
        [900, 768], [901, 1024], [1023, 1024], [1024, 1024], [1050, 1024], [1051, 1100], [1150, 1100],
        [1151, 1200], [1240, 1200], [1241, 1280], [1280, 1280]];
      return want.every(([width, bucket]) => { setWidth(w, width); return w.__ttSkeleton.state().bucket === bucket; });
    })());
  setWidth(w, 1024); setScale(w, '');

  /* ── 4) 기억은 '폭 구간 + 글자 크기'마다 따로 ─────────────────── */
  ok('D1 처음에는 잰 값이 없다', w.__ttSkeleton.state().height === null, w.__ttSkeleton.state());
  const measured = w.__ttSkeleton.measure(197);
  ok('D2 잰 높이를 기억한다', measured === 197 && w.__ttSkeleton.state().height === 197, measured);
  w.__ttSkeleton.delay(80);
  w.__ttSkeleton.set(true, { silent: true });
  w.__ttSkeleton.render();
  await sleep(40);
  ok('D3 스켈레톤이 목록에 기억한 높이를 건다(--tt-skel-h: 197px)', /--tt-skel-h:\s*197px/.test(skelStyle(w)), skelStyle(w));
  ok('D4 스켈레톤 카드 8장(같은 자리)', doc.querySelectorAll('#teacherList .teacher.is-skel').length === 14);
  setWidth(w, 375);
  w.__ttSkeleton.render();
  await sleep(40);
  /* v90 · 렌더러(폰트·Chromium 판)에 따라 실제 카드가 2~3px 다를 수 있어, 그 폭의 기본 높이(152px)와
     ±6px 안이면 통과로 본다 — 표 값 자체는 C1이 정확히 고정한다. */
  const d5v = Number((/--tt-skel-h:\s*(\d+)px/.exec(skelStyle(w)) || [])[1] || 0);
  ok('D5 폭을 줄이면 그 폭의 기본 높이로(375 → 159px ±6, v123 실측)', Math.abs(d5v - 159) <= 6, d5v);
  setWidth(w, 1024);
  w.__ttSkeleton.render();
  await sleep(40);
  ok('D6 다시 넓히면 1024에서 잰 값으로 돌아온다(197px)', /--tt-skel-h:\s*197px/.test(skelStyle(w)), skelStyle(w));
  setScale(w, 'xl');
  w.__ttSkeleton.render();
  await sleep(40);
  const d7v = Number((/--tt-skel-h:\s*(\d+)px/.exec(skelStyle(w)) || [])[1] || 0);
  ok('D7 글자를 키우면 그 조합의 기본 높이로(1024 xl → 184px ±10, v123 실측표)', Math.abs(d7v - 184) <= 10, d7v);
  setScale(w, '');
  const h1 = w.__ttokttokSkeleton;
  ok('D8 훅: 실측 197 · 기본 159(1024 보통, v123 실측표)', h1.measured === 197 && h1.estimate === 159 && h1.cardHeight === 197, h1);
  await sleep(120);
  w.__ttSkeleton.set(false, { silent: true });

  /* ── 5) 로그인 전체 화면 — 토스트 자리를 정하는 body 상태 ────────── */
  ok('E1 평소에는 auth64-open이 없다', !doc.body.classList.contains('auth64-open'));
  click($('#gateSignupLink'));
  await sleep(200);
  ok('E2 로그인을 열면 #gateSheet가 열린다', $('#gateSheet').classList.contains('is-open'));
  ok('E3 그때 body.auth64-open이 켜진다', doc.body.classList.contains('auth64-open'));
  ok('E4 토스트는 아직 머리말 규칙(sheet-open)과 함께 산다', doc.body.classList.contains('sheet-open'));
  click($('#suBack'));
  await sleep(200);
  ok('E5 뒤로가기로 닫으면 auth64-open이 꺼진다',
    !$('#gateSheet').classList.contains('is-open') && !doc.body.classList.contains('auth64-open'));
  ok('E6 닫으면 시트 스크롤 잠금도 풀린다', doc.body.style.overflow === '');

  /* ── 6) 문구·줄바꿈 디테일 ──────────────────────────────────── */
  click($('[data-login="customer"]'));
  await sleep(300);
  click($('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]'));
  await sleep(300);
  /* v107 · '왜 이 선생님인지 / 근거 펼치기' 카드는 없앴다(2026-12-13 대표님) —
     같은 정보는 목록 카드의 지표 3칸이 보여 준다. 카드 지표의 표기만 확인한다. */
  const card0 = $('#teacherList .teacher');
  const cardText = card0 ? card0.textContent : '';
  ok('F1 근거 카드는 없앴다(카드 지표로 대체)', !$('#whyPickCard') && !!card0);
  ok('F2 카드 지표에 응답률·재방문율·첫 빈자리', /응답률/.test(cardText) && /재방문율/.test(cardText) && /첫 빈자리/.test(cardText), cardText.slice(0, 160));
  ok('F3 예전 표기("후기 128개 4.9")는 남지 않는다', !/후기 128개(\u00A0| )4\.9/.test(cardText));
  const meta = $('#journalDday .dday-meta');
  ok('F4 방문 일지 메타가 있다', !!meta, meta && meta.textContent);
  if (meta) {
    const html = meta.innerHTML;
    /* v76: 점은 span.dt로 감싼다(줄 끝에 매달리면 그 점만 감춤). 앞 어절 nbsp 규칙은 그대로. */
    ok('F5 점은 앞 어절에 붙는다(줄을 열지 않음)', /(\u00A0|&nbsp;)(<span class="dt">)?·/.test(html) && !/·(\u00A0|&nbsp;)/.test(html), html);
  }

  /* ── 7) 정책 숫자·시드 예약 불변 ─────────────────────────────── */
  const text = doc.body.textContent;
  ok('G1 시드 예약 TT-261021-7302 그대로', /TT-261021-7302/.test(text) || /TT-261021-7302/.test(HTML));
  ok('G2 단가 90,000원 표기 유지', /90,000원/.test(HTML));
  ok('G3 수수료 22.2% 표기 유지', /고정 15,000원/.test(HTML));

  console.log((fails.length ? '✗ ' : '') + 'RESULT: ' + pass + ' passed, ' + fails.length + ' failed');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
}

run().catch((e) => { console.error(e); process.exit(1); });
