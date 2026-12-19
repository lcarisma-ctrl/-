#!/usr/bin/env node
/*
 * 똑똑쌤 v69 — 마감 패스 (jsdom)
 * 실행: cd tests && node --max-old-space-size=2600 app.v69.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 위아래 바(머리·탭)는 뒤 내용이 비치지 않을 만큼 불투명하다(--bar-glass).
 *   · 둘러보기 첫 화면은 게이트와 같은 헤드라인을 반복하지 않는다(짧은 안내 + 내용).
 *   · 둘러보기 띠는 한 줄이고, 둘러보기에는 알림이 없다(알림·회차권은 가입으로).
 *   · 선생님 찾기: 보기 전환과 정렬이 한 줄 도구줄, 전문분야는 칩 줄.
 *   · 예약 진행 바는 트랙에 마스크를 걸어 '지금 단계'만 찬다.
 *   · 내 정보의 이용 가이드는 인사 카드의 마지막 줄(목록 8줄 유지).
 *   · 넓은 화면에서 홈 카드는 내용만큼만(늘어나 빈 여백을 만들지 않는다).
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const CSS = STYLE.replace(/\/\*[\s\S]*?\*\//g, '');
const FIXED_NOW = new Date('2026-12-02T13:00:00.000Z').getTime();

let pass = 0;
const fails = [];
const ok = (name, cond, extra) => {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom() {
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) errors.push(e.message); });
  vc.on('error', (...a) => errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/',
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
const decl = (body, prop) => {
  if (!body) return null;
  const m = new RegExp('(?:^|;)\\s*' + prop + '\\s*:\\s*([^;]+)').exec(body);
  return m ? m[1].trim() : null;
};

function alphaOf(color) {
  const m = /rgba?\(([^)]+)\)/.exec(String(color || ''));
  if (!m) return null;
  const parts = m[1].split(',').map((x) => x.trim());
  return parts.length >= 4 ? parseFloat(parts[3]) : 1;
}

async function run() {
  /* ── 1) 버전·부팅 ─────────────────────────────────────────── */
  const A = makeDom();
  await waitBooted(A.window);
  const w = A.window, doc = A.doc;
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  ok('A1 meta v69', ($('meta[name="app-version"]') || {}).content === 'v131', ($('meta[name="app-version"]') || {}).content);
  ok('A2 부팅 오류 0', errorsClean(A.errors), A.errors.slice(0, 2));

  /* ── 2) 유리 바 — 뒤 내용이 비치지 않는다 ──────────────────── */
  const barToken = (CSS.match(/--bar-glass:\s*rgba\([^)]*\)/g) || []);
  ok('B1 바 유리 토큰이 있다(v88 라이트 단일 1개)', barToken.length === 1, barToken);
  ok('B2 바는 0.98 이상 불투명', barToken.every((t) => alphaOf(t.split(':')[1]) >= 0.98), barToken);
  ok('B3 탭바·머리말이 바 유리 토큰을 쓴다(홈 id 포함)',
    /\.tabbar,\.app-header,body\.on-home #appHeader\{background:var\(--bar-glass\)\}/.test(CSS) &&
    !/\[data-theme="dark"\]/.test(CSS));
  ok('B4 흐림은 그대로(blur 20px)', /backdrop-filter:saturate\(180%\) blur\(20px\)/.test(CSS));

  /* ── 3) 둘러보기 — 게이트 헤드라인 반복 없음 · 띠 한 줄 ────── */
  const gateTitle = $('#gateTitle').textContent.replace(/\s+/g, ' ').trim();
  const guestHeroH1 = $('#guestHome .g68-hero h1').textContent.replace(/\s+/g, ' ').trim();
  ok('C1 둘러보기 헤드라인이 게이트와 다르다', gateTitle !== guestHeroH1, [gateTitle, guestHeroH1]);
  ok('C2 둘러보기에는 무엇을 하는 화면인지 한 줄', /가입 없이 둘러보기/.test($('#guestHome .g68-eyebrow').textContent));
  ok('C3 둘러보기 안내문은 한 줄(320px에서 끊기지 않게)', $('#guestBar .gb-text').textContent.trim() === '미가입 둘러보기');
  ok('C4 예약·일지 잠금 문구는 살아 있다(가입 후 이용)', /가입 후 이용할 수 있어요/.test(HTML));

  click($('[data-login="demo"]'));
  await sleep(60);
  ok('C5 둘러보기 역할', w.__ttokttokRole.role === 'guest');
  ok('C6 둘러보기에는 알림 숫자가 없다', /body\.mode-guest #notifDot\{display:none!important\}/.test(CSS) &&
    /var guest = role === 'guest' \|\| document\.body\.classList\.contains\('mode-guest'\)/.test(HTML));
  ok('C7 둘러보기 알림·회차권은 가입으로 보낸다', /role === 'guest'\) \{ toast\('알림은 가입 후/.test(HTML) &&
    /role === 'guest'\) \{ toast\('회차권·예약 내역은 가입 후/.test(HTML));
  /* 알림 버튼 → 가입 시트 */
  click($('#btnNotif'));
  await sleep(80);
  ok('C8 둘러보기에서 알림을 누르면 가입 시트', $('#gateSheet').classList.contains('is-open'));
  click($('[data-consent-close]') && $('#suBack')) || null;
  await sleep(40);

  /* ── 4) 선생님 찾기 — 도구줄·칩 ───────────────────────────── */
  ok('D1 보기 전환·정렬이 한 줄 도구줄 안', !!$('.tt-toolrow #teacherViewTabs') && !!$('.tt-toolrow #teacherSort'));
  ok('D2 도구줄은 좌우로 나눠 앉는다',
    /\.tt-toolrow\{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between/.test(CSS));
  ok('D3 보기 전환 두 칸은 같은 폭', /\.tt-toolrow #teacherViewTabs button\{flex:1 1 0!important/.test(CSS));
  ok('D4 정렬은 테두리 없이 글자만(선택 표시는 색)', /\.tt-toolrow #teacherSort \.seg-thumb\{display:none\}/.test(CSS));
  /* v70 · 끝 페이드는 늘 걸린 정적 마스크가 아니라 '넘치는 동안만'(can-r) className으로 건다 */
  ok('D5 전문분야는 칩 줄(가로 스크롤·넘칠 때만 끝 페이드)',
    /#teacherFilters\{margin-top:14px!important;background:transparent!important/.test(CSS) &&
    /overflow-x:auto/.test(ruleBody('#teacherFilters', CSS) || '') &&
    /#teacherFilters\.can-r,#regionFilters\.can-r\{/.test(CSS) &&
    !/mask-image:var\(--mask-r\)/.test(ruleBody('#teacherFilters', CSS) || ''));
  ok('D6 보기 전환 라벨은 짧게(내 주변)', /data-view="near"[^>]*>내 주변</.test($('#teacherViewTabs').innerHTML));
  ok('D7 선택 알약은 크기가 바뀌면 다시 잰다(ResizeObserver)', /ResizeObserver/.test(HTML) && /function segWatch/.test(HTML));

  /* ── 5) 예약 진행 바 — 트랙에 마스크 ─────────────────────── */
  const barBody = ruleBody('.bk-prog-bar', CSS) || '';
  ok('E1 진행 바는 네 칸 마스크를 트랙에 건다', /mask-image:var\(--mask-4\)/.test(barBody), barBody.slice(0, 80));
  ok('E2 빈 칸도 보이게 바탕을 준다(지금 단계만 파랑)', /background:var\(--line-ctl\)/.test(barBody));
  ok('E3 채움 막대에는 마스크를 다시 걸지 않는다(4칸이 다 차 보이던 원인)',
    /none!important/.test(ruleBody('.bk-prog-bar span', CSS) || ''));

  /* ── 6) 내 정보 — 이용 가이드는 인사 카드의 마지막 줄 ────────── */
  const B = makeDom();
  await waitBooted(B.window);
  const d2 = B.doc;
  const $2 = (s) => d2.querySelector(s);
  const $$2 = (s) => Array.from(d2.querySelectorAll(s));
  click($2('[data-login="customer"]'));
  await sleep(90);
  ok('F1 v100 · 이용 가이드는 맨 아래 작은 링크 줄로', !!$2('#screen-mypage .mp100-links #mpGuideLink') && !$2('#screen-mypage .mp-top #mpGuideLink'));
  ok('F2 v100 · 목록은 네 줄(결제·쿠폰·평가·동의·방문 일지)', $$2('#screen-mypage .mp-list > .mp-row').length === 4,
    $$2('#screen-mypage .mp-list > .mp-row').length);
  ok('F3 v131 · 하단 링크 줄의 중복 고객센터는 공지사항으로 바뀐다', !!$2('#screen-mypage .mp100-links #mp97Notice') && !$2('#screen-mypage .mp100-links #mp97Cs'));
  ok('F4 조작 오류 0', errorsClean(B.errors), B.errors.slice(0, 2));

  /* ── 7) 넓은 화면 — 카드는 내용만큼 ───────────────────────── */
  ok('G1 넓은 화면 홈 카드는 위에서 붙는다', /\.home-body\{align-items:flex-start\}/.test(CSS));
  ok('G2 1280부터 홈 인사가 맨 위', /\.home-body > \.home-hero\{order:-1\}/.test(CSS));
  ok('G3 1280에서 히어로 버튼은 폭을 다 쓰지 않는다', /\.home-hero \.hh-cta,\.home-hero \.hh-guide\{max-width:360px\}/.test(CSS));

  console.log((fails.length ? '✗ ' : '') + 'RESULT: ' + pass + ' passed, ' + fails.length + ' failed');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
}

function errorsClean(errors) {
  return errors.filter((e) => !/Not implemented|Could not parse CSS/.test(e)).length === 0;
}

run().catch((e) => { console.error(e); process.exit(1); });
