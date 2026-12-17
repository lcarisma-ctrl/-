#!/usr/bin/env node
/* 똑똑쌤 v84 — 선생님 정기 스케줄(반복 규칙) · 비교표 · 디자인 마감
 *  1) 선생님이 앱에서 주간 반복 규칙을 직접 등록한다(요일 다중 + 시간대 블록 여러 개
 *     + 슬롯 단위 30/60분 + 하루 최대 건수 + 기간 한정 + 예외일).
 *  2) 등록한 규칙이 고객 예약 화면의 가능 슬롯을 그대로 정한다(즉시 반영).
 *     이미 확정된 예약은 건드리지 않고, 바꾼 내용은 이력으로 남긴다.
 *  3) 관리자 화면에서 선생님별 등록/미등록을 확인한다.
 *  4) 홈·이용안내에 「병원 통원 vs 똑똑쌤」 비교표 + 불만족 시 100% 환불·교체 보장 + 비의료 고지.
 *  5) 디자인: 큰 가격 숫자 · 큰 프로필 · 아이콘 무게 · 화면 전환 모션.
 *  실제 결제·문자·서버 저장은 하지 않는다(fetch는 전부 가짜).
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
let pass = 0, fail = 0;
const fails = [];
function ok(name, cond, detail) {
  if (cond) pass++;
  else { fail++; fails.push(name + (detail !== undefined ? ' :: ' + detail : '')); }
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
    beforeParse(window) {
      window.__TT_DEVTOOLS__ = true;
      window.fetch = function (url, init) {
        const u = String(url);
        const reply = (status, obj) => Promise.resolve({ ok: status >= 200 && status < 300, status, json: () => Promise.resolve(obj), text: () => Promise.resolve(JSON.stringify(obj)) });
        if (/\/api\/admin\/session$/.test(u)) return reply(200, { ok: true, admin: false, phone: '' });
        if (/\/api\/intake\//.test(u)) return reply(200, { ok: true, id: 'BK-TEST-84', count: 0, items: [] });
        if (/\/api\/otp\//.test(u)) return reply(200, { ok: true, verified: true, token: 't', expires_in: 1800 });
        return reply(404, { ok: false, error: 'not_mocked' });
      };
      window.matchMedia = window.matchMedia || (() => ({ matches: false, addEventListener() {}, removeEventListener() {} }));
      if (o.seed) Object.keys(o.seed).forEach((k) => window.localStorage.setItem(k, o.seed[k]));
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, errors };
}
function H(w, d) {
  const $ = (s, r) => (r || d).querySelector(s);
  const $$ = (s, r) => Array.from((r || d).querySelectorAll(s));
  return {
    $, $$,
    click: (el) => el && el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })),
    text: (s) => { const el = typeof s === 'string' ? $(s) : s; return el ? el.textContent.replace(/\s+/g, ' ').trim() : ''; },
    set: (el, v) => { if (!el) return; el.value = v; el.dispatchEvent(new w.Event('input', { bubbles: true })); el.dispatchEvent(new w.Event('change', { bubbles: true })); }
  };
}
async function boot(w) { const until = Date.now() + 20000; while (!w.__ttokttokBooted && Date.now() < until) await sleep(20); return !!w.__ttokttokBooted; }
async function toTherapist(h, w) {
  if (h.$('#screen-tp-home.is-active')) return true;
  const pill = h.$('#rolePill');
  if (pill) {
    h.click(pill); await sleep(80);
    const btn = h.$('#roleSheet [data-role-switch="therapist"]');
    if (btn) { h.click(btn); await sleep(200); return true; }
    h.click(pill);
  }
  const login = h.$('[data-login="therapist"]');
  if (login) { h.click(login); await sleep(250); return true; }
  return false;
}
async function toCustomer(h, w) {
  const pill = h.$('#rolePill');
  if (pill) { h.click(pill); await sleep(80); }
  const btn = h.$('#roleSheet [data-role-switch="customer"]') || h.$('[data-role-switch="customer"]');
  if (btn) { h.click(btn); await sleep(200); return true; }
  return false;
}
function weekdayOf(iso) {
  const p = iso.split('-');
  return ['일', '월', '화', '수', '목', '금', '토'][new Date(Number(p[0]), Number(p[1]) - 1, Number(p[2])).getDay()];
}

async function run() {
  ok('V84-01 meta v84', /<meta name="app-version" content="v120">/.test(HTML));
  const css = (HTML.match(/<style>([\s\S]*?)<\/style>/) || [, ''])[1];
  ok('V84-02 CSS·HTML 예산', css.length <= 550500 && Buffer.byteLength(HTML, 'utf8') <= 2760 * 1024,
    css.length + '/' + Buffer.byteLength(HTML, 'utf8'));

  /* ---------- 1. 모델 ---------- */
  const A = makeDom();
  await boot(A.window);
  await sleep(200);
  const a = H(A.window, A.doc);
  const M = A.window.__ttokttokModel;
  ok('V84-03 부트 오류 0', A.errors.length === 0, A.errors.slice(0, 2).join(' | '));
  ok('V84-04 스케줄 모델 노출', M.scheduleVersion === 'ttokttok.schedule.v84' && typeof M.scheduleSlots === 'function' &&
    M.scheduleWeekdays.join('') === '일월화수목금토', String(M.scheduleVersion));

  const sch = M.scheduleNormalize({
    teacherId: 'park', rules: [
      { id: 'r1', weekdays: ['금', '월', '수'], blocks: [{ start: '9:00', end: '12:00' }], slotMin: 30, maxPerDay: 3 },
      { id: 'r2', weekdays: ['토'], blocks: [{ start: '09:00', end: '10:00' }, { start: '13:00', end: '15:00' }], slotMin: 60, maxPerDay: 2, exceptions: ['2026-12-12'] }
    ]
  });
  ok('V84-05 규칙 검증(요일 정렬·시각 정규화)', sch.rules.length === 2 && sch.rules[0].weekdays.join('') === '월수금' &&
    sch.rules[0].blocks[0].start === '09:00' && sch.rules[0].slotMin === 30, JSON.stringify(sch.rules[0] && sch.rules[0].weekdays));
  ok('V84-06 잘못된 규칙은 버린다(요일 없음 · 끝<시작 · 30분 미만)', M.scheduleNormalize({
    rules: [
      { weekdays: [], blocks: [{ start: '09:00', end: '10:00' }] },
      { weekdays: ['월'], blocks: [{ start: '11:00', end: '10:00' }] },
      { weekdays: ['월'], blocks: [{ start: '10:00', end: '10:20' }] }
    ]
  }).rules.length === 0);
  ok('V84-07 하루 최대 건수 상한 8 · 슬롯 단위는 30/60만', (function () {
    const r = M.scheduleNormalize({ rules: [{ weekdays: ['월'], blocks: [{ start: '09:00', end: '18:00' }], maxPerDay: 99, slotMin: 45 }] }).rules[0];
    return r && r.maxPerDay === 8 && r.slotMin === 60;
  })());

  const wed = '2026-12-09';
  const s1 = M.scheduleSlots(sch, wed, [], 'park');
  ok('V84-08 수요일 30분 단위 6칸(09:00~11:30)', s1.registered && s1.times.length === 6 &&
    s1.times[0].time === '09:00' && s1.times[5].time === '11:30' && s1.remaining === 6,
    JSON.stringify(s1.times.map((t) => t.time)));
  const tue = M.scheduleSlots(sch, '2026-12-08', [], 'park');
  ok('V84-09 규칙에 없는 요일은 휴무(not_in_rule)', tue.closed && tue.times.length === 0 && tue.reason === 'not_in_rule');
  const sat = M.scheduleSlots(sch, '2026-12-12', [], 'park');
  ok('V84-10 예외일은 휴무(exception)', sat.closed && sat.reason === 'exception', sat.reason);
  const sat2 = M.scheduleSlots(sch, '2026-12-19', [], 'park');
  ok('V84-11 토요일 두 블록(60분) 09·13·14시', sat2.times.map((t) => t.time).join(',') === '09:00,13:00,14:00', sat2.times.map((t) => t.time).join(','));
  const booked = [
    { id: 'b1', no: 'TT-1', teacherId: 'park', dateIso: wed, time: '09:30', status: 'confirmed' },
    { id: 'b2', no: 'TT-2', teacherId: 'park', dateIso: wed, time: '10:00', status: 'confirmed' },
    { id: 'b3', no: 'TT-3', teacherId: 'park', dateIso: wed, time: '10:30', status: 'canceled' }
  ];
  const before = JSON.stringify(booked);
  const s2 = M.scheduleSlots(sch, wed, booked, 'park');
  ok('V84-12 잡힌 시간은 booked · 취소 예약은 다시 열린다', s2.times.filter((t) => t.status === 'booked').length === 2 &&
    s2.times.filter((t) => t.time === '10:30')[0].status === 'open' && s2.bookedCount === 2);
  const s3 = M.scheduleSlots(sch, wed, booked.concat([{ id: 'b4', no: 'TT-4', teacherId: 'park', dateIso: wed, time: '11:00', status: 'confirmed' }]), 'park');
  ok('V84-13 하루 최대 건수 도달 → 남은 칸 마감', s3.closed && s3.reason === 'max_per_day' && s3.remaining === 0 &&
    s3.times.filter((t) => t.status === 'booked').length === 3, JSON.stringify([s3.remaining, s3.reason]));
  ok('V84-14 계산은 예약을 바꾸지 않는다(불변)', JSON.stringify(booked) === before);
  const lim = M.scheduleNormalize({ rules: [{ weekdays: ['수'], blocks: [{ start: '09:00', end: '10:00' }], slotMin: 60, maxPerDay: 2, from: '2026-12-01', to: '2026-12-10' }] });
  ok('V84-15 기간 한정(밖은 휴무)', M.scheduleSlots(lim, '2026-12-09', [], 'park').times.length === 1 && M.scheduleSlots(lim, '2026-12-16', [], 'park').closed);
  const wk = M.scheduleWeek(sch, '2026-12-07', 7, [], 'park');
  ok('V84-16 다음 7일 미리보기', wk.length === 7 && wk[1].weekday === '화' && wk[2].open === 6 && wk[0].weekday === '월', JSON.stringify(wk.map((x) => [x.weekday, x.open])));
  ok('V84-17 요약·상태(주간 가능 칸 21)', /월·수·금/.test(M.scheduleText(sch)) && /하루 3건/.test(M.scheduleText(sch)) &&
    M.scheduleStatus(sch, 'park').registered && M.scheduleStatus(sch, 'park').weeklySlots === 21, M.scheduleText(sch));
  ok('V84-18 등록이 없으면 registered:false', M.scheduleSlots(M.scheduleNormalize({}), '2026-12-09', [], 'park').registered === false);
  const hist = M.scheduleHistory(sch, { action: '규칙 추가', summary: '월·수·금' });
  ok('V84-19 변경 이력(누가·언제·무엇)', hist.history.length === 1 && hist.history[0].action === '규칙 추가' && !!hist.history[0].at && hist.history[0].actor === '선생님');

  /* ---------- 2. 선생님 화면(직접 등록) ---------- */
  ok('V84-20 선생님 화면 진입', await toTherapist({ $: a.$, click: a.click }, A.window));
  a.click(a.$('.tabbtn[data-tab="tp-mypage"]'));
  await sleep(250);
  ok('V84-21 정기 스케줄 카드(내 정보)', !!a.$('#tpRegularCard') && /주간 반복 규칙/.test(a.text('#tpRegularCard')));
  ok('V84-22 처음엔 미등록 상태', /아직 등록한 정기 스케줄이 없어요/.test(a.text('#tpRegularCard')) && /미등록/.test(a.text('#tpRegularCard')));
  ok('V84-23 요일 칩 7개 · 슬롯 단위 30/60 · 하루 최대 건수 · 기간 한정 · 예외일', a.$$('#tpRegularCard [data-sch-day]').length === 7 &&
    a.$$('#tpRegularCard [data-sch-min]').length === 2 && !!a.$('#schMaxDay') && !!a.$('#schLimited') && !!a.$('#schExcDate'));
  ok('V84-24 다음 7일 미리보기 7칸', a.$$('#tpRegularCard .sch-day').length === 7, String(a.$$('#tpRegularCard .sch-day').length));

  const reservBefore = JSON.stringify(M.reservations());
  a.click(a.$('#tpRegularCard [data-sch-day="화"]'));
  await sleep(60);
  a.click(a.$('#tpRegularCard [data-sch-add-block]'));
  await sleep(60);
  const starts = a.$$('#tpRegularCard [data-sch-part="start"]');
  const ends = a.$$('#tpRegularCard [data-sch-part="end"]');
  ok('V84-25 시간대 블록 추가(2개)', starts.length === 2 && ends.length === 2, String(starts.length));
  a.set(starts[0], '09:00'); a.set(ends[0], '12:00');
  a.set(starts[1], '13:00'); a.set(ends[1], '15:00');
  a.set(a.$('#schMaxDay'), '4');
  a.set(a.$('#schExcDate'), '2026-12-25');
  a.click(a.$('#tpRegularCard [data-sch-exc-add]'));
  await sleep(60);
  ok('V84-26 예외일 칩 추가', /12\.25/.test(a.text('#tpRegularCard')), a.text('#tpRegularCard').slice(0, 80));
  a.click(a.$('#tpRegularCard [data-sch-save]'));
  await sleep(250);
  const saved = JSON.parse(A.window.localStorage.getItem('ttokttok_teacher_schedules_v1') || '{}');
  ok('V84-27 저장 — 기기 저장(ttokttok_teacher_schedules_v1)', !!saved.park && saved.park.rules.length === 1, JSON.stringify(Object.keys(saved)));
  const r = saved.park.rules[0] || {};
  ok('V84-28 저장 내용 — 요일·블록·하루 최대·예외 반영', r.weekdays.join('') === '월화수금' && (r.blocks || []).length === 2 &&
    r.maxPerDay === 4 && (r.exceptions || []).join() === '2026-12-25', JSON.stringify([r.weekdays, (r.blocks || []).length, r.maxPerDay, r.exceptions]));
  ok('V84-29 변경 이력 기록', (saved.park.history || []).length >= 1 && saved.park.history[0].action === '규칙 추가');
  ok('V84-30 저장해도 확정 예약은 그대로(불변)', JSON.stringify(M.reservations()) === reservBefore);
  ok('V84-31 카드가 등록 상태로 바뀐다', /고객 화면 반영 중/.test(a.text('#tpRegularCard')) && a.$$('#tpRegularCard .sch-rule').length === 1);
  ok('V84-32 주간 가능 칸 계산(요일 4 × 5칸 = 20)', /주 20칸/.test(a.text('#tpRegularCard')), a.text('#tpRegularCard .sch-meta'));
  a.click(a.$('#tpRegularCard [data-sch-toggle]'));
  await sleep(200);
  const off = JSON.parse(A.window.localStorage.getItem('ttokttok_teacher_schedules_v1') || '{}');
  ok('V84-33 잠시 중지 + 이력', off.park.rules[0].enabled === false && /중지/.test(off.park.history[0].action));
  a.click(a.$('#tpRegularCard [data-sch-toggle]'));
  await sleep(200);
  const on = JSON.parse(A.window.localStorage.getItem('ttokttok_teacher_schedules_v1') || '{}');
  ok('V84-34 다시 사용', on.park.rules[0].enabled !== false);

  /* ---------- 3. 고객 예약 화면에 즉시 반영 ---------- */
  await toCustomer(a, A.window);
  a.click(a.$('[data-book="eval"]'));
  await sleep(250);
  const dates = a.$$('#bookDates [data-date]');
  ok('V84-35 예약 화면 진입', dates.length >= 5, String(dates.length));
  const target = dates.filter((b) => ['월', '화', '수', '금'].indexOf(weekdayOf(b.getAttribute('data-date'))) !== -1)[0];
  const closedDay = dates.filter((b) => ['목', '토', '일'].indexOf(weekdayOf(b.getAttribute('data-date'))) !== -1)[0];
  a.set(a.$('#bookTeacher'), 'park');
  await sleep(120);
  a.click(target);
  await sleep(150);
  const slots = a.$$('#bookSlots .slot').map((el) => el.textContent.trim());
  ok('V84-36 선생님 정기 스케줄이 가능 슬롯을 정한다(09·10·11·13·14시)', slots.join(',') === '09:00,10:00,11:00,13:00,14:00', slots.join(','));
  ok('V84-37 안내 문구도 정기 스케줄 기준', /정기 스케줄 기준/.test(a.text('#slotHint')), a.text('#slotHint'));
  if (closedDay) {
    var cd = closedDay.getAttribute('data-date');
    a.click(a.$('#bookDates [data-date="' + cd + '"]'));
    await sleep(150);
    ok('V84-38 규칙에 없는 요일은 예약 불가 안내', /방문일이 아니에요/.test(a.text('#bookSlots')), a.text('#bookSlots').slice(0, 60));
  } else ok('V84-38 규칙에 없는 요일은 예약 불가 안내', false, 'closed weekday chip 없음');

  /* ---------- 4. 관리자 — 등록/미등록 현황 ---------- */
  const seed = { 'ttokttok_teacher_schedules_v1': A.window.localStorage.getItem('ttokttok_teacher_schedules_v1') };
  const B = makeDom({ seed });
  await boot(B.window);
  await sleep(200);
  const b = H(B.window, B.doc);
  const sess = { 'ttokttok_admin_session_v1': JSON.stringify({ token: 'admin.token', phone: '010-****-8577', trust_until: Math.floor(Date.now() / 1000) + 86400 }) };
  const C = makeDom({ search: '?auth=demo&intro=0&skipTutorial=1&admin=1', seed: Object.assign({}, seed, sess) });
  await boot(C.window);
  await sleep(200);
  const c = H(C.window, C.doc);
  await toTherapist(c, C.window);
  c.click(c.$('#screen-tp-mypage [data-role-switch="admin"]'));
  await sleep(300);
  c.click(c.$('[data-aseg="overview"]'));
  await sleep(200);
  const adminText = c.text('#adminSchedule84');
  ok('V84-39 관리자 등록 현황 카드', !!c.$('#adminSchedule84') && /등록/.test(adminText) && /미등록/.test(adminText), adminText.slice(0, 100));
  ok('V84-40 등록 선생님(박서준)과 미등록 선생님이 구분된다', /박서준/.test(adminText) && c.$$('#adminSchedule84 .admin-card').length >= 8,
    String(c.$$('#adminSchedule84 .admin-card').length));
  ok('V84-41 미등록 선생님에 안내 문구 복사 버튼', c.$$('#adminSchedule84 [data-sch-copy]').length >= 7, String(c.$$('#adminSchedule84 [data-sch-copy]').length));

  /* ---------- 5. 비교표 · 신뢰 배지 · 비의료 고지 ---------- */
  ok('V84-42 홈 비교표(병원 통원 vs 똑똑쌤)', !!b.$('#h84CmpTitle') && /병원 통원 vs 똑똑쌤/.test(b.text('#h84CmpTitle')));
  const cmp = b.text('.h84-cmp');
  ok('V84-43 비교 4항목(이동비 0원·대기 없음·동행 부담 없음·매회 평가 공유)',
    /이동비/.test(cmp) && /0원/.test(cmp) && /대기/.test(cmp) && /동행/.test(cmp) && /평가 공유/.test(cmp) && /매회 앱으로/.test(cmp), cmp.slice(0, 120));
  /* v119 · 근거 없는 '불만족 시 100% 환불' 대신 실제 정책(방문 24시간 전 100% 환불·교체 1회)만 */
  ok('V84-44 환불 정책 배지(v119 실제 기준)', /방문 24시간 전까지 100% 환불/.test(cmp) && /선생님 교체/.test(cmp), cmp.slice(0, 120));
  ok('V84-45 비의료 건강관리 운동 서비스 고지', /비의료 건강관리 운동 서비스/.test(cmp) && /진단·처방·치료를 하지 않는/.test(cmp));
  b.click(b.$('[data-guide-open], #homeGuideBtn'));
  await sleep(200);
  ok('V84-46 이용안내 시트에도 비교표·환불 기준·고지', /이동비 0원/.test(b.text('#guideCompare')) &&
    /방문 24시간 전 100% 환불/.test(b.text('#guideCompare')) && /비의료 건강관리 운동 서비스/.test(b.text('#guideNonMedical')),
    b.text('#guideCompare').slice(0, 80));

  /* ---------- 6. 디자인 마감 ---------- */
  /* v94 · 큰 가격은 홈에서 상품 페이지로 옮겼다 */
  ok('V84-47 가격은 상품 페이지에서 크게(28px)·홈은 무료 평가 한 줄', /90,000/.test(b.text('#screen-product')) && /첫 방문 1:1 평가 무료/.test(b.text('.h81-sub')) &&
    /\.p94-price b\{font-size:var\(--fs-28\)/.test(css));
  ok('V84-48 선생님 카드 프로필 64px + 테두리 링', /\.h82-av\{width:64px;height:64px/.test(css));
  ok('V84-49 카톡 FAB 아이콘 무게(26px)', /\.fab94 svg\{width:26px;height:26px/.test(css));
  ok('V84-50 화면 전환 모션 + reduced-motion 대응', /@keyframes v84Fade/.test(css) && /\.screen\.is-active\{animation:v84Fade/.test(css) &&
    /prefers-reduced-motion: reduce\)\{\.screen\.is-active\{animation:none\}\}/.test(css));
  /* v107: CSS를 다시 조립하며 섹션 표시가 '107. v107' 한 곳으로 모였다 — 이 버전 절(§v84~v106)까지만 본다. */
  ok('V84-51 정기 스케줄·비교표 CSS 토큰만 사용(색 리터럴 없음)', !/#[0-9A-Fa-f]{6}/.test(css.slice(css.indexOf('v84 · 정기 스케줄'), (css.indexOf('107. v107') > css.indexOf('v84 · 정기 스케줄') ? css.indexOf('107. v107') : undefined))));
  ok('V84-52 js 오류 0 · 접근성 이름(비교표 표 역할)', C.errors.length === 0 && b.$$('.h84-tbl [role="cell"]').length === 8,
    C.errors.slice(0, 2).join(' | '));

  console.log('\nRESULT: ' + pass + ' passed, ' + fail + ' failed');
  if (fails.length) console.log('FAILURES:\n - ' + fails.join('\n - '));
  process.exit(fail ? 1 : 0);
}

run().catch((e) => { console.error(e); process.exit(1); });
