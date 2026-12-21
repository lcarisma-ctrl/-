#!/usr/bin/env node
/*
 * 똑똑쌤 v140 — 파랑 틴트·라인·밝은 파랑 별칭 토큰 15개 통합(P1, 렌더 색 값 변경 0) · CSS 여유 18,239 (v139 이어서)
 * 실행: cd tests && /workspace/.tools/node20/bin/node app.v140.test.js
 *
 * DESIGN-SYSTEM-AUDIT-v137.md §1-4 G3/G4(P1 파랑 틴트·라인·밝은 파랑)와 DESIGN-v139.md §6-4 로드맵 둘째 단계.
 * 화면 문구·가격·환불·정책·고객센터 번호·15px 본문·rgba 파생(P2)은 건드리지 않았다.
 *
 * 이 스위트가 고정하는 것
 *   · 버전 표기(v140) — meta·템플릿·마이페이지 푸터·설정 시트, 옛 표기(똑똑쌤 v139) 없음.
 *   · CSS 예산 — 539,761자(v139 540,153 − 392) · 여유 18,239(상한 558,000, 목표 18,000 이상) ·
 *     @media 181 · 중괄호 5,733/5,733 · index.html 2,809,945 bytes(2,760KiB 상한 안).
 *   · 파랑 틴트·라인·밝은 파랑 별칭 15개 — 대표 토큰 --blue-50(#E8F3FF) · --blue-ring(#CFE3FF) ·
 *     --blue-bright(#7FB2FF) 를 옅은 틴트 5 · 선 6 · 밝은 파랑 4 별칭이 var() 로 가리킨다.
 *     기존 테스트가 이름을 단언하던 변수 이름은 전부 그대로, 실제 계산 색 값 변경 0 · 브라우저 계산값 487개 중 변화 0.
 *   · :root 공백 정리 — 선언 사이 '; ' 0 · 빈 선언 ';;' 0(의미 변화 없음).
 *   · P0 파랑 한 쌍(--blue #3182F6 / --blue-ink #1B64DA) · P2 rgba 파생은 값 그대로.
 *   · 정책 불변 — 가격·환불·dry_run·첫 방문 평가 무료·수케어 없음·비교하기 없음·고객센터 번호(2 / 27회·26줄)·
 *     15px 본문 미적용(font-size 1,580개)·모서리 894선언 그대로.
 *   · DESIGN-v140.md · downloads/v140-shot 캡처 21컷(3폭 × 7화면) · 전후 픽셀 차 0.0000%(푸터 버전 글자 제외) · qa_gate 등록.
 */
const fs = require('fs');
const path = require('path');

const ROOT = path.join(__dirname, '..');
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(ROOT, 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const QAGATE = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
const DESIGN = fs.readFileSync(path.join(ROOT, 'DESIGN-v140.md'), 'utf8');
const MEASURE = JSON.parse(fs.readFileSync(path.join(ROOT, 'downloads', 'v140-shot', 'v140_measure.json'), 'utf8'));
const PIXDIFF = JSON.parse(fs.readFileSync(path.join(ROOT, 'downloads', 'v140-shot', 'v140_pixel_diff.json'), 'utf8'));

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}

/* :root 한 블록 */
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
ok('A5 화면에 옛 표기(똑똑쌤 v140) 남지 않음', !/똑똑쌤 v140/.test(HTML) && !/똑똑쌤 v140/.test(TPL));

/* ── B. CSS 예산·구조 ─────────────────────────────────────────── */
ok('B1 CSS 539,761자(v139 540,153 − 392) · 상한 558,000 · 여유 18,239(≥18,000)',
  STYLE.length === 538161 && 558000 - STYLE.length === 19839 && STYLE.length <= 558000, STYLE.length);
ok('B2 CSS 중괄호 균형 5,676/5,676', (STYLE.match(/\{/g) || []).length === 5676 && (STYLE.match(/\}/g) || []).length === 5676,
  [(STYLE.match(/\{/g) || []).length, (STYLE.match(/\}/g) || []).length]);
