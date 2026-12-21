#!/usr/bin/env node
/*
 * 똑똑쌤 v146 — 검색창 placeholder·UI 경계 대비·화면 마감 (v125 이어서)
 * 실행: cd tests && node --max-old-space-size=2000 app.v126.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 버전 표기(v146)와 CSS 예산(558,000자 이하, @media 180개 이하, 중괄호 균형).
 *   · PC(1280) 찾기 왼쪽 레일 검색창: placeholder '지역·증상·이름 검색' + ≥1024 레일 패딩(우측 4px·간격 6px).
 *   · UI 경계 대비 토큰 --v7-line-check 를 #7E8592(흰 바탕 3.71:1)로 보강 — 체크리스트 체크박스 테두리.
 *   · 예약 1단계 날짜 칩 줄(#bookDates) 이 넘칠 때만 오른쪽 페이드(can-r) — HSCROLL_ALL 에 #bookDates 포함.
 *   · 선생님 상세 '예약 가능 시간' 카드의 날짜 라벨 중복('12.21 (월) (월)') 제거 — '오늘'만 요일을 뒤에 붙인다.
 *   · 정책 불변(가격·환불·dry_run·단일 파일 구조).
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
  const state = { errors: [] };
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) state.errors.push(e.message); });
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/' + (o.search || '?auth=demo&intro=0&skipTutorial=1'),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(w) {
      w.matchMedia = (q) => ({ media: q, matches: !!(o.wide && /min-width:\s*1280px/.test(q)), addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, state };
}
async function boot(o) {
  const ctx = makeDom(o);
  const until = Date.now() + 40000;
  while (!ctx.window.__ttokttokBooted && Date.now() < until) await sleep(30);
  await sleep(420);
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
/* WCAG 상대 휘도 대비 — UI 경계 3:1 확인용 */
function lum(hex) {
  const h = String(hex).replace('#', '');
  const v = [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16) / 255);
  const f = (x) => (x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4));
  return 0.2126 * f(v[0]) + 0.7152 * f(v[1]) + 0.0722 * f(v[2]);
}
function contrast(a, b) {
  const l1 = lum(a), l2 = lum(b), hi = Math.max(l1, l2), lo = Math.min(l1, l2);
  return (hi + 0.05) / (lo + 0.05);
}

