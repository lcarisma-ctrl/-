#!/usr/bin/env node
/*
 * 똑똑쌤 v154 — 중복 정리·선생님/관리자 마감 (v126 이어서)
 * 실행: cd tests && node --max-old-space-size=2000 app.v127.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 버전 표기(v148)와 CSS 예산(558,000자 이하, @media 190개 이하, 중괄호 균형).
 *   · 내 정보 하단 링크 줄: 중복이던 '고객센터'(#mp97Cs)를 걷어내고 '공지사항'(#mp97Notice)으로 바꿨다.
 *     고객센터는 위 '고객센터 · 문의' 카드(#mpCsRow101) 하나로만 열고, 공지사항은 알림함(#notifSheet)을 연다.
 *   · PC(1280) 내 정보: 다른 탭처럼 상단 똑똑쌤 워드마크 헤더(#appHeader)를 보인다(390은 그대로 숨김).
 *   · 예약 화면: 헤더 '+' 버튼(#bookNew101)이 하단 CTA(#bookCta101)와 같은 예약 시트를 열던 중복을 걷어냈다.
 *   · 선생님 홈 요약 카드(.sum95) 가로 스크롤: 넘칠 때 오른쪽 페이드(can-r) — HSCROLL_ALL 에 .sum95 포함.
 *   · 선생님 내 정보 접기(n=0) 문구: '2건 더 보기 (전체 2건)' → '2건 보기' (같은 수가 두 번 겹치지 않음).
 *   · 관리자 390 탭바: 활성 탭이 다른 역할처럼 파란 글자 + 파란 아이콘 칩(캡슐을 깨는 파란 사각형 제거).
 *   · 관리자 1280: 히어로(운영 콘솔 제목)가 본문(.a104-first)과 같은 1080 폭·24px 안쪽으로 정렬된다.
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
      if (o.devtools) w.__TT_DEVTOOLS__ = true;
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
  ok('A1 meta v148', metaVer === 'v156', metaVer);
  ok('A2 템플릿도 v147', /<meta name="app-version" content="v156">/.test(TPL));
  ok('A3 마이페이지 푸터 v147', /id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v156</.test(HTML));
  ok('A4 설정 시트 v147', /id="setVer98">똑똑쌤 v156 ·/.test(HTML));

  /* ── B. CSS 예산·정적 계약 ────────────────────────────────────── */
  ok('B1 CSS 상한 558,000 이하 · 여유 5,000자 이상', STYLE.length <= 558000 && 558000 - STYLE.length >= 5000, STYLE.length);
  ok('B2 CSS 중괄호 균형', (STYLE.match(/\{/g) || []).length === (STYLE.match(/\}/g) || []).length);
  ok('B3 @media 190개 이하', (STYLE.match(/@media/g) || []).length <= 190, (STYLE.match(/@media/g) || []).length);

  /* ── C. 내 정보 하단 링크 줄 — 중복 고객센터 → 공지사항 ─────────── */
  ok('C1 하단에 중복 고객센터(#mp97Cs)는 없다', !/id="mp97Cs"/.test(HTML) && !/mp97Cs/.test(HTML));
  ok('C2 하단 첫 링크는 공지사항(#mp97Notice)', /<button type="button" id="mp97Notice">공지사항<\/button>/.test(HTML));
  ok('C3 링크 줄 aria-label 도 공지사항·이용 가이드·자주 묻는 질문·약관',
    /<nav class="mp97-links mp100-links" aria-label="공지사항·이용 가이드·자주 묻는 질문·약관">/.test(HTML));
  ok('C4 공지사항 링크는 알림함(#mpNotifRow)을 연다',
    /if \(t\.closest\('#mp97Notice'\)\) \{ e\.preventDefault\(\); try \{ \$\('#mpNotifRow'\)\.click\(\); \} catch \(er\) \{\} return; \}/.test(HTML));
  ok('C5 고객센터는 카드(#mpCsRow101) 한 곳으로만 연다',
    /if \(t\.closest\('#mpCsRow101'\)\) \{ e\.preventDefault\(\); csFromGate144 = false; syncCsBack144\(\); try \{ showTab\('cs'\);/.test(HTML) &&
    !/t\.closest\('#mp97Cs'\)/.test(HTML));

  const C = await boot({ width: 390 });
  const c = bootedLogin(C.window, C.doc, 'customer');
  await sleep(120);
  C.window.__ttokNav.go('mypage');
  await sleep(200);
  const linkBtns = c.$$('#screen-mypage .mp100-links button');
  const linkTexts = linkBtns.map((b) => c.text(b));
  ok('C6 하단 링크 4개·구분점 3개', linkBtns.length === 4 && linkTexts.join('|') === '공지사항|이용 가이드|자주 묻는 질문|약관' &&
    c.$('#screen-mypage .mp100-links').querySelectorAll('span[aria-hidden]').length === 3, linkTexts);
  c.click(c.$('#mp97Notice'));
  await sleep(160);
  const nSheet = c.$('#notifSheet');
  ok('C7 공지사항을 누르면 알림함 시트가 열린다', !!nSheet && nSheet.classList.contains('is-open') && c.text('#notifTitle') === '알림함',
    nSheet && nSheet.className);
  c.click(c.$('[data-notif-close]'));
  await sleep(80);
  c.click(c.$('#mpCsRow101'));
  await sleep(160);
  ok('C8 고객센터 카드를 누르면 고객센터 화면(#screen-cs101)이 열린다', c.$('#screen-cs101').classList.contains('is-active'));
  ok('C9 조작 중 JS 오류 없음', C.state.errors.length === 0, C.state.errors.slice(0, 2));
  C.dom.window.close();

  /* ── D. PC 내 정보 상단 헤더 일관성 ──────────────────────────── */
  ok('D1 ≥1024 에서 내 정보도 헤더를 보인다(body.on-mypage #appHeader display:flex!important)',
    /@media \(min-width:1024px\)\{[^{}]{0,140}body\.on-mypage #appHeader\{display:flex!important\}/.test(STYLE));
  ok('D2 390(좁은 화면)은 프로필 카드가 머리라 헤더를 그대로 숨긴다',
    /body\.on-mypage #appHeader\{display:none!important\}/.test(STYLE));
  ok('D3 다른 탭 헤더와 같은 워드마크 구조(.ah-brand)는 그대로', /<div class="ah-brand">/.test(HTML) && /class="brand-name">똑똑쌤</.test(HTML));

  /* ── E. 예약 화면 중복 '+' 버튼 정리 ─────────────────────────── */
  ok('E1 예약 헤더의 + 버튼(#bookNew101)은 걷어냈다', !/id="bookNew101"/.test(HTML) && !/aria-label="새 예약"/.test(HTML));
  ok('E2 쓰이지 않게 된 .b101-new CSS 도 정리했다', !/\.b101-new/.test(STYLE));
  ok('E3 하단 고정 CTA(#bookCta101 방문 예약하기)는 그대로', /<button class="btn btn-navy" type="button" id="bookCta101">방문 예약하기<\/button>/.test(HTML));
  ok('E4 옛 마크업 호환 핸들러 분기는 남아 있다', /t\.closest\('#bookCta101'\) \|\| t\.closest\('#bookNew101'\) \|\| t\.closest\('#bookDayCta101'\)/.test(HTML));

  const E = await boot({ width: 390, devtools: true }); /* v155 · 예약·결제 게이트 — devtools 검증 모드 */
  const e = bootedLogin(E.window, E.doc, 'customer');
  await sleep(120);
  E.window.__ttokNav.go('booking');
  await sleep(160);
  ok('E5 예약 화면에 예약을 여는 컨트롤은 CTA 하나', e.$('#screen-booking .b101-new') === null && !!e.$('#bookCta101') &&
    e.$$('#screen-booking button').filter((b) => /예약하기/.test(b.textContent)).length === 1);
  e.click(e.$('#bookCta101'));
  await sleep(200);
  const bSheet = e.$('#bookSheet101');
  ok('E6 CTA 를 누르면 예약 단계 시트가 열린다', !!bSheet && bSheet.classList.contains('is-open'), bSheet && bSheet.className);
  E.dom.window.close();

  /* ── F. 선생님 홈 요약 카드 가로 스크롤 — 오른쪽 페이드 ───────── */
  ok('F1 .sum95.can-r 페이드 규칙', /\.sum95\.can-r\{-webkit-mask-image:var\(--mask-r\);mask-image:var\(--mask-r\)\}/.test(STYLE));
  ok('F2 .sum95.can-l.can-r 양쪽 페이드 규칙', /\.sum95\.can-l\.can-r\{-webkit-mask-image:var\(--mask-lr\);mask-image:var\(--mask-lr\)\}/.test(STYLE));
  ok('F3 가로 스크롤 감시 목록(HSCROLL_ALL)에 .sum95 포함', /var HSCROLL_ALL = HSCROLL \+ ',#bookDates,\.sum95';/.test(HTML));
  ok('F4 기존 HSCROLL 선언은 그대로', /var HSCROLL = '\.chips,\.dates,\.week-chips,\.quick-chips,#teacherFilters';/.test(HTML));

  const F = await boot({ width: 390 });
  const f = bootedLogin(F.window, F.doc, 'therapist');
  await sleep(120);
  F.window.__ttokNav.go('tp-home');
  await sleep(420);
  const sum = f.$('#tpMini91 .sum95');
  ok('F5 선생님 홈 요약 레일(.sum95)이 그려진다', !!sum && f.$$('#tpMini91 .sum95-c').length >= 2,
    sum ? f.$$('#tpMini91 .sum95-c').length : null);
  if (sum) {
    Object.defineProperty(sum, 'scrollWidth', { value: 827, configurable: true });
    Object.defineProperty(sum, 'clientWidth', { value: 326, configurable: true });
    sum.dispatchEvent(new F.window.Event('scroll', { bubbles: true }));
    await sleep(90);
    ok('F6 넘칠 때 can-r 페이드가 켜진다', sum.classList.contains('can-r') && !sum.classList.contains('can-l'), sum.className);
    Object.defineProperty(sum, 'scrollLeft', { value: 0, configurable: true });
    sum.classList.remove('can-r');
  }
  ok('F7 선생님 홈 조작 중 JS 오류 없음', F.state.errors.length === 0, F.state.errors.slice(0, 2));

  /* ── G. 선생님 내 정보 접기 문구 — 수 두 번 겹침 제거 ─────────── */
  F.window.__ttokNav.go('tp-mypage');
  await sleep(520);
  const tailBtn = f.$('[data-f106-more="t-tail"]');
  ok('G1 정산 내역·활동 지역 접기 버튼이 있다', !!tailBtn && tailBtn.offsetParent !== null || !!tailBtn);
  ok('G2 n=0 이면 \"2건 보기\"로 적는다(더 보기 (전체 2건) 없음)',
    !!tailBtn && c_text(tailBtn) === '정산 내역·활동 지역 2건 보기' && !/더 보기/.test(c_text(tailBtn)), tailBtn && c_text(tailBtn));
  ok('G3 aria-label 도 같은 문구', !!tailBtn && tailBtn.getAttribute('aria-label') === '정산 내역·활동 지역 2건 보기',
    tailBtn && tailBtn.getAttribute('aria-label'));
  const statBtn = f.$('[data-f106-more="t-status"]');
  ok('G4 나머지 접기 버튼 문구는 그대로(심사 항목 3건 더 보기 (전체 5건))',
    !!statBtn && c_text(statBtn) === '심사 항목 3건 더 보기 (전체 5건)', statBtn && c_text(statBtn));
  ok('G5 접기 코드가 n=0 을 따로 처리한다', /var allHidden = f\.n === 0;/.test(HTML));
  if (tailBtn) {
    f.click(tailBtn);
    await sleep(120);
    ok('G6 누르면 펼쳐져 \"정산 내역·활동 지역 접기\"로 바뀐다', c_text(tailBtn) === '정산 내역·활동 지역 접기', c_text(tailBtn));
  }
  F.dom.window.close();

  /* ── H. 관리자 390 탭바 — 활성 탭이 캡슐을 깨지 않는다 ─────────── */
  ok('H1 ≤1023 활성 탭 규칙에 관리자(#adminSeg88>button)도 포함',
    /@media \(max-width:1023px\)\{nav\.tabbar\[data-mode\] \.tabbtn\.is-active,nav\.tabbar\[data-mode\] \.tabbtn\[aria-selected="true"\],nav\.tabbar\[data-mode\] \.tabbtn\.is-on,#adminSeg88>button\.is-on,#adminSeg88>button\[aria-selected="true"\]\{background:none!important;color:var\(--blue-strong\)!important;box-shadow:none!important;\}/.test(STYLE));
  ok('H2 PC(≥1024) 관리자 활성 탭은 파란 알약 그대로',
    /#adminSeg88>button\.is-on,#adminSeg88>button\[aria-selected="true"\]\{background:var\(--blue-strong\)!important;color:#fff!important;font-weight:800!important;\}/.test(STYLE));
  ok('H3 관리자 탭바 구조(5탭·data-mode=admin)는 그대로',
    /<nav class="tabbar tabbar94 a104-nav" id="adminSeg88" data-mode="admin"/.test(HTML));

  /* ── I. 관리자 1280 정렬 — 히어로를 본문과 같은 1080 폭으로 ───── */
  ok('I1 ≥900 히어로가 1080 폭·가운데·24px 안쪽으로 정렬',
    /@media\(min-width:900px\)\{ #screen-admin \.admin-hero\.a104-hero\{max-width:1080px;margin-left:auto;margin-right:auto;padding-left:24px;padding-right:24px\} \.a104-first\{max-width:1080px;margin:0 auto;padding:8px 24px 16px\}/.test(STYLE));
  ok('I2 390 기본 히어로 여백은 그대로(14px 20px 6px)',
    /#screen-admin \.admin-hero\.a104-hero\{padding:14px 20px 6px;background:var\(--bg\);box-shadow:none;border:0;border-radius:0\}/.test(HTML));
  ok('I3 히어로 위쪽 여백(margin-top)은 건드리지 않는다',
    !/#screen-admin \.admin-hero\.a104-hero\{max-width:1080px;margin:0 auto/.test(STYLE));

  /* ── J. 정책 불변 ────────────────────────────────────────────── */
  ok('J1 회당 90,000원·10회권 900,000원·보호자 5% 45,000P 그대로',
    /90,000원/.test(HTML) && /900,000원/.test(HTML) && /45,000P/.test(HTML));
  ok('J2 환불 정책(24시간 전 100% / 이내 50%)·dry_run 그대로', /24시간 전/.test(HTML) && /100%/.test(HTML) && /50%/.test(HTML) && /dry_run/.test(HTML));
  ok('J3 단일 파일 구조(템플릿 → index.html) 그대로', fs.existsSync(path.join(__dirname, '..', 'src', 'app.template.html')) && fs.existsSync(path.join(__dirname, '..', 'index.html')));
  ok('J4 첫 방문 평가 무료(0원) 기본 선택 문구 그대로', /첫 1:1 방문 평가권/.test(HTML) && /무료로 예약 완료/.test(HTML));

  console.log('\n=== v147 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
})().catch((e) => { console.error(e); process.exit(1); });

function c_text(el) {
  return ((el && el.textContent) || '').replace(/\s+/g, ' ').trim();
}
