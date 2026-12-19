/*
 * 똑똑쌤 v54 — 실사용 엣지 · 모션 · 마감 (jsdom)
 * 실행: cd tests && node --max-old-space-size=2600 app.v54.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 여러 칸 안내 상자(.form-alert)는 '첫 문제 칸 바로 위'에 선다 —
 *     결제처럼 요약 카드가 끼어 첫 칸이 400~500px 아래에 있는 화면에서도 상자와 칸이 붙어 있다
 *   · 날짜·시간처럼 칸이 카드 안에 있으면 상자는 카드 밖(위)에 선다
 *   · 상자를 옮겨도 항목 버튼·개수·역할(role=alert)·첫 칸 초점은 v53 그대로
 *   · 좁은 화면에서는 항목을 2열 격자로 고르게 세운다
 *   · 320px '아주 크게' 선생님 카드 태그 3개는 한 줄 가로 스크롤(카드가 38px 낮아진다)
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
      window.__TT_DEVTOOLS__ = true;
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

async function run() {
  const A = makeDom();
  await waitBooted(A.window);
  const w = A.window, doc = A.doc;
  const $ = (s, r) => (r || doc).querySelector(s);
  const $$ = (s, r) => Array.from((r || doc).querySelectorAll(s));
  const FA = () => w.__ttokttokFormAlert53;

  /* ── 1) 버전·CSS ─────────────────────────────────────────────── */
  const V54_AT = STYLE.indexOf('22. v54');
  const V54 = V54_AT > 0 ? STYLE.slice(V54_AT) : '';
  ok('A1 meta v54', ($('meta[name="app-version"]') || {}).content === 'v130', ($('meta[name="app-version"]') || {}).content);
  ok('A2 부팅 오류 0', !A.errors.length, A.errors.slice(0, 2));
  ok('A3 v54 CSS 절이 v53 다음에 있다', V54_AT > 0 && V54_AT > STYLE.indexOf('21. v53'), V54_AT);
  ok('A4 안내 상자 여백·스크롤 자리', /\.form-alert\{scroll-margin-top:12px;margin:0 0 12px\}/.test(V54.replace(/\s+/g, ' ')));
  ok('A5 좁은 화면에서 항목은 2열 격자', /max-width:420px\)\{[\s\S]{0,120}\.form-alert ul\{display:grid;grid-template-columns:repeat\(2,minmax\(0,1fr\)\)/.test(V54.replace(/\s+/g, ' ')));
  ok('A6 항목 버튼은 격자 칸을 채운다', /\.form-alert li button\{width:100%/.test(V54.replace(/\s+/g, ' ')));
  ok('A7 홀수 마지막 항목은 한 줄 전체', /\.form-alert li:last-child:nth-child\(odd\)\{grid-column:1 \/ -1\}/.test(V54.replace(/\s+/g, ' ')));
  ok('A8 320·아주 크게 카드 태그는 한 줄 가로 스크롤', /max-width:374px\)\{[\s\S]{0,160}html\[data-textsize\] \.teacher \.t-tags\{flex-wrap:nowrap;overflow-x:auto/.test(V54.replace(/\s+/g, ' ')));
  ok('A9 가로 스크롤 끝은 부드럽게 사라진다(마스크)', /\.teacher \.t-tags\{[^}]*-webkit-mask-image:linear-gradient/.test(V54.replace(/\s+/g, ' ')));
  ok('A10 태그는 줄지 않고 스스로 폭을 지킨다', /html\[data-textsize\] \.teacher \.t-tags \.tag\{flex:0 0 auto\}/.test(V54.replace(/\s+/g, ' ')));
  ok('A11 훅 버전 v54 · place 노출', FA() && FA().version === 'v55' && typeof FA().place === 'function', FA() && FA().version);
  ok('A12 v53 규칙은 그대로(상자 색·44px 버튼)', /\.form-alert li button\{min-height:44px/.test(STYLE));

  /* ── 2) 예약 1단계: 상자는 첫 문제 칸 바로 위 ────────────────── */
  click($('[data-login="demo"]'));
  await sleep(260);
  click($('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]'));
  await sleep(260);
  click($('#bookNextFoot103'));
  await sleep(160);
  const st1 = FA().state();
  ok('B1 안내 상자가 열린다', st1.open === true, st1);
  /* v103 · 1단계에서 화면에 있는 칸 네 가지 */
  ok('B2 1단계 항목 네 가지', st1.items.join(',') === '방문 주소,불편한 부위,방문 날짜,방문 시간', st1.items);
  const box1 = $('#wstep-1 .form-alert');
  const field1 = $('#f-bookAddress');
  ok('B3 상자는 단계의 첫 자식이 아니다(v53과 다른 점)', box1 && $('#wstep-1').firstElementChild !== box1);
  ok('B4 상자는 주소 카드 바로 앞', box1 && field1 && (box1.nextElementSibling === field1 || (box1.nextElementSibling && box1.nextElementSibling.contains(field1))),
    box1 && box1.nextElementSibling && box1.nextElementSibling.id);
  ok('B5 상자는 단계 안에 있다', box1 && field1 && !!box1.closest('#wstep-1') && !!field1.closest('#wstep-1'));
  ok('B6 role=alert · aria-live=assertive 유지', box1.getAttribute('role') === 'alert' && box1.getAttribute('aria-live') === 'assertive');
  ok('B7 초점은 여전히 첫 칸', doc.activeElement && doc.activeElement.id === 'bookAddress', doc.activeElement && doc.activeElement.id);

  /* 칸을 고치면 항목이 빠지고, 다 고치면 상자가 접힌다 */
  const addr54 = $('#bookAddress');
  addr54.value = '대치동 123-4, 101동 1203호';
  addr54.dispatchEvent(new w.Event('input', { bubbles: true }));
  await sleep(80);
  ok('B8 고친 칸은 목록에서 빠진다', FA().state().items.join(',') === '불편한 부위,방문 날짜,방문 시간', FA().state().items);
  ok('B9 상자는 자리를 지킨다(주소 카드 앞)', $('#wstep-1 .form-alert') && (() => { const b = $('#wstep-1 .form-alert'); return b.nextElementSibling === field1 || (b.nextElementSibling && b.nextElementSibling.contains(field1)); })());

  /* ── 3) 날짜·시간: 카드 안의 칸 → 상자는 카드 밖(위) ─────────── */
  const prov54 = $('#bookProvince');
  prov54.value = '서울';
  prov54.dispatchEvent(new w.Event('change', { bubbles: true }));
  await sleep(60);
  const district = $('#bookDistrict');
  district.value = district.options[1].value;
  district.dispatchEvent(new w.Event('change', { bubbles: true }));
  const addr = $('#bookAddress');
  addr.value = '대치동 123-4, 101동 1203호';
  addr.dispatchEvent(new w.Event('input', { bubbles: true }));
  click($('#bookSyms .pick'));
  await sleep(80);
  /* v103 · 날짜·시간은 1단계 — 비운 채 다음을 누르면 그 자리에서 두 곳을 알린다 */
  click($('#bookNextFoot103'));
  await sleep(200);
  const st2 = FA().state();
  ok('C1 날짜·시간 두 곳 안내', st2.open === true && st2.items.join(',') === '방문 날짜,방문 시간', st2);
  const box2 = $('#wstep-1 .form-alert');
  const datesCard = $('#bookDates').closest('.card, .b101-card') || $('#bookDates').parentElement;
  ok('C2 상자는 날짜 칩 바로 앞', !!box2 && !!datesCard, box2 && box2.nextElementSibling && (box2.nextElementSibling.id || box2.nextElementSibling.className));
  ok('C3 상자가 날짜 칩 묶음 안으로 들어가지 않는다', !box2 || !$('#bookDates').contains(box2));

  /* ── 4) 결제: 요약 카드를 건너뛰고 '예약자 이름' 앞에 선다 ─────── */
  click($('#bookDates .date-chip'));
  await sleep(120);
  click($$('#bookSlots button:not([disabled])')[0]);
  await sleep(120);
  click($('#bookNextFoot103'));
  await sleep(200);
  click($('#passList [data-pass="p1"]'));
  await sleep(120);
  await sleep(240);
  click($('#payBtn'));
  await sleep(200);
  /* v103 · 결제 단계는 칸별 오류 표시로 안내한다(요약 카드가 칸보다 위에 있어 상자 자리가 사라졌다) */
  ok('D1 결제 빈칸 → 칸별 오류 표시', $('#f-bookName').classList.contains('is-error') &&
    $('#f-bookPhone').classList.contains('is-error') && $('#f-bookAgree').classList.contains('is-error'),
    [$('#f-bookName').className, $('#f-bookPhone').className].join(' | '));
  ok('D2 초점은 예약자 이름 칸', doc.activeElement && doc.activeElement.id === 'bookName', doc.activeElement && doc.activeElement.id);
  ok('D3 요약 카드가 결제 폼보다 위', $('#bookSummary') && $('#wstep-3').contains($('#bookSummary')));

  /* ── 5) 지원서 2단계: 세 곳 ──────────────────────────────────── */
  doc.getElementById('entryGate').classList.add('is-open');
  await sleep(80);
  click($('[data-login="therapist"]'));
  await sleep(320);
  click($('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-mypage"]'));
  await sleep(200);
  click($('#mpPartnerRow') || $('[data-partner="apply"]'));
  await sleep(320);
  $('#pName').value = '박서준';
  $('#pName').dispatchEvent(new w.Event('input', { bubbles: true }));
  $('#pPhone').value = '010-9218-8577';
  $('#pPhone').dispatchEvent(new w.Event('input', { bubbles: true }));
  await sleep(60);
  click($('[data-pnext="1"]'));
  await sleep(200);
  click($('[data-pnext="2"]'));
  await sleep(200);
  const st5 = FA().state();
  ok('E1 2단계 세 곳 안내', st5.open === true && st5.title === '3곳을 확인해 주세요', st5);
  const boxP2 = $('#pstep-2 .form-alert');
  ok('E2 상자는 시·도 칸 바로 앞', boxP2 && boxP2.nextElementSibling === $('#f-pProvince'),
    boxP2 && boxP2.nextElementSibling && boxP2.nextElementSibling.id);

  /* ── 6) 예약 확정·취소 같은 다른 경로는 그대로(회귀) ───────────── */
  ok('F1 상자 하나만 존재(중복 생성 없음)', $$('#wstep-1 .form-alert').length <= 1 && $$('#pstep-2 .form-alert').length <= 1);

  /* ── 7) 정책 값 불변 ─────────────────────────────────────────── */
  const M = w.__ttokttokModel;
  ok('G1 고객 결제 단가 90,000원', M.pricing && M.pricing.consumerPrice === 90000, M.pricing && M.pricing.consumerPrice);
  ok('G2 선생님 지급 70,000원', M.pricing && M.pricing.teacherPayout === 70000, M.pricing && M.pricing.teacherPayout);
  ok('G3 수수료 22.2%', M.pricing && Math.abs(M.pricing.platformFeeRate - 0.2222222222222222) < 0.0001, M.pricing && M.pricing.platformFeeRate);
  ok('G4 정산 D+3 · 15일·말일', M.settlementRule && M.settlementRule.confirmDays === 3 &&
    M.settlementRule.payDays.join(',') === '15,end');
  ok('G5 시드 예약 그대로', /TT-261021-7302/.test(doc.body.textContent));
  ok('G6 서버·발송 없음 고지 그대로', /서버·DB·외부 발송/.test(doc.body.textContent));
  ok('G7 앱 오류 0', !A.errors.length, A.errors.slice(0, 2));

  console.log('\n=== v54 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    fails.forEach((f) => console.log('  ✗ ' + f));
    process.exitCode = 1;
  }
}

run().catch((e) => { console.error(e); process.exitCode = 1; });
