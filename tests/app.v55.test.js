/*
 * 똑똑쌤 v55 — 지원서 스크롤 · 전 화면 최종 점검 (jsdom)
 * 실행: cd tests && node --max-old-space-size=2600 app.v55.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 지원서 4단계: 라벨도 안내도 '참고'인 희망 단가가 비었다고 신청을 막지 않는다
 *     (적었을 때만 40,000~150,000원 사이인지 본다) — 안내 상자도 실제로 빈 칸 곁에 선다
 *   · 문서 끝에서 안내 상자가 잘리지 않게 두는 임시 여백(.form-alert-tail)이 생기고, 닫으면 걷힌다
 *   · 카드 메타·지역의 가운뎃점은 앞 어절에 붙는다(줄을 열지 않는다)
 *   · 시트 제목 속 가운뎃점도 같은 규칙(긴급 연락 · 안전 안내가 '· 안전 안내'로 접히지 않는다)
 *   · 안전 연락 행: 밑줄 없음, 전화번호는 끊기지 않는다
 *   · 관리자 예약 큐 버튼은 '아주 크게'에서 2열로 서고, 시트 제목은 닫기 버튼 자리를 비운다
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
const type = (w, el, v) => { if (!el) return; el.value = v; el.dispatchEvent(new w.Event('input', { bubbles: true })); el.dispatchEvent(new w.Event('change', { bubbles: true })); };

async function run() {
  const A = makeDom();
  await waitBooted(A.window);
  const w = A.window, doc = A.doc;
  const $ = (s, r) => (r || doc).querySelector(s);
  const $$ = (s, r) => Array.from((r || doc).querySelectorAll(s));
  const FA = () => w.__ttokttokFormAlert53;

  /* ── 1) 버전·CSS ─────────────────────────────────────────────── */
  const V55_AT = STYLE.indexOf('23. v55');
  const V55 = V55_AT > 0 ? STYLE.slice(V55_AT) : '';
  const flat = V55.replace(/\s+/g, ' ');
  ok('A1 meta v55', ($('meta[name="app-version"]') || {}).content === 'v83', ($('meta[name="app-version"]') || {}).content);
  ok('A2 부팅 오류 0', !A.errors.length, A.errors.slice(0, 2));
  ok('A3 v55 CSS 절이 v54 다음에 있다', V55_AT > 0 && V55_AT > STYLE.indexOf('22. v54'), V55_AT);
  /* v65 · 320px 카드 안쪽이 242px이라 118px 두 칸 + 8px 간격(244px)이 2px 모자라 한 칸으로
     떨어졌다(실브라우저에서 버튼 4개가 한 줄씩). 최소 폭을 110px로 낮춰 2×2가 실제로 선다. */
  ok('A4 관리자 큐 버튼은 아주 크게에서 2열 격자', /max-width:430px\)\{ html\[data-textsize="xl"\] \.admin-actions\{display:grid;grid-template-columns:repeat\(auto-fit,minmax\(110px,1fr\)\)/.test(flat), flat.slice(0, 200));
  ok('A5 lg는 344px 이하에서만 2열', /max-width:344px\)\{ html\[data-textsize="lg"\] \.admin-actions\{display:grid/.test(flat));
  ok('A6 안내 상자 여백(.form-alert-tail)', /\.form-alert-tail\{display:block;height:0;pointer-events:none\}/.test(flat));
  ok('A7 시트 제목은 닫기 버튼 자리를 비운다', /\.sheet-scroll > \.sheet-title\{padding-right:44px\}/.test(flat));
  ok('A8 안전 연락 행 밑줄 없음', /\.list-item\{[^}]*text-decoration:none\}/.test(STYLE.replace(/\s+/g, ' ')));
  ok('A9 안전 연락 행의 .nw는 인라인', /\.li-main b \.nw\{display:inline;white-space:nowrap\}/.test(STYLE.replace(/\s+/g, ' ')));
  /* v75: 게이트가 v68에서 다시 그려져 .gate-tip 말풍선은 화면에 없다(전 상태·8조합 querySelectorAll 0).
     v75가 죽은 규칙을 CSS에서 지웠으므로, 계약을 '그 규칙이 다시 들어오지 않는다'로 바꾼다. */
  ok('A10 게이트 말풍선(.gate-tip) 죽은 규칙도 지웠다', !/\.gate-tip\{[^}]*word-break:keep-all/.test(STYLE.replace(/\s+/g, ' ')));
  ok('A11 방문 카드는 날짜 칩과 상태를 줄바꿈으로 나눈다', /\.schedule-top\{[^}]*flex-wrap:wrap\}/.test(STYLE.replace(/\s+/g, ' ')));
  ok('A12 날짜 칩은 한 줄', /\.daychip\{[^}]*white-space:nowrap\}/.test(STYLE.replace(/\s+/g, ' ')));
  ok('A13 가운뎃점 규칙은 v47 기준(뒤 어절)이 아니라 앞 어절', /\\u00A0\\u00B7 /.test(fs.readFileSync(path.join(__dirname, '..', 'src', 'app.template.html'), 'utf8')));

  /* ── 2) 가운뎃점 — 앞 어절에 붙는다 ─────────────────────────── */
  click($('[data-login="demo"]'));
  await sleep(260);
  click($('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]'));
  await sleep(320);
  const listHtml = $('#teacherList').innerHTML;
  /* v76: 점을 span.dt로 감싼다(줄 끝 점은 감춤). 앞 어절 nbsp 규칙은 그대로. */
  ok('B1 메타의 점은 앞 어절과 붙는다(NBSP + span.dt)', /(&nbsp;|\u00A0)(<span class="dt">)?·/.test(listHtml), $('#teacherList .t-meta') && $('#teacherList .t-meta').innerHTML.slice(0, 60));
  ok('B2 점이 줄을 여는 형태(· + NBSP)는 없다', !/·\u00A0/.test(listHtml));
  ok('B3 지역 줄도 같은 규칙', /(&nbsp;|\u00A0)(<span class="dt">)?·/.test($('#teacherList .t-region').innerHTML), $('#teacherList .t-region').innerHTML.slice(0, 60));
  ok('B4 카드 텍스트는 그대로(박서준·방문)', /박서준/.test($('#teacherList').textContent) && /방문/.test($('#teacherList').textContent));

  /* ── 3) 안전 연락 시트 — 제목 점·밑줄·전화번호 ───────────────── */
  click($('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]'));
  await sleep(260);
  click($('[data-safety-open]'));
  await sleep(200);
  ok('C1 안전 시트가 열린다', $('#safetySheet').classList.contains('is-open'));
  ok('C2 제목의 점은 앞 어절에 붙는다', /\u00A0· /.test($('#safetyTitle').textContent), $('#safetyTitle').textContent);
  ok('C3 안전 연락 3종', $$('#safetyContacts a').length === 3, $$('#safetyContacts a').length);
  const contactB = $$('#safetyContacts .li-main b');
  ok('C4 연락처 행은 이름·번호를 nowrap으로 감싼다', contactB.every((b) => b.querySelectorAll('.nw').length === 2));
  ok('C5 전화번호가 한 덩어리(031-919-8577)', contactB.some((b) => /031-919-8577/.test(b.textContent)));
  ok('C6 점이 줄을 여는 형태는 없다', !/·\u00A0/.test($('#safetyContacts').innerHTML));
  ok('C7 tel 링크 유지', $$('#safetyContacts a').every((a) => /^tel:/.test(a.getAttribute('href') || '')));
  click($('[data-safety-close]'));
  await sleep(120);

  /* ── 4) 지원서 4단계 — 희망 단가는 참고(비워도 통과) ───────────── */
  click($('#mpPartnerRow') || $('[data-partner="apply"]'));
  await sleep(320);
  type(w, $('#pName'), '김현수');
  type(w, $('#pPhone'), '010-9876-5432');
  click($('[data-pnext="1"]'));
  await sleep(200);
  const prov = $('#pProvince'); prov.value = prov.options[1].value;
  prov.dispatchEvent(new w.Event('change', { bubbles: true }));
  await sleep(160);
  click($('#pDistricts .pick'));
  click($('#pDays [data-day]'));
  await sleep(80);
  click($('[data-pnext="2"]'));
  await sleep(200);
  click($('#pLicense [data-license]'));
  type(w, $('#pLicenseNo'), '11-2019-004821');
  const yrs = $('#pYears'); yrs.value = yrs.options[2].value;
  yrs.dispatchEvent(new w.Event('change', { bubbles: true }));
  click($('#pFields [data-field]'));
  await sleep(80);
  click($('[data-pnext="3"]'));
  await sleep(220);
  ok('D1 지원서 4단계가 열린다', $('#pstep-4').classList.contains('is-active'));

  /* 아무것도 안 채우고 제출 → 빈 칸은 서류·약관 둘뿐 */
  click($('#pSubmit'));
  await sleep(220);
  const st4 = FA().state();
  ok('D2 희망 단가가 비어도 필수로 세지 않는다', st4.items.join(',') === '서류 4종,약관 동의', st4.items);
  ok('D3 안내 상자는 서류 칸 바로 앞', $('#pstep-4 .form-alert') && $('#pstep-4 .form-alert').nextElementSibling === $('#f-pDocs'),
    $('#pstep-4 .form-alert') && $('#pstep-4 .form-alert').nextElementSibling && $('#pstep-4 .form-alert').nextElementSibling.id);
  ok('D4 여전히 신청은 막힌다(서류·약관)', $('#partnerDone').hidden === true);

  /* 범위를 벗어난 단가는 그 칸에서 알려 준다 */
  type(w, $('#pRate'), '30000');
  click($('#pSubmit'));
  await sleep(180);
  ok('D5 범위 밖 단가는 희망 단가 칸 오류', $('#f-pRate').classList.contains('is-error'), $('#f-pRate').className);
  ok('D6 그때는 안내 상자에 희망 단가가 뜬다', FA().state().items.indexOf('희망 단가') !== -1, FA().state().items);

  /* 범위 안 단가 → 통과 */
  type(w, $('#pRate'), '72000');
  click($('#pSubmit'));
  await sleep(180);
  ok('D7 범위 안 단가는 통과', !$('#f-pRate').classList.contains('is-error'));

  /* 비운 채 서류·약관만 채우면 신청된다 */
  type(w, $('#pRate'), '');
  $$('#pDocs .doc-row').forEach(click);
  click($('#pAgree'));
  await sleep(100);
  click($('#pSubmit'));
  await sleep(260);
  ok('D8 희망 단가를 비워도 서류·약관이 차면 신청된다', $('#partnerDone').hidden === false,
    $('#partnerDone') && $('#partnerDone').hidden);
  /* v82 · 선생님 수당은 지원자가 입력하지 않고 관리자가 등급으로 부여한다 — '미입력' 대신 등급 안내. */
  ok('D9 접수 요약의 등급 수당 표기', /등급은 서류·교육 확인 뒤/.test($('#partnerDoneSummary').textContent), $('#partnerDoneSummary').textContent.slice(0, 200));
  ok('D10 지급 단가 안내는 그대로(회당 70,000원)', /70,000원/.test($('#partnerDoneSummary').textContent));

  /* ── 5) 안내 상자 여백 — 닫으면 걷힌다 ──────────────────────── */
  ok('E1 v55 훅·상자 함수 유지', FA() && FA().version === 'v55' && typeof FA().show === 'function' && typeof FA().hide === 'function', FA() && FA().version);
  const stepEl = $('#pstep-4');
  FA().show(stepEl, [{ id: 'f-pDocs', label: '서류 4종' }, { id: 'f-pAgree', label: '약관 동의' }]);
  FA().reveal(stepEl);
  await sleep(60);
  ok('E2 문서 끝에서는 임시 여백이 생긴다', !!stepEl.querySelector('.form-alert-tail'), stepEl.querySelector('.form-alert-tail') && stepEl.querySelector('.form-alert-tail').style.height);
  FA().hide(stepEl);
  await sleep(40);
  ok('E3 상자를 닫으면 여백도 걷힌다', !stepEl.querySelector('.form-alert-tail'));

  /* ── 6) 정책 값 불변 ─────────────────────────────────────────── */
  const M = w.__ttokttokModel;
  ok('F1 보호자 결제 단가 90,000원', M.pricing && M.pricing.consumerPrice === 90000, M.pricing && M.pricing.consumerPrice);
  ok('F2 선생님 지급 70,000원', M.pricing && M.pricing.teacherPayout === 70000, M.pricing && M.pricing.teacherPayout);
  ok('F3 수수료 22.2%', M.pricing && Math.abs(M.pricing.platformFeeRate - 0.2222222222222222) < 0.0001, M.pricing && M.pricing.platformFeeRate);
  ok('F4 정산 D+3 · 15일·말일', M.settlementRule && M.settlementRule.confirmDays === 3 &&
    M.settlementRule.payDays.join(',') === '15,end');
  ok('F5 시드 예약 그대로', /TT-261021-7302/.test(doc.body.textContent));
  ok('F6 서버·발송 없음 고지 그대로', /서버·DB·외부 발송/.test(doc.body.textContent));
  ok('F7 앱 오류 0', !A.errors.length, A.errors.slice(0, 2));

  console.log('\n=== v55 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    fails.forEach((f) => console.log('  ✗ ' + f));
    process.exitCode = 1;
  }
}

run().catch((e) => { console.error(e); process.exitCode = 1; });
