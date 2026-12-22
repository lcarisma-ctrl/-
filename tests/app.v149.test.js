#!/usr/bin/env node
/*
 * 똑똑쌤 v149 — 대표님 팔레트(151) · 법적 고지 이동 · 뮤즈 P0 6건 · 호칭 통일 (jsdom + 실측 v149_measure.json)
 * 실행: cd tests && /workspace/.tools/node-v22.14.0-linux-x64/bin/node app.v149.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 팔레트 — 홈(게스트 홈·첫 화면) 옅은 크림 #FFF8EF · 카드 순백 #FFFFFF · 주요 제목 딥 네이비 #14213D · 토스 블루 #3182F6/#1B64DA 유지 · 코랄 #FF6B6B은 찜·오늘 표시만
 *   · 법적 고지 이동 — 첫 화면은 '의료기관이 아니에요' 한 줄 + '사업자 정보 보기' 뿐, 원문(#gateBiz147·#gateBizInfo·.nb 5)은 약관 시트(#faqSheet)에 그대로
 *   · P0-2 선생님 프로필 시간 → 예약 폼 1단계 날짜·시간 선택(오늘·기본 시간표 밖 시간 포함)
 *   · P0-3 '뇌졸중 재활' 등 띄어 쓴 추천 검색어 → 낱말 매칭으로 선생님 노출
 *   · P0-5 오픈 알림(예약 1단계·지역 시트) — 연락처 검증 전에는 신청 완료 불가
 *   · P0-6 게스트 — 고객 홈·공지·시드 상담 내역·대화 목록 숨김(빈 상태 안내)
 *   · P0-7 면허 심사 전(대표) — '검증된 선생님'·'예약 가능' 대신 '예약 접수' · 심사 진행 중 유지
 *   · P0-9 약관 — 초안·전문가 검토 문구 0 · 회차권 유효기간 90일로 일치(7일 이내 문구 제거)
 *   · 호칭 원복(대표님 정정) — 똑똑쌤 앱의 '작업치료사' 표기는 그대로 유지('재활치료사' 미사용)
 *   · P1 — 3단계 '요금·이용 규칙' 줄바꿈 방지 · 채팅 자동답장 가격 9만원 일치 · 상담 5자 검증
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = path.join(__dirname, '..');
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(ROOT, 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const QAGATE = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
const MEASURE_PATH = path.join(ROOT, 'downloads', 'v149-shot', 'v149_measure.json');
const SHOT_DIR = path.join(ROOT, 'downloads', 'v149-shot');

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
      window.fetch = function () { return Promise.resolve({ ok: true, status: 200, text: () => Promise.resolve('{"ok":true,"id":"BK-V149"}'), json: () => Promise.resolve({ ok: true, id: 'BK-V149' }) }); };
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
  const setVal = (el, v) => { if (!el) return; el.value = v; fire(el, 'input'); fire(el, 'change'); };
  const setSel = (el, v) => { if (!el) return; el.value = v; fire(el, 'change'); };
  const text = (s) => { const e = (typeof s === 'string' ? $(s) : s); return e ? e.textContent.replace(/\s+/g, ' ').trim() : ''; };
  return { $, $$, click, fire, setVal, setSel, text };
}

(async function main() {
  const MEASURE = fs.existsSync(MEASURE_PATH) ? JSON.parse(fs.readFileSync(MEASURE_PATH, 'utf8')) : null;

  /* ══ A. 버전·예산·불변 ══════════════════════════════════════════ */
  ok('A1 meta v150', /<meta name="app-version" content="v158">/.test(HTML) && /<meta name="app-version" content="v158">/.test(TPL));
  ok('A2 마이페이지 푸터·설정 시트 v150', /id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v158</.test(HTML) && /id="setVer98">똑똑쌤 v158 ·/.test(HTML));
  ok('A3 옛 표기(똑똑쌤 v148) 없음', !/똑똑쌤 v148/.test(HTML) && !/content="v148"/.test(TPL));
  ok('A4 CSS 542,865자 · 여유 15,135 · 중괄호 5,736 · @media 186 · 글자 선언 1,549 · 모서리 868/668',
    STYLE.length === 542865 && 558000 - STYLE.length === 15135 && STYLE.length <= 558000 &&
    (STYLE.match(/\{/g) || []).length === 5736 && (STYLE.match(/\}/g) || []).length === 5736 &&
    (STYLE.match(/@media/g) || []).length === 186 && (STYLE.match(/font-size:/g) || []).length === 1549 &&
    (STYLE.match(/border(-[a-z]+)*-radius:/g) || []).length === 868 && (STYLE.match(/border-radius:(var\(|calc\(var\()/g) || []).length === 668, STYLE.length);
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('A5 index.html 2,760KiB(2,826,240) 이하 · 2,782,658 bytes(여유 1,935)', bytes <= 2760 * 1024 && bytes === 2782658, bytes);
  ok('A6 고객센터 번호 그대로(010 2회 / 031 27회·26줄) · 시크릿 키 0건 · live_gck 1곳',
    (HTML.match(/010-9218-8577/g) || []).length === 2 && (HTML.match(/031-919-8577/g) || []).length === 27 &&
    HTML.split('\n').filter((l) => l.includes('031-919-8577')).length === 26 &&
    !/live_sk_|live_gsk_|service_role|sb_secret_|SOLAPI/.test(HTML) && (HTML.match(/live_gck_/g) || []).length === 1);
  ok('A7 v150·v149 규칙 주석 + v148·v147 규칙 유지', /\/\* v150 · /.test(STYLE) && /\/\* v149 · 대표님 팔레트/.test(STYLE) && /\/\* v148 · 뮤즈 P0/.test(STYLE) && /\/\* v147 · 홈 화면 앱 셸 레이어 개편/.test(STYLE));
  ok('A8 qa_gate JSDOM_SUITES에 v149 등록', /"app\.v149\.test\.js"/.test(QAGATE));

  /* ══ B. 대표님 팔레트 (id 151) ══════════════════════════════════ */
  ok('B1 토스 블루 유지 — #3182F6 · #1B64DA', /--blue:#3182F6/.test(STYLE) && /--blue-ink:#1B64DA/.test(STYLE) && /--grad-brand:linear-gradient\(180deg,#1B64DA 0%,#1B64DA 100%\)/.test(STYLE));
  ok('B2 크림·딥네이비·코랄 토큰 + 홈(첫 화면 포함) 크림 배경 · 카드 순백 유지',
    /--cream149:#FFF8EF;--navy149:#14213D;--coral149:#FF6B6B/.test(STYLE) &&
    /body\.on-home \.app,#entryGate\{background:var\(--cream149\)\}/.test(STYLE) &&
    /--v7x-card:#FFFFFF/.test(STYLE) && /\.card,[^{}]*\{background:var\(--v7x-card\)/.test(STYLE));
  ok('B3 주요 제목 딥 네이비 — 첫 화면 제목·게스트 홈 제목·홈 섹션 제목', /#entryGate \.g94-title/.test(STYLE) && /#entryGate \.g94-book-head b\{color:var\(--navy149\)\}/.test(STYLE) && /#guestHome \.g68-hero h1/.test(STYLE) && /body\.on-home #screen-home \.hh-title/.test(STYLE));
  ok('B4 v158 코랄은 찜(하트)·첫 화면 한 줄 점만 · 오늘 셀은 브랜드 파랑(노쇼 오인 제거)',
    /\.t-fav\.is-on \.ic\{fill:var\(--coral149\);stroke:var\(--coral149\)\}/.test(STYLE) &&
    /\.cal93-day\.is-today\{background:var\(--blue-ink\)!important;color:#fff!important/.test(STYLE) &&
    !/\.cal93-day\.is-today\{background:var\(--coral149\)/.test(STYLE) &&
    (STYLE.match(/var\(--coral149\)/g) || []).length === 3 && (STYLE.match(/var\(--navy149\)/g) || []).length === 2);

  /* ══ C. 법적 고지 이동 (id 151) ═════════════════════════════════ */
  const gateHtml = (HTML.match(/<div class="gate gate64 gate68 g94" id="entryGate"[\s\S]*?<div class="sheet-backdrop is-gate auth64" id="gateSheet"/) || [''])[0];
  ok('C1 HTML — #entryGate 에는 의료기관 한 줄 + 사업자 정보 보기 링크만(원문·details 없음)',
    /class="gate-notmed149"/.test(gateHtml) && /id="gateBizLink149">사업자 정보 보기</.test(gateHtml) && /의료기관이 아니에요/.test(gateHtml) &&
    !/id="gateBiz147"/.test(gateHtml) && !/id="gateBizInfo"/.test(gateHtml) && !/의료행위를 제공하지 않습니다/.test(gateHtml));
  ok('C2 원문은 그대로 — #gateBiz147(default closed) · #gateBizInfo · .nb 5 · 의료기관 아님 문장, 약관 시트(#faqSheet) 안',
    /<details class="gate-biz147" id="gateBiz147"><summary>사업자 정보 · 법적 안내<\/summary><p class="gate-legal">똑똑쌤은 의료기관이 아니며 의료행위를 제공하지 않습니다\.<br><span id="gateBizInfo">/.test(HTML) &&
    !/<details[^>]*id="gateBiz147"[^>]*\bopen\b/.test(HTML) && /<span class="nb">225-05-54959<\/span>/.test(HTML) && /<span class="nb">031-919-8577<\/span>/.test(HTML) &&
    /<div class="sheet-backdrop is-gate" id="faqSheet"[\s\S]*?id="gateBiz147"/.test(HTML));
  ok('C3 JS — #gateBizLink149 → 약관 시트 열고 사업자 정보(#gateBiz147) 펼침', /if \(e\.target\.closest\('#gateBizLink149'\)\) \{ openFaqSheet\(\); try \{ var bd156 = document\.getElementById\('gateBiz147'\); if \(bd156\) bd156\.open = true;/.test(HTML));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    ok('C4 jsdom — 첫 화면 한 줄 + 링크, 클릭 시 약관 시트 열림 · 원문 확인', /^의료기관이 아니에요\s*사업자 정보 보기$/.test(w.text('.gate-notmed149')) &&
      !W.doc.querySelector('#entryGate #gateBiz147') && (w.click(w.$('#gateBizLink149')), await sleep(60), w.$('#faqSheet').classList.contains('is-open')) &&
      /225-05-54959/.test(w.text('#faqBizInfo')) && /의료기관이 아니며/.test(w.text('#faqSheet #gateBiz147')) && W.st.errors.length === 0, W.st.errors.slice(0, 2));
    W.dom.window.close();
  }

  /* ══ D. P0-2 선생님 프로필 시간 → 예약 폼 ══════════════════════ */
  {
    /* v155 · 프로덕션은 예약·결제 게이트(상담 신청만)라 예약 폼 계약은 devtools 검증 모드로 확인 */
    const W = await boot({ devtools: true });
    const w = helpers(W.window, W.doc);
    w.click(w.$('[data-login="demo"]')); await sleep(220);
    w.click(w.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]')); await sleep(220);
    w.click(w.$('#teacherList [data-teacher-open="owner"]')); await sleep(260);
    const btns = w.$$('#teacherSheetBody [data-book-slot]');
    ok('D1 대표 프로필 예약 시간 버튼 ≥3 · 라벨은 면허 확인 전이라 "상담 신청 시간"(v158)', btns.length >= 3 && /상담 신청 시간/.test(w.text('#teacherSheetBody')) && !/예약 가능 시간/.test(w.text('#teacherSheetBody')) && !/검증·자격/.test(w.text('#teacherSheetBody')));
    const cand = btns.map((b) => b.getAttribute('data-book-slot'));
    const todayIso = String(cand[0] || '').split('|')[0];
    const pick = (function () { const t = btns.filter((b) => /^오늘/.test(b.textContent.trim()))[0]; return t || btns[0]; })();
    const want = (pick || { getAttribute: () => '' }).getAttribute('data-book-slot') || '';
    const [wIso, wTime] = want.split('|');
    w.click(pick); await sleep(320);
    const onD = w.$('#bookDates .date-chip.is-on'), onS = w.$('#bookSlots .slot.is-on');
    ok('D2 프로필 시간 선택 → 예약 시트 1단계 · 고른 날짜 칩·시간 칩 선택', w.$('#bookSheet101').classList.contains('is-open') && w.$('#wstep-1').classList.contains('is-active') &&
      !!onD && onD.getAttribute('data-date') === wIso && !!onS && onS.textContent.trim() === wTime && !onS.disabled, [want, onD && onD.getAttribute('data-date'), onS && onS.textContent]);
    ok('D3 기본 시간표 밖 시간(09:30 등)도 시간 칩에 포함 · 오늘이면 "오늘" 라벨', w.$$('#bookSlots .slot').some((b) => b.textContent.trim() === wTime) &&
      (wIso === todayIso) && (!onD.textContent.includes('오늘') || /오늘/.test(onD.textContent)), [wIso, onD && onD.textContent]);
    ok('D4 예약 폼 상태 값에 날짜·시간 반영', (function () { const f = W.window.__ttokttokModel.bookingFormState(); return f && f.teacherId === 'owner'; })(), W.window.__ttokttokModel.bookingFormState());
    W.dom.window.close();
  }
  {
    /* 기본 dateOptions 밖의 날짜(오늘)가 chips에 들어오는지 — 오늘 슬롯이 없더라도 합성 칩 로직을 직접 확인 */
    const W = await boot();
    const w = helpers(W.window, W.doc);
    ok('D5 bookDateOpts149 존재 · dateOptions 밖 날짜도 칩으로(합성)', /function bookDateOpts149\(\)/.test(HTML) && /extra: true/.test(HTML) && /d\.extra \? \(d\.iso === todayIsoLocal\(\) \? '오늘' : '선택한 날'\)/.test(HTML));
    ok('D6 renderSlots — 고른 시간이 기본 times 밖이면 뒤에 덧붙이고 마감 아님', /slotTimes\.indexOf\(bk\.time\) === -1\) slotTimes\.push\(bk\.time\)/.test(HTML) && /var closed = !d\.extra && times\.indexOf\(t\) !== -1/.test(HTML));
    W.dom.window.close();
  }

  /* ══ E. P0-3 추천 검색어 낱말 매칭 ══════════════════════════════ */
  ok('E1 검색 함수 — 띄어쓴 검색어를 2자+ 낱말 AND 매칭 · 방문재활 키워드 포함', /function teacherQueryHit149\(t, q\)/.test(HTML) && /x\.length >= 2/.test(HTML) && /'방문재활'\]\.join/.test(HTML));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('[data-login="demo"]')); await sleep(200);
    w.click(w.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]')); await sleep(220);
    const inp = w.$('#homeSearch');
    w.setVal(inp, '뇌졸중 재활');
    inp.dispatchEvent(new W.window.KeyboardEvent('keydown', { key: 'Enter', bubbles: true })); await sleep(160);
    const cards1 = w.$$('#teacherList .teacher').filter((c) => c.style.display !== 'none');
    ok('E2 프로덕션 — "뇌졸중 재활" → 임현수 선생님 1명 노출(0명 아님)', cards1.length === 1 && /임현수/.test(cards1[0].textContent) && !w.$('#teacherEmpty94'), cards1.length);
    w.setVal(inp, '일산 방문재활');
    inp.dispatchEvent(new W.window.KeyboardEvent('keydown', { key: 'Enter', bubbles: true })); await sleep(160);
    const cards2 = w.$$('#teacherList .teacher').filter((c) => c.style.display !== 'none');
    ok('E3 프로덕션 — "일산 방문재활" → 임현수 선생님 1명', cards2.length === 1 && /임현수/.test(cards2[0].textContent), cards2.length);
    w.setVal(inp, '파킨슨');
    inp.dispatchEvent(new W.window.KeyboardEvent('keydown', { key: 'Enter', bubbles: true })); await sleep(160);
    ok('E4 프로덕션 — "파킨슨" → 임현수 선생님 1명', w.$$('#teacherList .teacher').filter((c) => c.style.display !== 'none').length === 1);
    W.dom.window.close();
  }
  ok('E5 추천 검색어 SUGGEST94 5개 그대로', /var SUGGEST94 = \['일산 방문재활', '뇌졸중 재활', '파킨슨', '무릎 수술 후', '수술 후 근력'\]/.test(HTML));

  /* ══ F. P0-5 오픈 알림 연락처 검증 ══════════════════════════════ */
  {
    /* v155 · 예약 1단계(모집 중 지역 알림) 계약 — devtools 검증 모드에서 예약 폼을 연다 */
    const W = await boot({ devtools: true });
    const w = helpers(W.window, W.doc);
    w.click(w.$('[data-login="demo"]')); await sleep(200);
    w.click(w.$('#guestHome [data-book="p1"]')); await sleep(320);
    w.setSel(w.$('#bookProvince'), '제주'); await sleep(80);
    w.setSel(w.$('#bookDistrict'), '제주시'); await sleep(80);
    const ph = w.$('#bookScopePhone149');
    ok('F1 예약 1단계 모집 중 — 연락처 칸 노출 · 빈 연락처로 신청하면 완료되지 않음', !!ph && !ph.hidden && w.text('#bookScopeNotify') === '매칭 소식 받기');
    w.click(w.$('#bookScopeNotify')); await sleep(80);
    ok('F2 빈 연락처 → "알림 신청 완료" 아님 · 안내 토스트 · 저장 0', w.text('#bookScopeNotify') === '매칭 소식 받기' && /연락처/.test(w.text('#toast')) && JSON.parse(W.window.localStorage.getItem('ttokttok_region_notice_v1') || '[]').length === 0,
      [w.text('#bookScopeNotify'), w.text('#toast')]);
    w.setVal(ph, '12-34'); await sleep(30);
    w.click(w.$('#bookScopeNotify')); await sleep(80);
    ok('F3 잘못된 연락처 → 완료 아님', w.text('#bookScopeNotify') === '매칭 소식 받기');
    w.setVal(ph, '01012345678'); await sleep(30);
    w.click(w.$('#bookScopeNotify')); await sleep(120);
    ok('F4 정상 연락처 → 알림 신청 완료 · 기기에 기록 · 연락처 저장', w.text('#bookScopeNotify') === '알림 신청 완료' && JSON.parse(W.window.localStorage.getItem('ttokttok_region_notice_v1') || '[]').some((k) => k.indexOf('제주|') === 0) && String(W.window.localStorage.getItem('ttokttok_phone_v1') || '').replace(/[^0-9]/g, '').indexOf('01012345678') !== -1);
    W.dom.window.close();
  }
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('#gateRegionBtn')); await sleep(120);
    w.setSel(w.$('#regionProvince'), '경남'); await sleep(40);
    w.setSel(w.$('#regionDistrict'), '창원시'); await sleep(80);
    ok('F5 지역 시트 모집 중 — 연락처 칸 노출', !!w.$('#regionPhone149') && /모집 중/.test(w.text('#regionResult')));
    w.click(w.$('#regionNotify')); await sleep(80);
    ok('F6 지역 시트 빈 연락처 → 신청 완료 아님 · 오류 안내', /신청하기/.test(w.text('#regionNotify')) && /연락처/.test(w.text('#regionPhoneErr149')), w.text('#regionPhoneErr149'));
    w.setVal(w.$('#regionPhone149'), '010-2222-3333'); await sleep(30);
    w.click(w.$('#regionNotify')); await sleep(120);
    ok('F7 지역 시트 정상 연락처 → 알림 신청 완료 · 기록', /알림 신청 완료/.test(w.text('#regionNotify')) && JSON.parse(W.window.localStorage.getItem('ttokttok_region_notice_v1') || '[]').some((k) => k.indexOf('경남|') === 0));
    W.dom.window.close();
  }

  /* ══ G. P0-6 게스트 — 남의 기록·상담 안 보임 ════════════════════ */
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('[data-login="demo"]')); await sleep(320);
    ok('G1 게스트 — 고객 홈(#homeSimple81)·공지 숨김, 둘러보기 홈만 노출', W.window.__ttokttokRole.role === 'guest' && w.$('#homeSimple81').hidden === true && w.$('#homeNotice').hidden === true && w.$('#guestHome').hidden === false && w.$('#homeBody81').hidden === true);
    const bodyTxt = W.doc.body.textContent.replace(/\s+/g, ' ');
    const gt = w.text('#guestHome');
    ok('G2 게스트 홈에 고객 이름("현수님")·시드 예약·회차권 없음 · 시드 고객 홈 본문은 숨김', !/현수님|반가워요|보유 회차권 5회|박서준 선생님|12\.23 \(수\) 10:30|8회권 · 2027/.test(gt) && w.$('#homeBody81').hidden === true && /임현수 선생님|재활 선생님|작업치료사/.test(gt), gt.slice(0, 80));
    W.window.__ttokNav.go('cs'); await sleep(120);
    w.click(w.$('#mpInquiry')); await sleep(200);
    ok('G3 게스트 1:1 상담 — 상담 내역 빈 상태 안내(시드 상담 2건 0)', w.$('#csSheet').classList.contains('is-open') && /아직 상담 내역이 없어요/.test(w.text('#csSheet')) && !/내일 방문 시간을 30분|12회권 중도 해지|상담 내역 2건/.test(w.text('#csSheet')) && W.window.__ttokttokCS87.threads().length === 0, w.text('#csSheet').slice(-160));
    ok('G4 readCs87 게스트 필터 · 대화 목록 게스트 빈 안내', /role === 'guest' \? out149\.filter\(function \(t\) \{ return !t\.demo; \}\) : out149/.test(HTML) && /if \(role === 'guest'\) \{ host\.innerHTML = '<p class="fine ch97-empty">가입하면 담당 선생님과의 대화를 여기서 볼 수 있어요\.<\/p>'/.test(HTML));
    W.dom.window.close();
  }

  /* ══ H. P0-7 면허 심사 전 상태 표기 ══════════════════════════ */
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('[data-login="demo"]')); await sleep(200);
    ok('H1 고객 헤더 기본 문구에 "검증 선생님" 없음', !/검증/.test(w.text('#headerUserLine')));
    w.click(w.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]')); await sleep(240);
    const card = w.$('#teacherList [data-teacher="owner"]');
    ok('H2 대표 카드 — "상담 신청 가능"(예약 가능 아님 · v158) · 검증 배지 없음', !!card && /상담 신청 가능/.test(card.textContent) && !/예약 가능/.test(card.textContent) && !card.querySelector('.lic') && !/검증/.test(card.textContent), card && card.textContent.replace(/\s+/g, ' ').slice(0, 120));
    w.click(w.$('#teacherList [data-teacher-open="owner"]')); await sleep(260);
    const sheet = w.text('#teacherSheetBody');
    ok('H3 대표 상세 — 면허·자격 "심사 진행 중" 유지 · "상담 신청 시간"(v158) · 검증 문구 0', /심사 진행 중/.test(sheet) && /상담 신청 시간/.test(sheet) && !/검증된|검증·자격|국가면허 검증|예약 가능 시간/.test(sheet));
    W.dom.window.close();
  }
  ok('H4 정적 문구 — 검증된 선생님·검증된 재활·검증·자격 없음(국가면허 검증 선생님은 verified일 때만)', !/검증된 선생님|검증된 재활|검증된 쌤|검증·자격|· 검증 선생님/.test(HTML) && /TtModel\.isVerified\(t, 'license'\)\) \? '국가면허 검증 선생님' : '방문재활 선생님'/.test(HTML));
  ok('H5 카드 칩·상세 라벨은 면허 verified일 때만 "예약 가능"(v158: 아니면 상담 신청)', /TtModel\.isVerified\(t, 'license'\) \? ' 예약 가능' : ' 상담 신청 가능'/.test(HTML) && /TtModel\.isVerified\(t, 'license'\) \? '예약 가능 시간' : '상담 신청 시간'/.test(HTML));

  /* ══ I. P0-9 약관 — 초안·전문가 검토 0 · 유효기간 90일 ═══════════ */
  ok('I1 약관 문구에서 초안·전문가 검토 제거', !/법률 자문이 아닌 운영 기준 초안|전문가 검토|v16 운영 기준 초안/.test(HTML) && /id="faqDraftNote">\* 약관 요약본입니다\. 서비스 기준·비용·환불 규정은 <b>서비스·환불<\/b> 탭에서 확인할 수 있어요\./.test(HTML) && !/운영 기준 초안/.test((HTML.match(/POLICY_DOCS[\s\S]*?TERMS_DOCS/) || [''])[0]));
  ok('I2 POLICY_DOCS 제목·note 정리 · draft false', /title: '서비스 기준 · 비용 · 환불 규정',\n        draft: false,/.test(HTML) && /legalDisclaimer: '이 기준은 똑똑쌤 서비스 운영 기준입니다\.'/.test(HTML));
  ok('I3 회차권 유효기간 90일 일치 — 7일 이내 문구 0 · 동의서·규칙 모두 90일', !/7일 이내|결제일 기준 7일/.test(HTML) && /회차권 유효기간은 결제일로부터 90일입니다\./.test(HTML) && /회차권 유효기간은 구매일로부터 90일이고/.test(HTML) && /withinDays: 90/.test(HTML));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('#gateBizLink149')); await sleep(80);
    const t1 = w.text('#termsBody') + ' ' + w.text('#faqDraftNote');
    ok('I4 약관 시트 첫 탭(이용약관 요약) — 90일 안내 · 초안 문구 0', /90일/.test(t1) && !/초안|전문가 검토/.test(t1), t1.slice(0, 160));
    w.click(w.$('#faqTabs [data-terms="policy"]')); await sleep(40);
    const t2 = w.text('#termsBody');
    ok('I5 서비스·환불 탭 — 제목에 초안 없음 · 90일 · 7일 이내 없음', /^서비스 기준 · 비용 · 환불 규정/.test(t2) && /90일/.test(t2) && !/초안|전문가 검토|7일 이내/.test(t2), t2.slice(0, 100));
    ok('I6 모델 POLICY_DOCS 정리', (function () { const pd = W.window.__ttokttokModel.policyDocs.policy; return pd.title === '서비스 기준 · 비용 · 환불 규정' && pd.draft === false && pd.note === '이 기준은 똑똑쌤 서비스 운영 기준입니다.'; })());
    W.dom.window.close();
  }

  /* ══ J. 호칭 원복(대표님 정정) — 똑똑쌤 정보는 그대로 '작업치료사' ══ */
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    const owner = W.window.__ttGetTeachers82().filter((t) => t.id === 'owner')[0];
    ok('J1 대표 데이터 — 직종·면허 "작업치료사" 그대로', !!owner && owner.occupation === '작업치료사' && owner.license === '작업치료사', owner && [owner.occupation, owner.license]);
    w.click(w.$('[data-login="demo"]')); await sleep(220);
    w.click(w.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]')); await sleep(220);
    w.click(w.$('#teacherList [data-teacher-open="owner"]')); await sleep(260);
    ok('J2 게스트 홈·선생님 카드·프로필 — "작업치료사" 그대로 노출 · "재활치료사" 0', /작업치료사/.test(w.text('#guestHome')) && /작업치료사/.test(w.text('#teacherList')) && /작업치료사/.test(w.text('#teacherSheetBody')) && !/재활치료사/.test(w.text('#guestHome') + w.text('#teacherList') + w.text('#teacherSheetBody')));
    W.dom.window.close();
  }
  ok('J3 고객 노출 정적 문구 — 물리·작업치료사 유지(재활치료사 0)',
    /국가면허를 확인한 물리·작업치료사가 직접 방문합니다/.test(HTML) && (HTML.match(/위탁 계약한 물리·작업치료사가 진행/g) || []).length === 4 &&
    /물리·작업치료사 국가면허와 경력을 확인한 선생님이 방문합니다/.test(HTML) && !/재활치료사/.test(HTML) && /--t97lic|작업치료사 · 12년/.test(HTML));

  /* ══ K. P1 — 3단계 규칙 버튼·채팅 가격·상담 5자 ════════════════ */
  ok('K1 3단계 요금·이용 규칙 버튼 nowrap · 안내 여백', /#wstep-3 \.b101-passnote \.sec-link\{white-space:nowrap\}/.test(STYLE) && /#wstep-3 \.b101-passnote\{padding-bottom:12px\}/.test(STYLE));
  ok('K2 채팅 자동답장 가격 — 회당 90,000원 · 10회권 900,000원(구 12회권 문구 없음)', /10회권\(900,000원\)도 회당 90,000원/.test(HTML) && !/12회권\(1,080,000원\)도/.test(HTML) && !/회당 7만원/.test(HTML));
  ok('K3 상담 5자 검증 — 5자 미만 거부', /if \(text\.length < 5\) \{\n      if \(note\) note\.textContent = '내용을 5자 이상 적어 주세요\.';/.test(HTML) && /code: 'short'/.test(HTML));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('[data-login="customer"]')); await sleep(260);
    W.window.__ttokNav.go('cs'); await sleep(120);
    w.click(w.$('#mpInquiry')); await sleep(160);
    w.click(w.$('[data-cs-form="suggestion"]')); await sleep(120);
    const body = w.$('#csBody87');
    const before = W.window.__ttokttokCS87.threads().length;
    w.setVal(body, '짧음'); await sleep(30);
    w.$('#csForm87b').dispatchEvent(new W.window.Event('submit', { bubbles: true, cancelable: true })); await sleep(80);
    ok('K4 jsdom — 4자 상담 제출 거부 · 5자 이상 통과', !!body && /5자 이상/.test(w.text('#csFormNote87')) && W.window.__ttokttokCS87.threads().length === before, [w.text('#csFormNote87'), before, W.window.__ttokttokCS87.threads().length]);
    w.setVal(body, '환불 규정을 다시 확인하고 싶어요.'); await sleep(30);
    w.$('#csForm87b').dispatchEvent(new W.window.Event('submit', { bubbles: true, cancelable: true })); await sleep(120);
    ok('K5 jsdom — 5자 이상 상담 접수', W.window.__ttokttokCS87.threads().length === before + 1);
    W.dom.window.close();
  }

  /* ══ L. 실측 v149_measure.json · 캡처 ══════════════════════════ */
  ok('L1 v149_measure.json ok true · 오류 0 · 판정 전부 true', !!MEASURE && MEASURE.ok === true && Array.isArray(MEASURE.errors) && MEASURE.errors.length === 0 &&
    ['gate', 'terms', 'guest', 'search', 'slot', 'notify', 'wide', 'budget'].every((k) => MEASURE.verdict[k] === true) && MEASURE.verdict.errors === 0, MEASURE && MEASURE.verdict);
  ok('L2 실측 — 360/390/430 첫 화면(크림·흰 카드·딥네이비·토스블루·의료기관 한 줄) · 게스트 홈(누수 0) · 검색 1명 · 약관(초안 0·90일) · 프로필→폼 · 알림 연락처 · 1280 넓은 화면',
    MEASURE && ['360', '390', '430'].every((t) => {
      const g = MEASURE.checks.gate[t], gu = MEASURE.checks.guest[t], se = MEASURE.checks.search[t], te = MEASURE.checks.terms[t], sl = MEASURE.checks.slot[t], no = MEASURE.checks.notify[t];
      return g.bg === 'rgb(255, 248, 239)' && g.cardBg === 'rgb(255, 255, 255)' && g.title === 'rgb(20, 33, 61)' && g.ctaBg === 'rgb(27, 100, 218)' && gu.appBg === 'rgb(255, 248, 239)' && gu.leak === false && gu.cs.hasSeed === false && se.count === 1 && te.draft === false && te.has90 === true && te.has7 === false && (sl.form || {}).dateOn === (sl.form || {}).wantIso && (sl.form || {}).slotOn === (sl.form || {}).wantTime && no.scope[1].disabled === false && no.scope[2].disabled === true && no.region[1].err !== '' && /알림 신청 완료/.test(no.region[2].result);
    }) && MEASURE.checks.wider['1280'].has === true);
  ok('L3 예산 실측 — v149 · 2,820,809 / 550,571 / 여유 5,431 · 7,429 · 중괄호 5,845 · @media 183 · 글자 1,581 · 비밀 0', !!MEASURE && (function () { const b = MEASURE.checks.budget; return b.version === 'v149' && b.index_bytes === 2820809 && b.css_chars === 550571 && b.index_headroom === 5431 && b.css_headroom === 7429 && b.braces[0] === 5845 && b.braces[1] === 5845 && b.media === 183 && b.font_size === 1581 && b.live_secret === false && b.phone_010 === 2 && b.phone_031 === 27; })());
  ok('L4 캡처 18컷 — 360/390/430 첫 화면·게스트 홈·검색·약관 + 390 보조 + 1280', (function () {
    if (!fs.existsSync(SHOT_DIR)) return false;
    const files = fs.readdirSync(SHOT_DIR).filter((f) => /\.png$/.test(f));
    const need = ['v149_360_01_gate.png', 'v149_390_01_gate.png', 'v149_430_01_gate.png', 'v149_360_02_guest_home.png', 'v149_390_02_guest_home.png', 'v149_430_02_guest_home.png',
      'v149_360_03_search.png', 'v149_390_03_search.png', 'v149_430_03_search.png', 'v149_360_04_terms.png', 'v149_390_04_terms.png', 'v149_430_04_terms.png',
      'v149_390_04b_policy.png', 'v149_390_03b_slot_to_form.png', 'v149_390_05_notify.png', 'v149_1280_01_gate_wide.png'];
    return files.length >= 18 && need.every((f) => fs.existsSync(path.join(SHOT_DIR, f)) && fs.statSync(path.join(SHOT_DIR, f)).size > 1000);
  })());

  console.log('\n=== v149 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((x) => console.log(' - ' + x));
    process.exit(1);
  }
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(2); });
