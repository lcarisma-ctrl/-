/*
 * 똑똑쌤 v52 — 실사용 디테일·인터랙션 마감 (jsdom)
 * 실행: cd projects/ttokttok-app/tests && node --max-old-space-size=2600 app.v52.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 폼 오류 → 첫 오류 칸으로 초점이 옮겨간다(예약 1단계·결제·지원서·시작 화면 번호)
 *   · 예약·지원서 단계가 바뀌면 낭독 영역에 "2단계 · 언제 갈까요?"가 남고 초점은 단계 제목에
 *   · 날짜·시간·회차권이 비어 있으면 그 선택 묶음의 첫 항목으로 초점
 *   · 시작 화면에서 번호가 틀리면 역할 선택이 막히고(둘러보기는 통과) 번호 칸으로 초점
 *   · 선생님·지원서 시트에 한 줄 이름 띠(.sheet-mini)가 있고, 알림함 제목 줄은 붙박이(sticky)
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

  /* ── 1) 버전·CSS ─────────────────────────────────────────────── */
  const V52_AT = STYLE.indexOf('20. v52');
  const V52 = V52_AT > 0 ? STYLE.slice(V52_AT) : '';
  ok('A1 meta v52', ($('meta[name="app-version"]') || {}).content === 'v145', ($('meta[name="app-version"]') || {}).content);
  ok('A2 부팅 오류 0', !A.errors.length, A.errors.slice(0, 2));
  ok('A3 v52 CSS 절이 v51 다음에 있다', V52_AT > 0 && V52_AT > STYLE.indexOf('19. v51'), V52_AT);
  ok('A4 이름 띠는 붙박이(sticky)', /\.sheet-mini\{[^}]*position:sticky/.test(V52.replace(/\s+/g, ' ')));
  ok('A5 알림함 제목 줄도 붙박이', /\.sheet-scroll > \.sheet-head-row\{[^}]*position:sticky/.test(V52.replace(/\s+/g, ' ')));
  ok('A6 붙박이 훅 v52', !!w.__ttokttokSticky52 && w.__ttokttokSticky52.version === 'v52' &&
    typeof w.__ttokttokSticky52.state === 'function');
  ok('A7 단계 제목 포커스 테두리 숨김', /\.wstep-title\[tabindex="-1"\]:focus/.test(V52));
  ok('A8 동작 줄이기에서 이름 띠 모션 끔', /prefers-reduced-motion: reduce[\s\S]{0,80}\.sheet-mini\{transition:none\}/.test(V52.replace(/\s+/g, ' ')));

  /* ── 2) 예약 1단계: 오류 → 첫 칸 초점 ─────────────────────────── */
  click($('[data-login="demo"]'));
  await sleep(260);
  click($('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]'));
  await sleep(260);
  click($('#bookNextFoot103'));
  await sleep(120);
  /* v103 · 1단계의 첫 칸은 눈에 보이는 '방문 주소' — 숨은 시·도 칸이 아니라 여기로 초점이 간다 */
  ok('B1 빈 1단계 → 방문 주소로 초점', doc.activeElement && doc.activeElement.id === 'bookAddress',
    doc.activeElement && (doc.activeElement.id || doc.activeElement.className));
  ok('B2 방문 주소 aria-invalid', $('#bookAddress').getAttribute('aria-invalid') === 'true',
    $('#bookAddress').getAttribute('aria-invalid'));
  ok('B3 오류 문구 연결', ($('#bookAddress').getAttribute('aria-describedby') || '').indexOf('bookAddress') !== -1,
    $('#bookAddress').getAttribute('aria-describedby'));
  /* v53: 여러 칸이 비면 토스트는 '몇 곳'을 먼저 말한다(항목 목록은 단계 위 안내 상자) */
  /* v103 · 1단계 빈 칸은 방문 주소·불편한 부위·방문 날짜·방문 시간 네 곳 */
  ok('B4 토스트는 몇 곳인지 먼저 말한다', /필수 4곳을 확인해 주세요/.test($('#toast').textContent), $('#toast').textContent);

  /* 주소를 채우고 다시 → 다음 빈 칸(불편한 부위)으로 */
  const addr52 = $('#bookAddress');
  addr52.value = '대치동 123-4, 101동 1203호';
  addr52.dispatchEvent(new w.Event('input', { bubbles: true }));
  const prov = $('#bookProvince');
  prov.value = '서울';
  prov.dispatchEvent(new w.Event('change', { bubbles: true }));
  await sleep(80);
  click($('#bookNextFoot103'));
  await sleep(120);
  ok('B5 다음 빈 칸(불편한 부위)으로 간다',
    doc.activeElement && (doc.activeElement.id === 'bookSyms' || doc.activeElement.closest('#bookSyms')),
    doc.activeElement && (doc.activeElement.id || doc.activeElement.className));

  /* ── 3) 단계 전환: 낭독 + 제목 초점 ──────────────────────────── */
  const dist = $('#bookDistrict');
  dist.value = dist.options[1].value;
  dist.dispatchEvent(new w.Event('change', { bubbles: true }));
  const addr = $('#bookAddress');
  addr.value = '대치동 123-4, 101동 1203호';
  addr.dispatchEvent(new w.Event('input', { bubbles: true }));
  click($('#bookSyms .pick'));
  await sleep(80);
  /* v103 · 1단계에서 날짜·시간까지 골라야 넘어간다 */
  if ($('#bookDates .date-chip')) click($('#bookDates .date-chip'));
  await sleep(80);
  if ($$('#bookSlots .slot').filter((b) => !b.disabled)[0]) click($$('#bookSlots .slot').filter((b) => !b.disabled)[0]);
  click($('#bookNextFoot103'));
  await sleep(180);
  ok('C1 2단계로 이동', $('#wstep-2').classList.contains('is-active'));
  ok('C2 초점은 새 단계 제목', doc.activeElement && /wstep-title/.test(doc.activeElement.className),
    doc.activeElement && doc.activeElement.className);
  ok('C3 제목에 tabindex=-1', $('#wstep-2 .wstep-title').getAttribute('tabindex') === '-1');
  ok('C4 낭독 문구', /2단계 · /.test($('#bookLive').textContent), $('#bookLive').textContent);
  ok('C5 진행률 aria-valuenow', $('#bkProgBar').getAttribute('aria-valuenow') === '2');

  /* 2단계(증상·선생님) 통과 → 3단계에서 빈 날짜 → 날짜 칩으로 */
  click($('#bookNextFoot103'));
  await sleep(120);
  ok('C5b 결제(3단계)로 이동', $('#wstep-3').classList.contains('is-active'));
  await sleep(120);
  /* v103 · 날짜·시간은 1단계에서 고른다 — 결제 단계에는 회차권 목록이 있다 */
  ok('C6 결제 단계에 회차권 목록', !!$('#passList .pass') && $('#bookStepCount').textContent.indexOf('3') !== -1,
    $('#bookStepCount').textContent);

  /* ── 4) 결제: 빈 이름·연락처 → 이름 칸 ─────────────────────────── */
  click($('#payBtn'));
  await sleep(160);
  ok('D1 결제 빈칸 → 예약자 이름으로 초점', doc.activeElement && doc.activeElement.id === 'bookName',
    doc.activeElement && (doc.activeElement.id || doc.activeElement.className));
  ok('D2 이름 aria-invalid', $('#bookName').getAttribute('aria-invalid') === 'true');
  ok('D3 연락처도 표시', $('#f-bookPhone').classList.contains('is-error') && $('#bookPhone').getAttribute('aria-invalid') === 'true');
  ok('D4 동의도 표시', $('#f-bookAgree').classList.contains('is-error'));

  /* ── 5) 지원서: 오류 초점 + 단계 낭독 ─────────────────────────── */
  doc.getElementById('entryGate').classList.add('is-open');
  await sleep(80);
  click($('[data-login="therapist"]'));
  await sleep(320);
  click($('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-mypage"]'));
  await sleep(200);
  click($('#mpPartnerRow') || $('[data-partner="apply"]'));
  await sleep(320);
  ok('E1 지원서 1단계 열림', $('#screen-partner').classList.contains('is-active'));
  click($('[data-pnext="1"]'));
  await sleep(140);
  ok('E2 지원서 빈칸 → 이름으로 초점', doc.activeElement && doc.activeElement.id === 'pName',
    doc.activeElement && (doc.activeElement.id || doc.activeElement.className));
  ok('E3 지원서 이름 aria-invalid', $('#pName').getAttribute('aria-invalid') === 'true');
  /* 이름·연락처를 채우고 다음 → 단계 낭독 */
  $('#pName').value = '박서준';
  $('#pName').dispatchEvent(new w.Event('input', { bubbles: true }));
  $('#pPhone').value = '010-9218-8577';
  $('#pPhone').dispatchEvent(new w.Event('input', { bubbles: true }));
  await sleep(60);
  click($('[data-pnext="1"]'));
  await sleep(160);
  ok('E4 지원서 2단계 이동', $('#pstep-2').classList.contains('is-active'));
  ok('E5 지원서 단계 낭독', $('#partnerLive').textContent.indexOf('2단계') === 0, $('#partnerLive').textContent);
  ok('E6 지원서 제목 초점', doc.activeElement && /wstep-title/.test(doc.activeElement.className),
    doc.activeElement && doc.activeElement.className);

  /* ── 6) 시작 화면 번호 검증 ───────────────────────────────────── */
  doc.getElementById('entryGate').classList.add('is-open');
  await sleep(60);
  click($('#gateCta'));
  await sleep(160);
  const gp = $('#gatePhone');
  gp.value = '123';
  gp.dispatchEvent(new w.Event('input', { bubbles: true }));
  await sleep(60);
  click($('#gateRoles [data-login="customer"]') || $('[data-login="customer"]'));
  await sleep(160);
  ok('F1 번호가 틀리면 들어가지 않는다', $('#gateSheet').classList.contains('is-open'));
  ok('F2 번호 칸으로 초점', doc.activeElement && doc.activeElement.id === 'gatePhone',
    doc.activeElement && (doc.activeElement.id || doc.activeElement.className));
  ok('F3 오류 표시', $('.gate-phone').classList.contains('is-error') && gp.getAttribute('aria-invalid') === 'true');
  ok('F4 오류 문구 연결', gp.getAttribute('aria-describedby') === 'gatePhoneErr');
  gp.value = '010-9218-8577';
  gp.dispatchEvent(new w.Event('input', { bubbles: true }));
  await sleep(40);
  click($('[data-login="customer"]'));
  await sleep(200);
  ok('F5 고친 번호는 통과', !$('#gateSheet').classList.contains('is-open'));
  /* 둘러보기는 번호가 비어도 통과(번호를 받지 않는 길) */
  doc.getElementById('entryGate').classList.add('is-open');
  await sleep(40);
  click($('#gateCta'));
  await sleep(120);
  gp.value = '';
  gp.dispatchEvent(new w.Event('input', { bubbles: true }));
  click($('[data-login="demo"]'));
  await sleep(160);
  ok('F6 둘러보기는 번호 없이 통과', !$('#gateSheet').classList.contains('is-open'));

  /* ── 7) 선생님 시트 이름 띠 ───────────────────────────────────── */
  click($('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]'));
  await sleep(320);
  const opener = $('#teacherList .t-open');
  ok('G1 선생님 카드 열기 버튼', !!opener);
  click(opener);
  await sleep(320);
  const mini = $('#teacherSheetBody .sheet-mini');
  ok('G2 선생님 시트에 이름 띠', !!mini && !!mini.querySelector('b') && mini.querySelector('b').textContent.trim().length > 0,
    mini && mini.textContent);
  ok('G3 이름 띠는 낭독에서 제외(aria-hidden)', mini && mini.getAttribute('aria-hidden') === 'true');
  ok('G4 이름 띠와 머리가 같은 이름', mini && $('#sheetName') &&
    $('#sheetName').textContent.indexOf(mini.querySelector('b').textContent.trim()) === 0,
    mini && $('#sheetName') && [$('#sheetName').textContent, mini.querySelector('b').textContent]);
  ok('G5 처음에는 숨김(is-on 없음)', mini && !mini.classList.contains('is-on'));
  ok('G6 붙박이 훅 상태', w.__ttokttokSticky52.state().sheet === 'teacherSheet',
    w.__ttokttokSticky52.state());

  /* ── 8) 관리자 지원서 시트 이름 띠 ────────────────────────────── */
  doc.getElementById('entryGate').classList.add('is-open');
  await sleep(60);
  click($('[data-login="admin"]'));
  await sleep(420);
  const appOpen = $('[data-app-open]');
  ok('H1 관리자 지원서 카드', !!appOpen);
  click(appOpen);
  await sleep(300);
  const amini = $('#appSheetBody .sheet-mini');
  ok('H2 지원서 시트에 이름 띠', !!amini && !!amini.querySelector('b') && amini.querySelector('b').textContent.trim().length > 0,
    amini && amini.textContent);
  ok('H3 지원서 이름 띠 aria-hidden', amini && amini.getAttribute('aria-hidden') === 'true');
  ok('H4 지원서 시트 열림', $('#appSheet').classList.contains('is-open'));

  /* ── 9) 알림함 제목 줄 붙박이 클래스 경로 ─────────────────────── */
  click($('[data-app-close]'));
  await sleep(160);
  doc.getElementById('entryGate').classList.add('is-open');
  await sleep(60);
  click($('[data-login="customer"]'));
  await sleep(260);
  click($('#btnNotif'));
  await sleep(260);
  const nrow = $('#notifSheet .sheet-head-row');
  ok('I1 알림함 제목 줄이 스크롤 영역의 첫 머리', nrow && nrow.parentElement && nrow.parentElement.classList.contains('sheet-scroll'));
  ok('I2 열자마자 선 없음', nrow && !nrow.classList.contains('is-stuck'));

  /* ── 10) 정책 값 불변 ─────────────────────────────────────────── */
  const M = w.__ttokttokModel;
  ok('J1 고객 결제 단가 90,000원', M.pricing && M.pricing.consumerPrice === 90000, M.pricing && M.pricing.consumerPrice);
  ok('J2 선생님 지급 70,000원', M.pricing && M.pricing.teacherPayout === 70000, M.pricing && M.pricing.teacherPayout);
  ok('J3 수수료 22.2%', M.pricing && Math.abs(M.pricing.platformFeeRate - 0.2222222222222222) < 0.0001, M.pricing && M.pricing.platformFeeRate);
  ok('J4 정산 D+3 · 15일·말일', M.settlementRule && M.settlementRule.confirmDays === 3 &&
    M.settlementRule.payDays.join(',') === '15,end');
  ok('J5 시드 예약 그대로', /TT-261021-7302/.test(doc.body.textContent));
  ok('J6 거래·서버 연결 없음 고지', /실제 결제는 이루어지지 않아요|서버·DB·외부 발송/.test(doc.body.textContent));

  console.log('\n=== v52 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { console.log(fails.map((f) => ' - ' + f).join('\n')); process.exit(1); }
}
run().catch((e) => { console.error(e); process.exit(1); });
