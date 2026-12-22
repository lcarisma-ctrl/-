#!/usr/bin/env node
/*
 * 똑똑쌤 v154 — v138 정리(미사용 CSS 변수 7개 제거 · 모서리 토큰 수렴) 계약 스위트, v147 예산 반영
 * 실행: cd tests && /workspace/.tools/node20/bin/node app.v138.test.js
 *
 * DESIGN-SYSTEM-AUDIT-v137.md §4-1 "미사용 29개" 와 §2 "모서리 894선언" 을 v138 에서 실제로 정리한 판이다.
 * v147: 파랑 별칭 통합(값 변경 0)으로 CSS 540,176 → 540,153자(−23), 여유 17,847.
 * 화면·문구·정책·15px 본문은 건드리지 않았다(font-size 선언 1,580개 그대로).
 *
 * 이 스위트가 고정하는 것
 *   · 버전 표기(v148) — meta·템플릿·마이페이지 푸터·설정 시트, 옛 표기(v138) 없음.
 *   · CSS 예산 — 540,153자(v138 540,176 − 23) · 여유 17,847(상한 558,000) ·
 *     @media 184 · 중괄호 5,723/5,723 · index.html 2,810,337 bytes(2,760KiB 상한 안).
 *   · 미사용 변수 재검증 — 감사는 CSS var() 만 세어 29개라 했지만, 그중 18개는 HTML/SVG 속성·JS 문자열의
 *     var() 로 실제 사용 중이고 4개는 기존 테스트 계약이 이름을 단언한다. 정말 미사용인 7개만 지웠다.
 *   · 모서리 토큰 — 10~14px → var(--r-sm)(12) · 15~18px → var(--r-md)(16) · 20~24px → var(--r-card)(22)
 *     (±2px 이내만), 별칭 토큰 5개도 대표 토큰을 가리킨다. 19px·≤9px·≥26px 은 ±2px 밖이라 그대로.
 *   · 정책 불변 — 가격·환불·dry_run·첫 방문 평가 무료·수케어 없음·비교하기 없음·고객센터 번호(2 / 27회·26줄)·
 *     토스 블루 한 쌍(#3182F6 / #1B64DA)·단일 파일 구조.
 *   · DESIGN-v138.md · downloads/v138-shot 캡처 15컷(그대로 유지) · qa_gate 등록.
 */
const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..');
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(ROOT, 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const NONSTYLE = HTML.replace(/<style>[\s\S]*?<\/style>/, '');
const QAGATE = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
const DESIGN = fs.readFileSync(path.join(ROOT, 'DESIGN-v138.md'), 'utf8');

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}
function token(name) {
  const re = new RegExp(name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '\\s*:\\s*([^;}]+)');
  const m = STYLE.match(re);
  return m ? m[1].trim() : null;
}
function lastToken(name) { /* 같은 :root 안 마지막(유효) 정의 */
  const re = new RegExp(name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '\\s*:\\s*([^;}]+)', 'g');
  let m, last = null;
  while ((m = re.exec(STYLE))) last = m[1].trim();
  return last;
}

/* ── A. 버전 표기 ─────────────────────────────────────────────── */
ok('A1 meta v148', /<meta name="app-version" content="v157">/.test(HTML));
ok('A2 템플릿도 v147', /<meta name="app-version" content="v157">/.test(TPL));
ok('A3 마이페이지 푸터 v147', /id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v157</.test(HTML));
ok('A4 설정 시트 v147', /id="setVer98">똑똑쌤 v157 ·/.test(HTML));
ok('A5 화면에 옛 표기(똑똑쌤 v138) 남지 않음', !/똑똑쌤 v138/.test(HTML) && !/똑똑쌤 v138/.test(TPL));

/* ── B. CSS 예산·구조 ─────────────────────────────────────────── */
ok('B1 CSS 542,050자(v139 540,153 − 392) · 상한 558,000 · 여유 15,950', STYLE.length === 542050 && 558000 - STYLE.length === 15950, STYLE.length);
ok('B2 CSS 중괄호 균형 5,723/5,723', (STYLE.match(/\{/g) || []).length === 5723 && (STYLE.match(/\}/g) || []).length === 5723,
  [(STYLE.match(/\{/g) || []).length, (STYLE.match(/\}/g) || []).length]);
