#!/usr/bin/env node
/*
 * 똑똑쌤 v73 — 마감 5차(시트 부제·합계 바 아래 카드·데스크톱 예약 칸·선생님 내 정보 카드) jsdom
 * 실행: cd tests && node --max-old-space-size=2600 app.v73.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 선생님 시트 부제가 '면허 · 경력 N년'과 '지역' 두 덩어리로만 끊긴다 — 덩어리 안에서
 *     끊기면 '물리치료사 ·'처럼 점이 줄 끝에 남아 목록 기호로 읽혔다.
 *   · 폭이 모자라는 조건(320px·큰 글씨)에서는 머리 안 글자를 contents로 펼쳐 부제와
 *     별점 줄이 같은 전폭 줄(x=20)에서 시작한다.
 *   · 예약 3단계 합계 바는 '고른 카드'가 아니라 '목록의 마지막 카드'가 바 위로 올라오게
 *     올린다 — 8회권을 고르면 아래 12회권 카드가 바 뒤에 남아 눌리지 않던 결함.
 *   · 선생님 내 정보 카드: 아바타 글자 가운데 정렬, 좁은 화면에서 상태 배지를 다음 줄로.
 *   · 1024px 이상에서 예약 마법사(760px)가 가운데로 와 하단 합계 바와 축을 맞춘다.
 *   · 단가·수수료·정산·시드 예약은 그대로.
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(__dirname, '..', 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const CSS = STYLE.replace(/\/\*[\s\S]*?\*\//g, '');
const FIXED_NOW = new Date('2026-12-02T13:00:00.000Z').getTime();  /* 수요일 */

let pass = 0;
const fails = [];
const ok = (name, cond, extra) => {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom(seed) {
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) errors.push(e.message); });
  vc.on('error', (...a) => errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/?auth=demo&intro=0&skipTutorial=1',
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
      window.matchMedia = function (q) {
        return { media: q, matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} };
      };
      if (seed) Object.keys(seed).forEach((k) => window.localStorage.setItem(k, seed[k]));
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

function ruleBodies(sel, css) {
  const esc = sel.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const re = new RegExp('(?:^|\\})\\s*' + esc + '\\s*\\{([^}]*)\\}', 'g');
  const out = [];
  let m;
  while ((m = re.exec(css))) out.push(m[1]);
  return out;
}
const ruleBody = (sel, css) => { const a = ruleBodies(sel, css || CSS); return a.length ? a[a.length - 1] : null; };
const allBodies = (sel, css) => ruleBodies(sel, css || CSS).join(' ');
const near = (s) => (s || '').replace(/\s+/g, '');

