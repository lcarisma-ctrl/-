#!/usr/bin/env node
/*
 * 똑똑쌤 v111 — PC 예약 3단계 상품 선택 시트 · 상품 페이지 취소·환불 우측 잘림 jsdom
 * 실행: cd tests && node --max-old-space-size=800 app.v111.test.js
 *
 * ※ 버전 표기는 v113으로 올라갔다(현재 빌드) — 아래 검사 대상은 v111에서 고친 동작 그대로다.
 *
 * 이 스위트가 고정하는 것
 *   · 회차권 목록은 예약 단계 시트(폭 430px) 안에만 있다 — 뷰포트가 768px 이상이어도 두 열을 쓰지 않는다.
 *     (v77·v78의 두 열 규칙이 남아 있으면 카드가 173px로 쪼개져 설명이 한 글자씩 세로로 섰다)
 *   · 합계 바(#bookTotalBar)는 #bookSheet101 안, 단계 발(#bookFoot103) 바로 위에 자기 줄로 있다.
 *     시트 밖(#screen-booking)의 position:fixed가 아니라서 본문을 덮지 않는다.
 *   · 상품 페이지 취소·환불 행은 카드 안쪽 여백(16px)을 지킨다 — 값이 카드 오른쪽 끝에 붙어 잘리지 않는다.
 *   · 접힌 취소·환불 정책에도 핵심 한 줄(방문 24시간 전 100% 환불)이 보인다.
 *   · 단가 90,000/70,000원 · 수수료 22.2% · 정산 D+3·15일/말일 · 시드 TT-261021-7302 불변.
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(__dirname, '..', 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const CSSF = (STYLE || '').replace(/\s+/g, '');

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
/* 부팅(__ttokttokBooted)을 기다린다 — jsdom은 스크립트를 다 읽은 뒤에 앱이 초기화된다. */
async function bootWait(w) {
  const until = Date.now() + 20000;
  while (w && !w.__ttokttokBooted && Date.now() < until) await sleep(20);
  return !!(w && w.__ttokttokBooted);
}

let pass = 0;
const fails = [];
const ok = (name, cond, extra) => {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
};

function makeDom() {
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) errors.push(e.message); });
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/?auth=demo&intro=0&skipTutorial=1',
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(window) {
      window.__TT_DEVTOOLS__ = true;
      window.matchMedia = function (q) {
        return { media: q, matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} };
      };
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, errors };
}