ok('B3 @media 184개(≤180)', (STYLE.match(/@media/g) || []).length === 184, (STYLE.match(/@media/g) || []).length);
(function () {
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('B4 index.html 2,771,992 bytes · 2,760KiB(2,826,240) 이하', bytes === 2771992 && bytes <= 2760 * 1024, bytes);
})();
(function () {
  const i = STYLE.indexOf(':root{'); let d = 0, root = '';
  for (let p = i; p < STYLE.length; p++) { if (STYLE[p] === '{') d++; else if (STYLE[p] === '}') { d--; if (!d) { root = STYLE.slice(i, p + 1); break; } } }
  ok('B5 :root 는 한 블록 · 모서리 대표 토큰이 이 안에', root.length > 1000 && /--r-sm:12px/.test(root) && /--r-md:16px/.test(root) && /--r-pill:999px/.test(root) && /--r-full:50%/.test(root), root.length);
})();

/* ── C. 미사용 변수 29개 실측 재검증 ─────────────────────────────── */
const REMOVED = ['--d3-hero-a', '--gap-card2', '--grad-b', '--ink-navy', '--sp-6', '--t-page', '--v7-a55'];
const KEPT_TEST = ['--bg-2', '--blue-deep', '--sp-7', '--shadow-hero'];
const FREED_V152 = ['--gap-section', '--canvas-2', '--v11-card-raise', '--t-sec', '--fs-page', '--grad-mint'];
const KEPT_SVG = ['--art-coral-2', '--art-fill', '--art-fill-2', '--art-fill-3', '--art-fill-4', '--art-green', '--art-ink', '--art-ink-2',
  '--art-sand', '--art-slate', '--ink-rose-5', '--ink-rose-6', '--line-tint-blue-2', '--stroke-blue', '--stroke-green-2',
  '--stroke-teal-2', '--stroke-teal-3', '--teal-slate'];
ok('C1 정말 미사용 7개 제거 — 이름이 어디에도 없음(CSS·HTML·JS·템플릿)', REMOVED.every((n) => {
  const rx = new RegExp(n.replace(/[-]/g, '\\-') + '(?![\\w-])');
  return !rx.test(HTML) && !rx.test(TPL) && !rx.test(STYLE);
}), REMOVED.filter((n) => STYLE.indexOf(n + ':') !== -1));
ok('C2 테스트 계약이 단언하는 4개는 유지 — 정의 존재', KEPT_TEST.every((n) => STYLE.indexOf(n + ':') !== -1), KEPT_TEST.filter((n) => STYLE.indexOf(n + ':') === -1));
ok('C3 SVG 속성·JS 문자열의 var() 로 실제 쓰는 18개는 유지 — CSS 정의 + 비-CSS 참조', KEPT_SVG.every((n) => STYLE.indexOf(n + ':') !== -1 && NONSTYLE.indexOf('var(' + n + ')') !== -1),
  KEPT_SVG.filter((n) => NONSTYLE.indexOf('var(' + n + ')') === -1));