(async function main() {
  /* ── A. 버전 표기 ─────────────────────────────────────────────── */
  const metaVer = (HTML.match(/<meta name="app-version" content="([^"]+)">/) || [])[1];
  ok('A1 meta v146', metaVer === 'v146', metaVer);
  ok('A2 템플릿도 v146', /<meta name="app-version" content="v146">/.test(TPL));
  ok('A3 마이페이지 푸터 v146', /id="mpVer121">검증된 재활 선생님이 집으로 · 똑똑쌤 v146</.test(HTML));
  ok('A4 설정 시트 v146', /id="setVer98">똑똑쌤 v146 ·/.test(HTML));

  /* ── B. CSS 예산·정적 계약 ────────────────────────────────────── */
  ok('B1 CSS 상한 558,000 이하 · 여유 5,000자 이상', STYLE.length <= 558000 && 558000 - STYLE.length >= 5000, STYLE.length);
  ok('B2 CSS 중괄호 균형', (STYLE.match(/\{/g) || []).length === (STYLE.match(/\}/g) || []).length);
  ok('B3 @media 180개 이하', (STYLE.match(/@media/g) || []).length <= 180, (STYLE.match(/@media/g) || []).length);

  /* ── C. 검색창 placeholder · PC 레일 여백 ─────────────────────── */
  ok('C1 검색창 placeholder 는 지역·증상·이름 검색', /id="homeSearch"[^>]*placeholder="지역·증상·이름 검색"/.test(HTML));
  ok('C2 잘리던 옛 placeholder 는 없다', !/지역·증상·선생님 이름으로 검색/.test(HTML));
  ok('C3 화면읽기용 aria-label 은 그대로(선생님 검색 포함)', /id="homeSearch"[^>]*aria-label="지역·증상·선생님 검색"/.test(HTML));
  ok('C4 ≥1024 레일 검색칸 우측 여백·간격을 4px·6px 로 맞춘다',
    /@media \(min-width:1024px\)\{\s*#teacherSideCol \.s94-field\{padding:0 4px 0 12px;gap:6px\}/.test(STYLE));
  ok('C5 검색 아이콘·보내기 버튼 구조 유지', /class="search-field s94-field"/.test(HTML) && /id="homeSearchBtn"/.test(HTML) && /class="search-btn s94-submit"/.test(HTML));

  /* ── D. UI 경계 대비 토큰 ─────────────────────────────────────── */
  const mTok = STYLE.match(/--v7-line-check:(#[0-9A-Fa-f]{6})/);
  ok('D1 --v7-line-check 토큰이 있다', !!mTok, mTok && mTok[1]);
  const edge = mTok ? mTok[1].toUpperCase() : '';
  ok('D2 토큰이 흰 바탕에서 3:1 이상', edge === '#7E8592' && contrast(edge, '#FFFFFF') >= 3.0, [edge, Math.round(contrast(edge, '#FFFFFF') * 100) / 100]);
  ok('D3 표면(#F7F8FA) 위에서도 3:1 이상', contrast(edge, '#F7F8FA') >= 3.0, Math.round(contrast(edge, '#F7F8FA') * 100) / 100);
  ok('D4 체크리스트 체크박스 테두리가 이 토큰을 쓴다', /\.check input\[type="checkbox"\]\{[^}]*border:1\.5px solid var\(--v7-line-check\)/.test(STYLE));
  ok('D5 옛 저대비 값(#C9D2DE)은 토큰에 남지 않았다', !/--v7-line-check:#C9D2DE/.test(STYLE));

  /* ── E. 예약 1단계 날짜 칩 줄 페이드 ──────────────────────────── */
  ok('E1 .d3-dates.can-r 페이드 규칙', /\.d3-dates\.can-r\{-webkit-mask-image:var\(--mask-r\);mask-image:var\(--mask-r\)\}/.test(STYLE));
  ok('E2 .d3-dates.can-l.can-r 양쪽 페이드 규칙', /\.d3-dates\.can-l\.can-r\{-webkit-mask-image:var\(--mask-lr\);mask-image:var\(--mask-lr\)\}/.test(STYLE));
  ok('E3 가로 스크롤 감시 목록에 #bookDates·.sum95 포함(HSCROLL_ALL)', /var HSCROLL_ALL = HSCROLL \+ ',#bookDates,\.sum95';/.test(HTML));
  ok('E4 hsAll 이 HSCROLL_ALL 을 잰다', /var list = D\.querySelectorAll\(HSCROLL_ALL\);/.test(HTML));
  ok('E5 스크롤 이벤트도 HSCROLL_ALL 로 동기화', /t\.matches\(HSCROLL_ALL\)\) raf\(function \(\) \{ hsSync\(t\); \}\)/.test(HTML));
  ok('E6 기존 HSCROLL 선언은 그대로(다른 칩 줄 회귀 없음)', /var HSCROLL = '\.chips,\.dates,\.week-chips,\.quick-chips,#teacherFilters';/.test(HTML));

  /* ── F. 선생님 상세 — 예약 가능 시간 카드 라벨 ────────────────── */
  ok('F1 날짜 라벨 중복 제거 코드(오늘만 요일을 뒤에 붙인다)',
    /out\.push\(\{ iso: iso, time: hhmm, label: \(i === 0 \? '오늘' : TtFmt\.dateShort\(iso\)\), day: \(i === 0 \? day94\(iso\) : ''\) \}\);/.test(HTML));
  const T = await boot({});
  const t = bootedLogin(T.window, T.doc, 'customer');
  t.click(t.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]'));
  await sleep(700);
  const card = t.$('#teacherList .teacher [data-teacher-open]') || t.$('#teacherList .teacher');
  ok('F2 선생님 카드가 있다', !!card);
  t.click(card);
  await sleep(500);
  const slotBtns = t.$$('#teacherSlots94 [data-book-slot]');
  const slotTexts = slotBtns.map((b) => b.textContent.replace(/\s+/g, ' ').trim());
  const headTexts = slotBtns.map((b) => (b.querySelector('b') || {}).textContent || '');
  ok('F3 예약 가능 시간 카드 1~3개', slotBtns.length >= 1 && slotBtns.length <= 3, slotBtns.length);
  ok('F4 요일이 두 번 붙지 않는다  e.g. 12.21 (월) (월)', !slotTexts.some((s) => /\([월화수목금토일]\)\s*\([월화수목금토일]\)/.test(s)), slotTexts);
  ok('F5 날짜 라벨은 "오늘 (요일)" 또는 "M.D (요일)" 꼴', headTexts.length > 0 && headTexts.every((s) => /^오늘 \([월화수목금토일]\)$/.test(s) || /^\d{1,2}\.\d{2} \([월화수목금토일]\)$/.test(s)), headTexts);
  ok('F6 시간·60분 줄은 그대로', slotTexts.every((s) => /· 60분$/.test(s)), slotTexts);
  ok('F7 카드를 누르면 예약 준비 훅은 그대로(data-book-slot = 날짜|시간)', slotBtns.every((b) => /^\d{4}-\d{2}-\d{2}\|\d{2}:\d{2}$/.test(b.getAttribute('data-book-slot') || '')));
  T.dom.window.close();

  /* ── G. 정책 불변 ────────────────────────────────────────────── */
  ok('G1 회당 90,000원·10회권 900,000원·보호자 5% 45,000P 그대로',
    /90,000원/.test(HTML) && /900,000원/.test(HTML) && /45,000P/.test(HTML));
  ok('G2 환불 정책(24시간 전 100% / 이내 50%)·dry_run 그대로', /24시간 전/.test(HTML) && /100%/.test(HTML) && /50%/.test(HTML) && /dry_run/.test(HTML));
  ok('G3 단일 파일 구조(템플릿 → index.html) 그대로', fs.existsSync(path.join(__dirname, '..', 'src', 'app.template.html')) && fs.existsSync(path.join(__dirname, '..', 'index.html')));

  console.log('\n=== v146 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
})().catch((e) => { console.error(e); process.exit(1); });
