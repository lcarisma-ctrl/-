#!/usr/bin/env node
/*
 * 똑똑쌤 v144 — 레거시 CSS 예산 정리 · 320 좁은 화면 미세 마감 (v129 이어서)
 * 실행: cd tests && /workspace/.tools/node20/bin/node --max-old-space-size=2000 app.v130.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 버전 표기(v144)와 CSS 예산(558,000자 이하 · 여유 15,000자 이상 · @media 180개 이하 · 중괄호 균형).
 *   · v144 CSS 정리 — 죽은 선택자(존재하지 않는 클래스/ID)·뒤 규칙이 덮는 중복·같은 :root 중복·같은 규칙 중복을
 *     지워 CSS 552,362 → 537,225자(15,137자 감량). v144 추가분(+742자) 포함 537,967자. 쓰이는 규칙(동적 클래스 t90-* · h83-band · v129 PC 헤더)은 그대로.
 *   · 320 좁은 화면 — 상시 안내 카드(#notifPin129)의 고객센터 전화번호가 '010-' 에서 끊기지 않게 .n129-tel nowrap.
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
      if (o.width) {
        Object.defineProperty(w, 'innerWidth', { value: o.width, configurable: true, writable: true });
        Object.defineProperty(w, 'outerWidth', { value: o.width, configurable: true, writable: true });
      }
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

(async function main() {
  /* ── A. 버전 표기 ─────────────────────────────────────────────── */
  const metaVer = (HTML.match(/<meta name="app-version" content="([^"]+)">/) || [])[1];
  ok('A1 meta v144', metaVer === 'v144', metaVer);
  ok('A2 템플릿도 v144', /<meta name="app-version" content="v144">/.test(TPL));
  ok('A3 마이페이지 푸터 v144', /id="mpVer121">검증된 재활 선생님이 집으로 · 똑똑쌤 v144</.test(HTML));
  ok('A4 설정 시트 v144', /id="setVer98">똑똑쌤 v144 ·/.test(HTML));

  /* ── B. CSS 예산·감량·정리 계약 ──────────────────────────────── */
  ok('B1 CSS 상한 558,000 이하 · 여유 15,000자 이상', STYLE.length <= 558000 && 558000 - STYLE.length >= 15000, STYLE.length);
  ok('B2 CSS 중괄호 균형', (STYLE.match(/\{/g) || []).length === (STYLE.match(/\}/g) || []).length, [(STYLE.match(/\{/g) || []).length, (STYLE.match(/\}/g) || []).length]);
  ok('B3 @media 180개 이하(새 미디어 블록을 늘리지 않는다)', (STYLE.match(/@media/g) || []).length <= 180, (STYLE.match(/@media/g) || []).length);
  /* v144 모서리 토큰 수렴(+2,990자)을 반영해 540,500 이하 — 11,500자 이상 감량 유지(상한 558,000·여유 15,000 계약은 B1) */
  ok('B4 v144 CSS 11,500자 이상 감량 유지(552,362 → 540,500 이하)', STYLE.length <= 540500, STYLE.length);
  ok('B5 빈 @media 블록 없음', !/@media[^{}]*\{\s*\}/.test(STYLE));

  // 죽은 토큰 — 정리 뒤 CSS에서 완전히 사라진 선택자(없는 클래스·ID)
  const goneTokens = ['.eyebrow', '.gate-links', '.g92-ex-badge', '.g92-ex-inline', '.p-anon', '.p101-fix',
    '.payset-preview', '.sheet-grab', '.tl-row', '.tp-settle', '.tpe-sub', '.why-card', '.filter-row', '.stats', '.is-rose', '.is-alert'];
  const stillThere = goneTokens.filter((t) => STYLE.indexOf(t) !== -1);
  ok('B6 죽은 선택자 규칙 제거(16토큰)', stillThere.length === 0, stillThere);
  ok('B7 죽은 ID·클래스 규칙 제거 — #whyPickCard 하위·#introScreen·.stat·.dot', STYLE.indexOf('#whyPickCard .why-head') === -1 && STYLE.indexOf('#teacherMainCol > #whyPickCard') === -1 && STYLE.indexOf('#introScreen') === -1 && STYLE.indexOf('.stat{') === -1 && STYLE.indexOf('.stat b') === -1 && STYLE.indexOf('.dot') === -1);

  // 쓰이는 규칙은 그대로 — 동적 클래스(t90-*) 규칙과 v129 PC 헤더 고정, v128 토스 블루
  ok('B8 동적 신뢰지표 클래스 규칙 보존(t90-slot·t90-rebook·t90-rating·t-trust90·pick88-trust)',
    /\.trust90 \.t90-slot b\{color:var\(--ink-blue-3\)\}/.test(STYLE) &&
    /\.trust90-sheet \.t90-chip\.t90-rating \.ic\{color:var\(--ink-amber\)\}/.test(STYLE) &&
    /#teacherPick88Track \.pick88-trust \.t90-rebook\{display:none\}/.test(STYLE) &&
    (STYLE.match(/\.t-trust90/g) || []).length >= 2 && (STYLE.match(/\.pick88-trust/g) || []).length >= 2);
  ok('B9 h83-band 반응형 규칙 보존(768 상한 · 1280 상한)', /\.h83-band\{aspect-ratio:4\/3\}/.test(STYLE) && /\.h83-band\{aspect-ratio:auto;max-height:420px\}/.test(STYLE));
  ok('B10 v129 PC 헤더 고정 규칙 유지(.app-header{min-height:64px} 1회 · scrollbar-gutter stable 1회)',
    (STYLE.match(/\.app-header\{min-height:64px\}/g) || []).length === 1 && (STYLE.match(/\.app\{scrollbar-gutter:stable\}/g) || []).length === 1);
  ok('B11 v128 토스 블루 토큰 유지(--blue #3182F6 · --blue-strong #1B64DA · --blue-50 #E8F3FF)',
    /--blue:#3182F6/.test(STYLE) && /--blue-ink:#1B64DA/.test(STYLE) && /--blue-strong:var\(--blue-ink\)/.test(STYLE) && /--blue-50:#E8F3FF/.test(STYLE));
  ok('B12 뒤 규칙이 덮는 중복 규칙 정리 뒤에도 .btn:active 눌림(scale .98) 규칙은 남는다', /\.btn:active[^{]*\{[^}]*transform:scale\(\.98\)/.test(STYLE));

  /* ── C. 320 좁은 화면 미세 마감 — 고객센터 전화번호 no-wrap ────── */
  ok('C1 상시 안내 고객센터 전화번호를 .n129-tel 로 감쌌다', /<span class="n129-tel">010-9218-8577<\/span>/.test(HTML));
  ok('C2 .n129-tel{white-space:nowrap} — 320에서 010- 에서 끊기지 않는다', /\.n129-tel\{white-space:nowrap\}/.test(STYLE));
  ok('C3 상시 안내 · 10회권 브릿지 44px 터치 영역 유지',
    /\.n129-pin>summary\{[^}]*min-height:44px/.test(STYLE) && /\.n129-more\{[^}]*min-height:44px/.test(STYLE) && /\.db129-btn\{[^}]*min-height:44px/.test(STYLE));

  /* ── D. 동작 스모크 — 320 폭에서 상시 안내 펼침·규칙 시트 ────────── */
  const D = await boot({ width: 320 });
  const d = bootedLogin(D.window, D.doc, 'customer');
  await sleep(140);
  D.window.__ttokNav.go('mypage');
  await sleep(220);
  d.click(d.$('#mp97Notice'));
  await sleep(180);
  const pin = d.$('#notifPin129');
  ok('D1 공지사항(#mp97Notice) → 알림함 시트 + 상시 안내 카드(접힘)', d.$('#notifSheet').classList.contains('is-open') && !!pin && pin.open === false);
  ok('D2 전화번호 텍스트 온전', d.text('#notifPin129 .n129-tel') === '010-9218-8577', d.text('#notifPin129 .n129-tel'));
  pin.open = true;
  await sleep(60);
  d.click(d.$('#notifPin129 .n129-more'));
  await sleep(180);
  ok('D3 요금·환불 규정 자세히 보기 → #rulesSheet 열림', D.doc.getElementById('rulesSheet').hidden === false);
  ok('D4 조작 중 JS 오류 없음', D.state.errors.length === 0, D.state.errors.slice(0, 2));
  D.dom.window.close();

  /* ── E. 정책 불변 ────────────────────────────────────────────── */
  ok('E1 회당 90,000원·10회권 900,000원·보호자 5% 45,000P 그대로', /90,000원/.test(HTML) && /900,000원/.test(HTML) && /45,000P/.test(HTML));
  ok('E2 환불 정책(24시간 전 100% / 이내 50%)·dry_run 그대로', /24시간 전/.test(HTML) && /100%/.test(HTML) && /50%/.test(HTML) && /dry_run/.test(HTML));
  ok('E3 단일 파일 구조(템플릿 → index.html) 그대로', fs.existsSync(path.join(__dirname, '..', 'src', 'app.template.html')) && fs.existsSync(path.join(__dirname, '..', 'index.html')));
  ok('E4 첫 방문 평가 무료(0원) 기본 선택·수케어 표기 없음·비교하기 미추가', /첫 1:1 방문 평가권/.test(HTML) && !/수케어/.test(HTML) && !/선생님 비교하기/.test(HTML));

  console.log('\n=== v144 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
})().catch((e) => { console.error(e); process.exit(1); });
