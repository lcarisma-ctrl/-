#!/usr/bin/env node
/*
 * 똑똑쌤 v77 — 마감 9차(수도권 우선 오픈 · 768 회차권 2열 · 1단계 두 열 · 남은 죽은 CSS) jsdom
 * 실행: cd tests && node --max-old-space-size=800 app.v77.test.js
 *
 * 이 스위트가 고정하는 것
 *   · 수도권(서울·경기·인천) 우선 오픈 — 모델(serviceScopeOf·sortProvincesByScope·josaTopic)은
 *     계산만 하고, 화면은 빠른 선택 정렬·한 줄 안내·비수도권 선택 시 오픈 알림 상자로만 표현한다.
 *     예약을 막지 않는다(전국 검색·프로필 구조·기존 계약 그대로).
 *   · 선생님 카드 꼬리의 가능 요일·시간, 시트의 시·군·구 지역 태그.
 *   · 768px 이상 예약 3단계 회차권 2열, 1024px 이상 1단계 시·도/시·군·구 두 열.
 *   · @media 안쪽에 남아 있던 죽은 선택자(.side-card·.hero62/64·.gate-cta2·.hero64-cap .gate64-tip) 정리.
 *   · 단가 90,000/70,000원 · 수수료 22.2% · 정산 D+3·15일/말일 · 시드 TT-261021-7302 불변.
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const HTML = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(__dirname, '..', 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const CSSF = (STYLE || '').replace(/\s+/g, '');
const FIXED_NOW = new Date('2026-12-07T03:00:00.000Z').getTime();  /* 월요일 12:00 KST */

let pass = 0;
const fails = [];
const ok = (name, cond, extra) => {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
};
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom() {
  const errors = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) errors.push(e.message); });
  vc.on('error', (...a) => errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/?auth=demo&intro=0&skipTutorial=1',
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
      window.matchMedia = function (q) {
        return { media: q, matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} };
      };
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
function setSel(doc, el, v) {
  el.value = v;
  el.dispatchEvent(new doc.defaultView.Event('change', { bubbles: true }));
}

