#!/usr/bin/env node
/*
 * 똑똑쌤 v152 — 약관 시트 × 겹침 0 · 게스트 홈 페이드 크림 · 찾기 빠른 필터 칩·카드 균형 · 토스트 여백 · P1 잔여(FAQ 번호·달력 월 이동·주소 현재 위치)
 * 실행: cd tests && /workspace/.tools/node-v22.14.0-linux-x64/bin/node app.v150.test.js
 *
 * 이 스위트가 고정하는 것
 *   · #faqSheet 닫기(×) 가 스크롤 영역 위 헤더 띠 안에만 있다 — 탭·제목과 겹침 0(상단·스크롤 뒤 모두, 360/390/430 실측)
 *   · 게스트 홈 하단 페이드가 크림(#FFF8EF) — 회색(#F4F6F9) 띠가 섞이지 않고 섹션 제목이 잘려 보이지 않는다
 *   · 선생님 찾기 1명 모드 — 1줄 빠른 필터 칩(지역 + 핵심 증상 5), 입력 즉시(디바운스) 필터, 자동완성·검색 결과 드롭다운도 같은 낱말 매칭·같은 출처
 *   · 선생님 카드 균형 — 첫 빈자리 줄 좌우 분산(가로 한 줄) · 예약 접수 알약이 늘어나지 않는다 · 방어적 2줄 안내 → 1줄
 *   · 검색 토스트 ↔ 탭바 24px 여백(+safe-area)
 *   · P1 잔여 — FAQ 번호는 검색해도 항목 원래 번호 · 달력 달 이동 시 선택 날짜를 그 달 안으로 · 주소 '현재 위치'가 TT97.loadScript 로 동작
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = path.join(__dirname, '..');
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(ROOT, 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const QAGATE = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
const H2 = HTML.replace(/\\'/g, "'");   /* 문자열 안 따옴표 이스케이프를 풀어 본 사본 */
const MEASURE_PATH = path.join(ROOT, 'downloads', 'v150-shot', 'v150_measure.json');
const SHOT_DIR = path.join(ROOT, 'downloads', 'v150-shot');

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
      window.fetch = function () { return Promise.resolve({ ok: true, status: 200, text: () => Promise.resolve('{"ok":true,"id":"BK-V150"}'), json: () => Promise.resolve({ ok: true, id: 'BK-V150' }) }); };
      window.matchMedia = window.matchMedia || (() => ({ matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} }));
      window.scrollTo = function () {};
      if (window.HTMLElement) window.HTMLElement.prototype.scrollIntoView = function () {};
      const FIXED = new Date('2026-12-01T01:00:00.000Z').getTime();
      const RealDate = window.Date;
      function FixedDate(...args) { return args.length ? new RealDate(...args) : new RealDate(FIXED); }
      FixedDate.prototype = RealDate.prototype;
      FixedDate.now = () => FIXED;
      FixedDate.parse = RealDate.parse;
      FixedDate.UTC = RealDate.UTC;
      window.Date = FixedDate;
      if (o.geo) {
        Object.defineProperty(window.navigator, 'geolocation', { configurable: true, value: { getCurrentPosition(cb) { cb({ coords: { latitude: 37.7, longitude: 126.8 } }); } } });
        window.kakao = { maps: { load(cb) { cb(); }, services: { Status: { OK: 'OK' }, Geocoder: function () { this.coord2Address = function (lng, lat, cb) { cb([{ roadAddress: { addressName: '경기도 파주시 와석순환로 10' }, address: { addressName: '경기도 파주시 와동동 10', region_1depth_name: '경기', region_2depth_name: '파주시' } }], 'OK'); }; } } } };
      }
    }
  });
  if (o.geo) {
    const sc = dom.window.document.createElement('script');
    sc.id = 'kakaoMaps97';
    dom.window.document.head.appendChild(sc);
  }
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
  const setVal = (el, v) => { if (!el) return; el.value = v; fire(el, 'input'); fire(el, 'change'); };
  const text = (s) => { const e = (typeof s === 'string' ? $(s) : s); return e ? e.textContent.replace(/\s+/g, ' ').trim() : ''; };
  return { $, $$, click, fire, setVal, text };
}

