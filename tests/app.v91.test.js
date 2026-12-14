#!/usr/bin/env node
/*
 * 똑똑쌤 v92 — 관리자·선생님 화면 단순화 + 통신판매업 신고번호 정식 반영 (jsdom)
 * 실행: cd tests && node --max-old-space-size=2600 app.v92.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 관리자 상단: 큰 '선생님 심사 콘솔' 박스 대신 제목 1줄 + 처리할 일 KPI 1줄(0건은 숨김).
 *   · 관리자 오늘/일정/정산/도구 탭 본문이 2열 격자에 나뉘고, 상담 탭은 3겹 → 1단으로 평탄화.
 *   · 0건짜리 운영 배지는 나열하지 않고, 빈 목록은 큰 그림 대신 한 줄로.
 *   · 선생님 홈: 프로필·심사 상세 카드는 '내 정보'로 이동, 첫 화면은 상태 한 줄 + 오늘 방문 + 정산.
 *   · 선생님 일정: 방문 요청 카드 컴팩트(.req91), 확정 방문 카드는 지금 할 일 1~2개만.
 *     끝난 방문에 '방문 중' 버튼이 남지 않는다(상태·라벨 일치).
 *   · 통신판매업 신고 제 2026-경기파주-4962 호 · 문의 031-919-8577.
 *   · 불변: 단가 90,000 / 선생님 70,000 / 수수료 22.2% / 시드 예약 TT-261021-7302.
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom(opts) {
  const o = opts || {};
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) errors.push(e.message); });
  vc.on('error', (...a) => errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/' + (o.search || '?auth=demo&intro=0&skipTutorial=1'),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(w) {
      w.matchMedia = (q) => ({ media: q, matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
      if (o.onWindow) o.onWindow(w);
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, errors };
}
async function boot(o) {
  const ctx = makeDom(o);
  const until = Date.now() + 40000;
  while (!ctx.window.__ttokttokBooted && Date.now() < until) await sleep(40);
  await sleep(180);
  return ctx;
}
function helpers(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (el) el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const text = (s) => ((typeof s === 'string' ? $(s) : s) || {}).textContent || '';
  return { $, $$, click, text };
}

(async () => {
  /* ── 0) 정적 계약 ─────────────────────────────────────────────── */
  ok('V91-01 meta v92', /<meta name="app-version" content="v109">/.test(HTML));
  ok('V91-02 통신판매업 신고번호 정식 표기', /통신판매업 신고 제 2026-경기파주-4962 호/.test(HTML));
  ok('V91-03 임시 표기 제거(발급 예정·신고 접수)', !/신고번호 발급 예정/.test(HTML) && !/통신판매업 신고 접수 2026\.12\.08/.test(HTML));
  ok('V91-04 사업자 문의 번호 031-919-8577', /031-919-8577/.test(HTML));
  ok('V91-05 신고기관 표기', /신고기관: 경기도 파주시/.test(HTML));

  const A = await boot();
  const a = helpers(A.window, A.doc);
  ok('V91-06 JS 오류 없음', A.errors.length === 0, A.errors.slice(0, 2).join(' | '));

  const gateBiz = a.text('#gateBizInfo');
  const faqBiz = a.text('#faqBizInfo');
  ok('V91-07 앱 하단 사업자 정보에 정식 신고번호', /2026-경기파주-4962/.test(gateBiz) && /031-919-8577/.test(gateBiz), gateBiz);
  ok('V91-08 약관 시트 하단도 같은 표기', /2026-경기파주-4962/.test(faqBiz) && /031-919-8577/.test(faqBiz), faqBiz);

  /* ── 1) 관리자 상단 — 큰 심사 콘솔 박스 제거, 제목 1줄 + KPI 1줄 ── */
  a.click(a.$('[data-login="admin"]'));
  await sleep(160);
  ok('V91-09 관리자 화면 진입', a.$('#screen-admin').classList.contains('is-active'));
  const heroH = a.$('#screen-admin .admin-hero');
  ok('V91-10 상단 박스에 큰 심사 콘솔 제목이 없다', !!heroH && !/선생님 심사 콘솔/.test(a.text(heroH)));
  ok('V91-11 운영 콘솔 제목 한 줄', /운영 콘솔/.test(a.text(a.$('#screen-admin .admin-hero h1'))));
  ok('V91-12 KPI는 처리할 일만(0건 숨김)',
    /심사 대기/.test(a.text('#adminStats')) && !/승인 처리/.test(a.text('#adminStats')) && !/오늘 처리/.test(a.text('#adminStats')),
    a.text('#adminStats'));
  ok('V91-13 KPI는 누를 수 있는 버튼', a.$$('#adminStats [data-a91jump]').length >= 1);
  ok('V91-14 반복 안내 힌트 문구 제거', !/한 번에 한 구역만 보여요/.test(a.text('#screen-admin')));
  ok('V91-15 기기 저장 고지는 헤더 한 곳에만', a.$$('#screen-admin #adminResvDemoNotice').length === 1 && /이 기기에만 저장/.test(a.text('#adminResvDemoNotice')));
  ok('V91-16 관리자 화면에 버전·시연용 배지 없음', a.$$('#screen-admin .tag-example').length === 0);
  ok('V91-17 상담 탭 숫자 칩은 접근성용(화면 밖)', a.$('#adminCsStat87').classList.contains('sr-only'));

  /* KPI 클릭 → 구역 이동 */
  a.click(a.$('#adminStats [data-a91jump="verify"]'));
  await sleep(80);
  /* v107 · 심사·배정은 '배정' 탭으로 옮겼다 — KPI는 그 탭의 상세를 연다 */
  ok('V91-18 KPI 심사 대기 → 배정 탭·심사 구역', a.$('#adminSeg88').getAttribute('data-s88-tab') === 'sched' &&
    !a.$('#adminVerifySec').classList.contains('s88-off') &&
    !a.$('#adminVerifySec').classList.contains('a104-hide'));
  a.click(a.$('#adminStats [data-a91jump="cs"]'));
  await sleep(80);
  ok('V91-19 KPI 상담 → 상담 탭', a.$('#adminSeg88').getAttribute('data-s88-tab') === 'cs' &&
    !a.$('#adminCs87').classList.contains('s88-off'));
  a.click(a.$('#adminSeg88 [data-s88="admin:today"]'));
  await sleep(80);

  /* ── 2) 0건 배지·빈 목록 정리 ────────────────────────────────── */
  const ops = a.text('#adminOpsCounts');
  ok('V91-20 0건 운영 배지는 나열하지 않는다', !/미배정 0/.test(ops) && !/후보 0명 0/.test(ops) && !/운영 예외 0/.test(ops), ops);
  ok('V91-21 남은 일은 그대로 보인다(4주 재평가)', /4주 재평가 1/.test(ops), ops);
  ok('V91-22 빈 대기열은 큰 그림 대신 한 줄', !!a.$('#adminMatchQueue .adm-empty91') && !a.$('#adminMatchQueue .empty-art'));

  /* ── 3) 관리자 2열 + 상담 1단 평탄화 ─────────────────────────── */
  const opsCol = a.$('#adminOpsSec').closest('.tt46-col');
  const verCol = a.$('#adminVerifySec').closest('.tt46-col');
  ok('V91-23 오늘 탭 = 두 열(오늘 할 일 | 심사 대기)', !!opsCol && !!verCol && opsCol !== verCol);
  ok('V91-24 지표와 예약 큐도 서로 다른 열', a.$('#adminMetricsSec').closest('.tt46-col') !== a.$('#adminResvSec').closest('.tt46-col'));
  ok('V91-25 상담 화면에는 구역 탭 한 줄 + 상태 필터 한 줄', a.$$('#adminCsSeg87').length === 1 &&
    a.$$('#adminCsSeg87 ~ #adminCsSeg87').length === 0 && a.$$('#adminCsFilter87 [data-cs-filter]').length === 4);
  ok('V91-26 상담 안쪽 제목·중복 숫자 칩 제거', !/1:1 상담 · 접수함/.test(a.text('#adminCs87')) && !a.$('#adminCs87 .cs87-stat:not(.sr-only)'));
  ok('V91-27 카카오톡 채널은 알림톡 구역으로', !!a.$('#adminCs87 [data-cp="talk"] #adminKakao87'));

  /* ── 4) 선생님 홈 — 프로필·심사 상세는 내 정보로 ──────────────── */
  a.click(a.$('#rolePill'));
  a.click(a.$('#roleSheet [data-role-switch="therapist"]'));
  await sleep(200);
  ok('V91-28 선생님 홈에 프로필 카드가 없다', !a.$('#screen-tp-home #tpHero') && !a.$('#screen-tp-home #tpStatusCard'));
  ok('V91-29 프로필·심사 상세는 내 정보에 있다', !!a.$('#screen-tp-mypage #tpHero') && !!a.$('#screen-tp-mypage #tpStatusCard'));
  const mini = a.text('#tpMini91');
  ok('V91-30 홈 상태 한 줄(활동중·심사·지역)', /활동중/.test(mini) && /심사 완료/.test(mini), mini);
  ok('V91-31 오늘 탭은 상태·오늘 방문·정산만', (function () {
    const m = A.window.__ttSeg88.map.tphome.groups.today.join(',');
    return /#tpToday/.test(m) && /#tpSettle/.test(m) && !/#tpHero/.test(m);
  })());
  ok('V91-32 프로필 카드는 내 정보 화면 소속', a.$('#tpHero').closest('.screen').id === 'screen-tp-mypage');
  ok('V91-33 정산 카드는 첫 화면용으로 차트를 접는다(CSS)', /#screen-tp-home #tpSettle \.settle-chart\{display:none\}/.test(HTML));

  /* ── 5) 선생님 일정 — 요청 카드·확정 카드 ─────────────────────── */
  a.click(a.$('.tabbar[data-mode="therapist"] [data-tab="tp-schedule"]'));
  await sleep(120);
  /* v93 · 일정이 달력으로 바뀌었다 — 요청은 그 날짜를 눌렀을 때 아래 상세에 열린다. */
  const waitCell = a.$$('#tpCalGrid .cal93-day').filter((el) => el.querySelector('.cal93-dots i.is-wait'))[0];
  if (waitCell) a.click(waitCell);
  await sleep(80);
  const req = a.$('#tpReqListFull .req');
  ok('V91-34 요청 카드는 컴팩트(.req91)', !!req && req.classList.contains('req91'));
  ok('V91-35 요청 카드 버튼은 한 줄(수락·거절·메시지)', !!req && req.querySelectorAll('.req-btns .btn').length === 3 &&
    /수락/.test(req.textContent) && /거절/.test(req.textContent) && /메시지/.test(req.textContent));
  ok('V91-36 요청 카드 안내 문구는 2줄 클램프', /\.req91 \.req-meta\{[^}]*-webkit-line-clamp:2/.test(HTML));
  /* v93 · s1(오늘 방문)을 보려면 달력에서 오늘로 돌아온다. */
  const todayCell = a.$('#tpCalGrid .cal93-day.is-today');
  if (todayCell) a.click(todayCell);
  await sleep(60);
  const s1 = a.$('#tpScheduleList [data-sched="s1"]');
  ok('V91-37 확정 카드 버튼은 세로 적재가 아니다(CSS)', /\.tp-sched \.act\{display:flex;flex-direction:row/.test(HTML));
  ok('V91-38 시작 전 카드는 체크인·방문 시작 두 개만', !!s1 && s1.querySelectorAll('.act .btn').length === 2 &&
    !!s1.querySelector('[data-tp-checkin]') && !!s1.querySelector('[data-tp-visit-start]') && !s1.querySelector('[data-tp-depart]'));
  a.click(s1.querySelector('[data-tp-visit-start]'));
  await sleep(120);
  ok('V91-39 방문 중에는 방문 종료 하나', (function () {
    const c = a.$('#tpScheduleList [data-sched="s1"]');
    return c.querySelectorAll('.act .btn').length === 1 && !!c.querySelector('[data-tp-visit-end]') && /방문 중/.test(c.textContent);
  })());
  a.click(a.$('#tpScheduleList [data-sched="s1"] [data-tp-visit-end]'));
  await sleep(140);
  const done = a.$('#tpScheduleList [data-sched="s1"]');
  ok('V91-40 끝난 방문 = 방문 완료 + 일지 쓰기, 방문 중 버튼 없음',
    /방문 완료/.test(done.textContent) && !done.querySelector('[data-tp-checkin]') && !done.querySelector('[data-tp-visit-end]') &&
    !/방문 중/.test(done.textContent), done.textContent.slice(0, 120));
  ok('V91-41 끝난 방문에 이동·도착 안내가 남지 않는다', !/이동 약|이동 중|도착 알림/.test(done.textContent));

  /* ── 6) 정기 스케줄 예외일·일지 칩 CSS ──────────────────────── */
  ok('V91-42 예외일 날짜 칸 최소 폭 150px', /\.sch-exc \.input\{[^}]*min-width:150px/.test(HTML));
  ok('V91-43 예외일 추가 버튼은 줄어들지 않는다', /\.sch-exc \.btn\{[^}]*flex:0 0 auto/.test(HTML));
  ok('V91-44 일지 칩은 선택해도 애니메이션·변형 없음', /#qlPainChips \.pick[^{]*\{[^}]*animation:none!important[^}]*transform:none!important/.test(HTML));
  ok('V91-45 일지 칩 테두리 고정(box-sizing)', /#qlPainChips \.pick[^{]*\{[^}]*box-sizing:border-box[^}]*border-width:1px/.test(HTML));
  ok('V91-46 선생님 화면 하단 여백 확보', /#screen-tp-home,#screen-tp-schedule,#screen-tp-journal,#screen-tp-mypage,#screen-admin\{[^}]*padding-bottom:calc\(104px/.test(HTML));

  /* 칩을 눌러도 다시 그리지 않는다(흔들림 방지) */
  a.click(a.$('.tabbar[data-mode="therapist"] [data-tab="tp-journal"]'));
  await sleep(120);
  const chip = a.$('#qlPainChips [data-ql-pain="3"]');
  const node = chip;
  a.click(chip);
  await sleep(40);
  const after = a.$('#qlPainChips [data-ql-pain="3"]');
  ok('V91-47 칩 선택은 DOM을 새로 만들지 않는다', node === after && after.classList.contains('is-on') && after.getAttribute('aria-pressed') === 'true');

  /* ── 7) 불변 — 단가·수수료·시드 ───────────────────────────────── */
  const F = A.window.__ttokttokFees80 || null;
  const feesTxt = JSON.stringify(F && F.defaults ? F.defaults : {});
  ok('V91-48 단가·수수료 그대로', /90000/.test(feesTxt) && /70000/.test(feesTxt) && /22\.2/.test(HTML), feesTxt.slice(0, 80));
  ok('V91-49 시드 예약·사업자번호 그대로', /TT-261021-7302/.test(HTML) && /225-05-54959/.test(HTML));
  const calls = (A.window.__ttokttokNet && A.window.__ttokttokNet.calls ? A.window.__ttokttokNet.calls : [])
    .filter((u) => !/ttokttok\.test|49-247-132-133\.sslip\.io/.test(u));
  ok('V91-50 외부 요청 없음(OTP 서버 제외)', calls.length === 0, calls.slice(0, 2).join(' | '));

  console.log('\n=== v92 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { console.log('FAILURES:'); fails.forEach((f) => console.log(' - ' + f)); process.exitCode = 1; }
})().catch((e) => { console.error(e); process.exitCode = 1; });
