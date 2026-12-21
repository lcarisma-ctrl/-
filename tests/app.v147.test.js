#!/usr/bin/env node
/*
 * 똑똑쌤 v147 — 홈 화면 앱 셸 레이어 개편 (jsdom + 실측 v147_measure.json)
 * 실행: cd tests && /workspace/.tools/node-v22.14.0-linux-x64/bin/node app.v147.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 첫 화면 앱 셸 — 하단 탭바(홈·선생님·예약·기록·내 정보) 노출 · 탭 동선(선생님→둘러보기, 예약·기록·내 정보→가입 시트)
 *   · 사업자 정보 텍스트 벽 → 접힘형 <details> '사업자 정보 · 법적 안내' (#gateBizInfo 원문·.nb 5개 유지, 기본 닫힘)
 *   · 중복 CTA 정리 — '방문 재활 예약' 바로가기 타일 제거, 바로가기 3칸 한 줄(.g94-grid147)
 *   · 게스트 홈 — 슬림 띠 · 첫 화면 가림 0(360/390/430) · 하단 채움(이용 방법 3단계·안심 안내 3행·방문 정보 칩) · 마지막 줄 여유
 *   · 헤더 sticky(.app overflow-x clip) — 스크롤해도 헤더 top 0
 *   · 처음 안내 — 지금 단계 높이만큼만(view 높이 = 활성 단계 높이) · 카드↔점·버튼 간격 ≤ 24px (360/390/430)
 *   · 게스트 고객센터 — 시드 콜백(CB-…·cb-demo-1) 숨김 · 전화 예약 카드 글자 폭·줄바꿈(1~2줄, 360/390/430)
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = path.join(__dirname, '..');
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(ROOT, 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const QAGATE = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
const MEASURE_PATH = path.join(ROOT, 'downloads', 'v147-shot', 'v147_measure.json');
const SHOT_DIR = path.join(ROOT, 'downloads', 'v147-shot');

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
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/' + (o.search || '?intro=0&skipTutorial=1'),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(window) {
      window.__TT_DEVTOOLS__ = true;
      window.fetch = function () { return Promise.resolve({ ok: false, status: 404, text: () => Promise.resolve('{}') }); };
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
  const text = (s) => { const e = (typeof s === 'string' ? $(s) : s); return e ? e.textContent.replace(/\s+/g, ' ').trim() : ''; };
  return { $, $$, click, text };
}

(async function main() {
  const MEASURE = fs.existsSync(MEASURE_PATH) ? JSON.parse(fs.readFileSync(MEASURE_PATH, 'utf8')) : null;

  /* ══ A. 버전·예산·불변 ══════════════════════════════════════════ */
  ok('A1 meta v147', /<meta name="app-version" content="v147">/.test(HTML) && /<meta name="app-version" content="v147">/.test(TPL));
  ok('A2 마이페이지 푸터·설정 시트 v147', /id="mpVer121">검증된 재활 선생님이 집으로 · 똑똑쌤 v147</.test(HTML) && /id="setVer98">똑똑쌤 v147 ·/.test(HTML));
  ok('A3 옛 표기(똑똑쌤 v146) 없음', !/똑똑쌤 v146/.test(HTML) && !/content="v146"/.test(TPL));
  ok('A4 CSS 548,570자(v146 541,750 + v147 규칙 6,599) · 여유 9,430 · 중괄호 5,830 · @media 183 · 글자 선언 1,580',
    STYLE.length === 548570 && 558000 - STYLE.length === 9430 && STYLE.length <= 558000 &&
    (STYLE.match(/\{/g) || []).length === 5830 && (STYLE.match(/\}/g) || []).length === 5830 &&
    (STYLE.match(/@media/g) || []).length === 183 && (STYLE.match(/font-size:/g) || []).length === 1580, STYLE.length);
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('A5 index.html 2,760KiB(2,826,240) 이하 · 2,822,873 bytes(여유 3,367)', bytes <= 2760 * 1024 && bytes === 2822873, bytes);
  ok('A6 고객센터 번호 그대로(010 2회 / 031 27회·26줄) · 시크릿 키 0건 · live_gck 1곳',
    (HTML.match(/010-9218-8577/g) || []).length === 2 && (HTML.match(/031-919-8577/g) || []).length === 27 &&
    HTML.split('\n').filter((l) => l.includes('031-919-8577')).length === 26 &&
    !/live_sk_|live_gsk_|service_role|sb_secret_|SOLAPI/.test(HTML) && (HTML.match(/live_gck_/g) || []).length === 1);
  ok('A7 v147 규칙 주석 + v146·v145 규칙 유지',
    /\/\* v147 · 홈 화면 앱 셸 레이어 개편/.test(STYLE) && /\/\* v146 · 날짜 칩/.test(STYLE) && /\/\* v145 · P1-1 주소 요약/.test(STYLE));

  /* ══ B. 첫 화면 앱 셸 (탭바 · 사업자 정보 접힘 · 3칸 바로가기) ═══════ */
  ok('B1 CSS — 게이트 안 탭 막대(.g147t) 하단 고정 62px · gate-inner 탭 자리 패딩(82px · ≥520 96px)',
    /\.g147t\{position:fixed!important;left:12px!important;right:12px!important;top:auto!important;bottom:calc\(10px \+ env\(safe-area-inset-bottom\)\)!important;transform:none!important;width:auto!important;max-width:none!important;height:62px!important;z-index:5\}/.test(STYLE) &&
    /#entryGate \.gate-inner\{justify-content:space-between;padding-bottom:calc\(82px \+ env\(safe-area-inset-bottom\)\)\}/.test(STYLE) &&
    /@media\(min-width:520px\)\{#entryGate \.gate-inner\{justify-content:flex-start;padding-bottom:calc\(96px \+ env\(safe-area-inset-bottom\)\)\}\.g147t\{left:calc\(50% - 203px\)!important;right:auto!important;width:406px!important\}\}/.test(STYLE) &&
    /@media\(min-width:1024px\)\{#entryGate \.gate-inner\{padding-bottom:calc\(96px \+ env\(safe-area-inset-bottom\)\)\}\}/.test(STYLE));
  ok('B2 CSS — 바로가기 3칸(.g94-grid147) · 접힘형 사업자 정보 summary 44px',
    /#entryGate \.g94-grid147\{grid-template-columns:repeat\(3,minmax\(0,1fr\)\);gap:6px\}/.test(STYLE) &&
    /#entryGate \.gate-biz147>summary\{[^}]*min-height:44px/.test(STYLE) &&
    /#entryGate \.gate-biz147\[open\]>summary::after\{transform:rotate\(-135deg\)\}/.test(STYLE));
  ok('B3 HTML — 바로가기 타일 3개(방문 재활 예약 중복 타일 #g94QuickBook 제거) · 유일한 1차 행동 #gateCta',
    !/id="g94QuickBook"/.test(HTML) && /class="g94-grid g94-grid147"/.test(HTML) &&
    ['g94QuickTeachers', 'g94QuickBookings', 'g94QuickChat'].every((id) => new RegExp('id="' + id + '"').test(HTML)) &&
    (HTML.match(/class="g94-q"/g) || []).length === 3 && /id="gateCta"/.test(HTML) &&
    /id="g94BookTitle">방문 재활 예약</.test(HTML));
  ok('B4 HTML — 사업자 정보 <details> 기본 닫힘 · #gateBizInfo·.nb 5개·원문 그대로 · 의료기관 아님 안내 유지',
    /<details class="gate-biz147" id="gateBiz147"><summary>사업자 정보 · 법적 안내<\/summary><p class="gate-legal">똑똑쌤은 의료기관이 아니며 의료행위를 제공하지 않습니다\.<br><span id="gateBizInfo">/.test(HTML) &&
    !/<details[^>]*id="gateBiz147"[^>]*\bopen\b/.test(HTML) &&
    /<span class="nb">225-05-54959<\/span>/.test(HTML) && /<span class="nb">031-919-8577<\/span>/.test(HTML) && /상호 똑똑쌤 · 대표 임현수/.test(HTML));
  ok('B5 a11y 계약 유지 — #appRoot 는 게이트 열림 동안 그대로 inert(배경 잠금 코드 그대로) · 첫 화면 탭은 게이트 안에 복제한 #gateTabbar147',
    /if \(k\.classList && k\.classList\.contains\('sprite'\)\) continue;\n      out\.push\(k\);/.test(HTML) &&
    /var tb = document\.querySelector\('#appRoot \.tabbar\[data-mode="customer"\]'\);/.test(HTML) &&
    /c\.id = 'gateTabbar147';/.test(HTML) && /c\.className = 'tabbar tabbar94 g147t';/.test(HTML) && /gate\.appendChild\(c\);/.test(HTML) &&
    /function initGateTabbar147\(\)/.test(HTML));
  ok('B6 JS — openGate/closeGate 가 body.gate-open 토글 · #gateTabbar147 탭 동선(홈=머무름 · 선생님=둘러보기 · 예약·기록·내 정보=가입 시트)',
    /document\.body\.classList\.add\('gate-open'\);/.test(HTML) && /document\.body\.classList\.remove\('gate-open'\);/.test(HTML) &&
    /\$\$\('#gateTabbar147 \.tabbtn'\)\.forEach/.test(HTML) &&
    /var gateTab147 = e\.target\.closest\('#gateTabbar147 \[data-gatetab\]'\);/.test(HTML));

  /* ── jsdom — 첫 화면 ─────────────────────────────────────────── */
  const G = await boot();
  const g = helpers(G.window, G.doc);
  ok('B7 부팅 오류 0 · 첫 화면(게이트) 열림 · body.gate-open',
    G.st.errors.length === 0 && g.$('#entryGate').classList.contains('is-open') && G.doc.body.classList.contains('gate-open'), G.st.errors.slice(0, 2));
  ok('B8 첫 화면 게이트 안 탭 막대 #gateTabbar147 — 고객 탭바 복제 5탭(홈·선생님·예약·기록·내 정보) · 홈 선택 · display grid · #appRoot inert 유지 · 진짜 탭바는 #appRoot 안',
    (function () {
      const gt = g.$('#gateTabbar147'); const gtT = g.$$('#gateTabbar147 .tabbtn'); const real = g.$('#appRoot .tabbar[data-mode="customer"]');
      return !!gt && gt.parentElement === g.$('#entryGate') && gtT.length === 5 &&
        gtT.map((b) => b.getAttribute('data-gatetab')).join(',') === 'home,teachers,booking,journal,mypage' &&
        gtT.map((b) => b.getAttribute('aria-label')).join(',') === '홈,선생님,예약,기록,내 정보' &&
        gtT[0].classList.contains('is-active') && gtT.every((b) => !b.hasAttribute('data-tab')) &&
        G.window.getComputedStyle(gt).display === 'grid' && g.$('#appRoot').hasAttribute('inert') &&
        !!real && real.parentElement === g.$('#appRoot') && real.querySelectorAll('.tabbtn').length === 5;
    })());
  const det = g.$('#gateBiz147');
  const bizEl = g.$('#gateBizInfo');
  const bizTxt = bizEl ? bizEl.textContent : '';
  ok('B9 사업자 정보 — details 기본 닫힘 · #gateBizInfo .nb 5개 · __ttokttokBiz82.text 와 원문 일치 · summary 문구',
    !!det && det.tagName === 'DETAILS' && det.open === false &&
    bizEl && bizEl.querySelectorAll('.nb').length === 5 &&
    G.window.__ttokttokBiz82 && G.window.__ttokttokBiz82.text === bizTxt &&
    /상호 똑똑쌤 · 대표 임현수 · 사업자등록번호 225-05-54959/.test(bizTxt) && /031-919-8577/.test(bizTxt) &&
    g.text('#gateBiz147 > summary') === '사업자 정보 · 법적 안내');
  const qbtns = g.$$('#entryGate .g68-quiet button');
  ok('B10 조용한 링크 4개 라벨 그대로(로그인·둘러보기·선생님 로그인·선생님 지원) · 신뢰줄 원문 그대로',
    qbtns.length === 4 && qbtns.map((b) => b.textContent.trim()).join('|') === '로그인|둘러보기|선생님 로그인|선생님 지원' &&
    g.text('#gateTrust92') === '특허 제10-2490501호 보유 · 지식경제부(현 산업통상자원부) 국가 R&D 사업 연구원 출신이 직접 개발');
  const tiles = g.$$('#entryGate .g94-q');
  ok('B11 바로가기 3칸 라벨(선생님 찾기·내 예약·회차권·상담·문의) · 예약 중복 타일 0',
    tiles.length === 3 &&
    tiles.map((b) => b.querySelector('b').textContent.trim()).join('|') === '선생님 찾기|내 예약·회차권|상담·문의' &&
    !tiles.some((b) => /^방문 재활 예약$/.test(b.querySelector('b').textContent.trim())));
  ok('B12 사업자 정보 접힘 — 펼치면 .gate-legal 이 보이는 <details> 안에 있고, 다른 법적 고지 경로(#faqBizInfo·#printFoot·설정 #setBiz101)도 그대로',
    /<details class="gate-biz147" id="gateBiz147"><summary>사업자 정보 · 법적 안내<\/summary><p class="gate-legal">/.test(HTML) &&
    /id="faqBizInfo"/.test(HTML) && /id="printFoot"/.test(HTML) && /id="setBiz101"/.test(HTML) &&
    /#entryGate \.gate-biz147 \.gate-legal\{margin-top:0;padding:0 2px 4px\}/.test(STYLE));
  ok('B13 jsdom — 게이트에서 선생님 탭 → 게이트 닫힘 · 미가입 둘러보기 · 선생님 찾기 화면 · body.gate-open 해제',
    (function () {
      g.click(g.$('#gateTabbar147 [data-gatetab="teachers"]'));
      return true;
    })());
  await sleep(260);
  ok('B14 선생님 탭 동선 결과', !g.$('#entryGate').classList.contains('is-open') && !G.doc.body.classList.contains('gate-open') &&
    G.window.__ttokttokRole && G.window.__ttokttokRole.role === 'guest' && g.$('#screen-teachers').classList.contains('is-active'),
    [G.window.__ttokttokRole && G.window.__ttokttokRole.role, g.$('#screen-teachers').className]);
  ok('B15 게이트 닫힌 뒤 배경 잠금 해제 — #appRoot inert 해제 · 진짜 고객 탭바 정상', !g.$('#appRoot').hasAttribute('inert') &&
    !g.$('.tabbar[data-mode="customer"]').hasAttribute('inert') && g.$('.tabbar[data-mode="customer"]').style.display !== 'none');
  G.dom.window.close();

  /* ── 첫 화면 탭 → 가입(로그인) 시트 ─────────────────────────── */
  for (const tab of ['booking', 'journal', 'mypage']) {
    const T = await boot();
    const t = helpers(T.window, T.doc);
    t.click(t.$('#gateTabbar147 [data-gatetab="' + tab + '"]'));
    await sleep(260);
    ok('B16 첫 화면 ' + tab + ' 탭 → 가입/로그인 시트 · 게이트 유지 · 게이트에 닫힘 플래그 유지',
      t.$('#gateSheet').classList.contains('is-open') && t.$('#entryGate').classList.contains('is-open') &&
      T.doc.body.classList.contains('gate-open'), [tab, t.$('#gateSheet').className]);
    T.dom.window.close();
  }

  /* ── 로그인/둘러보기 진입 경로 보존 ─────────────────────────── */
  {
    const L = await boot();
    const l = helpers(L.window, L.doc);
    l.click(l.$('#gateSignupLink'));
    await sleep(200);
    ok('B17 로그인 링크 → 시작 시트', l.$('#gateSheet').classList.contains('is-open'));
    L.dom.window.close();
    const D = await boot();
    const d = helpers(D.window, D.doc);
    d.click(d.$('.g68-quiet [data-login="demo"]'));
    await sleep(260);
    ok('B18 둘러보기 → 게스트 홈 · 게이트 닫힘', !d.$('#entryGate').classList.contains('is-open') &&
      D.window.__ttokttokRole && D.window.__ttokttokRole.role === 'guest' && d.$('#guestHome').hidden === false);
    D.dom.window.close();
  }

  /* ══ C. 게스트 홈 — 슬림 띠 · 하단 채움 · sticky ═════════════════ */
  ok('C1 CSS — 헤더 sticky 를 살리는 .app overflow-x clip · 슬림 띠 · 게스트 홈 압축/채움 규칙',
    /\.app\{overflow-x:clip\}/.test(STYLE) &&
    /body\.mode-guest \.guest-bar\{margin:8px 16px 0;padding:4px 6px 4px 12px;border:1px solid var\(--line\);border-radius:var\(--r-md\)/.test(STYLE) &&
    /#guestHome\.g68-guest\{padding:12px 16px 10px\}/.test(STYLE) &&
    /#guestHome \.g68-step-list\{list-style:none;/.test(STYLE) && /#guestHome \.g68-trust\{margin-top:14px;/.test(STYLE) &&
    /#guestHome \.g68-facts\{display:flex;flex-wrap:wrap;gap:6px;margin-top:6px\}/.test(STYLE));
  ok('C2 HTML — 게스트 홈에 이용 방법 3단계 · 안심 안내 3행 · 방문 정보 칩 영역',
    (HTML.match(/id="guestSteps147"/g) || []).length === 1 &&
    (HTML.match(/class="g68-step-n"/g) || []).length === 3 &&
    (HTML.match(/class="g68-trust-row"/g) || []).length === 3 &&
    /id="guestFacts147"/.test(HTML) && /<h1>우리 집 근처 재활 선생님<\/h1>/.test(HTML));
  ok('C3 JS — renderGuestHome 이 방문 지역·가능 시간 칩을 선생님 데이터에서 채운다',
    /var lead147 = patientTeachers\(\)\[0\] \|\| \{\};/.test(HTML) && /lead147\.regions/.test(HTML) &&
    /lead147\.availableSummary/.test(HTML) && /facts147\.hidden = !fh147;/.test(HTML));
  {
    const GU = await boot();
    const gu = helpers(GU.window, GU.doc);
    gu.click(gu.$('#entryGate [data-login="demo"]'));
    await sleep(320);
    ok('C4 jsdom — 게스트 홈 표시 · 회원 홈 숨김 · 역할 guest',
      gu.$('#guestHome').hidden === false && gu.$('.home-body').hidden === true && GU.window.__ttokttokRole.role === 'guest');
    ok('C5 jsdom — 이용 방법 제목 3개(방문 예약·집에서 1:1 평가·회차권 고르고 시작) · 안심 안내 3행',
      gu.$$('#guestSteps147 .g68-step-list li b').map((b) => b.textContent.trim()).join('|') === '방문 예약|집에서 1:1 평가|회차권 고르고 시작' &&
      gu.$$('#guestTrust147 .g68-trust-row b').map((b) => b.textContent.trim()).join('|') === '면허·경력을 확인한 선생님|방문 24시간 전까지 100% 환불|투명한 정찰제 · 이동비 0원');
    const facts = gu.$('#guestFacts147');
    ok('C6 jsdom — 방문 정보 칩(지역·가능 시간·1회 60분)이 데이터로 채워진다',
      !!facts && facts.hidden === false && /(서울|경기|고양|파주|부산|대구|대전|광주)/.test(facts.textContent) && /1회 60분/.test(facts.textContent) &&
      /(평일|주말|오전|오후|\d{2}:\d{2})/.test(facts.textContent), facts ? facts.textContent.trim() : '');
    ok('C7 jsdom — 게스트 홈 선생님 행 유지(data-teacher · 이름 · 프로필 시트) — 기존 계약 보존',
      gu.$$('#guestTeacherList .g68-row').length >= 1 && gu.$$('#guestTeacherList .g68-row').length <= 3 &&
      gu.$$('#guestTeacherList .g68-row').every((r) => r.getAttribute('data-teacher') && /선생님/.test(r.querySelector('b').textContent)));
    ok('C8 jsdom — 게스트 홈 표시 중 JS 오류 0', GU.st.errors.length === 0, GU.st.errors.slice(0, 2));
    GU.dom.window.close();
  }

  /* ══ D. 처음 안내 — 내용 높이만큼만 ════════════════════════════ */
  ok('D1 CSS — 모바일(.tut) 내용 높이 · .tut-view flex 0 · .tut-step max-height none · ≥720 원복',
    /#tutorial\{align-items:flex-start;overflow-y:auto\}/.test(STYLE) &&
    /#tutorial \.tut\{height:auto;min-height:0;flex:0 0 auto\}/.test(STYLE) &&
    /#tutorial \.tut-view\{flex:0 0 auto\}/.test(STYLE) &&
    /#tutorial \.tut-step\{max-height:none\}/.test(STYLE) &&
    /@media\(min-width:720px\)\{#tutorial\{align-items:center;overflow:visible\}#tutorial \.tut-view\{flex:0 1 auto\}#tutorial \.tut-step\{max-height:100%\}\}/.test(STYLE) &&
    /@media\(max-height:700px\) and \(max-width:719px\)\{#tutorial\{align-items:stretch;overflow:hidden\}#tutorial \.tut\{height:100%\}#tutorial \.tut-view\{flex:1 1 auto;min-height:0\}#tutorial \.tut-step\{max-height:100%;overflow-y:auto\}\}/.test(STYLE));
  ok('D2 JS — tutFitHeight 가 열린 안내의 활성 단계 높이만큼 view 높이를 맞춘다(≥720·닫힘은 해제)',
    /function tutFitHeight\(\) \{/.test(HTML) &&
    /if \(!el \|\| !el\.classList\.contains\('is-open'\) \|\| \(W\.innerWidth \|\| 0\) >= 720 \|\| \(W\.innerHeight \|\| 0\) < 700\) \{ viewEl\.style\.height = ''; return; \}/.test(HTML) &&
    /viewEl\.style\.height = \(act && act\.offsetHeight > 0\) \? \(act\.offsetHeight \+ 'px'\) : '';/.test(HTML) &&
    /tutFitHeight\(\);\n  \}\n  function tutOpen\(/.test(HTML));
  {
    const TU = await boot();
    const tu = helpers(TU.window, TU.doc);
    tu.click(tu.$('#entryGate [data-login="demo"]'));
    await sleep(240);
    TU.window.__ttokttokGuide56.openTutorial(false);
    await sleep(120);
    ok('D3 jsdom — 처음 안내 열림 · 1단계 · 2단계 이동', TU.window.__ttokttokGuide56.tutorial().open &&
      TU.window.__ttokttokGuide56.tutorial().step === 1);
    tu.click(TU.doc.querySelector('[data-tut-next]'));
    await sleep(120);
    ok('D4 jsdom — 다음 → 2단계(점 2개 중 2번째 활성)', TU.window.__ttokttokGuide56.tutorial().step === 2 &&
      tu.$$('#tutDots i')[1].className === 'is-on');
    TU.window.__ttokttokGuide56.closeTutorial(false);
    ok('D5 jsdom — 처음 안내 조작 중 JS 오류 0', TU.st.errors.length === 0, TU.st.errors.slice(0, 2));
    TU.dom.window.close();
  }

  /* ══ E. 게스트 고객센터 — 시드 콜백 숨김 · 전화 예약 카드 ═════════ */
  ok('E1 JS — 게스트(비로그인)에게 시드 콜백(cb-demo) 숨김 · setRole 이 카드 상태를 다시 그린다',
    /if \(role === 'guest'\) mine = mine\.filter\(function \(c\) \{ return String\(c\.id \|\| ''\)\.indexOf\('cb-demo'\) !== 0; \}\);/.test(HTML) &&
    /try \{ if \(typeof renderCallBookingCard === 'function'\) renderCallBookingCard\(\); \} catch \(eCb147\) \{\}/.test(HTML));
  ok('E2 CSS — 고객센터 전화 예약 카드 글자 폭(flex 1 1 auto · min-width 0) · 버튼 auto/nowrap',
    /#screen-cs101 \.cb100 \.cb100-t\{flex:1 1 auto;min-width:0\}/.test(STYLE) &&
    /#screen-cs101 \.cb100 \.cb100-btn\{margin-top:0;width:auto;flex:0 0 auto;min-height:40px;padding:0 14px;border-radius:var\(--r-sm\);font-size:var\(--fs-13\);font-weight:700;white-space:nowrap\}/.test(STYLE));
  {
    const CS = await boot();
    const cs = helpers(CS.window, CS.doc);
    ok('E3 jsdom — 시연(고객 기본)에서는 기존 시드 콜백 상태줄 유지(v60 E2 계약)',
      /최근 요청 CB-/.test(cs.text('#callBookingState')), cs.text('#callBookingState'));
    cs.click(cs.$('#entryGate [data-login="demo"]'));
    await sleep(320);
    cs.click(cs.$('#g94QuickChat'));
    await sleep(320);
    ok('E4 jsdom — 게스트 진입·고객센터 → 시드 콜백 숨김 — "이름과 번호만 남기면" 기본 안내 · CB-… 없음',
      cs.$('#screen-cs101').classList.contains('is-active') && /^이름과 번호만 남기면/.test(cs.text('#callBookingState')) &&
      !/CB-\d{6}-\d+|최근 요청/.test(cs.text('#callBookingState')),
      cs.text('#callBookingState'));
    ok('E5 jsdom — 게스트 고객센터 조작 중 JS 오류 0', CS.st.errors.length === 0, CS.st.errors.slice(0, 2));
    CS.dom.window.close();
  }

  /* ══ F. 실측 v147_measure.json (360·390·430) ═════════════════════ */
  ok('F1 v147_measure.json — ok true · 오류 0 · 판정 전부 true · 버전 v147',
    !!MEASURE && MEASURE.ok === true && Array.isArray(MEASURE.errors) && MEASURE.errors.length === 0 &&
    MEASURE.checks.budget.version === 'v147' &&
    MEASURE.verdict && ['layout', 'gate', 'guest', 'tutorial', 'guest_cs', 'tabflow', 'budget'].every((k) => MEASURE.verdict[k] === true) &&
    MEASURE.verdict.errors === 0, MEASURE && MEASURE.verdict);
  ok('F2 예산 실측 — index 2,822,873(여유 3,367) · CSS 548,570(여유 9,430) · 중괄호 5,830 · @media 183 · 글자 1,580',
    !!MEASURE && MEASURE.checks.budget.index_bytes === 2822873 && MEASURE.checks.budget.css_chars === 548570 &&
    MEASURE.checks.budget.css_headroom === 9430 && MEASURE.checks.budget.braces[0] === 5830 && MEASURE.checks.budget.braces[1] === 5830 &&
    MEASURE.checks.budget.media === 183 && MEASURE.checks.budget.font_size === 1580 &&
    MEASURE.checks.budget.live_secret === false && MEASURE.checks.budget.phone_010 === 2 && MEASURE.checks.budget.phone_031 === 27,
    MEASURE && MEASURE.checks.budget);
  ok('F3 첫 화면 실측(360/390/430) — 탭바 게이트 위(z>300) · 탭 5개 ≥44px · gate-bottom 이 탭바 위 · details 기본 닫힘·펼침 가능 · 바로가기 3칸 · 조용한 링크 4개 44px',
    !!MEASURE && ['360', '390', '430'].every((t) => {
      const g = MEASURE.checks.gate[t];
      return g.gateOpen && /gate-open/.test(g.bodyClass) && g.tabbar && g.tabbar.display === 'grid' && g.tabInGate && g.appInert &&
        g.tabs.length === 5 && g.tabs[0].active && g.tabs.every((x) => x.r.h >= 44 && x.r.w >= 44) &&
        g.bottom.b <= g.tabbar.rect.t - 4 && g.giScroll <= g.vh &&
        g.detailsOpenDefault === false && g.bizVisibleNow === false && g.bizNb === 5 &&
        g.openedBizVisible.h > 20 && g.openedBizVisible.nb === 5 && g.closedAgainBizVisible === false &&
        g.tiles.length === 3 && g.tiles.every((x) => x.id !== 'g94QuickBook' && x.r.h <= 96 && x.r.w <= 140 && x.scrollOverX === 0 && x.scrollOverY === 0) &&
        g.quietBtns.length === 4 && g.quietBtns.every((x) => x.r.h >= 44 && x.r.w >= 44 && x.ws === 'nowrap' && x.over === 0) &&
        g.summaryMinH === '44px';
    }), MEASURE && MEASURE.checks.gate['390'] && { tb: MEASURE.checks.gate['390'].tabbar, bottom: MEASURE.checks.gate['390'].bottom });
  ok('F4 게스트 홈 실측(360/390/430) — 첫 화면 가림 0(설명 둘째 줄·선생님 카드·방문 정보 칩 모두 탭바 위) · 슬림 띠 ≤58px · 탭바와 간격 ≥10px 띠 좌우 여백',
    !!MEASURE && ['360', '390', '430'].every((t) => {
      const g = MEASURE.checks.guest_top[t];
      const tb = g.tabbarTop;
      return g.demo.b <= tb && g.rows.every((r) => r.b <= tb) && g.facts && g.facts.b <= tb &&
        g.guestBar.h <= 58 && g.guestBar.l >= 10 && g.guestBar.r <= g.vw - 10 && g.guestBarDisp === 'flex';
    }), MEASURE && ['360', '430'].map((t) => { const g = MEASURE.checks.guest_top[t]; return { t, demoB: g.demo.b, rowsB: g.rows.map((r) => r.b), factsB: g.facts && g.facts.b, tb: g.tabbarTop }; }));
  ok('F5 게스트 홈 실측 — 하단 채움(스크롤 길이 > 화면+300 · 이용 방법 3단계 · 안심 안내 3행) · 끝에서 마지막 줄이 탭바 위 8~90px · 바닥 빈 공간 ≤150px',
    !!MEASURE && ['360', '390', '430'].every((t) => {
      const g = MEASURE.checks.guest_top[t], b = MEASURE.checks.guest_bottom[t];
      const gap = b.tabbarTop - b.fine.b;
      const fineDocB = b.fine.b + b.scrollY;
      return g.scrollH > g.vh + 300 && g.stepItems.length === 3 && g.trustRows.length === 3 &&
        gap >= 8 && gap <= 90 && b.scrollH - fineDocB <= 150;
    }), MEASURE && ['360', '390', '430'].map((t) => { const b = MEASURE.checks.guest_bottom[t]; return { t, gap: b.tabbarTop - b.fine.b, tail: b.scrollH - (b.fine.b + b.scrollY) }; }));
  ok('F6 헤더 sticky 실측(360/390/430) — 400px 스크롤 후에도 header top 0 · position sticky · .app overflow-x clip',
    !!MEASURE && ['360', '390', '430'].every((t) => {
      const s = MEASURE.checks.sticky[t];
      return s.headerPos === 'sticky' && s.scrollY >= 100 && Math.abs(s.header.t) <= 1 && s.appOverflowX === 'clip';
    }), MEASURE && MEASURE.checks.sticky['390'] && { top: MEASURE.checks.sticky['390'].header.t, sy: MEASURE.checks.sticky['390'].scrollY });
  ok('F7 처음 안내 실측(360/390/430) — 1·2단계 모두 카드↔점 간격 10~24px(기존 76~390) · 2단계 view 높이 = 활성 단계 높이(≤2px) · 1단계보다 150px 이상 짧다',
    !!MEASURE && ['360', '390', '430'].every((t) => {
      const t1 = MEASURE.checks.tutorial[t], t2 = MEASURE.checks.tutorial_step2[t];
      const g1 = t1.dots.t - t1.step.b, g2 = t2.dots.t - t2.step.b;
      return t1.open && t1.stepIdx === '1' && t2.stepIdx === '2' && g1 >= 10 && g1 <= 24 && g2 >= 10 && g2 <= 24 &&
        Math.abs(t2.view.h - t2.step.h) <= 2 && t2.view.h < t1.view.h - 150 && t1.btns.b <= t1.vh && t2.btns.b <= t2.vh;
    }), MEASURE && ['360', '390', '430'].map((t) => { const t1 = MEASURE.checks.tutorial[t], t2 = MEASURE.checks.tutorial_step2[t]; return { t, g1: t1.dots.t - t1.step.b, g2: t2.dots.t - t2.step.b, v1: t1.view.h, v2: t2.view.h }; }));
  ok('F8 게스트 고객센터 실측(360/390/430) — 제목·설명 1~2줄 · 글자 폭 ≥140px · 카드 높이 ≤140px · 버튼 nowrap ≥44px · CB-… 0건 · 기본 안내 문구',
    !!MEASURE && ['360', '390', '430'].every((t) => {
      const c = MEASURE.checks.guest_cs[t];
      return [1, 2].includes(c.titleLines) && [1, 2].includes(c.descLines) && c.text.w >= 140 && c.card.h <= 140 &&
        c.btn.h >= 44 && c.btnWs === 'nowrap' && c.anyCbInCard === false && c.anyCbInScreen === false &&
        /^이름과 번호만 남기면/.test(c.stateText) && c.role === 'guest';
    }), MEASURE && ['360', '390', '430'].map((t) => { const c = MEASURE.checks.guest_cs[t]; return { t, w: c.text.w, tl: c.titleLines, dl: c.descLines, h: c.card.h }; }));
  ok('F9 첫 화면 탭 동선 실측(360/390/430) — 선생님→둘러보기 선생님 찾기 · 예약·기록·내 정보→가입 시트(게이트 유지)',
    !!MEASURE && ['360', '390', '430'].every((t) => {
      const f = MEASURE.checks.tabflow[t];
      return f.teachers.gateOpen === false && f.teachers.role === 'guest' && f.teachers.active.indexOf('screen-teachers') !== -1 &&
        f.booking.sheetOpen === true && f.booking.gateOpen === true && f.journal.sheetOpen === true && f.mypage.sheetOpen === true;
    }), MEASURE && MEASURE.checks.tabflow['390']);
  ok('F10 실측 레이아웃 — 360/390/430 × 8상태 모두 가로 넘침 0 · 잘림 0 · 44px 미만 조작 요소 0',
    !!MEASURE && ['360', '390', '430'].every((t) => {
      const L = MEASURE.checks.layout[t];
      return Object.keys(L).length >= 8 && Object.values(L).every((v) => v.over === 0 && v.clipped.length === 0 && v.touchViolCount === 0);
    }), MEASURE && MEASURE.checks.layout['360']);

  /* ══ G. 문서·캡처·등록 ═════════════════════════════════════════ */
  ok('G1 qa_gate 에 app.v147.test.js 등록 · app.v146.test.js 유지',
    /"app\.v147\.test\.js"/.test(QAGATE) && /"app\.v146\.test\.js"/.test(QAGATE));
  const shots = fs.existsSync(SHOT_DIR) ? fs.readdirSync(SHOT_DIR).filter((f) => /\.png$/.test(f)) : [];
  ok('G2 downloads/v147-shot — 360·390·430 첫 화면·게스트 홈·처음 안내·고객센터 컷 + v147_measure.json',
    shots.length >= 24 &&
    ['v147_360_01_gate.png', 'v147_390_01_gate.png', 'v147_430_01_gate.png',
      'v147_360_02_guest_home.png', 'v147_390_02_guest_home.png', 'v147_430_02_guest_home.png',
      'v147_390_02c_guest_bottom.png', 'v147_390_03_tutorial.png', 'v147_390_03b_tutorial_step2.png',
      'v147_390_04_guest_cs.png', 'v147_390_01b_gate_biz_open.png', 'v147_390_05_gate_tab_teachers.png']
      .every((f) => fs.existsSync(path.join(SHOT_DIR, f)) && fs.statSync(path.join(SHOT_DIR, f)).size > 1000), shots.length);
  const DESIGN = fs.existsSync(path.join(ROOT, 'DESIGN-v147.md')) ? fs.readFileSync(path.join(ROOT, 'DESIGN-v147.md'), 'utf8') : '';
  ok('G3 DESIGN-v147.md — 원인·수정·실측(360·390·430) · 예산 548,570 / 2,822,873 · 캡처·측정 파일 · 구형 테스트 정리 기록',
    DESIGN.length > 1500 && /앱 셸/.test(DESIGN) && /탭바/.test(DESIGN) && /사업자 정보/.test(DESIGN) && /sticky/.test(DESIGN) &&
    /처음 안내/.test(DESIGN) && /전화 예약/.test(DESIGN) && /548,570|548570/.test(DESIGN) && /2,822,873|2822873/.test(DESIGN) &&
    /v147_measure\.json/.test(DESIGN) && /downloads\/v147-shot/.test(DESIGN) && /360/.test(DESIGN) && /390/.test(DESIGN) && /430/.test(DESIGN) &&
    /구형|v89|v120|v132/.test(DESIGN), DESIGN.length);

  console.log('\n=== v147 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((x) => console.log(' - ' + x));
    process.exit(1);
  }
})().catch((e) => { console.error(e); process.exit(1); });
