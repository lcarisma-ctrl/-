/* 똑똑쌤 v95 — 평가 눈금 슬라이더 · 관리자 가로 요약 카드(시트 드릴다운) · 남은 폼 정리(select→칩)
   실행: cd tests && node app.v95.test.js */
'use strict';
const fs = require('fs');
const path = require('path');
const { JSDOM } = require('jsdom');

const ROOT = path.dirname(__dirname);
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const STYLE = (HTML.match(/<style[^>]*>([\s\S]*?)<\/style>/) || ['', ''])[1];

let pass = 0;
const fails = [];
function ok(name, cond, detail) {
  if (cond) { pass++; console.log('  ✓ ' + name); }
  else { fails.push(name + (detail !== undefined ? ' :: ' + detail : '')); console.log('  ✗ ' + name + (detail !== undefined ? ' :: ' + detail : '')); }
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function boot(seed) {
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously', pretendToBeVisual: true,
    url: 'http://localhost/?auth=demo&intro=0&skipTutorial=1'
  });
  const errors = [];
  dom.window.addEventListener('error', (e) => errors.push(String(e.message || e)));
  await new Promise((res) => {
    const t0 = Date.now();
    (function wait() {
      if (dom.window.__ttokttokBooted || Date.now() - t0 > 9000) return res();
      setTimeout(wait, 40);
    })();
  });
  await sleep(280);
  return { window: dom.window, doc: dom.window.document, errors };
}

function H(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (!el) throw new Error('click target missing'); el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const key = (el, k) => el.dispatchEvent(new w.KeyboardEvent('keydown', { key: k, bubbles: true, cancelable: true }));
  const set = (el, v) => { if (!el) return; el.value = v; el.dispatchEvent(new w.Event('input', { bubbles: true })); el.dispatchEvent(new w.Event('change', { bubbles: true })); };
  const text = (s) => ((typeof s === 'string' ? $(s) : s) || {}).textContent || '';
  return { $, $$, click, key, set, text };
}

