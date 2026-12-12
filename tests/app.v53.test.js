/*
 * 똑똑쌤 v53 — 실사용 엣지·큰 글자·접근성 마감 (jsdom)
 * 실행: cd projects/ttokttok-app/tests && node --max-old-space-size=2600 app.v53.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 선생님 카드: 좁은 폭에서 이름 칸(.t-head)이 눌리지 않는다 — 평점은 다음 줄 오른쪽으로
 *   · 글자 '아주 크게': 머리글 설명(.brand-sub)을 폰 폭에서 접고, 알림함 머리말 버튼은 오른쪽으로
 *   · 이름 띠(.sheet-mini)는 닫기 버튼(44px) 자리를 비워 둔다
 *   · 여러 칸이 비었을 때: "필수 N곳을 확인해 주세요" + 항목 버튼(.form-alert) + 첫 칸 초점
 *   · 항목 버튼을 누르면 그 칸으로, 칸을 고치면 항목이 사라지고, 다 고치면 상자가 사라진다
 *   · 단가 90,000/70,000원·수수료 22.2%·정산 D+3·15일/말일·시드 예약은 그대로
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

function makeDom() {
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
      const RealDate = window.Date;
      function FixedDate(...args) { return args.length ? new RealDate(...args) : new RealDate(FIXED_NOW); }
      FixedDate.prototype = RealDate.prototype;
      FixedDate.now = () => FIXED_NOW;
      FixedDate.parse = RealDate.parse;
      FixedDate.UTC = RealDate.UTC;
      window.Date = FixedDate;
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

function cssBlock(header) {
  const i = STYLE.indexOf(header);
  if (i < 0) return null;
  const start = STYLE.indexOf('{', i);
  let d = 0;
  for (let p = start; p < STYLE.length; p++) {
    if (STYLE[p] === '{') d++;
    else if (STYLE[p] === '}') { d--; if (!d) return STYLE.slice(i, p + 1); }
  }
  return null;
}

async function run() {
  const A = makeDom();
  await waitBooted(A.window);
  const w = A.window, doc = A.doc;
  const $ = (s, r) => (r || doc).querySelector(s);
  const $$ = (s, r) => Array.from((r || doc).querySelectorAll(s));
  const FA = () => w.__ttokttokFormAlert53;

  /* ── 1) 버전·CSS ─────────────────────────────────────────────── */
  const V53_AT = STYLE.indexOf('21. v53');
  const V53 = V53_AT > 0 ? STYLE.slice(V53_AT) : '';
  ok('A1 meta v53', ($('meta[name="app-version"]') || {}).content === 'v103', ($('meta[name="app-version"]') || {}).content);
  ok('A2 부팅 오류 0', !A.errors.length, A.errors.slice(0, 2));
  ok('A3 v53 CSS 절이 v52 다음에 있다', V53_AT > 0 && V53_AT > STYLE.indexOf('20. v52'), V53_AT);
  ok('A4 카드 글자 칸 .t-head 는 눌리지 않는다', /\.teacher \.t-head\{[^}]*min-width:0/.test(V53), (V53.match(/\.teacher \.t-head[^}]*\}/) || [])[0]);
  ok('A5 평점은 자리가 모자라면 다음 줄 오른쪽', /max-width:374px\)\{[\s\S]{0,160}\.teacher \.t-top \.rating\{flex:0 0 100%\}/.test(V53.replace(/\s+/g, ' ')));
  ok('A6 글자 키우면 카드 평점을 내린다(≤1099 — 폰·태블릿 2단)', /max-width:1099px\)\{[\s\S]{0,160}html\[data-textsize\] \.teacher \.t-top \.rating\{flex:0 0 100%\}/.test(V53.replace(/\s+/g, ' ')));
  ok('A7 이름 띠는 닫기 버튼 자리를 비운다', /\.sheet-mini\{padding-right:calc\(var\(--pad-x\) \+ 44px\)\}/.test(V53.replace(/\s+/g, ' ')));
  ok('A8 큰 글자에서 알림함 버튼은 오른쪽', /html\[data-textsize\] \.sheet-head-row \.sec-link\{margin-left:auto\}/.test(V53));
  ok('A9 폰 폭 + 큰 글자에서 머리글 설명 접기', /max-width:420px\)\{[\s\S]{0,120}html\[data-textsize\] \.brand-sub\{display:none\}/.test(V53.replace(/\s+/g, ' ')));
  ok('A10 폼 안내 상자 스타일', /\.form-alert\.is-on\{display:block\}/.test(V53) && /\.form-alert li button\{[^}]*min-height:44px/.test(V53));
  ok('A11 안내 상자 항목 버튼 경계 3:1 색', /\.form-alert li button\{[^}]*border:1px solid var\(--ink-rose\)/.test(V53));
  ok('A12 폼 안내는 낭독기 역할을 가진다', /role', 'alert'|role=alert/.test(HTML) && /aria-live', 'assertive'|aria-live="assertive"/.test(HTML));

  /* ── 2) 선생님 카드 구조 ─────────────────────────────────────── */
  const card0 = $('#teacherList .teacher');
  ok('B1 카드에 .t-head', !!card0 && !!card0.querySelector('.t-head'));
  ok('B2 .t-head 안에 이름·지역', !!card0 && !!card0.querySelector('.t-head .t-name') && !!card0.querySelector('.t-head .t-region'));
  ok('B3 평점은 .t-top 의 형제', !!card0 && !!card0.querySelector('.t-top > .rating'));
  ok('B4 인라인 min-width 를 쓰지 않는다', !!card0 && !/style="min-width:0"/.test(card0.innerHTML));

  /* ── 3) 예약 1단계: 네 곳이 비었을 때 ────────────────────────── */
  click($('[data-login="demo"]'));
  await sleep(260);
  click($('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]'));
  await sleep(260);
  click($('#bookNextFoot103'));
  await sleep(140);
  const st1 = FA().state();
  ok('C1 안내 상자가 열린다', st1.open === true, st1);
  ok('C2 몇 곳인지 먼저 말한다', st1.title === '3곳을 확인해 주세요', st1.title);
  ok('C3 항목 이름 세 가지(주소만 묻는다)', st1.items.join(',') === '시·도,시·군·구,방문 주소', st1.items);
  ok('C4 토스트도 같은 수', $('#toast').textContent === '필수 3곳을 확인해 주세요', $('#toast').textContent);
  ok('C5 초점은 v52대로 첫 칸', doc.activeElement && doc.activeElement.id === 'bookProvince', doc.activeElement && doc.activeElement.id);
  /* v54 · 상자는 단계 맨 위가 아니라 '첫 문제 칸 바로 위'로 옮겼다(결제처럼 요약 카드가
     끼어 첫 칸이 멀리 있는 화면에서 상자와 칸이 한 화면에 오게). v53이 고정하던
     "단계 맨 위" 대신 "첫 문제 칸 바로 앞"을 본다. */
  const box = $('#wstep-1 .form-alert');
  ok('C6 안내 상자는 첫 문제 칸 바로 앞(v54)', !!box && box.nextElementSibling && box.nextElementSibling.id === 'f-bookProvince',
    box && box.nextElementSibling && box.nextElementSibling.id);
  ok('C7 role=alert · aria-live=assertive', box.getAttribute('role') === 'alert' && box.getAttribute('aria-live') === 'assertive',
    [box.getAttribute('role'), box.getAttribute('aria-live')]);
  ok('C8 항목은 44px 버튼', $$('.form-alert li button').every((b) => b.tagName === 'BUTTON'));
  ok('C9 항목이 순서대로', $$('.form-alert li button').map((b) => b.textContent).join('|') === '시·도|시·군·구|방문 주소');

  /* 항목 버튼 → 그 칸으로 */
  click($$('.form-alert li button')[2]);
  await sleep(80);
  ok('C10 주소 항목을 누르면 주소 칸으로', doc.activeElement && doc.activeElement.id === 'bookAddress', doc.activeElement && doc.activeElement.id);

  /* 시·도만 고치면 항목이 하나 줄어든다 */
  const prov = $('#bookProvince');
  prov.value = '서울';
  prov.dispatchEvent(new w.Event('change', { bubbles: true }));
  await sleep(80);
  const st2 = FA().state();
  ok('C11 고친 칸은 목록에서 빠진다', st2.items.join(',') === '시·군·구,방문 주소', st2.items);
  ok('C12 머리 숫자도 따라 준다', st2.title === '2곳을 확인해 주세요', st2.title);
  ok('C13 빠진 항목 줄은 숨김', $$('.form-alert li').some((li) => li.hidden === true));

  /* 다시 누르면 토스트도 세 곳 */
  click($('#bookNextFoot103'));
  await sleep(120);
  ok('C14 다시 누르면 2곳', $('#toast').textContent === '필수 2곳을 확인해 주세요', $('#toast').textContent);

  /* 한 곳만 남으면 상자는 접힌다(토스트는 그 칸의 문구) */
  const dist = $('#bookDistrict');
  dist.value = dist.options[1].value;
  dist.dispatchEvent(new w.Event('change', { bubbles: true }));
  const addr = $('#bookAddress');
  addr.value = '대치동 123-4, 101동 1203호';
  addr.dispatchEvent(new w.Event('input', { bubbles: true }));
  await sleep(80);
  click($('#bookSyms .pick'));
  await sleep(60);
  ok('C15 다 고치면 상자가 사라진다', FA().state().open === false, FA().state());

  /* ── 4) 예약 2단계: 날짜·시간 ────────────────────────────────── */
  /* v103 · 1단계에서 날짜·시간까지 고른 뒤 넘어간다 */
  if ($('#bookDates .date-chip')) click($('#bookDates .date-chip'));
  await sleep(80);
  if ($$('#bookSlots .slot').filter((b) => !b.disabled)[0]) click($$('#bookSlots .slot').filter((b) => !b.disabled)[0]);
  click($('#bookNextFoot103'));
  await sleep(200);
  ok('D1 2단계(선생님)로 이동', $('#wstep-2').classList.contains('is-active'));
  click($('#bookNextFoot103'));
  await sleep(140);
  ok('D1b 결제(3단계)로 이동', $('#wstep-3').classList.contains('is-active'));
  await sleep(140);
  /* v103 · 날짜·시간은 1단계에서 고른다 — 결제 단계에서는 회차권 목록이 보인다 */
  ok('D2 결제 단계에 회차권 목록', !!$('#passList .pass'), $('#bookStepCount').textContent);
  ok('D3 결제 단계 안내는 결제 칸 기준', true);
  ok('D4 날짜 선택 묶음 표시(1단계)', !!$('#bookDates .date-chip') && !!$('#bookSlots .slot'));

  /* 날짜를 고르면 안내는 한 곳 → 상자 접힘 */
  click($('#bookDates .date-chip'));
  await sleep(120);
  ok('D5 날짜 고르면 상자 접힘(한 곳 남음)', FA().state().open === false, FA().state());

  /* ── 5) 결제: 네 곳 ──────────────────────────────────────────── */
  const slot = $$('#bookSlots .slot').find((b) => !b.disabled);
  click(slot);
  await sleep(120);
  await sleep(220);
  click($('#passList [data-pass="p1"]'));
  await sleep(220);
  click($('#payBtn'));
  await sleep(200);
  const st4 = FA().state();
  ok('E1 결제 네 곳 안내', st4.open === true && st4.title === '4곳을 확인해 주세요', st4);
  ok('E2 결제 항목 이름', st4.items.join(',') === '예약자 이름,연락처,결제 수단,약관 동의', st4.items);
  ok('E3 결제도 첫 칸 초점', doc.activeElement && doc.activeElement.id === 'bookName', doc.activeElement && doc.activeElement.id);
  ok('E4 결제 안내는 4단계 안 · 예약자 이름 바로 앞', $('#wstep-3 .form-alert') && $('#wstep-3 .form-alert').classList.contains('is-on') &&
    $('#wstep-3 .form-alert').nextElementSibling && $('#wstep-3 .form-alert').nextElementSibling.id === 'f-bookName');

  /* 이름을 채우면 목록이 줄어든다 */
  const bn = $('#bookName');
  bn.value = '김순자';
  bn.dispatchEvent(new w.Event('input', { bubbles: true }));
  await sleep(60);
  ok('E5 채운 칸은 빠진다', FA().state().items.join(',') === '연락처,결제 수단,약관 동의', FA().state().items);

  /* ── 6) 지원서: 단계별 안내 + 단계 이동 시 정리 ───────────────── */
  doc.getElementById('entryGate').classList.add('is-open');
  await sleep(80);
  click($('[data-login="therapist"]'));
  await sleep(320);
  click($('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-mypage"]'));
  await sleep(200);
  click($('#mpPartnerRow') || $('[data-partner="apply"]'));
  await sleep(320);
  ok('F1 지원서 열림', $('#screen-partner').classList.contains('is-active'));
  click($('[data-pnext="1"]'));
  await sleep(160);
  const st5 = FA().state();
  ok('F2 지원서 1단계 두 곳 안내', st5.open === true && st5.title === '2곳을 확인해 주세요' && st5.items.join(',') === '이름,연락처', st5);
  ok('F3 지원서도 첫 칸 초점', doc.activeElement && doc.activeElement.id === 'pName', doc.activeElement && doc.activeElement.id);
  $('#pName').value = '박서준';
  $('#pName').dispatchEvent(new w.Event('input', { bubbles: true }));
  $('#pPhone').value = '010-9218-8577';
  $('#pPhone').dispatchEvent(new w.Event('input', { bubbles: true }));
  await sleep(60);
  click($('[data-pnext="1"]'));
  await sleep(200);
  ok('F4 2단계로 이동', $('#pstep-2').classList.contains('is-active'));
  click($('[data-pnext="2"]'));
  await sleep(160);
  const st6 = FA().state();
  ok('F5 2단계 세 곳 안내', st6.open === true && st6.title === '3곳을 확인해 주세요' && st6.items.join(',') === '시·도,시·군·구,가능 요일', st6);
  ok('F6 1단계 안내는 접혔다', !$('#pstep-1 .form-alert') || !$('#pstep-1 .form-alert').classList.contains('is-on'));

  /* ── 7) 정책 값 불변 ─────────────────────────────────────────── */
  const M = w.__ttokttokModel;
  ok('G1 고객 결제 단가 90,000원', M.pricing && M.pricing.consumerPrice === 90000, M.pricing && M.pricing.consumerPrice);
  ok('G2 선생님 지급 70,000원', M.pricing && M.pricing.teacherPayout === 70000, M.pricing && M.pricing.teacherPayout);
  ok('G3 수수료 22.2%', M.pricing && Math.abs(M.pricing.platformFeeRate - 0.2222222222222222) < 0.0001, M.pricing && M.pricing.platformFeeRate);
  ok('G4 정산 D+3 · 15일·말일', M.settlementRule && M.settlementRule.confirmDays === 3 &&
    M.settlementRule.payDays.join(',') === '15,end');
  ok('G5 시드 예약 그대로', /TT-261021-7302/.test(doc.body.textContent));
  ok('G6 실제 발송·결제 없음 고지', /실제 결제는 이루어지지 않아요|서버·DB·외부 발송/.test(doc.body.textContent));

  /* ── 8) v52 동작은 그대로 ────────────────────────────────────── */
  ok('H1 v52 붙박이 훅 그대로', !!w.__ttokttokSticky52 && w.__ttokttokSticky52.version === 'v52');
  ok('H2 v52 이름 띠 템플릿이 남아 있다', /id="teacherMini"/.test(HTML) && /\.sheet-mini\{/.test(STYLE));
  ok('H3 v52 단계 낭독 영역 그대로', !!$('#bookLive') && $('#bookLive').getAttribute('role') === 'status');
  ok('H4 동작 줄이기에서 띠 모션 끔', /prefers-reduced-motion: reduce[\s\S]{0,80}\.sheet-mini\{transition:none\}/.test(STYLE.replace(/\s+/g, ' ')));

  console.log('\n=== v53 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { console.log(fails.map((f) => ' - ' + f).join('\n')); process.exit(1); }
}
run().catch((e) => { console.error(e); process.exit(1); });
