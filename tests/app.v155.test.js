#!/usr/bin/env node
/*
 * 똑똑쌤 v158 — P0 전수 마감
 *   · [승인] 면허 심사·배상책임보험 준비 중 예약·결제 차단 → 상담 신청·오픈 알림만(#consult155Sheet)
 *   · [승인] 사업장 주소 동·호수(111동 4603호) 제거
 *   · 카카오 우편번호 t1.kakaocdn.net 교체 + embed 레이어(빈 새 탭 제거) + 주소↔시군구 불일치 경고
 *   · 지역 판정 — 고양시 일산동구·파주시만 '바로 매칭 가능', 경기 나머지 5곳은 '모집 중'
 *   · 예시 데이터(시드) 비노출 · 4/8/12회권 잔재 제거 · 내부 정산(수당·수수료·정산) 고객 화면 0
 *   · 뮤즈 P0 버그 — 투명 레이어 · 초안 미리 채움 · 선생님 요약 · 요금 규칙 닫힘 · 고객센터 z-index · 프로필 · 검색 칩 · #admin · 카카오 뒤로가기 · 날짜 표기
 * 실행: cd tests && node --max-old-space-size=2600 app.v155.test.js
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = path.join(__dirname, '..');
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(ROOT, 'src', 'app.template.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const QAGATE = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
const SHOT_DIR = path.join(ROOT, 'downloads', 'v155-shot');
const MEASURE_PATH = path.join(SHOT_DIR, 'v155_measure.json');
const DESIGN_PATH = path.join(ROOT, 'DESIGN-v155.md');

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function makeDom(o) {
  o = o || {};
  const st = { errors: [] };
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => { if (!/Not implemented/.test(e.message)) st.errors.push(e.message); });
  vc.on('error', (...a) => st.errors.push(a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/?intro=0&skipTutorial=1',
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(window) {
      window.fetch = function () { return Promise.resolve({ ok: true, status: 200, text: () => Promise.resolve('{"ok":true}'), json: () => Promise.resolve({ ok: true }) }); };
      window.matchMedia = window.matchMedia || (() => ({ matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} }));
      window.scrollTo = function () {};
      if (window.HTMLElement) window.HTMLElement.prototype.scrollIntoView = function () {};
      if (o.devtools) window.__TT_DEVTOOLS__ = true;
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, st };
}
async function boot(o) {
  const ctx = makeDom(o);
  const until = Date.now() + 40000;
  while (!ctx.window.__ttokttokBooted && Date.now() < until) await sleep(30);
  await sleep(300);
  return ctx;
}
function helpers(w, doc) {
  const $ = (s) => doc.querySelector(s);
  const $$ = (s) => Array.from(doc.querySelectorAll(s));
  const click = (el) => { if (el) el.dispatchEvent(new w.MouseEvent('click', { bubbles: true, cancelable: true })); };
  const fire = (el, t) => { if (el) el.dispatchEvent(new w.Event(t, { bubbles: true })); };
  const setVal = (el, v) => { if (!el) return; el.value = v; fire(el, 'input'); fire(el, 'change'); };
  const setSel = (el, v) => { if (!el) return; el.value = v; fire(el, 'change'); };
  const text = (s) => { const e = (typeof s === 'string' ? $(s) : s); return e ? e.textContent.replace(/\s+/g, ' ').trim() : ''; };
  return { $, $$, click, fire, setVal, setSel, text };
}

(async function main() {
  const MEASURE = fs.existsSync(MEASURE_PATH) ? JSON.parse(fs.readFileSync(MEASURE_PATH, 'utf8')) : null;
  const DESIGN = fs.existsSync(DESIGN_PATH) ? fs.readFileSync(DESIGN_PATH, 'utf8') : '';
  const bytes = Buffer.byteLength(HTML, 'utf8');
  const cssLen = STYLE.length;

  /* ══ A. 버전 · 예산 · 불변 ══════════════════════════════════════ */
  ok('A1 meta v155 (HTML·TPL)', /<meta name="app-version" content="v158">/.test(HTML) && /<meta name="app-version" content="v158">/.test(TPL));
  ok('A2 마이페이지 푸터·설정 시트 v155', /id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v158</.test(HTML) && /id="setVer98">똑똑쌤 v158 ·/.test(HTML));
  ok('A3 옛 표기(똑똑쌤 v154) 없음', !/똑똑쌤 v154/.test(HTML) && !/content="v154"/.test(TPL));
  ok('A4 CSS 542,865자 · 여유 15,135(≥12,000) · 중괄호 5,736 · @media 186 · 글자 1,549 · 모서리 868/668', (function () {
    const br = (STYLE.match(/border(-[a-z]+)*-radius:/g) || []).length;
    const brVar = (STYLE.match(/border-radius:var\(/g) || []).length + (STYLE.match(/border-radius:calc\(var\(/g) || []).length;
    return cssLen === 542865 && 558000 - cssLen === 15135 && cssLen <= 558000 && (STYLE.match(/\{/g) || []).length === 5736 && (STYLE.match(/\}/g) || []).length === 5736 &&
      (STYLE.match(/@media/g) || []).length === 186 && (STYLE.match(/font-size:/g) || []).length === 1549 && br === 868 && brVar === 668;
  })(), cssLen);
  ok('A5 index.html 2,782,658 bytes — 2,760KiB(2,826,240) 이하 · 여유 43,582(≥30,000)', bytes === 2782658 && bytes <= 2760 * 1024 && 2760 * 1024 - bytes === 43582 && 2760 * 1024 - bytes >= 30000, bytes);
  ok('A6 호칭 — 작업치료사 유지 · 재활치료사 0건', (HTML.match(/작업치료사/g) || []).length >= 26 && !/재활치료사/.test(HTML) && !/재활치료사/.test(TPL));
  ok('A7 전화번호 그대로(010 2회 / 031 27회·26줄) · 시크릿 키 0건 · live_gck 1곳',
    (HTML.match(/010-9218-8577/g) || []).length === 2 && (HTML.match(/031-919-8577/g) || []).length === 27 &&
    HTML.split('\n').filter((l) => l.includes('031-919-8577')).length === 26 &&
    !/live_sk_|live_gsk_|service_role|sb_secret_|SOLAPI/.test(HTML) && (HTML.match(/live_gck_/g) || []).length === 1);
  ok('A8 결제 모듈 — TT_PAY_CONFIG.mode live 코드 유지 · allowedPasses 유지', /mode: 'live'/.test(HTML) && /allowedPasses/.test(HTML));
  ok('A9 qa_gate JSDOM_SUITES 에 app.v155.test.js 등록', /"app\.v155\.test\.js"/.test(QAGATE));
  ok('A10 DESIGN-v155.md · v156 후보 기록', !!DESIGN && /v156 후보/.test(DESIGN) && /선생님 지원 폼/.test(DESIGN));

  /* ══ B. [승인] 사업장 주소 동·호수 마스킹 ═══════════════════════ */
  ok('B1 HTML·TPL 에 111동 · 4603 0건', !/111동/.test(HTML) && !/4603/.test(HTML) && !/111동/.test(TPL) && !/4603/.test(TPL));
  ok('B2 사업장 주소는 도로명까지만 — 경기도 파주시 와석순환로515번길 10', /address: '경기도 파주시 와석순환로515번길 10'/.test(HTML) && (HTML.match(/경기도 파주시 와석순환로515번길 10/g) || []).length >= 4);
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('#gateBizLink149')); await sleep(160);
    const fb = w.text('#faqBizInfo');
    const gb = w.text('#gateBizInfo');
    ok('B3 jsdom — 약관 시트 사업자 정보에 동·호수 없음', /와석순환로515번길 10/.test(fb) && !/111동|4603/.test(fb) && /225-05-54959/.test(fb), fb.slice(0, 90));
    ok('B4 jsdom — #gateBizInfo 동·호수 0', !/111동|4603/.test(gb) && /와석순환로515번길 10/.test(gb), gb.slice(0, 80));
    W.dom.window.close();
  }

  /* ══ C. 카카오 우편번호 교체 + embed + 불일치 경고 ══════════════ */
  ok('C1 옛 t1.daumcdn.net 0건 · 새 t1.kakaocdn.net 우편번호 URL 1곳', !/daumcdn/.test(HTML) && (HTML.match(/https:\/\/t1\.kakaocdn\.net\/mapjsapi\/bundle\/postcode\/prod\/postcode\.v2\.js/g) || []).length === 1);
  ok('C2 코드 — .open() 팝업 대신 embed 레이어(#postcodeLayer97 · #postcodeEmbed97) · kakao.Postcode 우선',
    /id="postcodeLayer97"/.test(HTML) && /id="postcodeEmbed97"/.test(HTML) &&
    /new PC155\(\{[\s\S]{0,2200}\}\)\.embed\(host155\)/.test(HTML) &&
    /\(window\.kakao && window\.kakao\.Postcode\) \|\|/.test(HTML) && !/new window\.daum\.Postcode\(/.test(HTML));
  ok('C3 주소↔시군구 불일치 경고 요소·함수', /id="bookAddrMismatch155"/.test(HTML) && /function syncAddrMismatch155\(\)/.test(HTML) && /function addrMismatch155\(\)/.test(HTML) && /\.addr-mismatch155\{/.test(STYLE));
  {
    const W = await boot({ devtools: true });
    const w = helpers(W.window, W.doc);
    w.click(w.$('[data-login="demo"]')); await sleep(220);
    w.click(w.$('#guestHome [data-book="p1"]')); await sleep(320);
    w.setVal(w.$('#bookAddress'), '경기도 파주시 야당동 123'); await sleep(120);
    const autoOk = w.$('#bookProvince').value === '경기' && w.$('#bookDistrict').value === '파주시' && w.$('#bookAddrMismatch155').hidden === true;
    w.setSel(w.$('#bookDistrict'), '성남시 분당구'); await sleep(120);
    const warn = w.$('#bookAddrMismatch155');
    ok('C4 jsdom — 주소로 시·군·구 자동 선택 · 다르게 바꾸면 경고 표시(주소의 지역/고른 방문 지역)', autoOk && warn.hidden === false && /주소의 지역\(경기 파주시\)/.test(warn.textContent) && /고른 방문 지역\(경기 성남시 분당구\)/.test(warn.textContent), w.text(warn));
    w.setSel(w.$('#bookDistrict'), '파주시'); await sleep(100);
    ok('C5 jsdom — 일치하면 경고 숨김', warn.hidden === true);
    W.dom.window.close();
  }

  /* ══ D. 지역 판정 정합성 — 고양·파주만 바로 매칭 가능 ═══════════ */
  ok('D1 regionMatch·bookSupplyOf 시·군·구 단위(teacherDistrictIdsOf) 코드', /function regionMatch\(province, district\)/.test(HTML) && /teacherDistrictIdsOf\(t\)\.indexOf\(did\)/.test(HTML) && /function bookSupplyOf\(prov, district\)/.test(HTML));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('#gateRegionBtn')); await sleep(200);
    w.setSel(w.$('#regionProvince'), '경기'); await sleep(120);
    const res = {};
    ['고양시 일산동구', '파주시', '성남시 분당구', '용인시 수지구', '수원시 영통구', '부천시', '남양주시'].forEach((d) => {
      w.setSel(w.$('#regionDistrict'), d);
      res[d] = w.text('#regionResult');
    });
    const ready = ['고양시 일산동구', '파주시'].every((d) => /바로 매칭 가능/.test(res[d]) && /선생님 1명/.test(res[d]));
    const others = ['성남시 분당구', '용인시 수지구', '수원시 영통구', '부천시', '남양주시'].every((d) => /모집 중/.test(res[d]) && !/활동중|바로 매칭 가능/.test(res[d]));
    ok('D2 jsdom(프로덕션) — 경기 7곳 중 고양시 일산동구·파주시만 바로 매칭 가능(1명) · 나머지 5곳 모집 중', ready && others, res);
    W.dom.window.close();
  }
  {
    const W = await boot({ devtools: true });
    const w = helpers(W.window, W.doc);
    w.click(w.$('[data-login="demo"]')); await sleep(200);
    w.click(w.$('#guestHome [data-book="p1"]')); await sleep(300);
    w.setSel(w.$('#bookProvince'), '경기'); await sleep(80);
    w.setSel(w.$('#bookDistrict'), '부천시'); await sleep(120);
    const t1 = w.text('#bookScopeTitle'); const off1 = w.$('#bookNextFoot103').disabled;
    w.setSel(w.$('#bookDistrict'), '파주시'); await sleep(120);
    const t2 = w.text('#bookScopeTitle'); const off2 = w.$('#bookNextFoot103').disabled;
    ok('D3 jsdom(devtools) — 예약 1단계 지역 안내도 시·군·구 기준: 부천시 모집 중(다음 비활성) · 파주시 바로 매칭(다음 활성)',
      /경기 부천시는 선생님 모집 중이에요/.test(t1) && off1 === true && /경기 파주시는 바로 매칭할 수 있어요/.test(t2) && off2 === false, [t1, off1, t2, off2]);
    W.dom.window.close();
  }

  /* ══ E. [승인] 예약·결제 게이트 → 상담 신청·오픈 알림만 ══════════ */
  ok('E1 게이트 코드 — TT_INSURANCE_READY155=false · bookGateOpen155 · 차단 지점(예약·3단계·결제·10회권 시트)', /var TT_INSURANCE_READY155 = false;/.test(HTML) && /function bookGateOpen155\(\)/.test(HTML) &&
    /if \(!bookGateOpen155\(\)\) \{ try \{ openConsult155\(\); \} catch \(eG155\) \{\} return; \}/.test(HTML) && /n === 3 && !bookGateOpen155\(\)/.test(HTML) && /n === 2 && !bookGateOpen155\(\)/.test(HTML) &&
    /function openPassSheet\(\) \{\s*if \(!bookGateOpen155\(\)\)/.test(HTML));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('[data-login="demo"]')); await sleep(320);
    const g = W.window.__ttBookGate155;
    ok('E2 jsdom(프로덕션) — 게이트 닫힘 · 준비된 선생님 0 · 심사/보험 대기 ≥1 · 홈 배너 노출', !!g && g.open === false && g.readyCount === 0 && g.pendingCount >= 1 && g.insuranceReady === false && w.$('#homeGateNotice155').hidden === false, g);
    ok('E3 jsdom — 홈 버튼 라벨이 상담 신청으로 일치(게스트 홈 · 홈 CTA)', /상담 신청/.test(w.text('#guestHome [data-book="p1"]')) && /상담 신청/.test(w.text('#homeCta103')) && /상담 신청/.test(w.text('.hs97-cta')), [w.text('#guestHome [data-book="p1"]'), w.text('#homeCta103')]);
    w.click(w.$('#guestHome [data-book="p1"]')); await sleep(240);
    ok('E4 jsdom — 예약 버튼 → 예약 마법사(#bookSheet101) 대신 상담 시트(#consult155Sheet)만 열림', w.$('#consult155Sheet').classList.contains('is-open') && !w.$('#bookSheet101').classList.contains('is-open'));
    w.click(w.$('[data-consult155-close]')); await sleep(80);
    w.click(w.$('#consult155Send')); await sleep(60);
    const bad = w.$('#f-consult155Phone').classList.contains('is-error') && !(W.window.localStorage.getItem('ttokttok_region_notice_v1') || '').includes('consult155|');
    w.setVal(w.$('#consult155Phone'), '01012345678'); await sleep(30);
    w.click(w.$('#consult155Send')); await sleep(100);
    const notes = JSON.parse(W.window.localStorage.getItem('ttokttok_region_notice_v1') || '[]');
    ok('E5 jsdom — 상담 시트: 빈 연락처 거부 → 올바른 연락처로 신청 완료 · 기기 저장(실발송 0)', bad && w.text('#consult155Send') === '상담 신청 완료' && notes.some((k) => String(k).indexOf('consult155|') === 0));
    ok('E6 jsdom — 안내 문구에 면허·배상책임보험 준비 중 명시', /면허 확인과 배상책임보험 준비/.test(w.text('#consult155Desc')), w.text('#consult155Desc').slice(0, 60));
    w.click(w.$('#consult155Call')); await sleep(120);
    ok('E7 상담 시트 전화 버튼 → 전화 상담 시트(#callSheet) 열림(실제 통화 없음)', w.$('#callSheet').classList.contains('is-open'));
    W.dom.window.close();
  }
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('[data-login="demo"]')); await sleep(220);
    W.window.__ttokNav.go('product'); await sleep(260);
    const p1Label = w.text('#gateGuestBook93');
    const gateNote = w.$('#p94GateNote155').hidden === false && w.$('#p94Fine154').hidden === true;
    w.click(w.$('[data-p101-opt="p10"]')); await sleep(120);
    const p10Label = w.text('#gateGuestBook93');
    w.click(w.$('#gateGuestBook93')); await sleep(220);
    const consult = w.$('#consult155Sheet').classList.contains('is-open') && !w.$('#pass97Sheet').classList.contains('is-open');
    w.click(w.$('[data-consult155-close]')); await sleep(80);
    w.click(w.$('#p97BuyBottom')); await sleep(160);
    const consult2 = w.$('#consult155Sheet').classList.contains('is-open') && !w.$('#pass97Sheet').classList.contains('is-open');
    ok('E8 jsdom — 상품: 1회권·10회권 모두 주 버튼 상담 신청 라벨 · 게이트 안내 노출 · 클릭은 10회권 구매 시트 대신 상담 시트', /상담 신청/.test(p1Label) && /상담 신청/.test(p10Label) && gateNote && consult && consult2, [p1Label, p10Label, gateNote, consult, consult2]);
    ok('E9 jsdom — 상품: 10회권 금액·선택 동작은 그대로(900,000원 · data-p101-pick p10)', w.text('#p101Sum') === '900,000원' && w.$('.p101-buy').getAttribute('data-p101-pick') === 'p10');
    W.dom.window.close();
  }
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('[data-login="demo"]')); await sleep(220);
    W.window.__ttokNav.go('teachers'); await sleep(260);
    const cardBtn = w.text('#teacherList [data-tbook97]');
    w.click(w.$('#teacherList [data-teacher-open]')); await sleep(260);
    const sheet = w.text('#teacherSheet');
    ok('E10 jsdom — 찾기 카드 버튼 "상담 신청" · 상세: 면허 심사 중·배상책임보험 회사 일괄 가입(v158) + 상담 안내(#teacherGate155)', /상담 신청/.test(cardBtn) && /심사 진행 중/.test(sheet) && /일괄 가입/.test(sheet) && /지금은 상담 신청만 받아요/.test(sheet), [cardBtn, sheet.slice(0, 80)]);
    w.click(w.$('#sheetBook')); await sleep(200);
    ok('E11 jsdom — 상세 예약 버튼도 상담 시트만(예약 마법사 0)', w.$('#consult155Sheet').classList.contains('is-open') && !w.$('#bookSheet101').classList.contains('is-open'));
    W.dom.window.close();
  }
  {
    const W = await boot({ devtools: true });
    const w = helpers(W.window, W.doc);
    w.click(w.$('[data-login="demo"]')); await sleep(220);
    w.click(w.$('#guestHome [data-book="p1"]')); await sleep(300);
    ok('E12 jsdom(devtools 검증 모드) — 게이트 통과: 기존 예약 마법사 그대로(회귀 0)', W.window.__ttBookGate155.open === true && w.$('#bookSheet101').classList.contains('is-open'));
    W.dom.window.close();
  }

  /* ══ F. 예시 데이터 · 4/8/12회권 · 내부 정산 정리 ═══════════════ */
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('[data-login="demo"]')); await sleep(220);
    w.click(w.$('#homeRegionBtn')); await sleep(160);
    w.setSel(w.$('#regionProvince'), '경기'); await sleep(80);
    w.setSel(w.$('#regionDistrict'), '고양시 일산동구'); await sleep(100);
    w.click(w.$('#regionGo')); await sleep(260);
    const role = W.window.__ttokttokRole ? W.window.__ttokttokRole.role : '';
    W.window.__ttokNav.go('home'); await sleep(200);
    const guestShown = w.$('#guestHome').hidden === false && w.$('#homeSimple81').hidden === true;
    ok('F1 jsdom(프로덕션) — 지역 모달에서 선생님 보기로 가도 가입 전에는 guest 유지 · 게스트 홈만 보임(시드 고객 홈 숨김)', role === 'guest' && guestShown && /상담 신청/.test(w.text('#guestHome')), [role, guestShown]);
    W.window.__ttokNav.go('teachers'); await sleep(200);
    const tt = w.text('#screen-teachers');
    ok('F2 jsdom(프로덕션) — 찾기 목록에 박서준·8회권 등 시드 0 · 임현수 1명', /임현수/.test(tt) && !/박서준|김서연|이준호|8회권/.test(tt), tt.slice(0, 80));
    W.dom.window.close();
  }
  ok('F3 정적 — 4·8·12회권 고객 문구 잔재 없음(FAQ·안내 · 12회권 1,080,000원 문장) · 예시 이름 placeholder 0',
    !/1회권·4회권·8회권·12회권/.test(HTML) && !/12회권\(1,080,000원\)도/.test(HTML) && !/placeholder="예: 박서준"/.test(HTML) && /1회권·10회권 중에서 고를 수 있어요/.test(HTML));
  {
    const W = await boot({ devtools: true });
    const w = helpers(W.window, W.doc);
    w.click(w.$('#gateSignupLink')); await sleep(160);
    w.click(w.$('#gateSheet [data-login="customer"]')); await sleep(300);
    W.window.__ttokttokRules80open(); await sleep(120);
    const rt = w.text('#rulesBody');
    ok('F4 jsdom — 요금·이용 규칙: 내부 정산(수당·수수료·정산) 0 · 4/8/12회권 0 · 1·10회권 가격·포인트 안내', !/수당|수수료|정산/.test(rt) && !/4회권|8회권|12회권/.test(rt) && /90,000원/.test(rt) && /900,000원/.test(rt) && /10회권/.test(rt) && /정찰제/.test(rt), rt.slice(0, 80));
    w.click(w.$('#rulesClose')); await sleep(80);
    if (W.window.__ttokttokV97 && W.window.__ttokttokV97.openPass) { W.window.__ttokttokV97.openPass(); await sleep(160); }
    const pt = w.text('#pass97Body');
    ok('F5 jsdom(devtools) — 10회권 구매 시트에 선생님 수당·70,000원 없음', w.$('#pass97Sheet').classList.contains('is-open') && !/70,000/.test(pt) && !/선생님 수당/.test(pt) && /900,000/.test(pt), pt.slice(0, 80));
    W.dom.window.close();
  }

  /* ══ G. 뮤즈 P0 버그 수정 ══════════════════════════════════════ */
  ok('G1 정적 — 투명 레이어: closeBookFlow101 이 syncBodyState·합계 바 정리 · CSS 탭바 리셋에 pointer-events:auto', /function closeBookFlow101\(\) \{[\s\S]{0,700}syncBodyState\(\)/.test(HTML) && /document\.body\.classList\.remove\('show-book-total'\)/.test(HTML) && /body\.sheet-open nav\.tabbar:not\(\.a104-nav\)\{opacity:1;pointer-events:auto\}/.test(STYLE));
  ok('G2 정적 — 요금 규칙 대화상자: a11yAllDialogs 에 .rules-sheet · DIALOG_ORDER #rulesSheet · TT_RULES open/close 가 a11ySyncBackground', /querySelectorAll\('\.sheet-backdrop, \.backdrop, \.gate, \.rules-sheet'\)/.test(HTML) && /'#rulesSheet'/.test(HTML) && /a11ySyncBackground\(\)/.test(HTML.slice(HTML.indexOf('var TT_RULES'), HTML.indexOf('var TT_RULES') + 9000)));
  ok('G3 정적 — 겹친 앞단 시트 .is-top155(z-index 토큰 calc) · openSheetEl 부여 / closeSheetEl 제거', /\.sheet-backdrop\.is-front\.is-top155\{z-index:calc\(var\(--z-front\) \+ 5\)\}/.test(STYLE) && /\.sheet-backdrop\.is-front\.is-top155 \.sheet\{z-index:calc\(var\(--z-front-sheet\) \+ 5\)\}/.test(STYLE) && /s\.classList\.add\('is-top155'\)/.test(HTML) && /s\.classList\.remove\('is-top155'\)/.test(HTML));
  ok('G4 정적 — 초안 미리 채움 제거: hasDraftProgress155 · resetWizard(keepDraft) · hasBookingProgress 에서 passId 제외', /function hasDraftProgress155\(d\)/.test(HTML) && /function resetWizard\(keepDraft\)/.test(HTML) && /if \(!keepDraft\) clearBookingDraft\(\);/.test(HTML) && !/bk\.dateIso \|\| bk\.passId \|\| bk\.name/.test(HTML));
  ok('G5 정적 — 선생님 요약 동기화·프로필 버튼·검색 칩·#admin 안내·카카오 해제·날짜 표기 코드', /\(bk\.teacherId \|\| \(bookTeacher && bookTeacher\.value\)\) \? teacherName/.test(HTML) && /var ms155 = document\.getElementById\('mpSettings'\)/.test(HTML) && /teacherCat = pop\.getAttribute\('data-pop94'\);\s*teacherQuery = '';/.test(HTML) && /운영 콘솔은 운영자 계정으로만 열 수 있어요/.test(HTML) && /unfreezeKakaoBack155/.test(HTML) && /function dateRel155\(iso\)/.test(HTML) && !/\(d\.idx \+ 1\) \+ '일 후'/.test(HTML) && /\.kk98-btn:disabled\{opacity:\.55/.test(STYLE));
  {
    const W = await boot({ devtools: true });
    const w = helpers(W.window, W.doc);
    w.click(w.$('[data-login="demo"]')); await sleep(220);
    W.window.__ttokNav.go('booking'); await sleep(160);
    w.click(w.$('#bookCta101')); await sleep(260);
    w.setVal(w.$('#bookAddress'), '경기도 파주시 야당동 123'); await sleep(120);
    w.click(w.$('#bookSyms .pick')); await sleep(60);
    w.click(w.$('#bookDates .date-chip:not([disabled])')); await sleep(80);
    const sl = w.$$('#bookSlots .slot').filter((b) => !b.disabled)[0]; if (sl) w.click(sl); await sleep(60);
    w.click(w.$('#bookNextFoot103')); await sleep(260);
    w.click(w.$('#bookTeacherRow101')); await sleep(200);
    const rows = w.$$('#bookTeacherList101 [data-tp101]');
    w.click(rows[1]); await sleep(220);
    w.click(w.$('[data-book-close101]')); await sleep(200);
    ok('G6 jsdom — 선생님 시트를 겹쳐 열고 예약을 닫아도 body.sheet-open 없음 · 합계 바 숨김(상단 메뉴 막힘 0)', !W.doc.body.classList.contains('sheet-open') && w.$('#bookTotalBar').hidden === true && !W.doc.body.classList.contains('show-book-total'));
    w.click(w.$('#bookCta101')); await sleep(240);
    const emptyOnOpen = w.$('#bookAddress').value === '' && w.$('#bookResume').hidden === false && /작성 중이던 예약/.test(w.text('#bookResume'));
    ok('G7 jsdom — 다시 열면 빈 1단계 + 「이어서 작성」 카드(예전 주소·증상·시간 미리 선택 0)', emptyOnOpen && w.$('#wstep-1').classList.contains('is-active'));
    w.click(w.$('[data-book-resume]')); await sleep(220);
    const restored = /야당동 123/.test(w.$('#bookAddress').value) && w.$('#wstep-2').classList.contains('is-active');
    ok('G8 jsdom — 「이어서 작성」 → 저장된 단계·주소 복원', restored, [w.$('#bookAddress').value, w.$('#wstep-2').className]);
    w.click(w.$('#bookNextFoot103')); await sleep(260);
    const sum = w.text('#bookSummary');
    ok('G9 jsdom — 2단계에서 직접 고른 선생님(임현수)이 3단계 요약에 그대로(추천 배정 아님)', w.$('#wstep-3').classList.contains('is-active') && /담당 선생님\s*임현수 선생님/.test(sum), sum.slice(0, 120));
    w.click(w.$('[data-open-rules]')); await sleep(160);
    const rulesOpen = w.$('#rulesSheet').hidden === false;
    w.click(w.$('#rulesClose')); await sleep(160);
    ok('G10 jsdom — 3단계에서 요금 규칙 열기 → 규칙 닫기(rulesClose) → 예약 시트·3단계 그대로(초기화 0)', rulesOpen && w.$('#rulesSheet').hidden === true && w.$('#bookSheet101').classList.contains('is-open') && w.$('#wstep-3').classList.contains('is-active'));
    W.dom.window.close();
  }
  {
    const W = await boot({ devtools: true });
    const w = helpers(W.window, W.doc);
    w.click(w.$('#gateSignupLink')); await sleep(160);
    w.click(w.$('#gateSheet [data-login="customer"]')); await sleep(300);
    W.window.__ttokNav.go('mypage'); await sleep(240);
    w.click(w.$('#mpSettings')); await sleep(160);
    const setOpen = w.$('#settingsSheet').classList.contains('is-open');
    w.click(w.$('#mpSuggestion87')); await sleep(160);
    ok('G11 jsdom — 설정 시트 위에 고객센터 문의 시트가 최상위(is-top155)로 열린다', setOpen && w.$('#csSheet').classList.contains('is-open') && w.$('#csSheet').classList.contains('is-top155'));
    w.click(w.$('#csSheet [data-cs-close]')); await sleep(120);
    w.click(w.$('#mpProfile97')); await sleep(160);
    ok('G12 jsdom — 프로필 버튼(#mpProfile97)이 설정(내 정보) 시트를 연다(무반응 0)', w.$('#settingsSheet').classList.contains('is-open'));
    W.dom.window.close();
  }
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('[data-login="demo"]')); await sleep(220);
    W.window.__ttokNav.go('teachers'); await sleep(220);
    const inp = w.$('#homeSearch');
    inp.value = '없는이름zzz';
    inp.dispatchEvent(new W.window.KeyboardEvent('keydown', { key: 'Enter', bubbles: true }));
    await sleep(260);
    const zero = w.$('#teacherEmpty94') && w.$$('#teacherList .teacher').length === 0;
    const chip = w.$('#teacherEmpty94 [data-pop94]') || w.$('[data-pop94="stroke"]');
    if (chip) w.click(chip); await sleep(220);
    ok('G13 jsdom — 찾기 빈 결과 제안 칩을 누르면 검색어를 지우고 결과가 돌아온다', zero && inp.value === '' && w.$$('#teacherList .teacher').length >= 1, [zero, inp.value, w.$$('#teacherList .teacher').length]);
    W.window.location.hash = '#admin';
    W.window.dispatchEvent(new W.window.HashChangeEvent('hashchange'));
    await sleep(140);
    ok('G14 jsdom — 둘러보기에서 #admin: 운영 콘솔 안 열림 + "운영 콘솔은 운영자 계정으로만" 안내 · 엉뚱한 가입 시트 안 띄움', !w.$('#screen-admin').classList.contains('is-active') && /운영 콘솔은 운영자 계정으로만 열 수 있어요/.test(w.text('#toast')) && !w.$('#gateSheet').classList.contains('is-open'), w.text('#toast'));
    const kb = w.$('#suKakao'); kb.disabled = true;
    W.window.dispatchEvent(new W.window.Event('focus'));
    await sleep(40);
    ok('G15 jsdom — 카카오 뒤로가기 복귀(focus) 시 시작 버튼 잠금 해제', kb.disabled === false);
    W.dom.window.close();
  }

  /* ══ H. 실측 · 캡처 · 요소 ══════════════════════════════════════ */
  ok('H1 v155_measure.json ok true · 오류 0 · verdict 전부 true', !!MEASURE && MEASURE.ok === true && Array.isArray(MEASURE.errors) && MEASURE.errors.length === 0 &&
    ['biz_masked', 'region_ready_only_goyang_paju', 'teacher_gate', 'product_gate', 'consult', 'overlay', 'home_clean', 'budget'].every((k) => MEASURE.verdict[k] === true) && MEASURE.verdict.errors === 0,
    MEASURE && MEASURE.verdict);
  ok('H2 캡처 5컷 이상 — 필수 파일 이름 전부 존재',
    ['v155_390_01_gate_biz_masked.png', 'v155_390_02_region_modal.png', 'v155_390_03_teacher_pending_consult.png', 'v155_390_04_product_p10.png', 'v155_390_05_book_closed_clickable.png']
      .every((f) => fs.existsSync(path.join(SHOT_DIR, f))) && fs.readdirSync(SHOT_DIR).filter((f) => /\.png$/.test(f)).length >= 5);
  ok('H3 실측 예산 — CSS 538,987 · bytes 2,751,429 · headroom 74,811 · 031 27회 · 111동 0 · daumcdn 0 · kakaocdn 1',
    !!MEASURE && MEASURE.checks.budget && MEASURE.checks.budget.css === 538987 && MEASURE.checks.budget.bytes === 2751429 &&
    MEASURE.checks.budget.headroom === 74811 && MEASURE.checks.budget.phone_031 === 27 && MEASURE.checks.budget.masked_111 === 0 &&
    MEASURE.checks.budget.old_daumcdn === 0 && MEASURE.checks.budget.new_kakao === 1 && MEASURE.checks.budget.cssHeadroom === 19013,
    MEASURE && MEASURE.checks.budget);
  ok('H4 실측 지역 — 고양시 일산동구·파주시 ready · 5곳 recruiting', !!MEASURE && MEASURE.checks.region &&
    MEASURE.checks.region['고양시 일산동구'].ready && MEASURE.checks.region['파주시'].ready &&
    ['성남시 분당구', '용인시 수지구', '수원시 영통구', '부천시', '남양주시'].every((d) => MEASURE.checks.region[d].recruiting && !MEASURE.checks.region[d].ready));

  console.log('\n=== v155 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) {
    console.log('FAILURES:');
    fails.forEach((f) => console.log(' - ' + f));
    process.exit(1);
  }
})();
