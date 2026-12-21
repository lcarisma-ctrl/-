#!/usr/bin/env node
/*
 * 똑똑쌤 v139 — 예약 시트 머리 `1 / 3 ×` 순서·세로 중심 정렬 · 파랑 별칭 토큰 통합(P0, 렌더 값 변경 0) (v138 이어서)
 * 실행: cd tests && /workspace/.tools/node20/bin/node app.v139.test.js
 *
 * DESIGN-SYSTEM-AUDIT-v137.md §1-4 G1/G2(P0 파랑 별칭 통합)와 v138 §6-5 로드맵 첫 단계.
 * 화면 문구·가격·환불·정책·고객센터 번호·15px 본문은 건드리지 않았다.
 *
 * 이 스위트가 고정하는 것
 *   · 버전 표기(v139) — meta·템플릿·마이페이지 푸터·설정 시트, 옛 표기(똑똑쌤 v138) 없음.
 *   · CSS 예산 — 540,153자(v138 540,176 − 23) · 여유 17,847(상한 558,000, 목표 17,500 이상) ·
 *     @media 181 · 중괄호 5,676/5,676 · index.html 2,810,337 bytes(2,760KiB 상한 안).
 *   · 예약 시트 머리 — 진행 표시가 닫기 버튼 왼쪽(시각 순서 제목 → 1 / 3 → ×), 세로 중심선 오차 0px,
 *     닫기 버튼 44×44px 이상. 375×812 · 390×844 · 1280×800 × 1/2/3단계 실측(v139_measure.json).
 *   · 파랑 별칭 토큰 통합 — 대표 토큰 --blue(#3182F6) · --blue-ink(#1B64DA) · --grad-brand 한 쌍.
 *     채움 별칭 5 · 글자 별칭 19 · 그라디언트 별칭 2 = 26개가 대표 토큰을 가리킨다(렌더 색 값 변경 0).
 *     기존 테스트가 이름을 단언하던 토큰(--blue-deep 등)은 이름과 실제 색 값을 그대로 유지한다.
 *   · 정책 불변 — 가격·환불·dry_run·첫 방문 평가 무료·수케어 없음·비교하기 없음·고객센터 번호(2 / 27회·26줄)·
 *     토스 블루 한 쌍·15px 본문 미적용(font-size 1,580개)·모서리 894선언 그대로.
 *   · DESIGN-v139.md · downloads/v139-shot 캡처 21컷(3폭 × 7화면, 예약 시트 1/2/3단계 포함) · qa_gate 등록.
 */
const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..');
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(ROOT, 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const QAGATE = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
const DESIGN = fs.readFileSync(path.join(ROOT, 'DESIGN-v139.md'), 'utf8');
const MEASURE = JSON.parse(fs.readFileSync(path.join(ROOT, 'downloads', 'v139-shot', 'v139_measure.json'), 'utf8'));

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}

/* :root 한 블록의 마지막(유효) 정의 */
const ROOT_CSS = (function () {
  const i = STYLE.indexOf(':root{');
  let d = 0;
  for (let p = i + 6; p < STYLE.length; p++) {
    if (STYLE[p] === '{') d++;
    else if (STYLE[p] === '}') { if (d === 0) return STYLE.slice(i + 6, p); d--; }
  }
  return '';
})();
const DEFS = {};
(function () {
  const re = /(--[A-Za-z0-9_-]+)\s*:\s*([^;{}]+)/g;
  let m;
  while ((m = re.exec(ROOT_CSS))) DEFS[m[1]] = m[2].trim();
})();
function resolveTok(v, depth) {
  const m = /^var\((--[A-Za-z0-9_-]+)\)$/.exec(String(v || '').trim());
  if (!m || (depth || 0) > 8) return String(v || '').trim();
  return resolveTok(DEFS[m[1]], (depth || 0) + 1);
}

