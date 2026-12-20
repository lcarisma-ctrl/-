#!/usr/bin/env node
/*
 * 똑똑쌤 v141 — 카드 '표본 부족' 중복 제거 · PC 홈/선생님 여백·히어로 비율 · CSS 여유 · 결제 3단계 기본 선택(무료 평가)
 * 실행: cd tests && node --max-old-space-size=2000 app.v124.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 버전 표기(v124)가 meta·푸터·설정 시트 세 곳에서 같다.
 *   · 선생님 카드(추천 레일·목록)에는 근거가 없어 '표본 부족'인 지표를 반복해 적지 않는다 —
 *     숫자가 있는 지표와 첫 빈자리만 남기고, '표본 부족'은 상세 시트(신뢰 지표 5칩·검증 근거)에 남는다.
 *     허위 숫자는 만들지 않는다.
 *   · PC(≥1024) 홈 히어로 사진이 카드 높이를 꽉 채운다(244px 사진 + 빈 그라데이션 박스 없음).
 *   · PC 홈·선생님 화면의 푸터(사업자 정보 · 요금 · 이용 규칙)가 앱 프레임 바닥에 앉는다.
 *   · CSS는 558,000자 상한에서 5,000자 이상 여유가 있고 @media 180개 이하·중괄호 균형을 지킨다.
 *   · 예약 3단계의 기본 상품은 '첫 방문 평가 무료(0원)'다 — 무료 평가를 쓴 계정만 1회권(90,000원)으로 연다.
 *     총액 바·하단 결제 버튼·요약 문구도 무료에 맞춰지고, 1회권·4·8·12회권 선택과 토스 결제 경로는 그대로다.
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
  const text = (s) => (((typeof s === 'string' ? $(s) : s) || {}).textContent || '').replace(/\s+/g, ' ').trim();
  return { $, $$, click, fire, setVal, setSel, text };
}
function bootedLogin(w, doc, role) {
  const h = helpers(w, doc);
  const btn = doc.querySelector('[data-login="' + (role || 'customer') + '"]');
  if (btn) h.click(btn);
  return h;
}
/* 예약 1단계를 채우고 3단계까지 간다 — 실제 화면 버튼과 같은 경로 */
async function fillToStep3(w, doc, h) {
  await sleep(120);
  h.setSel(h.$('#bookProvince'), '서울');
  await sleep(60);
  h.setSel(h.$('#bookDistrict'), '강남구');
  h.setVal(h.$('#bookAddress'), '대치동 123-4, 101동 1203호');
  const sym = h.$('#bookSyms .pick') || h.$('#bookSyms [data-val]');
  if (sym) h.click(sym);
  await sleep(60);
  h.click(h.$('#bookDates .date-chip'));
  await sleep(60);
  const slot = h.$$('#bookSlots .slot').filter((b) => !b.disabled)[0];
  if (slot) h.click(slot);
  await sleep(60);
  h.click(h.$('#bookNextFoot103'));
  await sleep(140);
  h.click(h.$('#bookNextFoot103'));
  await sleep(160);
}
function passState(h) {
  const on = h.$('#passList .pass.is-on');
  return {
    on: on ? on.getAttribute('data-pass') : null,
    total: h.text('#totalAmount'),
    barAmount: h.text('#bookTotalAmount'),
    barMeta: h.text('#bookTotalMeta'),
    barPer: h.text('#bookTotalPer'),
    barHidden: !!(h.$('#bookTotalBar') || {}).hidden,
    payBtn: h.text('#payBtn'),
    payFoot: h.text('#bookPayFoot103'),
    summary: h.text('#bookSummary'),
    methods: (h.$('#payMethods') || {}).style ? h.$('#payMethods').style.display : '',
    count: h.$$('#passList .pass').length
  };
}

