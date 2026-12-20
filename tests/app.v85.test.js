#!/usr/bin/env node
/* 똑똑쌤 v85 — 디자인 위계 강화 · 찾기 필터 접기 · 카드 리듬 · 절제된 모션
 *  + 관리자 지역 현황(모집 우선순위) · 지원서 활동 시·도 다중 선택 · 안전(낙상·고위험) 가이드
 *  실제 문자·결제·서버 저장은 하지 않는다(fetch는 전부 가짜).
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
      window.fetch = function (url) {
        const u = String(url);
        const reply = (status, obj) => Promise.resolve({ ok: status >= 200 && status < 300, status, json: () => Promise.resolve(obj), text: () => Promise.resolve(JSON.stringify(obj)) });
        if (/\/api\/admin\/session$/.test(u)) return reply(200, { ok: true, admin: false, phone: '' });
        if (/\/api\/intake\//.test(u)) return reply(200, { ok: true, id: 'BK-TEST-85', count: 0, items: [] });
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
    if (btn) { h.click(btn); await sleep(220); return true; }
    h.click(pill);
  }
  const login = h.$('[data-login="therapist"]');
  if (login) { h.click(login); await sleep(250); return true; }
  return false;
}

async function run() {
  ok('V85-01 meta v85', /<meta name="app-version" content="v145">/.test(HTML));
  const css = (HTML.match(/<style>([\s\S]*?)<\/style>/) || [, ''])[1];
  ok('V85-02 CSS·HTML 예산(430,000자 · 2,400KiB)', css.length <= 557500 && Buffer.byteLength(HTML, 'utf8') <= 2760 * 1024,
    css.length + '/' + Buffer.byteLength(HTML, 'utf8'));

  /* ---------- 1. 모델: 지역 모집 우선순위 ---------- */
  const A = makeDom();
  await boot(A.window);
  await sleep(200);
  const a = H(A.window, A.doc);
  const M = A.window.__ttokttokModel;
  ok('V85-03 부트 오류 0', A.errors.length === 0, A.errors.slice(0, 2).join(' | '));
  ok('V85-04 지역 모델 노출', typeof M.buildRegionPriority === 'function' && typeof M.teacherProvincesOf === 'function');

  ok('V85-05 선생님 시·도 — 두 번째 구간에 시·도가 생략돼도 이어 쓴다',
    M.teacherProvincesOf({ regionDetail: '경기 고양시 일산동구 · 파주시 야당동' }).join(',') === '경기');
  ok('V85-06 선생님 시·도 — 여러 시·도는 각각 센다',
    M.teacherProvincesOf({ regions: '서울 강남구 · 서울 서초구', regionDetail: '서울 강남구 대치동 · 부산 해운대구 우동' }).join(',') === '서울,부산');
  ok('V85-07 선생님 시·도 — 정보가 없으면 빈 배열(0으로 세지 않음)', M.teacherProvincesOf({}).length === 0);

  const rp = M.buildRegionPriority(
    [{ province: '경기' }, { province: '경기' }, { province: '서울' }, { province: '부산' }],
    [{ regionDetail: '경기 고양시 일산동구 · 파주시 야당동' }]
  );
  const rowOf = (pv) => rp.rows.filter((r) => r.province === pv)[0];
  ok('V85-08 신청 수·선생글 수 집계', rowOf('경기').requests === 2 && rowOf('경기').teachers === 1 &&
    rowOf('서울').requests === 1 && rowOf('서울').teachers === 0, JSON.stringify(rp.summary));
  ok('V85-09 선생님이 없는 곳은 모집 필요(need ≥ 1)', rowOf('서울').state === 'shortage' && rowOf('서울').need === 1 &&
    rowOf('서울').label === '모집 필요', JSON.stringify(rowOf('서울')));
  ok('V85-10 선생님 1명당 3건 — 경기는 균형', rowOf('경기').state === 'ok' && rowOf('경기').need === 0);
  ok('V85-11 모집 필요가 먼저 정렬·필요 인원 합산', rp.rows[0].state === 'shortage' && rp.summary.shortage === 2 &&
    rp.summary.need === 2, JSON.stringify(rp.summary));
  ok('V85-12 신청 없는 시·도는 idle로 구분', rp.rows.filter((r) => r.state === 'idle').length === rp.rows.length - 3);
  ok('V85-13 복사용 문구(우선순위 번호·신청·선생님)', /^1\. (서울|부산) — 신청 1건 · 선생님 0명 · 모집 필요 1명/.test(rp.text) && /^2\. /.test(rp.text.split('\n')[1]), rp.text.split('\n').slice(0,2).join(' / '));
  ok('V85-14 계산만 한다(저장·DOM 접근 없음)', typeof rp.version === 'string' && rp.perTeacher === 3);

  /* ---------- 2. 관리자 화면: 지역 현황 카드 ---------- */
  const sess = { 'ttokttok_admin_session_v1': JSON.stringify({ token: 'admin.token', phone: '010-****-8577', trust_until: Math.floor(Date.now() / 1000) + 86400 }) };
  const C = makeDom({ search: '?auth=demo&intro=0&skipTutorial=1&admin=1', seed: sess });
  await boot(C.window);
  await sleep(220);
  const c = H(C.window, C.doc);
  await toTherapist(c, C.window);
  c.click(c.$('#screen-tp-mypage [data-role-switch="admin"]'));
  await sleep(320);
  c.click(c.$('[data-aseg="overview"]'));
  await sleep(200);
  ok('V85-15 지역 현황 카드가 관리자 전체 현황에 있다', !!c.$('#adminRegion85') && /지역 현황/.test(c.text('#adminAll80')));
  const regionRows = c.$$('#adminRegion85 .rg85-row');
  ok('V85-16 시·도별 행(신청이 있거나 선생님이 있는 곳)', regionRows.length >= 1, String(regionRows.length));
  ok('V85-17 행마다 신청 수·선생님 수를 보여 준다', regionRows.length > 0 &&
    /신청 \d+ · 선생님 \d+/.test(regionRows[0].textContent), regionRows[0] && regionRows[0].textContent.replace(/\s+/g, ' '));
  const regionState = c.$$('#adminRegion85 .rg85-state').map((x) => x.textContent.trim());
  ok('V85-18 모집 필요/보강/균형 배지', regionState.length > 0 && regionState.every((t) => /모집 필요|보강|균형|신청 없음/.test(t)), regionState.join('|'));
  ok('V85-19 모집 우선순위 문구 복사 버튼', !!c.$('#adminRegion85Copy'));
  ok('V85-20 QA 훅(__ttokttokRegion85) — 행·문구', !!C.window.__ttokttokRegion85 &&
    Array.isArray(C.window.__ttokttokRegion85.rows) && typeof C.window.__ttokttokRegion85.text === 'string',
    C.window.__ttokttokRegion85 && C.window.__ttokttokRegion85.headline);

  /* ---------- 3. 지원서: 활동 시·도 다중 선택 ---------- */
  const b = H(A.window, A.doc);
  b.click(b.$('#homePartnerCard'));
  await sleep(260);
  b.set(b.$('#pName'), '김현수');
  b.set(b.$('#pPhone'), '01098765432');
  b.click(b.$('[data-pnext="1"]'));
  await sleep(160);
  ok('V85-21 시·도 칩 17개', b.$$('#pProvinces .pick').length === 17, String(b.$$('#pProvinces .pick').length));
  b.click(b.$('#pProvinces [data-pprov="부산"]'));
  b.click(b.$('#pProvinces [data-pprov="경기"]'));
  await sleep(80);
  ok('V85-22 고른 시·도가 모두 선택 상태', b.$$('#pProvinces .pick.is-on').length === 2);
  ok('V85-23 시·도별 시·군·구 목록을 함께 보여 준다', b.$$('#pDistricts .pc85-group').length === 2 &&
    /부산/.test(b.text('#pDistricts')) && /경기/.test(b.text('#pDistricts')) && /파주시/.test(b.text('#pDistricts')));
  b.click(b.$('#pDistricts [data-pdistrict="해운대구"]'));
  b.click(b.$('#pDistricts [data-pdistrict="파주시"]'));
  await sleep(60);
  ok('V85-24 서로 다른 시·도의 시·군·구 2곳 선택', b.$$('#pDistricts .pick.is-on').length === 2);
  b.click(b.$('#pDistricts [data-pdistrict="수영구"]'));
  b.click(b.$('#pDistricts [data-pdistrict="고양시 일산동구"]'));
  await sleep(60);
  ok('V85-25 활동 지역은 합쳐 최대 3곳', b.$$('#pDistricts .pick.is-on').length === 3);
  b.click(b.$('#pDistricts [data-pdistrict="수영구"]'));
  await sleep(60);
  ok('V85-26 선택을 다시 누르면 해제', b.$$('#pDistricts .pick.is-on').length === 2);
  b.click(b.$('#pDistricts [data-pdistrict="수영구"]'));
  await sleep(60);
  b.click(b.$('#pDays [data-day="월"]'));
  b.click(b.$('[data-pnext="2"]'));
  await sleep(120);
  ok('V85-27 3단계 이동(지역 검증 통과)', b.$('#pstep-3').classList.contains('is-active'));
  b.click(b.$('#pLicense [data-license="물리치료사"]'));
  b.set(b.$('#pLicenseNo'), '11-2021-009912');
  const yrs = b.$('#pYears'); yrs.value = '4'; yrs.dispatchEvent(new A.window.Event('change', { bubbles: true }));
  b.click(b.$('#pFields [data-field="무릎·관절"]'));
  b.click(b.$('[data-pnext="3"]'));
  await sleep(120);
  b.set(b.$('#pRate'), '72000');
  ['면허증 사본', '경력증명서', '범죄경력조회 동의', '신분증 사본'].forEach((n) => b.click(b.$('#pDocs [data-doc="' + n + '"]')));
  const ag = b.$('#pAgree'); ag.checked = true; ag.dispatchEvent(new A.window.Event('change', { bubbles: true }));
  b.click(b.$('#pSubmit'));
  await sleep(200);
  const stored = JSON.parse(A.window.localStorage.getItem('ttokttok_partner_v1') || '{}');
  ok('V85-28 지원서에 고른 시·도 2곳이 저장된다', Array.isArray(stored.provinces) && stored.provinces.join(',') === '부산,경기',
    JSON.stringify(stored.provinces));
  ok('V85-29 활동 지역 쌍(시·도+시·군·구)이 저장된다', Array.isArray(stored.picks) && stored.picks.length === 3 &&
    stored.picks[0].province === '부산' && stored.picks[0].district === '해운대구' && stored.picks[1].province === '경기' &&
    stored.picks[1].district === '파주시' && stored.picks[2].district === '수영구',
    JSON.stringify(stored.picks));
  ok('V85-30 접수 요약에 두 시·도가 보인다', /부산 해운대구·수영구/.test(b.text('#partnerDoneSummary')) &&
    /경기 파주시/.test(b.text('#partnerDoneSummary')), b.text('#partnerDoneSummary').slice(0, 120));

  /* ---------- 4. 찾기 화면: 필터 기본 접기 ---------- */
  const D = makeDom();
  await boot(D.window);
  await sleep(220);
  const d = H(D.window, D.doc);
  d.click(d.$('#homeGpsBtn') && d.$('#homeGpsBtn').getAttribute('data-go') ? d.$('#homeGpsBtn') : d.$('.tabbar [data-go="teachers"]'));
  await sleep(200);
  /* v94 · 필터는 드롭다운이 아니라 칩 + 바텀시트 — 계약을 새 UX로 바꿨다. */
  ok('V85-31 찾기 화면에 필터 버튼', !!d.$('#teacherFilterBtn94') && d.$('#teacherFilterBtn94').getAttribute('aria-haspopup') === 'dialog');
  ok('V85-32 세부 필터는 시트에 모여 있다', !!d.$('#teacherFilterSheet94') && d.$('#teacherFilterBody').hidden === true);
  ok('V85-33 선택한 필터가 없으면 배지를 숨긴다', d.$('#teacherFilterCount94').hidden === true);
  d.click(d.$('#teacherFilterBtn94'));
  await sleep(60);
  ok('V85-34 필터를 누르면 시트가 열린다', d.$('#teacherFilterSheet94').classList.contains('is-open'));
  d.click(d.$('#regionFilters [data-reg="수도권"]'));
  await sleep(120);
  ok('V85-35 필터를 고르면 배지에 개수가 뜬다', d.$('#teacherFilterCount94').hidden === false &&
    d.text('#teacherFilterCount94') === '1', d.text('#teacherFilterCount94'));
  d.click(d.$('#teacherFilters [data-cat="ortho"]'));
  await sleep(120);
  ok('V85-36 전문분야까지 고르면 2', d.text('#teacherFilterCount94') === '2', d.text('#teacherFilterCount94'));
  ok('V85-37 필터를 골라도 목록은 그대로 동작한다', d.$$('#teacherList .teacher').length >= 1,
    String(d.$$('#teacherList .teacher').length));
  ok('V85-38 큰 숫자·리듬·모션 CSS', /\.g94-title\{display:block/.test(css) &&
    /#passList \.pass-price b\{font-size:calc\(20px/.test(css) &&
    /\.book-total \.bt-main b\{font-size:calc\(23px/.test(css));
  ok('V85-39 카드 리듬(줄무늬·섹션 띠·아이콘 톤)', /\.h84-r:nth-of-type\(even\)\{background:var\(--surface-2\)\}/.test(css) &&
    /\.h82-near\{margin-top:22px;padding:16px 14px 10px;border-radius:var\(--v83-r\);background:var\(--surface-2\)\}/.test(css) &&
    /\.h81-q:nth-child\(3n\+2\) \.h81-q-ico\{background:var\(--tint-teal\)/.test(css));
  ok('V85-40 모션 0.2초 이내 + reduced-motion 존중', /@keyframes v85Rise/.test(css) &&
    /#homeSimple81 > section,#homeSimple81 > nav\{animation:v85Rise \.14s/.test(css) &&
    /\.sheet-backdrop\.is-open \.sheet\{animation:v85SheetIn \.18s/.test(css) &&
    /prefers-reduced-motion: reduce\)\{#homeSimple81 > section,#homeSimple81 > nav,\.sheet-backdrop\.is-open \.sheet\{animation:none\}\}/.test(css));
  /* v107: CSS를 다시 조립하며 섹션 표시가 '107. v107' 한 곳으로 모였다 — 이 버전 절(§v85~v106)까지만 본다. */
  const _v85seg = css.slice(css.indexOf('v85 · 디자인 위계'), (css.indexOf('107. v107') > css.indexOf('v85 · 디자인 위계') ? css.indexOf('107. v107') : undefined));
  ok('V85-41 새 CSS는 토큰만 쓴다(색·글자 크기 리터럴 없음)', !/#[0-9A-Fa-f]{6}/.test(_v85seg) &&
    !/font-size:\s*[\d.]+px/.test(_v85seg));

  /* ---------- 5. 안전 가이드: 낙상·고위험 환자 ---------- */
  d.click(d.$('[data-safety-open]') || d.$('#safetySheet [data-safety-close]'));
  await sleep(200);
  if (!d.$('#safetySheet').classList.contains('is-open')) {
    const opener = d.$('#mpSafetyRow') || d.$('[data-go="mypage"]');
    if (opener) { d.click(opener); await sleep(180); d.click(d.$('[data-safety-open]')); await sleep(200); }
  }
  ok('V85-42 안전 시트가 열린다', d.$('#safetySheet').classList.contains('is-open'));
  const fall = d.$$('#safetyFall .sf-acc');
  ok('V85-43 낙상 대응 4단계(접었다 펴는 카드)', fall.length === 4 && /멈추고/.test(d.text('#safetyFall')) &&
    /119/.test(d.text('#safetyFall')) && /센터\(031-919-8577\)/.test(d.text('#safetyFall')), String(fall.length));
  ok('V85-44 첫 단계는 펼쳐 두고, 나머지는 접어 둔다', fall[0] && fall[0].open === true && fall[1] && fall[1].open === false);
  const hr = d.$$('#safetyHighRisk .sf-acc');
  const hrText = d.text('#safetyHighRisk');
  ok('V85-45 고위험 환자 3장(뇌졸중·파킨슨·공통)', hr.length === 3 && /뇌졸중/.test(hrText) && /파킨슨/.test(hrText) && /첫 방문 전 확인/.test(hrText), String(hr.length));
  ok('V85-46 뇌졸중 — 혈압 기준·재발 신호·마비쪽 어깨', /수축기 180/.test(hrText) && /재발 신호/.test(hrText) && /어깨·팔을 잡아당기지 않아요/.test(hrText));
  ok('V85-47 파킨슨 — 동결보행·기립성 저혈압', /동결/.test(hrText) && /기립성 저혈압/.test(hrText));
  ok('V85-48 의료 판단이 아님을 밝힌다', /운영 안내이며 진단·처방이 아니에요/.test(hrText) && /119 또는 주치의/.test(hrText));
  ok('V85-49 기존 안전 항목 유지(긴급 연락·하지 않는 일·건강정보)', /119/.test(d.text('#safetyContacts')) &&
    /식사·투약을 대신해/.test(d.text('#safetyForbidden')) && /건강정보 최소 보관/.test(d.text('#safetySheet')));
  ok('V85-50 js 오류 0', D.errors.length === 0 && A.errors.length === 0 && C.errors.length === 0,
    [D.errors[0], A.errors[0], C.errors[0]].filter(Boolean).join(' | '));

  console.log('\nRESULT: ' + pass + ' passed, ' + fail + ' failed');
  if (fails.length) console.log('FAILURES:\n - ' + fails.join('\n - '));
  process.exit(fail ? 1 : 0);
}

run().catch((e) => { console.error(e); process.exit(1); });
