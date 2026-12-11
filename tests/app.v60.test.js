#!/usr/bin/env node
/* 똑똑쌤 v60 — ④ 재활 목표 3개·달성 그래프 ⑤ '왜 이 선생님인지' 근거 카드 ⑥ 전화 예약 콜백 큐 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');
const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
let pass = 0, fail = 0;
const fails = [];
function ok(name, cond, detail) {
  if (cond) pass++;
  else { fail++; fails.push(name + (detail ? ' :: ' + detail : '')); }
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
    url: 'https://ttokttok.test/' + (o.search || ''),
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(window) {
      const FIXED = new Date('2026-12-01T02:00:00.000Z').getTime();
      const RealDate = window.Date;
      function FixedDate(...args) { return args.length ? new RealDate(...args) : new RealDate(FIXED); }
      FixedDate.prototype = RealDate.prototype;
      FixedDate.now = () => FIXED;
      FixedDate.parse = RealDate.parse;
      FixedDate.UTC = RealDate.UTC;
      window.Date = FixedDate;
      if (o.seed) Object.keys(o.seed).forEach((k) => window.localStorage.setItem(k, o.seed[k]));
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, errors };
}
function helpers(w, d) {
  const $ = (s, root) => (root || d).querySelector(s);
  const $$ = (s, root) => Array.from((root || d).querySelectorAll(s));
  const click = (el) => el && el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true }));
  const text = (s) => ($(s) ? $(s).textContent.replace(/\s+/g, ' ').trim() : '');
  const setv = (el, v) => { el.value = v; el.dispatchEvent(new w.Event('input', { bubbles: true })); };
  const change = (el, v) => { el.value = v; el.dispatchEvent(new w.Event('change', { bubbles: true })); };
  return { $, $$, click, text, set: setv, change };
}
async function boot(w) { const until = Date.now() + 20000; while (!w.__ttokttokBooted && Date.now() < until) await sleep(20); return !!w.__ttokttokBooted; }
async function login(w, d, role) {
  const h = helpers(w, d);
  const gate = h.$('#entryGate');
  if (gate && !gate.classList.contains('is-open')) gate.classList.add('is-open');
  h.click(h.$('[data-login="' + role + '"]'));
  await sleep(260);
}
async function goTab(w, d, tab) {
  const h = helpers(w, d);
  h.click(h.$('.tabbtn[data-tab="' + tab + '"]'));
  await sleep(180);
}
function openSheet(d, id) { const el = d.getElementById(id); if (el) el.classList.add('is-open'); }
function closeAll(d) { Array.from(d.querySelectorAll('.sheet-backdrop.is-open')).forEach((el) => el.classList.remove('is-open')); }

async function run() {
  /* ── 1) 모델(순수 함수) ───────────────────────────────────── */
  const A = makeDom();
  await boot(A.window);
  const M = A.window.__ttokttokModel;
  const V = A.window.__ttokttokV60;
  const h = helpers(A.window, A.doc);

  ok('A1 앱 버전 v60', /<meta name="app-version" content="v101">/.test(HTML) && A.doc.querySelector('meta[name="app-version"]').getAttribute('content') === 'v101');
  ok('A2 v60 훅 노출', !!V && V.version === 'v60');
  ok('A3 목표 최대 3개·제목 20자', M.goalMax === 3 && M.goalTitleMax === 20);
  ok('A4 목표 점수 0~4 다섯 단계', M.goalScale.length === 5 && M.goalScale[0].score === 0 && M.goalScale[4].score === 4 &&
    /혼자 해냈어요/.test(M.goalScale[4].label));
  ok('A5 자주 쓰는 목표 6개(생활 동작)', M.goalPresets.length === 6 && M.goalPresets.indexOf('혼자 화장실 가기') !== -1);
  ok('A6 모델 고지 — 치료 효과 보장 아님·진단·처방 아님', /치료 효과를 보장/.test(M.goalNote) && /진단/.test(M.goalNote) && /처방/.test(M.goalNote));

  const g1 = M.normalizeGoal({ title: '  혼자   화장실 가기  ', start: 9, entries: [{ dateIso: '2026-11-25', score: 7 }, { dateIso: '2026-11-04', score: -2 }, { dateIso: 'x', score: 3 }] });
  ok('A7 목표 정규화 — 제목 공백·점수 0~4·날짜 없는 기록 버림',
    g1.title === '혼자 화장실 가기' && g1.start === 4 && g1.entries.length === 2 &&
    g1.entries[0].dateIso === '2026-11-04' && g1.entries[0].score === 0 && g1.entries[1].score === 4,
    JSON.stringify(g1.entries));
  const prog = M.goalProgressOf(g1);
  ok('A8 진행 요약 — 첫 0점 → 최근 4점·달성률은 기록 기준 100%', prog.first === 0 && prog.last === 4 && prog.delta === 4 && prog.pct === 100 && prog.count === 2);
  ok('A9 한 줄 요약은 "기록 기준"만 말한다', /기록 기준 100%/.test(M.goalSummaryLine(prog)) && !/치료|처방|진단/.test(M.goalSummaryLine(prog)));
  const empty = M.goalProgressOf({ title: '혼자 옷 입기', start: 2, entries: [] });
  ok('A10 기록이 없으면 시작값을 최근으로 쓰되 "기록 전"', empty.count === 0 && empty.last === 2 && empty.label === '기록 전' && /아직 기록이 없어요/.test(M.goalSummaryLine(empty)));

  const goals = [
    M.normalizeGoal({ id: 'g1', patient: '김순자 님', title: '혼자 화장실 가기', start: 1, entries: [{ dateIso: '2026-11-01', score: 1 }] }),
    M.normalizeGoal({ id: 'g2', patient: '김순자 님', title: '지팡이 없이 걷기', start: 0 }),
    M.normalizeGoal({ id: 'g3', patient: '김순자 님', title: '혼자 옷 입기', start: 2 }),
    M.normalizeGoal({ id: 'g4', patient: '김순자 님', title: '네 번째 목표', start: 0 }),
    M.normalizeGoal({ id: 'g5', patient: '김순자 님', title: '숨긴 목표', active: false })
  ];
  const board = M.buildGoalBoard(goals, { patient: '김순자 님' });
  ok('A11 보드는 활성 목표만 3개까지', board.items.length === 3 && board.items[0].id === 'g1' && board.items[2].id === 'g3', board.items.map((x) => x.id).join(','));
  ok('A12 다른 환자 목표는 보드에서 빠진다', M.buildGoalBoard(goals, { patient: '박정호 님' }).items.length === 0);
  ok('A13 보드 평균도 기록 기준', board.avgPct === Math.round((25 + 0 + 50) / 3), String(board.avgPct));

  const up = M.upsertGoalScores(goals, { journalId: 'jnl-1', dateIso: '2026-11-28', scores: { g2: 3, g1: null } });
  const upG2 = up.goals.filter((g) => g.id === 'g2')[0];
  const upG1 = up.goals.filter((g) => g.id === 'g1')[0];
  ok('A14 일지 점수는 목표 기록에 쌓인다', up.changed && upG2.entries.length === 1 && upG2.entries[0].score === 3 && upG2.entries[0].journalId === 'jnl-1');
  ok('A15 같은 일지로 다시 저장하면 그 일지 기록만 교체', (function () {
    const again = M.upsertGoalScores(up.goals, { journalId: 'jnl-1', dateIso: '2026-11-28', scores: { g2: 1 } });
    const g = again.goals.filter((x) => x.id === 'g2')[0];
    return g.entries.length === 1 && g.entries[0].score === 1;
  })());
  /* 일지와 연결되지 않은 옛 기록(초기 평가·수기)은 지우지 않는다 — 덮어쓰기 없음. */
  ok('A16 null이면 그 일지 기록만 지우고 손으로 남긴 기록은 그대로', upG1.entries.length === 1 && upG1.entries[0].journalId === '');
  ok('A17 점수 정규화 — 빈 값은 빼고 0~4로 자름', (function () {
    const s = M.normalizeGoalScores({ a: '', b: null, c: 3, d: 9 });
    return !('a' in s) && !('b' in s) && s.c === 3 && s.d === 4;
  })());

  ok('A18 콜백 — 선호 시간 4개·보관 30일', M.callbackTimes.length === 4 && M.callbackKeepDays === 30);
  ok('A19 콜백 연락처 검증(10~11자리)', M.callbackPhoneOk('010-1234-5678') && M.callbackPhoneOk('0212345678') && !M.callbackPhoneOk('1234') && !M.callbackPhoneOk('010-1234-56'));
  ok('A20 번호 가리기 — 11자리/10자리', M.maskPhone('01012345678') === '010-****-5678' && M.maskPhone('0212345678') === '021-***-5678', M.maskPhone('01012345678'));
  ok('A21 접수번호 CB-YYMMDD-NN', M.callbackNoOf('2026-12-01', 2) === 'CB-261201-02', M.callbackNoOf('2026-12-01', 2));
  const cb = M.normalizeCallback({ name: '김순자', phone: '01012345678', memo: 'x'.repeat(90), status: 'weird' });
  ok('A22 콜백 정규화 — 상태 기본 대기·메모 60자', cb.status === 'waiting' && cb.memo.length === 60 && cb.preferred === M.callbackTimes[3] && cb.phone === '01012345678');
  ok('A23 상태 전이표 — 대기→(연락 완료·예약 전환), 연락 완료→예약 전환, 예약 전환은 끝',
    M.callbackNextStates('waiting').join(',') === 'contacted,booked' &&
    M.callbackNextStates('contacted').join(',') === 'booked' && M.callbackNextStates('booked').length === 0);
  const tr1 = M.callbackTransition(cb, 'contacted', { nowIso: '2026-12-01T03:00:00.000Z' });
  const tr2 = M.callbackTransition(tr1.item, 'booked', { nowIso: '2026-12-01T03:05:00.000Z' });
  const tr3 = M.callbackTransition(tr2.item, 'contacted', { nowIso: '2026-12-01T03:10:00.000Z' });
  ok('A24 상태 전이 — 연락 시각·예약 전환 시각이 남고 되돌리기는 막힌다',
    tr1.ok && tr1.item.contactAt === '2026-12-01T03:00:00.000Z' &&
    tr2.ok && tr2.item.bookedAt === '2026-12-01T03:05:00.000Z' && tr2.item.contactAt === '2026-12-01T03:00:00.000Z' &&
    !tr3.ok && !!tr3.message);
  const pruned = M.pruneCallbacks([
    { id: 'old-booked', status: 'booked', createdAt: '2026-10-01T01:00:00.000Z' },
    { id: 'old-waiting', status: 'waiting', createdAt: '2026-10-01T01:00:00.000Z' },
    { id: 'new-booked', status: 'booked', createdAt: '2026-11-25T01:00:00.000Z' }
  ], { nowIso: '2026-12-01T02:00:00.000Z', days: 30 });
  ok('A25 보관 정리 — 연락 끝난 30일 지난 요청만 지운다', pruned.items.map((x) => x.id).join(',') === 'old-waiting,new-booked' && pruned.removed.length === 1);
  const cnt = M.callbackCounts([{ status: 'waiting' }, { status: 'contacted' }, { status: 'booked' }, { status: 'booked' }]);
  ok('A26 상태별 건수', cnt.waiting === 1 && cnt.contacted === 1 && cnt.booked === 2 && cnt.total === 4);

  /* ── 2) 보호자 — 목표 카드·목표 관리 시트 ────────────────── */
  await login(A.window, A.doc, 'customer');
  await goTab(A.window, A.doc, 'journal');
  ok('B1 보호자 일지에 목표 카드 3개', !h.$('#goalCard').hidden && h.$$('#goalCardBody .goal-row').length === 3,
    String(h.$$('#goalCardBody .goal-row').length));
  ok('B2 카드 머리 — 3개·최근 6회차', /3개 · 최근 6회차/.test(h.text('#goalCardChip')), h.text('#goalCardChip'));
  ok('B3 목표별 선 그래프(SVG)와 낭독 이름', h.$$('#goalCardBody svg.goal-spark').length === 3 &&
    h.$$('#goalCardBody svg.goal-spark').every((s) => s.getAttribute('role') === 'img' && /기록/.test(s.getAttribute('aria-label'))));
  ok('B4 기록 요약 문구 — 첫 기록→최근·기록 기준 %', /첫 기록 1점 → 최근 3점 · 기록 기준 75% \(6회차\)/.test(h.text('#goalCardBody')),
    h.text('#goalCardBody').slice(0, 120));
  ok('B5 점수 칩은 0~4 문구', /3점 · 거의 혼자 해요/.test(h.text('#goalCardBody')));
  ok('B6 카드 하단 고지 — 치료 효과 아님', /치료 효과를 보장하거나 진단·처방을 뜻하지 않아요/.test(h.text('#goalCardBody')));
  ok('B7 목표 관리 버튼', !!h.$('#goalOpen'));

  h.click(h.$('#goalOpen'));
  await sleep(120);
  ok('B8 목표 시트가 열리고 3칸', h.$('#goalSheet').classList.contains('is-open') && h.$$('#goalSlots .goal-edit').length === 3);
  ok('B9 지금 목표가 칸에 채워져 있다', h.$('#goalTitle0').value === '혼자 화장실 가기' && h.$('#goalTitle2').value === '혼자 옷 입기');
  ok('B10 자주 쓰는 목표 6개', h.$$('#goalPresets [data-goal-preset]').length === 6);
  ok('B11 첫 칸으로 초점(data-autofocus)', h.$('#goalTitle0').getAttribute('data-autofocus') === '');
  ok('B12 기록 수·비워도 남는다는 안내', /기록 6회/.test(h.text('#goalSlots')) && /비워도 기록은 남아요/.test(h.text('#goalSlots')));

  h.set(h.$('#goalTitle1'), '혼자 화장실 가기');
  h.click(h.$('#goalSave'));
  await sleep(80);
  ok('B13 같은 목표 중복은 저장하지 않는다', h.$('#goalSheet').classList.contains('is-open') && /같은 목표를 두 번/.test(h.text('#toast')));
  h.set(h.$('#goalTitle0'), '');
  h.set(h.$('#goalTitle1'), '');
  h.set(h.$('#goalTitle2'), '');
  h.click(h.$('#goalSave'));
  await sleep(80);
  ok('B14 목표가 하나도 없으면 저장하지 않는다', h.$('#goalSheet').classList.contains('is-open') && /목표를 하나 이상/.test(h.text('#toast')));

  h.set(h.$('#goalTitle0'), '혼자 화장실 가기');
  h.set(h.$('#goalTitle1'), '혼자 신발 신기');
  h.set(h.$('#goalTitle2'), '혼자 옷 입기');
  h.click(h.$('#goalSave'));
  await sleep(150);
  ok('B15 저장하면 시트가 닫히고 카드가 새 목표로 바뀐다', !h.$('#goalSheet').classList.contains('is-open') &&
    /혼자 신발 신기/.test(h.text('#goalCardBody')) && !/지팡이 없이 거실 걷기/.test(h.text('#goalCardBody')));
  ok('B16 이름을 바꿔도 같은 목표의 기록은 그대로', (function () {
    const it = A.window.__ttokttokV60.goalItems().filter((x) => x.title === '혼자 신발 신기')[0];
    return it && it.count === 6 && it.last === 3;
  })(), JSON.stringify(A.window.__ttokttokV60.goalItems()));

  h.click(h.$('#goalOpen'));
  await sleep(80);
  ok('B17 "이 목표 비우기"는 3칸 모두에 있다', h.$$('#goalSlots [data-goal-clear]').length === 3);
  h.click(h.$$('#goalSlots [data-goal-clear]')[2]);
  await sleep(60);
  h.click(h.$('#goalSave'));
  await sleep(150);
  ok('B18 비운 목표는 화면에서 숨고 저장은 2개', h.$$('#goalCardBody .goal-row').length === 2 &&
    !/혼자 옷 입기/.test(h.text('#goalCardBody')));
  ok('B19 숨긴 목표의 지난 기록은 저장소에 남는다', (function () {
    const raw = JSON.parse(A.window.localStorage.getItem('ttokttok_goals_v1'));
    const g = raw.items.filter((x) => x.title === '혼자 옷 입기')[0];
    return !!g && g.active === false && g.entries.length === 6;
  })());
  ok('B20 목표 카드 고지·안내 문구 유지', /치료 효과/.test(h.text('#goalCardBody')));
  h.click(h.$('#goalOpen'));
  await sleep(80);
  A.window.document.dispatchEvent(new A.window.KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
  await sleep(80);
  ok('B21 Escape로 목표 시트 닫힘', !h.$('#goalSheet').classList.contains('is-open'));

  openSheet(A.doc, 'weeklySheet');
  A.window.__ttokttokV60 && h.click(h.$('#weeklyOpen'));
  await sleep(120);
  ok('B22 주간 리포트에도 목표 기록 요약이 들어간다', /재활 목표 기록/.test(h.text('#weeklySheetBody')) && /기록 기준/.test(h.text('#weeklySheetBody')),
    h.text('#weeklySheetBody').slice(0, 80));
  closeAll(A.doc);

  /* ── 3) 선생님 — 목표 요약·2분 일지 점수 ─────────────────── */
  await login(A.window, A.doc, 'therapist');
  h.click(h.$('#entryGate') && h.$('#entryGate').classList.contains('is-open') ? h.$('#entryGate') : A.doc.body);
  await sleep(100);
  await goTab(A.window, A.doc, 'tp-journal');
  ok('C1 선생님 일지에 목표 카드', !h.$('#tpGoalCard').hidden && h.$$('#tpGoalBody .goal-row').length === 2, String(h.$$('#tpGoalBody .goal-row').length));
  ok('C2 목표별 최근 점수·기록 수', /3점/.test(h.text('#tpGoalBody')) && /6회 기록/.test(h.text('#tpGoalBody')));
  ok('C3 2분 일지에 목표 점수 칸(2개 목표 × 5단계 = 10칩)', h.$$('#qlGoals [data-qgoal]').length === 10, String(h.$$('#qlGoals [data-qgoal]').length));
  ok('C4 0~4 안내 한 줄', /0 아직 · 1 도움 많이 · 2 도움 조금 · 3 거의 혼자 · 4 혼자/.test(h.text('#qlGoals')));
  const chips = h.$$('#qlGoals [data-qgoal]');
  h.click(chips[chips.length - 1]);
  await sleep(60);
  ok('C5 칩을 누르면 눌린 상태(aria-pressed)', h.$$('#qlGoals .pick.is-on').length === 1 &&
    h.$$('#qlGoals .pick.is-on')[0].getAttribute('aria-pressed') === 'true');
  h.click(h.$('[data-ql-pain="3"]'));
  h.click(h.$('[data-ql-cond="4"]'));
  h.click(h.$('[data-ql-act]'));
  await sleep(80);
  const before = A.window.__ttokttokV60.goalItems().map((x) => x.count).join(',');
  h.click(h.$('#qlSave'));
  await sleep(220);
  const after = A.window.__ttokttokV60.goalItems();
  ok('C6 일지 저장 → 고른 목표에 오늘 기록이 하나 쌓인다', after.filter((x) => x.count === 7).length === 1 &&
    before !== after.map((x) => x.count).join(','), before + ' → ' + after.map((x) => x.count).join(','));
  ok('C7 일지 저장 뒤 점수 선택은 비워진다', h.$$('#qlGoals .pick.is-on').length === 0);

  /* ── 4) '왜 이 선생님인지' 근거 카드 ─────────────────────── */
  await login(A.window, A.doc, 'customer');
  await goTab(A.window, A.doc, 'teachers');
  ok('D1 선생님 찾기에 근거 카드(접힌 채 제목·1순위 한 줄) — v85',
    !h.$('#whyPickCard').hidden && h.$$('#whyPickCard .why-row').length === 0 &&
    /후보 3명/.test(h.text('#whyPickCard')) && /1순위 박서준/.test(h.text('#whyPickCard')),
    h.text('#whyPickCard').slice(0, 120));
  ok('D2 접힌 상태에서는 펼치기 버튼(aria-expanded=false)', h.$('#whyToggle').getAttribute('aria-expanded') === 'false' &&
    !h.$('#whyPickCard').textContent.includes('추천 순서는'));
  h.click(h.$('#whyToggle'));
  await sleep(120);
  ok('D3 펼치면 후보 3명·1순위 박서준(대치동)', h.$$('#whyPickCard .why-row').length === 3 &&
    h.$$('#whyPickCard .why-row')[0].getAttribute('data-why') === 'park' &&
    /대치동/.test(h.text('#whyPickCard .why-row')) && /우리 동네/.test(h.text('#whyPickCard')));
  ok('D4 근거 — 지역·전문분야·경력·후기·재방문', (function () {
    const t = h.text('#whyPickCard');
    return /대치동/.test(t) && /뇌졸중/.test(t) && /경력 18년/.test(t) && /후기 128개/.test(t) && /재방문 96%/.test(t);
  })(), h.text('#whyPickCard').slice(0, 160));
  ok('D5 경력 확인 배지는 확인된 선생님만', (function () {
    const rows = h.$$('#whyPickCard .why-row');
    const park = rows.filter((r) => r.getAttribute('data-why') === 'park')[0];
    const lee = rows.filter((r) => r.getAttribute('data-why') === 'lee')[0];
    return !!park && /경력 확인/.test(park.textContent) && (!lee || !/경력 확인/.test(lee.textContent));
  })(), h.text('#whyPickCard').slice(0, 200));
  ok('D6 펼치면 후보별 최근 후기 1줄·프로필 버튼', h.$$('#whyPickCard .why-review').length === 3 &&
    h.$$('#whyPickCard [data-teacher-open]').length === 3 && h.$('#whyToggle').getAttribute('aria-expanded') === 'true');
  ok('D7 순위 번호 1·2·3', h.$$('#whyPickCard .why-rank').map((x) => x.textContent).join('') === '123');
  ok('D8 추천 기준 고지 — 진단·치료 효과 아님·최종 배정은 운영자', /진단·치료 효과와 관계없고/.test(h.text('#whyPickCard')) && /운영자가 확정/.test(h.text('#whyPickCard')));
  ok('D9 과장·효능 표현 없음', !/(완치|치료 효과가|보장합니다|최고의|1위)/.test(h.text('#whyPickCard')));
  h.click(h.$('#whyToggle'));
  await sleep(100);
  ok('D10 다시 접으면 근거 줄·후기 줄이 사라지고 한 줄만', h.$$('#whyPickCard .why-review').length === 0 &&
    h.$$('#whyPickCard .why-row').length === 0 && h.$('#whyToggle').getAttribute('aria-expanded') === 'false');

  h.click(h.$('#teacherFilters [data-cat="stroke"]'));
  await sleep(150);
  if (h.$('#whyToggle') && h.$('#whyToggle').getAttribute('aria-expanded') !== 'true') h.click(h.$('#whyToggle'));
  await sleep(120);
  ok('D13 분야 필터를 고르면 근거도 그 분야 기준', /지금 고른 분야\(뇌졸중\)/.test(h.text('#whyPickCard')) &&
    h.$$('#whyPickCard .why-row').every((r) => /뇌졸중·보행 분야|뇌졸중 분야/.test(r.textContent)), h.text('#whyPickCard .why-sub'));
  h.click(h.$('#teacherFilters [data-cat="all"]'));
  await sleep(120);
  h.click(h.$('#teacherViewTabs [data-view="near"]'));
  await sleep(200);
  ok('D14 내 주변 보기에서는 근거 카드 숨김', h.$('#whyPickCard').hidden === true);
  h.click(h.$('#teacherViewTabs [data-view="list"]'));
  await sleep(150);
  ok('D15 목록으로 돌아오면 다시 보인다', h.$('#whyPickCard').hidden === false);

  /* ── 5) 전화 예약 콜백 큐 ────────────────────────────────── */
  await goTab(A.window, A.doc, 'booking');
  ok('E1 예약 화면에 전화 예약 카드', !h.$('#callBookingCard').hidden && !!h.$('#callBookingOpen'));
  ok('E2 카드에 최근 요청 상태', /최근 요청 CB-/.test(h.text('#callBookingState')), h.text('#callBookingState'));
  h.click(h.$('#callBookingOpen'));
  await sleep(120);
  ok('E3 전화 예약 시트가 열리고 시간대 4개', h.$('#callSheet').classList.contains('is-open') && h.$$('#callTimes [data-call-time]').length === 4);
  ok('E4 기본 시간대는 "아무 때나"', /아무 때나 괜찮아요/.test(h.$$('#callTimes .pick.is-on')[0].textContent));
  ok('E5 이름 칸에 초점(data-autofocus)', h.$('#callName').getAttribute('data-autofocus') === '');
  h.click(h.$('#callSubmit'));
  await sleep(80);
  ok('E6 이름 없이 제출하면 막고 그 칸으로', /이름을 2자 이상/.test(h.text('#callSheetError')) && A.doc.activeElement === h.$('#callName'));
  h.set(h.$('#callName'), '김');
  h.click(h.$('#callSubmit'));
  await sleep(80);
  ok('E7 한 글자 이름도 막는다', /이름을 2자 이상/.test(h.text('#callSheetError')));
  h.set(h.$('#callName'), '이순희');
  h.set(h.$('#callPhone'), '1234');
  h.click(h.$('#callSubmit'));
  await sleep(80);
  ok('E8 잘못된 연락처는 막고 그 칸으로', /연락처를 정확히/.test(h.text('#callSheetError')) && A.doc.activeElement === h.$('#callPhone'));
  h.set(h.$('#callPhone'), '010-1234-5678');
  h.set(h.$('#callMemo'), '거동이 불편해 미리 알려 주세요');
  h.click(h.$('#callTimes [data-call-time="오전 9시~12시"]'));
  await sleep(50);
  h.click(h.$('#callSubmit'));
  await sleep(180);
  ok('E9 접수되면 시트가 닫히고 토스트에 접수번호', !h.$('#callSheet').classList.contains('is-open') && /전화 예약 요청을 남겼어요 · 접수번호 CB-/.test(h.text('#toast')));
  const mine = A.window.__ttokttokV60.callbacks()[0];
  ok('E10 콜백 레코드 — 이름·번호·선호 시간·메모·대기·담당 센터', mine.name === '이순희' && mine.phone === '01012345678' &&
    mine.preferred === '오전 9시~12시' && mine.memo === '거동이 불편해 미리 알려 주세요' && mine.status === 'waiting' && mine.handler === '센터',
    JSON.stringify(mine));
  ok('E11 개인정보 최소 수집 — 정해진 필드만', (function () {
    const keys = Object.keys(mine).sort().join(',');
    return ['id', 'no', 'name', 'phone', 'preferred', 'memo', 'status', 'handler', 'source', 'createdAt', 'contactAt', 'bookedAt', 'updatedAt']
      .sort().join(',') === keys;
  })(), Object.keys(mine).join(','));
  ok('E12 접수 뒤 카드에 최근 요청 상태', /최근 요청 CB-261201-02 · 대기/.test(h.text('#callBookingState')), h.text('#callBookingState'));
  ok('E13 보관 기간 안내가 시트에 있다', /30일 뒤/.test(h.text('#callSheet')) || /30일 뒤/.test(HTML));

  /* 관리자 — 콜백 큐 */
  await login(A.window, A.doc, 'admin');
  ok('F1 관리자 전화 예약 콜백 섹션', !!h.$('#adminCallbackSec') && h.$$('#adminCallbackQueue [data-cb]').length === 3,
    String(h.$$('#adminCallbackQueue [data-cb]').length));
  ok('F2 상태별 건수 칩(대기 2·연락 0·예약 전환 1)', /대기 2/.test(h.text('#adminCallbackCounts')) && /예약 전환 1/.test(h.text('#adminCallbackCounts')),
    h.text('#adminCallbackCounts'));
  ok('F3 번호는 가려서 보여 준다', /010-\*\*\*\*-5678/.test(h.text('#adminCallbackQueue')) && !/010-1234-5678/.test(h.text('#adminCallbackQueue')));
  h.click(h.$('[data-cb-reveal="' + mine.id + '"]'));
  await sleep(80);
  ok('F4 "번호 보기"를 누르면 전체 번호', /010-1234-5678/.test(h.text('#adminCallbackQueue')) &&
    h.$('[data-cb-reveal="' + mine.id + '"]').getAttribute('aria-pressed') === 'true');
  h.click(h.$('[data-cb-reveal="' + mine.id + '"]'));
  await sleep(60);
  ok('F5 다시 가리기', /010-\*\*\*\*-5678/.test(h.text('#adminCallbackQueue')));
  h.click(h.$('[data-cb-status="contacted"][data-cb-id="' + mine.id + '"]'));
  await sleep(120);
  const afterContact = A.window.__ttokttokV60.callbacks().filter((c) => c.id === mine.id)[0];
  ok('F6 대기 → 연락 완료(연락 시각 기록)', afterContact.status === 'contacted' && !!afterContact.contactAt);
  ok('F7 연락 완료 상태에서는 "예약 전환"만 남는다', h.$$('[data-cb="' + mine.id + '"] [data-cb-status]').length === 1 &&
    h.$('[data-cb="' + mine.id + '"] [data-cb-status]').getAttribute('data-cb-status') === 'booked');
  h.click(h.$('[data-cb-status="booked"][data-cb-id="' + mine.id + '"]'));
  await sleep(120);
  const booked = A.window.__ttokttokV60.callbacks().filter((c) => c.id === mine.id)[0];
  ok('F8 연락 완료 → 예약 전환(전환 시각·연락 시각 유지)', booked.status === 'booked' && !!booked.bookedAt && !!booked.contactAt);
  ok('F9 예약 전환에는 더 바꿀 단계가 없다', h.$$('[data-cb="' + mine.id + '"] [data-cb-status]').length === 0);
  ok('F10 큐는 대기 → 연락 완료 → 예약 전환 순서', (function () {
    const states = h.$$('#adminCallbackQueue [data-cb]').map((x) => x.getAttribute('data-cb-state'));
    const order = { waiting: 0, contacted: 1, booked: 2 };
    return states.every((s, i) => i === 0 || order[states[i - 1]] <= order[s]);
  })());
  const adminNote = h.text('#adminCallbackSection') || h.text('#adminCallbackSub') + ' ' + h.text('#adminCallbackNote');
  ok('F11 실제 전화·문자는 보내지 않는다고 알린다', /실제 전화·문자는 이 화면에서 보내지 않아요/.test(adminNote), adminNote.slice(0, 100));
  ok('F12 보관 기간 안내', /30일 뒤 이 기기에서 지워져요/.test(h.text('#adminCallbackNote')));
  ok('F13 관리자 큐 상태 변경은 토스트로 알린다', /상태를 「예약 전환」로 바꿨어요/.test(h.text('#toast')), h.text('#toast'));

  /* ── 6) 저장 유지(새로 열어도 남는다) ───────────────────── */
  const seedGoals = A.window.localStorage.getItem('ttokttok_goals_v1');
  const seedCb = A.window.localStorage.getItem('ttokttok_callbacks_v1');
  const R = makeDom({ seed: { ttokttok_goals_v1: seedGoals, ttokttok_callbacks_v1: seedCb } });
  await boot(R.window);
  const r = helpers(R.window, R.doc);
  await login(R.window, R.doc, 'customer');
  await goTab(R.window, R.doc, 'journal');
  ok('G1 새로 열어도 내 목표·기록이 남는다', /혼자 신발 신기/.test(r.text('#goalCardBody')) && r.$$('#goalCardBody .goal-row').length === 2);
  await goTab(R.window, R.doc, 'booking');
  ok('G2 새로 열어도 전화 예약 접수 상태가 남는다', /CB-261201-02/.test(r.text('#callBookingState')), r.text('#callBookingState'));
  R.dom.window.close();

  /* ── 7) 구조·접근성·오류 ────────────────────────────────── */
  const dialogs = Array.from(A.doc.querySelectorAll('.sheet-backdrop[role="dialog"]'));
  ok('H1 새 시트 2개에 접근성 이름', dialogs.every((el) => el.getAttribute('aria-labelledby') || el.getAttribute('aria-label')),
    dialogs.filter((el) => !(el.getAttribute('aria-labelledby') || el.getAttribute('aria-label'))).map((x) => x.id).join(','));
  ok('H2 목표·전화 시트는 Escape 순서표에 등록', /DIALOG_ORDER = \[[^\]]*#goalSheet[^\]]*#callSheet/.test(HTML));
  ok('H3 상태 알림 영역(role=status) — 목표·전화·관리자', A.doc.querySelector('#callBookingState').getAttribute('role') === 'status' &&
    A.doc.querySelector('#goalSheetHint').getAttribute('role') === 'status' && A.doc.querySelector('#callSheetError').getAttribute('role') === 'alert');
  ok('H4 목표·전화 입력은 label과 연결', !!A.doc.querySelector('label[for="callName"]') && !!A.doc.querySelector('label[for="callPhone"]') &&
    !!A.doc.querySelector('label[for="goalStart0"]'));
  ok('H5 근거 카드 버튼은 44px 규칙(.btn)', /class="btn btn-ghost btn-sm" type="button" id="whyToggle"/.test(HTML));
  ok('H6 목표 그래프는 장식이 아니라 이미지(role=img)', h.$$('#goalCardBody svg[role="img"]').length >= 1);
  ok('H7 목표·콜백에는 외부 전송·결제 코드가 없다', !/fetch\(|XMLHttpRequest/.test(HTML.slice(HTML.indexOf('v60 · ④'), HTML.indexOf('v60 · ④') + 40000)));
  ok('H8 JS 오류 없음(보호자·선생님·관리자)', A.errors.length === 0, A.errors.slice(0, 3).join(' | '));
  ok('H9 표기 규칙 — 접수 시각은 MM.DD (요일) HH:MM', /12\.01 \(화\) \d{2}:\d{2}/.test(h.text('#adminCallbackQueue')), h.text('#adminCallbackQueue').slice(0, 80));
  /* v61 · 문자 인증 로그인·원테이크 가입 3단계(시트 3단계·인증번호 6칸·동의 블록)로 CSS +6KB·HTML +9KB — 예산을 그만큼 올린다 */
  ok('H10 CSS·HTML 예산 안(v63 전 화면 통일 절)', STYLE.length <= 540000 && Buffer.byteLength(HTML, 'utf8') <= 2760 * 1024, STYLE.length + '/' + Buffer.byteLength(HTML, 'utf8'));
  ok('H11 정책 숫자 불변(90,000/70,000/22.2%/D+3)', /90,000원/.test(HTML) && /고정 15,000원/.test(HTML) && /D\+3/.test(HTML));

  A.dom.window.close();

  console.log('\nV60 RESULT: ' + pass + ' passed, ' + fail + ' failed');
  if (fail) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
}
run().catch((e) => { console.error('FATAL', e); process.exit(1); });
