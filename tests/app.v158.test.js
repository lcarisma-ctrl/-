#!/usr/bin/env node
/*
 * 똑똑쌤 v158 — 배상책임보험 안내(회사 일괄 가입 · 활동 시작 전 적용) · 대표님 결정 id 279 잔여 · 뮤즈 v156 시연 피드백(id 265·268)
 *   · [배상책임보험] 지원 1~4단계 + 선생님 안내 영역 + 선생님 FAQ 상세(신규 #tpFaq158Sheet) + 고객 FAQ 기준 통일
 *   · [id 279] 1회권 90일 잔재 0 · 공지 게스트 공개 확인 · 상담 '접수' 금지/전화·카카오 상담/기기 저장 문구 · 카드 배지 상담 신청 가능
 *   · [id 265·268] 10회권 금액·상품 정보 진입 경로 무관 동기화(applyP101Pick158) · 시연 선생님 시드 고양/파주·10회권·정산 -280,000원 산식
 *   · [id 265] '가입 없이 결제까지' 정적 기본값·열림 문구 보존 · 상담 시트 시·도/시·군·구 즉시 매칭 안내 · PC 1280 × 가림 0
 * 실행: cd tests && node --max-old-space-size=2600 app.v158.test.js
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = path.join(__dirname, '..');
const HTML = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');
const TPL = fs.readFileSync(path.join(ROOT, 'src', 'app.template.html'), 'utf8');
const DEMO = fs.readFileSync(path.join(ROOT, 'demo.html'), 'utf8');
const STYLE = (HTML.match(/<style>([\s\S]*?)<\/style>/) || ['', ''])[1];
const QAGATE = fs.readFileSync(path.join(__dirname, 'qa_gate.py'), 'utf8');
const SHOT_DIR = path.join(ROOT, 'downloads', 'v158-shot');
const MEASURE_PATH = path.join(SHOT_DIR, 'v158_measure.json');
const DESIGN_PATH = path.join(ROOT, 'DESIGN-v158.md');
const MEASURE = fs.existsSync(MEASURE_PATH) ? JSON.parse(fs.readFileSync(MEASURE_PATH, 'utf8')) : null;
const DESIGN = fs.existsSync(DESIGN_PATH) ? fs.readFileSync(DESIGN_PATH, 'utf8') : '';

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
  const html = o.html || HTML;
  const dom = new JSDOM(html, {
    runScripts: 'dangerously',
    url: o.url || 'https://ttokttok.test/?intro=0&skipTutorial=1',
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(window) {
      if (!o.html) {
        window.fetch = function () { return Promise.resolve({ ok: true, status: 200, text: () => Promise.resolve('{"ok":true}'), json: () => Promise.resolve({ ok: true }) }); };
      }
      window.matchMedia = window.matchMedia || ((q) => ({ matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} }));
      window.scrollTo = function () {};
      if (window.HTMLElement) { window.HTMLElement.prototype.scrollIntoView = function () {}; }
      if (o.devtools) window.__TT_DEVTOOLS__ = true;
      if (o.seed) Object.keys(o.seed).forEach((k) => { try { window.localStorage.setItem(k, o.seed[k]); } catch (e) {} });
    }
  });
  return { dom, window: dom.window, doc: dom.window.document, st };
}
async function boot(o) {
  const ctx = makeDom(o);
  const until = Date.now() + 40000;
  while (!ctx.window.__ttokttokBooted && Date.now() < until) await sleep(30);
  await sleep(o && o.settle ? o.settle : 320);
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
  const esc = () => { doc.dispatchEvent(new w.KeyboardEvent('keydown', { key: 'Escape', bubbles: true, cancelable: true })); };
  return { $, $$, click, fire, setVal, setSel, text, esc };
}
const CUSTOMER_SEED = {
  ttokttok_signup_v1: JSON.stringify({ phone: '01092188577', role: 'customer', at: '2026-12-22T00:00:00.000Z' }),
  ttokttok_role_v1: 'customer',
  ttokttok_tutorial_v1: '1'
};

(async function main() {
  const bytes = Buffer.byteLength(HTML, 'utf8');

  /* ══ A. 버전 · 예산 · 불변 ══════════════════════════════════════ */
  ok('A1 meta v158 (HTML·TPL) · 푸터 v158 · 옛 v157 표기 0',
    /<meta name="app-version" content="v158">/.test(HTML) && /<meta name="app-version" content="v158">/.test(TPL) &&
    /id="mpVer121">재활 선생님이 집으로 · 똑똑쌤 v158</.test(HTML) && /id="setVer98">똑똑쌤 v158 ·/.test(HTML) &&
    !/똑똑쌤 v157/.test(HTML) && !/content="v157"/.test(TPL));
  ok('A2 CSS 542,865자 · 여유 15,135(≥12,000) · 중괄호 5,736 · @media 186 · 글자 1,549 · 모서리 868/668', (function () {
    const br = (STYLE.match(/border(-[a-z]+)*-radius:/g) || []).length;
    const brVar = (STYLE.match(/border-radius:var\(/g) || []).length + (STYLE.match(/border-radius:calc\(var\(/g) || []).length;
    return STYLE.length === 542865 && 558000 - STYLE.length === 15135 && STYLE.length <= 558000 && (STYLE.match(/\{/g) || []).length === 5736 && (STYLE.match(/\}/g) || []).length === 5736 &&
      (STYLE.match(/@media/g) || []).length === 186 && (STYLE.match(/font-size:/g) || []).length === 1549 && br === 868 && brVar === 668;
  })(), STYLE.length);
  ok('A3 index.html 2,782,658 bytes — 2,760KiB(2,826,240) 이하 · 여유 43,582(≥30,000)', bytes === 2782658 && bytes <= 2760 * 1024 && 2760 * 1024 - bytes === 43582 && 2760 * 1024 - bytes >= 30000, bytes);
  ok('A4 호칭·전화·금지 유지 — 작업치료사 유지/재활치료사 0 · 010 2회 · 031 27회·26줄 · 111동/4603/daumcdn 0 · live_gck 1',
    (HTML.match(/작업치료사/g) || []).length >= 26 && !/재활치료사/.test(HTML) && !/재활치료사/.test(TPL) &&
    (HTML.match(/010-9218-8577/g) || []).length === 2 && (HTML.match(/031-919-8577/g) || []).length === 27 &&
    HTML.split('\n').filter((l) => l.includes('031-919-8577')).length === 26 && !/111동|4603/.test(HTML) && !/t1\.daumcdn\.net/.test(HTML) &&
    !/live_sk_|live_gsk_|service_role|sb_secret_|SOLAPI/.test(HTML) && (HTML.match(/live_gck_/g) || []).length === 1);
  ok('A5 JS/HTML 주석 마커 747개(≤750) · CSS 주석 99 · https:// 34곳 이상 · 인라인 style 229(증가 0)',
    (HTML.match(/\/\*/g) || []).length === 747 && (STYLE.match(/\/\*/g) || []).length === 99 &&
    (HTML.match(/https:\/\//g) || []).length >= 30 && (HTML.match(/\sstyle="/g) || []).length === 229);
  ok('A6 qa_gate JSDOM_SUITES 에 app.v158.test.js 등록 · 106개 이상', /"app\.v158\.test\.js"/.test(QAGATE) && (QAGATE.match(/app\.v\d+\.test\.js/g) || []).length >= 106);
  ok('A7 DESIGN-v158.md — 배상책임보험·일괄 가입·10회권·12회권·정산 -280,000원·상담 시트·downloads/v158-shot 기록',
    !!DESIGN && /v158/.test(DESIGN) && /배상책임보험/.test(DESIGN) && /일괄 가입/.test(DESIGN) && /활동 시작 전 적용/.test(DESIGN) &&
    /10회권/.test(DESIGN) && /12회권/.test(DESIGN) && /-280,000원/.test(DESIGN) && /상담 시트/.test(DESIGN) && /downloads\/v158-shot/.test(DESIGN));
  ok('A8 demo.html 재생성 — demo156Guard·배지 유지 · 공개 index.html __TT_DEMO156__ 0 · build_demo.py 산출',
    DEMO.indexOf('demo156Guard') !== -1 && DEMO.indexOf('시연용 미리보기 · 실결제/실발송 차단') !== -1 && /__TT_DEMO156__/.test(DEMO) && !/__TT_DEMO156__/.test(HTML) &&
    /window\.__TT_DEVTOOLS__ === true \? 'demo' : 'real'/.test(HTML));
  ok('A9 v158_measure.json ok true · 오류 0 · verdict(card·consult·product·overlap·demo·partner·tpfaq) 전부 true · 캡처 7컷',
    !!MEASURE && MEASURE.ok === true && Array.isArray(MEASURE.errors) && MEASURE.errors.length === 0 &&
    ['card', 'consult', 'product', 'overlap', 'demo', 'partner', 'tpfaq'].every((k) => MEASURE.verdict[k] === true) && MEASURE.verdict.errors === 0 &&
    ['v158_390_01_teacher_card.png', 'v158_390_02_consult_sheet.png', 'v158_390_03_product_p10.png', 'v158_1280_04_consult_pc.png',
      'v158_demo_05_teacher_home.png', 'v158_390_06_partner_insure.png', 'v158_390_07_teacher_faq.png'].every((n) => MEASURE.shots.indexOf(n) !== -1 && fs.existsSync(path.join(SHOT_DIR, n))));

  /* ══ B. 배상책임보험 안내 — 회사(똑똑쌤) 일괄 가입 · 활동 시작 전 적용 ══ */
  ok('B1 정적 — 지원 1~4단계 각각 기준 문장(4) + 상단 카드 + 지원 완료 요약 + [결정 필요]/가입 준비 중 0',
    (HTML.match(/회사\(똑똑쌤\)가 일괄 가입하며, 활동 시작 전 적용됩니다/g) || []).length >= 9 &&
    (HTML.match(/class="fine wstep-insure158"/g) || []).length === 4 && /id="partnerInsure158"/.test(HTML) && /id="partnerFaq158Btn"/.test(HTML) &&
    /\['배상책임보험', '회사\(똑똑쌤\) 일괄 가입 · 활동 시작 전 적용'\]/.test(HTML) && !/가입 준비 중/.test(HTML) && !/\[결정 필요\]/.test(HTML));
  ok('B2 정적 — 선생님 내 정보·상세 안전 블록·홈 슬라이드·고객 FAQ(faq-insurance·FAQ87)·선생님 FAQ 시트(#tpFaq158Sheet)·Esc 등록',
    /id="tpInsure158"/.test(HTML) && /id="tpFaq158Btn"/.test(HTML) && /id: 'faq-insurance'/.test(HTML) &&
    /회사\(똑똑쌤\)가 배상책임보험을 일괄 가입하며, 활동 시작 전 적용됩니다/.test(HTML) &&
    (HTML.match(/회사\(똑똑쌤\) 일괄 가입 · 활동 시작 전 적용/g) || []).length >= 4 && /id="tpFaq158Sheet"/.test(HTML) && /id="tpFaq158Insure"/.test(HTML) &&
    /'#tpFaq158Sheet', '#consult155Sheet'/.test(HTML) && /data-tpfaq158-close/.test(HTML));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('#gateTeacherLink')); await sleep(360);
    const ins = w.text('#partnerInsure158');
    ok('B3 jsdom — 지원 화면: 배상책임보험 카드 · 단계별 4문장 · 상세 문구 · 선생님 FAQ 열림/Esc 닫힘',
      w.$('#screen-partner').classList.contains('is-active') && !!w.$('#partnerInsure158') && (W.doc.querySelectorAll('.wstep-insure158').length === 4) &&
      /회사\(똑똑쌤\) 일괄 가입 · 활동 시작 전 적용/.test(ins) && /회사\(똑똑쌤\)가 일괄 가입하며, 활동 시작 전 적용됩니다\./.test(w.text('.wstep-insure158')) &&
      !/가입 준비 중/.test(w.text('#screen-partner')));
    w.click(w.$('#partnerFaq158Btn')); await sleep(220);
    const faqT = w.text('#tpFaq158Sheet');
    const opened = w.$('#tpFaq158Sheet').classList.contains('is-open') && /회사\(똑똑쌤\)가 일괄 가입하며, 활동 시작 전 적용됩니다\./.test(faqT) && /90,000원 = 선생님 지급 70,000원 \+ 플랫폼 수수료 15,000원 \+ 운영·결제 5,000원/.test(faqT);
    w.esc(); await sleep(160);
    ok('B4 jsdom — 선생님 FAQ 상세: 배상책임보험·수수료 산식 답변 · Esc 닫힘', opened && !w.$('#tpFaq158Sheet').classList.contains('is-open'));
    W.dom.window.close();
  }
  {
    const W = await boot({ seed: CUSTOMER_SEED });
    const w = helpers(W.window, W.doc);
    w.$('#entryGate').classList.remove('is-open'); await sleep(160);
    w.click(w.$('.tabbar .tabbtn[data-tab="teachers"]')); await sleep(380);
    const card = w.text('#teacherList .t94-now');
    w.click(w.$('#teacherList [data-teacher-open]')); await sleep(420);
    const sheet = w.text('#teacherSheet');
    ok('B5 jsdom(프로덕션) — 선생님 카드 "상담 신청 가능"(예약 접수 0) · 상세 안전 블록 회사 일괄 가입 · 시간 라벨 "상담 신청 시간"',
      /^\d{2}\.\d{2} \([월화수목금토일]\) 상담 신청 가능$/.test(card) && !/예약 접수/.test(card) &&
      /배상책임보험\s*회사\(똑똑쌤\) 일괄 가입 · 활동 시작 전 적용/.test(sheet) && /배상책임보험은 회사\(똑똑쌤\)가 일괄 가입하며, 활동 시작 전 적용됩니다/.test(sheet) &&
      /상담 신청 시간/.test(sheet) && !/예약 접수 시간/.test(sheet) && !/가입 준비 중/.test(sheet), [card, sheet.match(/배상책임보험.{0,60}/)]);
    W.dom.window.close();
  }

  /* ══ C. 대표님 결정 id 279 잔여 ══════════════════════════════════ */
  ok('C1 정적 — 1회권 90일 통일(1회 60분 30일 0 · 90일 4곳 이상) · 15분 평가 30일 1곳만 유지',
    (HTML.match(/확정일로부터 30일/g) || []).length === 1 && /예약 확정일로부터 30일 이내 1회 15분 평가/.test(HTML) &&
    !/30일 이내 1회 60분/.test(HTML) && (HTML.match(/결제일로부터 90일 이내 1회 60분 방문 완료/g) || []).length >= 4 &&
    /id: 'faq-insurance'/.test(HTML) && /방문 중 사고는 보험으로 보장되나요\?/.test(HTML));
  {
    const W = await boot({ seed: CUSTOMER_SEED });
    const w = helpers(W.window, W.doc);
    w.$('#entryGate').classList.remove('is-open'); await sleep(160);
    w.click(w.$('[data-consult155]')); await sleep(220);
    const sheetT = w.text('#consult155Sheet');
    const descT = w.text('#consult155Desc');
    const base = w.$('#consult155Sheet').classList.contains('is-open') && /이 기기에만 저장/.test(descT) && /전화 또는 카카오톡 채널/.test(descT) &&
      /상담은 전화로 바로/.test(w.text('#consult155Why')) && /카카오톡 상담도 바로/.test(w.text('#consult155Why')) &&
      /이 기기에만 저장되고, 이 화면은 실제 전송·문자 발송을 하지 않아요/.test(w.text('#consult155Note')) &&
      !/접수/.test(sheetT) && !/연락드려요/.test(sheetT) && w.text('#consult155Send') === '상담 신청 남기기' &&
      (w.$('#consult155Kakao') || {}).getAttribute('href') === 'https://pf.kakao.com/_RiTxmX/chat';
    ok('C2 jsdom — 상담 시트: "접수"·"연락드려요" 0 · 이 기기에만 저장 · 전화·카카오 버튼 · 지역 필드 시·도/시·군·구',
      base && !!w.$('#consult155Province') && !!w.$('#consult155District') && w.$$('#consult155Province option').length >= 17);
    w.setSel(w.$('#consult155Province'), '경기'); await sleep(40);
    const distOpts = w.$$('#consult155District option').map((o) => o.value);
    w.setSel(w.$('#consult155District'), '파주시'); await sleep(40);
    const noteAvail = w.text('#consult155RegionNote');
    const availOk = w.$('#consult155RegionNote').classList.contains('is-ok') && /파주시/.test(noteAvail) && /지금 바로 매칭 가능한 지역/.test(noteAvail);
    w.setSel(w.$('#consult155District'), '성남시 분당구'); await sleep(40);
    const noteNo = w.text('#consult155RegionNote');
    const noOk = !w.$('#consult155RegionNote').classList.contains('is-ok') && /성남시 분당구/.test(noteNo) && /모집 중/.test(noteNo) && /전화나 카카오톡 상담/.test(noteNo);
    ok('C3 jsdom — 상담 지역 선택 즉시 매칭 안내(경기 파주시 바로 매칭 가능 / 성남시 분당구 모집 중)',
      distOpts.indexOf('파주시') !== -1 && availOk && noOk, [noteAvail, noteNo]);
    w.setSel(w.$('#consult155District'), '파주시'); await sleep(30);
    w.setVal(w.$('#consult155Phone'), '01012345678'); await sleep(30);
    w.click(w.$('#consult155Send')); await sleep(120);
    const notes = JSON.parse(W.window.localStorage.getItem('ttokttok_region_notice_v1') || '[]');
    const toastT = w.text('.toast');
    ok('C4 jsdom — 상담 남기기: 토스트 "이 기기에만 저장 + 전화 상담 또는 카카오톡 채널" · 접수 0 · 희망 지역 함께 저장',
      w.text('#consult155Send') === '상담 신청 완료' && /이 기기에만 저장/.test(toastT) && /카카오톡 채널/.test(toastT) && !/접수/.test(toastT) &&
      notes.some((k) => String(k).indexOf('consult155|01012345678|경기 파주시') === 0), [toastT, notes]);
    w.esc(); await sleep(140);
    ok('C5 jsdom — 상담 시트 Esc 닫힘', !w.$('#consult155Sheet').classList.contains('is-open'));
    W.dom.window.close();
  }
  ok('C6 정적 — 게이트 닫힘 안내도 기기 저장·전화/카카오 기준(연락드려요 약속 0) · 선생님 카드/시트 라벨 상담 신청',
    /상담 신청·오픈 알림은 이 기기에만 저장돼요\. 바로 상담은 전화 상담 또는 카카오톡 채널로 도와드려요\./.test(HTML) &&
    /상담 신청·오픈 알림을 남기면 준비되는 대로 먼저 연락드려요/.test(HTML) === false &&
    /TtModel\.isVerified\(t, 'license'\) \? ' 예약 가능' : ' 상담 신청 가능'/.test(HTML) &&
    /TtModel\.isVerified\(t, 'license'\) \? '예약 가능 시간' : '상담 신청 시간'/.test(HTML));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('#entryGate [data-login="demo"]')); await sleep(280);
    w.click(w.$('#g94QuickChat')); await sleep(260);
    w.click(w.$('#csNotice101')); await sleep(160);
    ok('C7 jsdom — 게스트 공지 공개: 고객센터 공지 행 → "공지사항 · 안내" 시트(상시 안내 카드 · 시연 예약 알림 0 · 게이트 없음)',
      w.$('#screen-cs101').classList.contains('is-active') && w.$('#notifSheet').classList.contains('is-open') && /공지사항 · 안내/.test(w.text('#notifTitle')) &&
      !!w.$('#notifPin129') && /표시할 공지가 아직 없어요/.test(w.text('#notifList')) && !w.$('#gateSheet').classList.contains('is-open'));
    w.esc(); await sleep(120);
    W.dom.window.close();
  }

  /* ══ D. 뮤즈 v156 시연 피드백 id 265·268 ═══════════════════════════ */
  ok('D1 정적 — 게스트 홈 "가입 없이 결제까지" 정적 기본값 닫힘 문구 · 열림 문구 data-gate-open-text 보존 · guestBookBar 동적 전환',
    /<span class="g68-pill" id="g68Pill157" data-gate-open-text="가입 없이 결제까지">지금은 상담 신청만 받아요<\/span>/.test(HTML) &&
    /id="g68EvalDesc157" data-gate-open-text="지역·불편한 곳·방문 시간만 고르면 1분이면 끝나요\. 이름과 연락처만 넣고 비회원으로 결제할 수 있어요\.">지역·불편한 곳만 남기면 상담 신청이 끝나요/.test(HTML) &&
    /gbt158\.innerHTML = '<b>비회원 상담 신청<\/b>지금은 예약·결제를 열기 전이라 상담 신청·오픈 알림만 받아요\. 남긴 연락처는 이 기기에만 저장돼요\.'/.test(HTML) &&
    !/<span class="g68-pill" id="g68Pill157">가입 없이 결제까지<\/span>/.test(HTML));
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('#entryGate [data-login="demo"]')); await sleep(300);
    const pill = w.text('#g68Pill157');
    const gd = w.text('#g68EvalDesc157');
    const gb = w.text('#guestBookBar .gb86-text');
    const notice = w.text('#homeGateNoticeText155');
    ok('D2 jsdom(프로덕션 닫힘) — 게스트 홈 "지금은 상담 신청만 받아요" · 결제할 수 있어요 0 · 예약 시트 상단·게이트 안내도 기기 저장/전화·카카오',
      pill === '지금은 상담 신청만 받아요' && /상담 신청/.test(gd) && !/결제할 수 있어요/.test(gd) && /이 기기에만 저장/.test(gd) === false &&
      /상담 신청·오픈 알림만 받아요/.test(gb) && /이 기기에만 저장/.test(gb) && /이 기기에만 저장/.test(notice) && /카카오톡 채널/.test(notice), [pill, gb, notice]);
    W.dom.window.close();
  }
  {
    /* 10회권 금액·상품 정보 — 홈 진입과 랜딩 진입 두 경로 모두 */
    const W = await boot({ seed: CUSTOMER_SEED });
    const w = helpers(W.window, W.doc);
    w.$('#entryGate').classList.remove('is-open'); await sleep(160);
    w.click(w.$('#screen-home [data-go="product"]')); await sleep(240);
    w.click(w.$('#screen-product [data-p101-opt="p10"]')); await sleep(120);
    const homePath = {
      active: w.$('.screen.is-active').id, sum: w.text('#p101Sum'), price: w.text('#screen-product .p94-price b'),
      info: w.text('#p101InfoPrice'), term: w.text('#p101InfoTerm'), facts: w.text('.p101-facts'),
      pick: w.$('.p101-buy').getAttribute('data-p101-pick'), gb: w.text('#gateGuestBook93'),
      checked: w.$('[data-p101-opt="p10"]').getAttribute('aria-checked')
    };
    w.click(w.$('#gateProduct93')); await sleep(160);
    const detail = w.text('#productSum93');
    w.esc(); await sleep(120);
    w.click(w.$('#screen-product [data-p101-opt="p1"]')); await sleep(100);
    const back = { sum: w.text('#p101Sum'), price: w.text('#screen-product .p94-price b'), info: w.text('#p101InfoPrice') };
    W.dom.window.close();
    ok('D3 jsdom(홈 진입) — 10회권 선택: 하단 900,000원 · 상단 900,000원 · 상품 정보 900,000원/10회 · pick p10 · 상세 시트 900,000원 · 1회권 복귀 90,000원',
      homePath.active === 'screen-product' && homePath.sum === '900,000원' && homePath.price === '900,000원' && /900,000원/.test(homePath.info) &&
      /10회/.test(homePath.term) && /10회 방문/.test(homePath.facts) && homePath.pick === 'p10' && homePath.checked === 'true' &&
      /상담 신청/.test(homePath.gb) && /900,000/.test(detail) && back.sum === '90,000원' && back.price === '90,000원' && back.info === '90,000원 (VAT 포함)',
      [homePath, detail.slice(0, 80), back]);
  }
  {
    const W = await boot();
    const w = helpers(W.window, W.doc);
    w.click(w.$('#gateProductLink94')); await sleep(260);
    w.click(w.$('#screen-product [data-p101-opt="p10"]')); await sleep(120);
    ok('D4 jsdom(랜딩 진입) — 10회권 선택: 홈 진입과 동일(900,000원 · 10회 · pick p10)',
      w.$('.screen.is-active').id === 'screen-product' && w.text('#p101Sum') === '900,000원' && w.text('#screen-product .p94-price b') === '900,000원' &&
      /900,000원/.test(w.text('#p101InfoPrice')) && /10회/.test(w.text('#p101InfoTerm')) && w.$('.p101-buy').getAttribute('data-p101-pick') === 'p10');
    W.dom.window.close();
  }
  {
    /* '가입 없이 결제까지' — 데모(devtools 게이트 열림)에서는 열림 문구 복원 */
    const W = makeDom({ html: DEMO, url: 'https://ttokttok.test/demo.html?intro=0&skipTutorial=1' });
    const until = Date.now() + 30000;
    while (!(W.window.__ttokttokBooted === true) && Date.now() < until) await sleep(50);
    await sleep(250);
    W.window.__ttokttokSetRole('guest', 'home'); await sleep(260);
    const w = helpers(W.window, W.doc);
    ok('D5 jsdom(demo·게이트 열림) — 게스트 홈 문구 "가입 없이 결제까지" 복원 · 설명 "비회원으로 결제할 수 있어요"',
      w.text('#g68Pill157') === '가입 없이 결제까지' && /비회원으로 결제할 수 있어요/.test(w.text('#g68EvalDesc157')));
    W.dom.window.close();
  }

  /* ══ E. 시연 선생님 데이터 잔재 정리 · 정산 산식 ═══════════════════ */
  ok('E1 정적 — seedPartner 고양/파주·10회권/1회권 · 12회권·강남·서초·송파·8회권·4회권 0',
    (function () {
      const block = (HTML.split('function seedPartner()')[1] || '').split('function loadPartner()')[0];
      return /province: '경기'/.test(block) && /districts: \['고양시 일산동구', '파주시'\]/.test(block) && /currentDong: '파주시 야당동'/.test(block) &&
        /region: '경기 고양시 일산동구'/.test(block) && /region: '경기 파주시 야당동'/.test(block) && /pass: '10회권 · 5회차'/.test(block) &&
        /pass: '10회권'/.test(block) && /pass: '1회권'/.test(block) && /payout: 70000/.test(block) &&
        !/12회권|강남|대치동|서초|송파|8회권|4회권/.test(block);
    })());
  ok('E2 정적 — 정산 카드 셀 총 차감 -280,000원 + 회당 고정 15,000원 + 운영·결제 5,000원 산식',
    /<b>-' \+ s\.fee\.toLocaleString\('ko-KR'\) \+ '원<\/b><span>수수료·운영 · 회당 고정 15,000원 플랫폼 수수료 \(\+ 운영·결제 5,000원\)<\/span>/.test(HTML) &&
    /수수료·운영 ' \+ s\.fee\.toLocaleString\('ko-KR'\) \+ '원 차감\(회당 20,000원 = 플랫폼 수수료 15,000원 \+ 운영·결제 5,000원\)/.test(HTML));
  {
    const W = makeDom({ html: DEMO, url: 'https://ttokttok.test/demo.html?intro=0&skipTutorial=1' });
    const until = Date.now() + 30000;
    while (!(W.window.__demo156RoleNow === 'customer' && W.window.__ttokttokBooted === true) && Date.now() < until) await sleep(50);
    await sleep(200);
    W.window.__demo156.applyRole('therapist'); await sleep(420);
    const w = helpers(W.window, W.doc);
    const today = w.text('#tpToday');
    const settle = w.text('#tpSettle');
    const body = w.text('#screen-tp-home');
    const p = W.window.__ttGetPartner82();
    const st = p && p.settlement;
    ok('E3 jsdom(demo 선생님 홈) — 오늘 방문 "김순자 님 · 경기 고양시 일산동구 · 10회권 · 5회차" · 12회권/강남/대치동/서초 0',
      w.$('#screen-tp-home').classList.contains('is-active') && /김순자 님/.test(today) && /경기 고양시 일산동구/.test(today) && /10회권 · 5회차/.test(today) &&
      /12회권|강남|대치동|서초|송파/.test(today) === false && /12회권|강남구|대치동|서초구|송파구/.test(body) === false, [today.slice(0, 160)]);
    ok('E4 jsdom(demo 선생님 정산) — -280,000원 · 고정 15,000원 · 운영·결제 5,000원 · 회당 20,000원 · 14회×90,000/20,000/70,000 정합',
      /-280,000원/.test(settle) && /고정 15,000원/.test(settle) && /플랫폼 수수료 \(\+ 운영·결제 5,000원\)/.test(settle) &&
      /수수료·운영 280,000원 차감\(회당 20,000원 = 플랫폼 수수료 15,000원 \+ 운영·결제 5,000원\)/.test(settle) &&
      !!st && st.visits === 14 && st.gross === 1260000 && st.fee === 280000 && st.net === 980000 &&
      st.gross === st.visits * 90000 && st.fee === st.visits * 20000 && st.net === st.visits * 70000,
      [settle.slice(0, 200), st]);
    (Array.isArray(p.requests) ? p.requests : []).concat(Array.isArray(p.schedule) ? p.schedule : []).forEach((x) => {
      ok('E5 요청/일정 항목 잔재 0 — ' + (x.id || ''), !/12회권|4회권|8회권|강남|서초|송파|마포/.test(JSON.stringify(x)) && /경기 (고양시 일산동구|파주시 야당동)/.test(String(x.region || '')));
    });
    W.window.__ttoktokNav ? W.window.__ttokttokNav.go('tp-mypage') : null; await sleep(300);
    if (w.$('.screen.is-active').id !== 'screen-tp-mypage') {
      const tb = w.$('.tabbtn[data-tab="tp-mypage"]') || w.$('[data-tab="tp-mypage"]');
      if (tb) w.click(tb); await sleep(360);
    }
    const myT = w.text('#tpInsure158');
    const mypageOk = !!w.$('#tpInsure158') && /회사\(똑똑쌤\) 일괄 가입 · 활동 시작 전 적용/.test(myT) && /회사\(똑똑쌤\)가 일괄 가입하며, 활동 시작 전 적용됩니다\./.test(myT);
    w.click(w.$('#tpFaq158Btn')); await sleep(240);
    const faqOpen = w.$('#tpFaq158Sheet').classList.contains('is-open') && /회사\(똑똑쌤\)가 일괄 가입하며, 활동 시작 전 적용됩니다\./.test(w.text('#tpFaq158Sheet'));
    w.esc(); await sleep(140);
    ok('E6 jsdom(demo 선생님 내 정보) — 배상책임보험 안내 카드 · 선생님 FAQ 열기/Esc 닫힘',
      mypageOk && faqOpen && !w.$('#tpFaq158Sheet').classList.contains('is-open'), myT.slice(0, 80));
    W.dom.window.close();
  }

  /* ══ F. PC(1280) 상담 시트 × 가림 0 실측 ════════════════════════ */
  ok('F1 실측 — 1280·390·360 상담 시트 제목·설명·안내 카드와 × 겹침 0(MEASURE.checks.overlap.ok) · CSS padding-top 64/desc 18 · 카카오 버튼 대비 토큰',
    !!MEASURE && MEASURE.checks.overlap.ok === true && MEASURE.checks.overlap.pc['1280'].overlap === false && MEASURE.checks.overlap.pc['390'].overlap === false && MEASURE.checks.overlap.pc['360'].overlap === false &&
    /@media\(min-width:1024px\)\{#consult155Sheet \.sheet-scroll\{padding-top:64px\}\}/.test(STYLE) && /#consult155Desc\{margin-top:18px\}/.test(STYLE) &&
    /#consult155Kakao\{background:var\(--kakao\)!important;border-color:var\(--kakao\)!important;color:var\(--on-kakao\)!important;text-decoration:none\}/.test(STYLE));

  console.log('\n=== v158 jsdom: ' + pass + ' 통과 / ' + fails.length + ' 실패 ===');
  if (fails.length) { console.log('FAILURES:'); fails.forEach((f) => console.log(' - ' + f)); process.exit(1); }
})().catch((e) => { console.error(e); process.exit(1); });
