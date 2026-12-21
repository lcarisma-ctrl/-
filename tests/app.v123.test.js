#!/usr/bin/env node
/*
 * 똑똑쌤 v153 — 상용화 디자인 통일 · PC 폭/2열 · 강조색 하나 · 반복 문구 축소 · 시드 분리 · 오프라인 안내
 * 실행: cd tests && node --max-old-space-size=2000 app.v123.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 버전 표기(v123)가 meta·푸터·설정 시트 세 곳에서 같다.
 *   · 강조색은 토스 블루 하나 — 주 행동·선택·강조가 모두 파랑이고,
 *     완료·확정(초록)·경고(주황)·오류(빨강)만 상태색으로 따로 남는다.
 *   · PC(≥1024)에서 게스트 홈·예약·선생님·기록·내 정보가 같은 폭(최대 1140)을 쓰고,
 *     게스트 홈은 왼쪽(사진·예약) / 오른쪽(다음 방문·회차권) 두 열이다.
 *     휴대폰은 감싼 상자가 display:contents라 지금 흐름 그대로다.
 *   · 1280 선생님 화면 왼쪽 필터 카드의 아래 칩 세 개가 잘리지 않는다(줄바꿈 + 여백).
 *   · 반복 안내 문구는 핵심만 남겼다(빈 패널 설명·목록 아래 안내·빈 날짜 문구·추가 카드).
 *   · 시연용 시드(예시 선생님 상세·후기·재방문 92%·응답률)는 개발 도구에서만 존재하고,
 *     일반 방문·실운영 경로(목록·검색·예약·상세)에는 0건이다.
 *   · 오프라인 이벤트에 안내 띠가 뜨고, 다시 연결되면 사라진다.
 *   · 스켈레톤 표가 실제 카드 높이(159·168·184)와 맞고, 장수는 실제 보여 줄 선생님 수와 같다.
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
function bootedLogin(w, doc, role) {
  const h = helpers(w, doc);
  const btn = doc.querySelector('[data-login="' + (role || 'customer') + '"]');
  if (btn) h.click(btn);
  return h;
}

(async function main() {
  /* ── A. 버전 표기 ─────────────────────────────────────────────────── */
  const metaVer = (HTML.match(/<meta name="app-version" content="([^"]+)">/) || [])[1];
  ok('A1 meta v123', metaVer === 'v153', metaVer);
  ok('A2 템플릿도 v123', /<meta name="app-version" content="v153">/.test(TPL));
  ok('A3 마이페이지 푸터 v123', /id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v153</.test(HTML));
  ok('A4 설정 시트 v123', /id="setVer98">똑똑쌤 v153 ·/.test(HTML));

  /* ── B. 강조색 하나 — 토스 블루 ───────────────────────────────────── */
  ok('B1 브랜드 강조 토큰 = 토스 블루', /--blue:#3182F6/.test(TPL) && /--blue-ink:#1B64DA/.test(TPL) && /--brand:var\(--blue\)/.test(TPL) && /--brand-ink:var\(--blue-ink\)/.test(TPL));
  ok('B2 v7 CTA 토큰 = 토스 블루', /--v7-cta:var\(--blue-ink\)/.test(TPL) && /--v7-cta-2:var\(--blue-ink\)/.test(TPL));
  ok('B3 v83 CTA(검정 버튼) = 토스 블루', /--v83-cta-bg:var\(--blue-ink\)/.test(TPL));
  ok('B4 옛 청록 브랜드색은 남아 있지 않다', !/0DBF9D/.test(TPL) && !/--brand-wash:#E9F7F4/.test(TPL) && !/--brand-ink:#0A6B5D/.test(TPL));
  ok('B5 상태색은 따로 남는다(완료 초록·경고 주황·오류 빨강)',
    /--ok-ink:#0B7A45/.test(TPL) && /--warn-ink:#9A5B12/.test(TPL) && /--danger-ink:#9F1239/.test(TPL));
  ok('B6 활성 탭 = 파랑 알약(PC)·파란 글자(휴대폰)',
    /nav\.tabbar\[data-mode\] \.tabbtn\[aria-selected="true"\][\s\S]{0,200}background:var\(--blue-strong\)/.test(TPL) &&
    /@media \(max-width:1023px\)\{[\s\S]{0,400}background:none!important;color:var\(--blue-strong\)/.test(TPL));
  ok('B7 확정·완료 배지는 초록(강조 파랑과 구분)', /\.d3-v-st\{background:var\(--ok-bg\)!important;color:var\(--ok-ink\)!important\}/.test(TPL));
  ok('B8 주 행동 버튼은 파랑 그라디언트', /--grad-brand:linear-gradient\(180deg,#1B64DA 0%,#1B64DA 100%\)/.test(TPL) && /--blue-grad:var\(--grad-brand\)/.test(TPL) && /background:var\(--blue-grad\)!important/.test(TPL));

  /* ── C. PC 폭 통일 · 2열 (CSS) ───────────────────────────────────── */
  ok('C1 게스트 홈 최대 폭 = 1140(앱 1180 − 좌우 20)',
    /@media \(min-width:1024px\)\{[\s\S]{0,400}#screen-home #homeSimple81\{[\s\S]{0,120}max-width:1140px/.test(TPL));
  ok('C2 예약 화면은 2열 그리드', /#screen-booking\.is-active\{display:grid;grid-template-columns:minmax\(0,1fr\) 360px/.test(TPL));
  ok('C3 예약: 달력(왼쪽) + 다음 예약·오늘·CTA(오른쪽)',
    /#screen-booking>\.b101-cal\{grid-column:1;grid-row:2\/span 3/.test(TPL) &&
    /#screen-booking>\.b101-cta\{grid-column:2;grid-row:4/.test(TPL));
  ok('C4 게스트 홈 2열 그리드(1fr + 396)',
    /\.d3-cols\{display:grid;grid-template-columns:minmax\(0,1fr\) 396px/.test(TPL));
  ok('C5 휴대폰에서는 감싼 상자가 흐름에서 빠진다(display:contents)',
    /#homeSimple81 \.d3-cols,#homeSimple81 \.d3-col-main,#homeSimple81 \.d3-col-side\{display:contents\}/.test(TPL));
  ok('C6 1280 왼쪽 필터 칩은 줄바꿈 + 여백으로 잘리지 않는다',
    /#teacherSideCol \.t94-tool2,[\s\S]{0,160}flex-wrap:wrap;row-gap:8px;column-gap:5px/.test(TPL));

  /* ── D. 게스트 홈 2열 DOM ───────────────────────────────────────── */
  const ctx = await boot({});
  const { window: W, doc: D } = ctx;
  const h = bootedLogin(W, D, 'customer');
  const cols = h.$('#homeSimple81 .d3-cols');
  ok('D1 홈에 두 열 상자가 있다', !!cols);
  ok('D2 왼쪽 열 = 사진 + 예약 버튼 + 한 줄 안내',
    !!cols && !!cols.querySelector('.d3-col-main .d3-hero') &&
    !!cols.querySelector('.d3-col-main #homeCta103') && !!cols.querySelector('.d3-col-main .d3-micro'));
  ok('D3 오른쪽 열 = 다음 방문 + 회차권',
    !!cols && !!cols.querySelector('.d3-col-side #homeVisitRail') &&
    !!cols.querySelector('.d3-col-side #homeWallet103'));
  ok('D4 사업자 정보 줄은 두 열 아래에 남는다',
    !!cols && cols.nextElementSibling && /d3-biz/.test(cols.nextElementSibling.className));

  /* ── E. 반복 안내 문구 축소 ─────────────────────────────────────── */
  ok('E1 목록 아래 안내는 한 문장', /<p class="fine t94-fine">\* 지금 배정 가능한 선생님만 보여 드려요\.<\/p>/.test(HTML));
  ok('E2 옛 두 문장 안내는 없다', !/지역·증상에 맞는 선생님이 없으면 전화 상담으로 안내드려요/.test(HTML));
  ok('E3 빈 패널 설명 한 줄은 사라졌다', !/카드를 누르거나 ↑↓로 옮기고 Enter를 누르면 바로 볼 수 있어요/.test(HTML) &&
    !/class="tpe-sub"/.test(HTML));
  ok('E4 빈 날짜 안내는 짧게', /이 날은 예약이 없어요\.<\/p>/.test(HTML) && !/아래 방문 예약하기로 바로 시작/.test(HTML));
  ok('E5 추가 예약 카드는 두 단어', /<b>방문 추가<\/b><span>날짜·시간 선택<\/span>/.test(HTML));
  ok('E6 키보드 안내는 세 동작만(계약 유지)', /카드 이동[\s\S]{0,120}프로필 열기[\s\S]{0,80}닫기/.test(HTML) &&
    !/<kbd>Tab<\/kbd> 다음 칸/.test(HTML));

  /* ── F. 시연용 시드 분리 ────────────────────────────────────────── */
  ok('F1 예시 선생님 상세는 개발 도구에서만', /var teacherDetails = TT_SEED123 \? \{/.test(HTML) && /: \{\};/.test(HTML));
  ok('F2 샘플 프로필도 개발 도구에서만', /if \(TT_SEED123\) SAMPLES116\.forEach/.test(HTML));
  ok('F3 등급 시드의 "재방문 92%"·"완주율 96%"는 사라졌다', !/재방문 92%/.test(HTML) && !/완주율 96%/.test(HTML));
  ok('F4 응답률 시드도 개발 도구에서만', /if \(devSeed123\(\)\) teachers\.forEach\(function \(t\) \{ if \(RESPONSE_RATES82/.test(HTML));
  ok('F5 검색도 실제 배정 가능한 선생님만(v150 낱말 매칭으로 교체)', /return patientTeachers\(\)\.filter\(function \(t\) \{ return teacherQueryHit149\(t, key\); \}\);/.test(HTML));
  const all = (W.__ttGetTeachers82 && W.__ttGetTeachers82()) || [];
  const visible = all.filter((t) => t && !t.demoSeed && t.profileKind !== 'sample');
  ok('F6 일반 화면 목록은 실제 프로필만(대표 1명)', visible.length === 1 && visible[0].profileKind === 'owner',
    visible.map((t) => t.name));
  ok('F7 일반 화면에는 예시 프로필 4명(박서준·최영호·정민아·이하늘)이 없다',
    all.filter((t) => t && t.demoSeed).length >= 1 && visible.every((t) => !['박서준', '최영호', '정민아', '이하늘'].includes(t.name)),
    visible.map((t) => t.name));

  /* ── G. 오프라인 안내 ───────────────────────────────────────────── */
  const off = h.$('#netOff123');
  ok('G1 오프라인 띠가 있고 처음에는 숨김', !!off && off.hidden === true);
  W.dispatchEvent(new W.Event('offline'));
  ok('G2 offline 이벤트 → 띠가 뜬다', !!off && off.hidden === false && W.__ttokttokNet123 && W.__ttokttokNet123.online === false);
  ok('G3 안내 문구는 한 줄로 이해된다', /인터넷 연결이 끊겼어요/.test(h.text('#netOff123')) &&
    /연결되면 자동으로 이어져요/.test(h.text('#netOff123')));
  W.dispatchEvent(new W.Event('online'));
  ok('G4 online 이벤트 → 띠가 사라진다', !!off && off.hidden === true && W.__ttokttokNet123.online === true);
  W.dispatchEvent(new W.Event('offline'));
  h.click(h.$('#netOffRetry123'));
  ok('G5 다시 확인 버튼은 연결 상태를 다시 본다', !!off && W.__ttokttokNet123.online === true);

  /* ── H. 스켈레톤 현행화 ─────────────────────────────────────────── */
  ok('H1 실제 카드 높이 표(159·168·184)', /1280: \[159, 168, 184\]/.test(HTML) && /320: \[159, 168, 256\]/.test(HTML));
  ok('H2 훅이 실제 보여 줄 선생님 수를 알려 준다', /expected: \(function \(\) \{ try \{ return patientTeachers\(\)\.length/.test(HTML));
  ok('H3 스켈레톤 동안 더 보기 자리를 비우지 않는다', /v123 · 스켈레톤 동안 '더 보기' 자리를 미리 비우지 않는다/.test(HTML));

  /* ── I. 정책 값 그대로 ──────────────────────────────────────────── */
  ok('I1 회당 90,000원(VAT 포함)', /90,000원/.test(HTML) && /회당 90,000원/.test(HTML));
  ok('I2 10회권 900,000원', /900,000원/.test(HTML));
  ok('I3 보호자 5% 45,000P', /45,000P/.test(HTML));
  ok('I4 24시간 전 100% / 이내 50% 환불', /24시간 전/.test(HTML) && /100%/.test(HTML) && /50%/.test(HTML));
  ok('I5 문자 발송은 여전히 dry_run', /dry_run/.test(HTML));

  /* ── J. 인쇄 계측 ──────────────────────────────────────────────── */
  ok('J1 인쇄 기준 카드는 "보이는 카드"를 고른다', /function firstShown\(sel\)/.test(HTML) &&
    /var card = firstShown\('\.admin-card'\)/.test(HTML));

  ctx.dom.window.close();

  /* ── K. 개발 도구를 켜면 시드는 그대로 보인다(검증·시연용) ────────── */
  const dev = await boot({ devtools: true });
  const allDev = (dev.window.__ttGetTeachers82 && dev.window.__ttGetTeachers82()) || [];
  ok('K1 개발 도구에서는 샘플 5명까지 붙는다', allDev.filter((t) => t && t.profileKind === 'sample').length === 5,
    allDev.filter((t) => t && t.profileKind === 'sample').length);
  ok('K2 개발 도구에서도 단가·정책은 그대로', /90,000원/.test(HTML));
  dev.dom.window.close();

  console.log('\n=== v123 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
})();
