#!/usr/bin/env node
/*
 * 똑똑쌤 v144 — 뮤즈 P0 5건 일괄 수정 (jsdom)
 * 실행: cd tests && /workspace/.tools/node20/bin/node app.v144.test.js
 *
 * 이 스위트가 고정하는 것
 *   · P0-1 레이어 겹침 — 예약 시트 토스트는 시트 위 배경, 스크롤된 본문은 머리 경계에서 페이드,
 *          합계 바는 본문과 발 사이 자기 줄(가림 0 실측: v144_measure.json · 375/390/1280).
 *   · P0-2 예약 데이터 — 주소→방문 지역 파싱, 동의 전에는 완료일을 짓지 않는다(게스트는 시연 계정 동의 상속 0),
 *          결제 버튼은 하단 고정 바 하나(본문 #payBtn 은 비시연 화면에서 숨김, 호출 경로 유지).
 *   · P0-3 게스트 세션 — 비로그인 첫 화면 → 선생님 지원 → 뒤로가기는 데모 계정이 아니라 첫 화면으로.
 *   · P0-4 게스트 상담·문의 — 첫 화면 상담·문의는 로그인 시트가 아니라 고객센터·FAQ 를 로그인 없이 연다.
 *   · P0-5 선생님 로그인 — 첫 화면·로그인 시트에서 기존 선생님이 선생님 화면으로 바로 로그인한다.
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = path.join(__dirname, '..');
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(ROOT, 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const QAGATE = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
const MEASURE_PATH = path.join(ROOT, 'downloads', 'v144-shot', 'v144_measure.json');
const SHOT_DIR = path.join(ROOT, 'downloads', 'v144-shot');

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

/* 가짜 OTP 서버 (v61 과 같은 계약 — 실문자 0) */
const UID = '11111111-2222-3333-4444-555555555555';
function makeFetch(state) {
  return function (url, opts) {
    const u = String(url);
    const method = (opts && opts.method) || 'GET';
    const body = opts && opts.body ? JSON.parse(opts.body) : null;
    state.calls.push({ url: u, method, body });
    const reply = (status, obj) => Promise.resolve({
      ok: status >= 200 && status < 300,
      status,
      text: () => Promise.resolve(obj === undefined ? '' : JSON.stringify(obj))
    });
    if (/\/api\/otp\/send$/.test(u)) {
      state.sentPhone = body && body.phone;
      return reply(200, { ok: true, expires_in: 180, resend_in: 60 });
    }
    if (/\/api\/otp\/verify$/.test(u)) {
      state.verifiedPhone = body && body.phone;
      state.verifiedCode = body && body.code;
      return reply(200, { ok: true, verified: true, token: 'otp_test_token_144', expires_in: 1800, user: { id: UID } });
    }
    return reply(404, { message: 'not mocked: ' + u });
  };
}

function makeDom(o) {
  o = o || {};
  const st = { errors: [], calls: [] };
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) st.errors.push(e.message); });
  vc.on('error', (...a) => st.errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/' + (o.search || '?intro=0&skipTutorial=1'),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(window) {
      window.fetch = makeFetch(st);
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
      if (o.devtools) window.__TT_DEVTOOLS__ = true;
      if (o.seed) Object.keys(o.seed).forEach((k) => window.localStorage.setItem(k, o.seed[k]));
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
  const setSel = (el, v) => { if (!el) return; el.value = v; fire(el, 'change'); };
  const type = (el, v) => { if (!el) return; el.value = v; fire(el, 'input'); };
  const text = (s) => { const e = (typeof s === 'string' ? $(s) : s); return e ? e.textContent.replace(/\s+/g, ' ').trim() : ''; };
  const active = () => { const a = doc.querySelector('.screen.is-active'); return a ? a.id : ''; };
  return { $, $$, click, fire, setSel, type, text, active };
}