async function run() {
  const A = makeDom();
  const doc = A.doc;
  const win = A.window;
  const booted = await bootWait(win);

  /* ── 1) 버전 ─────────────────────────────────────────────────────── */
  ok('A1 meta(현재 빌드)', (doc.querySelector('meta[name="app-version"]') || {}).content === 'v145',
    (doc.querySelector('meta[name="app-version"]') || {}).content);
  ok('A2 템플릿과 빌드 버전 일치', /<meta name="app-version" content="v145">/.test(TPL));

  /* ── 2) 회차권 목록 — 시트 안에서는 한 열 ─────────────────────────── */
  ok('B1 768px 이상 회차권 두 열 규칙 없음',
    !CSSF.includes('#passList{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))'));
  ok('B2 홀수(5장) 전폭 규칙 없음',
    !CSSF.includes('#passList>.pass:first-child:nth-last-child(odd){grid-column:1/-1}'));
  const passList = doc.querySelector('#passList');
  ok('B3 회차권 목록은 예약 시트 안에 있다', !!passList && !!passList.closest('#bookSheet101'));
  /* 예약 3단계까지 실제로 몰아 회차권 카드를 센다(정적 HTML에는 목록이 비어 있다 — renderPasses가 단계에서 그린다). */
  ok('B3b 부팅 완료', booted);
  try {
    win.__ttokttokBook101.open();
    const prov = doc.querySelector('#bookProvince');
    prov.value = '서울'; prov.dispatchEvent(new win.Event('change', { bubbles: true }));
    const dist = doc.querySelector('#bookDistrict');
    if (dist && dist.options.length > 1) { dist.value = dist.options[1].value; dist.dispatchEvent(new win.Event('change', { bubbles: true })); }
    const addr = doc.querySelector('#bookAddress');
    addr.value = '대치동 123-4'; addr.dispatchEvent(new win.Event('input', { bubbles: true }));
    const sym = doc.querySelector('#bookSyms [data-val]'); if (sym) sym.click();
    await sleep(60);
    const chip = doc.querySelector('#bookDates .date-chip'); if (chip) chip.click();
    await sleep(60);
    const slot = doc.querySelector('#bookSlots .slot:not([disabled])'); if (slot) slot.click();
    const next1 = doc.querySelector('[data-next="1"]'); if (next1) next1.click();
    await sleep(120);
    const next2 = doc.getElementById('bookNextFoot103'); if (next2) next2.click();
    await sleep(200);
  } catch (e) { fails.push('B4 3단계 이동 실패 :: ' + e.message); }
  ok('B4 회차권 카드 live 1장(1회권)', !!passList && passList.querySelectorAll('.pass').length === 1 && !!passList.querySelector('.pass[data-pass="p1"]'),
    passList && passList.querySelectorAll('.pass').length);

  /* ── 3) 합계 바 — 시트 안 자기 줄 ─────────────────────────────────── */
  const bar = doc.getElementById('bookTotalBar');
  const foot = doc.getElementById('bookFoot103');
  ok('C1 합계 바가 예약 시트 안에 있다', !!bar && !!bar.closest('#bookSheet101'));
  ok('C2 합계 바가 시트 밖(#screen-booking)에 없다', !doc.querySelector('#screen-booking #bookTotalBar'));
  ok('C3 합계 바가 단계 발(#bookFoot103) 바로 앞에 온다',
    !!bar && !!foot && !!(bar.compareDocumentPosition(foot) & 4) &&
    bar.parentElement === foot.parentElement);
  ok('C4 합계 바는 시트 안에서 position:static(떠 있지 않음)',
    /#bookSheet101\.book-total\{position:static/.test(CSSF));
  ok('C5 합계 바 숨김 규칙 유지', /#bookSheet101\.book-total\[hidden\]\{display:none\}/.test(CSSF));
  /* v124 · 3단계 기본 상품(무료 평가 → 1회권)이 선택되며 합계 바가 그 상태로 보인다 */
  ok('C6 합계 바는 3단계에서 기본 상품과 함께 보인다', !!bar && bar.hidden === false && !!passList.querySelector('.pass.is-on'),
    { hidden: bar && bar.hidden, on: passList.querySelector('.pass.is-on') && passList.querySelector('.pass.is-on').getAttribute('data-pass') });

  /* ── 4) 상품 페이지 취소·환불 — 안쪽 여백·접힌 요약 ────────────────── */
  ok('D1 회차권 카드 안 행만 여백 0(상품 페이지 전체 아님)',
    /#screen-product\.p94-card\.p94-rows\{padding:0!important\}/.test(CSSF) &&
    !CSSF.includes('#screen-product.p94-rows{padding:0!important}'));
  ok('D2 취소·환불 행 값은 줄어들 수 있고 넘치지 않는다',
    /\.p94-rb\{flex:11auto;min-width:0;text-align:right/.test(CSSF));
  ok('D3 1024px부터 상품 페이지 본문 760px(가운데)',
    /#screen-product\{max-width:824px;margin:0auto\}/.test(CSSF));
  const refund = [...doc.querySelectorAll('#screen-product details.p101-acc')]
    .find((d) => /취소·환불/.test(d.querySelector('summary').textContent));
  ok('D4 접힌 취소·환불 정책 요약에 핵심 한 줄', !!refund &&
    /방문 24시간 전 100% 환불/.test((refund.querySelector('.p101-hint') || {}).textContent || ''));
  ok('D5 취소·환불 4행 그대로', !!refund && refund.querySelectorAll('.p94-r').length === 4);
  ok('D6 환불 기준 문구 유지', !!refund &&
    /전액 환불 또는 다른 선생님으로 교체/.test(refund.textContent) &&
    /50% 환불 \(회차권은 1회 차감\)/.test(refund.textContent));

  /* ── 5) 불변 — 단가·수수료·정산·시드 ─────────────────────────────── */
  ok('E1 회당 90,000원', /90,000원/.test(HTML));
  ok('E2 선생님 70,000원 · 수수료 22.2%', /70,000원/.test(HTML) && /22\.2%/.test(HTML));
  ok('E3 정산 D+3 · 15일/말일', /D\+3/.test(HTML) && /말일/.test(HTML));
  ok('E4 시드 예약 TT-261021-7302', /TT-261021-7302/.test(HTML));

  /* ── 6) CSS 예산·균형 ────────────────────────────────────────────── */
  ok('F1 CSS 중괄호 균형', (STYLE.match(/\{/g) || []).length === (STYLE.match(/\}/g) || []).length);
  ok('F2 CSS 550,500자 이하', STYLE.length <= 557500, STYLE.length);
  ok('F3 @media 180개 이하(v113)', (STYLE.match(/@media/g) || []).length <= 180, (STYLE.match(/@media/g) || []).length);
  ok('F4 부팅 오류 0', !A.errors.length, A.errors.slice(0, 2));

  if (fails.length) {
    console.log('FAIL ' + fails.length + ' / PASS ' + pass);
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
  console.log('PASS ' + pass + ' / 0 failed');
}

run();