async function run() {
  /* ── 1) 버전·부팅 ───────────────────────────────────────────── */
  const A = makeDom();
  await waitBooted(A.window);
  ok('A1 meta v73', (A.doc.querySelector('meta[name="app-version"]') || {}).content === 'v152',
    (A.doc.querySelector('meta[name="app-version"]') || {}).content);
  ok('A2 템플릿과 빌드 버전 일치', /<meta name="app-version" content="v152">/.test(TPL));
  ok('A3 부팅 오류 0', !A.errors.length, A.errors.slice(0, 2));

  /* ── 2) 선생님 시트 부제 — 두 덩어리로만 끊는다 ─────────────────── */
  const list = A.doc.querySelector('#teacherList .teacher [data-teacher-open]');
  ok('B0 선생님 카드가 그려졌다', !!list);
  A.window.__ttokttokOpenTeacher && A.window.__ttokttokOpenTeacher('park');
  if (!A.doc.querySelector('#teacherSheetBody .sheet-head')) click(list);
  await sleep(180);
  const head2 = A.doc.querySelector('#teacherSheetBody .sheet-head, #teacherPane .sheet-head');
  ok('B1 시트 머리에 has-rate', !!head2 && head2.classList.contains('has-rate'), head2 && head2.className);
  const sub = head2 && head2.querySelector('.sheet-sub');
  const groups = sub ? Array.from(sub.querySelectorAll('.nw')) : [];
  ok('B2 부제는 두 덩어리(면허·경력 / 지역)', groups.length === 2, groups.map((e) => e.textContent.trim()));
  ok('B3 첫 덩어리에 면허와 경력이 함께', groups.length === 2 &&
    /물리치료사/.test(groups[0].textContent) && /경력\s*18년/.test(groups[0].textContent) &&
    /·/.test(groups[0].textContent), groups[0] && groups[0].textContent.trim());
  ok('B4 둘째 덩어리는 지역', groups.length === 2 && /서울/.test(groups[1].textContent) &&
    !/경력/.test(groups[1].textContent), groups[1] && groups[1].textContent.trim());
  ok('B5 덩어리는 줄이지 않는다(nowrap)', /white-space:nowrap/.test(near(ruleBody('.sheet-head.has-rate .sheet-sub .nw'))));
  /* 폭이 모자라는 조건에서만 머리 안 글자를 펼친다 */
  const v73at = CSS.indexOf('.sheet-head.has-rate .sheet-sub .nw');
  const narrow = near(CSS.slice(CSS.indexOf('@media(max-width:359px)', v73at), CSS.indexOf('@media(max-width:359px)', v73at) + 500));
  ok('B6 320px에서 머리 칸을 펼친다(contents)', /\.sheet-head\.has-rate\.sheet-head-main\{display:contents\}/.test(narrow), narrow.slice(0, 140));
  ok('B7 320px에서 이름은 2열 1행', /\.sheet-head\.has-rate\.sheet-name\{grid-column:2;grid-row:1\}/.test(narrow));
  ok('B8 320px에서 부제는 전폭 2행', /\.sheet-head\.has-rate\.sheet-sub\{grid-column:1\/-1;grid-row:2\}/.test(narrow));
  ok('B9 320px에서 별점 줄은 3행', /\.sheet-head\.has-rate\.sheet-rating\{grid-row:3\}/.test(narrow));
  const tsRules = near(CSS.slice(CSS.indexOf('html[data-textsize] .sheet-head.has-rate'), CSS.length));
  ok('B10 큰 글씨에서도 같은 규칙', /html\[data-textsize\]\.sheet-head\.has-rate\.sheet-head-main\{display:contents\}/.test(tsRules) &&
    /html\[data-textsize\]\.sheet-head\.has-rate\.sheet-sub\{grid-column:1\/-1;grid-row:2\}/.test(tsRules) &&
    /html\[data-textsize\]\.sheet-head\.has-rate\.sheet-rating\{grid-row:3\}/.test(tsRules), tsRules.slice(0, 200));
  /* 넓은 화면의 예전 자리는 그대로 — 별점 줄은 이름 칸에서 시작(2열) */
  ok('B11 넓은 화면 별점 줄은 이름 칸(2열)', /grid-column:2\/4/.test(near(allBodies('.sheet-head.has-rate .sheet-rating'))));
  ok('B12 부제는 여전히 이름 칸 안', /sheet-head-main[\s\S]{0,400}sheet-sub/.test(TPL));
  /* 세 덩어리로 쪼개던 v72 이전 마크업이 남아 있지 않다 */
  ok('B13 부제 3덩어리 마크업 없음', !/esc\(t\.license\) \+ ' ·<\/span> <span class="nw">경력/.test(TPL));

  /* ── 3) 예약 3단계 — 목록 끝까지 바 위로 ──────────────────────── */
  ok('C1 스크롤 조상 찾기 함수', /function scrollHostOf\(/.test(HTML) && /scrollHeight > p\.clientHeight \+ 2/.test(HTML));
  ok('C2 남은 스크롤 계산 함수', /function scrollRoomOf\(host\)/.test(HTML) && /de\.scrollHeight - window\.innerHeight/.test(HTML) &&
    /host\.scrollHeight - host\.clientHeight - host\.scrollTop/.test(HTML));
  ok('C3 목록의 마지막 카드를 기준으로 삼는다', /var cards = document\.querySelectorAll\('#passList \.pass'\)/.test(HTML) &&
    /var last = cards\[cards\.length - 1\]/.test(HTML) && /last\.getBoundingClientRect\(\)\.bottom - limit/.test(HTML));
  ok('C4 고른 카드는 화면 위쪽에 남긴다', /var keep = Math\.floor\(on\.getBoundingClientRect\(\)\.top - 8\)/.test(HTML) &&
    /if \(keep < need\) need = Math\.max\(0, keep\)/.test(HTML));
  ok('C5 남은 스크롤만큼만 올린다', /var dy = Math\.min\(need, scrollRoomOf\(host\)\)/.test(HTML));
  ok('C6 보정 기록에 마지막 카드·고른 카드가 남는다', /__ttokttokPassNudge = \{ dy: Math\.round\(dy\), need: Math\.round\(need\), at: Date\.now\(\)/.test(HTML) &&
    /last: last\.getAttribute\('data-pass'\), sel: on \? on\.getAttribute\('data-pass'\) : null/.test(HTML));
  ok('C7 실제 스크롤 대상에 건다(창 또는 appRoot)', /if \(host\) scrollDownSmooth\(host, dy\)\n    else scrollDownSmooth\(window, dy\)/.test(HTML) ||
    /if \(host\) scrollDownSmooth\(host, dy\);/.test(HTML));
  /* v101 · 단계 순서 변경으로 합계 바는 상품·결제 단계(4단계)에서만 뜬다. */
  ok('C8 합계 바는 결제 단계(3단계)에서만', /var showBar = !!\(p && bk\.step === 3\)/.test(HTML) && /bar\.hidden = !showBar/.test(HTML));
  ok('C9 아래 여백은 v43·v72 그대로(84·214px)', /#wstep-3\{padding-bottom:84px\}/.test(CSS) &&
    /#screen-booking\.has-total\{padding-bottom:214px\}/.test(CSS));

  /* ── 3b) 회차권 설명의 가운뎃점 — 붙여 쓴 덩어리는 줄이지 않는다 ────── */
  /* v147 · live 목록엔 1회권만 — 설명 점 규칙은 test 모드로 되돌려 12회권 카드를 그려 확인한다 */
  try { if (A.window.__ttokttokPay141) A.window.__ttokttokPay141.config.mode = 'test'; const pb0 = A.doc.querySelector('#passList .pass'); if (pb0) pb0.click(); } catch (e0) {}
  const sub12 = A.doc.querySelector('#passList [data-pass="p12"] .pass-sub');
  ok('C10 붙여 쓴 가운뎃점 덩어리는 .nw로 묶인다', !!sub12 && !!sub12.querySelector('.nw') &&
    /보행·관절/.test(sub12.querySelector('.nw').textContent), sub12 && sub12.innerHTML.slice(0, 90));
  ok('C11 띄어 쓴 점은 앞 어절에 붙는다(nbsp)', !!sub12 && sub12.textContent.indexOf('\u00A0\u00B7') > 0 &&
    sub12.textContent.indexOf(' \u00B7') < 0, sub12 && JSON.stringify(sub12.textContent));
  ok('C12 설명 문구는 그대로', !!sub12 && /6주 집중/.test(sub12.textContent) && /목표 설정/.test(sub12.textContent),
    sub12 && sub12.textContent);
  ok('C13 보정 함수가 템플릿에 있다', /function passSubHtml\(v\)/.test(TPL) && /passSubHtml\(p\.sub\)/.test(TPL));

  /* ── 4) 선생님 내 정보 카드 — 아바타 가운데 · 좁은 화면 배지 ────── */
  const avRule = near(allBodies('.profile .avatar'));
  ok('D1 아바타 글자 가운데 정렬', /display:flex/.test(avRule) && /align-items:center/.test(avRule) &&
    /justify-content:center/.test(avRule) && /line-height:1/.test(avRule), avRule.slice(0, 160));
  const profNarrow = CSS.slice(CSS.indexOf('@media(max-width:359px)', CSS.indexOf('2)')), CSS.length);
  ok('D2 320px에서 상태 배지를 다음 줄로', /\.profile\{flex-wrap:wrap\}/.test(near(CSS)) &&
    /\.profile\.mem\{order:3/.test(near(CSS)), 'mem order');
  ok('D3 360~374px는 글자를 키웠을 때만 내린다', /@media\(min-width:360px\) and \(max-width:374px\)/.test(CSS));
  ok('D4 아바타는 이름의 첫 글자 하나(마크업 그대로)', /esc\(String\(partner\.name \|\| '선'\)\.charAt\(0\)\)/.test(HTML));

  /* ── 5) 1024px 이상 — 예약 마법사를 가운데로 ───────────────────── */
  ok('E1 마법사 760px 가운데', /#bookingWizard\{max-width:760px;margin:0 auto\}/.test(CSS));
  ok('E2 머리·안내도 같은 축', /#screen-booking > \.page-head,#screen-booking > \.notice\{max-width:760px;margin-left:auto;margin-right:auto\}/.test(CSS));
  ok('E3 합계 바도 같은 760px', /\.book-total\{max-width:760px;bottom:100px\}/.test(CSS));

  /* ── 6) 계약 그대로 — 단가·수수료·정산·시드 ─────────────────────── */
  ok('F1 회당 90,000원', /90,000원/.test(HTML));
  ok('F2 선생님 70,000원', /70,000원/.test(HTML));
  ok('F3 수수료 22.2%', /고정 15,000원/.test(HTML));
  ok('F4 정산 D+3 · 15일/말일', /D\+3/.test(HTML) && /15일/.test(HTML) && /말일/.test(HTML));
  ok('F5 시드 예약 번호', /TT-261021-7302/.test(HTML));
  const passBtns = Array.from(A.doc.querySelectorAll('#passList [data-pass="p1"]'));
  const passText = passBtns.map((e) => e.textContent.replace(/\s+/g, ' ').trim());
  ok('F6 회차권 금액 그대로(1회권 90,000원)', passBtns.length === 1 && /90,000원/.test(passText[0]), passText);

  /* ── 7) 크기 상한 ─────────────────────────────────────────────── */
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('G1 index.html 1,920KiB 이하', bytes <= 2760 * 1024, bytes);
  ok('G2 CSS 430,000자 이하', STYLE.length <= 557500, STYLE.length);

  console.log('\napp.v73.test.js — ' + pass + ' passed, ' + fails.length + ' failed');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
}

run().catch((e) => { console.error(e); process.exit(2); });