(async function main() {
  /* ── A. 버전 표기 ─────────────────────────────────────────────── */
  const metaVer = (HTML.match(/<meta name="app-version" content="([^"]+)">/) || [])[1];
  ok('A1 meta v124', metaVer === 'v141', metaVer);
  ok('A2 템플릿도 v124', /<meta name="app-version" content="v141">/.test(TPL));
  ok('A3 마이페이지 푸터 v124', /id="mpVer121">검증된 재활 선생님이 집으로 · 똑똑쌤 v141</.test(HTML));
  ok('A4 설정 시트 v124', /id="setVer98">똑똑쌤 v141 ·/.test(HTML));

  /* ── B. CSS 예산·여유·정리 ────────────────────────────────────── */
  ok('B1 CSS 상한 558,000 이하 · 여유 5,000자 이상', STYLE.length <= 558000 && 558000 - STYLE.length >= 5000, STYLE.length);
  ok('B2 CSS 중괄호 균형', (STYLE.match(/\{/g) || []).length === (STYLE.match(/\}/g) || []).length,
    [(STYLE.match(/\{/g) || []).length, (STYLE.match(/\}/g) || []).length]);
  ok('B3 @media 180개 이하', (STYLE.match(/@media/g) || []).length <= 180, (STYLE.match(/@media/g) || []).length);
  ok('B4 덮어쓰이던 옛 규칙 정리(빈 v124 블록 정리 흔적)', /v124 · 카드 문구 중복 제거/.test(STYLE));

  /* ── C. v124 CSS 규칙(정적) ───────────────────────────────────── */
  ok('C1 PC 히어로 사진이 카드 높이를 꽉 채운다(!important 포함)',
    /#homeSimple81 \.d3-hero img\{height:100%!important;min-height:392px\}/.test(STYLE));
  ok('C2 PC에서 main·활성 화면·홈 상자가 세로 flex로 높이를 채운다',
    /\.app>main\{display:flex;flex-direction:column\}/.test(STYLE) &&
    /#screen-home\.is-active,#screen-teachers\.is-active\{flex:1 1 auto;display:flex;flex-direction:column;min-width:0\}/.test(STYLE) &&
    /#screen-home #homeSimple81\{flex:1 1 auto;display:flex;flex-direction:column;padding-bottom:20px\}/.test(STYLE));
  ok('C3 홈 푸터는 바닥에 고정(margin-top:auto) + 위 구분선', /#homeSimple81 \.d3-biz\{margin:auto 0 0;padding-top:14px;border-top:1px solid var\(--line-tint\);gap:20px\}/.test(STYLE));
  ok('C4 선생님 화면 푸터는 PC에서만 보이고 바닥에 앉는다',
    /\.t124-biz\{display:none\}/.test(STYLE) &&
    /#screen-teachers \.t124-biz\{display:flex;justify-content:center;align-items:center;margin:auto 0 0;padding-top:14px;padding-bottom:4px;border-top:1px solid var\(--line-tint\);gap:20px\}/.test(STYLE));
  ok('C5 선생님 화면에 같은 푸터(사업자 정보 · 요금 · 이용 규칙)가 있다',
    /id="teachersBiz124"/.test(HTML) && /data-biz-open124/.test(HTML) && /#homeBizLink,\[data-biz-open124\]/.test(HTML));

  /* ── D. '표본 부족' 중복 제거(정적) ───────────────────────────── */
  ok('D1 trustRowHtml90에 omitThin 필터', /if \(o\.omitThin\) items = items\.filter\(function \(it\) \{ return !it\.thin; \}\);/.test(HTML));
  ok('D2 카드 두 곳(레일·목록)이 omitThin을 쓴다',
    (HTML.match(/\{ withTime: true, omitThin: true \}/g) || []).length === 2);
  ok('D3 신뢰 지표 원칙 문구(표본 부족·국시원·1회 1후기)는 그대로', /TRUST90_MIN_SAMPLE/.test(HTML) && /한국보건의료인국가시험원/.test(HTML) && /1회 1후기/.test(HTML));

  /* ── E. 결제 3단계 기본 상품(정적) ────────────────────────────── */
  ok('E1 예약 3단계 진입 시 상품이 없으면 기본 상품(무료 평가 → 1회권)을 고른다',
    /if \(!bk\.passId \|\| !passById\(bk\.passId\) \|\| \(bk\.passId === 'eval' && !freeAssessmentOpen\(\)\)\) bk\.passId = defaultBookingPass\(\);/.test(HTML));
  ok('E2 defaultBookingPass = 무료 평가가 열려 있으면 eval, 아니면 1회권',
    /function defaultBookingPass\(\) \{ return freeAssessmentOpen\(\) \? 'eval' : 'p1'; \}/.test(HTML));
  ok('E3 선생님 카드·시간대 예약도 기본 상품을 follow',
    /startBooking\(\{ teacherId: t\.id, passId: defaultBookingPass\(\) \}\);/.test(HTML) &&
    /startBooking\(\{ teacherId: tid, passId: defaultBookingPass\(\) \}\);/.test(HTML));
  ok('E4 카드 안 예약 버튼은 프로필 시트를 겹쳐 열지 않는다', /if \(e\.target\.closest\('\[data-tbook97\]'\)\) return;/.test(HTML));

  /* ── F. 실제 화면 — 일반 방문(개발 도구 없음, 대표 1명) ─────────── */
  const P = await boot({});
  const W = P.window, D = P.doc;
  const h = bootedLogin(W, D, 'customer');
  h.click(h.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]'));
  await sleep(500);
  const prodCards = h.$$('#teacherList .teacher');
  ok('F1 일반 방문 선생님 카드 1장(대표)', prodCards.length === 1, String(prodCards.length));
  const listTrustTxt = h.text('#teacherList .t-trust90');
  const pickTrustTxt = h.text('#teacherPick88Track .pick88-trust');
  ok('F2 목록 카드 신뢰 줄에 표본 부족이 없다', listTrustTxt.length > 0 && !/표본 부족/.test(listTrustTxt), listTrustTxt);
  ok('F3 추천 레일 카드 신뢰 줄에도 표본 부족이 없다', pickTrustTxt.length > 0 && !/표본 부족/.test(pickTrustTxt), pickTrustTxt);
  ok('F4 두 카드 모두 첫 빈자리는 그대로 보인다', /첫 빈자리/.test(listTrustTxt) && /첫 빈자리/.test(pickTrustTxt));
  ok('F5 카드 전체 문구에 표본 부족 0건', !/표본 부족/.test(h.text('#teacherList')) && !/표본 부족/.test(h.text('#teacherPick88Track')));
  ok('F6 허위 숫자 없음(없는 응답률·재방문율 %를 만들지 않는다)', !/응답률 \d+%/.test(h.text('#teacherList')) && !/재방문율 \d+%/.test(h.text('#teacherList')));
  h.click(h.$('#teacherList [data-teacher-open]'));
  await sleep(300);
  const chips = h.$$('#teacherSheetBody #teacherTrust90 .t90-chip').map((x) => h.text(x));
  ok('F7 상세 시트 신뢰 지표 칩(리뷰 0건이라 별점·후기는 숨기고 응답률·첫 빈자리·재방문율 3칩)', chips.length === 3, chips);
  ok('F8 상세 시트에서 표본 부족 원칙을 알려 준다(응답률·재방문율 칩 + 근거 문단)',
    chips.some((c) => /응답률/.test(c) && /표본 부족/.test(c)) && chips.some((c) => /재방문율/.test(c) && /표본 부족/.test(c)) &&
    /표본 부족/.test(h.text('#teacherTrustHow90')));
  h.click(h.$('#teacherSheet [data-sheet-close]'));
  await sleep(120);

  /* ── G. 개발 도구(시드) — 실제 지표가 있는 카드는 그대로 보인다 ─── */
  const DEV = await boot({ devtools: true });
  const d = bootedLogin(DEV.window, DEV.doc, 'customer');
  d.click(d.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]'));
  await sleep(500);
  const devCards = d.$$('#teacherList .teacher');
  ok('G1 개발 도구에서 선생님 카드 14장', devCards.length === 14, String(devCards.length));
  const devFull = devCards.filter((c) => c.querySelectorAll('.t-trust90 .t90-i').length === 3).length;
  ok('G2 실제 지표가 있는 시드 선생님 8명 카드는 지표 3개를 그대로 보여 준다', devFull === 8, String(devFull));
  ok('G3 시드 카드에도 표본 부족이 새지 않는다', !/표본 부족/.test(d.text('#teacherList')));
  DEV.dom.window.close();

  /* ── H. 예약 3단계 기본 선택 = 첫 방문 평가 무료(0원) — 새 계정 ── */
  const F = await boot({ search: '?auth=demo&intro=0&skipTutorial=1&fresh=1' });
  const f = bootedLogin(F.window, F.doc, 'customer');
  f.click(f.$('#bookCta101'));
  await sleep(200);
  await fillToStep3(F.window, F.doc, f);
  let st = passState(f);
  ok('H1 3단계 진입 시 첫 방문 평가 무료(eval)가 선택된다', st.on === 'eval', st.on);
  ok('H2 상품목록에 무료 평가 포함 5종(10회권은 구매 시트)', st.count === 5, String(st.count));
  ok('H3 총액·바 금액 = 무료', st.total === '무료' && st.barAmount === '무료', [st.total, st.barAmount]);
  ok('H4 바 이름표·회당 = 무료 평가', /첫 1:1 방문 평가권/.test(st.barMeta) && st.barPer === '무료', [st.barMeta, st.barPer]);
  ok('H5 결제 버튼(폼·하단 바) = 무료로 예약 완료', st.payBtn === '무료로 예약 완료' && st.payFoot === '무료로 예약 완료', [st.payBtn, st.payFoot]);
  ok('H6 요약의 회차권 = 첫 1:1 방문 평가권', /회차권/.test(st.summary) && /첫 1:1 방문 평가권/.test(st.summary), st.summary);
  ok('H7 무료라 결제수단 칸은 숨김', st.methods === 'none', st.methods);
  ok('H8 합계 바는 3단계에서 보인다', st.barHidden === false);
  ok('H8b 무료 평가일 때는 쿠폰 영역을 숨긴다', !!f.$('#couponPick') && f.$('#couponPick').hidden === true);

  /* 다른 회차권도 그대로 고를 수 있고 금액이 맞다 */
  const pick = (id) => { const b = f.$('#passList [data-pass="' + id + '"]'); if (b) f.click(b); };
  pick('p1'); await sleep(60); st = passState(f);
  ok('H9 1회권 90,000원 선택 유지', st.on === 'p1' && st.total === '90,000원' && st.payFoot === '결제하고 예약 완료', [st.on, st.total, st.payFoot]);
  ok('H10 유료면 결제수단 칸이 보인다', st.methods === 'grid', st.methods);
  pick('p4'); await sleep(60); st = passState(f);
  ok('H11 4회권 360,000원', st.on === 'p4' && st.total === '360,000원', [st.on, st.total]);
  pick('p8'); await sleep(60); st = passState(f);
  ok('H12 8회권 720,000원', st.on === 'p8' && st.total === '720,000원', [st.on, st.total]);
  pick('p12'); await sleep(60); st = passState(f);
  ok('H13 12회권 1,080,000원', st.on === 'p12' && st.total === '1,080,000원' && st.barAmount === '1,080,000원', [st.on, st.total]);
  pick('eval'); await sleep(60); st = passState(f);
  ok('H14 다시 무료 평가로 돌아온다', st.on === 'eval' && st.total === '무료' && st.payFoot === '무료로 예약 완료', [st.on, st.total]);
  ok('H15 토스 결제 경로는 그대로 있다', !!(F.window.__ttokttokBook86 && typeof F.window.__ttokttokBook86.pay === 'function'));
  const F8 = F.window.__ttokttokFees80;
  const pl = F8 && F8.passList ? F8.passList() : [];
  const by = {}; pl.forEach((p) => { by[p.id] = p; });
  ok('H16 10회권 900,000원·1·4·8·12회권 금액 그대로',
    by.p10 && by.p10.price === 900000 && by.p1.price === 90000 && by.p4.price === 360000 && by.p8.price === 720000 && by.p12.price === 1080000,
    [by.p1, by.p4, by.p8, by.p10, by.p12].map((p) => p && p.price));
  ok('H17 첫 방문 평가 무료(0원) 그대로', (F8 && F8.passOf && F8.passOf('eval').price === 0));
  F.dom.window.close();

  /* ── I. 선생님 카드 예약 버튼 경로도 같은 기본값 ──────────────── */
  const T = await boot({ search: '?auth=demo&intro=0&skipTutorial=1&fresh=1' });
  const t2 = bootedLogin(T.window, T.doc, 'customer');
  t2.click(t2.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]'));
  await sleep(400);
  t2.click(t2.$('#teacherList [data-tbook97]'));
  await sleep(200);
  ok('I1 카드 예약 버튼 → 예약 시트만 열린다(프로필 시트 겹침 없음)',
    !!(t2.$('#bookSheet101') || {}).classList && t2.$('#bookSheet101').classList.contains('is-open') &&
    !t2.$('#teacherSheet').classList.contains('is-open'));
  await fillToStep3(T.window, T.doc, t2);
  st = passState(t2);
  ok('I2 카드 예약 경로 3단계도 무료 평가가 기본', st.on === 'eval' && st.total === '무료', [st.on, st.total]);
  T.dom.window.close();

  /* ── J. 선생님 상세 시트 CTA 경로 ─────────────────────────────── */
  const S = await boot({ search: '?auth=demo&intro=0&skipTutorial=1&fresh=1' });
  const s2 = bootedLogin(S.window, S.doc, 'customer');
  s2.click(s2.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]'));
  await sleep(400);
  s2.click(s2.$('#teacherList [data-teacher-open]'));
  await sleep(200);
  s2.click(s2.$('#sheetBook'));
  await sleep(200);
  await fillToStep3(S.window, S.doc, s2);
  st = passState(s2);
  ok('J1 상세 시트 CTA 경로 3단계도 무료 평가가 기본', st.on === 'eval' && st.total === '무료', [st.on, st.total]);
  S.dom.window.close();

  /* ── K. 무료 평가를 이미 쓴 시연 계정 — 1회권(90,000원)으로 연다 ── */
  const U = await boot({});
  const u = bootedLogin(U.window, U.doc, 'customer');
  u.click(u.$('#bookCta101'));
  await sleep(200);
  await fillToStep3(U.window, U.doc, u);
  st = passState(u);
  ok('K1 무료 평가를 쓴 계정은 무료 평가 선택지가 없다(1·4·8·12회권 4장)', st.count === 4 && !u.$('#passList [data-pass="eval"]'), String(st.count));
  ok('K2 그 계정의 기본은 1회권 90,000원', st.on === 'p1' && st.total === '90,000원' && st.payFoot === '결제하고 예약 완료', [st.on, st.total, st.payFoot]);
  U.dom.window.close();

  /* ── L. 정책 불변 ────────────────────────────────────────────── */
  ok('L1 회당 90,000원·10회권 900,000원·보호자 5% 45,000P 그대로',
    /90,000원/.test(HTML) && /900,000원/.test(HTML) && /45,000P/.test(HTML));
  ok('L2 환불 정책(24시간 전 100% / 이내 50%)·dry_run 그대로', /24시간 전/.test(HTML) && /100%/.test(HTML) && /50%/.test(HTML) && /dry_run/.test(HTML));
  ok('L3 단일 파일 구조(템플릿 → index.html) 그대로', fs.existsSync(path.join(__dirname, '..', 'src', 'app.template.html')) && fs.existsSync(path.join(__dirname, '..', 'index.html')));

  console.log('\n=== v124 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
})().catch((e) => { console.error(e); process.exit(1); });
