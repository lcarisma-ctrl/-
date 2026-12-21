#!/usr/bin/env node
/*
 * 똑똑쌤 v90 — 선생님 카드 신뢰 지표(응답률·첫 빈자리·재방문율·후기·별점) + 검증 근거 안내 (jsdom)
 * 실행: cd tests && node --max-old-space-size=2600 app.v90.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 추천 선생님 레일 카드·목록 한 줄 카드에 신뢰 지표가 한 줄로 붙는다
 *     (별점·후기는 카드의 별점 줄, 응답률·첫 빈자리·재방문율은 새 신뢰 줄).
 *   · 상세 시트(넓은 화면은 오른쪽 열)에 다섯 지표 칩 + "이 지표는 이렇게 검증했어요" 1단락.
 *   · 거짓 지표 금지: 근거가 없으면 '표본 부족', 0건인 지표는 표시하지 않는다.
 *   · 첫 빈자리는 선생님이 등록한 가능 요일·시간표에서 실제로 계산한다(지난 시간·지난 날짜 없음).
 *   · 값은 시드 데이터(평점·후기 수·응답률·재방문율)만 쓴다 — 새 숫자를 만들지 않는다.
 *   · 단가 90,000 / 선생님 70,000 / 수수료 22.2% / 시드 예약은 그대로다.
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
      w.__TT_DEVTOOLS__ = true;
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
const WD = ['일', '월', '화', '수', '목', '금', '토'];

(async () => {
  ok('V90-01 meta v90', /<meta name="app-version" content="v148">/.test(HTML));
  ok('V90-02 신뢰 지표는 시드 값만 쓴다(응답률·재방문율 시드 확인)',
    /RESPONSE_RATES82/.test(HTML) && /revisit: '9\d%'/.test(HTML));

  const A = await boot();
  const a = helpers(A.window, A.doc);
  ok('V90-03 첫 부팅 오류 없음', A.errors.length === 0, A.errors.slice(0, 2).join(' | '));
  const T = A.window.__ttokttokTrust90;
  ok('V90-04 신뢰 지표 모듈 노출(v90)', !!T && T.version === 'v90' && typeof T.items === 'function');
  const seedTeachers = A.window.__ttGetTeachers82();

  /* ── 1) 추천 레일 카드 ──────────────────────────────────────── */
  a.click(a.$('.tabbar[data-mode=customer] .tabbtn[data-tab="teachers"]'));
  await sleep(900);
  const pickCards = a.$$('#teacherPick88Track .pick88-card');
  ok('V90-05 추천 레일 카드 4장', pickCards.length === 4, String(pickCards.length));
  const pickTrust = pickCards.map((c) => c.querySelector('.trust90.pick88-trust'));
  ok('V90-06 추천 카드마다 신뢰 줄이 있다', pickTrust.every(Boolean));
  ok('V90-07 신뢰 줄은 응답률·첫 빈자리·재방문율 세 지표',
    pickTrust.every((r) => ['응답률', '첫 빈자리', '재방문율'].every((k) => r.textContent.includes(k))),
    pickTrust[0] && pickTrust[0].textContent);
  ok('V90-08 신뢰 줄은 한두 줄 안(카드당 지표 3개)', pickTrust.every((r) => r.querySelectorAll('.t90-i').length === 3));
  ok('V90-09 신뢰 줄은 낭독용 이름을 가진다(role=group · aria-label)',
    pickTrust.every((r) => r.getAttribute('role') === 'group' && /^신뢰 지표: /.test(r.getAttribute('aria-label') || '')),
    pickTrust[0] && pickTrust[0].getAttribute('aria-label'));
  ok('V90-10 추천 카드에 별점·후기도 함께 보인다',
    pickCards.every((c) => /4\.\d|5\.0/.test(c.textContent) && /후기 \d+/.test(c.textContent)));

  /* ── 2) 목록 한 줄 카드 ────────────────────────────────────── */
  const cards = a.$$('#teacherList .teacher');
  ok('V90-11 목록 카드 14장', cards.length === 14, String(cards.length));
  const listTrust = cards.map((c) => c.querySelector('.trust90.t-trust90'));
  ok('V90-12 목록 카드마다 신뢰 줄이 있다', listTrust.every(Boolean));
  /* v124 · 근거 없는 '표본 부족' 지표는 카드에서 뺐다 — 시드 8명(실제 지표)은 3지표, 대표·샘플 6명은 첫 빈자리 1지표 */
  ok('V90-13 목록 카드 신뢰 줄: 시드 8명 3지표 · 대표·샘플 6명 첫 빈자리 1지표',
    listTrust.every(Boolean) &&
    listTrust.slice(0, 8).every((r) => r.querySelectorAll('.t90-i').length === 3) &&
    listTrust.slice(8).every((r) => r.querySelectorAll('.t90-i').length === 1 && /첫 빈자리/.test(r.textContent)),
    listTrust.map((r) => r.querySelectorAll('.t90-i').length));
  ok('V90-14 목록 카드 신뢰 줄은 별점 줄 바로 아래(지역 줄 다음)',
    cards.every((c) => {
      const trust = c.querySelector('.t-trust90');
      const region = c.querySelector('.t-region');
      return trust && region && (region.compareDocumentPosition(trust) & 4);
    }));

  /* ── 3) 값이 시드와 같은가 — 새 숫자를 만들지 않는다 ──────────── */
  const expect = { park: ['98%', '96%'], lee: ['96%', '94%'], jung: ['99%', '95%'], choi: ['97%', '97%'], kim: ['95%', '91%'] };
  const pickIds = pickCards.map((c) => c.getAttribute('data-teacher'));
  void pickIds;
  const firstFive = cards.slice(0, 5);
  const seedOk = firstFive.every((c) => {
    const id = c.getAttribute('data-teacher');
    const want = expect[id];
    if (!want) return true;
    const t = c.querySelector('.t-trust90').textContent.replace(/\s+/g, ' ');
    return t.includes('응답률 ' + want[0]) && t.includes('재방문율 ' + want[1]);
  });
  ok('V90-15 응답률·재방문율이 시드 값과 일치(앞 5명)', seedOk,
    firstFive.map((c) => (c.querySelector('.t-trust90') || {}).textContent).join(' | '));
  const zeroFake = cards.every((c) => !/응답률 0%|재방문율 0%/.test(c.textContent));
  ok('V90-16 기록이 없는데 0%로 적지 않는다', zeroFake);

  /* ── 4) 첫 빈자리는 실제 가능 시간표에서 계산 ────────────────── */
  const slotInfo = cards.slice(0, 8).map((c) => {
    const el = c.querySelector('.t90-i.t90-slot');
    return { id: c.getAttribute('data-teacher'), text: el ? el.textContent : '' };
  });
  ok('V90-17 여덟 명 모두 첫 빈자리가 있다(2주 안 가능 시간)', slotInfo.every((s) => !!s.text), slotInfo);
  const today = A.window.__ttokttokModel && A.window.__ttokttokModel.todayIsoLocal
    ? A.window.__ttokttokModel.todayIsoLocal() : '';
  void today;
  const fmtOk = slotInfo.every((s) => /^첫 빈자리 (오늘 \d{2}:\d{2}|\d{2}\.\d{2} \([월화수목금토일]\) \d{2}:\d{2})$/.test(s.text.replace(/\s+/g, ' ').trim()));
  ok('V90-18 첫 빈자리 표기: 시각까지(오늘 hh:mm 또는 MM.DD (요일) hh:mm)', fmtOk, slotInfo.map((s) => s.text));
  /* 요일이 선생님 가능 요일 안에 있는지 */
  const dayOk = slotInfo.every((s) => {
    const t = seedTeachers.find((x) => (x.id || x.name) === s.id) || {};
    const days = Array.isArray(t.availableDays) ? t.availableDays : null;
    const m = /\(([월화수목금토일])\)/.exec(s.text);
    if (!days || !days.length) return true;
    if (/오늘/.test(s.text)) return true;
    return m ? days.indexOf(m[1]) !== -1 : false;
  });
  ok('V90-19 첫 빈자리 요일은 선생님 가능 요일 안', dayOk,
    slotInfo.map((s) => s.text + ' / ' + JSON.stringify((seedTeachers.find((x) => (x.id || x.name) === s.id) || {}).availableDays)).join(' | '));
  /* 시간대도 가능 시간 안인지 — 시간대(오전·오후·저녁)로 확인 */
  const timeOk = slotInfo.every((s) => {
    const t = seedTeachers.find((x) => (x.id || x.name) === s.id) || {};
    const times = Array.isArray(t.availableTimes) ? t.availableTimes : [];
    const m = /(\d{2}):(\d{2})/.exec(s.text);
    if (!times.length || !m) return true;
    const h = Number(m[1]);
    const bucket = h < 12 ? '오전' : (h < 18 ? '오후' : '저녁');
    return times.indexOf(bucket) !== -1;
  });
  ok('V90-20 첫 빈자리 시간대는 선생님 가능 시간 안', timeOk, slotInfo.map((s) => s.text));

  /* ── 5) 상세 시트 — 다섯 지표 + 검증 근거 1단락 ───────────────── */
  a.click(a.$('#teacherList [data-teacher-open]'));
  await sleep(600);
  ok('V90-21 카드를 누르면 상세 시트가 열린다', a.$('#teacherSheet').classList.contains('is-open'));
  const block = a.$('#teacherSheetBody #teacherTrust90');
  ok('V90-22 시트에 신뢰 지표 블록', !!block);
  const chips = block ? Array.from(block.querySelectorAll('.t90-chip')) : [];
  ok('V90-23 다섯 지표를 모두 보여 준다', chips.length === 5, chips.map((c) => c.textContent));
  const chipText = chips.map((c) => c.textContent.replace(/\s+/g, ' ').trim());
  ok('V90-24 별점·후기·응답률·첫 빈자리·재방문율',
    ['별점', '후기', '응답률', '첫 빈자리', '재방문율'].every((k, i) => (chipText[i] || '').includes(k)), chipText);
  const how = a.$('#teacherTrustHow90');
  ok('V90-25 검증 근거 1단락이 있다', !!how && how.textContent.length > 120, how && how.textContent.length);
  ok('V90-26 근거: 면허 확인(국시원)·1회 1후기·집계 원칙',
    !!how && /한국보건의료인국가시험원/.test(how.textContent) && /1회 1후기/.test(how.textContent) &&
    /응답률/.test(how.textContent) && /재방문율/.test(how.textContent) && /아직 없음/.test(how.textContent));
  const link = block && block.querySelector('a');
  ok('V90-27 국시원 조회 링크는 새 창·noopener',
    !!link && link.getAttribute('href') === 'https://www.q-net.or.kr' && link.getAttribute('target') === '_blank' &&
    /noopener/.test(link.getAttribute('rel') || ''));
  ok('V90-27b 링크는 문단 밖(손가락 44px 터치 영역)', !!link && !how.contains(link) && link.classList.contains('as81-link'));
  ok('V90-28 시트 머리의 기존 신뢰 정보(별점·후기·재방문)는 그대로',
    /4\.9|5\.0/.test(a.text('#teacherSheetBody .sheet-rating')) && /후기/.test(a.text('#teacherSheetBody .sheet-rating')));
  ok('V90-29 기존 신뢰 배지 블록도 그대로', !!a.$('#teacherSheetBody #teacherTrustBlock'));
  ok('V90-30 등급 블록의 응답률(최근 30일) 표기 유지',
    /응답률\(최근 30일\)/.test(a.text('#teacherSheetBody #teacherGradeBlock82')));

  /* ── 6) 거짓 신뢰 지표 금지 — 표본 부족·0건 숨김 ───────────────── */
  const thin = T.items({ id: '__none', name: '새 선생님', rating: 0, reviews: 0, responseRate: null });
  ok('V90-31 근거 없는 응답률은 아직 없음(v147 문구)', thin.some((i) => i.key === 'response' && i.value === '아직 없음' && i.thin === true),
    thin);
  ok('V90-32 후기 0건이면 별점·후기를 아예 표시하지 않는다',
    !thin.some((i) => i.key === 'rating' || i.key === 'reviews'), thin);
  ok('V90-33 방문 기록이 없으면 재방문율 0%가 아니라 아직 없음(v147 문구)',
    thin.some((i) => i.key === 'rebook' && i.value === '아직 없음'), thin);
  const withReviews = T.items({ id: '__none2', name: '후기 있는 선생님', rating: 4.6, reviews: 12, responseRate: 88 });
  ok('V90-34 값이 있으면 그대로 보여 준다', withReviews.some((i) => i.key === 'rating' && i.value === '4.6') &&
    withReviews.some((i) => i.key === 'reviews' && i.value === '12개') &&
    withReviews.some((i) => i.key === 'response' && i.value === '88%'), withReviews);
  ok('V90-35 없는 선생님 id는 빈 목록(가짜 카드 없음)', T.items('__nobody').length === 0);

  /* ── 7) 넓은 화면(1280) — 시트 대신 오른쪽 열에도 같은 안내 ────── */
  const W = await boot({
    onWindow(win) {
      win.matchMedia = (q) => ({ matches: /min-width:1280px/.test(q), media: q, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} });
    }
  });
  const w = helpers(W.window, W.doc);
  w.click(w.$('.tabbar[data-mode=customer] .tabbtn[data-tab="teachers"]'));
  await sleep(800);
  w.click(w.$('#teacherList [data-teacher-open]'));
  await sleep(500);
  ok('V90-36 1280: 오른쪽 상세 열에 신뢰 지표 블록',
    !w.$('#teacherPane').hidden && !!w.$('#teacherPane #teacherTrust90') && !!w.$('#teacherPane #teacherTrustHow90'));
  ok('V90-37 1280: 시트를 겹쳐 띄우지 않는다', !w.$('#teacherSheet').classList.contains('is-open'));
  ok('V90-38 1280: 카드에도 신뢰 줄이 있다', w.$$('#teacherList .t-trust90').length === 14);

  /* ── 8) 불변 — 단가·수수료·시드·외부 요청 ─────────────────────── */
  const F = A.window.__ttokttokFees80 || null;
  const fees = F && F.defaults ? F.defaults : null;
  const feesTxt = JSON.stringify(fees || {}) + JSON.stringify(F && F.quote ? F.quote({ passId: 'p12', sessions: 1 }) : {});
  ok('V90-39 단가 90,000 · 선생님 70,000 그대로', /90000/.test(feesTxt) && /70000/.test(feesTxt), feesTxt.slice(0, 120));
  ok('V90-40 수수료 22.2%·시드 예약·사업자 정보 그대로',
    /22\.2/.test(HTML) && /TT-261021-7302/.test(HTML) && /225-05-54959/.test(HTML));
  const calls = (A.window.__ttokttokNet && A.window.__ttokttokNet.calls ? A.window.__ttokttokNet.calls : [])
    .filter((u) => !/ttokttok\.test|49-247-132-133\.sslip\.io/.test(u));
  ok('V90-41 외부 요청 없음(OTP 서버 제외)', calls.length === 0, calls.slice(0, 2).join(' | '));

  console.log('\n=== v90 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { console.log('FAILURES:'); fails.forEach((f) => console.log(' - ' + f)); process.exitCode = 1; }
})().catch((e) => { console.error(e); process.exitCode = 1; });
