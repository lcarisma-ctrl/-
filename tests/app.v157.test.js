#!/usr/bin/env node
/*
 * 똑똑쌤 v157 — 뮤즈 P0·UI·접근성 마감 (id 244·246·248·249·251·253·259 + v156 검수)
 *   · [P0 id:244] 선생님 찾기 퀵필터 가림(검은 띠/마스크) 해소 · 게스트 '내 정보' 탭 → 고객용 안내 화면(선생님 로그인 아님)
 *   · [P1 id:244·259] 시·도만 고른 '바로 매칭 가능' 금지 · 지역 시트 '지금 2개 지역(일산동구·파주시)' 동적 계산
 *   · [P1 id:259] 무료상담신청 시트(#consult155Sheet) Esc 닫힘 · 제목 × 버튼 여백
 *   · [P1 v156 검수] 요금·이용 규칙 1번 가격표 5열 맞춤(360/390 가로 스크롤·잘림 0)
 *   · [P1 id:246] 고객 결제 90,000 = 지급 70,000 + 플랫폼 수수료 15,000 + 운영·결제 5,000 모든 노출처 통일
 *   · [P1 id:248·249·253] 1회권 90일 통일 · FAQ Q5 지역 · 상담 시트 저장/연락 모순 · '가입 없이 결제까지' 잔재
 *   · [P2 id:244·251·259] 프로필 시간 슬롯 맥락(ctx) · 고객센터 공지 진입 · FAQ 약관 탭 스크롤/접힘 · 선생님 로그인 배경
 *       · 탭 전환 토스트 정리 · 상품 라디오 화살표 키 · 내정보→선생님 로그인 Esc 복귀 · 다음 예약 시간 1030→10:30
 * 실행: cd tests && node --max-old-space-size=2600 app.v157.test.js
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
const SHOT_DIR = path.join(ROOT, 'downloads', 'v157-shot');
const MEASURE_PATH = path.join(SHOT_DIR, 'v157_measure.json');
const DESIGN_PATH = path.join(ROOT, 'DESIGN-v157.md');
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
      window.matchMedia = window.matchMedia || ((q) => ({ matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} }));
      window.scrollTo = function () {};
      if (window.HTMLElement) { window.HTMLElement.prototype.scrollIntoView = function () {}; }
      if (o.devtools) window.__TT_DEVTOOLS__ = true;
      if (o.seed) Object.keys(o.seed).forEach((k) => { try { window.localStorage.setItem(k, o.seed[k]); } catch (e) {} });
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
  const text = (s) => { const e = (typeof s === 'string' ? $(s) : s); return e ? e.textContent.replace(/\s+/g, ' ').trim() : ''; };
  const esc = () => { doc.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true })); };
  return { $, $$, click, fire, setVal, setSel, text, esc };
}
const CUSTOMER_SEED = {
  ttokttok_signup_v1: JSON.stringify({ phone: '01092188577', role: 'customer', at: '2026-12-22T00:00:00.000Z' }),
  ttokttok_role_v1: 'customer',
  ttokttok_tutorial_v1: '1'
};

(async function main() {
  const bytes = Buffer.byteLength(HTML, 'utf8');

  /* ══ A. 버전 · 예산 · 불변 ══════════════════════════════════════ */
  ok('A1 meta v157 (HTML·TPL) · 푸터 v157 · 옛 v156 표기 0',
    /<meta name="app-version" content="v157">/.test(HTML) && /<meta name="app-version" content="v157">/.test(TPL) &&
    /id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v157</.test(HTML) && /id="setVer98">똑똑쌤 v157 ·/.test(HTML) &&
    !/똑똑쌤 v156/.test(HTML) && !/content="v156"/.test(TPL));
  ok('A2 CSS 542,050자 · 여유 15,950(≥12,000) · 중괄호 5,723 · @media 184 · 글자 1,548 · 모서리 868/668', (function () {
    const br = (STYLE.match(/border(-[a-z]+)*-radius:/g) || []).length;
    const brVar = (STYLE.match(/border-radius:var\(/g) || []).length + (STYLE.match(/border-radius:calc\(var\(/g) || []).length;
    return STYLE.length === 542050 && 558000 - STYLE.length === 15950 && STYLE.length <= 558000 && (STYLE.match(/\{/g) || []).length === 5723 && (STYLE.match(/\}/g) || []).length === 5723 &&
      (STYLE.match(/@media/g) || []).length === 184 && (STYLE.match(/font-size:/g) || []).length === 1548 && br === 868 && brVar === 668;
  })(), STYLE.length);
  ok('A3 index.html 2,771,992 bytes — 2,760KiB(2,826,240) 이하 · 여유 54,248(≥30,000)', bytes === 2771992 && bytes <= 2760 * 1024 && 2760 * 1024 - bytes === 54248 && 2760 * 1024 - bytes >= 30000, bytes);
  ok('A4 호칭·전화·금지 유지 — 작업치료사 유지/재활치료사 0 · 010 2회 · 031 27회·26줄 · 111동/4603/daumcdn 0',
    (HTML.match(/작업치료사/g) || []).length >= 26 && !/재활치료사/.test(HTML) && !/재활치료사/.test(TPL) &&
    (HTML.match(/010-9218-8577/g) || []).length === 2 && (HTML.match(/031-919-8577/g) || []).length === 27 &&
    HTML.split('\n').filter((l) => l.includes('031-919-8577')).length === 26 && !/111동|4603/.test(HTML) && !/t1\.daumcdn\.net/.test(HTML) &&
    !/live_sk_|live_gsk_|service_role|sb_secret_|SOLAPI/.test(HTML) && (HTML.match(/live_gck_/g) || []).length === 1);
  ok('A5 JS/HTML 주석 마커 748개(≤750) · CSS 주석 98 · https:// 34곳 · 인라인 style 229(증가 0)',
    (HTML.match(/\/\*/g) || []).length === 748 && (STYLE.match(/\/\*/g) || []).length === 98 &&
    (HTML.match(/https:\/\//g) || []).length >= 30 && (HTML.match(/\sstyle="/g) || []).length === 229);
  ok('A6 qa_gate JSDOM_SUITES 에 app.v157.test.js 등록 · 105개', /"app\.v157\.test\.js"/.test(QAGATE) && (QAGATE.match(/app\.v\d+\.test\.js/g) || []).length >= 105);
  ok('A7 DESIGN-v157.md — 뮤즈·v157·퀵필터·게스트 내 정보·지역 시트·운영·결제 5,000원·90일·가격표·downloads/v157-shot 기록',
    !!DESIGN && /뮤즈/.test(DESIGN) && /v157/.test(DESIGN) && /퀵필터/.test(DESIGN) && /게스트 '내 정보'/.test(DESIGN) &&
    /지역 시트/.test(DESIGN) && /운영·결제 5,000원/.test(DESIGN) && /90일/.test(DESIGN) && /가격표/.test(DESIGN) && /downloads\/v157-shot/.test(DESIGN));
  ok('A8 demo.html 재생성 — demo156Guard·배지 유지 · 공개 index.html __TT_DEMO156__ 0 · build_demo.py 산출',
    DEMO.indexOf('demo156Guard') !== -1 && DEMO.indexOf('시연용 미리보기 · 실결제/실발송 차단') !== -1 && /__TT_DEMO156__/.test(DEMO) && !/__TT_DEMO156__/.test(HTML) &&
    /window\.__TT_DEVTOOLS__ === true \? 'demo' : 'real'/.test(HTML));
  ok('A9 v157_measure.json ok true · 오류 0 · verdict(quick·guest_mypage·region·consult·rules·cs_notice) 전부 true',
    !!MEASURE && MEASURE.ok === true && Array.isArray(MEASURE.errors) && MEASURE.errors.length === 0 &&
    ['quick', 'guest_mypage', 'region', 'consult', 'rules', 'cs_notice'].every((k) => MEASURE.verdict[k] === true) && MEASURE.verdict.errors === 0,
    MEASURE && MEASURE.verdict);
  ok('A10 캡처 11컷 — 390/360/430/1280 퀵필터 · 게스트 내 정보 · 상담 시트(390/360) · 지역 시트 · 가격표(360/390) · 고객센터 공지',
    !!MEASURE && ['v157_390_01_teachers_quick.png', 'v157_360_01_teachers_quick.png', 'v157_430_01_teachers_quick.png', 'v157_1280_01_teachers_quick.png',
      'v157_390_02_guest_mypage.png', 'v157_390_03_region_sheet.png', 'v157_390_04_consult_sheet_ctx.png', 'v157_360_04_consult_sheet_ctx.png',
      'v157_360_05_rules_price_table.png', 'v157_390_05_rules_price_table.png', 'v157_390_06_guest_cs_notice.png']
      .every((n) => MEASURE.shots.indexOf(n) !== -1 && fs.existsSync(path.join(SHOT_DIR, n))));

  /* ══ B. [P0 id:244] 선생님 찾기 퀵필터 가림(마스크) 해소 ═══════════ */
  ok('B1 정적 — 선생님 찾기 .chips 마스크 금지 · 퀵필터 줄바꿈/overflow visible/z-index · 칩 z-index',
    /#screen-teachers \.chips\{-webkit-mask-image:none!important;mask-image:none!important\}/.test(STYLE) &&
    /#screen-teachers \.t94-quick150\{flex-wrap:wrap;overflow:visible;row-gap:6px;position:relative;z-index:2;background:var\(--bg\);isolation:isolate\}/.test(STYLE) &&
    /#screen-teachers \.t94-quick150 \.chip\{position:relative;z-index:1\}/.test(STYLE));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('#entryGate [data-login="demo"]')); await sleep(280);
    w.click(w.$('.tabbar .tabbtn[data-tab="teachers"]')); await sleep(420);
    const q = w.$('#teacherQuick150');
    const chips = q ? Array.from(q.querySelectorAll('.chip, [data-qcat], #teacherQuickRegion150')) : [];
    ok('B2 jsdom — 퀵필터 칩 6개(지역+분류 5) 모두 DOM에 있고 .can-r(마스크) 없음',
      !!q && chips.length >= 6 && q.className.indexOf('t94-quick150') !== -1 && q.className.indexOf('can-r') === -1,
      [chips.length, q && q.className]);
    ok('B3 실측 4폭 — mask none · wrap · 가로 스크롤 0 · 6개 칩 전부 최상단(elementFromPoint)',
      !!MEASURE && ['390', '360', '430', '1280'].every((k) => MEASURE.checks.quick[k].mask === 'none' && MEASURE.checks.quick[k].wrap === 'wrap' && MEASURE.checks.quick[k].top === true && MEASURE.checks.quick[k].hscroll === false));
    W.dom.window.close();
  }

  /* ══ C. [P0 id:244] 게스트 '내 정보' 탭 → 고객용 내 정보/로그인 안내 화면 ═══ */
  ok('C1 정적 — canAccessScreen 게스트 mypage 허용 · guide HTML(#mpGuestGuide·#mpGuestTeacher157) · 게스트 모드에서 데모 내 정보 숨김 CSS · guard 는 signup 명시',
    /if \(\(r \|\| role\) === 'guest' && name === 'mypage'\) return true;/.test(HTML) &&
    /id="mpGuestGuide"/.test(HTML) && /id="mpGuestTeacher157"/.test(HTML) && /body\.mode-guest #screen-mypage \.tt46-cols\{display:none\}/.test(STYLE) &&
    /openGateSheet\('signup'\); return; \}/.test(HTML) && /try \{ SU_INTENT = 'signup'; \}/.test(HTML));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('#entryGate [data-login="demo"]')); await sleep(280);
    w.click(w.$('.tabbar .tabbtn[data-tab="mypage"]')); await sleep(300);
    ok('C2 jsdom — 게스트 내 정보 탭 → screen-mypage 활성 · 안내 카드 문구 · 선생님 로그인 시트 안 뜸 · 토스트 없음',
      w.$('#screen-mypage').classList.contains('is-active') && W.window.__ttokttokRole.role === 'guest' &&
      /내 정보는 가입하면 볼 수 있어요/.test(w.text('#mpGuestGuide')) && /가입 · 로그인/.test(w.text('#mpGuestGuide')) &&
      /선생님 로그인/.test(w.text('#mpGuestGuide')) && !w.$('#gateSheet').classList.contains('is-open') && !w.$('.toast').classList.contains('is-on'));
    w.click(w.$('#mpGuestTeacher157')); await sleep(120);
    ok('C3 게스트 안내의 선생님 로그인 → "선생님 로그인" 시트 · Esc 닫으면 내 정보에 그대로',
      w.$('#gateSheet').classList.contains('is-open') && w.text('#gateSheetTitle') === '선생님 로그인');
    w.esc(); await sleep(140);
    ok('C4 Esc 닫힘 → 선생님 로그인 시트 닫힘 · screen-mypage 유지(홈으로 안 튐)',
      !w.$('#gateSheet').classList.contains('is-open') && w.$('#screen-mypage').classList.contains('is-active') && W.window.__ttokttokRole.role === 'guest');
    w.click(w.$('#mpGuestGuide [data-guest-signup]')); await sleep(140);
    ok('C5 가입 · 로그인 → 고객용 시작 시트(똑똑쌤 시작하기) — 선생님 로그인 아님',
      w.$('#gateSheet').classList.contains('is-open') && w.text('#gateSheetTitle') === '똑똑쌤 시작하기');
    W.dom.window.close();
  }
  {
    /* 앞서 선생님 로그인을 열었던 세션에서도 게스트 진입 후 내 정보는 고객용 */
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('#gateTeacherLogin144')); await sleep(120);
    w.esc(); await sleep(120);
    w.click(w.$('#entryGate [data-login="demo"]')); await sleep(280);
    w.click(w.$('.tabbar .tabbtn[data-tab="mypage"]')); await sleep(260);
    w.click(w.$('#mpGuestGuide [data-guest-signup]')); await sleep(140);
    ok('C6 선생님 로그인을 먼저 열었어도 enterGuest 가 SU_INTENT 를 리셋 → 가입 시트 제목 "똑똑쌤 시작하기"',
      w.text('#gateSheetTitle') === '똑똑쌤 시작하기', w.text('#gateSheetTitle'));
    W.dom.window.close();
  }
  ok('C7 실측 — 게스트 내 정보 guide block·cols none·선생님 로그인 제목·불투명 배경 rgb(255,255,255)·Esc 후 screen-mypage',
    !!MEASURE && MEASURE.checks.guestMypage.ok === true && MEASURE.checks.guestMypage.mypage.guide === 'block' && MEASURE.checks.guestMypage.mypage.cols === 'none' &&
    MEASURE.checks.guestMypage.teacherLogin.bg === 'rgb(255, 255, 255)' && MEASURE.checks.guestMypage.teacherLogin.afterEsc.active === 'screen-mypage');

  /* ══ D. [P1 id:244·259] 지역 판정 · 지역 시트 ════════════════════ */
  ok('D1 정적 — regionMatch 시·도만이면 needDistrict·available false · bookSupplyOf null · 지역 리드 동적 계산 함수',
    /if \(!d\) return \{ available: false, exact: false, needDistrict: true, count: 0, total: pool\.length \};/.test(HTML) &&
    /function regionReadyList157\(\)/.test(HTML) && /function regionLeadText157\(\)/.test(HTML) &&
    /if \(!d\) return null;/.test(HTML) && /시·도만으로는 바로 매칭 가능 여부를 알 수 없어요/.test(HTML));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('#entryGate [data-login="demo"]')); await sleep(280);
    const rb = w.$('#gateRegionBtn') || w.$('#homeRegionBtn');
    w.click(rb); await sleep(220);
    const lead = w.text('#regionLead');
    ok('D2 지역 시트 상단 — "지금 2개 지역(일산동구·파주시)에서 바로 매칭" (시·도 수 1개가 아님 · 동적)',
      /지금 2개 지역\(일산동구·파주시\)에서 바로 매칭할 수 있어요/.test(lead) && !/지금 1개 지역/.test(lead), lead);
    w.setSel(w.$('#regionProvince'), '경기'); await sleep(80);
    const t1 = w.text('#regionResult'); const c1 = w.$('#regionResult').className;
    ok('D3 경기(시·도만) — 바로 매칭 가능 판정 아님 · 시·군·구 선택 안내 · regionGo 없음',
      /경기 시·군·구까지 골라 주세요/.test(t1) && c1.indexOf('is-ok') === -1 && !/바로 매칭 가능 지역/.test(t1) && !w.$('#regionGo'), [t1.slice(0, 80), c1]);
    w.setSel(w.$('#regionDistrict'), '파주시'); await sleep(80);
    ok('D4 경기 파주시 — 바로 매칭 가능 지역(선생님 1명 활동중)',
      /바로 매칭 가능 지역입니다/.test(w.text('#regionResult')) && /선생님 1명 활동중/.test(w.text('#regionResult')) && w.$('#regionResult').className.indexOf('is-ok') !== -1);
    w.setSel(w.$('#regionDistrict'), '고양시 덕양구'); await sleep(80);
    ok('D5 경기 고양시 덕양구 — 선생님 모집 중(바로 매칭 아님)',
      /선생님 모집 중이에요/.test(w.text('#regionResult')) && w.$('#regionResult').className.indexOf('is-wait') !== -1);
    W.dom.window.close();
  }
  {
    const W = await boot({ devtools: true });
    const w = helpers(W.window, W.doc);
    w.click(w.$('[data-login="demo"]')); await sleep(240);
    w.click(w.$('#guestHome [data-book="p1"]')); await sleep(280);
    w.setSel(w.$('#bookProvince'), '경기'); await sleep(80);
    const a = { t: w.text('#bookScopeTitle'), off: w.$('#bookNextFoot103').disabled };
    w.setSel(w.$('#bookDistrict'), '파주시'); await sleep(100);
    const b = { t: w.text('#bookScopeTitle'), off: w.$('#bookNextFoot103').disabled };
    w.setSel(w.$('#bookDistrict'), '부천시'); await sleep(100);
    const c = { t: w.text('#bookScopeTitle'), off: w.$('#bookNextFoot103').disabled };
    ok('D6 예약 1단계 — 경기(시·도만) "시·군·구까지 선택" + 다음 비활성 · 파주시 바로 매칭+활성 · 부천시 모집 중+비활성',
      /경기 시·군·구까지 선택해 주세요/.test(a.t) && a.off === true && !/바로 매칭/.test(a.t) &&
      /경기 파주시는 바로 매칭할 수 있어요/.test(b.t) && b.off === false && /경기 부천시는 선생님 모집 중이에요/.test(c.t) && c.off === true,
      [a, b, c]);
    W.dom.window.close();
  }
  ok('D7 실측 — 지역 시트 lead 2개 지역·시·도만=안내(바로 매칭 아님)·일산동구/파주시 바로 매칭', !!MEASURE && MEASURE.checks.regionOk === true && MEASURE.verdict.region === true);

  /* ══ E. [P1 id:259] 무료상담신청 시트 — Esc · 제목 · 저장/연락 모순 · 맥락 ══ */
  ok('E1 정적 — DIALOG_ORDER 에 #consult155Sheet(#gateSheet 앞) · 제목 여백 CSS · 이 기기에만 저장 문구 · ctx 요소',
    /'#consult155Sheet', '#settlementPrintSheet'/.test(HTML) && HTML.indexOf("'#consult155Sheet'") < HTML.indexOf("'#gateSheet', '#regionSheet'") &&
    /#consult155Title\{padding-right:54px;line-height:1\.35;overflow-wrap:anywhere;word-break:keep-all\}/.test(STYLE) &&
    /id="consult155Ctx"/.test(HTML) && /남긴 연락처는 이 기기에만 저장되고, 이 화면은 실제 전송·문자 발송을 하지 않아요/.test(HTML) &&
    !/연락드려요/.test((HTML.split('id="consult155Sheet"')[1] || '').split('class="sheet-backdrop')[0]));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('#entryGate [data-login="demo"]')); await sleep(260);
    w.click(w.$('[data-consult155]')); await sleep(180);
    ok('E2 jsdom — 상담 시트 열림 · 문구(이 기기에만 저장·상담은 전화로 바로·상담 신청 남기기) · "연락드려요" 약속 없음',
      w.$('#consult155Sheet').classList.contains('is-open') && /이 기기에만 저장/.test(w.text('#consult155Desc')) &&
      /이 기기에만 저장/.test(w.text('#consult155Note')) && /상담은 전화로 바로/.test(w.text('#consult155Why')) &&
      w.text('#consult155Send') === '상담 신청 남기기' && !/연락드려요/.test(w.text('#consult155Sheet')) &&
      /면허 확인과 배상책임보험 준비/.test(w.text('#consult155Desc')));
    w.esc(); await sleep(160);
    ok('E3 Esc → 상담 시트 닫힘', !w.$('#consult155Sheet').classList.contains('is-open'));
    W.dom.window.close();
  }
  {
    /* 프로덕션 고객 — 프로필 '예약 접수 시간' 슬롯 클릭 → 맥락 담긴 상담 시트 · 예약 준비 토스트/마법사 없음 */
    const W = await boot({ seed: CUSTOMER_SEED });
    const w = helpers(W.window, W.doc);
    w.$('#entryGate').classList.remove('is-open'); await sleep(200);
    w.click(w.$('.tabbar .tabbtn[data-tab="teachers"]')); await sleep(380);
    w.click(w.$('#teacherList [data-teacher-open]')); await sleep(420);
    const slot = w.$('#teacherSlots94 [data-slot94]') || w.$('#teacherSlots94 button');
    const sheetNote = w.text('#teacherSlots94');
    w.click(slot); await sleep(300);
    ok('E4 프로필 시간 슬롯 클릭 — 상담 시트에 선생님·희망시간 맥락 표시 · 예약 마법사/예약 준비 토스트 없음 · 선생님 시트 닫힘',
      w.$('#consult155Sheet').classList.contains('is-open') && w.$('#consult155Ctx').hidden === false &&
      /임현수 선생님/.test(w.text('#consult155Ctx')) && /희망으로 상담 신청을 남겨요/.test(w.text('#consult155Ctx')) &&
      /상담 신청만 받고 있어요/.test(w.text('.toast')) && !/예약을 준비했어요/.test(w.text('.toast')) &&
      !w.$('#bookSheet101').classList.contains('is-open') && !w.$('#teacherSheet').classList.contains('is-open') &&
      /상담 신청을 남길 수 있어요/.test(sheetNote), [w.text('#consult155Ctx'), w.text('.toast')]);
    W.dom.window.close();
  }
  ok('E5 실측 — 390/360 상담 시트 제목 겹침 0 · 잘림 0 · ctx 임현수 선생님 · Esc 닫힘', !!MEASURE && MEASURE.checks.consultOk === true && MEASURE.verdict.consult === true);

  /* ══ F. [P1 v156 검수] 요금·이용 규칙 1번 가격표 5열 맞춤 ══════════ */
  ok('F1 정적 — rules-price157 테이블 · table-layout fixed · 회차권 칸은 상품명만(중복 "· 1회" 제거)',
    /<table class="rules-table rules-price157"><thead><tr><th>회차권<\/th><th>정가<\/th><th>판매가<\/th><th>회당<\/th><th>할인<\/th>/.test(HTML) &&
    /#rulesBody \.rules-price157\{table-layout:fixed;width:100%\}/.test(STYLE) && /esc\(x\.name\) \+ '<\/td>/.test(HTML) && !/esc\(x\.name\) \+ ' · ' \+ x\.sessions/.test(HTML));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('#entryGate [data-login="demo"]')); await sleep(260);
    w.click(w.$('[data-open-rules]')); await sleep(260);
    const tb = w.$('#rulesBody table.rules-price157');
    const ths = tb ? Array.from(tb.querySelectorAll('thead th')).map((x) => x.textContent.trim()) : [];
    const rows = tb ? Array.from(tb.querySelectorAll('tbody tr')).map((r) => Array.from(r.querySelectorAll('td')).map((c) => c.textContent.trim())) : [];
    ok('F2 jsdom — 가격표 5열(회차권·정가·판매가·회당·할인) · 1회권/10회권 행 · 900,000원 · 할인 "-"',
      !!tb && ths.length === 5 && ths[4] === '할인' && rows.length === 2 &&
      rows[0].length === 5 && rows[0].join('|') === '1회권|90,000원|90,000원|90,000원|-' && rows[1].join('|') === '10회권|900,000원|900,000원|90,000원|-', [ths, rows]);
    W.dom.window.close();
  }
  ok('F3 실측 360/390 — 가로 스크롤 0 · 5열 노출 · 15개 셀 잘림 0', !!MEASURE && MEASURE.checks.rulesOk === true && MEASURE.checks.rules['360'].hscroll === false && MEASURE.checks.rules['390'].hscroll === false);

  /* ══ G. [P1 id:246] 수수료 산식 차액 5,000원 — 모든 노출처 통일 ═══ */
  ok('G1 정적 — "…90,000원 = 선생님 지급 70,000원 + 플랫폼 수수료 15,000원 + 운영·결제 5,000원" 3곳 이상(지원 4단계·정산·운영자)',
    (HTML.match(/90,000원 = 선생님 지급 70,000원 \+ 플랫폼 수수료 15,000원 \+ 운영·결제 5,000원/g) || []).length >= 3 &&
    /고객 부담 회당 90,000원 = 선생님 지급 70,000원 \+ 플랫폼 수수료 15,000원 \+ 운영·결제 5,000원/.test(HTML));
  ok('G2 정적 — 정산 카드·차감 안내·수락 요청·내 정보 산식·월별 요약·인쇄·운영자 셀·계약서·주석까지 운영·결제 5,000원 통일',
    /플랫폼 수수료 \(\+ 운영·결제 5,000원\)/.test(HTML) && /원 차감\(회당 20,000원 = 플랫폼 수수료 15,000원 \+ 운영·결제 5,000원\)/.test(HTML) &&
    /· 수수료 15,000원 \+ 운영·결제 5,000원<\/span>/.test(HTML) && /id="tpFeeEq157"/.test(HTML) &&
    /수수료·운영 \(플랫폼 수수료 고정 15,000원 \+ 운영·결제 5,000원\)/.test(HTML) && /settleClause\('운영·결제 5,000원'\)/.test(HTML) &&
    /수수료\(고정 15,000원\) \+ 운영·결제 5,000원/.test(HTML) && /고객 결제 90,000원 = 선생님 지급\(기본 70,000원\) \+ 플랫폼 수수료 15,000원 \+ 운영·결제 5,000원/.test(HTML) &&
    /고객 결제 90,000원 = 선생님 지급 70,000원 \+ 플랫폼 수수료 15,000원\(고정\) \+ 운영·결제 5,000원/.test(HTML));

  /* ══ H. [P1 id:248·249·253] 문구 모순 정리 ═══════════════════════ */
  ok('H1 정적 — 1회권 90일 통일(1회 60분 확정일 30일 0 · 1회 60분 90일 5곳) · 평가 15분 30일 1곳만 유지',
    (HTML.match(/확정일로부터 30일/g) || []).length === 1 && (HTML.match(/결제일로부터 90일 이내 1회 60분 방문 완료/g) || []).length >= 4 &&
    /예약 확정일로부터 30일 이내 1회 15분 평가/.test(HTML));
  ok('H2 정적 — FAQ Q5 · 규칙 §3 지역 = 고양시 일산동구·파주시 바로 매칭 / 덕양구·일산서구·그 밖은 모집 중',
    /지금은 <b>고양시 일산동구·파주시<\/b>에서 바로 매칭이 가능해요\. <b>고양시 덕양구·일산서구<\/b>와 그 밖의 지역은 <b>선생님 모집 중<\/b>/.test(HTML) &&
    /똑똑쌤은 지금 <b>고양시 일산동구·파주시<\/b>에서 바로 방문합니다\. 고양시 덕양구·일산서구와 그 밖의 지역은/.test(HTML) && !/지금은 <b>파주·일산·고양<\/b>/.test(HTML));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('#entryGate [data-login="demo"]')); await sleep(280);
    ok('H3 게이트 닫힘 게스트 문구 — "가입 없이 결제까지" → "지금은 상담 신청만 받아요" · 상품 구매 버튼도 상담 신청',
      w.text('#g68Pill157') === '지금은 상담 신청만 받아요' && /상담 신청/.test(w.text('#g68EvalDesc157')) && !/결제할 수 있어요/.test(w.text('#g68EvalDesc157')) &&
      w.text('#productBuy93') === '상담 신청 · 오픈 알림 받기' && w.text('#gateGuestBook93') === '상담 신청 · 오픈 알림 받기',
      [w.text('#g68Pill157'), w.text('#productBuy93'), w.text('#gateGuestBook93')]);
    w.click(w.$('.tabbar .tabbtn[data-tab="journal"]')); await sleep(160);
    ok('H4 게스트 기록 탭 차단 토스트도 "지금은 상담 신청만 받고 있어요" (가입 없이 예약 문구 잔재 0)',
      /기록\(일지·사진\)은 가입하면 볼 수 있어요\. 지금은 상담 신청만 받고 있어요\./.test(w.text('.toast')) && !/예약은 가입 없이도/.test(w.text('.toast')), w.text('.toast'));
    W.dom.window.close();
  }

  /* ══ I. [P2 id:244·251·259] UX·접근성·표기 마감 ═══════════════════ */
  ok('I1 정적 — 고객센터 공지 행(#csNotice101) · 게스트 공지 빈 안내 · FAQ 약관 탭 scrollTop=0 · #faqBizInfo hidden · 선생님 로그인 불투명',
    /id="csNotice101"/.test(HTML) && /if \(e\.target\.closest\('#csNotice101'\)\) \{ openNotifSheet\(\); return; \}/.test(HTML) &&
    /notif-guest-empty/.test(STYLE) && /fs157\.scrollTop = 0/.test(HTML) && /id="faqBizInfo" hidden/.test(HTML) &&
    /#gateSheet\.auth64\{background:var\(--surface\)!important;-webkit-backdrop-filter:none!important;backdrop-filter:none!important\}/.test(STYLE));
  ok('I2 정적 — 상품 라디오 role=radio/radiogroup · 화살표 키 핸들러 · TtFmt.time 4자리 정규화 · 다음 예약/카드 시간 적용',
    /id="passList" role="radiogroup" aria-label="상품 선택"/.test(HTML) && /role="radio" aria-checked="' \+ on \+ '"/.test(HTML) &&
    /function bindPickArrows157\(\)/.test(HTML) && /e\.key === 'ArrowRight' \|\| e\.key === 'ArrowDown'/.test(HTML) &&
    HTML.indexOf('var c4 = /^(\\d{2})(\\d{2})$/.exec(raw);') !== -1 && /TtFmt\.time\(b\.time \|\| ''\)/.test(HTML) && /TtFmt\.time\(nb\.time \|\| ''\)/.test(HTML));
  ok('I3 정적 — 역할 전환 시트 therapist 미승인 가드(역할 변경 대신 선생님 로그인 시트) · 셀폰 슬롯 각주 게이트 분기 · 탭 전환 hideToastNow 유지',
    /if \(rr === 'therapist' && !teacherAuthorized\(\) && e\.target\.closest\('#roleSheet'\)\) \{/.test(HTML) && /openGateSheet\('teacher'\); \} catch \(eRG157\) \{\}/.test(HTML) &&
    /시간을 고르면 그 시간으로 상담 신청을 남길 수 있어요\./.test(HTML) && /if \(currentTab && currentTab !== name\) \{ try \{ hideToastNow\(\); \}/.test(HTML));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('#entryGate [data-login="demo"]')); await sleep(280);
    /* 상품 라디오 화살표 키 */
    w.click(w.$('[data-p101-opt="p1"]')); await sleep(60);
    const p1 = w.$('[data-p101-opt="p1"]');
    p1.dispatchEvent(new W.window.KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true, cancelable: true })); await sleep(120);
    const afterR = { pick: w.$('.p101-buy').getAttribute('data-p101-pick'), checked: w.$('[data-p101-opt="p10"]').getAttribute('aria-checked'), sum: w.text('#p101Sum') };
    w.$('[data-p101-opt="p10"]').dispatchEvent(new W.window.KeyboardEvent('keydown', { key: 'ArrowLeft', bubbles: true, cancelable: true })); await sleep(120);
    const afterL = { pick: w.$('.p101-buy').getAttribute('data-p101-pick'), checked: w.$('[data-p101-opt="p1"]').getAttribute('aria-checked') };
    ok('I4 상품 라디오 화살표 키 — 1회권→오른쪽→10회권(900,000원) · 왼쪽→1회권 복귀',
      afterR.pick === 'p10' && afterR.checked === 'true' && afterR.sum === '900,000원' && afterL.pick === 'p1' && afterL.checked === 'true', [afterR, afterL]);
    /* TtFmt.time 4자리 */
    ok('I5 TtFmt.time("1030") === "10:30" · "9:30" === "09:30" · "14:00" 유지',
      W.window.__ttokttokModel.fmt.time('1030') === '10:30' && W.window.__ttokttokModel.fmt.time('9:30') === '09:30' && W.window.__ttokttokModel.fmt.time('14:00') === '14:00',
      W.window.__ttokttokModel.fmt.time('1030'));
    /* 고객센터 → 공지사항(게스트) */
    w.click(w.$('#g94QuickChat')); await sleep(260);
    ok('I6 고객센터 화면에 공지사항 행 · 클릭 시 공지사항·안내 시트(상시 안내 카드 · 게스트 빈 안내)',
      w.$('#screen-cs101').classList.contains('is-active') && !!w.$('#csNotice101'));
    w.click(w.$('#csNotice101')); await sleep(160);
    ok('I7 게스트 공지 시트 — 제목 "공지사항 · 안내" · 상시 안내 카드 · 시연 예약 알림 0',
      w.$('#notifSheet').classList.contains('is-open') && /공지사항 · 안내/.test(w.text('#notifTitle')) && !!w.$('#notifPin129') &&
      /표시할 공지가 아직 없어요/.test(w.text('#notifList')) && w.text('#notifReadAll') === '모두 읽음');
    w.esc(); await sleep(140);
    /* FAQ 약관 탭 스크롤 상단 복귀 · 접힘 */
    w.click(w.$('#screen-cs101 [data-mp-faq]')); await sleep(200);
    const sc = w.$('#faqSheet .sheet-scroll');
    sc.scrollTop = 360;
    w.click(w.$('#faqTabs [data-terms="policy"]')); await sleep(120);
    ok('I8 FAQ 약관 탭 전환 → scrollTop 0 복귀 · #faqBizInfo hidden · #gateBiz147 접힘 유지 · 정책 본문 렌더',
      sc.scrollTop === 0 && w.$('#faqBizInfo').hidden === true && !!w.$('#gateBiz147') && w.$('#gateBiz147').open === false &&
      /서비스 이용 기준/.test(w.text('#termsBody')));
    w.esc(); await sleep(140);
    /* 탭 전환 시 토스트 정리 */
    w.click(w.$('.tabbar .tabbtn[data-tab="teachers"]')); await sleep(200);
    const inp = w.$('#homeSearch'); if (inp) { inp.value = 'zzzz없는검색어'; w.fire(inp, 'input'); inp.dispatchEvent(new W.window.KeyboardEvent('keydown', { key: 'Enter', bubbles: true, cancelable: true })); }
    await sleep(220);
    const had = w.$('.toast').classList.contains('is-on');
    w.click(w.$('.tabbar .tabbtn[data-tab="booking"]')); await sleep(140);
    ok('I9 검색 무결과 토스트 후 탭 전환 → 토스트 즉시 정리(.is-on·body.toast-on 0)',
      had && !w.$('.toast').classList.contains('is-on') && !W.doc.body.classList.contains('toast-on'), [had, w.text('.toast')]);
    W.dom.window.close();
  }
  {
    /* 프로덕션 고객 — 내 정보 → (모드 시트) 선생님 계정으로 로그인 → Esc 시 내 정보 유지 */
    const W = await boot({ seed: CUSTOMER_SEED });
    const w = helpers(W.window, W.doc);
    w.$('#entryGate').classList.remove('is-open'); await sleep(200);
    w.click(w.$('.tabbar .tabbtn[data-tab="mypage"]')); await sleep(260);
    w.click(w.$('#mpRoleRow')); await sleep(160);
    w.click(w.$('#roleSheet [data-role-switch="therapist"]')); await sleep(200);
    ok('I10 내정보→선생님 계정으로 로그인 — 역할을 바꾸지 않고 "선생님 로그인" 시트만 (role customer 유지)',
      w.$('#gateSheet').classList.contains('is-open') && w.text('#gateSheetTitle') === '선생님 로그인' &&
      W.window.__ttokttokRole.role === 'customer' && w.$('#screen-mypage').classList.contains('is-active'));
    w.esc(); await sleep(160);
    ok('I11 Esc 닫으면 홈이 아니라 내 정보(screen-mypage) 그대로 · role customer 유지',
      !w.$('#gateSheet').classList.contains('is-open') && w.$('#screen-mypage').classList.contains('is-active') && W.window.__ttokttokRole.role === 'customer');
    W.dom.window.close();
  }

  /* ══ J. 부팅 안정 ══════════════════════════════════════════════ */
  {
    const W = await boot({ seed: CUSTOMER_SEED });
    ok('J1 프로덕션 부팅 오류 0 · __TT_DEMO156__ 없음 · 진입 게이트 열림', W.st.errors.length === 0 && typeof W.window.__TT_DEMO156__ === 'undefined' && W.doc.querySelector('#entryGate').classList.contains('is-open'), W.st.errors.slice(0, 2));
    W.dom.window.close();
  }

  console.log('\n=== v157 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
})();
