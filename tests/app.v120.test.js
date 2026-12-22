#!/usr/bin/env node
/*
 * 똑똑쌤 v154 — 시트·모달 통합 정리 + 환자 5탭 흐름 + 서버 예약 연동(본인 조회·변경)
 * 실행: cd tests && node --max-old-space-size=2600 app.v120.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 중복 시트 통합: 일정 변경+고정 스케줄(→#tpPat103), 평가지+평가 기록(→#assessSheet),
 *     지원서 상세+보완 요청(→#appSheet), 중간 메뉴(#mpRec100Sheet) 제거, 모달 44→40
 *   · 환자 5탭 '기록': 제목·라벨, 고객 화면에는 '일지 쓰기' 탭을 두지 않는다
 *   · 서버 연동: TT_INTAKE.mine/change/syncMine 훅, window.__ttIntakeSync120, 비밀값 0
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
      if (o.devtools !== false) w.__TT_DEVTOOLS__ = true;
      w.matchMedia = (q) => ({ media: q, matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
    }
  });
  return { dom, window: dom.window, doc: dom.window.document };
}
async function boot(o) {
  const ctx = makeDom(o);
  const until = Date.now() + 40000;
  while (!ctx.window.__ttokttokBooted && Date.now() < until) await sleep(30);
  await sleep(350);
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
  /* ── 0) 버전·정적 계약 ─────────────────────────────────────────── */
  ok('A1 meta v120', /<meta name="app-version" content="v158">/.test(HTML));
  ok('A2 템플릿도 v120', /<meta name="app-version" content="v158">/.test(TPL));
  const dia = (HTML.match(/class="(?:sheet-backdrop|backdrop)[^"]*"/g) || []).length;
  ok('A3 시트·모달 42개 이하(통합 전 44 · v155 상담 신청 시트 + v158 선생님 FAQ 1 추가)', dia <= 42 && dia >= 30, dia);
  ok('A4 제거한 중복 시트 id 없음', !/id="mpRec100Sheet"/.test(HTML) && !/id="tpPatSched103"/.test(HTML) && !/id="tpPatRepeat103"/.test(HTML));
  ok('A5 통합 시트 #tpPat103 존재', /class="sheet-backdrop" id="tpPat103"/.test(HTML) && /data-tp103tab="sched"/.test(HTML) && /data-tp103tab="repeat"/.test(HTML));
  ok('A6 평가 기록은 #assessSheet 안 패널', /<section id="assessHistorySheet" class="as81-histpane"/.test(HTML) && !/class="sheet-backdrop[^"]*" id="assessHistorySheet"/.test(HTML));
  ok('A7 보완 요청은 #appSheet 안 패널', /<section id="rejectSheet" class="reject-pane"/.test(HTML) && !/class="sheet-backdrop[^"]*" id="rejectSheet"/.test(HTML));
  ok('A8 비밀값 0 — 문자 공유토큰·X-Notify-Token 없음', !/ttn_[0-9a-f]{16,}/.test(HTML) && !/X-Notify-Token/.test(HTML) && !/NOTIFY_TOKEN/.test(HTML));

  /* ── 1) 고객 화면 — 5탭·기록·통합 시트 흐름 ─────────────────────── */
  const C = await boot();
  const cw = C.window, cdoc = C.doc, c = helpers(cw, cdoc);
  ok('B1 부팅 오류 0', !!(cw.__ttokttokBooted));
  ok('B2 하단 5탭 = 홈·선생님·예약·기록·내 정보',
    c.$$('.tabbar[data-mode="customer"] .tabbtn').map((b) => b.getAttribute('aria-label')).join(',') === '홈,선생님,예약,기록,내 정보',
    c.$$('.tabbar[data-mode="customer"] .tabbtn').map((b) => b.getAttribute('aria-label')));
  c.click(c.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="journal"]'));
  await sleep(120);
  ok('B3 기록 탭 제목·라벨', c.$('#screen-journal').getAttribute('aria-label') === '기록' && /기록/.test(c.text('#screen-journal h1')));
  ok('B4 고객 화면은 읽기 전용 — 일지 쓰기 탭 숨김',
    c.$('#journalSub107 [data-js107="write"]').hidden === true && c.$('#journalSub107 [data-js107="read"]').hidden === false);
  ok('B5 고객 화면에 선생님 시점 전환 숨김', c.$('#journalRoleSeg').hidden === true && c.$('#journal').classList.contains('is-guardian'));

  /* 통합 1: 내 정보 평가·동의 기록 → 바로 평가 기록 시트(중간 메뉴 없음) */
  c.click(c.$('.tabbar[data-mode="customer"] .tabbtn[data-tab="mypage"]'));
  await sleep(100);
  c.click(c.$('#mpRec100'));
  await sleep(120);
  ok('B6 #mpRec100 → 평가 기록 시트 열림(중간 메뉴 제거)',
    c.$('#assessSheet').classList.contains('is-open') && c.$('#assessHistorySheet').classList.contains('is-open') &&
    c.$('#as81FormPane').hidden === true);
  ok('B7 평가 기록 안에 전자 동의·위탁계약 행', !!c.$('#assessHistorySheet #mpContractRow81'));
  cdoc.dispatchEvent(new cw.KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true }));
  await sleep(80);
  ok('B8 Escape → 평가 시트 닫힘', !c.$('#assessSheet').classList.contains('is-open'));

  /* 통합 2: 평가지 ↔ 평가 기록 탭 전환 */
  const V = cw.__ttokttokV81;
  ok('B9 v81 훅·시트 탭 존재', !!V && c.$$('#as81Tabs [data-as81tab]').length === 2);
  V.open('follow');
  await sleep(60);
  ok('B10 평가지 탭이 열리면 기록 패널은 닫힘', c.$('#assessSheet').classList.contains('is-open') &&
    c.$('#as81FormPane').hidden === false && !c.$('#assessHistorySheet').classList.contains('is-open'));
  c.click(c.$('#as81Tabs [data-as81tab="hist"]'));
  await sleep(60);
  ok('B11 평가 기록 탭으로 전환', c.$('#as81FormPane').hidden === true && c.$('#assessHistorySheet').classList.contains('is-open') &&
    c.$$('#as81HistoryBody .as81-hist').length >= 1);

  /* 통합 3: #tpPat103 구조(두 탭·두 패널) */
  ok('B12 일정·고정 스케줄 한 시트 두 탭', c.$$('#tpPat103 [data-tp103tab]').length === 2 &&
    c.$$('#tpPat103 [data-tp103pane]').length === 2 && !!c.$('#tpPat103 #tpPatSchedDates103') && !!c.$('#tpPat103 #tpPatWeek103'));

  /* 통합 4: 지원서 상세 안 보완 요청 패널 */
  ok('B13 지원서 시트 안에 보완 요청 패널', !!c.$('#appSheet #rejectSheet') && c.$$('#appSheet [data-admin-reject]').length === 0);

  /* ── 2) 선생님 모드 — 일지 쓰기 탭과 스케줄 시트 ───────────────── */
  const T = await boot();
  const tw = T.window, tdoc = T.doc, t = helpers(tw, tdoc);
  tw.__ttokttokSetRole && tw.__ttokttokSetRole('therapist');
  await sleep(200);
  t.click(tdoc.querySelector('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-journal"]'));
  await sleep(120);
  ok('C1 선생님 모드에는 일지 쓰기 탭 보인다', t.$('#journalSub107 [data-js107="write"]').hidden === false);
  ok('C2 v120 훅 노출(window.__ttIntakeSync120)', typeof tw.__ttIntakeSync120 === 'function');

  /* ── 3) 서버 예약 연동 훅 ──────────────────────────────────────── */
  const api = tw.__ttokttokIntake80api || {};
  ok('D1 TT_INTAKE 훅 — mine·change·syncMine', typeof api.mine === 'function' && typeof api.change === 'function' && typeof api.syncMine === 'function');
  ok('D2 예약 신청에 localNo·dateIso·time 싣는다', /localNo: no, dateIso: bk\.dateIso \|\| '', time: bk\.time \|\| ''/.test(HTML));
  ok('D3 서버 접수번호를 예약에 남긴다(serverId)', /rb\.serverId = r\.id/.test(HTML) && /serverSyncedAt/.test(HTML));
  ok('D4 일정 변경·취소를 서버에 보낸다', /TT_INTAKE\.change\(b\.serverId, 'reschedule'/.test(HTML) && /TT_INTAKE\.change\(b\.serverId, 'cancel'/.test(HTML));
  const syncRes = await tw.__ttIntakeSync120();
  ok('D5 jsdom 에서 동기화는 가짜 응답으로 안전하게 끝난다', syncRes && syncRes.ok !== undefined, JSON.stringify(syncRes));
  const chg = await api.change('BK-TEST', 'cancel', {});
  ok('D6 세션 없는 변경 요청은 no_session', chg && chg.ok === false, JSON.stringify(chg));

  /* ── 4) 시연·테스트 진입점 격리(스토어 앱 기준) ──────────────────── */
  const G = await boot({ search: '?auth=demo&test=1', devtools: false });
  const gw = G.window;
  ok('E1 개발 플래그 없는 ?auth=demo·?test=1 은 열리지 않는다', gw.__ttokttokDevtools !== true &&
    !(gw.__ttokttokModel && gw.__ttokttokModel.testMode === true));

  console.log('\n=== v120 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { console.log(fails.map((x) => '  ✗ ' + x).join('\n')); process.exit(1); }
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(2); });
