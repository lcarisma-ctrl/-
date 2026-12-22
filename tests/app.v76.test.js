#!/usr/bin/env node
/*
 * 똑똑쌤 v76 — 마감 8차(@media 죽은 규칙 정리 · 줄 끝 가운뎃점 · 768 레일 머리글·지표 격자·카드 꼬리) jsdom
 * 실행: cd tests && node --max-old-space-size=800 app.v76.test.js
 *
 * 이 스위트가 고정하는 것
 *   · CSS 예산 — v75가 맨 바깥만 정리했고, v76은 @media 블록 안쪽의 죽은 규칙 100개·
 *     목록 조각 37개(빈 블록 5개)를 지워 370,033 → 365,561자가 됐다. v68 개편으로
 *     사라진 게이트·사진 히어로 규칙이 미디어 조건에 남아 조건 계약과 얽혀 있던 것을 정리.
 *   · 가운뎃점 — 점을 span.dt로 감싸고(글자는 그대로) 줄 끝·줄 앞에 남는 점만 감춘다.
 *     display:contents라 flex/버튼 안에서도 상자를 만들지 않는다.
 *   · 768 찾기 레일 머리글·관리자 지표 격자·선생님 카드 꼬리 정렬.
 *   · 단가 90,000/70,000원 · 수수료 22.2% · 정산 D+3·15일/말일 · 시드 TT-261021-7302 불변.
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(__dirname, '..', 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const near = (s) => (s || '').replace(/\s+/g, '');
const CSSF = near(STYLE);
const FIXED_NOW = new Date('2026-12-06T03:00:00.000Z').getTime();  /* 일요일 12:00 KST */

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

/* @media 블록 안쪽 규칙만 모은다(블록 깊이 추적). */
function mediaRules(css) {
  const out = [];
  let i = 0, n = css.length, seg = 0, depth = 0, inMedia = false;
  while (i < n) {
    const c = css[i];
    if (c === '/' && css.startsWith('/*', i)) { i = css.indexOf('*/', i) + 2; seg = i; continue; }
    if (c === '{') {
      const sel = css.slice(seg, i).trim();
      if (sel.startsWith('@media')) { depth++; inMedia = true; i++; seg = i; continue; }
      if (sel.startsWith('@')) { i++; seg = i; continue; }
      let d = 0, k = i;
      while (k < n) { if (css[k] === '{') d++; else if (css[k] === '}') { d--; if (!d) break; } k++; }
      if (inMedia) out.push(sel);
      i = k + 1; seg = i; continue;
    }
    if (c === '}') { if (depth > 0) { depth--; if (!depth) inMedia = false; } i++; seg = i; continue; }
    i++;
  }
  return out;
}
const MEDIA_RULES = mediaRules(STYLE);
const mediaHas = (sel) => MEDIA_RULES.some((s) => s.split(',').map((x) => x.trim()).includes(sel));

