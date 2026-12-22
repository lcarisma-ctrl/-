#!/usr/bin/env node
/*
 * 똑똑쌤 v154 — PC 헤더 흔들림 0 · 공지사항 상시 안내 카드 · 무료 평가 완료 10회권 브릿지 (v128 이어서)
 * 실행: cd tests && /workspace/.tools/node20/bin/node --max-old-space-size=2000 app.v129.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 버전 표기(v148)와 CSS 예산(558,000자 이하 · 여유 5,000자 이상, @media 190개 이하, 중괄호 균형).
 *   · PC(1024+) #appHeader 높이 고정 — 홈(64) ↔ 다른 탭(60) 높이 차 4px 를 없앤다:
 *     .app-header{min-height:64px} · .ah-brand{min-height:48px} · .app{scrollbar-gutter:stable}
 *     이 마지막 1024 미디어 블록(post-nav109) 안에 있어야 한다(@media 개수는 늘리지 않는다).
 *   · 공지사항 시트(#notifSheet, #mp97Notice·#setNotice98) 맨 위 [상시 안내] 카드:
 *     취소·환불(방문 24시간 전 100% / 이내 50%) · 첫 방문 평가 무료 · 비의료 방문 운동 · 고객센터(평일·토 09:00~19:00)
 *     접힌 details + 펼치기 + 요금·환불 규정 상세 링크(data-open-rules → #rulesSheet). 시트를 열 때마다 접힘.
 *   · 무료 평가(0원) 예약 완료(#bookingDone)에만 10회권 안내 브릿지(#doneBridge129):
 *     '평가 받아보신 뒤 원하시면 10회권(900,000원 · 5% 45,000P 적립)으로 이어갈 수 있어요' + 요금 안내 보기(data-go="product").
 *     유료 회차권 예약 완료·위저드 초기화에서는 숨김(강제 결제 유도 없음).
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
  const fire = (el, type) => { if (el) el.dispatchEvent(new w.Event(type, { bubbles: true })); };
  const setVal = (el, v) => { if (!el) return; el.value = v; fire(el, 'input'); fire(el, 'change'); };
  const setSel = (el, v) => { if (!el) return; el.value = v; fire(el, 'change'); };
  const setCheck = (el, v) => { if (!el) return; el.checked = !!v; fire(el, 'change'); };
  const text = (s) => (((typeof s === 'string' ? $(s) : s) || {}).textContent || '').replace(/\s+/g, ' ').trim();
  return { $, $$, click, fire, setVal, setSel, setCheck, text };
}
function bootedLogin(w, doc, role) {
  const h = helpers(w, doc);
  const btn = doc.querySelector('[data-login="' + (role || 'customer') + '"]');
  if (btn) h.click(btn);
  return h;
}
async function fillToStep3(h) {
  await sleep(120);
  h.setSel(h.$('#bookProvince'), '서울');
  await sleep(50);
  h.setSel(h.$('#bookDistrict'), '강남구');
  h.setVal(h.$('#bookAddress'), '대치동 123-4, 101동 1203호');
  const sym = h.$('#bookSyms .pick') || h.$('#bookSyms [data-val]');
  if (sym) h.click(sym);
  await sleep(50);
  h.click(h.$('#bookDates .date-chip'));
  await sleep(50);
  const slot = h.$$('#bookSlots .slot').filter((b) => !b.disabled)[0];
  if (slot) h.click(slot);
  await sleep(50);
  h.click(h.$('#bookNextFoot103'));
  await sleep(130);
  h.click(h.$('#bookNextFoot103'));
  await sleep(160);
}
function ensureConsent(h, w) {
  const api = w.__ttokttokConsent;
  if (!api || api.satisfied().ok) return true;
  api.open();
  ['scope', 'emergency', 'cancel'].forEach((k) => {
    const c = h.$('#consentChk-' + k);
    if (c) { c.checked = true; h.fire(c, 'change'); }
  });
  const res = api.agree();
  return !!(res && res.ok);
}
function preparePay(h, w) {
  h.setVal(h.$('#bookName'), '김하늘');
  h.setVal(h.$('#bookPhone'), '01012345678');
  ensureConsent(h, w);
  h.setCheck(h.$('#bookAgree'), true);
}

(async function main() {
  /* ── A. 버전 표기 ─────────────────────────────────────────────── */
  const metaVer = (HTML.match(/<meta name="app-version" content="([^"]+)">/) || [])[1];
  ok('A1 meta v148', metaVer === 'v158', metaVer);
  ok('A2 템플릿도 v147', /<meta name="app-version" content="v158">/.test(TPL));
  ok('A3 마이페이지 푸터 v147', /id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v158</.test(HTML));
  ok('A4 설정 시트 v147', /id="setVer98">똑똑쌤 v158 ·/.test(HTML));

  /* ── B. CSS 예산·정적 계약 ────────────────────────────────────── */
  ok('B1 CSS 상한 558,000 이하 · 여유 5,000자 이상', STYLE.length <= 558000 && 558000 - STYLE.length >= 5000, STYLE.length);
  ok('B2 CSS 중괄호 균형', (STYLE.match(/\{/g) || []).length === (STYLE.match(/\}/g) || []).length);
  ok('B3 @media 190개 이하(새 미디어 블록을 늘리지 않는다)', (STYLE.match(/@media/g) || []).length <= 190, (STYLE.match(/@media/g) || []).length);

  /* ── C. PC 헤더 높이 고정 — 홈 64 ↔ 다른 탭 60 차이 제거 ──────── */
  const v127Block = (function () {
    const k = STYLE.indexOf('@media (min-width:1024px){/* v127');
    if (k < 0) return '';
    let d = 0, p = k;
    for (; p < STYLE.length; p++) {
      if (STYLE[p] === '{') d++;
      else if (STYLE[p] === '}') { d--; if (d === 0) break; }
    }
    return STYLE.slice(k, p + 1);
  })();
  const lateHeaderRule = STYLE.indexOf('.app-header{ padding:8px 16px;min-height:60px');
  ok('C1 PC 헤더 고정 규칙은 마지막 1024 블록(post-nav109·v127 블록) 안에 있다',
    v127Block.length > 1000 && /\.app\{scrollbar-gutter:stable\}/.test(v127Block) &&
    /\.app-header\{min-height:64px\}/.test(v127Block) && /\.ah-brand\{min-height:48px\}/.test(v127Block));
  ok('C2 헤더 고정 규칙이 min-height:60px 규칙 뒤에 온다(늘 이긴다)', lateHeaderRule > 0 && STYLE.indexOf('.app-header{min-height:64px}') > lateHeaderRule,
    [lateHeaderRule, STYLE.indexOf('.app-header{min-height:64px}')]);
  ok('C3 스크롤바 자리 고정은 데스크톱 1024+ 에만 넣는다(390 은 그대로)', (STYLE.slice(0, STYLE.indexOf('@media')).match(/scrollbar-gutter/g) || []).length === 0 &&
    (STYLE.match(/scrollbar-gutter:stable/g) || []).length === 1, (STYLE.match(/scrollbar-gutter:stable/g) || []).length);
  ok('C4 .ah-brand 최소 높이 48px + 헤더 안쪽 8+8 = 64px (홈 .ah-home 48px 와 같다)',
    /\.ah-home\{display:none;align-items:center;justify-content:space-between;gap:10px;width:100%;padding:2px 0\}/.test(STYLE) &&
    /\.ah-brand\{min-height:48px\}/.test(v127Block));
  ok('C5 헤더 고정 규칙이 한 번만 선언된다', (STYLE.match(/\.app-header\{min-height:64px\}/g) || []).length === 1 &&
    (STYLE.match(/\.ah-brand\{min-height:48px\}/g) || []).length === 1);

  /* ── D. 공지사항 시트 맨 위 [상시 안내] 카드 ──────────────────── */
  const sheetHtml = HTML.slice(HTML.indexOf('id="notifSheet"'), HTML.indexOf('id="notifPreviewSheet"'));
  ok('D1 #notifSheet 안에 접힌 details #notifPin129 가 있다',
    /<details class="n129-pin" id="notifPin129">/.test(sheetHtml) && !/<details class="n129-pin" id="notifPin129" open/.test(sheetHtml));
  ok('D2 시트 맨 위 — sheet-desc 다음, 필터 칩(#notifChips)·목록(#notifList)보다 먼저',
    sheetHtml.indexOf('id="notifPin129"') > sheetHtml.indexOf('class="sheet-desc"') &&
    sheetHtml.indexOf('id="notifPin129"') < sheetHtml.indexOf('id="notifChips"') &&
    sheetHtml.indexOf('id="notifPin129"') < sheetHtml.indexOf('id="notifList"'));
  ok('D3 요약 줄: 상시 안내 · 취소·환불 규정 · 첫 방문 평가 무료 안내 · 방문 24시간 전 100% · 이내 50% 환불',
    /<span class="n129-tag">상시 안내<\/span>/.test(sheetHtml) &&
    /<b>취소·환불 규정 · 첫 방문 평가 무료 안내<\/b>/.test(sheetHtml) &&
    /방문 24시간 전 100% · 이내 50% 환불/.test(sheetHtml));
  ok('D4 펼침 내용: 환불 24시간 전 100% / 이내 50% · 첫 방문 평가 무료 · 비의료 방문 운동 · 고객센터(평일·토 09:00~19:00 · 010-9218-8577)',
    /방문 24시간 전까지 100% 환불, 24시간 이내 50% 환불/.test(sheetHtml) &&
    /첫 1:1 방문 평가는 무료예요/.test(sheetHtml) &&
    /비의료 방문 운동 서비스/.test(sheetHtml) &&
    /평일·토 09:00~19:00 · (?:<span class="n129-tel">)?010-9218-8577/.test(sheetHtml));
  ok('D5 상세 링크: data-open-rules (요금·환불 규정 자세히 보기)', /<button class="n129-more" type="button" data-open-rules>요금·환불 규정 자세히 보기/.test(sheetHtml));
  ok('D6 CSS — 44px 터치 요약 줄 · 펼침 화살표 회전 · 본문 글자',
    /\.n129-pin>summary\{[^}]*min-height:44px/.test(STYLE) && /\.n129-pin\[open\] \.n129-chev\{transform:rotate\(180deg\)\}/.test(STYLE) &&
    /\.n129-more\{[^}]*min-height:44px/.test(STYLE));
  ok('D7 시트를 열 때마다 접힘으로 시작한다(openNotifSheet → p129.open = false)',
    /function openNotifSheet\(\) \{[\s\S]*?renderNotifs\(\); var p129 = \$\('#notifPin129'\); if \(p129\) p129\.open = false; openSheetEl\('#notifSheet'\);/.test(HTML));

  const D = await boot({ width: 390 });
  const d = bootedLogin(D.window, D.doc, 'customer');
  await sleep(140);
  D.window.__ttokNav.go('mypage');
  await sleep(220);
  d.click(d.$('#mp97Notice'));
  await sleep(180);
  const pin = d.$('#notifPin129');
  ok('D8 공지사항(#mp97Notice) → 알림함 시트 + 맨 위 상시 안내 카드',
    d.$('#notifSheet').classList.contains('is-open') && !!pin && pin.open === false &&
    d.text('#notifPin129').includes('취소·환불 규정 · 첫 방문 평가 무료 안내') &&
    d.$('#notifSheet .sheet-scroll').children[2] === pin);
  pin.open = true;
  d.click(d.$('#notifPin129 .n129-more'));
  await sleep(180);
  ok('D9 상세 링크 → 요금·이용 규칙(#rulesSheet) 시트가 열린다', D.doc.getElementById('rulesSheet').hidden === false && D.doc.body.classList.contains('rules-open'));
  d.click(d.$('#rulesClose'));
  await sleep(120);
  ok('D10 규칙 시트를 닫으면 알림함 시트가 그대로 남는다', D.doc.getElementById('rulesSheet').hidden === true && d.$('#notifSheet').classList.contains('is-open'));
  d.click(d.$('[data-notif-close]'));
  await sleep(100);
  d.click(d.$('#mpNotifRow'));
  await sleep(150);
  ok('D11 다시 열면 상시 안내는 접힌 상태', d.$('#notifPin129').open === false);
  ok('D12 조작 중 JS 오류 없음', D.state.errors.length === 0, D.state.errors.slice(0, 2));
  D.dom.window.close();

  /* ── E. 무료 평가 완료 — 10회권 안내 브릿지 ────────────────────── */
  const doneHtml = HTML.slice(HTML.indexOf('id="bookingDone"'), HTML.indexOf('id="bookTotalBar"'));
  ok('E1 #bookingDone 안에 숨김 브릿지 #doneBridge129 가 있다(기본 hidden)',
    /<div class="done-bridge129" id="doneBridge129" hidden>/.test(doneHtml));
  ok('E2 브릿지 위치: 요약·저장 확인(#doneSaved) 다음, 버튼 목록(.done-btns) 앞',
    doneHtml.indexOf('id="doneBridge129"') > doneHtml.indexOf('id="doneSaved"') &&
    doneHtml.indexOf('id="doneBridge129"') < doneHtml.indexOf('class="done-btns"'));
  ok('E3 문구: 평가 받아보신 뒤 원하시면 10회권(900,000원 · 5% 45,000P 적립)으로 이어갈 수 있어요',
    /평가 받아보신 뒤 원하시면 <b>10회권\(900,000원 · 5% 45,000P 적립\)<\/b>으로 이어갈 수 있어요\./.test(doneHtml));
  ok('E4 버튼: 요금 안내 보기 → data-go="product" (기존 상품 안내 화면)',
    /<button class="db129-btn" type="button" id="doneBridgeBtn129" data-go="product">요금 안내 보기/.test(doneHtml));
  ok('E5 강제 결제·자동 구매 없음 — 버튼은 요금 안내 이동 하나뿐',
    (doneHtml.match(/id="doneBridgeBtn129"/g) || []).length === 1 && !/data-pass|payBtn|결제하기/.test(doneHtml.slice(doneHtml.indexOf('id="doneBridge129"'), doneHtml.indexOf('class="done-btns"'))));
  ok('E6 무료 평가일 때만 보인다 — completeBooking ・ 회원가입 전(비회원) ・ 위저드 초기화 ・ 409 되돌림에서 숨김',
    /var bridge129 = \$\('#doneBridge129'\); if \(bridge129\) bridge129\.hidden = p\.id !== 'eval';/.test(HTML) &&
    /var g129 = \$\('#doneBridge129'\); if \(g129\) g129\.hidden = p\.id !== 'eval';/.test(HTML) &&
    /var b129 = \$\('#doneBridge129'\); if \(b129\) b129\.hidden = true;/.test(HTML) &&
    /var br129 = \$\('#doneBridge129'\); if \(br129\) br129\.hidden = true;/.test(HTML));
  ok('E7 CSS — 얇은 틴트 카드(토스 블루 틴트) · 44px 링크 버튼',
    /\.done-bridge129\{[^}]*background:var\(--blue-50\);border:1px solid var\(--blue-ring\)/.test(STYLE) &&
    /\.db129-btn\{[^}]*min-height:44px/.test(STYLE));

  const B = await boot({ width: 390, devtools: true, search: '?auth=demo&intro=0&skipTutorial=1&fresh=1' }); /* v155 · 예약·결제 게이트 — devtools 검증 모드 */
  const b = bootedLogin(B.window, B.doc, 'customer');
  await sleep(140);
  ok('E8 처음에는 브릿지 숨김', b.$('#doneBridge129').hidden === true);
  b.click(b.$('#bookCta101'));
  await sleep(180);
  await fillToStep3(b);
  const onPass = b.$('#passList .pass.is-on');
  ok('E9 3단계 기본 선택은 첫 방문 평가 무료(eval)', !!onPass && onPass.getAttribute('data-pass') === 'eval', onPass && onPass.getAttribute('data-pass'));
  preparePay(b, B.window);
  b.click(b.$('#payBtn'));
  await sleep(1300);
  ok('E10 무료 평가 예약 완료 + 브릿지 표시', b.$('#bookingDone').hidden === false && b.$('#doneBridge129').hidden === false);
  ok('E11 브릿지 문구·버튼이 완료 화면에 보인다',
    b.text('#doneBridge129').includes('10회권(900,000원 · 5% 45,000P 적립)') && b.text('#doneBridgeBtn129') === '요금 안내 보기');
  b.click(b.$('#doneBridgeBtn129'));
  await sleep(200);
  ok('E12 요금 안내 보기 → 상품 안내 화면 + 예약 시트 닫힘',
    b.$('#screen-product').classList.contains('is-active') && !b.$('#bookSheet101').classList.contains('is-open'));
  b.click(b.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]'));
  await sleep(200);
  ok('E13 예약 탭으로 돌아오면 위저드 초기화 + 브릿지 숨김', b.$('#bookingDone').hidden === true && b.$('#doneBridge129').hidden === true);
  ok('E14 조작 중 JS 오류 없음', B.state.errors.length === 0, B.state.errors.slice(0, 2));
  B.dom.window.close();
  ok('E15 선생님 시트 별점 줄: 점수(b)와 후기·재방문(span) 윗선을 맞춘다(헤더 4px 이동 뒤 8px 버킷이 갈리던 0.8px 어긋남 정리)', /\.sheet-head\.has-rate \.sheet-rating\{align-items:flex-start\}/.test(STYLE));

  /* ── F. 정책 불변 ────────────────────────────────────────────── */
  ok('F1 회당 90,000원·10회권 900,000원·보호자 5% 45,000P 그대로', /90,000원/.test(HTML) && /900,000원/.test(HTML) && /45,000P/.test(HTML));
  ok('F2 환불 정책(24시간 전 100% / 이내 50%)·dry_run 그대로', /24시간 전/.test(HTML) && /100%/.test(HTML) && /50%/.test(HTML) && /dry_run/.test(HTML));
  ok('F3 단일 파일 구조(템플릿 → index.html) 그대로', fs.existsSync(path.join(__dirname, '..', 'src', 'app.template.html')) && fs.existsSync(path.join(__dirname, '..', 'index.html')));
  ok('F4 첫 방문 평가 무료(0원) 기본 선택 문구 그대로', /첫 1:1 방문 평가권/.test(HTML) && /무료로 예약 완료/.test(HTML));

  console.log('\n=== v147 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
})().catch((e) => { console.error(e); process.exit(1); });