(async function main() {
  const MEASURE = fs.existsSync(MEASURE_PATH) ? JSON.parse(fs.readFileSync(MEASURE_PATH, 'utf8')) : null;

  /* ══ A. 버전·예산·불변 ══════════════════════════════════════════ */
  ok('A1 meta v148', /<meta name="app-version" content="v157">/.test(HTML) && /<meta name="app-version" content="v157">/.test(TPL));
  ok('A2 마이페이지 푸터·설정 시트 v147', /id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v157</.test(HTML) && /id="setVer98">똑똑쌤 v157 ·/.test(HTML));
  ok('A3 옛 표기(똑똑쌤 v144) 없음', !/똑똑쌤 v144/.test(HTML) && !/content="v144"/.test(TPL));
  ok('A4 CSS 542,050자(v144 540,469 + v147 규칙 838) · 여유 15,950 · 중괄호 5,723 · @media 184',
    STYLE.length === 542050 && 558000 - STYLE.length === 15950 && STYLE.length <= 558000 &&
    (STYLE.match(/\{/g) || []).length === 5723 && (STYLE.match(/\}/g) || []).length === 5723 && (STYLE.match(/@media/g) || []).length === 184, STYLE.length);
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('A5 index.html 2,760KiB(2,826,240) 이하 · 2,771,992 bytes(여유 16,383)', bytes <= 2760 * 1024 && bytes === 2771992, bytes);
  ok('A6 고객센터 번호 그대로(010 2회 / 031 27회·26줄) · 시크릿 키 0건 · live_gck 1곳',
    (HTML.match(/010-9218-8577/g) || []).length === 2 && (HTML.match(/031-919-8577/g) || []).length === 27 &&
    HTML.split('\n').filter((l) => l.includes('031-919-8577')).length === 26 &&
    !/live_sk_|live_gsk_|service_role|sb_secret_|SOLAPI/.test(HTML) && (HTML.match(/live_gck_/g) || []).length === 1);
  ok('A7 본문 15px 상향 미적용 · 글자 수 선언 1,548 그대로', (STYLE.match(/font-size:/g) || []).length === 1548 && /--fs-13:calc\(13px \* var\(--fs-scale\)\)/.test(STYLE));
  ok('A8 CSS 추가는 전부 v144 주석으로 표시 · 여백 토큰 강제 0', /\/\* v144 · P0-1 예약 시트 레이어/.test(STYLE) && /\/\* v144 · P0-2 결제 버튼 단일화/.test(STYLE));

  /* ══ B. P0-1 레이어 겹침 ════════════════════════════════════════ */
  ok('B1 예약 시트 토스트는 시트 위 배경에(고정 하단 88px 대신) — bookflow101·비시트 상태에서만',
    /body\.bookflow101:not\(\.sheet-open\) \.toast\{top:max\(8px,calc\(\(100vh - max\(72vh,520px\) - 44px\) \/ 2\)\);bottom:auto;transform:translate\(-50%,-6px\)\}/.test(STYLE) &&
    /body\.bookflow101:not\(\.sheet-open\) \.toast\.is-on\{transform:translate\(-50%,0\)\}/.test(STYLE));
  ok('B2 본문은 머리 아래에서 시작 — scroll-padding-top 12 · 맨아래 여백 28 · v148 검은 화면 원인인 스크롤 본문 mask-image 제거(머리 그림자만)',
    /#bookSheet101 \.bsheet101-body\{scroll-padding-top:12px;padding-bottom:28px\}/.test(STYLE) &&
    !/#bookSheet101 \.bsheet101-body\.is-scrolled101\{[^}]*mask-image/.test(STYLE) &&
    /\/\* v148 · 뮤즈 P0/.test(STYLE));
  ok('B3 합계 바는 본문 바로 아래 자기 줄 — margin-top 10 · 스크롤 클래스는 머리·본문에 함께',
    /#bookSheet101 \.book-total\{margin-top:10px\}/.test(STYLE) &&
    /head\.classList\.toggle\('is-scrolled101', top > 1\);\s*body\.classList\.toggle\('is-scrolled101', top > 1\);/.test(HTML));
  ok('B4 머리는 sticky 가 아니다(relative 유지) · 본문·합계·발은 흐름 안(static)',
    /\.bsheet101-head\{[^}]*position:relative/.test(STYLE) && !/\.bsheet101-head\{[^}]*position:sticky/.test(STYLE));
  ok('B5 실측(v144_measure.json) — 375·390·1280 모든 상태에서 가림·겹침 면적 0',
    !!MEASURE && ['375', '390', '1280'].every((t) => {
      const L = MEASURE.checks.p01_layers[t];
      if (!L || L.all_zero !== true) return false;
      return ['step1_open', 'step1_toast', 'step3_top', 'step3_toast', 'step3_scrolled', 'step3_bottom']
        .every((k) => Object.values(L[k]).every((v) => v === 0));
    }), MEASURE && MEASURE.checks.p01_layers);
  ok('B6 실측 — 토스트가 양쪽 상태(1단계·3단계)에서 떠 있고 시트와 간격 ≥ 40px, 합계 바 간격 10 / 발 간격 6',
    !!MEASURE && ['375', '390', '1280'].every((t) => {
      const L = MEASURE.checks.p01_layers[t];
      return L.toastOn_step1 === true && L.toastOn_step3 === true &&
        L.gaps_step1_toast.toast_to_sheet >= 40 && L.gaps_step3_toast.toast_to_sheet >= 40 &&
        L.gaps_step3_top.body_to_total === 10 && L.gaps_step3_top.total_to_foot === 6 && L.gaps_step3_top.head_to_body === 0;
    }), MEASURE && ['375', '390', '1280'].map((t) => MEASURE.checks.p01_layers[t]));
  ok('B7 실측 — 스크롤 시 본문 페이드 클래스가 켜지고, 머리/합계/발 위치는 relative/static 그대로',
    !!MEASURE && ['375', '390', '1280'].every((t) => {
      const L = MEASURE.checks.p01_layers[t];
      return L.scrolledClass_step3 === true && L.headPos === 'relative' && L.totalPos === 'static';
    }));

  /* ══ C. P0-2 예약 데이터 ════════════════════════════════════════ */
  ok('C1 주소→방문 지역 파서 — 시·도 17종 인식 · city/district 사전 대조 · 주소 입력·다음 주소검색(완료 시 input 발행) 모두에 연결',
    /function parseAddrRegion144\(text\)/.test(HTML) && /서울특별시\|서울시\|서울/.test(HTML) && /경기도\|강원특별자치도/.test(HTML) &&
    /function applyAddrRegion144\(text\)/.test(HTML) &&
    /var pr144 = applyAddrRegion144\(bookAddress\.value\);/.test(HTML) &&
    /input\.value = \(addr \+ extra\)\.trim\(\);\s*input\.dispatchEvent\(new Event\('input', \{ bubbles: true \}\)\);/.test(HTML));
  ok('C2 요약·기록은 regionLabel144 — 주소에서 읽은 지역이 있으면 "-" 대신 보여 준다 · 초안에도 저장',
    /\['방문 지역', regionLabel144\(\)\]/.test(HTML) && /function regionLabel144\(\)/.test(HTML) &&
    /addrRegion144: bk\.addrRegion144 \|\| ''/.test(HTML) && /bk\.addrRegion144 = d\.addrRegion144 \|\| ''/.test(HTML));
  ok('C3 동의 기록은 게스트 전용 기억 — 시연 계정의 consent-demo-1 을 물려받지 않는다',
    /var guestConsents144 = \[\];/.test(HTML) &&
    /function consentsOf\(\) \{\s*if \(typeof role !== 'undefined' && role === 'guest'\) return guestConsents144;/.test(HTML) &&
    /if \(role === 'guest'\) \{ guestConsents144\.push\(rec\); \}/.test(HTML) &&
    /guestConsents144 = \[\];\s*consentDraft = null;/.test(HTML));
  ok('C4 consentStamp 는 실제 agreedAt 이 있을 때만 — 지금 시각(nowHM/todayIsoKst)으로 지어내지 않는다',
    /function consentStamp\(c\) \{[\s\S]*?if \(!at\) return '';/.test(HTML) &&
    !/TtModel\.clockOfIso\(at\) \|\| nowHM\(\)/.test(HTML) && !/TtModel\.fmt\.dateFull\(iso\) \|\| TtModel\.todayIsoKst\(\)/.test(HTML));
  ok('C5 결제 버튼 단일화 — 비시연 화면 3단계 본문 #payBtn 숨김 · 하단 바 #bookPayFoot103 하나(호출 경로 유지)',
    /body:not\(\.is-test\) #wstep-3 #payBtn\{display:none\}/.test(STYLE) &&
    /<button class="btn btn-teal" type="button" id="payBtn">/.test(HTML) &&
    /<button class="d3-next" type="button" id="bookPayFoot103" hidden>/.test(HTML) &&
    /if \(!real \|\| real\.disabled\) return;\s*real\.click\(\);/.test(HTML) &&
    /if \(pb\) pb\.style\.display = on \? 'inline-flex' : '';/.test(HTML));
  ok('C6 실측 — 주소 입력 후 방문 지역이 경기 파주시 · 요약도 경기 파주시 · 375/390/1280 동일',
    !!MEASURE && ['375', '390', '1280'].every((t) => {
      const B = MEASURE.checks.p02_booking[t];
      return B && B.summary_region_step3 === '경기 파주시' && /경기 파주시 ·/.test(B.addrLine) && /파주시/.test(B.regionLine);
    }), MEASURE && MEASURE.checks.p02_booking['390']);
  ok('C7 실측 — 동의 전: 칩 "미작성" · 체크 0 · 완료일 0(빈 stamp) / 동의 후: 실제 체크 시점(2026.12.20) 기록',
    !!MEASURE && (function () {
      const B = MEASURE.checks.p02_booking['390'];
      const u = B.consent_unagreed, a = B.consent_agreed;
      return u.chip === '미작성' && u.checked === 0 && u.satisfied.ok === false && u.satisfied.stamp === '' &&
        !/동의 완료 · 2026/.test(u.state) && /필수 3항목이 남았어요/.test(u.state) &&
        a.chip === '동의 완료' && a.satisfied.ok === true && /^2026\./.test(a.satisfied.stamp) && /^2026\./.test(a.line);
    })(), MEASURE && MEASURE.checks.p02_booking['390']);
  ok('C8 실측 — 3단계 결제 버튼은 하단 바 하나(본문 #payBtn 숨김 · 문구 일치)',
    !!MEASURE && ['375', '390', '1280'].every((t) => {
      const P = MEASURE.checks.p02_booking[t].pay_single;
      return P.payBtnVis === false && P.payFootVis === true && P.payFootText === P.payBtnText && !!P.payFootText;
    }), MEASURE && MEASURE.checks.p02_booking['390'].pay_single);

  /* ── C9~C12 jsdom — 게스트 예약 흐름 실동작 ─────────────────── */
  let G = await boot({ devtools: true }); /* v155 · 게스트 예약 흐름은 devtools 검증 모드(프로덕션은 상담 신청만) */
  let g = helpers(G.window, G.doc);
  ok('C9 부팅 오류 0 · 첫 화면(게이트) · 비로그인', G.st.errors.length === 0 && g.$('#entryGate').classList.contains('is-open') && !G.window.localStorage.getItem('ttokttok_signup_v1'), G.st.errors.slice(0, 2));
  g.click(g.$("#entryGate [data-login='demo']"));
  await sleep(450);
  ok('C10 둘러보기(게스트) → 게스트 홈', G.window.__ttokttokRole.role === 'guest' && G.window.localStorage.getItem('ttokttok_signup_v1') === null);
  g.click(g.$("#guestHome [data-book='p1']"));
  await sleep(600);
  ok('C11 비회원 예약 시트 1단계', g.$('#bookSheet101').classList.contains('is-open') && g.text('#bookStepCount').indexOf('1') === 0, g.text('#bookStepCount'));
  /* 주소 입력 → 방문 지역 */
  g.type(g.$('#bookAddress'), '경기도 파주시 와석순환로515번길 10, 111동 4603호');
  await sleep(80);
  ok('C12 주소 입력 → 방문 지역 경기·파주시 자동 선택 · 주소 줄은 도로명 이하(v147 지역명 중복 제거)',
    g.$('#bookProvince').value === '경기' && g.$('#bookDistrict').value === '파주시' &&
    g.text('#bookAddrLine103') === '와석순환로515번길 10, 111동 4603호' &&
    !/경기도 파주시|경기 파주시/.test(g.text('#bookAddrLine103')), [g.$('#bookProvince').value, g.$('#bookDistrict').value, g.text('#bookAddrLine103')]);
  /* 이미 고른 지역 + 동 이름 주소는 덮어쓰지 않는다(v103 경로 유지) */
  g.setSel(g.$('#bookProvince'), '서울');
  await sleep(30);
  g.setSel(g.$('#bookDistrict'), '강남구');
  await sleep(30);
  g.type(g.$('#bookAddress'), '대치동 123-4, 101동 1203호');
  await sleep(60);
  ok('C13 시·도·시군구를 먼저 고른 뒤 동 주소를 적으면 그 지역을 유지', g.$('#bookProvince').value === '서울' && g.$('#bookDistrict').value === '강남구', [g.$('#bookProvince').value, g.$('#bookDistrict').value]);
  /* 다시 파주 주소로 → 3단계 */
  g.type(g.$('#bookAddress'), '경기도 파주시 와석순환로515번길 10, 111동 4603호');
  await sleep(60);
  g.click(g.$('#bookSyms .pick'));
  g.click(g.$('#bookDates .date-chip'));
  await sleep(80);
  const slotBtn = g.$$('#bookSlots button:not([disabled])')[0];
  if (slotBtn) g.click(slotBtn);
  await sleep(80);
  g.click(g.$('#bookNextFoot103'));
  await sleep(220);
  g.click(g.$('#bookNextFoot103'));
  await sleep(400);
  ok('C14 3단계 진입 · 요약 "방문 지역 경기 파주시"(— 아님)',
    g.$('#wstep-3').classList.contains('is-active') && /방문 지역\s*경기 파주시/.test(g.text('#bookSummary').replace(/\s+/g, ' ')), g.text('#bookSummary').replace(/\s+/g, ' ').slice(0, 90));
  ok('C15 게스트 동의 미작성 — 칩 "미작성" · satisfied().stamp 빈 값 · 기록 0',
    g.text('#bookConsentChip') === '미작성' && G.window.__ttokttokConsent.satisfied().ok === false &&
    G.window.__ttokttokConsent.satisfied().stamp === '' && G.window.__ttokttokConsent.records().length === 0,
    JSON.stringify(G.window.__ttokttokConsent.satisfied()));
  g.click(g.$('#bookConsentOpen'));
  await sleep(120);
  ok('C16 동의 시트 — 체크박스 0개 체크 · 완료일 없음 · 남은 필수 3항목 안내',
    g.$('#consentSheet').classList.contains('is-open') && g.$$('#consentList input[type="checkbox"]').filter((c) => c.checked).length === 0 &&
    !/동의 완료 · 2026/.test(g.text('#consentState')) && /필수 3항목이 남았어요/.test(g.text('#consentState')), g.text('#consentState'));
  ['scope', 'emergency', 'cancel'].forEach((k) => { const c = g.$('#consentChk-' + k); c.checked = true; g.fire(c, 'change'); });
  await sleep(40);
  g.click(g.$('#consentAgree'));
  await sleep(150);
  ok('C17 필수 3항목 동의 → 칩 "동의 완료" · 체크 시점(2026.12.01 (화) 10:00) 기록 · 기록 1건',
    g.text('#bookConsentChip') === '동의 완료' && G.window.__ttokttokConsent.satisfied().ok === true &&
    /2026\.12\.01 \(화\) 10:00/.test(G.window.__ttokttokConsent.satisfied().stamp) &&
    G.window.__ttokttokConsent.records().length === 1 && /2026\.12\.01 \(화\) 10:00 동의/.test(g.text('#bookConsentLine')),
    [g.text('#bookConsentChip'), G.window.__ttokttokConsent.satisfied().stamp, g.text('#bookConsentLine')]);
  const accRaw = G.window.localStorage.getItem('ttokttok_account_v3');
  const accCons = accRaw ? (JSON.parse(accRaw).consents || []) : [];
  ok('C18 게스트 동의는 시연 계정에 저장하지 않는다(계정 동의 기록 증가 0)',
    !accCons.some((c) => c && c.userId === 'usr-guest') && accCons.length <= 1, accCons.length);
  ok('C19 결제 버튼 하나 — 하단 바가 보이고(step3) 본문 #payBtn 은 시연 테스트 화면(body.is-test) 밖에서 숨김 규칙',
    g.$('#bookPayFoot103').hidden === false && g.$('#payBtn') && g.$('#bookPayFoot103').textContent.trim() === g.$('#payBtn').textContent.trim() &&
    !G.window.document.body.classList.contains('is-test'),
    [g.$('#bookPayFoot103').hidden, g.text('#bookPayFoot103'), g.text('#payBtn')]);
  let payHits = 0;
  g.$('#payBtn').addEventListener('click', () => { payHits += 1; });
  g.click(g.$('#bookPayFoot103'));
  await sleep(180);
  ok('C20 하단 바 결제 클릭 → #payBtn 경로 한 번(실결제 0: 예약 완료 화면 아님)', payHits === 1 && g.$('#bookingDone').hidden !== false, payHits);
  G.dom.window.close();

  /* 시연 계정(이미 동의된 기록)은 그대로 — v59 계약 유지 */
  let D0 = await boot({ search: '?auth=demo&intro=0&skipTutorial=1', seed: null });
  ok('C21 시연(demo) 계정은 기존 동의 기록(2026.10.21)을 그대로 본다',
    D0.window.__ttokttokConsent.satisfied().ok === true && /2026\.10\.21 \(수\) 10:30/.test(D0.window.__ttokttokConsent.satisfied().stamp),
    D0.window.__ttokttokConsent.satisfied().stamp);
  D0.dom.window.close();

  /* ══ D. P0-3 게스트 → 선생님 지원 → 뒤로가기 ═══════════════════ */
  let E = await boot();
  let e = helpers(E.window, E.doc);
  ok('D1 첫 화면(비로그인) — 게이트 열림 · 가입 기록 없음', e.$('#entryGate').classList.contains('is-open') && E.window.localStorage.getItem('ttokttok_signup_v1') === null);
  e.click(e.$('#gateTeacherLink'));
  await sleep(300);
  ok('D2 선생님 지원 → 게스트로 열림(시연 고객 계정 아님) · 모드 guest · 가입 기록 0',
    e.$('#screen-partner').classList.contains('is-active') && E.window.__ttokttokRole.role === 'guest' &&
    E.window.document.body.classList.contains('mode-guest') && E.window.localStorage.getItem('ttokttok_signup_v1') === null &&
    !e.$('#screen-mypage').classList.contains('is-active') && !e.$('#screen-tp-mypage').classList.contains('is-active'),
    [e.active(), E.window.__ttokttokRole.role]);
  e.click(e.$('[data-partner-back]'));
  await sleep(250);
  ok('D3 지원 화면 뒤로 → 첫 화면(entryGate) 복귀 · 게스트 홈 · 데모 내 정보 아님',
    e.$('#entryGate').classList.contains('is-open') && e.$('#screen-home').classList.contains('is-active') &&
    E.window.__ttokttokRole.role === 'guest' && !e.$('#screen-mypage').classList.contains('is-active') &&
    E.window.localStorage.getItem('ttokttok_signup_v1') === null,
    [e.active(), E.window.__ttokttokRole.role, e.$('#entryGate').classList.contains('is-open')]);
  ok('D4 게스트 화면 목록 — 선생님 지원(partner)·고객센터(cs) 포함(선생님·운영·내 정보는 여전히 잠금)',
    /guest: \{ key: 'guest', label: '미가입 둘러보기', first: 'home', screens: \['home', 'teachers', 'booking', 'product', 'partner', 'cs'\] \}/.test(HTML) &&
    /if \(r === 'therapist' && !teacherAuthorized\(\)\) \{\s*toast\('선생님 계정으로 로그인하면 선생님 화면이 열려요\.'\);\s*r = readSignup\(\) \? 'customer' : 'guest';/.test(HTML));
  ok('D5 첫 화면 지원 링크는 setRole(therapist) 를 부르지 않는다(게스트 유지)',
    (function () {
      const i = HTML.indexOf("if (e.target.closest('#gateTeacherLink'))");
      const blk = i >= 0 ? HTML.slice(i, i + 520) : '';
      return /enterGuest\(\)/.test(blk) && !/setRole\('therapist'\)/.test(blk) && /partnerFrom144 = tFromGate \? 'gate'/.test(blk);
    })());
  ok('D6 비로그인 상품 페이지도 게스트로 고정 · 비로그인 비회원 예약도 게스트로 고정',
    /if \(!readSignup\(\) && role !== 'guest'\) \{ try \{ enterGuest\(\); \} catch \(er\) \{\} \}\s*else if \(role !== 'customer' && role !== 'guest'\)/.test(HTML) &&
    /if \(!readSignup\(\)\) \{ if \(role !== 'guest'\) \{ try \{ enterGuest\(\); \} catch \(e\) \{\} \} \}/.test(HTML));
  /* 지원 완료 화면의 '선생님 모드로 이동'도 게스트를 데모로 보내지 않는다 */
  E.window.__ttokttokRole && e.click(e.$('#entryGate #gateCta'));
  await sleep(120);
  e.click(e.$('#entryGate [data-login="demo"]'));
  await sleep(300);
  ok('D7 게이트로 돌아와 둘러보기를 다시 눌러도 게스트 홈 그대로', E.window.__ttokttokRole.role === 'guest' && e.$('#screen-home').classList.contains('is-active'));
  E.dom.window.close();

  /* ══ E. P0-4 게스트 첫 화면 상담·문의 → 고객센터·FAQ ════════════ */
  let F = await boot();
  let f = helpers(F.window, F.doc);
  f.click(f.$('#g94QuickChat'));
  await sleep(300);
  ok('E1 상담·문의 → 로그인 시트가 아니라 고객센터 화면 · 게스트 · 게이트 닫힘',
    f.$('#screen-cs101').classList.contains('is-active') && F.window.__ttokttokRole.role === 'guest' &&
    !f.$('#gateSheet').classList.contains('is-open') && !f.$('#entryGate').classList.contains('is-open') &&
    !/openGateSheet\('signup'\)/.test((HTML.slice(HTML.indexOf("if (e.target.closest('#g94QuickChat'))"), HTML.indexOf("if (e.target.closest('#g94QuickChat'))") + 420))),
    [f.active(), F.window.__ttokttokRole.role, f.$('#gateSheet').classList.contains('is-open')]);
  ok('E2 고객센터에 카톡 빠른 상담·운영시간·전화번호·1:1 상담·FAQ 가 그대로 있다',
    !!f.$('#screen-cs101 a[href*="pf.kakao.com"]') && /031-919-8577/.test(f.text('#screen-cs101')) &&
    /09:00~18:00/.test(f.text('#screen-cs101')) && !!f.$('#screen-cs101 #mpInquiry') && !!f.$('#screen-cs101 [data-mp-faq]'));
  ok('E3 뒤로가기 라벨은 "돌아가기"(첫 화면에서 온 게스트)',
    f.text('#csBackLabel101') === '돌아가기', f.text('#csBackLabel101'));
  f.click(f.$('#screen-cs101 [data-mp-faq]'));
  await sleep(150);
  ok('E4 로그인 없이 자주 묻는 질문(FAQ) 시트가 열린다', f.$('#faqSheet').classList.contains('is-open'));
  f.click(f.$('#faqSheet [data-faq-close]'));
  await sleep(120);
  f.click(f.$('#csBack101'));
  await sleep(250);
  ok('E5 고객센터 뒤로 → 첫 화면 복귀 · 라벨 "내 정보" 로 원복 · 게스트 유지',
    f.$('#entryGate').classList.contains('is-open') && f.$('#screen-home').classList.contains('is-active') &&
    F.window.__ttokttokRole.role === 'guest' && f.text('#csBackLabel101') === '내 정보',
    [f.active(), f.text('#csBackLabel101'), F.window.__ttokttokRole.role]);
  F.dom.window.close();

  /* ══ F. P0-5 기존 선생님 로그인 ════════════════════════════════ */
  ok('F1 첫 화면 조용한 링크에 "선생님 로그인" 추가(지원 링크 앞) · 좁으면 줄바꿈',
    /<button type="button" id="gateTeacherLogin144">선생님 로그인<\/button><span class="q-dot" aria-hidden="true">·<\/span>\s*<button type="button" id="gateTeacherLink">선생님 지원<\/button>/.test(HTML) &&
    /#entryGate \.g68-quiet\{flex-wrap:wrap;row-gap:0\}/.test(STYLE));
  ok('F2 로그인 시트 1단계에 전환 링크 — 선생님이신가요? 선생님 로그인 / 고객이신가요? 고객으로 로그인',
    /id="suSwitch144"><span id="suSwitchLead144">선생님이신가요\?<\/span> <button class="su-link" type="button" id="sheetTeacherLogin144">선생님 로그인<\/button><\/p>/.test(HTML) &&
    /#suSwitch144\{margin-top:4px;text-align:center\}/.test(STYLE) &&
    /btn\.textContent = SU_INTENT === 'teacher' \? '고객으로 로그인' : '선생님 로그인';/.test(HTML));

  let T = await boot();
  let t = helpers(T.window, T.doc);
  t.click(t.$('#gateTeacherLogin144'));
  await sleep(200);
  ok('F3 첫 화면 "선생님 로그인" → 시트 제목 "선생님 로그인" · 안내·팁·전환 링크가 선생님용',
    t.$('#gateSheet').classList.contains('is-open') && t.text('#gateSheetTitle') === '선생님 로그인' &&
    /선생님 화면/.test(t.text('#gateSheetDesc')) && /방문 요청·일정·정산/.test(t.text('#gateTip')) &&
    t.text('#suSwitchLead144') === '고객이신가요?' && t.text('#sheetTeacherLogin144') === '고객으로 로그인' &&
    t.$('#signupFlow').hidden === false && t.$('#signupFlow [data-su-step="1"]').hidden === false && /선생님/.test(t.text('#suPhoneNote')),
    [t.text('#gateSheetTitle'), t.text('#suSwitchLead144'), t.text('#sheetTeacherLogin144')]);
  t.click(t.$('#sheetTeacherLogin144'));
  await sleep(150);
  ok('F4 시트 안 전환 링크 → 고객 로그인("똑똑쌤 시작하기")으로 되돌아온다',
    t.text('#gateSheetTitle') === '똑똑쌤 시작하기' && t.text('#suSwitchLead144') === '선생님이신가요?' && t.text('#sheetTeacherLogin144') === '선생님 로그인',
    [t.text('#gateSheetTitle'), t.text('#suSwitchLead144')]);
  T.dom.window.close();

  /* F5 — 선생님 로그인 의도로 OTP 신규 → therapist 로 저장·선생님 홈 */
  let T2 = await boot();
  let t2 = helpers(T2.window, T2.doc);
  t2.click(t2.$('#gateTeacherLogin144'));
  await sleep(120);
  t2.type(t2.$('#suPhone'), '01055193534');
  t2.click(t2.$('#suSend'));
  await sleep(90);
  ok('F5a 선생님 로그인 1단계 → OTP 발송 → 2단계', t2.$('#signupFlow [data-su-step="2"]').hidden === false && T2.st.calls.some((c) => /\/api\/otp\/send$/.test(c.url) && c.body.phone === '01055193534'), T2.st.calls.map((c) => c.url).slice(-3));
  const tb = t2.$$('#suCodeBox input');
  t2.type(tb[0], '135790');
  t2.click(t2.$('#suVerify'));
  await sleep(140);
  ok('F5b 처음이면 3단계(이름+동의)', t2.$('#signupFlow [data-su-step="3"]').hidden === false);
  t2.type(t2.$('#suName'), '박서준');
  t2.click(t2.$('#suStart'));
  await sleep(220);
  const sgT = JSON.parse(T2.window.localStorage.getItem('ttokttok_signup_v1') || '{}');
  const lusT = JSON.parse(T2.window.localStorage.getItem('ttokttok_local_users_v1') || '[]');
  ok('F5c 새 선생님 로그인 → role therapist · 가입 역할 therapist · 선생님 홈(tp-home) · 게이트 닫힘',
    T2.window.__ttokttokRole.role === 'therapist' && sgT.role === 'therapist' &&
    t2.$('#screen-tp-home').classList.contains('is-active') && !t2.$('#gateSheet').classList.contains('is-open') &&
    lusT.some((u) => u.role === 'therapist' && String(u.phone).replace(/[^0-9]/g, '') === '01055193534'),
    [T2.window.__ttokttokRole.role, sgT.role, t2.active(), lusT.map((u) => u.role)]);
  T2.dom.window.close();

  /* F6 — 이 기기에 이미 있는 선생님 계정: 이름·동의 없이 바로 선생님 홈 */
  let T3 = await boot({ seed: { ttokttok_local_users_v1: JSON.stringify([{ id: 'usr_t1', auth_uid: 'u1', name: '박서준', role: 'therapist', phone: '010-5519-3534' }]) } });
  let t3 = helpers(T3.window, T3.doc);
  t3.click(t3.$('#gateTeacherLogin144'));
  await sleep(120);
  t3.type(t3.$('#suPhone'), '01055193534');
  t3.click(t3.$('#suSend'));
  await sleep(80);
  const tb3 = t3.$$('#suCodeBox input');
  t3.type(tb3[0], '246810');
  t3.click(t3.$('#suVerify'));
  await sleep(200);
  ok('F6 기존 선생님 계정은 3단계 없이 바로 선생님 홈 · 사용자 행 재생성 0',
    T3.window.__ttokttokRole.role === 'therapist' && t3.$('#screen-tp-home').classList.contains('is-active') &&
    !t3.$('#gateSheet').classList.contains('is-open') &&
    JSON.parse(T3.window.localStorage.getItem('ttokttok_local_users_v1') || '[]').length === 1,
    [T3.window.__ttokttokRole.role, t3.active(), t3.$('#signupFlow [data-su-step="3"]').hidden]);
  T3.dom.window.close();

  /* F7 — 고객 로그인(기존 경로)은 그대로 고객 */
  let T4 = await boot();
  let t4 = helpers(T4.window, T4.doc);
  t4.click(t4.$('#gateSignupLink'));
  await sleep(120);
  t4.type(t4.$('#suPhone'), '01092188577');
  t4.click(t4.$('#suSend'));
  await sleep(80);
  const tb4 = t4.$$('#suCodeBox input');
  t4.type(tb4[0], '111222');
  t4.click(t4.$('#suVerify'));
  await sleep(120);
  t4.type(t4.$('#suName'), '김순자');
  t4.click(t4.$('#suStart'));
  await sleep(220);
  ok('F7 고객 로그인 경로는 그대로 고객 홈 · signup role customer',
    T4.window.__ttokttokRole.role === 'customer' && t4.$('#screen-home').classList.contains('is-active') &&
    JSON.parse(T4.window.localStorage.getItem('ttokttok_signup_v1') || '{}').role === 'customer',
    [T4.window.__ttokttokRole.role, t4.active()]);
  T4.dom.window.close();

  ok('F8 선생님 의도 처리 — suStart therapist 분기 · 카카오는 역할 선택을 건너뛰고 선생님 · 승인된 지원서 번호 보정',
    /SU_INTENT === 'teacher' \? 'therapist' : 'customer'/.test(HTML) &&
    /if \(SU_INTENT === 'teacher'\) \{ kakaoPickRole98\('therapist'\); return; \}/.test(HTML) &&
    /function roleForLogin144\(row\)/.test(HTML) && /roleForLogin144\(row\)/.test(HTML) && /roleForLogin144\(hit\)/.test(HTML));

  /* ══ G. 실측·문서·등록 ══════════════════════════════════════════ */
  ok('G1 qa_gate 에 app.v144.test.js 등록 · app.v143.test.js 유지',
    /"app\.v144\.test\.js"/.test(QAGATE) && /"app\.v143\.test\.js"/.test(QAGATE));
  ok('G2 v144_measure.json — ok true · 오류 0 · 버전 v144',
    !!MEASURE && MEASURE.ok === true && Array.isArray(MEASURE.errors) && MEASURE.errors.length === 0 &&
    MEASURE.checks.budget.version === 'v144' && MEASURE.checks.budget.index_bytes === 2804841 && MEASURE.checks.budget.css_chars === 540469,
    MEASURE && MEASURE.checks.budget);
  ok('G3 실측 — P0-4 고객센터(카톡·전화·운영시간·FAQ·1:1) · FAQ 시트 로그인 없이 열림 · 뒤로 첫 화면',
    !!MEASURE && (function () {
      const P = MEASURE.checks.p03_p04_p05;
      return P.cs_has.kakao && P.cs_has.phone && P.cs_has.hours && P.cs_has.faq && P.cs_has.inquiry && P.faq_open === true &&
        P.chat.csOpen === true && P.chat.role === 'guest' && P.chat.csBack === '돌아가기' && P.chat.demoNameOnScreen === false &&
        P.cs_back.gateOpen === true && P.cs_back.active.indexOf('screen-home') !== -1 && P.cs_back.role === 'guest';
    })(), MEASURE && MEASURE.checks.p03_p04_p05.cs_has);
  ok('G4 실측 — P0-3 지원 화면 게스트(데모 이름 0) → 뒤로 첫 화면 · 게스트 · P0-5 선생님 로그인 시트',
    !!MEASURE && (function () {
      const P = MEASURE.checks.p03_p04_p05;
      return P.teacher_link.active.indexOf('screen-partner') !== -1 && P.teacher_link.role === 'guest' && P.teacher_link.demoNameOnScreen === false &&
        P.teacher_back.gateOpen === true && P.teacher_back.active.indexOf('screen-home') !== -1 && P.teacher_back.role === 'guest' &&
        P.teacher_login.gateSheetOpen === true && P.teacher_login.gateSheetTitle === '선생님 로그인' && P.teacher_login.suSwitch === '고객이신가요? 고객으로 로그인' &&
        P.switch_customer.gateSheetTitle === '똑똑쌤 시작하기' && P.gate.suSwitch === '선생님이신가요? 선생님 로그인';
    })());
  const shots = fs.existsSync(SHOT_DIR) ? fs.readdirSync(SHOT_DIR).filter((f) => /\.png$/.test(f)) : [];
  ok('G5 downloads/v144-shot — 390 핵심 컷(P0-1..P0-5) + 375·1280 컷 (20컷 이상)',
    shots.length >= 20 &&
    ['v144_390_01_gate.png', 'v144_390_02_p04_guest_cs.png', 'v144_390_03_p04_guest_faq.png', 'v144_390_05_p03_partner_guest.png',
      'v144_390_06_p03_back_gate.png', 'v144_390_07_p05_teacher_login.png', 'v144_390_10_p02_addr_region.png',
      'v144_390_11_p01_step1_toast.png', 'v144_390_13_p01_step3_toast.png', 'v144_390_16_p02_consent_unagreed.png',
      'v144_390_17_p02_consent_agreed.png', 'v144_375_01_p01_step1_toast.png', 'v144_1280_01_p01_step1_open.png',
      'v144_1280_04_p01_step3_scrolled.png'].every((f) => fs.existsSync(path.join(SHOT_DIR, f)) && fs.statSync(path.join(SHOT_DIR, f)).size > 1000),
    shots.length);
  const DESIGN = fs.existsSync(path.join(ROOT, 'DESIGN-v144.md')) ? fs.readFileSync(path.join(ROOT, 'DESIGN-v144.md'), 'utf8') : '';
  ok('G6 DESIGN-v144.md — P0 5건 원인·수정·실측(가림 0) · 예산 540,469 / 2,804,841 · 캡처 25컷 기록',
    DESIGN.length > 800 && /P0-1/.test(DESIGN) && /P0-2/.test(DESIGN) && /P0-3/.test(DESIGN) && /P0-4/.test(DESIGN) && /P0-5/.test(DESIGN) &&
    /540,469|540469/.test(DESIGN) && /2,804,841|2804841/.test(DESIGN) && /17,531|17531/.test(DESIGN) &&
    /v144_measure\.json/.test(DESIGN) && /downloads\/v144-shot/.test(DESIGN) && /겹침 0|가림 0/.test(DESIGN), DESIGN.length);

  console.log('\n=== v144 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((x) => console.log(' - ' + x));
    process.exit(1);
  }
})().catch((e) => { console.error(e); process.exit(1); });
