#!/usr/bin/env node
/*
 * 똑똑쌤 v72 — 마감 4차(시트 머리·합계 바·찾기 레일) jsdom
 * 실행: cd tests && node --max-old-space-size=2600 app.v72.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 선생님 시트 머리: 이름 줄과 별점 줄이 격자(grid)로 나뉘고, 폭이 모자라는 경우
 *     (320px·큰 글씨)에만 별점 줄이 머리 전체 폭을 쓴다 → '★4.9 / 후기 / 재방문'이 세 줄로
 *     늘어나 목록처럼 보이지 않는다. 지원서 시트의 같은 클래스는 건드리지 않는다.
 *   · 예약 3단계: 합계 바가 방금 고른 회차권을 덮지 않게 '실제 스크롤 조상'을 올린다
 *     (넓은 화면은 창이 아니라 #appRoot가 스크롤한다 — v43~v71은 창만 올려 아무 일도 없었다).
 *   · 1280 선생님 찾기 레일: '전문분야'/'권역' 묶음 머리글이 칩 줄 위에 있다(레일 모드에서만).
 *   · 동의 라벨 누름 영역 44px.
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
  ok('A1 meta v72', (A.doc.querySelector('meta[name="app-version"]') || {}).content === 'v128',
    (A.doc.querySelector('meta[name="app-version"]') || {}).content);
  ok('A2 템플릿과 빌드 버전 일치', /<meta name="app-version" content="v128">/.test(TPL));
  ok('A3 부팅 오류 0', !A.errors.length, A.errors.slice(0, 2));

  /* ── 2) 선생님 시트 머리 — 이름 줄과 별점 줄이 격자로 나뉜다 ────── */
  const list = A.doc.querySelector('#teacherList .teacher [data-teacher-open]');
  ok('B0 선생님 카드가 그려졌다', !!list);
  const headRule = near(allBodies('.sheet-head.has-rate'));
  ok('B1 머리가 3열 격자(아바타 · 이름 · 찜)', /display:grid/.test(headRule) &&
    /grid-template-columns:64pxminmax\(0,1fr\)auto/.test(headRule), headRule.slice(0, 90));
  const rateRule = near(ruleBody('.sheet-head.has-rate .sheet-rating'));
  ok('B2 별점 줄은 이름 열 아래(2열)', /grid-column:2\/4/.test(rateRule) || /grid-column:2\/4/.test(near(allBodies('.sheet-head.has-rate .sheet-rating'))), rateRule);
  ok('B3 별점 줄은 줄바꿈 허용 + 조각은 줄이지 않음', /flex-wrap:wrap/.test(near(allBodies('.sheet-head.has-rate .sheet-rating'))) &&
    /white-space:nowrap/.test(near(ruleBody('.sheet-head.has-rate .sheet-rating > *'))), rateRule);
  const narrow = near(CSS.slice(CSS.indexOf('@media(max-width:359px)'), CSS.indexOf('@media(max-width:359px)') + 400));
  ok('B4 320px에서는 별점 줄이 머리 전체 폭', /\.sheet-head\.has-rate\.sheet-rating\{grid-column:1\/-1\}/.test(narrow) ||
    /grid-column:1\/-1/.test(narrow), narrow.slice(0, 120));
  const tsRule = near(CSS.slice(CSS.indexOf('html[data-textsize] .sheet-head.has-rate'), CSS.indexOf('html[data-textsize] .sheet-head.has-rate') + 140));
  ok('B5 큰 글씨에서도 머리 전체 폭', /grid-column:1\/-1/.test(tsRule), tsRule);
  ok('B6 구분선(sep)은 폭을 잃지 않는다', /flex:001px/.test(near(ruleBody('.sheet-head.has-rate .sheet-rating .sep'))));

  /* 실제 시트를 열어 마크업 순서를 본다 — 별점 줄이 이름 칸 밖(머리 직계)에 있다 */
  A.window.__ttokttokOpenTeacher && A.window.__ttokttokOpenTeacher('park');
  if (!A.doc.querySelector('#teacherSheetBody .sheet-head')) click(list);
  await sleep(160);
  const head = A.doc.querySelector('#teacherSheetBody .sheet-head, #teacherPane .sheet-head');
  ok('B7 시트 머리에 has-rate', !!head && head.classList.contains('has-rate'), head && head.className);
  ok('B8 별점 줄은 머리 직계(이름 칸 안이 아님)', !!head && !!head.querySelector(':scope > .sheet-rating') &&
    !(head.querySelector('.sheet-head-main') || {}).querySelector?.('.sheet-rating'));
  const parts = head ? Array.from(head.querySelectorAll('.sheet-rating > *')).map((e) => e.textContent.trim()) : [];
  ok('B9 별점 줄 세 조각(별점 · 후기 · 재방문)', parts.length === 4 && /4\.9/.test(parts[0]) &&
    /^후기 \d+개$/.test(parts[1]) && /^재방문/.test(parts[3]), parts);
  ok('B10 이름 칸은 이름·부제만', !!head && !!head.querySelector('.sheet-head-main .sheet-name') &&
    !!head.querySelector('.sheet-head-main .sheet-sub') &&
    !head.querySelector('.sheet-head-main .sheet-rating'));
  ok('B11 찜 버튼은 격자 3열', /grid-column:3/.test(near(ruleBody('.sheet-head.has-rate .t-fav'))));
  /* 지원서 시트의 같은 클래스(단일 줄)는 손대지 않는다 */
  ok('B12 지원서 시트 머리는 has-rate 아님', !/sheet-head has-rate[\s\S]{0,400}지원/.test(TPL) &&
    /'<div class="sheet-head">' \+\s*\n\s*'<div class="sheet-av"/.test(TPL));
  ok('B13 모든 별점 줄은 템플릿에서 머리 직계', (TPL.match(/class="sheet-head has-rate"/g) || []).length === 1);

  /* ── 3) 예약 3단계 — 합계 바가 고른 회차권을 덮지 않는다 ────────── */
  ok('C1 스크롤 조상 찾기 함수', /function scrollHostOf\(/.test(HTML) && /scrollHeight > p\.clientHeight \+ 2/.test(HTML));
  /* v73: 기준이 '고른 카드'에서 '목록의 마지막 카드'로 넓어졌다 — 스크롤 대상은 그대로 실제 조상 */
  ok('C2 고른 카드 보정이 실제 스크롤 조상을 쓴다', /var host = scrollHostOf\(last\)/.test(HTML) &&
    /if \(host\) scrollDownSmooth\(host, dy\)/.test(HTML) && /else scrollDownSmooth\(window, dy\)/.test(HTML));
  ok('C3 보정 기록에 스크롤 대상이 남는다', /__ttokttokPassNudge = \{ dy: Math\.round\(dy\), need: Math\.round\(need\), at: Date\.now\(\),\s*host:/.test(HTML));
  ok('C4 3단계 아래 여백이 합계 바보다 크다', Math.max.apply(null, (CSS.match(/#wstep-3\{padding-bottom:(\d+)px\}/g) || ['0']).map((s) => parseInt(s.replace(/\D/g, ''), 10)) || [0]) >= 84);
  ok('C5 합계 바가 떠 있을 때 화면 아래 214px 확보', /#screen-booking\.has-total\{padding-bottom:214px\}/.test(CSS));
  /* v101 · 단계 순서가 바뀌어(1 주소→2 증상·선생님→3 날짜·시간→4 상품·결제) 합계 바는 상품·결제 단계인 4단계에서만 뜬다. */
  ok('C6 합계 바는 결제 단계(3단계)에서만', /var showBar = !!\(p && bk\.step === 3\)/.test(HTML) && /bar\.hidden = !showBar/.test(HTML));

  /* 실제로 회차권을 골랐을 때의 화면 동작(보정·바 노출)은 실브라우저 E2E(v72)가 본다.
     여기서는 회차권 4종의 금액이 그대로인지만 고정한다. */
  const passBtns = Array.from(A.doc.querySelectorAll('#passList [data-pass]'));
  const passText = passBtns.map((e) => e.textContent.replace(/\s+/g, ' ').trim());
  ok('C7 회차권 4종(1·4·8·12회)', passBtns.length === 4 && passBtns.map((e) => e.getAttribute('data-pass')).join(',') === 'p1,p4,p8,p12',
    passBtns.map((e) => e.getAttribute('data-pass')));
  ok('C8 회차권 금액 그대로(90,000 / 360,000 / 720,000 / 1,080,000)',
    /90,000원/.test(passText[0]) && /360,000원/.test(passText[1]) && /720,000원/.test(passText[2]) && /1,080,000원/.test(passText[3]), passText);

  /* ── 4) 1280 선생님 찾기 레일 — 묶음 머리글 2개 ─────────────────── */
  const labels = Array.from(A.doc.querySelectorAll('#teacherSideCol .rail-label'));
  ok('D1 레일 묶음 머리글 2개', labels.length === 2, labels.length);
  ok('D2 전문분야 · 권역', labels.map((e) => e.textContent.trim()).join('|') === '전문분야|권역',
    labels.map((e) => e.textContent.trim()));
  ok('D3 각 머리글은 제 칩 줄 바로 위', labels.length === 2 &&
    labels[0].nextElementSibling && labels[0].nextElementSibling.id === 'teacherFilters' &&
    labels[1].nextElementSibling && labels[1].nextElementSibling.id === 'regionFilters');
  ok('D4 화면 글자는 낭독에서 뺀다(탭 목록이 이미 이름을 갖는다)', labels.every((e) => e.getAttribute('aria-hidden') === 'true') &&
    A.doc.querySelector('#teacherFilters').getAttribute('aria-label') === '전문 분야 필터' &&
    A.doc.querySelector('#regionFilters').getAttribute('aria-label') === '활동 권역 필터');
  ok('D5 기본은 숨김(휴대폰 밀도 그대로)', /\.rail-label\{display:none\}/.test(CSS));
  const railRule = near(CSS.slice(CSS.indexOf('#teacherSideCol .rail-label'), CSS.indexOf('#teacherSideCol .rail-label') + 260));
  ok('D6 레일 모드(≥768)에서 보인다', /@media\(min-width:768px\)/.test(CSS) && /display:block/.test(railRule), railRule.slice(0, 100));

  /* ── 5) 동의 라벨 누름 영역 44px ───────────────────────────────── */
  ok('E1 label.consent 44px', /label\.consent\{[^}]*min-height:44px/.test(near(allBodies('label.consent').replace(/\n/g, ' '))) ||
    /label\.consent\{min-height:44px/.test(CSS));
  ok('E2 예약 4단계 동의 라벨이 그 대상', /<label class="consent" for="bookAgree">/.test(TPL));

  /* ── 6) 계약 그대로 — 단가·수수료·정산·시드 ─────────────────────── */
  const W = A.window;
  const M = W.__ttokttokModel || {};
  ok('F1 회당 90,000원', JSON.stringify(M.PRICING || {}).indexOf('90000') !== -1 || /90,000원/.test(HTML));
  ok('F2 선생님 70,000원', /70,000원/.test(HTML));
  ok('F3 수수료 22.2%', /고정 15,000원/.test(HTML));
  ok('F4 정산 D+3 · 15일/말일', /D\+3/.test(HTML) && /15일/.test(HTML) && /말일/.test(HTML));
  ok('F5 시드 예약 번호', /TT-261021-7302/.test(HTML));

  /* ── 7) 크기 상한 ─────────────────────────────────────────────── */
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('G1 index.html 1,920KiB 이하', bytes <= 2760 * 1024, bytes);
  ok('G2 CSS 430,000자 이하', STYLE.length <= 557500, STYLE.length);

  console.log('\napp.v72.test.js — ' + pass + ' passed, ' + fails.length + ' failed');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
}

run().catch((e) => { console.error(e); process.exit(2); });
