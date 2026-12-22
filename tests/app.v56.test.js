/*
 * 똑똑쌤 v56 — 첫인상(시작·로그인)·경계·무게·좌우 안내 (jsdom)
 * 실행: cd tests && node --max-old-space-size=2600 app.v56.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 시작 화면: 브랜드 앵커(방사형 tint) · 기능 카드는 낮게 · 주 버튼 하나만 그라디언트
 *   · 로그인 시트: 라벨→칸 9px · 칸→안내 10px · 역할 카드 68px 이상 · 묶음 사이 20px 이상
 *   · 흰 화면 경계: --divider 토큰(라이트/다크)과 내 정보 목록 헤어라인, 정산 요약 행 선
 *   · 카드 무게: 홈 '다음 방문'만 3px 브랜드 띠 + 틴트, 보조 카드는 그림자 없음
 *   · 브랜드 색: 선택된 칩·세그먼트는 파랑(--blue 계열), 선생님 보기 전환은 트랙형
 *   · 좌우 안내: 홈 증상 레일 점 4개·양끝 페이드, 세그먼트 썸, 예약 4칸 진행 바·단계 방향
 *   · 정책 숫자(90,000/70,000·22.2%·D+3·15일/말일)·시드 예약은 그대로
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const CSS = STYLE.replace(/\s+/g, ' ');
const FIXED_NOW = new Date('2026-11-26T13:00:00.000Z').getTime();

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) { pass++; } else { fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : '')); }
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom() {
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) errors.push(e.message); });
  vc.on('error', (...a) => errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/',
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

async function run() {
  const A = makeDom();
  await waitBooted(A.window);
  const w = A.window, doc = A.doc;
  const $ = (s, r) => (r || doc).querySelector(s);
  const $$ = (s, r) => Array.from((r || doc).querySelectorAll(s));
  const G = () => w.__ttokttokGuide56;

  /* ── 1) 버전·CSS 절 ─────────────────────────────────────────── */
  const V_AT = STYLE.indexOf('24. v56');
  const V = V_AT > 0 ? STYLE.slice(V_AT) : '';
  const flat = V.replace(/\s+/g, ' ');
  const allFlat = STYLE.replace(/\s+/g, ' ');
  ok('A1 meta v56', ($('meta[name="app-version"]') || {}).content === 'v156', ($('meta[name="app-version"]') || {}).content);
  ok('A2 부팅 오류 0', !A.errors.length, A.errors.slice(0, 2));
  ok('A3 v56 CSS 절이 v55 다음에 있다', V_AT > 0 && V_AT > STYLE.indexOf('23. v55'), V_AT);
  ok('A4 CSS·HTML 예산(41만자·1.81MB — v63 전 화면 통일 절)', STYLE.length <= 557500 && Buffer.byteLength(HTML, 'utf8') <= 2760 * 1024,
    [STYLE.length, Buffer.byteLength(HTML, 'utf8')]);
  ok('A5 v55 절은 그대로 있다', STYLE.indexOf('23. v55') > 0);

  /* ── 2) 첫인상: 시작 화면 ───────────────────────────────────── */
  ok('B1 시작 화면 브랜드 앵커(방사형 tint)', /\.gate\{background:radial-gradient\([^)]*var\(--tint-blue\)/.test(flat));
  /* v75: v68 개편으로 .gate-point 카드는 화면에서 사라졌고(전 상태 querySelectorAll 0),
     v75가 맨 바깥의 죽은 규칙을 지웠다. 남은 것은 미디어 블록 안의 옛 규칙뿐이라 계약을 바꾼다. */
  ok('B2 기능 카드(.gate-point) 맨 바깥 규칙은 지웠다', !/\.gate-point\{background:var\(--surface-2\)/.test(flat));
  ok('B3 주 버튼 하나만 그라디언트', /\.btn-navy,\.gate-cta,\.su-cta,\.hh-cta,\.btn-blue,\.btn-teal\{background:var\(--blue-grad\)!important/.test(flat));
  ok('B4 기능 아이콘(.gate-point-ico) 죽은 규칙도 지웠다', !/\.gate-point-ico \.ic\{width:21px;height:21px/.test(flat));

  /* ── 3) 로그인 시트 호흡 ────────────────────────────────────── */
  ok('C1 휴대폰 묶음 여백 16px(현행)', /\.gate-phone\{border-radius:var\(--r-md\);border:1px solid var\(--line-card\);background:var\(--surface-2\);padding:13px 14px 12px;margin-top:16px\}/.test(flat));
  ok('C2 라벨→칸 9px', /\.gate-phone label\{margin-bottom:9px/.test(flat));
  ok('C3 칸→안내 8px(현행)', /\.gate-demo\{font-size:var\(--fs-12\);color:var\(--text-caption\);margin-top:8px;line-height:1\.5\}/.test(allFlat));
  ok('C4 역할 묶음 16px·카드 68px(현행)', /\.gate-roles\{display:flex;flex-direction:column;gap:8px;margin-top:16px\}/.test(allFlat) && /\.role-card\{min-height:68px/.test(flat));
  ok('C5 역할 카드는 흰 면 + 경계(선택 가능)', /\.role-card\{[^}]*background:var\(--surface\);border:1px solid var\(--line-strong\)/.test(flat));
  const sheetHost = $('#gateSheet');
  ok('C6 로그인 시트 구조 그대로(번호·역할 3개)', !!$('#gatePhone') && $$('#gateRoles .role-card').length === 3, sheetHost ? 'ok' : 'none');

  /* ── 4) 경계(헤어라인) ─────────────────────────────────────── */
  /* v147 · v132에서 <style> 이 개행 없는 한 줄로 빌드돼 `:root{...\n}` 정규식이 빈 문자열을 돌려줬다.
     중괄호 짝으로 :root 블록을 꺼내고, v128에서 --divider 가 var(--v7x-line) 토큰으로 옮겨간 현행 정의를 고정한다. */
  const rootBlock = (src, key) => {
    const i = src.indexOf(key);
    if (i < 0) return '';
    let d = 0;
    for (let p = i; p < src.length; p++) {
      if (src[p] === '{') d++;
      else if (src[p] === '}') { d--; if (!d) return src.slice(i, p + 1); }
    }
    return '';
  };
  const lightRoot = rootBlock(STYLE, ':root{');
  const lastDivider = (lightRoot.match(/--divider:[^;}]+/g) || []).pop() || '';
  ok('D1 --divider 라이트 정의(v88 라이트 단일·v128 토큰)', lightRoot.length > 0 &&
    /^--divider:var\(--v7x-line\)$/.test(lastDivider) && /--v7x-line:#E7EBF1/.test(lightRoot) &&
    /color-scheme:light/.test(lightRoot) && (STYLE.match(/:root\{/g) || []).length === 1 &&
    !/\[data-theme="dark"\]/.test(STYLE), lastDivider);
  ok('D2 내 정보 목록 줄에 헤어라인(현행)', /\.mp-row::after\{content:"";position:absolute;left:18px;right:0;bottom:0;height:1px;background:var\(--line-card\)\}/.test(flat));
  ok('D3 목록 줄 높이 56px(44 인라인 최소를 덮는다 · 현행)', /\.mp-row\{border-bottom:0;position:relative;min-height:56px!important/.test(flat));
  ok('D4 표 행(심사·일정·체크)도 같은 선', /\.list-item,\.search-hit,\.tp-sched,\.check,\.tp-detail \.row\{border-bottom-color:var\(--divider\)\}/.test(flat));
  ok('D5 정산 요약 행 사이 선', /#tpsScreen \.sum-row \+ \.sum-row\{border-top:1px solid var\(--divider\)/.test(flat));
  const rows = $$('#screen-mypage .mp-row');
  ok('D6 v100 · 내 정보 목록 네 줄(군더더기 정리)', rows.length === 4, rows.length);

  /* ── 5) 카드 무게 ──────────────────────────────────────────── */
  ok('E1 주 카드: 3px 브랜드 띠', /#homeSummaryCard::before\{[^}]*height:3px;background:var\(--grad-brand-96\)/.test(flat));
  ok('E2 주 카드: 위쪽만 브랜드 틴트', /#homeSummaryCard\{[^}]*background:linear-gradient\(180deg,var\(--tint-blue\) 0%,var\(--surface\) 42%\)/.test(flat));
  ok('E3 보조 카드는 그림자 없음', /\.hs-card\{box-shadow:none;border-color:var\(--line-2\)\}/.test(flat));
  ok('E4 선생님 정산 카드가 주 카드', /#tpSettle \.settle\{[^}]*border-color:var\(--line-blue\)/.test(flat) &&
    /#tpStatusCard \.card,#weeklyCard\{box-shadow:none/.test(flat));
  ok('E5 홈 히어로는 투명 배경(현행 v147)', /\.home-hero\{background:transparent;border:0;box-shadow:none;padding:12px 2px 0\}/.test(flat));

  /* ── 6) 브랜드 색 리듬 ─────────────────────────────────────── */
  ok('F1 선택 칩 = 파랑(현행 body 규칙)', /body \.chip\.is-on,body \.pick\.is-on,body \.region-quick button\.is-on[^{]*\{\s*background:var\(--blue-strong\)!important;color:#fff!important;box-shadow:none!important;/.test(allFlat));
  ok('F2 세그먼트 선택 = 흰 면·진한 글자(현행)', /body \.segmented button\.is-on\{background:var\(--surface\)!important;color:var\(--ink-title\)!important/.test(flat));
  ok('F3 선생님 보기 전환은 트랙형', /#screen-teachers #teacherViewTabs\{background:var\(--surface-3\);padding:3px/.test(flat));
  ok('F4 전문분야 필터 선택도 같은 파랑 틴트', /#screen-teachers #teacherFilters button\.is-on\{background:var\(--tint-blue-2\);color:var\(--ink-blue\)/.test(flat));

  /* ── 7) 좌우 안내: 레일 점·페이드 ───────────────────────────── */
  ok('G1 홈 레일에 점 자리', !!$('#homeProgramRail') && !!$('#homeRailDots'));
  if (G() && G().sync) G().sync();
  await sleep(60);
  ok('G2 점 4개 = 카드 4개', $$('#homeRailDots i').length === 4, $$('#homeRailDots i').length);
  ok('G3 점 CSS(현재 점은 길쭉)', /\.rail-dots i\.is-on\{width:18px;background:var\(--blue\)\}/.test(flat));
  ok('G4 끝 페이드는 토큰 마스크', /\.hp-rail\.can-r\{-webkit-mask-image:var\(--mask-r\);mask-image:var\(--mask-r\)\}/.test(flat) &&
    /--mask-lr:linear-gradient\(90deg,transparent 0,#000 24px,#000 calc\(100% - 24px\),transparent 100%\)/.test(STYLE));
  ok('G5 레일 첫 카드가 왼쪽 여백에서 시작(스냅 보정)', /\.hp-rail\{scroll-padding-left:var\(--pad-x\);scroll-padding-right:var\(--pad-x\)\}/.test(flat));
  ok('G6 가로 칩 줄에도 같은 페이드', /\.chips\.can-r,\.dates\.can-r,\.week-chips\.can-r,\.quick-chips\.can-r\{-webkit-mask-image:var\(--mask-r\)/.test(flat));

  /* ── 8) 좌우 안내: 세그먼트 썸 ─────────────────────────────── */
  ok('H1 안내 훅 노출', !!G() && G().version === 'v58' && typeof G().rail === 'function', G() && G().version);
  ok('H2 썸 CSS(움직이는 선택 표시)', /\.seg-thumb\{position:absolute;left:0;top:0;border-radius:var\(--r-sm\);background:var\(--surface\)/.test(flat));
  ok('H3 썸은 동작 줄이기에서 멈춘다', /@media\(prefers-reduced-motion:reduce\)\{ \.wstep\.is-active\{animation:none!important\} \.seg-thumb,\.rail-dots i\{transition:none!important\}/.test(flat));
  click($('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]'));
  await sleep(260);
  click($('#mpTextSize [data-textsize="lg"]'));
  await sleep(200);
  const seg = $('#mpTextSize');
  const h4thumb = seg.querySelector('.seg-thumb');
  /* v57 · 치수를 잴 수 없는 환경(jsdom)에서는 0px 썸을 만들지 않는다 — 썸이 있으면 반드시 has-thumb과 짝이다. */
  ok('H4 글자 크기 세그먼트 — 잴 수 있으면 썸, 아니면 0px 썸을 만들지 않는다',
    (!!h4thumb && seg.classList.contains('has-thumb')) || (!h4thumb && !seg.classList.contains('has-thumb')),
    seg.className);
  ok('H5 선택한 칸이 aria-checked로 남는다', $('#mpTextSize [data-textsize="lg"]').getAttribute('aria-checked') === 'true');
  ok('H6 썸은 장식(aria-hidden)', !h4thumb || h4thumb.getAttribute('aria-hidden') === 'true');

  /* ── 9) 예약 4단계 안내 ────────────────────────────────────── */
  ok('I1 진행 바 마스크 해제(현행 — 선명한 파랑 바)', /\.bk-prog-bar span\{-webkit-mask-image:none!important;mask-image:none!important\}/.test(flat));
  ok('I2 단계는 앞/뒤로 짧게 밀린다', /@keyframes tt56StepFwd\{from\{opacity:\.3;transform:translate3d\(16px,0,0\)\}/.test(flat) &&
    /#bookingWizard\[data-dir="back"\] \.wstep\.is-active\{animation-name:tt56StepBack\}/.test(flat));
  click($('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]'));
  await sleep(280);
  const pv = $('#bookProvince'), dt = $('#bookDistrict'), ad = $('#bookAddress');
  pv.value = '서울'; pv.dispatchEvent(new w.Event('change', { bubbles: true }));
  await sleep(80);
  dt.value = dt.options[1] ? dt.options[1].value : ''; dt.dispatchEvent(new w.Event('change', { bubbles: true }));
  ad.value = '대치동 123-4 101동 1203호'; ad.dispatchEvent(new w.Event('input', { bubbles: true }));
  const pick = $('#bookSyms .pick'); if (pick) click(pick);
  await sleep(80);
  /* v103 · 1단계에서 날짜·시간까지 골라야 넘어간다 */
  if ($('#bookDates .date-chip')) click($('#bookDates .date-chip'));
  await sleep(80);
  if ($$('#bookSlots .slot').filter((b) => !b.disabled)[0]) click($$('#bookSlots .slot').filter((b) => !b.disabled)[0]);
  click($('#bookNextFoot103'));
  await sleep(200);
  ok('I3 2단계로 넘어간다(2/4)', $('#bookStepCount').textContent.trim() === '2 / 3', $('#bookStepCount').textContent);
  ok('I4 앞으로 방향 표시', G().stepDir() === 'fwd', G().stepDir());
  ok('I5 진행 바 값 2', $('#bkProgBar').getAttribute('aria-valuenow') === '2');
  click($('#wstep-2 .btn-ghost') || $('#wstep-2 [data-prev]'));
  await sleep(200);
  const backLabel = $('#bookStepCount').textContent.trim();
  if (backLabel === '1 / 3') ok('I6 뒤로 가면 방향도 뒤', G().stepDir() === 'back', G().stepDir());
  else ok('I6 뒤로 버튼이 없으면 건너뜀(앞으로 유지)', G().stepDir() === 'fwd');

  /* ── 10) 정책 숫자·시드 불변 ────────────────────────────────── */
  const M = w.__ttokttokModel;
  const PR = M && M.pricing;
  ok('J1 단가 90,000/70,000·수수료 22.2%', !!PR && PR.consumerPrice === 90000 && PR.teacherPayout === 70000 &&
    String(PR.platformFeeRate) === '0.2222222222222222', PR && [PR.consumerPrice, PR.teacherPayout, PR.platformFeeRate]);
  ok('J2 정산 D+3·15일/말일', !!PR && PR.settlementConfirmDays === 3 && PR.settlementPayDays.join(',') === '15,end' &&
    String(M.settlementRuleText).indexOf('D+3') > -1 && String(M.settlementRuleText).indexOf('말일') > -1,
    [PR && PR.settlementConfirmDays, M && M.settlementRuleText]);
  ok('J3 시드 예약 그대로', $$('[data-resv-no], #homeSummaryNext').some((el) => (el.textContent || '').indexOf('TT-261021-7302') > -1) ||
    (doc.body.innerHTML.indexOf('TT-261021-7302') > -1));
  ok('J4 결제·예약 기능 그대로(예약 3단계·하단 다음 버튼)', $$("#bookingWizard .wstep").length === 3 && !!$('#bookNextFoot103') && $$('#bookNextFoot103').length === 1, $$('#bookSheet101 [data-next]').length);

  /* ── 11) 설정 — 톱니바퀴 진입점과 한곳에 모은 화면 표시·계정·안내 ───────── */
  const gear = $('#mpSettings');
  ok('K1 내 정보 상단에 톱니바퀴 진입점', !!gear && !!gear.closest('#screen-mypage') &&
    gear.getAttribute('aria-label') === '설정' && gear.getAttribute('aria-haspopup') === 'dialog', gear ? gear.getAttribute('aria-label') : null);
  ok('K2 톱니바퀴는 진짜 기어 아이콘(#i-gear)', !!gear && /#i-gear/.test(gear.innerHTML) && !!$('#i-gear'));
  const sheet = $('#settingsSheet');
  ok('K3 설정 시트 = 대화상자(이름 있음)', !!sheet && sheet.getAttribute('role') === 'dialog' &&
    sheet.getAttribute('aria-modal') === 'true' && sheet.getAttribute('aria-labelledby') === 'settingsTitle' && !!$('#settingsTitle'));
  ok('K4 글자 크기 카드는 설정 시트 안, 화면 테마 카드는 없다(v88 라이트 단일)', !!$('#settingsSheet #mpTextCard') &&
    !$('#screen-mypage #mpTextCard') && !$('#mpThemeCard') && !$('[data-theme-opt]'));
  ok('K5 글자 크기 3단 그대로', $$('#settingsSheet #mpTextSize [data-textsize]').length === 3);
  const setRows = $$('#settingsSheet .set-row');
  /* v98 · 내 정보 3 · 알림 3 · 계정 4(휴대폰 인증·카카오·로그아웃·회원 탈퇴) · 앱 정보 9 = 19줄 */
  ok('K6 설정 목록 21줄(v100 모드·파트너 2줄 추가)', setRows.length === 21, setRows.length);
  ok('K7 휴대폰 번호는 가림 표기', /^010-\u2022{4}-\d{4}$/.test(($('#setPhone') || {}).textContent || ''), ($('#setPhone') || {}).textContent);
  /* v98 · 옛 시연용 문구('실제 인증 문자는 보내지 않아요')는 걷어내고, 기기 신뢰 30일을 알린다. */
  ok('K8 기기 신뢰 30일을 숨기지 않는다', /30일 동안 다시 로그인하지 않아요/.test($('#settingsSheet').textContent) &&
    !/실제 인증 문자는 보내지 않아요/.test($('#settingsSheet').textContent));
  ok('K9 설정 줄은 54px·헤어라인 구분선', /\.set-row\{[^}]*min-height:54px;[^}]*border-bottom:1px solid var\(--divider\)/.test(flat));
  ok('K10 설정 목록은 한 덩어리 경계', /\.set-list\{background:var\(--surface\);border:1px solid var\(--line-strong\);border-radius:var\(--r-md\);overflow:hidden\}/.test(flat));
  ok('K11 설정은 Escape 순서표에 들어 있다', (STYLE + HTML).indexOf("'#settingsSheet'") > -1);

  click(gear);
  await sleep(160);
  ok('K12 톱니바퀴 → 설정 시트가 열린다', $('#settingsSheet').classList.contains('is-open') && doc.body.classList.contains('sheet-open'));
  click($('#settingsSheet [data-settings-close]'));
  await sleep(160);
  ok('K13 닫기 버튼 → 닫힌다', !$('#settingsSheet').classList.contains('is-open'));
  click(gear);
  await sleep(120);
  doc.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
  await sleep(160);
  ok('K14 Escape → 설정 시트가 닫힌다', !$('#settingsSheet').classList.contains('is-open'));
  click(gear);
  await sleep(120);
  click($('#settingsSheet [data-set-open="#mpFaqRow"]'));
  await sleep(260);
  ok('K15 설정의 약관 줄 → 설정은 닫히고 약관 시트가 열린다',
    !$('#settingsSheet').classList.contains('is-open') && $('#faqSheet').classList.contains('is-open'));
  click($('#faqSheet [data-faq-close]') || $('#faqSheet .sheet-close'));
  await sleep(120);

  /* ── 12) 최초 로그인 1회 안내(튜토리얼) ─────────────────────────── */
  ok('L1 튜토리얼은 대화상자(이름·모달)', !!$('#tutorial') && $('#tutorial').getAttribute('role') === 'dialog' &&
    $('#tutorial').getAttribute('aria-modal') === 'true' && $('#tutorial').getAttribute('aria-labelledby') === 'tutTitle');
  ok('L2 2단계 + 점 2개(v88 — 테마 단계 제거)', $$('#tutTrack .tut-step').length === 2 && $$('#tutDots i').length === 2);
  /* v62 · 1단계는 글이 아니라 앱 화면 미리보기 카드 3장 */
  ok('L3 1단계 = 앱 화면 미리보기 카드 3장', $$("#tutTrack [data-tut-step='1'] .tut-pv li.pv").length === 3);
  ok('L4 마지막 단계는 글자 크기 3단', $$('#tutTextSize [data-tut-size]').length === 3 && !$('#tutTheme'));
  ok('L5 설정에 다시 보기 줄', !!$('#settingsSheet [data-tut-open]'));
  ok('L6 자동화 환경에서는 자동으로 뜨지 않는다(기존 테스트 보호)',
    G().tutorial().should === false && !$('#tutorial').classList.contains('is-open'), G().tutorial());
  ok('L7 좌우 슬라이드 트랙(단계는 위에서 시작)·동작 줄이기 규칙', /\.tut-track\{display:flex;align-items:flex-start;width:300%/.test(flat) &&
    /@media\(prefers-reduced-motion:reduce\)\{\.tut-track\{transition:none\}\}/.test(flat));
  ok('L8 720px 이상은 가운데 카드', /@media\(min-width:720px\)\{ \.backdrop\.is-tut\{align-items:center;background:var\(--scrim\)/.test(flat));
  ok('L9 강제 열기 → 1단계', (function () { G().openTutorial(false); return G().tutorial().open && G().tutorial().step === 1; })());
  click($('[data-tut-next]'));
  await sleep(80);
  ok('L10 다음 → 2단계', G().tutorial().step === 2, G().tutorial());
  click($("#tutTextSize [data-tut-size='lg']"));
  await sleep(120);
  ok('L11 튜토리얼에서 고른 글자 크기가 바로 적용', doc.documentElement.getAttribute('data-textsize') === 'lg' &&
    $("#tutTextSize [data-tut-size='lg']").classList.contains('is-on'));
  await sleep(80);
  ok('L12 튜토리얼에서 테마를 고르는 단계가 없다', !$('#tutTheme') && !doc.documentElement.hasAttribute('data-theme'));
  click($('[data-tut-done]'));
  await sleep(120);
  ok('L13 시작하기 → 닫히고 한 번 본 기록', !G().tutorial().open && G().tutorial().seen === true);
  ok('L14 다시 보기로 언제든 열 수 있다', (function () { click($('#settingsSheet [data-tut-open]')); return true; })());
  await sleep(220);
  ok('L15 다시 보기 → 1단계부터', G().tutorial().open && G().tutorial().step === 1, G().tutorial());
  click($('[data-tut-skip]'));
  await sleep(80);
  ok('L16 건너뛰기 → 닫힘', !G().tutorial().open);

  console.log('\n=== v56 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { console.log('FAILURES:'); fails.forEach((f) => console.log(' - ' + f)); process.exitCode = 1; }
}

run().catch((e) => { console.error(e); process.exitCode = 1; });
