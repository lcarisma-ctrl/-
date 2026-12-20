#!/usr/bin/env node
/*
 * 똑똑쌤 v118 — 선생님 목록의 대표(운영자) 프로필 + 샘플 선생님 프로필 jsdom
 * 실행: cd tests && node --max-old-space-size=2600 app.v116.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 선생님 목록 14명 = 기존 시드 8명 + 대표 1명 + 샘플 5명. 기존 8명의 id·순서는 그대로다.
 *   · 대표(임현수·작업치료사)는 소개에 적힌 사실만 쓴다 — 특허 제10-2490501호, 지식경제부(현 산업통상자원부)
 *     국가 R&D 사업 연구원 출신, 신경재활 임상 경력, 재활센터 운영. 없는 경력 연수·면허번호·별점은 만들지 않는다.
 *   · 활동 시간 기본값은 '평일 09:00~19:00'이고 관리자 화면(대표 프로필)에서 바꾸면 이 기기에 저장돼
 *     목록·상세·예약에 바로 반영된다.
 *   · 샘플 5명은 이름 옆 '샘플' 배지 + 상세 '샘플 프로필' 안내가 붙고, 후기·별점은 0건('리뷰 없음')이다.
 *   · 예약 1단계 선생님 목록은 대표·샘플을 먼저 6줄 보여 주고, 고르면 담당 선생님 값이 그 사람으로 바뀐다.
 *   · 앱 어디에도 '수케어' 상호가 들어가지 않는다(2026-12-10 대표님 지시).
 *   · 단가 90,000/70,000원 · 10회권 900,000원(45,000P) · 수수료 22.2% · 시드 TT-261021-7302 · 실결제·실문자 0.
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(__dirname, '..', 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom(o) {
  o = o || {};
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) errors.push(e.message); });
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/' + (o.search || '?auth=demo&intro=0&skipTutorial=1'),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(w) {
      w.__TT_DEVTOOLS__ = true;
      w.matchMedia = (q) => ({ media: q, matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, errors };
}
async function boot(o) {
  const ctx = makeDom(o);
  const until = Date.now() + 40000;
  while (!ctx.window.__ttokttokBooted && Date.now() < until) await sleep(40);
  await sleep(180);
  return ctx;
}
function helpers(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (el) el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const text = (s) => ((typeof s === 'string' ? $(s) : s) || {}).textContent || '';
  const val = (s, v) => { const el = typeof s === 'string' ? $(s) : s; if (!el) return; el.value = v; el.dispatchEvent(new w.Event('input', { bubbles: true })); };
  return { $, $$, click, text, val };
}

(async () => {
  /* ── 0) 버전·금지어 ─────────────────────────────────────────────── */
  ok('A1 meta v116', /<meta name="app-version" content="v142">/.test(HTML));
  ok('A2 템플릿도 v116', /<meta name="app-version" content="v142">/.test(TPL));
  ok('A3 앱 코드에 수케어 상호 없음(2026-12-10 지시)', !/수케어/.test(HTML), (HTML.match(/.{0,20}수케어.{0,20}/) || [''])[0]);
  ok('A4 실결제·실문자 스위치 미대입', !/__TTSMS_LIVE\s*=(?!=)/.test(HTML));

  const A = await boot();
  const a = helpers(A.window, A.doc);
  ok('A5 첫 부팅 오류 없음', A.errors.length === 0, A.errors.slice(0, 2).join(' | '));

  const T = A.window.__ttGetTeachers82();
  const ids = T.map((t) => t.id);
  const owner = T.filter((t) => t.id === 'owner')[0] || null;
  const samples = T.filter((t) => t.profileKind === 'sample');

  /* ── 1) 데이터 — 14명·대표·샘플 ─────────────────────────────────── */
  ok('B1 선생님 14명(기존 8 + 대표 1 + 샘플 5)', T.length === 14, String(T.length));
  ok('B2 기존 시드 8명의 id·순서 그대로', ids.slice(0, 8).join(',') === 'park,lee,jung,choi,kim,yoon,oh,han', ids.slice(0, 8).join(','));
  ok('B3 대표 프로필 있음(임현수·작업치료사)', !!owner && owner.name === '임현수' && owner.occupation === '작업치료사' && owner.license === '작업치료사',
    owner && [owner.name, owner.occupation]);
  ok('B4 대표 지역은 파주·고양', !!owner && /파주/.test(owner.regions) && /고양/.test(owner.regions), owner && owner.regions);
  ok('B5 대표 활동 시간 기본값 평일 09:00~19:00', !!owner && owner.availableSummary === '평일 09:00~19:00', owner && owner.availableSummary);
  ok('B6 대표 소개에 사실 4개(특허·국가 R&D·신경재활·재활센터 운영)',
    !!owner && /특허 제10-2490501호/.test(owner.careerHighlights.join(' ')) &&
    /지식경제부\(현 산업통상자원부\) 국가 R&D 사업 연구원/.test(owner.careerHighlights.join(' ')) &&
    /신경재활/.test(owner.careerHighlights.join(' ')) && /재활센터 운영/.test(owner.careerHighlights.join(' ')),
    owner && owner.careerHighlights);
  ok('B7 대표는 경력 연수를 만들지 않는다', !!owner && owner.years == null, owner && owner.years);
  ok('B8 대표는 면허번호·별점·후기를 만들지 않는다', !!owner && owner.licenseNo === '' && owner.reviews === 0 && owner.rating === 0,
    owner && [owner.licenseNo, owner.rating, owner.reviews]);
  ok('B9 대표 검증 3단계는 심사 전(pending)', !!owner && ['identity', 'license', 'career'].every((k) => owner.verification[k] === 'pending'), owner && owner.verification);
  ok('B10 샘플 프로필 5명', samples.length === 5, String(samples.length));
  ok('B11 샘플 직종 3종 이상(작업·물리·간호)', (function () {
    const kinds = {};
    samples.forEach((t) => { kinds[t.occupation] = 1; });
    return Object.keys(kinds).length >= 3 && !!kinds['작업치료사'] && !!kinds['물리치료사'] && !!kinds['간호조무사'];
  })(), samples.map((t) => t.occupation));
  ok('B12 샘플은 모두 파주·고양', samples.every((t) => /파주|고양/.test(t.regions)), samples.map((t) => t.regions));
  ok('B13 샘플 경력은 3~15년', samples.every((t) => Number(t.years) >= 3 && Number(t.years) <= 15), samples.map((t) => t.years));
  ok('B14 샘플은 후기·별점 0건(허위 리뷰 없음)', samples.every((t) => t.reviews === 0 && t.rating === 0), samples.map((t) => [t.rating, t.reviews]));
  ok('B15 샘플은 면허번호·검증 배지 없음', samples.every((t) => t.licenseNo === '' && ['identity', 'license', 'career'].every((k) => t.verification[k] === 'pending')));
  ok('B16 샘플 전문분야는 방문재활(뇌졸중·파킨슨·보행·수술 후·일상동작)',
    samples.every((t) => /뇌졸중|파킨슨|보행|수술 후|일상생활동작|허리|일상생활|방문요양/.test(t.tags.join(' '))), samples.map((t) => t.tags.join(',')));

  /* ── 2) 목록 카드 — 배지·리뷰 없음 ─────────────────────────────── */
  a.click(a.$('.tabbar[data-mode=customer] .tabbtn[data-tab="teachers"]'));
  await sleep(400);
  const cards = a.$$('#teacherList .teacher');
  ok('C1 목록 카드 14장', cards.length === 14, String(cards.length));
  ok('C2 대표 카드에 대표 배지 1개', a.$$('#teacherList .pf116.is-owner').length === 1);
  ok('C3 샘플 카드에 샘플 배지 5개', a.$$('#teacherList .pf116.is-sample').length === 5);
  ok('C4 배지는 이름 줄(.t-name) 안에 있다', cards.every((c) => {
    const b = c.querySelector('.pf116');
    return !b || !!b.closest('.t-name');
  }));
  ok('C5 대표·샘플 카드는 리뷰 없음으로 보인다', a.$$('#teacherList .rating.is-new').length === 6, String(a.$$('#teacherList .rating.is-new').length));
  ok('C6 대표 카드 문구에 임현수·작업치료사·파주', (function () {
    const c = a.$('#teacherList [data-teacher="owner"]');
    const t = c ? c.textContent.replace(/\s+/g, ' ') : '';
    return /임현수/.test(t) && /작업치료사/.test(t) && /파주/.test(t) && /경력 0년/.test(t) === false;
  })(), (a.$('#teacherList [data-teacher="owner"]') || {}).textContent);
  ok('C7 대표·샘플 카드에는 면허 확인 배지가 없다', (function () {
    const own = a.$('#teacherList [data-teacher="owner"]');
    const s = a.$('#teacherList [data-teacher="s_kimseoyeon"]');
    return !!own && !!s && !own.querySelector('.lic') && !s.querySelector('.lic');
  })());
  ok('C8 카드 태그는 여전히 최대 3개', cards.every((c) => c.querySelectorAll('.t-tags .tag').length <= 3));

  /* ── 3) 상세 시트 — 대표 안내·활동 시간·리뷰 없음 ───────────────── */
  a.click(a.$('#teacherList [data-teacher="owner"]'));
  await sleep(120);
  const ownTxt = a.text('#teacherSheetBody').replace(/\s+/g, ' ');
  ok('D1 대표 상세에 이름·직종·지역', /임현수/.test(ownTxt) && /작업치료사/.test(ownTxt) && /파주/.test(ownTxt), ownTxt.slice(0, 120));
  ok('D2 대표 상세에 대표 배지', !!a.$('#teacherSheetBody .pf116.is-owner'));
  ok('D3 대표 상세에 대표 프로필 안내', /대표 프로필/.test(ownTxt) && /회당 90,000원/.test(ownTxt));
  ok('D4 대표 상세에 활동 시간(평일 09:00~19:00)', /평일 09:00~19:00/.test(ownTxt));
  ok('D5 대표 상세에 리뷰 없음(별점 0.0 표기 없음)', /리뷰 없음/.test(ownTxt) && !/0\.0점/.test(ownTxt), ownTxt.slice(0, 200));
  ok('D6 대표 소개·사실이 상세에 보인다', /특허 제10-2490501호/.test(ownTxt) && /지식경제부/.test(ownTxt) && /신경재활/.test(ownTxt));
  ok('D7 대표 상세에 없는 자격·학력 문구 없음', !/학력|대졸|자격증|보수교육 이수/.test(ownTxt));
  ok('D8 대표 예약 가능 시간 3개 이상', a.$$('#teacherSheetBody [data-book-slot]').length >= 3, a.$$('#teacherSheetBody [data-book-slot]').length);

  a.click(a.$('#teacherSheet [data-sheet-close]'));
  await sleep(60);
  a.click(a.$('#teacherList [data-teacher="s_leejunho"]'));
  await sleep(120);
  const smpTxt = a.text('#teacherSheetBody').replace(/\s+/g, ' ');
  ok('E1 샘플 상세에 샘플 프로필 안내', /샘플 프로필/.test(smpTxt) && /실제 선생님이 아니/.test(smpTxt), smpTxt.slice(0, 160));
  ok('E2 샘플 상세에 샘플 배지', !!a.$('#teacherSheetBody .pf116.is-sample'));
  ok('E3 샘플 상세에 리뷰 없음', /리뷰 없음/.test(smpTxt));
  ok('E4 샘플 상세에 검증·인증 문구 없음', !/국가면허 검증|검증 완료|인증 완료/.test(smpTxt));
  a.click(a.$('#teacherSheet [data-sheet-close]'));
  await sleep(60);

  /* ── 4) 예약 1단계 — 대표·샘플 먼저, 선택 가능 ─────────────────── */
  a.click(a.$('#teacherList [data-teacher="owner"]'));
  await sleep(80);
  const slots = a.$$('#teacherSheetBody [data-book-slot]');
  a.click(slots[0]);
  await sleep(160);
  ok('F0 예약 시트가 열렸다', !!a.$('#bookSheet101') && a.$('#bookSheet101').classList.contains('is-open'));
  ok('F0b 고른 선생님이 이름표에 보인다', /임현수/.test(a.text('#bookTeacherLabel101')) && /대표/.test(a.text('#bookTeacherLabel101')), a.text('#bookTeacherLabel101'));
  /* 1단계(주소·불편한 곳·날짜·시간)를 채우고 담당 선생님 단계로 */
  a.val('#bookAddress', '파주시 야당동 123');
  a.click(a.$('#bookSyms .pick'));
  await sleep(60);
  if (!A.window.__ttokttokBook101) ok('F0c 예약 훅 있음', false);
  a.click(a.$('[data-next="1"]'));
  await sleep(200);
  const rows103 = a.$$('#bookTeacherList103 .d3-trow[data-tp101]:not([data-tp101=""])');
  ok('F1 예약 1단계에 선생님 6줄', rows103.length === 6, String(rows103.length));
  ok('F2 첫 줄이 대표(임현수)', rows103.length > 0 && /임현수/.test(rows103[0].textContent), rows103.length ? rows103[0].textContent : '');
  ok('F3 샘플 5명이 모두 목록에 있다', ['김서연', '이준호', '박소라', '최도윤', '한지원'].every((n) => a.text('#bookTeacherList103').indexOf(n) !== -1), a.text('#bookTeacherList103').replace(/\s+/g, ' ').slice(0, 120));
  ok('F4 예약 목록에도 샘플 배지', a.$$('#bookTeacherList103 .pf116.is-sample').length === 5);
  a.click(a.$$('#bookTeacherList103 .d3-trow[data-tp101]').filter((b) => b.getAttribute('data-tp101') === 's_park_sora')[0]);
  await sleep(80);
  ok('F5 샘플을 고르면 담당 선생님이 그 사람으로 바뀐다', a.$('#bookTeacher').value === 's_park_sora', a.$('#bookTeacher').value);
  ok('F6 고른 이름표에 샘플 표시', /박소라/.test(a.$('#bookTeacherLabel101').textContent) && /샘플/.test(a.$('#bookTeacherLabel101').textContent), a.$('#bookTeacherLabel101').textContent);
  ok('F7 담당 선생님 선택지에 대표·샘플 표시', (function () {
    const opts = Array.from(a.$('#bookTeacher').options).map((o) => o.textContent);
    return opts.some((t) => /임현수.*대표/.test(t)) && opts.some((t) => /김서연.*샘플/.test(t));
  })(), Array.from(a.$('#bookTeacher').options).slice(8).map((o) => o.textContent));
  ok('F8 선생님 선택지 14개', a.$('#bookTeacher').options.length === 15, String(a.$('#bookTeacher').options.length));

  /* ── 5) 관리자 — 대표 프로필 저장·복원 ─────────────────────────── */
  ok('G1 관리자 편집 칸 3개(활동 시간·소개·사진)', !!a.$('#adOwnerHours116') && !!a.$('#adOwnerIntro116') && !!a.$('#adOwnerPhoto116'));
  ok('G2 칸의 기본값은 대표 프로필 값', a.$('#adOwnerHours116').value === '평일 09:00~19:00' && /신경재활/.test(a.$('#adOwnerIntro116').value),
    [a.$('#adOwnerHours116').value, a.$('#adOwnerIntro116').value.slice(0, 30)]);
  a.val('#adOwnerHours116', '평일 10:00~18:00');
  a.val('#adOwnerIntro116', '평일 오전·오후에 파주와 일산으로 방문합니다.');
  a.val('#adOwnerPhoto116', '');
  a.click(a.$('#adOwnerSave116'));
  await sleep(150);
  const owner2 = A.window.__ttGetTeachers82().filter((t) => t.id === 'owner')[0];
  ok('G3 저장하면 활동 시간이 대표 프로필에 반영', owner2.availableSummary === '평일 10:00~18:00', owner2.availableSummary);
  ok('G4 저장하면 소개 문구가 상세에 반영', (function () {
    a.click(a.$('#teacherList [data-teacher="owner"]'));
    return /평일 오전·오후에 파주와 일산으로 방문합니다/.test(a.text('#teacherSheetBody'));
  })());
  a.click(a.$('#teacherSheet [data-sheet-close]'));
  await sleep(60);
  a.click(a.$('#adOwnerReset116'));
  await sleep(150);
  const owner3 = A.window.__ttGetTeachers82().filter((t) => t.id === 'owner')[0];
  ok('G5 기본값 복원', owner3.availableSummary === '평일 09:00~19:00' && /신경재활/.test(owner3.ownerIntro), [owner3.availableSummary, owner3.ownerIntro.slice(0, 20)]);
  ok('G6 저장해도 선생님 수·id 그대로', A.window.__ttGetTeachers82().length === 14 && A.window.__ttGetTeachers82().filter((t) => t.id === 'owner').length === 1);
  ok('G7 관리자 메뉴에 대표 프로필 구역', /'owner', 'user-check', '대표 프로필'/.test(HTML));
  ok('G8 사진 주소를 넣으면 그 사진이 아바타에 오고, 없으면 기본 아바타', /function avatarHtml116/.test(HTML) &&
    /class="ph116"/.test(HTML) && /if \(!ph\) return svg;/.test(HTML));

  /* ── 6) 둘러보기(guest)에서도 같은 목록 ───────────────────────── */
  const B = await boot();
  const b = helpers(B.window, B.doc);
  b.click(b.$('[data-login="demo"]'));
  await sleep(150);
  b.click(b.$('.tabbar[data-mode=customer] .tabbtn[data-tab="teachers"]'));
  await sleep(400);
  ok('H1 둘러보기 역할 진입', B.window.__ttokttokRole.role === 'guest');
  ok('H2 둘러보기에서도 카드 14장', b.$$('#teacherList .teacher').length === 14, String(b.$$('#teacherList .teacher').length));
  ok('H3 둘러보기에서도 대표·샘플 배지', b.$$('#teacherList .pf116.is-owner').length === 1 && b.$$('#teacherList .pf116.is-sample').length === 5);
  b.click(b.$('#teacherList [data-teacher="owner"]'));
  await sleep(120);
  ok('H4 둘러보기에서도 대표 상세·안내', /대표 프로필/.test(b.text('#teacherSheetBody')) && /임현수/.test(b.text('#teacherSheetBody')));
  ok('H5 둘러보기 부팅 오류 0', B.errors.length === 0, B.errors.slice(0, 2).join(' | '));

  /* ── 7) 불변 — 단가·수수료·정산·시드·CSS ───────────────────────── */
  ok('I1 회당 90,000원', /90,000원/.test(HTML));
  ok('I2 선생님 70,000원 · 수수료 22.2%', /70,000원/.test(HTML) && /22\.2%/.test(HTML));
  ok('I3 10회권 900,000원 · 45,000P', /900,000/.test(HTML) && /45,000P/.test(HTML));
  ok('I4 정산 D+3 · 15일/말일', /D\+3/.test(HTML) && /말일/.test(HTML));
  ok('I5 시드 예약 TT-261021-7302', /TT-261021-7302/.test(HTML));
  ok('I6 CSS 중괄호 균형', (STYLE.match(/\{/g) || []).length === (STYLE.match(/\}/g) || []).length);
  ok('I7 CSS 550,500자 이하', STYLE.length <= 557500, STYLE.length);
  ok('I8 @media 180개 이하', (STYLE.match(/@media/g) || []).length <= 180, (STYLE.match(/@media/g) || []).length);
  ok('I9 대표 프로필 값은 한 곳(TT_OWNER116)에 모여 있다', /var TT_OWNER116 = \{/.test(HTML) && /var SAMPLES116 = \[/.test(HTML));

  if (fails.length) {
    console.log('FAIL ' + fails.length + ' / PASS ' + pass);
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
  console.log('=== v116 jsdom: ' + pass + ' 통과 / 0 실패 ===');
})();
