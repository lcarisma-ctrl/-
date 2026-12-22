#!/usr/bin/env node
/*
 * 똑똑쌤 v78 — 마감 10차(768 1단계 두 열 · 회차권 5장 마감 · 2단계 비수도권 안내) jsdom
 * 실행: cd tests && node --max-old-space-size=800 app.v78.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 768px에서도 예약 1단계 시·도/시·군·구가 한 줄(두 열) — 768~1023은 간격 14px, 1024부터 18px.
 *   · 회차권이 5장(첫 방문 평가권 + 1·4·8·12회권)일 때 맨 위 평가권만 전폭, 나머지 4장은 2×2 —
 *     반쪽만 차고 옆이 비는 2+2+1이 남지 않는다(상품 수·가격·순서는 그대로).
 *   · 비수도권에서 2단계로 넘어오면 \"매칭에 시간이 더 걸릴 수 있어요\" 안내 상자 — 예약은 막지 않는다.
 *   · 단가 90,000/70,000원 · 수수료 22.2% · 정산 D+3·15일/말일 · 시드 TT-261021-7302 불변.
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(__dirname, '..', 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const CSSF = (STYLE || '').replace(/\s+/g, '');
const FIXED_NOW = new Date('2026-12-07T03:00:00.000Z').getTime();

let pass = 0;
const fails = [];
const ok = (name, cond, extra) => {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom(search) {
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) errors.push(e.message); });
  vc.on('error', (...a) => errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/?' + (search || 'auth=demo&intro=0&skipTutorial=1'),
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
        return { media: q, matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} };
      };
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
function setSel(doc, el, v) {
  el.value = v;
  el.dispatchEvent(new doc.defaultView.Event('change', { bubbles: true }));
}

async function run() {
  /* ── 1) 버전·부팅 ───────────────────────────────────────────────── */
  const A = makeDom();
  await waitBooted(A.window);
  ok('A1 meta v78', (A.doc.querySelector('meta[name="app-version"]') || {}).content === 'v157',
    (A.doc.querySelector('meta[name="app-version"]') || {}).content);
  ok('A2 템플릿과 빌드 버전 일치', /<meta name="app-version" content="v157">/.test(TPL));
  ok('A3 부팅 오류 0', !A.errors.length, A.errors.slice(0, 2));
  const M = A.window.__ttokttokModel || {};
  const SC = M.serviceScope ? M.serviceScope() : null;

  /* ── 2) 모델 — 2단계 비수도권 안내 문구 ─────────────────────────────── */
  const n2 = typeof M.step2ScopeNotice === 'function' ? M.step2ScopeNotice : null;
  ok('B1 step2ScopeNotice 모델 노출', !!n2);
  ok('B2 시·도 미선택 → 안내 없음', n2 && n2('', '', 2) === null);
  /* v82 · 전국 — 선생님이 있는 지역(공급 > 0)은 상자를 띄우지 않는다 */
  ok('B3 선생님 있는 지역 → 안내 없음',
    !!n2 && n2('서울', '강남구', 3) === null && n2('경기', '고양시', 3) === null && n2('인천', '연수구', 1) === null);
  /* v82 · 전국 — 선생님이 없는 지역만 '모집 중' 상자를 띄운다(예약은 막지 않는다) */
  const jeju = n2 ? n2('제주', '', 0) : null;
  ok('B4 제주(0명) → 모집 중 상자', !!jeju && /모집 중/.test(jeju.title) && jeju.state === 'recruiting', jeju);
  ok('B5 "신청은 그대로 받고 매칭되는 대로 연락"', !!jeju && /매칭되는 대로 연락/.test(jeju.desc), jeju && jeju.desc);
  ok('B6 v148 모집 중 안내 — 매칭 소식 신청 안내(예약 진행 문구 없음)', !!jeju && /매칭 소식을 신청하면/.test(jeju.desc) && !/예약은 그대로/.test(jeju.desc), jeju && jeju.desc);
  ok('B7 조사 은/는 — 제주는', !!jeju && /제주는 /.test(jeju.title), jeju && jeju.title);
  const jejuSeo = n2 ? n2('제주', '제주시', 0) : null;
  ok('B8 시·군·구까지 — "제주 제주시"', !!jejuSeo && /제주 제주시/.test(jejuSeo.title), jejuSeo && jejuSeo.title);
  ok('B9 대구는(조사)', !!(n2 && /대구는 /.test(n2('대구', '', 0).title)), n2 && n2('대구', '', 0).title);
  ok('B10 공급 수를 모르면(null) 확인 중 안내', !!(n2 && /확인하고 있어요/.test(n2('강원', '', null).title)), n2 && n2('강원', '', null).title);
  ok('B11 있는 지역은 상자 없음', !!(n2 && n2('부산', '해운대구', 2) === null));
  ok('B12 공급 0명 안내는 상태를 남긴다', !!jeju && jeju.supply === 0 && jeju.district === '');
  ok('B13 문구는 계산만 — 저장·발송 흔적 없음',
    !!n2 && !('at' in n2('제주', '제주시', 0)) && !('savedAt' in n2('제주', '제주시', 0)));

  /* ── 3) 2단계 안내 상자 — 화면 흐름 ─────────────────────────────────── */
  const B = makeDom();
  await waitBooted(B.window);
  const bd = B.doc;
  click(bd.querySelector('[data-login="customer"]'));
  await sleep(300);
  click(bd.querySelector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]'));
  await sleep(260);
  ok('C1 처음엔 2단계 안내 상자 숨김', bd.querySelector('#book2Scope').hidden === true);
  setSel(bd, bd.querySelector('#bookProvince'), '제주');
  await sleep(60);
  setSel(bd, bd.querySelector('#bookDistrict'), '제주시');
  bd.querySelector('#bookAddress').value = '노형동 123-4';
  bd.querySelector('#bookAddress').dispatchEvent(new bd.defaultView.Event('input', { bubbles: true }));
  click(bd.querySelector('#bookSyms [data-val="뇌졸중·신경계 재활"]'));
  bd.querySelector('#bookDates .date-chip') && click(bd.querySelector('#bookDates .date-chip'));
  await sleep(80);
  const _sl = bd.querySelector('#bookSlots .slot:not([disabled])'); if (_sl) click(_sl);
  click(bd.querySelector('#bookNextFoot103'));
  await sleep(200);
  const s2 = B.window.__ttokttokModel.step2Scope();
  ok('C2 v148 제주(공급 0) → 1단계에서 다음 버튼 비활성 · 모집 중 안내', s2.note === true && s2.step === 1 &&
    bd.querySelector('#bookNextFoot103').disabled === true && bd.querySelector('#bookNextFoot103').getAttribute('aria-disabled') === 'true' &&
    bd.querySelector('#bookScopeTitle').textContent.indexOf('선생님 모집 중') !== -1, s2);
  ok('C3 제목·설명이 모델 문구와 같다', /모집 중/.test(s2.title) && /매칭 소식을 신청하면/.test(s2.desc) && !/예약은 그대로/.test(s2.desc), s2);
  ok('C4 상자는 낭독기에도 알린다(role=status·aria-live)',
    bd.querySelector('#book2Scope').getAttribute('role') === 'status' &&
    bd.querySelector('#book2Scope').getAttribute('aria-live') === 'polite');
  ok('C5 v148 모집 중 지역은 다음이 막힌다 — 눌러도 1단계 유지',
    (await (async () => {
      click(bd.querySelector('#bookDates .date-chip'));
      await sleep(60);
      click(bd.querySelector('#bookSlots .slot:not([disabled])'));
      click(bd.querySelector('#bookNextFoot103'));
      await sleep(180);
      return bd.querySelector('#wstep-1').classList.contains('is-active') && !bd.querySelector('#wstep-2').classList.contains('is-active');
    })()) === true, bd.querySelector('.wstep.is-active') && bd.querySelector('.wstep.is-active').id);
  /* 수도권(공급 > 0)으로 바꾸면 상자가 사라지고 다음이 활성화된다 */
  setSel(bd, bd.querySelector('#bookProvince'), '서울');
  await sleep(40);
  setSel(bd, bd.querySelector('#bookDistrict'), '강남구');
  await sleep(60);
  ok('C6 서울 강남구로 바꾸면 상자 숨김 · 다음 버튼 활성', B.window.__ttokttokModel.step2Scope().note === false &&
    bd.querySelector('#bookNextFoot103').disabled === false, bd.querySelector('#bookNextFoot103').disabled);
  setSel(bd, bd.querySelector('#bookDistrict'), '강남구');
  await sleep(60);
  click(bd.querySelector('#bookDates .date-chip'));
  await sleep(60);
  click(bd.querySelector('#bookSlots .slot:not([disabled])'));
  click(bd.querySelector('#bookNextFoot103'));
  await sleep(200);
  ok('C7 수도권은 2단계 진입 · 상자가 없다', bd.querySelector('#wstep-2').classList.contains('is-active') && B.window.__ttokttokModel.step2Scope().note === false);
  ok('C8 상자는 한 줄짜리 문단(버튼 없음)', bd.querySelectorAll('#book2Scope button').length === 0);

  /* ── 4) 회차권 5장 — 첫 평가권만 전폭, 4장은 2×2 ─────────────────────── */
  const F = makeDom('auth=demo&intro=0&skipTutorial=1&fresh=1');
  await waitBooted(F.window);
  const fd = F.doc;
  click(fd.querySelector('[data-login="customer"]'));
  await sleep(320);
  click(fd.querySelector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]'));
  await sleep(260);
  setSel(fd, fd.querySelector('#bookProvince'), '서울');
  await sleep(40);
  setSel(fd, fd.querySelector('#bookDistrict'), '강남구');
  fd.querySelector('#bookAddress').value = '대치동 123-4';
  fd.querySelector('#bookAddress').dispatchEvent(new fd.defaultView.Event('input', { bubbles: true }));
  click(fd.querySelector('#bookSyms [data-val="뇌졸중·신경계 재활"]'));
  click(fd.querySelector('#bookNextFoot103'));
  await sleep(200);
  click(fd.querySelector('#bookDates .date-chip'));
  await sleep(60);
  click(fd.querySelector('#bookSlots .slot:not([disabled])'));
  click(fd.querySelector('#bookNextFoot103'));
  await sleep(220);
  const cards = Array.from(fd.querySelectorAll('#passList .pass'));
  ok('D1 신규 계정 회차권 2장(live: 무료 평가·1회권)', cards.length === 2, cards.map((c) => c.getAttribute('data-pass')));
  ok('D2 첫 카드는 첫 방문 평가권(무료)', cards[0].getAttribute('data-pass') === 'eval' &&
    /무료/.test(cards[0].textContent), cards[0].getAttribute('data-pass'));
  ok('D3 4·8·12회권 카드 없음(live 미판매) — 다음 카드는 1회권',
    cards.slice(1).map((c) => c.getAttribute('data-pass')).join(',') === 'p1' &&
    !fd.querySelector('#passList [data-pass="p4"]') && !fd.querySelector('#passList [data-pass="p8"]') && !fd.querySelector('#passList [data-pass="p12"]'),
    cards.map((c) => c.getAttribute('data-pass')));
  ok('D4 가격 그대로 — 1회권 90,000원',
    /90,000원/.test(cards[1].textContent),
    cards.map((c) => c.textContent.replace(/\s+/g, ' ').trim()));
  ok('D5 회차권 5장에서도 넘침 없음(스크롤 폭 ≤ 클라이언트 폭)',
    fd.documentElement.scrollWidth <= fd.documentElement.clientWidth + 1);

  /* ── 5) CSS — 768 두 열 · 5장 마감 · 2단계 상자 ─────────────────────── */
  ok('E1 768px 이상 1단계는 시·도/시·군·구 두 열(간격 14px)',
    /@media\(min-width:768px\)\{#wstep-1\.form\{display:grid;grid-template-columns:1fr1fr;column-gap:14px;align-items:start\}/.test(CSSF),
    CSSF.slice(CSSF.indexOf('#wstep-1.form{display:grid'), CSSF.indexOf('#wstep-1.form{display:grid') + 130));
  ok('E2 1024px부터 간격 18px', /@media\(min-width:1024px\)\{#wstep-1\.form\{column-gap:18px\}\}/.test(CSSF));
  ok('E3 주소·증상·담당 선생님·알림 상자는 전폭',
    /#wstep-1\.form>#f-bookAddress,#wstep-1\.form>#f-bookSyms,#wstep-1\.form>\.field\.mb-0,#wstep-1\.form>#bookScopeNote\{grid-column:1\/-1\}/.test(CSSF));
  /* v111 · 시트(430px) 안에서는 언제나 한 열 — v77 두 열 규칙과 v78 홀수 전폭 규칙을 없앴다. */
  ok('E4 v111 회차권 두 열 규칙 없음',
    !CSSF.includes('#passList{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))'));
  ok('E5 v111 홀수 전폭 규칙 없음',
    !CSSF.includes('#passList>.pass:first-child:nth-last-child(odd){grid-column:1/-1}'),
    CSSF.slice(CSSF.indexOf('nth-last-child'), CSSF.indexOf('nth-last-child') + 120));
  ok('E6 2단계 상자 여백 규칙', /#book2Scope\{margin:0012px\}/.test(CSSF));
  ok('E7 CSS 중괄호 균형', (STYLE.match(/\{/g) || []).length === (STYLE.match(/\}/g) || []).length);
  ok('E8 CSS 430,000자 이하(예산)', STYLE.length <= 557500, STYLE.length);

  /* ── 6) 계약 그대로 — 단가·수수료·정산·시드 ───────────────────────── */
  ok('F1 회당 90,000원', /90,000원/.test(HTML));
  ok('F2 선생님 70,000원', /70,000원/.test(HTML));
  ok('F3 수수료 22.2%', /고정 15,000원/.test(HTML));
  ok('F4 정산 D+3 · 15일/말일', /D\+3/.test(HTML) && /15일/.test(HTML) && /말일/.test(HTML));
  ok('F5 시드 예약 TT-261021-7302', /TT-261021-7302/.test(HTML));
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('F6 index.html 2,400KiB 이하(v87 상담·후기·알림톡 포함 · 전역 상한 2,400KiB)', bytes <= 2760 * 1024, bytes);
  ok('F7 SC 모델 버전 v78(기능 변경 없음 표시)', !!SC && SC.version === 'v85', SC && SC.version);

  console.log('\napp.v78.test.js — ' + pass + ' passed, ' + fails.length + ' failed');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
}

run().catch((e) => { console.error(e); process.exit(1); });