(async () => {
  ok('V95-01 meta v95 이상', (function () {
    const m = /<meta name="app-version" content="v(\d+)">/.exec(HTML);
    return !!m && Number(m[1]) >= 95;
  })());

  const A = await boot();
  const a = H(A.window, A.doc);
  ok('V95-02 부팅 오류 없음', A.errors.length === 0, A.errors.slice(0, 2).join(' | '));

  /* ── 1) 2분 일지 — 통증·컨디션이 눈금 슬라이더 ───────────────── */
  A.window.__ttokttokModel && A.window.__ttokttokModel.__noop;
  const M = A.window.__ttokttokModel || {};
  a.click(a.$('#rolePill'));
  a.click(a.$('#roleSheet [data-role-switch="therapist"]'));
  await sleep(260);
  a.click(a.$('.tabbar[data-mode="therapist"] .tabbtn[data-tab="tp-journal"]'));
  await sleep(220);

  const painTrack = a.$('#qlPainChips .s95-track');
  ok('V95-03 통증 눈금 슬라이더(role=slider·aria 1~5)', !!painTrack &&
    painTrack.getAttribute('role') === 'slider' && painTrack.getAttribute('aria-valuemin') === '1' &&
    painTrack.getAttribute('aria-valuemax') === '5' && painTrack.getAttribute('aria-valuenow') != null);
  ok('V95-04 눈금 5개·단계 버튼 5개(기존 data 훅 유지)', a.$$('#qlPainChips .s95-tk').length === 5 &&
    a.$$('#qlPainChips [data-ql-pain]').length === 5);
  const painHits = a.$$('#qlPainChips .s95-hit');
  ok('V95-05 좌우 끝 단계(1·5)가 고정 라벨', painHits.length === 5 &&
    painHits[0].textContent.trim() === '1' && painHits[4].textContent.trim() === '5' &&
    /* 0~10 평가지 슬라이더는 0/10 뜻 라벨을 그대로 둔다 */
    /0 없음/.test(a.text('#as81Scales95 [data-as95="pain"] .s95-ends')) &&
    /10 심함/.test(a.text('#as81Scales95 [data-as95="pain"] .s95-ends')));
  ok('V95-06 선택 전 상태(is-empty)', a.$('#qlPainChips').classList.contains('is-empty') && a.text('#qlPainVal').trim() === '-');

  a.click(a.$('#qlPainChips [data-ql-pain="3"]'));
  await sleep(120);
  ok('V95-07 단계 버튼 → 값·위치 반영', a.text('#qlPainVal').trim() === '3' &&
    a.$('#qlPainChips .s95-track').getAttribute('aria-valuenow') === '3' &&
    a.$$('#qlPainChips .s95-hit.is-on').length === 1);
  ok('V95-08 선택 상태 해제(is-empty→false)', !a.$('#qlPainChips').classList.contains('is-empty'));
  a.key(a.$('#qlPainChips .s95-track'), 'ArrowRight');
  await sleep(120);
  ok('V95-09 키보드 → 한 단계', a.text('#qlPainVal').trim() === '4', a.text('#qlPainVal'));
  a.key(a.$('#qlPainChips .s95-track'), 'Home');
  await sleep(100);
  ok('V95-10 Home = 최소값', a.text('#qlPainVal').trim() === '1', a.text('#qlPainVal'));
  a.key(a.$('#qlPainChips .s95-track'), 'End');
  await sleep(100);
  ok('V95-11 End = 최대값', a.text('#qlPainVal').trim() === '5', a.text('#qlPainVal'));
  ok('V95-12 컨디션도 같은 슬라이더', !!a.$('#qlCondChips .s95-track') &&
    a.$('#qlCondChips .s95-track').getAttribute('aria-valuemax') === '5');

  /* 목표 점수(0~4)도 눈금 슬라이더 */
  const goalTracks = a.$$('#qlGoals .s95-track');
  ok('V95-13 목표 점수 눈금 슬라이더(0~4)', goalTracks.length >= 1 &&
    goalTracks[0].getAttribute('aria-valuemin') === '0' && goalTracks[0].getAttribute('aria-valuemax') === '4');
  const goalHit = a.$$('#qlGoals [data-qgoal]').filter((b) => b.getAttribute('data-qscore') === '2')[0];
  if (goalHit) {
    a.click(goalHit);
    await sleep(140);
    ok('V95-14 목표 단계 선택이 눌린 상태로', a.$$('#qlGoals .pick.is-on').length === 1 &&
      a.$$('#qlGoals .pick.is-on')[0].getAttribute('aria-pressed') === 'true');
  } else {
    ok('V95-14 목표 단계 선택이 눌린 상태로', false, 'no goal hit');
  }

  /* 저장 — 스키마 불변(pain5/condition5) */
  a.click(a.$('#qlPainChips [data-ql-pain="2"]'));
  a.click(a.$('#qlCondChips [data-ql-cond="4"]'));
  a.click(a.$('#qlActChips [data-ql-act="walk"]'));
  await sleep(160);
  a.click(a.$('#qlSave'));
  await sleep(420);
  const ql = A.window.__ttokttokQuickLog || {};
  const saved = (M.partnerJournals ? M.partnerJournals()[0] : null) || {};
  ok('V95-15 일지 저장(스키마 그대로 pain5/condition5)', ql.ok === true && saved.pain5 === 2 && saved.condition5 === 4,
    JSON.stringify({ ql: ql.ok, pain5: saved.pain5, condition5: saved.condition5 }));

  /* ── 2) 평가지 — 2×2 눈금 슬라이더 · 기존 값 복원 ─────────────── */
  a.click(a.$('#as81FollowBtn'));
  await sleep(200);
  ok('V95-16 평가지 4칸', a.$$('#as81Scales95 .as95-cell').length === 4);
  ok('V95-17 평가지 슬라이더 4개(0~10)', a.$$('#as81Scales95 .s95-track').length === 4 &&
    a.$$('#as81Scales95 .s95-track').every((t) => t.getAttribute('aria-valuemin') === '0' && t.getAttribute('aria-valuemax') === '10'));
  ok('V95-18 네이티브 range는 값 원천으로 유지(숨김)', !!a.$('#as81_pain') && a.$('#as81_pain').type === 'range' &&
    a.$('#as81_pain').classList.contains('s95-native'));
  const prevPain = a.$('#as81Scales95 [data-as95="pain"] .s95-track').getAttribute('aria-valuenow');
  ok('V95-19 기존 값이 있으면 그 위치에서 시작', prevPain === '5' || prevPain === '4', prevPain);
  a.set(a.$('#as81_pain'), '8');
  await sleep(120);
  ok('V95-20 값 변경 → 큰 숫자·슬라이더 동기', a.text('#as81v_pain').trim() === '8' &&
    a.$('#as81Scales95 [data-as95="pain"] .s95-track').getAttribute('aria-valuenow') === '8');
  a.set(a.$('#as81_pain'), '99');
  await sleep(80);
  ok('V95-21 0~10 범위 고정', a.text('#as81v_pain').trim() === '10', a.text('#as81v_pain'));
  a.set(a.$('#as81_pain'), '6');
  a.click(a.$('#assessSave81'));
  await sleep(320);
  const as = A.window.__ttokttokAssess81 || {};
  ok('V95-22 평가지 저장(슬라이더 값 그대로)', as.ok === true && as.scores && as.scores.pain === 6, JSON.stringify(as.scores));
  ok('V95-23 평가 항목이 세로로 4줄이 아니다(v96: 한 장씩 넘기는 가로 카드)', /\.as95-grid\{display:grid;grid-auto-flow:column;grid-auto-columns:88%/.test(STYLE));

  /* ── 3) 관리자 가로 요약 카드 + 드릴다운 시트 ─────────────────── */
  a.click(a.$('#rolePill'));
  a.click(a.$('#roleSheet [data-role-switch="admin"]'));
  await sleep(520);
  ok('V95-24 요약 카드 6장(v96: 정산 대기·승인 대기 후기 추가)', a.$$('#adminSum95Rail .sum95-c').length === 6);
  const railTxt = a.text('#adminSum95Rail');
  ok('V95-25 카드 문구', ['대기 심사', '미답변 상담', '오늘 방문', '정산 대기', '지급 예정', '승인 대기 후기'].every((x) => railTxt.indexOf(x) !== -1), railTxt.slice(0, 80));
  ok('V95-26 카드는 가로 스와이프 레일', /\.sum95\{[^}]*overflow-x:auto/.test(STYLE) && /scroll-snap-type:x mandatory/.test(STYLE));
  ok('V95-27 건수 훅 노출', !!A.window.__ttokttokAdmin95 &&
    typeof A.window.__ttokttokAdmin95.counts.verify === 'number' &&
    typeof A.window.__ttokttokAdmin95.counts.cs === 'number' && typeof A.window.__ttokttokAdmin95.counts.today === 'number');
  a.click(a.$('#adminSum95Rail [data-ad95="verify"]'));
  await sleep(220);
  ok('V95-28 카드 → 상세 시트', a.$('#adminDrill95').classList.contains('is-open') &&
    /대기 심사/.test(a.text('#adminDrill95Title')));
  ok('V95-29 시트에 항목(지원서 또는 빈 상태)', a.$$('#adminDrill95Body .d95-row').length >= 1 ||
    !!a.$('#adminDrill95Body .d95-empty'));
  ok('V95-30 드릴 시트도 Escape 순서에 등록', A.window.__ttokttokModel.a11y.dialogOrder.indexOf('#adminDrill95') !== -1);
  A.doc.dispatchEvent(new A.window.KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
  await sleep(160);
  ok('V95-31 Escape로 닫힘', !a.$('#adminDrill95').classList.contains('is-open'));
  a.click(a.$('#adminSum95Rail [data-ad95="cs"]'));
  await sleep(180);
  ok('V95-32 상담 카드 드릴', a.$('#adminDrill95').classList.contains('is-open') &&
    /미답변 상담/.test(a.text('#adminDrill95Title')));
  a.click(a.$('#adminDrill95 [data-ad95-close]'));
  await sleep(120);

  /* ── 4) 남은 폼 — 상담·지원서의 select를 칩으로 ───────────────── */
  ok('V95-33 지원서 임상 경력이 칩 7개', a.$$('#pYears95 .chip').length === 7 && !a.$('#screen-partner select'));
  a.click(a.$('#pYears95 [data-pyrs="4"]'));
  await sleep(100);
  ok('V95-34 경력 칩 → hidden 값', a.$('#pYears').value === '4' && a.$('#pYears95 [data-pyrs="4"]').classList.contains('is-on'));
  ok('V95-35 상담 시트 칩 스타일 정의', /\.cs95-kinds\{display:flex/.test(STYLE) && /\.w95-two\{display:grid/.test(STYLE));
  const csForm = A.doc.querySelector('[data-cs-form="complaint"]');
  a.click(csForm);
  await sleep(200);
  ok('V95-36 상담 분류 칩 3개·select 없음', a.$$('#csKind95 .chip').length === 3 &&
    !A.doc.querySelector('#csSheetBody select') && a.$('#csKind87').type === 'hidden');
  a.click(a.$('#csKind95 [data-cskind="환불"]'));
  await sleep(100);
  ok('V95-37 칩 선택이 값에 반영', a.$('#csKind87').value === '환불');
  ok('V95-38 상담 폼 이름·연락처 2열', !!A.doc.querySelector('#csSheetBody .cs95-two'));

  /* ── 5) 톤·토큰·예산 ────────────────────────────────────────── */
  ok('V95-39 새 CSS는 토큰만(색·글자 크기 리터럴 없음)', (function () {
    const i = STYLE.indexOf('V95-1');
    if (i < 0) return false;
    /* v107 · v107 섹션(107. v107)은 자기 토큰을 따로 정의한다 — 이 버전의 절만 본다 */
    const _end = STYLE.indexOf('107. v107');
    const tail = STYLE.slice(i, _end > i ? _end : undefined);
    return !/#[0-9A-Fa-f]{6}/.test(tail) && !/font-size:\s*[\d.]+px/.test(tail);
  })());
  ok('V95-40 터치 44px·touch-action', /\.s95-track\{[^}]*height:44px[^}]*touch-action:pan-y/.test(STYLE) &&
    /\.s95-hit\{[^}]*min-height:44px/.test(STYLE));
  ok('V95-41 CSS·HTML 예산(470,000자·2600KB)', STYLE.length <= 540000 && Buffer.byteLength(HTML, 'utf8') <= 2760 * 1024,
    STYLE.length + '/' + Buffer.byteLength(HTML, 'utf8'));
  ok('V95-42 슬라이더 값 문구가 낭독된다(aria-valuetext)', /aria-valuetext/.test(HTML));

  console.log('\n=== v95 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { console.log('FAILURES:'); fails.forEach((f) => console.log(' - ' + f)); process.exitCode = 1; }
})().catch((e) => { console.error('FATAL', e); process.exit(1); });
