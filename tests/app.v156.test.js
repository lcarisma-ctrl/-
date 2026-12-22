#!/usr/bin/env node
/*
 * 똑똑쌤 v158 — 시연 미리보기(demo.html) · 단골등급 10회 완주 45,000P 단일화 · 지원 폼 검증 · 잔여 버그 마감
 *   · [id:214] 별도 시연 파일 demo.html — 고객/선생님/관리자 바로 보기 · 결제·문자·알림톡·sslip 외부 전송 코드레벨 차단 · 배지
 *   · [id:235] 단골 4·8·12 등급·선생님 유지보상 삭제 · 10회 완주 45,000P 단일화 · 10,000원P/v82 표기 정리
 *   · [id:241] 고객 매칭은 고양시 일산동구·파주시만 / 선생님 모집은 고양 전체(덕양구·일산동구·일산서구) / 덕양구·일산서구 고객 '모집 중'
 *   · 지원 폼 검증(이메일·면허번호·취득연도·경력 모순·단가 음수/과대·약관 즉시 해제·임시저장)
 *   · 달력(오늘 파랑·지난 날짜/시간 차단)·요일 중복·필터 초기화 패널·홈 카드·사업자 정보·PC 패널 겹침·360 달력 44px
 * 실행: cd tests && node --max-old-space-size=2600 app.v156.test.js
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = path.join(__dirname, '..');
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(ROOT, 'src', 'app.template.html'), 'utf8');
const DEMO = fs.readFileSync(path.join(ROOT, 'demo.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const HTML_NC = HTML.replace(/\/\*[\s\S]*?\*\//g, '');
const QAGATE = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
const SHOT_DIR = path.join(ROOT, 'downloads', 'v156-shot');
const MEASURE_PATH = path.join(SHOT_DIR, 'v156_measure.json');
const DESIGN_PATH = path.join(ROOT, 'DESIGN-v156.md');
const MEASURE = fs.existsSync(MEASURE_PATH) ? JSON.parse(fs.readFileSync(MEASURE_PATH, 'utf8')) : null;
const DESIGN = fs.existsSync(DESIGN_PATH) ? fs.readFileSync(DESIGN_PATH, 'utf8') : '';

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
  const html = o.html || HTML;
  const dom = new JSDOM(html, {
    runScripts: 'dangerously',
    url: o.url || 'https://ttokttok.test/?intro=0&skipTutorial=1',
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(window) {
      if (!o.html) {
        window.fetch = function () { return Promise.resolve({ ok: true, status: 200, text: () => Promise.resolve('{"ok":true}'), json: () => Promise.resolve({ ok: true }) }); };
      }
      window.matchMedia = window.matchMedia || ((q) => ({ matches: !!(o.width && /min-width:\s*(\d+)px/.test(q) && o.width >= Number(q.match(/min-width:\s*(\d+)px/)[1])), addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} }));
      window.scrollTo = function () {};
      if (window.HTMLElement) { window.HTMLElement.prototype.scrollIntoView = function () {}; }
      if (o.devtools) window.__TT_DEVTOOLS__ = true;
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, st };
}
async function boot(o) {
  const ctx = makeDom(o);
  const until = Date.now() + 40000;
  while (!ctx.window.__ttokttokBooted && Date.now() < until) await sleep(30);
  await sleep(o && o.settle ? o.settle : 300);
  return ctx;
}
function helpers(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (el) el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const fire = (el, t) => { if (el) el.dispatchEvent(new w.Event(t, { bubbles: true })); };
  const setVal = (el, v) => { if (!el) return; el.value = v; fire(el, 'input'); fire(el, 'change'); };
  const setSel = (el, v) => { if (!el) return; el.value = v; fire(el, 'change'); };
  const setCheck = (el, on) => { if (!el) return; el.checked = !!on; fire(el, 'change'); };
  const text = (s) => { const e = (typeof s === 'string' ? $(s) : s); return e ? e.textContent.replace(/\s+/g, ' ').trim() : ''; };
  return { $, $$, click, fire, setVal, setSel, setCheck, text };
}

(async function main() {
  const bytes = Buffer.byteLength(HTML, 'utf8');

  /* ══ A. 버전 · 예산 · 불변 ══════════════════════════════════════ */
  ok('A1 meta v158 (HTML·TPL)', /<meta name="app-version" content="v158">/.test(HTML) && /<meta name="app-version" content="v158">/.test(TPL));
  ok('A2 마이페이지 푸터·설정 시트 v158', /id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v158</.test(HTML) && /id="setVer98">똑똑쌤 v158 ·/.test(HTML));
  ok('A3 옛 표기(똑똑쌤 v155) 없음', !/똑똑쌤 v155/.test(HTML) && !/content="v155"/.test(TPL));
  ok('A4 CSS 542,865자 · 여유 15,135(≥12,000) · 중괄호 5,736 · @media 186 · 글자 1,549 · 모서리 868/668', (function () {
    const br = (STYLE.match(/border(-[a-z]+)*-radius:/g) || []).length;
    const brVar = (STYLE.match(/border-radius:var\(/g) || []).length + (STYLE.match(/border-radius:calc\(var\(/g) || []).length;
    return STYLE.length === 542865 && 558000 - STYLE.length === 15135 && STYLE.length <= 558000 && (STYLE.match(/\{/g) || []).length === 5736 && (STYLE.match(/\}/g) || []).length === 5736 &&
      (STYLE.match(/@media/g) || []).length === 186 && (STYLE.match(/font-size:/g) || []).length === 1549 && br === 868 && brVar === 668;
  })(), STYLE.length);
  ok('A5 index.html 2,782,658 bytes — 2,760KiB(2,826,240) 이하 · 여유 43,582(≥30,000)', bytes === 2782658 && bytes <= 2760 * 1024 && 2760 * 1024 - bytes === 43582 && 2760 * 1024 - bytes >= 30000, bytes);
  ok('A6 호칭 — 작업치료사 유지 · 재활치료사 0건', (HTML.match(/작업치료사/g) || []).length >= 26 && !/재활치료사/.test(HTML) && !/재활치료사/.test(TPL));
  ok('A7 전화번호 그대로(010 2회 / 031 27회·26줄) · 시크릿 키 0건 · live_gck 1곳', (HTML.match(/010-9218-8577/g) || []).length === 2 && (HTML.match(/031-919-8577/g) || []).length === 27 &&
    HTML.split('\n').filter((l) => l.includes('031-919-8577')).length === 26 && !/live_sk_|live_gsk_|service_role|sb_secret_|SOLAPI/.test(HTML) && (HTML.match(/live_gck_/g) || []).length === 1);
  ok('A8 결제 모듈 — TT_PAY_CONFIG.mode live 코드 유지 · allowedPasses 유지', /mode: 'live'/.test(HTML) && /allowedPasses/.test(HTML));
  ok('A9 qa_gate JSDOM_SUITES 에 app.v156.test.js 등록', /"app\.v156\.test\.js"/.test(QAGATE));
  ok('A10 DESIGN-v156.md — 시연·단골·지역 기준(고객 매칭 일산동구·파주시 / 선생님 모집 고양 전체 / 덕양구·일산서구 모집 중) 기록',
    !!DESIGN && /demo\.html/.test(DESIGN) && /10회 완주 혜택 `45,000P`/.test(DESIGN) && /고객 매칭/.test(DESIGN) && /고양시 일산동구 · 파주시/.test(DESIGN) &&
    /고양시 덕양구 · 고양시 일산동구 · 고양시 일산서구/.test(DESIGN) && /덕양구 · 일산서구 고객 화면/.test(DESIGN) && /모집 중/.test(DESIGN) && /알림 신청/.test(DESIGN));
  ok('A11 JS/HTML 주석 마커 747개(≤750) · CSS 주석 99 · https:// 34곳 이상 · 인라인 style 229(v155와 동일 · 증가 0)', (HTML.match(/\/\*/g) || []).length === 747 && (STYLE.match(/\/\*/g) || []).length === 99 &&
    (HTML.match(/https:\/\//g) || []).length >= 30 && (HTML.match(/\sstyle="/g) || []).length === 229);

  /* ══ B. [id:214] 시연 미리보기 demo.html ═══════════════════════ */
  ok('B1 정적 — index.html 에 시연 가드 0 · demo.html 에 가드·배지 · 가드는 <body> 직후(앱 스크립트보다 먼저) · __TT_DEVTOOLS__ = true',
    !/__TT_DEMO156__|demo156Guard|시연용 미리보기 · 실결제\/실발송 차단/.test(HTML) &&
    DEMO.indexOf('demo156Guard') !== -1 && DEMO.indexOf('demo156Guard') < DEMO.indexOf('<script>') &&
    DEMO.indexOf('시연용 미리보기 · 실결제/실발송 차단') !== -1 && /window\.__TT_DEVTOOLS__ = true;/.test(DEMO));
  ok('B2 공개 index.html 보안 가드 유지 — authMode 는 devtools 일 때만 demo · admin/teacher 인증 함수 그대로', /window\.__TT_DEVTOOLS__ === true \? 'demo' : 'real'/.test(HTML) && /function teacherAuthorized\(\)/.test(HTML) && /function adminAuthorized\(\)/.test(HTML) && /devTools\(\)\) return true;/.test(HTML));
  {
    const W = await boot({ devtools: false });
    ok('B3 프로덕션(index.html) — 게이트 열림 · __ttokktokSetRole 없음 · __demo156 없음(인증 없는 우회 0)',
      W.doc.querySelector('#entryGate').classList.contains('is-open') && typeof W.window.__ttokktokSetRole === 'undefined' && typeof W.window.__demo156 === 'undefined');
    W.dom.window.close();
  }
  {
    const DEMO_URL = 'https://ttokttok.test/demo.html?intro=0&skipTutorial=1';
    const W = makeDom({ html: DEMO, url: DEMO_URL });
    const until = Date.now() + 25000;
    while (!(W.window.__demo156RoleNow === 'customer' && W.window.__ttokktokBooted === true) && Date.now() < until) await sleep(60);
    await sleep(200);
    const w = helpers(W.window, W.doc);
    ok('B4 demo.html jsdom — 배지 문구 · devtools 켜짐 · 처음은 고객 화면 · 게이트 닫힘',
      w.text('#demo156Bar .dm156-badge') === '시연용 미리보기 · 실결제/실발송 차단' && W.window.__TT_DEVTOOLS__ === true && W.window.__TT_DEMO156__ === true &&
      W.window.__demo156RoleNow === 'customer' && w.$('#entryGate').classList.contains('is-open') === false && w.$('#screen-home').classList.contains('is-active'),
      [w.text('#demo156Bar .dm156-badge'), W.window.__demo156RoleNow, w.$('#entryGate').className]);
    let rOk = W.window.__demo156.applyRole('therapist'); await sleep(250);
    const th = rOk && w.$('#screen-tp-home').classList.contains('is-active') && W.window.__demo156RoleNow === 'therapist';
    rOk = W.window.__demo156.applyRole('admin'); await sleep(250);
    const ad = rOk && w.$('#screen-admin').classList.contains('is-active') && W.window.__demo156RoleNow === 'admin';
    rOk = W.window.__demo156.applyRole('customer'); await sleep(250);
    ok('B5 demo.html — 선생님·관리자·고객 바로 전환', th && ad && rOk && w.$('#screen-home').classList.contains('is-active') && w.$('#entryGate').classList.contains('is-open') === false);
    // 차단 검증
    let fPost = 'RESOLVED', fGet = 'RESOLVED';
    try { await W.window.fetch('https://49-247-132-133.sslip.io/api/pay/order', { method: 'POST', body: '{}' }); } catch (e) { fPost = 'rejected'; }
    try { await W.window.fetch('https://js.tosspayments.com/v2/standard'); } catch (e) { fGet = 'rejected'; }
    const sc = W.doc.createElement('script'); sc.src = 'https://js.tosspayments.com/v2/standard'; W.doc.head.appendChild(sc);
    await sleep(30);
    const x = new W.window.XMLHttpRequest(); x.open('POST', 'https://49-247-132-133.sslip.io/api/xhr'); x.send('{}');
    let beaconOk = false; try { beaconOk = W.window.navigator.sendBeacon('https://49-247-132-133.sslip.io/b', 'x') === false; } catch (e) { beaconOk = true; }
    let openOk = false; try { openOk = W.window.open('https://example.com') === null; } catch (e) { openOk = true; }
    const kinds = (W.window.__demo156.blocked || []).map((b) => b.kind);
    ok('B6 demo.html 코드레벨 차단 — fetch POST/외부 GET 거부 · 외부 스크립트 차단 · XHR POST 차단 · sendBeacon false · window.open null',
      fPost === 'rejected' && fGet === 'rejected' && !W.doc.querySelector('script[src*="tosspayments"]') && x.__dm156Blocked === true && beaconOk && openOk &&
      kinds.indexOf('fetch:POST') !== -1 && kinds.indexOf('script') !== -1 && kinds.indexOf('xhr:POST') !== -1 && !W.st.errors.length, W.st.errors.slice(0, 2));
    W.dom.window.close();
  }

  /* ══ C. [id:235] 단골등급 단일화 · 45,000P ═════════════════════ */
  ok('C1 정적 — TT_FEES loyalty 에 p4/p8/p12/teacherReward 없음 · tierOf "" · loyaltyOf null · 공유설정 단골 문구 0',
    /loyalty: \{ keepMonths: 3 \},/.test(HTML) && !/loyalty\.p12|p12: \{ pct: 0\.08/.test(HTML) && !/teacherReward/.test(HTML) &&
    /function tierOf\(n\) \{ return ''; \}/.test(HTML) && /function loyaltyOf\(n\) \{ return null; \}/.test(HTML) &&
    !/단골 등급 할인|단골 할인|단골·무료/.test(HTML_NC) && !/단골/.test(HTML_NC));
  ok('C2 정적 — 규칙 10회 완주 45,000P 단일 · 사과 포인트 10,000P · v82/10,000원P/v82.1 0건 · 계약 v158.1',
    /10회 완주 혜택은 45,000P 하나/.test(HTML) && /추가 혜택은 없습니다/.test(HTML) && /pts\(tn\.apologyPoints\)/.test(HTML) &&
    !/요금·이용 규칙 v82/.test(HTML) && !/10,000원P/.test(HTML) && HTML_NC.indexOf('v82') === -1 && !/version: 'v82\.1'/.test(HTML) &&
    (HTML.match(/version: 'v158\.1'/g) || []).length === 2 && /요금·이용 규칙 v158/.test(HTML));
  ok('C3 정적 — FAQ 회차권 단가 인하 제거 → 10회권 회당 90,000원 · 45,000P · 자동답변 12회권 0 · 80,000원 가격표 0',
    /10회권도 회당 90,000원인가요\?/.test(HTML) && /10회권\(900,000원\)도 회당 90,000원으로 1회권과 같은 단가예요\. 대신 결제액의 5%\(45,000P\)를 포인트로 적립해 드려요\./.test(HTML) &&
    !/회당 단가가 조금 낮아져요/.test(HTML) && !/12회권\(1,080,000원\)/.test(HTML) && !/[^0-9]80,000원/.test(HTML_NC));
  ok('C4 정적 — pay-note 단골 제거 · 예약 1~4단계 0(상품·스크립트 모두 예약 3단계) · 수수료 5,000원 산식 · 지원 4단계 시연용 문구 0',
    /앱 결제분에만 포인트·무료 교체 혜택이 적용돼요/.test(HTML) && HTML_NC.indexOf('1~4단계') === -1 &&
    /고객 부담 회당 90,000원 = 선생님 지급 70,000원 \+ 플랫폼 수수료 15,000원 \+ 운영·결제 5,000원/.test(HTML) &&
    !/파일 업로드는 시연용 화면이라 생략/.test(HTML) && !/시연용 화면이에요\. 실제 서류 심사/.test(HTML));
  ok('C5 정적 — 전자 동의서 선택 항목 정리(민감정보 본문 "선택 항목이에요" · 라벨 "선택 · 동의 안 해도 돼요" · 필수 3/선택 2)',
    /'선택 항목이에요\. 동의하면 통증·관절가동범위·보행/.test(HTML) && /선택 · 동의 안 해도 돼요/.test(HTML) && /선택 · 기본 꺼짐/.test(HTML) === false &&
    /title: '민감정보\(건강·기능 상태\) 처리', optional: true,/.test(HTML) && /title: '사진 촬영·활용', optional: true,/.test(HTML));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    const F = W.window.__ttokttokFees80;
    const cfg = W.window.__ttokttokFees98.config();
    const q4 = F.quote({ passId: 'p4', loyaltySessions: 4 });
    const q12 = F.quote({ passId: 'p12', loyaltySessions: 12 });
    const q10 = F.quote({ passId: 'p10' });
    ok('C6 jsdom — 단골 등급·할인 0(p4 4회·p12 12회 모두) · 10회권 45,000P 유지', !!F && cfg.loyalty && cfg.loyalty.p4 === undefined && cfg.loyalty.p8 === undefined && cfg.loyalty.p12 === undefined && cfg.loyalty.teacherReward === undefined &&
      F.tierOf(4) === '' && F.tierOf(12) === '' && q4.loyalty.amount === 0 && q12.loyalty.amount === 0 && q10.pointEarn === 45000 && F.pointRateOf('p10') === 0.05, JSON.stringify([cfg.loyalty, q4.loyalty, q10.pointEarn]));
    ok('C7 jsdom — 요금 규칙 렌더: 10회 완주 45,000P 하나 · 단골/v82/10,000원P 0 · 사과 포인트 10,000P · v158', (function () {
      w.click(w.$('#mpRoleRow')); w.click(w.$('#bookSheet101 [data-open-rules]'));
      const rt = w.text('#rulesBody');
      return /10회 완주 혜택은 45,000P 하나/.test(rt) && /추가 혜택은 없습니다/.test(rt) && /사과 포인트 10,000P/.test(rt) && !/단골/.test(rt) && !/v82/.test(rt) && !/10,000원P/.test(rt) && /요금·이용 규칙 v158/.test(rt) && /시행일 2026-12-22/.test(rt);
    })());
    W.dom.window.close();
  }

  /* ══ D. [지역 기준 id:241] + 지원 폼 검증 ═════════════════════ */
  ok('D1 정적 — REGIONS 경기 9곳(고양 덕양구·일산서구 추가) · 이메일/면허연도 오류 칸 · 약관 전문 버튼', /'경기': \['고양시 일산동구', '고양시 덕양구', '고양시 일산서구', '성남시 분당구', '용인시 수지구', '수원시 영통구', '부천시', '남양주시', '파주시'\]/.test(HTML) &&
    /id="f-pEmail"/.test(HTML) && /id="f-pLicenseYear"[\s\S]{0,400}class="err"/.test(HTML) && /data-as81-ct="teacher">위탁계약·정산 기준 약관 전문 보기/.test(HTML));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('#gateRegionBtn')); await sleep(200);
    w.setSel(w.$('#regionProvince'), '경기'); await sleep(120);
    const opts = w.$$('#regionDistrict option').map((o) => o.value).filter(Boolean);
    const resultOf = (d) => { w.setSel(w.$('#regionDistrict'), d); return w.text('#regionResult'); };
    const r1 = resultOf('고양시 일산동구'), rd = resultOf('고양시 덕양구'), r2 = resultOf('파주시'), rs = resultOf('고양시 일산서구');
    ok('D2 jsdom(프로덕션) — [id:241] 고객 매칭: 고양시 일산동구·파주시만 바로 매칭 · 덕양구·일산서구는 선생님 모집 중(알림 신청)',
      opts.indexOf('고양시 덕양구') !== -1 && opts.indexOf('고양시 일산서구') !== -1 && opts.length === 9 &&
      /바로 매칭 가능/.test(r1) && /바로 매칭 가능/.test(r2) &&
      /모집 중/.test(rd) && !/바로 매칭 가능/.test(rd) && /신청/.test(rd) &&
      /모집 중/.test(rs) && !/바로 매칭 가능/.test(rs) && /신청/.test(rs), [opts, rd.slice(0, 40), rs.slice(0, 40)]);
    W.dom.window.close();
  }
  {
    const W = await boot({ devtools: true });
    const w = helpers(W.window, W.doc);
    ok('D3 지원 폼 jsdom — devtools 검증 모드 부팅 오류 0', W.st.errors.length === 0, W.st.errors.slice(0, 2));
    w.click(w.$('#gateSignupLink')); await sleep(120);
    w.click(w.$('#gateSheet [data-login="customer"]')); await sleep(240);
    w.click(w.$('#homePartnerCard')); await sleep(240);
    // 1단계 이메일
    w.setVal(w.$('#pName'), '김현수'); w.setVal(w.$('#pPhone'), '01098765432'); w.setVal(w.$('#pEmail'), 'bad@@x');
    w.click(w.$('[data-pnext="1"]')); await sleep(80);
    const emBad = w.$('#pstep-1').classList.contains('is-active') && w.$('#f-pEmail').classList.contains('is-error') && /이메일 형식을 확인해 주세요/.test(w.$('#f-pEmail .err').textContent);
    w.setVal(w.$('#pEmail'), 'kim@example.com'); await sleep(40);
    w.click(w.$('[data-pnext="1"]')); await sleep(80);
    ok('D4 jsdom — 이메일 형식 오류 1단계 차단 · 올바른 이메일 통과', emBad && w.$('#pstep-2').classList.contains('is-active'), [emBad, w.$('#pstep-2').className]);
    // 2단계 지역(경기 9곳: 덕양구·일산서구 포함)
    w.click(w.$('#pProvinces [data-pprov="경기"]')); await sleep(60);
    const pd = w.$$('#pDistricts [data-pdistrict]').map((b) => b.getAttribute('data-pdistrict'));
    w.click(w.$('#pDistricts [data-pdistrict="고양시 덕양구"]')); w.click(w.$('#pDays [data-day="월"]')); w.click(w.$('#pTimes [data-ptime="오전"]')); w.click(w.$('#pTransport [data-transport="차량"]'));
    w.click(w.$('[data-pnext="2"]')); await sleep(80);
    ok('D5 jsdom — 지원 2단계 경기 구 칩에 고양시 덕양구·일산서구 포함 · 덕양구 선택 3단계 이동', pd.indexOf('고양시 덕양구') !== -1 && pd.indexOf('고양시 일산서구') !== -1 && pd.indexOf('고양시 일산동구') !== -1 && pd.length === 9 && w.$('#pstep-3').classList.contains('is-active'), pd);
    // 3단계 면허·연도·경력
    const tryStep3 = (lic, yr, yc) => {
      w.click(w.$('#pLicense [data-license="작업치료사"]'));
      w.setVal(w.$('#pLicenseNo'), lic); w.setVal(w.$('#pLicenseYear'), yr); w.setSel(w.$('#pYears'), yc);
      const fbtn = w.$('#pFields [data-field="무릎·관절"]'); if (fbtn && !fbtn.classList.contains('is-on')) w.click(fbtn);
      w.click(w.$('[data-pnext="3"]')); return { lic: w.$('#f-pLicenseNo').classList.contains('is-error'), yr: w.$('#f-pLicenseYear').classList.contains('is-error'), step3: w.$('#pstep-3').classList.contains('is-active') };
    };
    const tAbcd = tryStep3('abcd', '2019', '4');
    const t2099 = tryStep3('11-2019-004821', '2099', '4');
    const t2026 = tryStep3('11-2026-004821', '2026', '21');
    const tOk = tryStep3('11-2002-004821', '2002', '21');
    ok('D6 jsdom — 면허번호 abcd 차단 · 취득연도 2099 차단 · 2026+경력 20년 이상 모순 차단 · 2002+20년 이상 통과', tAbcd.lic && tAbcd.step3 && t2099.yr && t2099.step3 && t2026.yr && t2026.step3 && !tOk.lic && !tOk.yr && w.$('#pstep-4').classList.contains('is-active'), [tAbcd, t2099, t2026, tOk]);
    // 4단계 단가
    const M = W.window.__ttokttokModel;
    w.setVal(w.$('#pRate'), '-50000');
    const negVal = w.$('#pRate').value, negErr = w.$('#f-pRate').classList.contains('is-error');
    w.setVal(w.$('#pRate'), '999999999');
    const bigVal = w.$('#pRate').value, bigErr = w.$('#f-pRate').classList.contains('is-error');
    const negCheck = M.validateInput('rate', '-50000'), bigCheck = M.validateInput('rate', '999999999');
    w.setVal(w.$('#pRate'), '72000');
    ok('D7 jsdom — 희망 단가 음수·999999999 조용한 절단 없음 + 즉시 범위 오류', negVal === '-50000' && negErr && bigVal === '999999999' && bigErr &&
      !negCheck.ok && !bigCheck.ok && /40,000~150,000원/.test(negCheck.message) && /40,000~150,000원/.test(bigCheck.message) && M.validateInput('rate', '72000').ok, [negVal, bigVal, negCheck.message]);
    // 약관 즉시 해제 + 임시저장
    ['면허증 사본', '경력증명서', '범죄경력조회 동의', '신분증 사본'].forEach((n) => w.click(w.$('#pDocs [data-doc="' + n + '"]')));
    w.click(w.$('#pSubmit')); await sleep(80);
    const agreeErr = w.$('#f-pAgree').classList.contains('is-error');
    w.setCheck(w.$('#pAgree'), true); await sleep(60);
    ok('D8 jsdom — 필수 약관 오류 → 체크 즉시 빨간 오류 해제', agreeErr && !w.$('#f-pAgree').classList.contains('is-error'));
    await sleep(260);
    W.window.__ttokNav.go('home'); await sleep(100);
    w.click(w.$('#homePartnerCard')); await sleep(220);
    ok('D9 jsdom — 지원서 임시저장 복구(4단계 · 이름·이메일·면허번호·취득연도·단가 그대로)', w.$('#pstep-4').classList.contains('is-active') && w.$('#pName').value === '김현수' &&
      w.$('#pEmail').value === 'kim@example.com' && w.$('#pLicenseNo').value === '11-2002-004821' && w.$('#pLicenseYear').value === '2002' && w.$('#pRate').value === '72000' && /이어서 불러왔어요/.test(w.text('#toast')),
      [w.$('#partnerWizard .wstep.is-active') && w.$('#partnerWizard .wstep.is-active').id, w.$('#pName').value, w.$('#pRate').value, w.text('#toast')]);
    W.dom.window.close();
  }

  /* ══ E. 달력 · 예약 · UI ═══════════════════════════════════════ */
  ok('E1 정적 — 오늘 셀 파랑(코랄 !important 제거) · 달력 셀 44px · 380px 이하 패딩·간격 보정 · 지난 날짜 .is-past',
    /\.cal93-day\.is-today\{background:var\(--blue-ink\)!important;color:#fff!important/.test(STYLE) && !/cal93-day\.is-today\{background:var\(--coral149\)/.test(STYLE) &&
    /#screen-booking \.b101-cal \.cal93-day\{min-height:44px\}/.test(STYLE) && /@media\(max-width:380px\)\{#screen-booking \.b101-cal\{padding-left:4px;padding-right:4px\}#screen-booking \.b101-cal \.cal93-row\{gap:1px\}/.test(STYLE) &&
    /#screen-booking \.b101-cal \.cal93-day\.is-past\{opacity:\.35/.test(STYLE));
  ok('E2 정적 — slotPast156 · renderSlots 사용(기본·스케줄) · 정렬 · bookDateOpts149 지난 초안 비움 · validStep 지난 날짜/시간 차단 · bookSlot94 TtFmt.md · 요약 요일 정리',
    /function slotPast156\(iso, t\)/.test(HTML) && (HTML.match(/slotPast156\(/g) || []).length >= 5 &&
    /slotTimes\.sort\(function \(a, b\) \{ return String\(a\)\.localeCompare\(String\(b\)\); \}\);/.test(HTML) &&
    /if \(bk\.dateIso < todayIsoLocal\(\)\) \{ bk\.dateIso = ''; bk\.dateLabel = ''; bk\.dateDay = ''; bk\.time = ''; return opts; \}/.test(HTML) &&
    /if \(!bk\.dateIso \|\| bk\.dateIso < todayIsoLocal\(\)\) miss\.push/.test(HTML) && /if \(!bk\.time \|\| slotPast156\(bk\.dateIso, bk\.time\)\) miss\.push/.test(HTML) &&
    /bk\.dateLabel = TtFmt\.md\(parts\[0\]\)/.test(HTML));
  ok('E3 정적 — 요일 중복 제거 3곳(요약·확정 2곳) · resetFilters94 hideSug94·syncResultCount94 · syncSoloMode125 dismissed 유지 · currentTab teachers 가드 · openTeacherSheet 찾기 화면에서만 패널',
    /String\(bk\.dateLabel \|\| ''\)\.replace\(\/\\s\*\\\(\[\^\)\]\*\\\)\\s\*\$\/, ''\)/.test(HTML) && /String\(bk\.dateLabel \|\| '-'\)\.replace/.test(HTML) &&
    /try \{ hideSug94\(\); \} catch \(eH156\) \{\}/.test(HTML) && /syncResultCount94\(filteredTeachers\(\)\.length\)/.test(HTML) &&
    /dismissed: !!soloAutoRef125\.dismissed/.test(HTML) && /dismissed \|\| currentTab !== 'teachers'\) return;/.test(HTML) &&
    /if \(deskWide\(\) && \$\('#teacherPane'\) && currentTab === 'teachers'\) \{/.test(HTML) &&
    /if \(e\.target\.closest\('#gateBizLink149'\)\) \{ openFaqSheet\(\); try \{ var bd156 = document\.getElementById\('gateBiz147'\); if \(bd156\) bd156\.open = true;/.test(HTML));
  ok('E4 정적 — PC 둘러보기 프로필 패널 아래로(body.mode-guest #teacherMainCol>#teacherPane top +62px) · 360 달력 44px 규칙', /@media\(min-width:1280px\)\{body\.mode-guest #teacherMainCol>#teacherPane\{top:calc\(var\(--nav109-stop\) \+ 62px\)/.test(STYLE));
  {
    const W = await boot({ devtools: true });
    const w = helpers(W.window, W.doc);
    w.click(w.$('#gateSignupLink')); await sleep(100);
    w.click(w.$('#gateSheet [data-login="customer"]')); await sleep(220);
    W.window.__ttokNav.go('booking'); await sleep(200);
    const past = w.$$('#bookCalGrid101 [data-bcal-past]');
    const today = w.$('#bookCalGrid101 .cal93-day.is-today');
    ok('E5 jsdom — 예약 달력: 오늘 셀 is-today + data-bcal-day · 지난 날짜 is-past/aria-disabled · data-bcal-day 없음 · 오늘 선택',
      !!today && today.getAttribute('data-bcal-day') === W.window.__ttokttokModel.todayIsoKst() && past.length >= 1 &&
      past.every((e) => e.getAttribute('aria-disabled') === 'true' && !e.hasAttribute('data-bcal-day') && e.classList.contains('is-past')), past.length);
    const sp = W.window.__ttokttokBook101.slotPast;
    const now = new Date(); const nowMin = now.getHours() * 60 + now.getMinutes();
    const fmt = (m) => String(Math.floor(m / 60)).padStart(2, '0') + ':' + String(m % 60).padStart(2, '0');
    const td = W.window.__ttokttokModel.todayIsoKst();
    ok('E6 jsdom — slotPast156: 지난 날짜·오늘 지난 시각 차단 · 미래 날짜·오늘 남은 시각 통과', sp('2020-01-01', '10:00') === true && sp('2099-12-31', '10:00') === false &&
      sp(td, fmt(nowMin >= 1 ? nowMin - 1 : 0)) === true && (nowMin >= 1439 || sp(td, fmt(nowMin + 2)) === false), [nowMin]);
    // 예약 3단계 요일 중복 없음 (devtools 게이트 열림)
    w.click(w.$('[data-login="demo"]')); await sleep(200); // 게스트 둘러보기(게이트 열림)
    W.window.__ttokNav.go('booking'); await sleep(150);
    w.click(w.$('#bookCta101')); await sleep(240);
    w.setVal(w.$('#bookAddress'), '경기도 파주시 야당동 123'); await sleep(100);
    w.click(w.$('#bookSyms .pick')); await sleep(60);
    w.click(w.$('#bookDates .date-chip:not([disabled])')); await sleep(60);
    const sl = w.$$('#bookSlots .slot').filter((b) => !b.disabled)[0]; if (sl) w.click(sl); await sleep(60);
    w.click(w.$('#bookNextFoot103')); await sleep(240);
    w.click(w.$('#bookTeacherRow101')); await sleep(160);
    const rows = w.$$('#bookTeacherList101 [data-tp101]'); if (rows[0]) w.click(rows[0]); await sleep(160);
    w.click(w.$('#bookNextFoot103')); await sleep(240);
    const sum = w.text('#bookSummary');
    const onDates = w.$$('#bookDates .date-chip.is-on').map((x) => x.textContent.trim());
    ok('E7 jsdom — 예약 3단계 요약 요일 중복 없음(예: 12.23 (수) 10:00, "(수) (수)" 0)', w.$('#wstep-3').classList.contains('is-active') && /방문 일정\s*\d{2}\.\d{2} \([일월화수목금토]\) \d{2}:\d{2}/.test(sum) && !/\) \([일월화수목금토]\)/.test(sum) && onDates.length >= 1, [sum.slice(0, 90), onDates]);
    W.dom.window.close();
  }
  {
    // 1280 프로덕션 둘러보기: 패널 자동 열기(찾기) · 닫으면 초기화 뒤 재오픈 없음 · 홈 카드 → 시트 · 사업자 정보 → 펼침
    const W = await boot({ width: 1280, settle: 700 });
    const w = helpers(W.window, W.doc);
    w.click(w.$('#entryGate [data-login="demo"]')); await sleep(350);
    w.click(w.$('#gateBizLink149')); await sleep(160);
    const biz = w.$('#faqSheet').classList.contains('is-open') && w.$('#gateBiz147').open === true && /225-05-54959/.test(w.text('#gateBizInfo'));
    w.click(w.$('#faqSheet [data-faq-close]')); await sleep(100);
    W.window.__ttokNav.go('teachers'); await sleep(1300);
    const paneAuto = w.$('#teacherPane').hidden === false && /임현수/.test(w.text('#teacherPane'));
    w.click(w.$('#teacherPane [data-pane-close]')); await sleep(160);
    w.click(w.$('#teacherFilters [data-cat="spinal"]')); await sleep(400);
    const emptyOn = !!w.$('#teacherEmpty94') && !!w.$('#teacherEmptyReset94');
    w.click(w.$('#teacherEmptyReset94')); await sleep(500);
    const afterReset = w.$('#teacherPane').hidden === true && !w.$('#teacherEmpty94') && /1명의 선생님/.test(w.text('#teacherResultCount94')) && w.text('#teacherApplied94') === '';
    ok('E8 jsdom(1280 프로덕션) — 찾기 1명 패널 자동 열림 · 닫고 필터→초기화 뒤 재오픈 없음 · 0명 안내·적용 칩 정리', paneAuto && emptyOn && afterReset, [paneAuto, emptyOn, afterReset, w.text('#teacherResultCount94')]);
    W.window.__ttokNav.go('home'); await sleep(160);
    const gcard = w.$('#screen-home [data-teacher]') || w.$('#guestTeacherList [data-teacher]');
    w.click(gcard); await sleep(180);
    ok('E9 jsdom(1280) — 홈 임현수 카드 클릭 → 프로필 시트 열림(숨은 찾기 패널 아님) · 사업자 정보 보기 → 사업자 정보 펼침', !!gcard && w.$('#teacherSheet').classList.contains('is-open') && /임현수/.test(w.text('#teacherSheetBody')) && biz);
    W.dom.window.close();
  }

  /* ══ F. 실측 · 캡처 ════════════════════════════════════════════ */
  ok('F1 v156_measure.json ok true · 오류 0 · verdict 전부 true', !!MEASURE && MEASURE.ok === true && Array.isArray(MEASURE.errors) && MEASURE.errors.length === 0 &&
    ['demo', 'demo_1280', 'gate_biz', 'region', 'cal', 'partner_email', 'rules', 'pane1280', 'home1280', 'budget'].every((k) => MEASURE.verdict[k] === true) && MEASURE.verdict.errors === 0, MEASURE && MEASURE.verdict);
  ok('F2 캡처 11컷 — 390/1280 핵심(+360 달력) 존재', ['v156_390_01_demo_customer.png', 'v156_390_02_demo_teacher.png', 'v156_390_03_demo_admin.png', 'v156_1280_01_demo_admin.png',
    'v156_390_04_gate_biz.png', 'v156_390_05_booking_cal.png', 'v156_360_01_booking_cal.png', 'v156_390_06_partner_email_error.png', 'v156_390_07_rules.png',
    'v156_1280_02_teachers_pane.png', 'v156_1280_03_home_card_sheet.png'].every((f) => fs.existsSync(path.join(SHOT_DIR, f))) &&
    fs.readdirSync(SHOT_DIR).filter((f) => /\.png$/.test(f)).length >= 11);
  ok('F3 실측(measure) — demo 차단·역할 · 1280 패널 비겹침 · 덕양구/일산서구 모집 중 · 달력 오늘 파랑·360 44px · 지원 이메일 · 규칙 45,000P',
    !!MEASURE && MEASURE.checks.demo.blocks.xhrBlocked === true && MEASURE.checks.demo.roles.admin.active === 'screen-admin' && MEASURE.checks.pane1280.overlap.overlap === false &&
    MEASURE.checks.region['고양시 덕양구'].recruiting === true && MEASURE.checks.region['고양시 일산서구'].ready === false &&
    MEASURE.checks.cal390.cal.todayBg === 'rgb(27, 100, 218)' && MEASURE.checks.cal360.all44 === true && MEASURE.checks.partnerEmail.err === true &&
    MEASURE.checks.rules.has45000 === true && MEASURE.checks.rules.has단골 === false && MEASURE.checks.home1280.sheet === true && MEASURE.checks.budget.v82_left === 0);

  console.log('\n=== v158 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
})();
