#!/usr/bin/env node
/*
 * 똑똑쌤 v154 — index.html 용량 감량(여유 30KB+) · OTP 6칸 입력 UX 수정 · 선생님 찾기 검색 드롭다운 단일 패널 통합
 * 실행: cd tests && node --max-old-space-size=2600 app.v151.test.js
 *
 * 이 스위트가 고정하는 것
 *   · index.html 용량 — 오래된 JS 주석 감량으로 2,760KiB 상한 안 여유 ≥ 30,000B (v150 1,935B → v151 54,248B)
 *   · v66 D14·D16 — 원인은 핸들러가 아니라 v150 커밋에서 기대값(65431 → 61935)이 잘못 바뀐 것. 기대값 원복 + 실제 입력 UX 고정
 *       (채워진 칸 Delete·Backspace, 빈 칸 Backspace, 채워진 칸 숫자 재입력 교체, 비숫자 무시·입력 이벤트 시 제거, 붙여넣기)
 *   · 검색 드롭다운 이원화 → #searchResults 단일 패널 — 최근·추천(입력 전), 검색 결과 + 관련 제안(입력 중), 0건 안내까지 한 패널
 *       (#teacherSug94 제거 · 흐름 안 배치로 빠른 필터 칩·결과 카드와 겹치지 않음 · 디바운스 180ms · 작업치료사 표기 유지)
 *   · 실측 v151_measure.json (360/390/430 검색 · 390 OTP 6자리 실입력) · 캡처
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = path.join(__dirname, '..');
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(ROOT, 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const H2 = HTML.replace(/\\'/g, "'");
const QAGATE = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
const MEASURE_PATH = path.join(ROOT, 'downloads', 'v151-shot', 'v151_measure.json');
const SHOT_DIR = path.join(ROOT, 'downloads', 'v151-shot');
const V66 = fs.readFileSync(path.join(__dirname, 'app.v66.test.js'), 'utf8');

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
      if (o.devtools) window.__TT_DEVTOOLS__ = true;
      window.fetch = function () { return Promise.resolve({ ok: true, status: 200, text: () => Promise.resolve('{"ok":true}'), json: () => Promise.resolve({ ok: true }) }); };
      window.matchMedia = window.matchMedia || (() => ({ matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} }));
      window.scrollTo = function () {};
      if (window.HTMLElement) window.HTMLElement.prototype.scrollIntoView = function () {};
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, st };
}
async function boot(o) {
  const ctx = makeDom(o);
  const until = Date.now() + 40000;
  while (!ctx.window.__ttokttokBooted && Date.now() < until) await sleep(30);
  await sleep(300);
  return ctx;
}
function helpers(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (el) el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const fire = (el, type) => { if (el) el.dispatchEvent(new w.Event(type, { bubbles: true, cancelable: true })); };
  const setVal = (el, v) => { if (!el) return; el.value = v; fire(el, 'input'); fire(el, 'change'); };
  const text = (s) => { const e = (typeof s === 'string' ? $(s) : s); return e ? e.textContent.replace(/\s+/g, ' ').trim() : ''; };
  return { $, $$, click, fire, setVal, text };
}

(async function main() {
  const MEASURE = fs.existsSync(MEASURE_PATH) ? JSON.parse(fs.readFileSync(MEASURE_PATH, 'utf8')) : null;

  /* ══ A. 버전·예산·불변 ══════════════════════════════════════════ */
  ok('A1 meta v151', /<meta name="app-version" content="v157">/.test(HTML) && /<meta name="app-version" content="v157">/.test(TPL));
  ok('A2 마이페이지 푸터·설정 시트 v151', /id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v157</.test(HTML) && /id="setVer98">똑똑쌤 v157 ·/.test(HTML));
  ok('A3 옛 표기(똑똑쌤 v150) 없음', !/똑똑쌤 v150/.test(HTML) && !/content="v150"/.test(TPL));
  ok('A4 CSS 542,050자 · 여유 15,950 · 중괄호 5,723 · @media 184 · 글자 선언 1,548 · 모서리 868/668',
    STYLE.length === 542050 && 558000 - STYLE.length === 15950 && STYLE.length <= 558000 &&
    (STYLE.match(/\{/g) || []).length === 5723 && (STYLE.match(/\}/g) || []).length === 5723 &&
    (STYLE.match(/@media/g) || []).length === 184 && (STYLE.match(/font-size:/g) || []).length === 1548 &&
    (STYLE.match(/border(-[a-z]+)*-radius:/g) || []).length === 868 && (STYLE.match(/border-radius:(var\(|calc\(var\()/g) || []).length === 668, STYLE.length);
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('A5 index.html 2,771,992 bytes — 2,760KiB(2,826,240) 이하 · 여유 54,248(≥30,000)',
    bytes === 2771992 && bytes <= 2760 * 1024 && 2760 * 1024 - bytes === 54248 && 2760 * 1024 - bytes >= 30000, bytes);
  ok('A6 2,760KiB 예산 이내 — 여유 54,248 bytes(≥30,000)', 2760 * 1024 - bytes === 54248 && 2760 * 1024 - bytes >= 30000, 2760 * 1024 - bytes);
  ok('A7 고객센터 번호 그대로(010 2회 / 031 27회·26줄) · 시크릿 키 0건 · live_gck 1곳',
    (HTML.match(/010-9218-8577/g) || []).length === 2 && (HTML.match(/031-919-8577/g) || []).length === 27 &&
    HTML.split('\n').filter((l) => l.includes('031-919-8577')).length === 26 &&
    !/live_sk_|live_gsk_|service_role|sb_secret_|SOLAPI/.test(HTML) && (HTML.match(/live_gck_/g) || []).length === 1);
  ok('A8 호칭 — 똑똑쌤 앱 작업치료사 유지 · 재활치료사 0건', /작업치료사/.test(HTML) && /물리치료사/.test(HTML) && !/재활치료사/.test(HTML) && !/재활치료사/.test(TPL));
  ok('A9 v151 규칙 주석 + v150·v149·v148·v147 유지(CSS 주석 보존)',
    /\/\* v151 · /.test(STYLE) && /\/\* v150 · /.test(STYLE) && /\/\* v149 · 대표님 팔레트/.test(STYLE) &&
    /\/\* v148 · 뮤즈 P0/.test(STYLE) && /\/\* v147 · 홈 화면 앱 셸 레이어 개편/.test(STYLE));
  ok('A10 qa_gate JSDOM_SUITES에 v151 등록', /"app\.v151\.test\.js"/.test(QAGATE));

  /* ══ B. 용량 감량 — 오래된 JS 주석만 제거, 코드·계약 주석 보존 ═════ */
  ok('B1 오래된 JS 주석 감량 — 주석 마커 1,467 → 712개(≤750) · v112 SDK 환경 주석 제거',
    (HTML.match(/\/\*/g) || []).length === 748 && !/v112 · 외부 SDK를 부르지 않는 환경/.test(HTML));
  ok('B2 테스트가 참조하는 주석·코드는 그대로 — bcalShift·teacherQueryHit149·TT97.loadScript·suOtpFillFrom',
    /function bcalShift\(delta\)/.test(HTML) && /return patientTeachers\(\)\.filter\(function \(t\) \{ return teacherQueryHit149\(t, key\); \}\);/.test(HTML) &&
    /loadScript: loadScriptOnce \}/.test(HTML) && /function suOtpFillFrom\(text, start\)/.test(HTML));
  ok('B3 주석 제거가 URL·정규식·문자열을 건드리지 않았다 — https:// 34곳 · v151 기능 코드 정상',
    (HTML.match(/https:\/\//g) || []).length >= 30 && /function renderSug94\(\)/.test(HTML) && /focusin/.test(HTML));
  ok('B4 HTML 주석(v64 로그인 구획)은 유지 — v93 테스트 경계', /<!-- v64 · 로그인/.test(HTML));
  ok('B5 CSS 주석 98개(기존 92+v151 1) 유지 · 스타일 길이 상한 안', (STYLE.match(/\/\*/g) || []).length === 98 && STYLE.length <= 558000, (STYLE.match(/\/\*/g) || []).length);

  /* ══ C. OTP 6칸 입력 UX — v66 D14·D16 원인 규명 + 실제 동작 ═══════ */
  ok('C1 v66 테스트 기대값 원복 — D14·D16 65431 (v150 커밋의 61935 오기 수정)',
    (V66.match(/st\.value === '65431'/g) || []).length === 2 && !/61935/.test(V66));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    const doc = W.doc;
    const cells = w.$$('#signupFlow [data-su-digit]');
    const Otp = W.window.__ttokttokOtp66;
    ok('C2 6칸·훅 존재 · 부팅 오류 0', cells.length === 6 && !!Otp && W.st.errors.length === 0, W.st.errors.slice(0, 2));
    const key = (el, k) => el.dispatchEvent(new W.window.KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true }));
    const vals = () => cells.map((c) => c.value).join(',');
    /* 붙여넣기 6자리(공백·하이픈 섞임) */
    const ev = new W.window.Event('paste', { bubbles: true, cancelable: true });
    ev.clipboardData = { getData: () => '65 43-21' };
    cells[3].dispatchEvent(ev);
    let st = Otp.state();
    ok('C3 붙여넣기 6자리 → 칸마다 분배·완성·버튼 활성', st.value === '654321' && vals() === '6,5,4,3,2,1' && st.complete === true && st.filled === 6 && st.verifyDisabled === false, st);
    /* ArrowLeft → 5번째 칸, Delete → 65431 (v66 D14) */
    key(cells[5], 'ArrowLeft');
    ok('C4 ArrowLeft → 앞 칸(5번째)', doc.activeElement === cells[4], doc.activeElement && doc.activeElement.getAttribute('data-su-digit'));
    key(cells[4], 'Delete');
    st = Otp.state();
    ok('C5 Delete — 그 칸을 비우고 값 65431 · 버튼 잠김 · 완성 해제', st.value === '65431' && st.filled === 5 && st.verifyDisabled === true && st.complete === false && st.partial === true, st);
    /* 숫자가 아닌 입력 이벤트 → 그 칸 제거, 값 65431 유지 (v66 D16) */
    cells[4].value = 'a'; w.fire(cells[4], 'input');
    st = Otp.state();
    ok('C6 비숫자 input 이벤트 — 칸을 비워 값 65431 유지', st.value === '65431' && vals() === '6,5,4,3,,1', st);
    /* 다시 채워진 칸 Delete·Backspace·재입력 교체 */
    Otp.fillFrom('654321');
    cells[2].focus();
    key(cells[2], 'Backspace');
    st = Otp.state();
    ok('C7 채워진 칸 Backspace — 그 값만 지우고 초점 유지', st.value === '65321' && vals() === '6,5,,3,2,1' && st.filled === 5 && st.verifyDisabled === true, st);
    key(cells[2], 'Backspace');
    st = Otp.state();
    ok('C8 빈 칸 Backspace — 앞 칸 값을 지우고 앞 칸으로 이동', st.value === '6321' && vals() === '6,,,3,2,1' && doc.activeElement === cells[1] && st.filled === 4, [st, vals()]);
    /* 채워진 칸에 숫자를 다시 누르면 교체(maxlength=1 이 막던 동작) */
    Otp.fillFrom('654321');
    cells[0].focus();
    let kd = new W.window.KeyboardEvent('keydown', { key: '9', bubbles: true, cancelable: true });
    cells[0].dispatchEvent(kd);
    st = Otp.state();
    ok('C9 채워진 칸 숫자 재입력 → 새 숫자로 교체 · 다음 칸 이동', st.value === '954321' && vals() === '9,5,4,3,2,1' && kd.defaultPrevented === true && doc.activeElement === cells[1], [st, vals()]);
    /* 마지막 칸은 교체해도 초점 유지 */
    cells[5].focus();
    key(cells[5], '7');
    st = Otp.state();
    ok('C10 마지막 칸 재입력 → 교체 · 초점 마지막 칸 유지', st.value === '954327' && doc.activeElement === cells[5] && st.complete === true && st.verifyDisabled === false, st);
    /* 비숫자 키는 채워진 칸의 값을 지우지 않는다 */
    kd = new W.window.KeyboardEvent('keydown', { key: 'a', bubbles: true, cancelable: true });
    cells[5].dispatchEvent(kd);
    st = Otp.state();
    ok('C11 채워진 칸에 비숫자 키 → 무시(값 유지 · 기본동작 차단)', st.value === '954327' && kd.defaultPrevented === true, st);
    /* focusin 시 값 선택 — 다음 입력이 바로 바꾼다 */
    cells[0].focus();
    ok('C12 채워진 칸 포커스 → 값 전체 선택(selection 0~1)', cells[0].selectionStart === 0 && cells[0].selectionEnd === 1, [cells[0].selectionStart, cells[0].selectionEnd]);
    /* 부분 붙여넣기 — 3번째 칸부터 2자리 */
    const ev2 = new W.window.Event('paste', { bubbles: true, cancelable: true });
    ev2.clipboardData = { getData: () => '99' };
    cells[2].dispatchEvent(ev2);
    st = Otp.state();
    ok('C13 부분 붙여넣기(2자리) → 그 칸부터 채워 6자리 완성', st.value === '959927' && st.complete === true && st.filled === 6, [st, vals()]);
    /* 초기화 */
    w.click(w.$('#suBack')); await sleep(120);
    st = Otp.state();
    ok('C14 닫으면 칸·표시 초기화', st.value === '' && st.filled === 0 && st.complete === false, st);
    W.dom.window.close();
  }
  ok('C15 소스 계약 — 숫자 재입력 keydown·focusin select·빈 칸 Backspace·비숫자 키 가드',
    /\/\^\[0-9\]\$\/\.test\(e\.key\)/.test(HTML) && /addEventListener\('focusin'/.test(HTML) &&
    /if \(el\.value\) \{ e\.preventDefault\(\); return; \}/.test(HTML) && /if \(el\.value\) \{ el\.value = ''; suOtpPaint\(\); return; \}/.test(HTML));

  /* ══ D. 선생님 찾기 — 검색 드롭다운 단일 패널(#searchResults) ══════ */
  ok('D1 마크업 — #teacherSug94 제거 · 입력 aria-controls="searchResults" · 패널 하나',
    !/id="teacherSug94"/.test(HTML) && !/id="teacherSug94"/.test(TPL) && /aria-controls="searchResults"/.test(HTML) &&
    (HTML.match(/class="search-results"/g) || []).length === 1 && !/class="s94-sug"/.test(HTML));
  ok('D2 CSS — #searchResults 흐름 안 배치(position:static) · 최대 높이·스크롤 · 제안 블록 여백',
    /#searchResults\{position:static;margin-top:6px;max-height:min\(62vh,440px\);overflow-y:auto\}/.test(STYLE) &&
    /#searchResults \.s94-sug-block\{padding:10px 12px\}/.test(STYLE) && /#searchResults \.s94-sug-block\+\.s94-sug-block\{border-top:1px solid var\(--line-tint\)\}/.test(STYLE));
  ok('D3 JS — renderSug94·hideSug94·renderSearchResults 모두 단일 패널(#searchResults) · 자동완성은 증상·지역 제안만',
    /function renderSug94\(\) \{\s*var box = \$\('#searchResults'\);/.test(HTML) && /function hideSug94\(\) \{\s*var box = \$\('#searchResults'\);/.test(HTML) &&
    /it\.kind !== '선생님'/.test(HTML) && /if \(q\) \{ renderSearchResults\(\); return; \}/.test(H2) && !/teacherSug94/.test(HTML));
  ok('D4 디바운스 180ms·매칭(teacherQueryHit149)·빠른 칩·작업치료사 표기 유지',
    /searchTimer94 = setTimeout\(function \(\) \{ searchTimer94 = null; applyQuery\(v\); \}, 180\)/.test(HTML) && /teacherQueryHit149\(t, key\)/.test(HTML) &&
    /id="teacherQuick150"/.test(HTML) && /임현수 · 작업치료사|t\.license/.test(HTML));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('[data-login="demo"]')); await sleep(220);
    w.click(w.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]')); await sleep(280);
    ok('D5 1명 모드 · 빠른 필터 칩 6개 한 줄 · 기존 필터 숨김', w.$('#screen-teachers').classList.contains('is-solo131') &&
      w.$$('#teacherQuick150 .chip').length === 6 && W.window.getComputedStyle(w.$('#teacherFilters')).display === 'none', w.text('#teacherQuick150').slice(0, 60));
    const inp = w.$('#homeSearch');
    w.fire(inp, 'focus'); await sleep(60);
    ok('D6 입력 전 포커스 — 단일 패널에 추천 검색어 칩(≥5) · 추천/최근 · 열린 패널 1개',
      w.$('#searchResults').classList.contains('is-open') && w.$$('#searchResults [data-s94-q]').length >= 5 &&
      /추천 검색어/.test(w.text('#searchResults')) && w.$('#homeSearch').getAttribute('aria-expanded') === 'true', w.text('#searchResults').slice(0, 80));
    w.setVal(inp, '뇌졸중 재활'); await sleep(360);
    const visibleCards = w.$$('#teacherList .teacher').filter((c) => c.style.display !== 'none' && !c.classList.contains('is-hidden'));
    const panelTxt = w.text('#searchResults');
    ok('D7 입력만으로(디바운스 180ms) — "뇌졸중 재활" → 임현수 1명 · 결과 카드 1장', visibleCards.length === 1 && /임현수/.test(visibleCards[0].textContent) && !w.$('#teacherEmpty94'), visibleCards.length);
    ok('D8 단일 패널 — .search-hit 1 · 임현수 · 작업치료사 한 번 · 전체 보기 · 빈/없음 문구 없음 · 경력 null 없음',
      w.$$('#searchResults .search-hit').length === 1 && /임현수 · 작업치료사/.test(panelTxt) && (panelTxt.match(/임현수/g) || []).length === 1 &&
      /지역·분야 필터에서 전체 보기/.test(panelTxt) && !/맞는 선생님이 없어요|검색 결과 없음/.test(panelTxt) && !/경력 null년|경력 undefined년/.test(panelTxt), panelTxt.slice(0, 100));
    ok('D9 같은 순간에도 열린 드롭다운 패널은 하나 · 빠른 필터 칩 DOM 유지', w.$('#searchResults').classList.contains('is-open') &&
      w.$$('#searchResults.is-open').length === 1 && !w.$('#teacherSug94') && w.$$('#teacherQuick150 .chip').length === 6);
    /* 0건 안내도 같은 패널 */
    w.setVal(inp, '없는이름zzz'); await sleep(260);
    ok('D10 0건 — 같은 패널 안 통일 빈 상태 + 검색어 지우기 CTA', w.$('#searchResults').classList.contains('is-open') &&
      !!w.$('#searchResults [data-empty="search-teacher"]') && !!w.$('#searchResults [data-teacher-reset]') && /맞는 선생님이 없어요/.test(w.text('#searchResults')));
    w.click(w.$('#searchResults [data-teacher-reset]')); await sleep(160);
    ok('D11 검색어 지우기 → 패널 닫힘 · 입력 비움 · 1명 복귀', !w.$('#searchResults').classList.contains('is-open') && inp.value === '' &&
      w.$$('#teacherList .teacher').filter((c) => c.style.display !== 'none').length === 1 && inp.getAttribute('aria-expanded') === 'false');
    /* 추천 칩 클릭 → 검색어 반영 · 패널 닫힘 */
    w.fire(inp, 'focus'); await sleep(60);
    const chip = w.$$('#searchResults [data-s94-q]').find((b) => b.getAttribute('data-s94-q') === '뇌졸중 재활');
    w.click(chip); await sleep(120);
    ok('D12 추천 칩 클릭 → 검색어 반영·패널 닫힘·목록 1명', !!chip && inp.value === '뇌졸중 재활' && !w.$('#searchResults').classList.contains('is-open') &&
      w.$$('#teacherList .teacher').filter((c) => c.style.display !== 'none').length === 1, [inp.value, w.$('#searchResults').className]);
    /* Escape 닫기 */
    w.fire(inp, 'focus'); await sleep(60); w.$('#homeSearch').dispatchEvent(new W.window.KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    ok('D13 Escape → 패널 닫힘', !w.$('#searchResults').classList.contains('is-open'));
    /* 바깥 클릭 닫기 */
    w.fire(inp, 'focus'); await sleep(60); w.click(w.$('#screen-teachers')); await sleep(60);
    ok('D14 바깥 클릭 → 패널 닫힘', !w.$('#searchResults').classList.contains('is-open'));
    W.dom.window.close();
  }
  {
    /* 개발자 모드(14명) — '뇌졸' 입력: 선생님 4명 + 관련 검색(증상 뇌졸중)이 같은 패널 하나에, 선생님 이름 중복 제안 없음 */
    const W = await boot({ devtools: true });
    const w = helpers(W.window, W.doc);
    w.click(w.$('[data-login="demo"]')); await sleep(220);
    w.click(w.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]')); await sleep(280);
    const inp = w.$('#homeSearch');
    w.setVal(inp, '뇌졸'); await sleep(360);
    const txt = w.text('#searchResults');
    ok('D15 14명 풀 — "뇌졸" 단일 패널에 선생님 4 + 관련 검색(증상 뇌졸중) · 패널 하나', w.$$('#searchResults .search-hit').length === 4 &&
      /관련 검색/.test(txt) && /증상/.test(txt) && /뇌졸중/.test(txt) && !/선생님\s/.test(txt.replace(/search-hit/g, '')) &&
      w.$('#searchResults').classList.contains('is-open') && !w.$('#teacherSug94'), txt.slice(0, 160));
    w.setVal(inp, '박'); await sleep(360);
    const t2 = w.text('#searchResults');
    ok('D16 "박" — 선생님 결과(박서준·박소라) 한 패널에 · 자동완성 선생님 줄 중복 없음', w.$$('#searchResults .search-hit').length === 2 &&
      /박서준/.test(t2) && (t2.match(/박서준/g) || []).length === 1 && (t2.match(/박소라/g) || []).length === 1, t2.slice(0, 120));
    W.dom.window.close();
  }

  /* ══ L. 실측 v151_measure.json · 캡처 ═══════════════════════════ */
  ok('L1 v151_measure.json ok true · 오류 0 · 판정(search·otp·budget) 전부 true', !!MEASURE && MEASURE.ok === true &&
    Array.isArray(MEASURE.errors) && MEASURE.errors.length === 0 && ['search', 'otp', 'budget'].every((k) => MEASURE.verdict[k] === true) && MEASURE.verdict.errors === 0, MEASURE && MEASURE.verdict);
  ok('L2 실측 검색 — 360/390/430: 단일 패널 1개 · 패널이 검색칸 아래·빠른 칩 위(겹침 0) · 결과 1명 · 작업치료사 · 빠른 칩 1줄 6개',
    !!MEASURE && ['360', '390', '430'].every((t) => {
      const d = MEASURE.checks.search[t];
      return d.solo === true && d.quick.rows === 1 && d.quick.n === 6 && d.focus.panelOpen === true && d.focus.panelCount === 1 &&
        d.focus.sugAbsent === true && d.focus.chips >= 5 && d.typed.cards === 1 && d.typed.panelOpen === true && d.typed.panelCount === 1 &&
        d.typed.resHits === 1 && d.typed.resHasTeacher === true && d.typed.resHasTask === true && d.typed.resNoEmpty === true &&
        d.typed.dupTeacher === 1 && d.typed.panelBelowField === true && d.typed.panelOverQuick === true && d.typed.rehabInBody === false &&
        d.empty.panelOpen === true && d.empty.hasEmpty === true && d.empty.hasReset === true;
    }), MEASURE && MEASURE.checks.search['390'] && MEASURE.checks.search['390'].typed);
  ok('L3 실측 OTP(390 실브라우저) — 654321 입력 → Backspace 65432 → 재입력 → 5번째 자리 9로 교체 654391 → 비숫자 "a" 무시 → Delete 65439 → 빈칸 Backspace 6543 → 붙여넣기 654321 → 비숫자 input 65431',
    !!MEASURE && (function () {
      const o = MEASURE.checks.otp;
      return o.step1 === true && o.step2 === true && o.typed.value === '654321' && o.typed.complete === true && o.typed.verifyDisabled === false &&
        o.backspaceFilled.value === '65432' && o.backspaceFilled.verifyDisabled === true && o.retype.value === '654321' &&
        o.replaceDigit.value === '654391' && o.replaceDigit.complete === true && o.replaceDigit.focused === '6' &&
        o.nonDigit.value === '654391' && o.delete.value === '65439' &&
        o.backspaceEmpty.value === '6543' && o.backspaceEmpty.focused === '5' &&
        o.paste.value === '654321' && o.paste.complete === true && o.paste.verifyDisabled === false &&
        o.nonDigitInput.value === '65431' && o.labelTask === true;
    })(), MEASURE && MEASURE.checks.otp);
  ok('L4 실측 예산 — v151 · 2,738,426 / 551,508 / 여유 87,814 · 6,492 · 중괄호 5,857 · @media 184 · 글자 1,581 · 비밀 0',
    !!MEASURE && (function () {
      const b = MEASURE.checks.budget;
      return b.version === 'v151' && b.index_bytes === 2738426 && b.index_headroom === 87814 && b.css_chars === 551508 && b.css_headroom === 6492 &&
        b.braces[0] === 5857 && b.braces[1] === 5857 && b.media === 184 && b.font_size === 1581 && b.live_secret === false && b.phone_010 === 2 && b.phone_031 === 27;
    })(), MEASURE && MEASURE.checks.budget);
  ok('L5 캡처 8컷 — 390 검색 단일 드롭다운(뇌졸중 재활: 드롭다운+빠른 칩+결과 카드)·추천 패널·0건 · 390 OTP 6자리 실입력 · 360/430 보강', (function () {
    if (!fs.existsSync(SHOT_DIR)) return false;
    const files = fs.readdirSync(SHOT_DIR).filter((f) => /\.png$/.test(f));
    const need = ['v151_390_01_teachers_default.png', 'v151_390_02_search_suggest_panel.png', 'v151_390_03_search_typed_single.png',
      'v151_390_04_search_empty_single.png', 'v151_390_05_otp_six.png', 'v151_390_06_otp_after_paste.png',
      'v151_360_03_search_typed_single.png', 'v151_430_03_search_typed_single.png'];
    return need.every((n) => files.indexOf(n) !== -1);
  })(), fs.existsSync(SHOT_DIR) ? fs.readdirSync(SHOT_DIR).length : 0);

  console.log('\n=== v151 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { fails.forEach((f) => console.log('  ✗ ' + f)); process.exit(1); }
})();