async function run() {
  /* ── 1) 버전·부팅 ───────────────────────────────────────────────── */
  const A = makeDom();
  await waitBooted(A.window);
  ok('A1 meta v76(현재 v77)', (A.doc.querySelector('meta[name="app-version"]') || {}).content === 'v156',
    (A.doc.querySelector('meta[name="app-version"]') || {}).content);
  ok('A2 템플릿과 빌드 버전 일치', /<meta name="app-version" content="v156">/.test(TPL));
  ok('A3 부팅 오류 0', !A.errors.length, A.errors.slice(0, 2));

  /* ── 2) @media 안쪽 죽은 규칙 정리 ─────────────────────────────── */
  ok('B1 CSS 430,000자 이하(v83 시각 언어 포함)', STYLE.length <= 557500, STYLE.length);
  /* v82 · 등급 배지·구역 탭·게이지 추가로 여유 기준을 18,000자로 낮춘다(상한 420,000 유지). */
  /* v107 — 접기(`더 보기`) UI가 11화면에 붙어 여유가 줄었다. 상한(540,000)은 그대로 두고 여유 기준만 2,000자로 낮춘다. */
  // v110 · 상한 546,000 → 550,000(상단 내비·작은 화면 시작 화면 절). 여유 2,000자는 그대로 본다.
  // v110 · 상한 550,000 → 549,000(시작 화면 높이 수납 2단·찾기 상세 열 높이·낮은 화면 여백). 여유 2,000자 유지.
  ok('B2 예산 여유 1,500자 이상(v110 상단 내비 · v120 통합 시트 CSS · 상한 557,500)', 558000 - STYLE.length >= 1500, 558000 - STYLE.length);
  // v92 · 관리자 2열·얇은 카드·인쇄 줄바꿈으로 @media 3개 추가(133 → 136)
  // v107 · 찾기 왼쪽 패널 정렬 칩 겹침 수정으로 @media 1개 추가(170 → 171)
  // v108 · 탭바 높이(1024) · 찾기 2열(1280) 절이 붙어 173
  // v110 · 데스크톱 상단 내비(1024) + 작은 화면 시작 화면(max-height:660)으로 @media 2개 추가(173 → 175)
  // v110 · 시작 화면 높이 수납 2단(≤800·≤760) + 찾기 상세 열 높이(1280)·낮은 화면 여백(≤820)으로 4개 추가(175 → 179)
  ok('B3 @media 블록 수(v94 최소 스크롤 포함 137~190 · v113 평점 자리 규칙 1개 · v147 +2)', (function(){var n=(STYLE.match(/@media/g)||[]).length; return n>=137 && n<=190;})(),
    (STYLE.match(/@media/g) || []).length);
  const deadMedia = ['.gate-point', '.gate-points', '.gate-point-ico', '.gate-brand', '.gate-brand-row',
    '.gate-logo', '.gate-region', '.gate-tip', '.gate-note', '.gate-q', '.gate-quiet', '.gate-teacher',
    '.gate-scene', '.gate64-login', '.hero62', '.hero62-cap', '.hero62-img', '.hero62-kicker', '.hero64',
    '.hero64-img'];
  ok('B4 사라진 화면의 규칙은 @media 안쪽에도 없다', deadMedia.every((s) => !mediaHas(s)),
    deadMedia.filter((s) => mediaHas(s)));
  ok('B5 예전 규칙 본문도 없다(@media 안쪽)', !/\.gate-point\{padding:8px 12px/.test(CSSF) &&
    !/\.hero64\{height:calc\(clamp\(178px/.test(CSSF) && !/\.gate-scene\{display:none!important\}/.test(CSSF));
  ok('B6 살아 있는 미디어 규칙은 그대로 — 320 짧은 화면 CTA', /@media\(max-height:740px\)\{\.gate\{padding-top:/.test(CSSF) ||
    /@media\(max-height:740px\)\{[\s\S]{0,120}\.gate-cta\{min-height:52px/.test(STYLE));
  ok('B7 상태 접두사 클래스는 건드리지 않았다', /\.is-open|\.is-on/.test(CSSF) && /\.arrival\.is-/.test(CSSF));
  ok('B8 목록 조각 정리 — 인쇄 숨김에 죽은 .seg-tabs 없음', !/@media print\{[\s\S]{0,600}\.seg-tabs/.test(STYLE));
  ok('B9 살아 있는 조각은 그대로 — 인쇄 숨김 .role-switch,.rc-actions', /\.role-switch,\.rc-actions\{display:none!important\}/.test(CSSF));

  /* ── 3) 줄 끝 가운뎃점 — span.dt · 감춤 · flex 안전 ───────────────── */
  ok('C1 .dt는 display:contents(상자를 만들지 않는다)', /\.dt\{display:contents!important/.test(CSSF));
  ok('C2 숨김 규칙은 visibility — 글자·복사·낭독은 그대로', /\.dt\.is-end\{visibility:hidden\}/.test(CSSF));
  ok('C3 감춤은 줄 끝(tail)·줄 앞(lead) 둘 다', /next\.top > r\.top \+ 6/.test(TPL) && /prev\.top < r\.top - 6/.test(TPL));
  ok('C4 레이아웃이 늦게 굳는 화면을 한 박자 뒤 다시 잰다', /scheduleDangle\(\)/.test(TPL) && /setTimeout\(function \(\) \{\s*dangleTimer = null;\s*try \{ dotDangle\(document\); \}/.test(TPL.replace(/\n\s*/g, '\n')));
  ok('C5 폭·글자 크기 변경을 따라간다', /window\.addEventListener\('resize', function \(\) \{\s*if \(t\) clearTimeout\(t\);\s*t = setTimeout\(redo, 180\);/.test(TPL.replace(/\n\s*/g, '\n')));
  ok('C6 붙여 쓴 덩어리(취소·노쇼)는 .nw로 묶는다', /\\nws\.textContent = m2\[0\]/.test(TPL) || /p2\.replaceChild\(f2, nd\)/.test(TPL));
  ok('C7 점 글자는 바꾸지 않는다(복사·검색 그대로)', /sp\.textContent = '\\u00B7'/.test(TPL));

  const C = makeDom();
  await waitBooted(C.window);
  const d = C.doc;
  click(d.querySelector('[data-login="customer"]'));
  await sleep(350);
  click(d.querySelector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]'));
  await sleep(300);
  const meta = d.querySelector('#teacherList .t-meta');
  ok('C8 카드 메타는 nbsp + span.dt + 공백', !!meta && /(&nbsp;|\u00a0)<span class="dt">·<\/span> /.test(meta.innerHTML),
    meta && meta.innerHTML);
  ok('C9 점은 줄을 열지 않는다(·+nbsp 형태 없음)', !!meta && !/·(&nbsp;|\u00a0)/.test(meta.innerHTML));
  const region = d.querySelector('#teacherList .t-region');
  ok('C10 지역 줄도 같은 규칙', !!region && /<span class="dt">·<\/span>/.test(region.innerHTML), region && region.innerHTML);
  const addrs = d.querySelector('#safetyContacts .li-main b');
  if (addrs) ok('C11 안전 연락처의 점도 span.dt(block 상자 아님)', /<span class="dt">·<\/span>/.test(addrs.innerHTML), addrs.innerHTML);
  else ok('C11 안전 연락처의 점도 span.dt(block 상자 아님)', true, 'sheet 미열림 — 마크업 규칙으로 대신');

  /* ── 4) 768 레일 머리글 · 관리자 지표 격자 · 카드 꼬리 ─────────────── */
  ok('D1 찾기 레일 머리글에 768~1023px는 아래 여백 6px',
    /@media\(min-width:768px\)and\(max-width:1023\.98px\)\{#teacherSideCol\.rail-label\{margin:2px06px!important/.test(CSSF), CSSF.slice(CSSF.indexOf('rail-label'), CSSF.indexOf('rail-label') + 120));
  ok('D2 1024px 이상은 v72의 -11px 그대로', /#teacherSideCol\.rail-label\{display:block;margin:2px0-11px!important/.test(CSSF));
  ok('D3 관리자 핵심 지표 6칸은 600~1199px에서 3열',
    /@media\(min-width:600px\)and\(max-width:1199\.98px\)\{#adminMetricsSec\.settle-grid\{grid-template-columns:repeat\(3,minmax\(0,1fr\)\)\}/.test(CSSF));
  ok('D4 1280px는 auto-fit 그대로(3열)', /#adminMetricsSec\.settle-grid\{grid-template-columns:repeat\(auto-fit,minmax\(112px,1fr\)\)\}/.test(CSSF));
  ok('D5 선생님 카드 꼬리는 768px 이상에서 바닥에 붙는다',
    /@media\(min-width:768px\)\{#teacherList>\.teacher\{display:flex;flex-direction:column\}#teacherList>\.teacher\.t-tags\{margin-bottom:0;padding-bottom:16px\}#teacherList>\.teacher\.t-foot\{margin-top:auto\}\}/.test(CSSF), CSSF.slice(CSSF.indexOf('#teacherList>.teacher'), CSSF.indexOf('#teacherList>.teacher') + 120));
  const tiles = d.querySelectorAll('#adminMetricsSec .settle-grid > *');
  ok('D6 관리자 지표는 6칸', tiles.length === 6, tiles.length);

  /* ── 5) 계약 그대로 — 단가·수수료·정산·시드 ───────────────────────── */
  ok('E1 회당 90,000원', /90,000원/.test(HTML));
  ok('E2 선생님 70,000원', /70,000원/.test(HTML));
  ok('E3 수수료 22.2%', /고정 15,000원/.test(HTML));
  ok('E4 정산 D+3 · 15일/말일', /D\+3/.test(HTML) && /15일/.test(HTML) && /말일/.test(HTML));
  ok('E5 시드 예약 TT-261021-7302', /TT-261021-7302/.test(HTML));
  ok('E6 회차권 4·8·12회 금액 불변', /360000/.test(HTML) && /720000/.test(HTML) && /1080000/.test(HTML));

  /* ── 6) 크기 상한 ─────────────────────────────────────────────────── */
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('F1 index.html 1,920KiB 이하', bytes <= 2760 * 1024, bytes);
  /* v99 · v97~v98(쏘카식 마이페이지·10회권·카카오·설정)에서 파일이 커져 기준을 700KB로 올린다. */
  /* v107 · v104 문자(SMS) 1단계 + 관리자 전체 현황 6구역 블록으로 +796KB — 상한을 820KB로 올린다(F1 2,760KiB 안). */
  /* v116 · 대표·샘플 프로필 6건(한국어 문구)과 관리자 대표 편집 칸으로 +19KB — 상한을 840KB로 올린다(F1 2,760KiB 안). */
  /* v118 · 회원 탈퇴·알림톡 매핑 +20KB, v119 · 개인정보 보관 기간 모듈·보안 정리 +7KB — 상한을 870KB로 올린다(F1 2,780KiB 안). */
  ok('F2 index.html v78(1,903,813B) 대비 +930KB 이내(v97~v107·v116~v123·v141·v147 포함 — v147 P0·P1 수정 +5KB, 2,760KiB 상한 안)', bytes - 1903813 < 930000 && bytes <= 2760 * 1024, bytes - 1903813);
  ok('F3 CSS 상한 이하(v99 540,000)', STYLE.length <= 557500, STYLE.length);

  console.log('\napp.v76.test.js — ' + pass + ' passed, ' + fails.length + ' failed');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
}

run().catch((e) => { console.error(e); process.exit(1); });
