#!/usr/bin/env node
/*
 * 똑똑쌤 v140 — 추천 레일 실데이터 정리 · 결제 시트 머리 경계 · 1280 필터/카드 간격
 * 실행: cd tests && node --max-old-space-size=2000 app.v122.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 환자 화면의 두 레일(홈 '우리동네 선생님' · 선생님 탭 '추천 선생님')은 목록과 같은
 *     patientTeachers에서 고른다 — v119에서 목록만 실제 프로필로 바꾸면서 레일이 시드 8명을
 *     그대로 읽어, 존재하지 않는 예시 선생님(박서준·최영호·정민아·이하늘)이 후기 수와 함께 남았다.
 *     (개발 도구를 켜지 않은 환자 화면에서는 대표 1명만 — 인원 표기와 같은 수.)
 *   · 대표 프로필 카드에 없는 사실을 만들지 않는다 — '경력 0년'·'0.0 · 후기 0' 대신 경력 줄을 빼고 '리뷰 없음'.
 *     순위 배지('1위')는 견줄 후보가 셋 이상일 때만 붙는다.
 *   · 결제 시트(390) 머리에 1px 구분선이 있고, 본문이 스크롤된 동안에만 머리 아래 그림자가 켜진다.
 *   · 1280 선생님 화면 — 지역 칩 아이콘과 글자 사이 간격, 카드 지표(응답률/표본 부족) 줄 간격.
 *   · 단가·정책 값과 문자 발송(dry_run)은 그대로다.
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(__dirname, '..', 'src', 'app.template.html'), 'utf8');

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom(o) {
  o = o || {};
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) vc.emit('x', e.message); });
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/' + (o.search || '?auth=demo&intro=0&skipTutorial=1'),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(w) {
      if (o.devtools) w.__TT_DEVTOOLS__ = true;
      w.matchMedia = (q) => ({ media: q, matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
    }
  });
  return { dom, window: dom.window, doc: dom.window.document };
}
async function boot(o) {
  const ctx = makeDom(o);
  const until = Date.now() + 40000;
  while (!ctx.window.__ttokttokBooted && Date.now() < until) await sleep(30);
  await sleep(450);
  return ctx;
}
function helpers(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (el) el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const text = (s) => (((typeof s === 'string' ? $(s) : s) || {}).textContent || '').replace(/\s+/g, ' ').trim();
  return { $, $$, click, text };
}
const FAKE = /박서준|최영호|정민아|이하늘|김도현|윤지수|오세훈|한가온/;

(async () => {
  /* ── 0) 버전·정적 계약 ─────────────────────────────────────────── */
  const metaVer = (HTML.match(/<meta name="app-version" content="([^"]+)">/) || [])[1];
  ok('A1 meta v122', metaVer === 'v140', metaVer);
  ok('A2 템플릿도 v122', /<meta name="app-version" content="v140">/.test(TPL));
  ok('A3 마이페이지 푸터 표기도 v122', /id="mpVer121">검증된 재활 선생님이 집으로 · 똑똑쌤 v140</.test(HTML));
  ok('A4 설정 시트 버전 표기도 v122', /id="setVer98">똑똑쌤 v140 ·/.test(HTML));
  ok('A5 옛 표기(v121) 남지 않음', !/똑똑쌤 v121/.test(HTML) && !/똑똑쌤 v121/.test(TPL));

  /* ── 1) 레일이 읽는 데이터 출처(소스 계약) ─────────────────────── */
  ok('B1 홈 레일이 patientTeachers를 쓴다',
    /function nearTeachers\(\) \{\s*return patientTeachers\(\)\.filter\(function \(t\) \{ return t\.zone === '수도권'; \}\)/.test(TPL));
  ok('B2 선생님 탭 추천 레일도 patientTeachers를 쓴다',
    /function picks\(\) \{\s*return patientTeachers\(\)\.slice\(\)/.test(TPL));
  ok('B3 두 레일 모두 시드 배열(teachers)을 직접 읽지 않는다',
    !/return teachers\.filter\(function \(t\) \{ return t\.zone === '수도권'; \}\)/.test(TPL) &&
    !/return teachers\.slice\(\)\.sort\(function \(a, b\) \{\s*var ga = ORDER/.test(TPL));
  ok('B4 내 주변·지역 안내도 patientTeachers', /return patientTeachers\(\)\.filter\(function \(t\) \{ return teacherDistrictIdsOf\(t\)\.indexOf\(did\) !== -1; \}\)/.test(TPL));
  ok('B5 인원 표기는 patientTeachers 수를 센다',
    /var total = patientTeachers\(\)\.length;/.test(TPL) &&
    /el\.textContent = \(n === total \? total \+ '명의 선생님' : n \+ '명의 선생님 · 전체 ' \+ total \+ '명'\);/.test(TPL));

  /* ── 2) 환자 화면(개발 도구 없음) — 실제 프로필 1명 ─────────────── */
  const R = await boot({ devtools: false });
  const r = helpers(R.window, R.doc);
  ok('C1 개발 도구 없이 고객 화면으로 부팅', !!r.$('.tabbar[data-mode="customer"]:not([hidden])'));
  ok('C2 목록은 실제 프로필만(대표 1명)', r.$$('#teacherList .teacher').length === 1, r.$$('#teacherList .teacher').length);
  ok('C3 인원 표기 = 1명의 선생님', r.text('#teacherResultCount94') === '1명의 선생님', r.text('#teacherResultCount94'));

  const nearCards = r.$$('#h82NearTrack .h82-tcard');
  ok('C4 홈 우리동네 레일에 예시 선생님이 없다', nearCards.length === 1 && !FAKE.test(r.text('#h82NearTrack')),
    r.text('#h82NearTrack').slice(0, 80));
  ok('C5 홈 레일 카드가 대표 프로필이다', nearCards.length === 1 && nearCards[0].getAttribute('data-teacher') === 'owner');
  ok('C6 홈 레일에 후기 128·94 같은 예시 후기 수가 없다', !/후기 128|후기 61|후기 76|후기 94/.test(r.text('#h82NearTrack')));

  r.click(r.$('.tabbtn[data-tab="teachers"]'));
  await sleep(900);
  const pickCards = r.$$('#teacherPick88Track .pick88-card');
  ok('C7 추천 레일에 예시 선생님이 없다', !FAKE.test(r.text('#teacherPick88Track')) && pickCards.length === 1,
    r.text('#teacherPick88Track').slice(0, 90));
  ok('C8 추천 카드는 대표 한 장', pickCards.length === 1 && pickCards[0].getAttribute('data-teacher') === 'owner');
  ok('C9 한 명뿐이면 순위 배지를 붙이지 않는다', r.$$('#teacherPick88Track .pk97-rank').length === 0);
  ok('C10 선생님 화면 어디에도 예시 이름이 없다', !FAKE.test(r.text('#screen-teachers')));

  /* 없는 사실을 만들지 않는다 */
  const nearTxt = r.text('#h82NearTrack');
  ok('D1 홈 카드에 경력 0년이 없다', !/경력 0년/.test(nearTxt), nearTxt);
  ok('D2 홈 카드에 0.0 별점이 없다', !/0\.0/.test(nearTxt), nearTxt);
  ok('D3 홈 카드에 대표 배지', /대표/.test(nearTxt));
  ok('D4 홈 카드에 응답률 표기가 남는다', /응답률/.test(nearTxt));
  const pickTxt = r.text('#teacherPick88Track');
  ok('D5 추천 카드에 경력 0년이 없다', !/경력 0년/.test(pickTxt), pickTxt);
  ok('D6 추천 카드는 후기가 없으면 리뷰 없음', /리뷰 없음/.test(pickTxt) && !/0\.0/.test(pickTxt), pickTxt);
  ok('D7 목록 카드도 같은 사실(경력 0년 없음)', !/경력 0년/.test(r.text('#teacherList')));

  /* 레일 ⊆ 실제 프로필 */
  ok('D8 레일의 선생님은 모두 patientTeachers 안에 있다', (function () {
    const ids = r.$$('#h82NearTrack .h82-tcard').map((el) => el.getAttribute('data-teacher'));
    const list = Array.from(R.doc.querySelectorAll('#teacherList .teacher')).map((el) => el.getAttribute('data-teacher'));
    return ids.length > 0 && ids.every((id) => list.indexOf(id) !== -1);
  })());

  /* ── 3) 개발 도구(시연) — 레일도 같은 목록에서 고른다 ───────────── */
  const D = await boot({ devtools: true });
  const d = helpers(D.window, D.doc);
  d.click(d.$('.tabbtn[data-tab="teachers"]'));
  await sleep(900);
  ok('E1 시연에서는 예시 프로필이 검증용으로 보인다(개발 도구 한정)', d.$$('#teacherList .teacher').length === 14,
    d.$$('#teacherList .teacher').length);
  ok('E2 시연 인원 표기도 14명', /14명의 선생님/.test(d.text('#teacherResultCount94')), d.text('#teacherResultCount94'));
  ok('E3 시연 레일 카드 4장', d.$$('#teacherPick88Track .pick88-card').length === 4 && d.$$('#h82NearTrack .h82-tcard').length === 4,
    [d.$$('#teacherPick88Track .pick88-card').length, d.$$('#h82NearTrack .h82-tcard').length]);
  ok('E4 시연 레일도 patientTeachers 안에서 고른다(레일 ⊆ 목록)', (function () {
    const ids = d.$$('#teacherPick88Track .pick88-card').map((el) => el.getAttribute('data-teacher'));
    const list = Array.from(D.doc.querySelectorAll('#teacherList .teacher')).map((el) => el.getAttribute('data-teacher'));
    return ids.length === 4 && ids.every((id) => list.indexOf(id) !== -1);
  })());
  ok('E5 후보가 셋 이상이면 순위 배지 3장', d.$$('#teacherPick88Track .pk97-rank').length === 3,
    d.$$('#teacherPick88Track .pk97-rank').length);

  /* ── 4) 결제 시트(390) 머리 경계 ───────────────────────────────── */
  ok('F1 머리에 1px 구분선', /\.bsheet101-head\{[^}]*border-bottom:1px solid var\(--divider\)/.test(TPL));
  ok('F2 스크롤 상태 그림자 규칙', /\.bsheet101-head\.is-scrolled101\{[^}]*box-shadow:0 8px 14px -12px/.test(TPL));
  ok('F3 머리가 본문 위에 겹쳐 그려진다(z-index)', /\.bsheet101-head\{[^}]*position:relative;z-index:2/.test(TPL));
  ok('F4 스크롤 감지 훅이 붙어 있다', /window\.__ttokttokHead122 = \{ sync: sync/.test(HTML));
  const body = r.$('#bookSheetBody101');
  const head = r.$('#bookSheet101 .bsheet101-head');
  ok('F5 시트 머리·본문이 DOM에 있다', !!body && !!head);
  if (body && head) {
    body.scrollTop = 120;
    body.dispatchEvent(new R.window.Event('scroll'));
    ok('F6 스크롤하면 머리에 그림자가 켜진다', head.classList.contains('is-scrolled101'));
    body.scrollTop = 0;
    body.dispatchEvent(new R.window.Event('scroll'));
    ok('F7 맨 위로 오면 그림자가 꺼진다', !head.classList.contains('is-scrolled101'));
  }

  /* ── 5) 1280 필터 칩·카드 지표 간격 ────────────────────────────── */
  ok('G1 지역 칩 아이콘-글자 사이 7px', /#teacherRegion94\{flex:1 1 auto;gap:7px\}/.test(TPL));
  ok('G2 지역 칩 화살표 색을 낮춘다', /#teacherRegion94 \.t94-chev\{color:var\(--v7x-ink-3\);\}/.test(TPL));
  ok('G3 카드 지표 줄 간격 4px', /#teacherList \.t94c \.t90-i\{display:flex;flex-direction:column;gap:4px;/.test(TPL));
  ok('G4 지표 이름 줄높이 1.4', /#teacherList \.t94c \.t90-k\{[^}]*line-height:1\.4;/.test(TPL));

  /* ── 6) 값은 그대로 — 단가·무료 평가·문자 dry_run ───────────────── */
  ok('H1 회당 90,000원 표기 그대로', /1회 60분/.test(r.text('#teacherList')) && /90,000원/.test(r.text('#teacherList')));
  ok('H2 상품 금액(10회권 900,000 · 12회권 1,080,000) 그대로',
    /p10: \{ name: '10회권', sessions: 10, price: 900000,/.test(HTML) &&
    /p12: \{ name: '12회권', sessions: 12, price: 1080000,/.test(HTML));
  ok('H3 첫 방문 평가 무료 문구 그대로', /첫 방문 평가 무료/.test(HTML));
  ok('H4 문자는 여전히 dry_run(라이브 플래그 없음)', !/__TTSMS_LIVE = true/.test(HTML) && /__TTSMS_LIVE === true/.test(HTML));

  R.window.close();
  D.window.close();

  console.log('\n=== v122 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { console.log(fails.map((x) => '  ✗ ' + x).join('\n')); process.exit(1); }
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(2); });