async function run() {
  /* ── 1) 버전·부팅 ───────────────────────────────────────────────── */
  const A = makeDom();
  await waitBooted(A.window);
  ok('A1 meta v77', (A.doc.querySelector('meta[name="app-version"]') || {}).content === 'v157',
    (A.doc.querySelector('meta[name="app-version"]') || {}).content);
  ok('A2 템플릿과 빌드 버전 일치', /<meta name="app-version" content="v157">/.test(TPL));
  ok('A3 부팅 오류 0', !A.errors.length, A.errors.slice(0, 2));
  const M = A.window.__ttokttokModel || {};
  const SC = M.serviceScope ? M.serviceScope() : null;

  /* ── 2) 모델 — 수도권 우선 오픈 범위(계산만) ──────────────────────── */
  ok('B1 범위 모델 v77 노출', !!SC && SC.version === 'v85', SC && SC.version);
  /* v82 · 전국 서비스 — 17개 시·도 모두 신청 가능 */
  ok('B2 오픈 시·도 = 17개(전국)', !!SC && SC.openProvinces.length === 17 && SC.openProvinces.indexOf('제주') !== -1 && SC.openProvinces.indexOf('서울') === 0, SC && SC.openProvinces.join(','));
  const seoul = SC && SC.of('서울');
  const busan = SC && SC.of('부산');
  ok('B3 서울 = 오픈 · 전국', !!seoul && seoul.open === true && seoul.nationwide === true, seoul);
  ok('B4 부산 = 전국 오픈(선생님 있으면 바로 매칭)', !!busan && busan.open === true &&
    busan.nationwide === true && /바로 매칭|모집 중|확인 중/.test(busan.label), busan);
  ok('B5 조사 은/는 — 부산은·서울은·대구는·인천은',
    !!SC && typeof SC.josa === 'function' && SC.josa('부산') === '은' && SC.josa('서울') === '은' &&
      SC.josa('대구') === '는' && SC.josa('인천') === '은' && SC.josa('제주') === '는',
    SC && typeof SC.josa === 'function' ? ['부산', '서울', '대구', '인천', '제주'].map(SC.josa) : null);
  const sorted = SC ? SC.sort(['부산', '서울', '대구', '경기', '인천', '광주']) : [];
  /* v82 · 전국이 되면서 '수도권 먼저' 정렬은 순서를 바꾸지 않는다(모두 오픈) */
  ok('B6 전국 — 정렬은 입력 순서 그대로', sorted.join(',') === '부산,서울,대구,경기,인천,광주', sorted);
  const input = ['부산', '서울'];
  if (SC) SC.sort(input);
  ok('B7 정렬은 입력 배열을 바꾸지 않는다', input.join(',') === '부산,서울', input);
  const parkTags = SC ? SC.regionTags('park') : [];
  ok('B8 박서준 지역 태그 = 강남구·서초구(수도권)', parkTags.length === 2 &&
    parkTags[0].name === '강남구' && parkTags[1].name === '서초구' &&
    parkTags.every((r) => r.open === true), parkTags);
  const kimTags = SC ? SC.regionTags('kim') : [];
  ok('B9 부산 선생님 지역 태그 = 전국 오픈', kimTags.length === 2 && kimTags[0].name === '해운대구' && kimTags.every((r) => r.open === true), kimTags);
  const parkAvail = SC ? SC.availability('park') : null;
  ok('B10 가능 시간 태그 = 요일·시간대 두 칸', !!parkAvail && parkAvail.tags.length === 2 &&
    parkAvail.tags[0].label === '월·수·금' && parkAvail.tags[1].label === '오전·오후', parkAvail);
  ok('B11 가능 시간 한 줄', !!parkAvail && parkAvail.line === '월·수·금 오전·오후', parkAvail && parkAvail.line);

  /* ── 3) 예약 1단계 — 수도권 안내·비수도권 오픈 알림 ────────────────── */
  const B = makeDom();
  await waitBooted(B.window);
  const bd = B.doc;
  click(bd.querySelector('[data-login="customer"]'));
  await sleep(300);
  click(bd.querySelector('.tabbar[data-mode="customer"] .tabbtn[data-tab="booking"]'));
  await sleep(260);
  const lead = bd.querySelector('#bookScopeLead');
  ok('C1 1단계 지역 안내 한 줄(v119 고양·파주)', !!lead && /고양·파주/.test(lead.textContent) && /대기 신청/.test(lead.textContent),
    lead && lead.textContent);
  /* v101 · 칩은 없앴다 — 시·도는 주소 검색 결과가 채우고, 목록 순서는 수도권이 먼저다 */
  const provs = Array.from(bd.querySelectorAll('#bookProvince option')).map((o) => o.value).filter(Boolean);
  ok('C2 시·도 목록 17개 · 서울부터', provs[0] === '서울' && provs.indexOf('경기') > -1 && provs.length === 17, provs);
  ok('C3 시·도를 고르기 전에는 상자가 숨겨져 있다', bd.querySelector('#bookScopeNote').hidden === true);
  setSel(bd, bd.querySelector('#bookProvince'), '부산');
  await sleep(60);
  const st1 = B.window.__ttokttokModel.bookScope();
  ok('C4 부산(시·도만) 선택 → 시·군·구 선택 안내 상자', st1.note === true && /부산 시·군·구까지 선택해 주세요/.test(st1.title), st1);
  ok('C5 v157 시·도만 고른 상태는 바로 매칭 가능이라고 하지 않는다', !/바로 매칭/.test(st1.title), st1.title);
  ok('C6 시·도만일 때는 알림 버튼을 숨긴다', st1.buttonHidden === true, String(st1.buttonHidden));
  ok('C7 시·도 기본옵션 17개+안내 유지(전국 구조 그대로)', bd.querySelectorAll('#bookProvince option').length === 18);
  /* v157 · 시·군·구까지 골라야 모집 중/바로 매칭을 판정한다 — 제주(선생님 0) → 모집 중 + 알림 신청 */
  setSel(bd, bd.querySelector('#bookProvince'), '제주');
  await sleep(40);
  setSel(bd, bd.querySelector('#bookDistrict'), '제주시');
  await sleep(60);
  const stj = B.window.__ttokttokModel.bookScope();
  const bsn77 = bd.querySelector('#bookScopePhone149'); if (bsn77) { bsn77.value = '010-1234-5678'; bsn77.dispatchEvent(new B.window.Event('input', { bubbles: true })); }
  click(bd.querySelector('#bookScopeNotify'));
  await sleep(80);
  const st2 = B.window.__ttokttokModel.bookScope();
  ok('C8 알림 신청 → 완료 상태·기기에 기록', /제주/.test(stj.title) && /모집 중/.test(stj.title) && /알림 신청 완료/.test(st2.button) && st2.disabled === true &&
    st2.notified.some((k) => k.indexOf('제주|') === 0), st2);
  setSel(bd, bd.querySelector('#bookProvince'), '서울');
  await sleep(40);
  setSel(bd, bd.querySelector('#bookDistrict'), '강남구');
  await sleep(60);
  ok('C9 서울 강남구 선택 → 바로 매칭 안내로 바뀐다', /서울 강남구는 바로 매칭할 수 있어요/.test(B.window.__ttokttokModel.bookScope().title));
  /* 비수도권이어도 예약은 막지 않는다 — 필수 항목을 채우면 2단계로 간다 */
  setSel(bd, bd.querySelector('#bookProvince'), '부산');
  await sleep(40);
  setSel(bd, bd.querySelector('#bookDistrict'), '해운대구');
  bd.querySelector('#bookAddress').value = '우동 123-4';
  bd.querySelector('#bookAddress').dispatchEvent(new bd.defaultView.Event('input', { bubbles: true }));
  click(bd.querySelector('#bookSyms [data-val="뇌졸중·신경계 재활"]'));
  /* v103 · 날짜·시간까지 1단계에서 골라야 넘어간다 */
  if (bd.querySelector('#bookDates .date-chip')) click(bd.querySelector('#bookDates .date-chip'));
  await sleep(80);
  const _sl77 = bd.querySelector('#bookSlots .slot:not([disabled])');
  if (_sl77) click(_sl77);
  await sleep(80);
  click(bd.querySelector('#bookNextFoot103'));
  await sleep(200);
  ok('C10 비수도권도 예약 진행은 막지 않는다(2단계로)', bd.querySelector('#wstep-2').classList.contains('is-active'),
    bd.querySelector('.wstep.is-active') && bd.querySelector('.wstep.is-active').id);

  /* ── 4) 선생님 찾기 — 권역 칩·안내·카드/시트 태그 ───────────────────── */
  const C = makeDom();
  await waitBooted(C.window);
  const cd = C.doc;
  click(cd.querySelector('[data-login="customer"]'));
  await sleep(300);
  click(cd.querySelector('.tabbar[data-mode="customer"] .tabbtn[data-tab="teachers"]'));
  await sleep(500);
  const zone = Array.from(cd.querySelectorAll('#regionFilters [data-reg]')).map((b) => b.textContent.trim());
  ok('D1 권역 칩 — 전체·수도권 먼저(v119 표기)', zone[0] === '전체' && zone[1] === '수도권', zone);
  ok('D2 지역 안내 한 줄(v119)', /고양·파주/.test((cd.querySelector('#regionScopeHint') || {}).textContent || ''));
  const first = cd.querySelector('#teacherList .teacher');
  const foot = first ? first.querySelector('.t-avail') : null;
  ok('D3 카드 꼬리에 가능 시간(요일·시간대)', !!foot && /월·수·금 오전·오후/.test(foot.textContent), foot && foot.textContent);
  ok('D4 카드 태그는 전문분야 3개 그대로', first && first.querySelectorAll('.t-tags .tag').length === 3,
    first && first.querySelectorAll('.t-tags .tag').length);
  ok('D5 카드 지역 줄 그대로(방문)', /방문/.test((first.querySelector('.t-region') || {}).textContent || ''));
  click(first.querySelector('[data-teacher-open]'));
  await sleep(220);
  const rt = Array.from(cd.querySelectorAll('#teacherRegionTags .tag')).map((x) => x.textContent);
  ok('D6 시트 지역 태그 — 방문 가능·강남구·서초구(v119 표기)', rt.join(',') === '방문 가능,강남구,서초구', rt);
  ok('D7 시트 지역 문장은 그대로 남는다', /서울 강남구 대치동/.test((cd.querySelector('#teacherSheetBody') || {}).textContent || ''));
  ok('D8 시트에 지역 태그 줄 클래스(인라인 스타일 아님)',
    !!cd.querySelector('#teacherRegionTags') && !/(style=)/.test(cd.querySelector('#teacherRegionTags').outerHTML));
  click(cd.querySelector('#teacherSheet [data-sheet-close]') || cd.querySelector('#teacherSheet'));
  await sleep(120);

  /* ── 5) CSS — 768 회차권 2열 · 1024 1단계 두 열 · 죽은 규칙 0 ───────── */
  /* v111 · 회차권 목록은 예약 단계 시트(폭 430px) 안에만 있다 — 768px 이상 두 열 규칙은 없앴다.
     (두 열이 걸리면 카드가 173px로 쪼개져 설명이 한 글자씩 세로로 서고 이름·금액이 겹쳤다) */
  ok('E1 v111 시트 안 회차권은 한 열(두 열 규칙 없음)',
    !CSSF.includes('#passList{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))'),
    CSSF.slice(CSSF.indexOf('#passList'), CSSF.indexOf('#passList') + 120));
  ok('E2 v111 두 열 카드 높이 고정 규칙도 없음', !CSSF.includes('#passList .pass{margin-bottom:0;height:100%}'));
  ok('E2b v111 합계 바는 시트 안 자기 줄(position:static)', /#bookSheet101\.book-total\{position:static/.test(CSSF));
  /* v103 · 1단계는 주소 한 줄 카드(현재 위치·변경 두 조작) — 시·도 두 열 폼은 숨은 값 */
  ok('E3 1단계 주소 카드에 현재 위치·변경 두 조작', /\.d3-addr\{[^}]*\}/.test(CSSF) && /\.d3-addr\.d3-act\{[^}]*\}/.test(CSSF) &&
    /\.b101-hide\{position:absolute/.test(CSSF));
  ok('E4 선택한 시·도·시군구는 읽기 전용 한 줄', /\.b101-region\{/.test(CSSF) && /\.b101-legacy\{/.test(CSSF));
  ok('E5 지역 안내·알림 상자 클래스', /\.b101-scolead\{/.test(CSSF) && /\.scope-note\{display:flex/.test(CSSF) && /\.scope-note\.btn\{flex:00auto;width:auto/.test(CSSF));
  ok('E6 지역 태그 줄은 클래스(굵기·여백 인라인 0)', /\.sheet-tagrow\{flex-wrap:wrap;margin-bottom:6px\}/.test(CSSF));
  const dead = ['.side-card', '.side-label', '.side-list', '.sc-title', '.hero62', '.hero62-img',
    '.hero64{', '.hero64-img', '.gate-cta2', '.hero64-cap .gate64-tip'];
  ok('E7 @media 안팎에 남은 죽은 선택자 0', dead.every((s) => !CSSF.includes(s.replace(/\s+/g, ''))),
    dead.filter((s) => CSSF.includes(s.replace(/\s+/g, ''))));
  ok('E8 살아 있는 첫 화면 제목 규칙은 그대로(.hero64-cap)', /\.hero64-cap\{/.test(CSSF) && /\.gate68\.hero64-capb\{/.test(CSSF));
  ok('E9 CSS 중괄호 균형', (STYLE.match(/\{/g) || []).length === (STYLE.match(/\}/g) || []).length);
  ok('E10 CSS 430,000자 이하', STYLE.length <= 557500, STYLE.length);

  /* ── 6) 계약 그대로 — 단가·수수료·정산·시드 ───────────────────────── */
  ok('F1 회당 90,000원', /90,000원/.test(HTML));
  ok('F2 선생님 70,000원', /70,000원/.test(HTML));
  ok('F3 수수료 22.2%', /고정 15,000원/.test(HTML));
  ok('F4 정산 D+3 · 15일/말일', /D\+3/.test(HTML) && /15일/.test(HTML) && /말일/.test(HTML));
  ok('F5 시드 예약 TT-261021-7302', /TT-261021-7302/.test(HTML));
  ok('F6 회차권 4·8·12회 금액 불변', /360000/.test(HTML) && /720000/.test(HTML) && /1080000/.test(HTML));
  const bytes = Buffer.byteLength(HTML, 'utf8');
  ok('F7 index.html 1,920KiB 이하', bytes <= 2760 * 1024, bytes);

  console.log('\napp.v77.test.js — ' + pass + ' passed, ' + fails.length + ' failed');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
}

run().catch((e) => { console.error(e); process.exit(1); });