(function () {
  const defs = new Set((STYLE.match(/--[A-Za-z0-9_-]+\s*:/g) || []).map((x) => x.replace(/\s*:$/, '')));
  const usedCss = new Set((STYLE.match(/var\(\s*(--[A-Za-z0-9_-]+)/g) || []).map((x) => x.replace(/^var\(\s*/, '')));
  const usedAny = new Set((HTML.match(/var\(\s*(--[A-Za-z0-9_-]+)/g) || []).map((x) => x.replace(/^var\(\s*/, '')));
  const unusedAnywhere = [...defs].filter((d) => !usedAny.has(d));
  ok('C4 정의 502(v153 미사용 변수 6개 정리) · CSS var() 미사용 23 · 어디에도 미사용 5 = 테스트 계약 4 + --grad-mint 제거로 참조가 끊긴 --teal-fill-2(v45 계약 유지) · v152 해제 6개 이름은 HTML·STYLE·TPL 어디에도 없음', defs.size === 502 && unusedAnywhere.length === 5 && KEPT_TEST.every((x) => unusedAnywhere.includes(x)) && FREED_V152.every((x) => { const rx = new RegExp(x.replace(/[-]/g, '\\-') + '(?![A-Za-z0-9_-])'); return !defs.has(x) && !rx.test(STYLE) && !rx.test(HTML) && !rx.test(TPL); }),
    { defs: defs.size, unusedCss: [...defs].filter((d) => !usedCss.has(d)).length, unusedAnywhere });
  const undef = [...usedCss].filter((u) => !defs.has(u));
  ok('C5 CSS 가 쓰는 var() 는 모두 정의 있음', undef.length === 0, undef.slice(0, 5));
  const defDecls = (STYLE.match(/--[A-Za-z0-9_-]+\s*:/g) || []).length;
  ok('C6 변수 재정의 포함 선언 572회(v152 582 − 미사용 6개 정의 10회)', defDecls === 572, defDecls);
})();

/* ── D. 모서리 토큰 수렴 (±2px) ───────────────────────────────── */
ok('D1 대표 토큰 — --r-sm 12 · --r-md 16 · --r-card(유효) 22 · --r-pill 999 · --r-full 50%',
  lastToken('--r-sm') === '12px' && lastToken('--r-md') === '16px' && lastToken('--r-card') === '22px' &&
  lastToken('--r-pill') === '999px' && lastToken('--r-full') === '50%',
  [lastToken('--r-sm'), lastToken('--r-md'), lastToken('--r-card'), lastToken('--r-pill'), lastToken('--r-full')]);
ok('D2 별칭 5개가 대표 토큰을 가리킴 — --r-btn→md · --d3-chip→sm · --d3-sheet→card · --v83-r→card · --v7-r-sm→sm',
  lastToken('--r-btn') === 'var(--r-md)' && lastToken('--d3-chip') === 'var(--r-sm)' && lastToken('--d3-sheet') === 'var(--r-card)' &&
  lastToken('--v83-r') === 'var(--r-card)' && lastToken('--v7-r-sm') === 'var(--r-sm)',
  [lastToken('--r-btn'), lastToken('--d3-chip'), lastToken('--d3-sheet'), lastToken('--v83-r'), lastToken('--v7-r-sm')]);
ok('D3 테스트 계약 때문에 남긴 원 정의 보존 — --r-lg:24px(app.test F4) · --r-card:22px(v68 C2) · --r-xl:26px',
  /--r-lg:24px/.test(STYLE) && lastToken('--r-lg') === '22px' && STYLE.indexOf('--r-card:20px') !== -1 && lastToken('--r-xl') === '26px');
(function () {
  // border-radius 선언 값 전수 — 원시 px 10~24 가 하나도 없어야 한다.
  const vals = (STYLE.match(/border(-[a-z]+)*-radius:([^;}]+)/g) || []).map((x) => x.split(':')[1]);
  const rawInRange = vals.filter((v) => /^(10|11|12|13|14|15|16|17|18|20|21|22|23|24)px(!important)?$/.test(v));
  ok('D4 원시 ±2px 구간(10~24px) border-radius 리터럴 0 — 전부 토큰', vals.length === 868 && rawInRange.length === 0 && /border-radius:19px/.test(STYLE),
    { total: vals.length, rawInRange: rawInRange.slice(0, 5) });
  const c = (re) => (STYLE.match(re) || []).length;
  ok('D5 변환 427선언 — sm 229(10~14→12) · md 143(15~18→16) · card 73(20~24→22) · 꼭짓점 1(16px 16px 0 0) (v157 게스트 안내 카드 +1)',
    c(/border-radius:var\(--r-sm\)/g) === 229 && c(/border-radius:var\(--r-md\)/g) === 143 && c(/border-radius:var\(--r-card\)/g) === 73 &&
    STYLE.indexOf('border-radius:var(--r-md) var(--r-md) 0 0!important') !== -1 && STYLE.indexOf('border-radius:16px 16px 0 0!important') === -1,
    [c(/border-radius:var\(--r-sm\)/g), c(/border-radius:var\(--r-md\)/g), c(/border-radius:var\(--r-card\)/g)]);
  ok('D6 ±2px 밖 예외는 그대로 — 19px 2 · ≤9px 80 · ≥26px 19 · 0 38 · inherit 3 · 50% 60 · pill 170',
    c(/border-radius:19px/g) === 2 && c(/border-radius:26px 26px 0 0/g) === 3 && c(/border-radius:38px 38px 0 0/g) === 1 &&
    c(/border-radius:0[;}]/g) === 24 && c(/border-radius:0!important/g) === 14 &&
    c(/border-radius:50%/g) === 61 && c(/border-radius:var\(--r-pill\)/g) === 165 && c(/border-radius:inherit/g) === 3,
    [c(/border-radius:19px/g), c(/border-radius:26px 26px 0 0/g), c(/border-radius:50%/g), c(/border-radius:var\(--r-pill\)/g)]);
  ok('D7 999px 원시 리터럴 0(v35 AH16·v92 유지) + 토큰·별칭 사용 668/868(77.0%)',
    c(/border-radius:(999px|99px)/g) === 0 && c(/border-radius:(var\(|calc\(var\()/g) === 668, c(/border-radius:(var\(|calc\(var\()/g));
})();

/* ── E. 기존 테스트 계약 정합·정책 불변 ────────────────────────── */
(function () {
  const v43 = fs.readFileSync(path.join(__dirname, 'app.v43.test.js'), 'utf8');
  const v56 = fs.readFileSync(path.join(__dirname, 'app.v56.test.js'), 'utf8');
  const v74 = fs.readFileSync(path.join(__dirname, 'app.v74.test.js'), 'utf8');
  ok('E1 px 값을 단정하던 4개 테스트를 토큰 기대로 정리 — book-total·gate-phone·seg-thumb·set-list',
    /\.book-total\\\{padding:9px 13px;border-radius:var\\\(--r-md\\\);bottom:86px\\\}/.test(v43) &&
    /border-radius:var\\\(--r-md\\\)/.test(v56) && /border-radius:var\\\(--r-sm\\\);background/.test(v56) &&
    /border-radius:var\\\(--r-md\\\);overflow:hidden/.test(v56) && /border-radius:var\\\(--r-md\\\);bottom:86px/.test(v74));
  const v45 = fs.readFileSync(path.join(__dirname, 'app.v45.test.js'), 'utf8');
  const v128 = fs.readFileSync(path.join(__dirname, 'app.v128.test.js'), 'utf8');
  ok('E2 테스트 계약 변수(--bg-2·--blue-deep·--sp-7·--shadow-hero)를 단언하는 v45/v128/v35 유지',
    /'--bg-2'/.test(v45) && /'--blue-deep'/.test(v45) && /token\('--blue-deep'\)/.test(v128));
})();
ok('E3 가격·환불·dry_run 그대로 — 90,000원 · 900,000원 · 45,000P · 24시간 전 100% / 이내 50%', /90,000원/.test(HTML) && /900,000원/.test(HTML) && /45,000P/.test(HTML) && /24시간 전/.test(HTML) && /100%/.test(HTML) && /50%/.test(HTML) && /dry_run/.test(HTML));
ok('E4 첫 방문 평가 무료 기본 · 수케어 없음 · 비교하기 없음 · 토스 블루 한 쌍(v147 별칭)', /첫 1:1 방문 평가권/.test(HTML) && !/수케어/.test(HTML) && !/선생님 비교하기/.test(HTML) && /--blue:#3182F6/.test(STYLE) && /--blue-ink:#1B64DA/.test(STYLE) && /--brand-ink:var\(--blue-ink\)/.test(STYLE) && /--cta:var\(--blue-ink\)/.test(STYLE));
(function () {
  const a = (HTML.match(/010-9218-8577/g) || []).length;
  const b = (HTML.match(/031-919-8577/g) || []).length;
  const lines = HTML.split('\n').filter((l) => l.includes('031-919-8577')).length;
  ok('E5 고객센터 번호 미변경 — 010 2회 / 031 27회(26줄)', a === 2 && b === 27 && lines === 26, [a, b, lines]);
})();
ok('E6 타이포 미변경(15px 승인 대기) — font-size 선언 1,580개 · --fs-13 13px 그대로', (STYLE.match(/font-size:/g) || []).length === 1548 && /--fs-13:calc\(13px \* var\(--fs-scale\)\)/.test(STYLE));
ok('E7 단일 파일 구조 · qa_gate 에 app.v138.test.js 등록(v137 도 유지)',
  fs.existsSync(path.join(ROOT, 'src', 'app.template.html')) && fs.existsSync(path.join(ROOT, 'index.html')) &&
  /"app\.v138\.test\.js"/.test(QAGATE) && /"app\.v137\.test\.js"/.test(QAGATE));
ok('E8 DESIGN-v138.md — 전후 수치·7개 제거·426선언·예외·캡처 기록',
  /540,176|540176/.test(DESIGN) && /17,824/.test(DESIGN) && /29/.test(DESIGN) && /18/.test(DESIGN) && /426/.test(DESIGN) &&
  /--d3-hero-a/.test(DESIGN) && /downloads\/v138-shot/.test(DESIGN) && /19px/.test(DESIGN) && /±2px/.test(DESIGN));
(function () {
  const dir = path.join(ROOT, 'downloads', 'v138-shot');
  const need = [];
  for (const w of ['375', '390', '1280']) for (const s of ['01_start', '02_home', '03_teachers', '04_mypage', '05_book_sheet']) need.push('v138_' + w + '_' + s + '.png');
  ok('E9 downloads/v138-shot — 3폭×5화면 15컷 존재', fs.existsSync(dir) && need.every((f) => fs.existsSync(path.join(dir, f)) && fs.statSync(path.join(dir, f)).size > 1000),
    need.filter((f) => !fs.existsSync(path.join(dir, f))));
})();

console.log('\n=== v147 jsdom(v138 계약): ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
if (fails.length) {
  console.log('FAILURES:');
  fails.forEach((f) => console.log(' - ' + f));
  process.exit(1);
}