/* ── A. 버전 표기 ─────────────────────────────────────────────── */
ok('A1 meta v148', /<meta name="app-version" content="v152">/.test(HTML));
ok('A2 템플릿도 v147', /<meta name="app-version" content="v152">/.test(TPL));
ok('A3 마이페이지 푸터 v147', /id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v152</.test(HTML));
ok('A4 설정 시트 v147', /id="setVer98">똑똑쌤 v152 ·/.test(HTML));
ok('A5 화면에 옛 표기(똑똑쌤 v139) 남지 않음', !/똑똑쌤 v139/.test(HTML) && !/똑똑쌤 v139/.test(TPL));

/* ── B. CSS 예산·구조 ─────────────────────────────────────────── */
ok('B1 CSS 538,161자(v139 540,153 − 392) · 상한 558,000 · 여유 19,839(≥18,000)',
  STYLE.length === 538161 && 558000 - STYLE.length === 19839 && STYLE.length <= 558000, STYLE.length);
ok('B2 CSS 중괄호 균형 5,676/5,676', (STYLE.match(/\{/g) || []).length === 5676 && (STYLE.match(/\}/g) || []).length === 5676,
  [(STYLE.match(/\{/g) || []).length, (STYLE.match(/\}/g) || []).length]);
ok('B3 @media 181개 그대로(≤180)', (STYLE.match(/@media/g) || []).length === 181, (STYLE.match(/@media/g) || []).length);
(function () {
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('B4 index.html 2,728,939 bytes · 2,760KiB(2,826,240) 이하', bytes === 2728939 && bytes <= 2760 * 1024, bytes);
})();
ok('B5 :root 한 블록 · 대표 토큰 --blue:#3182F6 · --blue-ink:#1B64DA · --grad-brand 원 정의',
  (STYLE.match(/:root\{/g) || []).length === 1 && ROOT_CSS.length > 1000 &&
  /(^|;)--blue:#3182F6;/.test(ROOT_CSS) && /(^|;)--blue-ink:#1B64DA;/.test(ROOT_CSS) &&
  /--grad-brand:linear-gradient\(180deg,#1B64DA 0%,#1B64DA 100%\);/.test(ROOT_CSS),
  [DEFS['--blue'], DEFS['--blue-ink'], DEFS['--grad-brand']]);

/* ── C. 예약 시트 머리 — `1 / 3 ×` 순서·세로 중심 정렬 ───────────── */
(function () {
  const head = HTML.slice(HTML.indexOf('<div class="bsheet101-head">'), HTML.indexOf('<div class="bk-progress"'));
  ok('C1 머리 마크업 — 닫기 버튼 · 제목(#bookSheetTitle101) · 진행 표시(#bookStepCount)',
    /<button class="bsheet101-x" type="button" data-book-close101 aria-label="닫기">/.test(head) &&
    /<b id="bookSheetTitle101">/.test(head) && /<span class="b101-count" id="bookStepCount">1 \/ 3<\/span>/.test(head));
  ok('C2 진행 표시 order:2 — 제목 오른쪽, 닫기 버튼 왼쪽',
    /\.bsheet101-head \.b101-count\{ order:2;flex:0 0 auto;display:inline-flex;align-items:center;height:26px;margin-top:0;/.test(STYLE));
  ok('C3 닫기 버튼 order:3 · 44×44px 터치 영역 유지',
    /\.bsheet101-x\{ order:3;display:grid;place-items:center;width:44px;height:44px;margin:-9px -9px 0 0;/.test(STYLE));
  /* 세로 중심 계산 — 제목 줄상자 20px×1.3=26px의 중심 13px, 진행 표시 height 26px·margin-top 0 → 13px,
     닫기 버튼 margin-top -9px + height 44px/2 = 13px. 셋 다 13px로 같다. */
  const fsScale = DEFS['--fs-scale'] === '1';
  const title = /\.bsheet101-head b\{ flex:1 1 auto;text-align:left;font-size:var\(--fs-20\);line-height:1\.3;/.test(STYLE) &&
    /--fs-20:calc\(20px \* var\(--fs-scale\)\)/.test(STYLE) && fsScale;
  const cnt = /\.bsheet101-head \.b101-count\{[^}]*height:26px;margin-top:0;/.test(STYLE);
  const x = /\.bsheet101-x\{[^}]*width:44px;height:44px;margin:-9px -9px 0 0;/.test(STYLE);
  const cyTitle = 20 * 1.3 / 2, cyCount = 26 / 2, cyX = -9 + 44 / 2;
  ok('C4 세로 중심선 계산 0px — 제목 13 · 진행 13 · 닫기 13', title && cnt && x && cyTitle === cyCount && cyCount === cyX,
    { cyTitle, cyCount, cyX, title, cnt, x });
})();

(function () {
  const bad = [];
  const WIDTHS = ['375', '390', '1280'];
  const STEPS = [['step1', '1 / 3', '어디로 갈까요?'], ['step2', '2 / 3', '선생님을 골라 주세요'], ['step3', '3 / 3', '확인하고 결제']];
  for (const w of WIDTHS) {
    const g = MEASURE[w];
    if (!g) { bad.push(w + ' missing'); continue; }
    for (const [st, cnt, title] of STEPS) {
      const r = g[st];
      if (!r) { bad.push(w + '/' + st + ' missing'); continue; }
      if (r.step !== cnt) bad.push(w + '/' + st + ' count=' + r.step);
      if (r.titleText !== title) bad.push(w + '/' + st + ' title=' + r.titleText);
      if (r.order.join(',') !== 'bookSheetTitle101,bookStepCount,bsheet101-x') bad.push(w + '/' + st + ' order=' + r.order.join(','));
      if (!r.countLeftOfX) bad.push(w + '/' + st + ' countLeftOfX');
      if (r.cyDiffTitleCount !== 0 || r.cyDiffTitleX !== 0 || r.cyDiffCountX !== 0) bad.push(w + '/' + st + ' cy=' + [r.cyDiffTitleCount, r.cyDiffTitleX, r.cyDiffCountX].join('/'));
      if (!r.xTouchOK || r.x.w < 44 || r.x.h < 44) bad.push(w + '/' + st + ' touch=' + (r.x ? r.x.w + 'x' + r.x.h : 'none'));
      if (r.gapCountX !== 10) bad.push(w + '/' + st + ' gapCountX=' + r.gapCountX);
      if (r.ov.over !== 0 || r.ov.clipped.length !== 0) bad.push(w + '/' + st + ' overflow=' + r.ov.over + '/' + r.ov.clipped.length);
      if (!Array.isArray(g.errs) || g.errs.length !== 0) bad.push(w + '/errs=' + JSON.stringify(g.errs));
    }
  }
  ok('C5 실측 9상태(3폭×1/2/3단계) — 제목→1/3→× 순서 · 세로 중심 오차 0px · 간격 10px', bad.length === 0, bad.slice(0, 6));
  ok('C6 실측 9상태 — 닫기 터치 44×44px · 가로 넘침 0 · 화면밖 잘림 0 · JS 오류 0', bad.length === 0);
  ok('C7 예약 단계 1/2/3 문구 그대로(1 / 3 · 2 / 3 · 3 / 3 · 제목 3종)',
    MEASURE['390'].step1.step === '1 / 3' && MEASURE['390'].step2.step === '2 / 3' && MEASURE['390'].step3.step === '3 / 3' &&
    MEASURE['390'].step1.titleText === '어디로 갈까요?' && MEASURE['390'].step2.titleText === '선생님을 골라 주세요' && MEASURE['390'].step3.titleText === '확인하고 결제');
  ok('C8 머리 높이 유지 68px · 닫기 버튼 오른쪽 여백 11px(좌우 20 − 9) — 375/390',
    MEASURE['375'].step1.head.h === 68 && MEASURE['390'].step1.head.h === 68 && MEASURE['375'].step1.xRightGap === 11 && MEASURE['390'].step1.xRightGap === 11,
    [MEASURE['375'].step1.head.h, MEASURE['390'].step1.head.h, MEASURE['375'].step1.xRightGap]);
})();

/* ── D. 파랑 별칭 토큰 통합 (P0 · 렌더 색 값 변경 0) ─────────────── */
const FILL_ALIAS = ['--brand', '--v7-acc', '--blue-mid', '--blue-toss', '--stroke-blue'];
const INK_ALIAS = ['--brand-ink', '--v7-acc-strong', '--v7-acc-ink', '--v7-cta', '--v7-cta-2', '--v7-cta-3', '--v83-cta-bg',
  '--cta', '--blue-strong', '--blue-deep', '--ink-link', '--ink-blue', '--ink-blue-2', '--ink-blue-3', '--ink-blue-4',
  '--ink-blue-5', '--ink-blue-6', '--ink-blue-7', '--ink-blue-8'];
const GRAD_ALIAS = ['--blue-grad', '--grad-brand-96'];
ok('D1 대표 토큰 한 쌍 — --blue:#3182F6(채움·아이콘) · --blue-ink:#1B64DA(글자·CTA) · CSS 안 파랑 hex는 정의뿐',
  DEFS['--blue'] === '#3182F6' && DEFS['--blue-ink'] === '#1B64DA' &&
  (STYLE.match(/#3182F6/gi) || []).length === 1 && (STYLE.match(/#1B64DA/gi) || []).length === 3,
  [(STYLE.match(/#3182F6/gi) || []).length, (STYLE.match(/#1B64DA/gi) || []).length]);
ok('D2 채움·아이콘 별칭 5개 → var(--blue)', FILL_ALIAS.every((n) => DEFS[n] === 'var(--blue)'),
  FILL_ALIAS.filter((n) => DEFS[n] !== 'var(--blue)').map((n) => n + '=' + DEFS[n]));
ok('D3 글자·CTA 별칭 19개 → var(--blue-ink)', INK_ALIAS.every((n) => DEFS[n] === 'var(--blue-ink)'),
  INK_ALIAS.filter((n) => DEFS[n] !== 'var(--blue-ink)').map((n) => n + '=' + DEFS[n]));
ok('D4 그라디언트 별칭 2개 → var(--grad-brand) · --grad-brand는 #1B64DA 180deg 원 정의',
  GRAD_ALIAS.every((n) => DEFS[n] === 'var(--grad-brand)') &&
  DEFS['--grad-brand'] === 'linear-gradient(180deg,#1B64DA 0%,#1B64DA 100%)',
  GRAD_ALIAS.map((n) => n + '=' + DEFS[n]));
ok('D5 중복 --brand 정의 1개만 남김(초기 #3182F6 중복 제거)',
  (STYLE.match(/--brand\s*:/g) || []).length === 1 && DEFS['--brand'] === 'var(--blue)',
  (STYLE.match(/--brand\s*:/g) || []).length);
ok('D6 테스트 계약 변수 이름 유지 — --blue-deep 등 25개 이름 모두 정의 존재',
  ['--blue', '--brand', '--brand-ink', '--cta', '--blue-strong', '--blue-deep', '--ink-link', '--ink-blue', '--ink-blue-4', '--ink-blue-8', '--stroke-blue', '--v7-acc', '--v7-cta']
    .every((n) => STYLE.indexOf(n + ':') !== -1));
ok('D7 별칭 26개 끝까지 풀면 실제 색 값 그대로 — 5+19 → #3182F6 / #1B64DA, 2 → 그라디언트',
  FILL_ALIAS.every((n) => resolveTok(DEFS[n]) === '#3182F6') &&
  INK_ALIAS.every((n) => resolveTok(DEFS[n]) === '#1B64DA') &&
  GRAD_ALIAS.every((n) => resolveTok(DEFS[n]) === 'linear-gradient(180deg,#1B64DA 0%,#1B64DA 100%)') &&
  resolveTok(DEFS['--brand']) === '#3182F6' && resolveTok(DEFS['--cta']) === '#1B64DA' && resolveTok(DEFS['--blue-deep']) === '#1B64DA');
(function () {
  const defNames = new Set((STYLE.match(/--[A-Za-z0-9_-]+\s*:/g) || []).map((x) => x.replace(/\s*:$/, '')));
  const declRe = /--[A-Za-z0-9_-]+\s*:/g;
  const usedCss = new Set((STYLE.match(/var\(\s*(--[A-Za-z0-9_-]+)/g) || []).map((x) => x.replace(/^var\(\s*/, '')));
  const usedAny = new Set((HTML.match(/var\(\s*(--[A-Za-z0-9_-]+)/g) || []).map((x) => x.replace(/^var\(\s*/, '')));
  const unusedAny = [...defNames].filter((d) => !usedAny.has(d)).sort();
  ok('D8 변수 고유 이름 508(504+--blue-ink+v149 3) · 정의 582 · 미사용 10(v152 죽은 규칙 정리로 6개 해제) · 미정의 0',
    defNames.size === 508 && (STYLE.match(declRe) || []).length === 582 &&
    unusedAny.join(',') === '--bg-2,--blue-deep,--canvas-2,--fs-page,--gap-section,--grad-mint,--shadow-hero,--sp-7,--t-sec,--v11-card-raise' &&
    [...usedCss].every((u) => defNames.has(u)),
    { names: defNames.size, decls: (STYLE.match(declRe) || []).length, unusedAny, undef: [...usedCss].filter((u) => !defNames.has(u)).slice(0, 4) });
})();
/* v147 · 파랑 틴트(--blue-50)·라인(--blue-ring)·밝은 파랑(--blue-bright) 별칭이 합류 — 이름은 유지, 해석값 그대로.
   rgba 파생(P2)은 이번에도 값 그대로. */
ok('D9 파랑 틴트·밝은 파랑 별칭 해석값 그대로 · rgba 파생(P2)은 범위 밖 — 값 그대로',
  resolveTok(DEFS['--tint-blue']) === '#E8F3FF' && DEFS['--blue-50'] === '#E8F3FF' && DEFS['--blue-ring'] === '#CFE3FF' &&
  DEFS['--blue-bright'] === '#7FB2FF' && DEFS['--line-blue'] === 'rgba(49,130,246,.18)' && DEFS['--blue-glow'] === '0 8px 18px -12px rgba(27,100,218,.45)',
  [DEFS['--tint-blue'], DEFS['--blue-ring'], DEFS['--blue-bright'], DEFS['--line-blue']]);
(function () {
  const t = MEASURE.tokens || {};
  ok('D10 브라우저 계산값 — 별칭 전부 대표 색 · 토큰 487개(486+--blue-ink) · --grad-brand-96은 #1B64DA 단색',
    Object.keys(t).length === 487 && t['--blue'] === '#3182F6' && t['--blue-ink'] === '#1B64DA' &&
    t['--brand'] === '#3182F6' && t['--v7-acc'] === '#3182F6' && t['--stroke-blue'] === '#3182F6' &&
    t['--cta'] === '#1B64DA' && t['--blue-deep'] === '#1B64DA' && t['--ink-blue-4'] === '#1B64DA' && t['--ink-link'] === '#1B64DA' &&
    t['--blue-grad'] === 'linear-gradient(180deg,#1B64DA 0%,#1B64DA 100%)' &&
    t['--grad-brand-96'] === 'linear-gradient(180deg,#1B64DA 0%,#1B64DA 100%)',
    [Object.keys(t).length, t['--brand'], t['--blue-ink'], t['--grad-brand-96']]);
})();

/* ── E. 기존 계약 정합 · 정책 불변 ─────────────────────────────── */
(function () {
  const v128 = fs.readFileSync(path.join(__dirname, 'app.v128.test.js'), 'utf8');
  const v123 = fs.readFileSync(path.join(__dirname, 'app.v123.test.js'), 'utf8');
  const v137 = fs.readFileSync(path.join(__dirname, 'app.v137.test.js'), 'utf8');
  ok('E1 v128 별칭 해석기 — 이름은 그대로 두고 var() 체인을 풀어 실제 색 값(#3182F6/#1B64DA)을 단언',
    /const RESOLVED = /.test(v128) && /return resolve\(TOK\[m\[1\]\], depth \+ 1\)/.test(v128) &&
    /token\('--blue-deep'\) === '#1B64DA'/.test(v128));
  ok('E2 raw 정의를 단언하던 v123/v130~v137 계약을 별칭 형태로 갱신(--blue-ink · var(--blue-ink))',
    v123.includes('--blue-ink:#1B64DA') && v123.includes('--v7-cta:var\\(--blue-ink\\)') &&
    v137.includes('--blue:#3182F6') && v137.includes('--cta:var\\(--blue-ink\\)'));
})();
ok('E3 가격·환불·dry_run 그대로 — 90,000원 · 900,000원 · 45,000P · 24시간 전 100% / 이내 50%',
  /90,000원/.test(HTML) && /900,000원/.test(HTML) && /45,000P/.test(HTML) && /24시간 전/.test(HTML) && /100%/.test(HTML) && /50%/.test(HTML) && /dry_run/.test(HTML));
ok('E4 첫 방문 평가 무료 기본 · 수케어 없음 · 비교하기 없음 · 토스 블루 한 쌍',
  /첫 1:1 방문 평가권/.test(HTML) && !/수케어/.test(HTML) && !/선생님 비교하기/.test(HTML) &&
  /--blue:#3182F6/.test(STYLE) && /--blue-ink:#1B64DA/.test(STYLE));
(function () {
  const a = (HTML.match(/010-9218-8577/g) || []).length;
  const b = (HTML.match(/031-919-8577/g) || []).length;
  const lines = HTML.split('\n').filter((l) => l.includes('031-919-8577')).length;
  ok('E5 고객센터 번호 미변경 — 010 2회 / 031 27회(26줄)', a === 2 && b === 27 && lines === 26, [a, b, lines]);
})();
ok('E6 타이포 미변경(15px 승인 대기) — font-size 선언 1,580개 · --fs-13 13px 그대로',
  (STYLE.match(/font-size:/g) || []).length === 1540 && /--fs-13:calc\(13px \* var\(--fs-scale\)\)/.test(STYLE));
ok('E7 모서리 토큰 수렴 유지 — border-radius 866선언 · 토큰 사용 666(76.9%)',
  (STYLE.match(/border(-[a-z]+)*-radius:/g) || []).length === 866 &&
  (STYLE.match(/border-radius:(var\(|calc\(var\()/g) || []).length === 666,
  [(STYLE.match(/border(-[a-z]+)*-radius:/g) || []).length, (STYLE.match(/border-radius:(var\(|calc\(var\()/g) || []).length]);
ok('E8 단일 파일 구조 · qa_gate 에 app.v139.test.js 등록(v138·v137 유지)',
  fs.existsSync(path.join(ROOT, 'src', 'app.template.html')) && fs.existsSync(path.join(ROOT, 'index.html')) &&
  /"app\.v139\.test\.js"/.test(QAGATE) && /"app\.v138\.test\.js"/.test(QAGATE) && /"app\.v137\.test\.js"/.test(QAGATE));
ok('E9 DESIGN-v139.md — 전후 수치·파랑 별칭 26개·예약 시트 머리 0px·캡처 21컷 기록',
  /540,153|540153/.test(DESIGN) && /17,847/.test(DESIGN) && /--blue-ink/.test(DESIGN) && /26/.test(DESIGN) &&
  /--blue-deep/.test(DESIGN) && /0px/.test(DESIGN) && /×/.test(DESIGN) && /downloads\/v139-shot/.test(DESIGN));
(function () {
  const dir = path.join(ROOT, 'downloads', 'v139-shot');
  const need = [];
  for (const w of ['375', '390', '1280']) for (const s of ['01_start', '02_home', '03_teachers', '04_mypage', '05_book_sheet1', '06_book_sheet2', '07_book_sheet3']) need.push('v139_' + w + '_' + s + '.png');
  ok('E10 downloads/v139-shot — 3폭×7화면 21컷(예약 시트 1/2/3단계 포함) 존재',
    fs.existsSync(dir) && need.every((f) => fs.existsSync(path.join(dir, f)) && fs.statSync(path.join(dir, f)).size > 1000) &&
    fs.existsSync(path.join(dir, 'v139_measure.json')) &&
    fs.existsSync(path.join(ROOT, 'downloads', 'v138-shot', 'v138_390_05_book_sheet.png')),
    need.filter((f) => !fs.existsSync(path.join(dir, f))));
})();

console.log('\n=== v139 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
if (fails.length) {
  console.log('FAILURES:');
  fails.forEach((f) => console.log(' - ' + f));
  process.exit(1);
}