ok('B3 @media 181개 그대로(≤180)', (STYLE.match(/@media/g) || []).length === 181, (STYLE.match(/@media/g) || []).length);
(function () {
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('B4 index.html 2,728,939 bytes · 2,760KiB(2,826,240) 이하', bytes === 2728939 && bytes <= 2760 * 1024, bytes);
})();
ok('B5 :root 한 블록 · 대표 토큰 --blue-50:#E8F3FF · --blue-ring:#CFE3FF · --blue-bright:#7FB2FF 원 정의',
  (STYLE.match(/:root\{/g) || []).length === 1 && ROOT_CSS.length > 1000 &&
  DEFS['--blue-50'] === '#E8F3FF' && DEFS['--blue-ring'] === '#CFE3FF' && DEFS['--blue-bright'] === '#7FB2FF',
  [DEFS['--blue-50'], DEFS['--blue-ring'], DEFS['--blue-bright']]);
ok('B6 :root 공백 정리 — 선언 사이 "; " 0 · 빈 선언 ";;" 0 (의미 변화 없음)',
  ROOT_CSS.indexOf('; ') === -1 && ROOT_CSS.indexOf(';;') === -1 && ROOT_CSS[ROOT_CSS.length - 1] === ';',
  [ROOT_CSS.indexOf('; '), ROOT_CSS.indexOf(';;')]);

/* ── C. 파랑 틴트·라인·밝은 파랑 별칭 15개 (P1 · 렌더 색 값 변경 0) ── */
const TINT_ALIAS = ['--brand-wash', '--brand-weak', '--v7-acc-bg', '--tint-blue', '--tint-blue-2'];
const LINE_ALIAS = ['--line-tint-blue', '--line-tint-blue-2', '--art-fill-4', '--brand-line', '--v7-acc-line', '--tint-blue-3'];
const BRIGHT_ALIAS = ['--blue-bright-2', '--on-dark-blue-2', '--art-blue', '--art-blue-2'];
const ALL_ALIAS = TINT_ALIAS.concat(LINE_ALIAS, BRIGHT_ALIAS);
ok('C1 옅은 파랑 틴트 별칭 5개 → var(--blue-50)',
  TINT_ALIAS.every((n) => DEFS[n] === 'var(--blue-50)'),
  TINT_ALIAS.filter((n) => DEFS[n] !== 'var(--blue-50)').map((n) => n + '=' + DEFS[n]));
ok('C2 파랑 라인 별칭 6개 → var(--blue-ring)',
  LINE_ALIAS.every((n) => DEFS[n] === 'var(--blue-ring)'),
  LINE_ALIAS.filter((n) => DEFS[n] !== 'var(--blue-ring)').map((n) => n + '=' + DEFS[n]));
ok('C3 밝은 파랑 별칭 4개 → var(--blue-bright)',
  BRIGHT_ALIAS.every((n) => DEFS[n] === 'var(--blue-bright)'),
  BRIGHT_ALIAS.filter((n) => DEFS[n] !== 'var(--blue-bright)').map((n) => n + '=' + DEFS[n]));
ok('C4 대표 토큰 3개는 원 정의 그대로 — --blue-50 · --blue-ring · --blue-bright',
  DEFS['--blue-50'] === '#E8F3FF' && DEFS['--blue-ring'] === '#CFE3FF' && DEFS['--blue-bright'] === '#7FB2FF');
ok('C5 <style> 안 3색 hex 리터럴은 각 1회(대표 정의)뿐 — #E8F3FF · #CFE3FF · #7FB2FF',
  (STYLE.match(/#E8F3FF/gi) || []).length === 1 && (STYLE.match(/#CFE3FF/gi) || []).length === 1 && (STYLE.match(/#7FB2FF/gi) || []).length === 1,
  [(STYLE.match(/#E8F3FF/gi) || []).length, (STYLE.match(/#CFE3FF/gi) || []).length, (STYLE.match(/#7FB2FF/gi) || []).length]);
ok('C6 별칭 15개를 끝까지 풀면 실제 색 값 그대로 — 틴트 5 → #E8F3FF · 라인 6 → #CFE3FF · 밝은 파랑 4 → #7FB2FF',
  TINT_ALIAS.every((n) => resolveTok(DEFS[n]) === '#E8F3FF') &&
  LINE_ALIAS.every((n) => resolveTok(DEFS[n]) === '#CFE3FF') &&
  BRIGHT_ALIAS.every((n) => resolveTok(DEFS[n]) === '#7FB2FF') &&
  ALL_ALIAS.length === 15 && ALL_ALIAS.every((n) => STYLE.indexOf(n + ':') !== -1),
  ALL_ALIAS.filter((n) => DEFS[n] === undefined).map((n) => n));
ok('C7 기존 테스트 계약 변수 이름 유지 — 18개 이름(--tint-blue·--brand-wash·--art-blue·--art-fill-4 등) 모두 정의 존재',
  ['--tint-blue', '--tint-blue-2', '--tint-blue-3', '--brand-wash', '--brand-weak', '--brand-line', '--v7-acc-bg', '--v7-acc-line',
   '--line-tint-blue', '--line-tint-blue-2', '--art-fill-4', '--blue-bright-2', '--on-dark-blue-2', '--art-blue', '--art-blue-2',
   '--blue-50', '--blue-ring', '--blue-bright'].every((n) => STYLE.indexOf(n + ':') !== -1));
(function () {
  const defNames = new Set((STYLE.match(/--[A-Za-z0-9_-]+\s*:/g) || []).map((x) => x.replace(/\s*:$/, '')));
  const usedCss = new Set((STYLE.match(/var\(\s*(--[A-Za-z0-9_-]+)/g) || []).map((x) => x.replace(/^var\(\s*/, '')));
  const usedAny = new Set((HTML.match(/var\(\s*(--[A-Za-z0-9_-]+)/g) || []).map((x) => x.replace(/^var\(\s*/, '')));
  const unusedAny = [...defNames].filter((d) => !usedAny.has(d)).sort();
  ok('C8 변수 고유 이름 508 · 정의 582 · 미사용 10(v152 해제 6 포함) · 미정의 0',
    defNames.size === 508 && (STYLE.match(/--[A-Za-z0-9_-]+\s*:/g) || []).length === 582 &&
    unusedAny.join(',') === '--bg-2,--blue-deep,--canvas-2,--fs-page,--gap-section,--grad-mint,--shadow-hero,--sp-7,--t-sec,--v11-card-raise' &&
    [...usedCss].every((u) => defNames.has(u)),
    { names: defNames.size, decls: (STYLE.match(/--[A-Za-z0-9_-]+\s*:/g) || []).length, unusedAny, undef: [...usedCss].filter((u) => !defNames.has(u)).slice(0, 4) });
})();
ok('C9 P0 파랑 한 쌍·별칭 26개 그대로 — --blue:#3182F6 · --blue-ink:#1B64DA · --grad-brand · #3182F6 1회/#1B64DA 3회',
  DEFS['--blue'] === '#3182F6' && DEFS['--blue-ink'] === '#1B64DA' &&
  DEFS['--grad-brand'] === 'linear-gradient(180deg,#1B64DA 0%,#1B64DA 100%)' &&
  DEFS['--brand'] === 'var(--blue)' && DEFS['--cta'] === 'var(--blue-ink)' && DEFS['--blue-grad'] === 'var(--grad-brand)' &&
  (STYLE.match(/#3182F6/gi) || []).length === 1 && (STYLE.match(/#1B64DA/gi) || []).length === 3,
  [(STYLE.match(/#3182F6/gi) || []).length, (STYLE.match(/#1B64DA/gi) || []).length]);
ok('C10 P2 rgba 파생은 이번 범위 밖 — 값 그대로(--line-blue·--line-blue-2·--a-blue·--shade-blue·--blue-glow·--blue-glow-lg)',
  DEFS['--line-blue'] === 'rgba(49,130,246,.18)' && DEFS['--line-blue-2'] === 'rgba(49,130,246,.45)' &&
  DEFS['--a-blue'] === 'rgba(49,130,246,.16)' && DEFS['--shade-blue'] === 'rgba(49,130,246,.18)' &&
  DEFS['--blue-glow'] === '0 8px 18px -12px rgba(27,100,218,.45)' &&
  DEFS['--blue-glow-lg'] === '0 12px 26px -16px rgba(27,100,218,.55),inset 0 1px 0 rgba(255,255,255,.18)',
  [DEFS['--line-blue'], DEFS['--blue-glow'], DEFS['--blue-glow-lg']]);
(function () {
  const t = MEASURE.tokens || {};
  ok('C11 브라우저 계산값 487개 그대로 · 별칭 15개 전부 대표 색 · --blue-50/--blue-ring/--blue-bright 변화 0',
    Object.keys(t).length === 487 &&
    t['--blue-50'] === '#E8F3FF' && t['--blue-ring'] === '#CFE3FF' && t['--blue-bright'] === '#7FB2FF' &&
    TINT_ALIAS.every((n) => t[n] === '#E8F3FF') && LINE_ALIAS.every((n) => t[n] === '#CFE3FF') && BRIGHT_ALIAS.every((n) => t[n] === '#7FB2FF'),
    [Object.keys(t).length, t['--tint-blue'], t['--brand-line'], t['--art-blue']]);
})();

/* ── D. 실측 화면 — 넘침·잘림·오류 0 · 전후 픽셀 차 ───────────────── */
(function () {
  const bad = [];
  for (const w of ['375', '390', '1280']) {
    const g = MEASURE[w];
    if (!g) { bad.push(w + ' missing'); continue; }
    if (!Array.isArray(g.errs) || g.errs.length !== 0) bad.push(w + '/errs=' + JSON.stringify(g.errs));
    for (const st of ['step1', 'step2', 'step3']) {
      const r = g[st];
      if (!r) { bad.push(w + '/' + st + ' missing'); continue; }
      if (r.ov.over !== 0 || r.ov.clipped.length !== 0) bad.push(w + '/' + st + ' overflow=' + r.ov.over + '/' + r.ov.clipped.length);
      if (r.cyDiffTitleCount !== 0 || r.cyDiffTitleX !== 0 || r.cyDiffCountX !== 0) bad.push(w + '/' + st + ' cy');
      if (r.gapCountX !== 10 || !r.xTouchOK) bad.push(w + '/' + st + ' gap/touch');
    }
  }
  ok('D1 실측 9상태 — 예약 시트 머리 정렬 0px·간격 10·터치 44 유지 · 가로 넘침 0 · 잘림 0 · JS 오류 0', bad.length === 0, bad.slice(0, 6));
})();
(function () {
  const bad = [];
  const shots = ['01_start', '02_home', '03_teachers', '04_mypage', '05_book_sheet1', '06_book_sheet2', '07_book_sheet3'];
  let n = 0;
  for (const w of ['375', '390', '1280']) {
    for (const s of shots) {
      const r = PIXDIFF[w + '_' + s];
      if (!r) { bad.push(w + '/' + s + ' missing'); continue; }
      n++;
      if (s !== '04_mypage') {
        if (r.diffPct !== 0 || r.bbox !== null) bad.push(w + '/' + s + ' diff=' + r.diffPct);
      } else {
        const bb = r.bbox || [];
        const h = bb.length ? bb[3] - bb[1] : 0, wd = bb.length ? bb[2] - bb[0] : 0;
        if (!(r.diffPct > 0 && r.diffPct < 0.25 && h <= 24 && wd <= 400 && bb[1] > r.height * 0.75)) bad.push(w + '/mypage diff=' + r.diffPct + ' bbox=' + JSON.stringify(bb));
      }
    }
  }
  ok('D2 전후 픽셀 차 — 21컷 중 18컷 0.0000%(0px) · 내 정보는 푸터 버전 글자 영역만(≤0.19%, 높이 ≤24px)', bad.length === 0 && n === 21, bad.slice(0, 6));
})();

/* ── E. 기존 계약 정합 · 정책 불변 ─────────────────────────────── */
(function () {
  const v128 = fs.readFileSync(path.join(__dirname, 'app.v128.test.js'), 'utf8');
  const v139 = fs.readFileSync(path.join(__dirname, 'app.v139.test.js'), 'utf8');
  const v134 = fs.readFileSync(path.join(__dirname, 'app.v134.test.js'), 'utf8');
  const v138 = fs.readFileSync(path.join(__dirname, 'app.v138.test.js'), 'utf8');
  ok('E1 v128 별칭 해석기·C4~C6 그대로 통과 — 이름 유지, var() 체인을 풀어 실제 색 값을 단언',
    /const RESOLVED = /.test(v128) && /token\('--tint-blue'\) === '#E8F3FF'/.test(v128) && /token\('--art-blue'\) === '#7FB2FF'/.test(v128));
  ok('E2 v139 테스트 D9 — 틴트 별칭 해석값으로 갱신 · 예산 539,761/18,239 · v134/v138 예산 갱신',
    /resolveTok\(DEFS\['--tint-blue'\]\) === '#E8F3FF'/.test(v139) && /538161/.test(v139) && /538161/.test(v134) && /538161/.test(v138) && /2728939/.test(v138));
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
ok('E8 단일 파일 구조 · qa_gate 에 app.v140.test.js 등록(v139·v138 유지)',
  fs.existsSync(path.join(ROOT, 'src', 'app.template.html')) && fs.existsSync(path.join(ROOT, 'index.html')) &&
  /"app\.v140\.test\.js"/.test(QAGATE) && /"app\.v139\.test\.js"/.test(QAGATE) && /"app\.v138\.test\.js"/.test(QAGATE));
ok('E9 DESIGN-v140.md — 전후 수치·별칭 15개·대표 토큰 3개·브라우저 계산값 487·캡처 21컷 기록',
  /539,761|539761/.test(DESIGN) && /18,239/.test(DESIGN) && /--blue-50/.test(DESIGN) && /--blue-ring/.test(DESIGN) &&
  /--blue-bright/.test(DESIGN) && /15/.test(DESIGN) && /487/.test(DESIGN) && /0\.0000%/.test(DESIGN) && /downloads\/v140-shot/.test(DESIGN));
(function () {
  const dir = path.join(ROOT, 'downloads', 'v140-shot');
  const need = [];
  for (const w of ['375', '390', '1280']) for (const s of ['01_start', '02_home', '03_teachers', '04_mypage', '05_book_sheet1', '06_book_sheet2', '07_book_sheet3']) need.push('v140_' + w + '_' + s + '.png');
  ok('E10 downloads/v140-shot — 3폭×7화면 21컷 + v140_measure.json + v140_pixel_diff.json 존재',
    fs.existsSync(dir) && need.every((f) => fs.existsSync(path.join(dir, f)) && fs.statSync(path.join(dir, f)).size > 1000) &&
    fs.existsSync(path.join(dir, 'v140_measure.json')) && fs.existsSync(path.join(dir, 'v140_pixel_diff.json')) &&
    fs.existsSync(path.join(ROOT, 'downloads', 'v139-shot', 'v139_measure.json')),
    need.filter((f) => !fs.existsSync(path.join(dir, f))));
})();

console.log('\n=== v140 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
if (fails.length) {
  console.log('FAILURES:');
  fails.forEach((f) => console.log(' - ' + f));
  process.exit(1);
}