(async function main() {
  const MEASURE = fs.existsSync(MEASURE_PATH) ? JSON.parse(fs.readFileSync(MEASURE_PATH, 'utf8')) : null;

  /* ══ A. 버전·예산·불변 ══════════════════════════════════════════ */
  ok('A1 meta v151', /<meta name="app-version" content="v152">/.test(HTML) && /<meta name="app-version" content="v152">/.test(TPL));
  ok('A2 마이페이지 푸터·설정 시트 v151', /id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v152</.test(HTML) && /id="setVer98">똑똑쌤 v152 ·/.test(HTML));
  ok('A3 옛 표기(똑똑쌤 v150) 없음', !/똑똑쌤 v150/.test(HTML) && !/content="v150"/.test(TPL));
  ok('A4 CSS 538,161자(v151 통합 규칙 +284) · 여유 19,839 · 중괄호 5,676 · @media 181 · 글자 선언 1,540 · 모서리 866/666',
    STYLE.length === 538161 && 558000 - STYLE.length === 19839 && STYLE.length <= 558000 &&
    (STYLE.match(/\{/g) || []).length === 5676 && (STYLE.match(/\}/g) || []).length === 5676 &&
    (STYLE.match(/@media/g) || []).length === 181 && (STYLE.match(/font-size:/g) || []).length === 1540 &&
    (STYLE.match(/border(-[a-z]+)*-radius:/g) || []).length === 866 && (STYLE.match(/border-radius:(var\(|calc\(var\()/g) || []).length === 666, STYLE.length);
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('A5 index.html 2,760KiB(2,826,240) 이하 · 2,728,939 bytes(여유 97,301)', bytes <= 2760 * 1024 && bytes === 2728939, bytes);
  ok('A6 고객센터 번호 그대로(010 2회 / 031 27회·26줄) · 시크릿 키 0건 · live_gck 1곳',
    (HTML.match(/010-9218-8577/g) || []).length === 2 && (HTML.match(/031-919-8577/g) || []).length === 27 &&
    HTML.split('\n').filter((l) => l.includes('031-919-8577')).length === 26 &&
    !/live_sk_|live_gsk_|service_role|sb_secret_|SOLAPI/.test(HTML) && (HTML.match(/live_gck_/g) || []).length === 1);
  ok('A7 v150 규칙 주석 + v149·v148·v147 규칙 유지', /\/\* v150 · /.test(STYLE) && /\/\* v149 · 대표님 팔레트/.test(STYLE) && /\/\* v148 · 뮤즈 P0/.test(STYLE) && /\/\* v147 · 홈 화면 앱 셸 레이어 개편/.test(STYLE));
  ok('A8 qa_gate JSDOM_SUITES에 v150 등록', /"app\.v150\.test\.js"/.test(QAGATE));
  ok('A9 호칭 — 똑똑쌤 앱 작업치료사 유지 · 재활치료사 0건', /작업치료사/.test(HTML) && !/재활치료사/.test(HTML) && !/재활치료사/.test(TPL));

  /* ══ B. 약관 시트 닫기 × — 스크롤 영역 위 헤더 띠 ═════════════════ */
  ok('B1 CSS — #faqSheet 스크롤을 닫기 버튼 아래로(48px) 내려 스크롤 내용이 × 밑을 지나지 않는다',
    /#faqSheet \.sheet-scroll\{margin-top:48px\}/.test(STYLE) && !/#faqSheet \.sheet-close-top/.test(STYLE));
  ok('B2 실측 판정 — terms 겹침 0(360/390/430, 상단·스크롤 뒤)', !!MEASURE && MEASURE.verdict.terms === true);
  ok('B3 실측 — 스크롤 뒤에도 탭 버튼 3개 겹침 0px² · × 오른쪽 아래로 탭이 빠진다',
    !!MEASURE && ['360', '390', '430'].every((t) => {
      const d = MEASURE.checks.terms[t];
      return d.top.tabsOverlap === 0 && d.scrolled.tabsOverlap === 0 && d.scrolled.scrollTop > 0 &&
        d.scrolled.buttons.every((b) => b.overlap === 0) && d.scrolled.buttons.length === 3 &&
        d.scrolled.clip.top >= d.scrolled.close.b;
    }), MEASURE && MEASURE.verdict.terms);
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('#gateBizLink149')); await sleep(120);
    ok('B4 약관 시트 열림 · 탭 3개 · 닫기 버튼 존재', w.$('#faqSheet').classList.contains('is-open') && w.$$('#faqTabs [data-terms]').length === 3 && !!w.$('#faqSheet .sheet-close-top'));
    W.dom.window.close();
  }

  /* ══ C. 게스트 홈 하단 페이드 크림 ═══════════════════════════════ */
  ok('C1 CSS — 홈(on-home) 하단 페이드는 크림 #FFF8EF · 탭바 바로 위 10px만 페이드',
    /body\.on-home \.tabback100\{height:82px;background:linear-gradient\(180deg,rgba\(255,248,239,0\) 0,var\(--cream149\) 10px\)\}/.test(STYLE));
  ok('C2 실측 — guest 판정 true(페이드 rgb(255,248,239) · 회색 0 · 스크롤 끝 여백 ≥12) · guest 360/390/430',
    !!MEASURE && MEASURE.verdict.guest === true && ['360', '390', '430'].every((t) => {
      const g = MEASURE.checks.guest[t];
      return g.appBg === 'rgb(255, 248, 239)' && g.tabback && /255, 248, 239/.test(g.tabback.bg) && !/244, 246, 249/.test(g.tabback.bg) && g.bottom.gap >= 12;
    }), MEASURE && MEASURE.checks.guest['390']);

  /* ══ D. 선생님 찾기 — 1줄 빠른 필터 칩 · 카드 균형 · 입력 즉시 · 자동완성 같은 매칭 ══ */
  ok('D1 HTML — #teacherQuick150 지역 1 + 핵심 증상 5 (data-qcat) · 1줄 가로 스크롤(chips)',
    /<div class="chips t94-quick150" id="teacherQuick150" role="group" aria-label="빠른 필터">/.test(HTML) &&
    /id="teacherQuickRegion150"[^>]*>.*?id="teacherQuickRegionLabel150">고양·파주</.test(HTML) &&
    ['stroke', 'parkinson', 'spinal', 'ortho', 'pain'].every((c) => new RegExp('data-qcat="' + c + '"').test(HTML)) &&
    w_count(HTML, 'data-qcat=') === 5);
  function w_count(s, sub) { return (s.match(new RegExp(sub.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'g')) || []).length; }
  ok('D2 CSS — 빠른 칩은 1명 모드(is-solo131)에서만 보인다(다른 모드에선 숨김 — 기존 필터 칩과 중복 0)',
    /#screen-teachers \.t94-quick150\{display:none\}/.test(STYLE) &&
    /#screen-teachers\.is-solo131 \.t94-quick150\{display:flex;margin:6px 2px 0;padding:0 0 2px\}/.test(STYLE) &&
    /#screen-teachers\.is-solo131 \.t90-slot\{flex:1 1 100%;flex-direction:row;justify-content:space-between\}/.test(STYLE) &&
    /#screen-teachers\.is-solo131 \.t94c \.t94-now\{flex:0 1 auto\}/.test(STYLE));
  ok('D3 방어적 안내 문구 1줄로 — #teacherDemo92 "지금 배정 가능한 선생님만 보여 드려요."',
    /id="teacherDemo92" hidden>지금 배정 가능한 선생님만 보여 드려요\.<\/p>/.test(HTML) && !/지금 배정 가능한 선생님만 보여 드려요\. 지역을/.test(HTML));
  ok('D4 검색 드롭다운도 같은 낱말 매칭(v149)·같은 출처(patientTeachers) — 0명 오안내 제거',
    /return patientTeachers\(\)\.filter\(function \(t\) \{ return teacherQueryHit149\(t, key\); \}\);/.test(HTML) &&
    /var out = \[\], pool = patientTeachers\(\);/.test(HTML) && /if \(!teacherQueryHit149\(t, q\)\) return;/.test(HTML) &&
    /\(t\.years \? ' · 경력 ' \+ t\.years \+ '년' : ''\)/.test(H2) && !/esc\(t\.regions\) \+ ' · 경력 ' \+ t\.years/.test(H2));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('[data-login="demo"]')); await sleep(200);
    w.click(w.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]')); await sleep(260);
    const scr = w.$('#screen-teachers');
    ok('D5 1명 모드 — is-solo131 · 빠른 칩 줄 표시 · 기존 필터 칩은 그대로 숨김', scr.classList.contains('is-solo131') &&
      !!w.$('#teacherQuick150') && w.$$('#teacherQuick150 .chip').length === 6 &&
      W.window.getComputedStyle(w.$('#teacherFilters')).display === 'none' &&
      W.window.getComputedStyle(w.$('#teacherQuick150')).display === 'flex', W.window.getComputedStyle(w.$('#teacherQuick150')).display);
    // 입력만(input, Enter 없이) → 디바운스 180ms 뒤 1명 · 추천/드롭다운도 같은 임현수
    const inp = w.$('#homeSearch');
    w.setVal(inp, '뇌졸중 재활'); await sleep(360);
    const cards = w.$$('#teacherList .teacher').filter((c) => c.style.display !== 'none');
    ok('D6 입력만으로(Enter 없이) 필터 — "뇌졸중 재활" → 임현수 1명', cards.length === 1 && /임현수/.test(cards[0].textContent) && !w.$('#teacherEmpty94'), cards.length);
    ok('D7 단일 드롭다운(#searchResults, v151)만 — 임현수 · 작업치료사 · "검색 결과 없음/맞는 선생님이 없어요" 없음 · #teacherSug94 제거',
      !w.$('#teacherSug94') &&
      w.$$('#searchResults .search-hit').length === 1 && /임현수/.test(w.text('#searchResults')) && /작업치료사/.test(w.text('#searchResults')) &&
      !/맞는 선생님이 없어요/.test(w.text('#searchResults')) && !/검색 결과 없음/.test(w.text('#searchResults')) &&
      !/경력 null년|경력 undefined년/.test(w.text('#searchResults')), w.text('#searchResults').slice(0, 80));
    // 빠른 필터 칩 — 증상 선택·해제·빈 상태·초기화
    w.click(w.$('#teacherSearchClear94')); await sleep(220);
    w.click(w.$('#teacherQuick150 [data-qcat="stroke"]')); await sleep(200);
    ok('D8 빠른 칩 "뇌졸중" → 선택 표시 · 1명 유지 · 숨은 필터 칩과 상태 동기', w.$('#teacherQuick150 [data-qcat="stroke"]').classList.contains('is-on') &&
      w.$('#teacherQuick150 [data-qcat="stroke"]').getAttribute('aria-pressed') === 'true' &&
      w.$('#teacherFilters [data-cat="stroke"]').classList.contains('is-on') &&
      w.$$('#teacherList .teacher').filter((c) => !c.classList.contains('is-hidden')).length === 1);
    w.click(w.$('#teacherQuick150 [data-qcat="spinal"]')); await sleep(200);
    ok('D9 "척수" → 0명 빈 상태(#teacherEmpty94) · 칩 선택 표시', !!w.$('#teacherEmpty94') && w.$('#teacherQuick150 [data-qcat="spinal"]').classList.contains('is-on') &&
      !w.$('#teacherQuick150 [data-qcat="stroke"]').classList.contains('is-on'));
    w.click(w.$('#teacherEmptyReset94')); await sleep(220);
    ok('D10 빈 상태 초기화 → 1명 복귀 · 빠른 칩 선택 0', !w.$('#teacherEmpty94') && w.$$('#teacherList .teacher').length === 1 && !w.$('#teacherQuick150 .chip.is-on'));
    w.click(w.$('#teacherQuick150 [data-qcat="stroke"]')); await sleep(160);
    w.click(w.$('#teacherQuick150 [data-qcat="stroke"]')); await sleep(180);
    ok('D11 고른 빠른 칩을 다시 누르면 해제(전체)', !w.$('#teacherQuick150 [data-qcat="stroke"]').classList.contains('is-on') && w.$$('#teacherList .teacher').length === 1);
    w.click(w.$('#teacherQuickRegion150')); await sleep(220);
    ok('D12 빠른 지역 칩 → 지역 시트 열림 · 라벨은 기존 지역 라벨과 같은 값', w.$('#regionSheet').classList.contains('is-open') &&
      w.text('#teacherQuickRegionLabel150') === w.text('#teacherRegionLabel94'));
    W.dom.window.close();
  }
  ok('D13 실측 — search 판정 true(빠른 칩 1줄·6개·넘침 auto · 첫 빈자리 가로 한 줄 · 알약 비확장 · 입력 즉시 1명)',
    !!MEASURE && MEASURE.verdict.search === true && ['360', '390', '430'].every((t) => {
      const d = MEASURE.checks.search[t];
      return d.solo === true && d.quick.rows === 1 && d.quick.n === 6 && d.quick.ov === 'auto' && d.oldHidden === true &&
        d.demoNote.h <= 32 && d.slot.wRel >= 85 && d.slot.h <= 24 && d.now.w < 190 && d.now.r < d.book.x &&
        d.typed.cards === 1 && d.typed.sugHasTeacher === true && d.typed.resHasTeacher === true;
    }), MEASURE && MEASURE.checks.search['390'] && { quick: MEASURE.checks.search['390'].quick, slot: MEASURE.checks.search['390'].slot, now: MEASURE.checks.search['390'].now, book: MEASURE.checks.search['390'].book });

  /* ══ E. 검색 토스트 ↔ 탭바 여백 ═════════════════════════════════ */
  ok('E1 CSS — 519px 이하 토스트 하단 = 96px + safe-area (탭바 위 24px)',
    /@media\(max-width:519px\)\{\.toast\{bottom:calc\(96px \+ env\(safe-area-inset-bottom\)\)\}\}/.test(STYLE) && /bottom:88px/.test(STYLE));
  ok('E2 실측 — toast 판정 true(토스트↔탭바 ≥20px · 360/390/430)', !!MEASURE && MEASURE.verdict.toast === true &&
    ['360', '390', '430'].every((t) => {
      const d = MEASURE.checks.toast[t];
      return d.toast.on === true && /검색 결과/.test(d.toast.txt) && d.bar.top - d.toast.bottom >= 20;
    }), MEASURE && MEASURE.checks.toast['390'] && { toast: MEASURE.checks.toast['390'].toast, bar: MEASURE.checks.toast['390'].bar });

  /* ══ F. P1 잔여 — FAQ 번호 · 달력 월 이동 · 주소 현재 위치 ════════ */
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('#gateBizLink149')); await sleep(120);
    const before = w.$$('#faqList .faq-item').map((e) => ({ id: e.querySelector('.faq-q').getAttribute('data-faq'), n: e.querySelector('.faq-n').textContent.trim() }));
    w.setVal(w.$('#faqSearch'), '환불'); await sleep(120);
    const after = w.$$('#faqList .faq-item').map((e) => ({ id: e.querySelector('.faq-q').getAttribute('data-faq'), n: e.querySelector('.faq-n').textContent.trim() }));
    const idx = {}; before.forEach((x, i) => { idx[x.id] = i + 1; });
    ok('F1 FAQ 번호 — 검색해도 항목 원래 번호(Qn) 그대로', before.length >= 8 && after.length >= 1 && after.length < before.length &&
      before.every((x, i) => x.n === 'Q' + (i + 1)) && after.every((x) => x.n === 'Q' + idx[x.id]), after.slice(0, 4));
    W.dom.window.close();
  }
  ok('F2 달력 — bcalShift 가 고른 날짜를 표시한 달 안으로 맞춘다(이번 달이면 오늘·아니면 같은 일/말일)',
    /function bcalShift\(delta\)/.test(HTML) && /sel\.slice\(0, 7\) !== ym/.test(HTML) && /new Date\(y, m, 0\)\.getDate\(\)/.test(HTML));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('[data-login="demo"]')); await sleep(180);
    w.click(w.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]')); await sleep(240);
    const selOf = () => { const e = w.$('#bookCalGrid101 .cal93-day.is-sel'); return e ? e.getAttribute('data-bcal-day') : null; };
    ok('F3 처음엔 오늘(2026-12-01) 선택 · 제목 2026년 12월', w.text('#bookCalTitle101') === '2026년 12월' && selOf() === '2026-12-01' && /12\.01/.test(w.text('#bookDay101')), [w.text('#bookCalTitle101'), selOf()]);
    w.click(w.$('#bookCalNext101')); await sleep(120);
    ok('F4 다음 달 → 2027년 1월 · 선택 날짜도 2027-01-01 · 고른 날 카드도 그 달', w.text('#bookCalTitle101') === '2027년 1월' && selOf() === '2027-01-01' && /1\.01/.test(w.text('#bookDay101')), [w.text('#bookCalTitle101'), selOf(), w.text('#bookDay101').slice(0, 30)]);
    w.click(w.$('#bookCalGrid101 [data-bcal-day="2027-01-31"]')); await sleep(80);
    w.click(w.$('#bookCalNext101')); await sleep(120);
    ok('F5 1월 31일 → 2월(28일까지) → 2027-02-28 로 맞춤', w.text('#bookCalTitle101') === '2027년 2월' && selOf() === '2027-02-28', [w.text('#bookCalTitle101'), selOf()]);
    w.click(w.$('#bookCalToday101')); await sleep(120);
    ok('F6 오늘 버튼 → 2026년 12월 · 2026-12-01 복귀', w.text('#bookCalTitle101') === '2026년 12월' && selOf() === '2026-12-01');
    W.dom.window.close();
  }
  ok('F7 주소 현재 위치 — TT97.loadScript 로 카카오 SDK 로더 노출 · bcalGeo101 이 그걸 쓴다(전역 loadScriptOnce 참조 0)',
    /loadScript: loadScriptOnce \}/.test(HTML) && /TT97\.loadScript\('https:\/\/dapi\.kakao\.com\/v2\/maps\/sdk\.js/.test(HTML) &&
    !/navigator\.geolocation\.getCurrentPosition[\s\S]{0,200}?\n\s*loadScriptOnce\(/.test(HTML));
  {
    const W = await boot({ geo: true });
    const w = helpers(W.window, W.doc);
    const geoFn = (HTML.match(/function bcalGeo101\(\) \{[\s\S]*?\n  \}/) || [''])[0];
    ok('F8 bcalGeo101 안의 로더 호출이 TT97.loadScript 하나 · 전역 loadScriptOnce 참조 없음', /TT97\.loadScript\(/.test(geoFn) && !/\bloadScriptOnce\(/.test(geoFn), geoFn.slice(0, 160));
    w.click(w.$('#addrGeo101')); await sleep(160);
    ok('F9 현재 위치 클릭 → 도로명 주소가 #bookAddress 에 채워지고 성공 토스트 · 오류 0', w.$('#bookAddress').value === '경기도 파주시 와석순환로 10' &&
      /현재 위치로 주소를 채웠어요/.test(w.text('#toast')) && W.st.errors.length === 0, [w.$('#bookAddress').value, w.text('#toast'), W.st.errors.slice(0, 2)]);
    W.dom.window.close();
  }
  ok('F10 실측 — calendar·faqNumbers·geo 판정 true', !!MEASURE && MEASURE.verdict.calendar === true && MEASURE.verdict.faqNumbers === true && MEASURE.verdict.geo === true, MEASURE && MEASURE.verdict);

  /* ══ L. 실측 v150_measure.json · 캡처 ═══════════════════════════ */
  ok('L1 v150_measure.json ok true · 오류 0 · 판정 전부 true', !!MEASURE && MEASURE.ok === true && Array.isArray(MEASURE.errors) && MEASURE.errors.length === 0 &&
    ['terms', 'guest', 'search', 'toast', 'calendar', 'faqNumbers', 'geo', 'budget'].every((k) => MEASURE.verdict[k] === true) && MEASURE.verdict.errors === 0, MEASURE && MEASURE.verdict);
  ok('L2 실측 — 360/390/430 약관 겹침 0(탭 3개·제목) · 게스트 홈 크림 페이드 · 빠른 칩 · 토스트 여백 · 달력 1.21', !!MEASURE && ['360', '390', '430'].every((t) => {
    const te = MEASURE.checks.terms[t], gu = MEASURE.checks.guest[t], se = MEASURE.checks.search[t], to = MEASURE.checks.toast[t];
    return te.top.tabsOverlap === 0 && te.scrolled.tabsOverlap === 0 && te.top.titleOverlap === 0 && te.scrolled.titleOverlap === 0 &&
      gu.tabback && /255, 248, 239/.test(gu.tabback.bg) && se.quick && se.quick.rows === 1 && se.typed.cards === 1 &&
      to.toast.on === true && to.bar.top - to.toast.bottom >= 20;
  }));
  ok('L3 예산 실측 — v150 · 2,824,305 / 551,224 / 여유 1,935 · 6,776 · 중괄호 5,854 · @media 181 · 글자 1,540 · 비밀 0', !!MEASURE && (function () {
    const b = MEASURE.checks.budget;
    return b.version === 'v150' && b.index_bytes === 2824305 && b.css_chars === 551224 && b.index_headroom === 1935 && b.css_headroom === 6776 &&
      b.braces[0] === 5854 && b.braces[1] === 5854 && b.media === 184 && b.font_size === 1581 && b.live_secret === false && b.phone_010 === 2 && b.phone_031 === 27;
  })());
  ok('L4 캡처 18컷 — 360/390/430 약관·게스트 홈·검색·검색 입력 · 390 보조 · 달력 · 주소', (function () {
    if (!fs.existsSync(SHOT_DIR)) return false;
    const files = fs.readdirSync(SHOT_DIR).filter((f) => /\.png$/.test(f));
    const need = ['v150_360_02_guest_home.png', 'v150_360_03_search.png', 'v150_360_04_terms.png',
      'v150_390_02_guest_home.png', 'v150_390_03_search.png', 'v150_390_03b_search_typed.png', 'v150_390_03c_search_toast.png', 'v150_390_03d_quick_empty.png',
      'v150_390_03e_quick_region.png', 'v150_390_04_terms.png', 'v150_390_04b_terms_top.png', 'v150_390_05_calendar_month.png', 'v150_390_06_addr_geo.png',
      'v150_430_02_guest_home.png', 'v150_430_03_search.png', 'v150_430_04_terms.png', 'v150_360_03b_search_typed.png', 'v150_430_03b_search_typed.png'];
    return need.every((n) => files.indexOf(n) !== -1);
  })(), fs.existsSync(SHOT_DIR) ? fs.readdirSync(SHOT_DIR).length : 0);

  console.log('\n=== v150 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { fails.forEach((f) => console.log('  ✗ ' + f)); process.exit(1); }
})();
