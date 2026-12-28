#!/usr/bin/env node
/*
 * 똑똑쌤 v217 — CI QA 게이트용 검증 (5인 감사 P0 긴급 패치: XSS·보험 문구·예약 라우팅·딥링크·분야 매핑·draft·접근성)
 *
 * v215 수용 기준(정적 + jsdom):
 *   A. 버전 v217 · 산출물 3종 메타/템플릿 일치 · 크기 예산(실측+10%)
 *   B. 정책 상수 단일화(POLICY) · 고객 화면 내부 수수료/수당 비노출 · 옛 기준 회귀 0
 *   C. 보안 — 저장형 XSS 이스케이프(consult·my·booking·home·sheets) + CSP meta 3파일
 *   D. Visit 단일 엔티티(SSOT) — TT_VISITS214 · 고객 예약/선생님 일정/알림이 같은 방문 파생
 *   E. 경과 방문 late 복구 전이 — '늦게 출발' 사유 선택 → departed → arrived → done → 일지
 *   F. 숫자 SSOT — 처리할 일 = 대기 큐 합계 · 알림 회차 = 완료 3회 · 통증 추세는 평가 전 비움
 *   G. 예약 상세 라우팅(기록 탭 아님) · 알림 최신순 · 고객 카테고리(예약·기록·혜택·안내)
 *   H. 심사 중 화면 — 죽은 달력 0 · CTA 상담 전환 · 상세 컴팩트 헤더 · 찾기 단순 목록/중첩 버튼 0
 *   I. 접근성 — 주 CTA 대비 토큰(--blue-d) · 44px 타깃 · offscreen 이미지 lazy
 *   J. 관리자 — 배지 숫자만 · 이름 마스킹 정** · 공개 배지 3단계 통과 후만 · 지역 밖 큐 제외
 *   N. v217 — XSS 6곳 차단·입력 화이트리스트 · POLICY.insuranceActive=false 불변 · 분야 taxonomy · draft 저장 · 16px 입력 글자
 *
 * 실행: cd tests && node --max-old-space-size=2600 app.v217.test.js
 */
const fs = require('fs');
const path = require('path');
const { JSDOM, VirtualConsole } = require('jsdom');

const ROOT = path.join(__dirname, '..');
const readFile = (rel) => fs.readFileSync(path.join(ROOT, rel), 'utf8');
const sizeOf = (rel) => fs.statSync(path.join(ROOT, rel)).size;

const HTML = readFile('index.html');
const OPS = readFile('ops.html');
const DEMO = readFile('demo.html');
const TPL3 = readFile(path.join('src', 'v3', 'index.template.html'));
const TPLOPS = readFile(path.join('src', 'app.template.html'));
const APP3JS = readFile(path.join('src', 'v3', 'js', 'app.js'));
const DATA3JS = readFile(path.join('src', 'v3', 'js', 'data.js'));
const CONSULTJS = readFile(path.join('src', 'v3', 'js', 'screens', 'consult.js'));
const MYJS = readFile(path.join('src', 'v3', 'js', 'screens', 'my.js'));
const BOOKINGJS = readFile(path.join('src', 'v3', 'js', 'screens', 'booking.js'));
const HOMEJS = readFile(path.join('src', 'v3', 'js', 'screens', 'home.js'));
const FINDJS = readFile(path.join('src', 'v3', 'js', 'screens', 'find.js'));
const DETAILJS = readFile(path.join('src', 'v3', 'js', 'screens', 'detail.js'));
const SHEETSJS = readFile(path.join('src', 'v3', 'js', 'sheets.js'));
const SCREENS_CSS = readFile(path.join('src', 'v3', 'styles', 'screens.css'));
const GLOSSARY = readFile('GLOSSARY.md');

let pass = 0;
const fails = [];
function ok(name, cond, extra) {
  if (cond) pass++;
  else fails.push(name + (extra !== undefined ? ' :: ' + JSON.stringify(extra) : ''));
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function cssLen(html) {
  return (html.match(/<style[^>]*>([\s\S]*?)<\/style>/g) || []).reduce((n, tag) => n + tag.replace(/^<style[^>]*>|<\/style>$/g, '').length, 0);
}

/* 크기 예산 — v215 실측 + 10% */
const BUDGET = {
  'index.html bytes': { actual: 841353, limit: 925489 },
  'ops.html bytes': { actual: 3380496, limit: 3718546 },
  'demo.html bytes': { actual: 3392928, limit: 3732221 },
  'index.html CSS chars': { actual: 155088, limit: 170597 },
  'ops.html CSS chars': { actual: 1023642, limit: 1126007 },
};

/* 옛 상충 문구 — v185 이후 0건 유지 */
const STALE_PATS = {
  '50% 환불': /50\s*%\s*환불/,
  '이내 50%': /이내\s*50\s*%/,
  '단건 50%': /단건[^<]{0,12}50\s*%/,
  '60,000원': /(?<![\d,])60,000\s*원/,
  '등급별 수당': /등급별\s*수당/,
  '등급 차액': /등급\s*차액/,
  '수당 차액은': /수당\s*차액은/,
  '예약 확정일로부터': /예약\s*확정일로부터/,
  '모든 상품 유효기간': /모든\s*상품의?\s*유효기간/,
  '일반 60,000': /일반\s*60,000/,
  '평가 유효기간 90일': /(무료\s*평가|첫\s*방문\s*평가)[^<]{0,10}유효기간\s*90\s*일/,
  'pay: 60000': /pay:\s*60000/,
};
function staleHits(text) {
  const out = {};
  for (const [k, p] of Object.entries(STALE_PATS)) {
    const m = text.match(p);
    if (m) out[k] = m[0];
  }
  return out;
}

function openIndex(hash, seed, opts) {
  const errs = [];
  const vc = new VirtualConsole();
  vc.on('jsdomError', (e) => errs.push('jsdomError: ' + e.message));
  vc.on('error', (...a) => errs.push('error: ' + a.join(' ')));
  const dom = new JSDOM(HTML, {
    runScripts: 'dangerously',
    url: 'https://ttokttok.test/?intro=0&gate=0' + hash,
    virtualConsole: vc,
    pretendToBeVisual: true,
    beforeParse(window) {
      try {
        if (seed) Object.keys(seed).forEach((k) => window.localStorage.setItem(k, seed[k]));
        Object.defineProperty(window.navigator, 'clipboard', { value: { writeText: () => Promise.resolve() }, configurable: true });
      } catch (e) {}
      window.fetch = function (url) {
        const u = String(url || '');
        let body = { ok: true, items: [], messages: [] };
        if (/\/api\/reviews/.test(u)) body = { ok: true, items: [], summary: { count: 0, avgStars: 0 } };
        if (/\/api\/records/.test(u)) body = { ok: true, records: [] };
        if (/\/api\/teachers\/approved/.test(u)) body = { ok: true, items: (opts && Array.isArray(opts.approved)) ? opts.approved : [] };
        if (/\/api\/intake\/mine/.test(u)) body = { ok: true, items: [], freeEvalUsed: false };
        return Promise.resolve({ ok: true, status: 200, json: () => Promise.resolve(body), text: () => Promise.resolve(JSON.stringify(body)) });
      };
      window.matchMedia = window.matchMedia || (() => ({ matches: false, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} }));
      window.scrollTo = function () {};
      if (window.HTMLElement) window.HTMLElement.prototype.scrollIntoView = function () {};
    },
  });
  return { dom, window: dom.window, doc: dom.window.document, errs };
}
const text = (doc, sel) => { const e = doc.querySelector(sel); return e ? e.textContent.replace(/\s+/g, ' ').trim() : ''; };
async function until(fn, ms) {
  const end = Date.now() + (ms || 4000);
  while (Date.now() < end) { try { if (fn()) return true; } catch (e) {} await sleep(30); }
  return false;
}

(async function main() {
  /* ══ A. 버전 마커 · 빌드 산출물 일치 ══════════════════════════════ */
  ok('A1 index.html(v3) — meta app-version v217 · 템플릿 v217 · app.js version v217',
    /<meta name="app-version" content="v217">/.test(HTML) && /<meta name="app-version" content="v217">/.test(TPL3) &&
    /version:\s*'v217'/.test(APP3JS) && /version:\s*'v217'/.test(HTML) && !/content="v216"/.test(HTML),
    [HTML.match(/<meta name="app-version" content="[^"]+">/)]);
  ok('A2 ops.html·demo.html — meta app-version v217 · 템플릿 v217 · 표기 v217',
    /<meta name="app-version" content="v217">/.test(OPS) && /<meta name="app-version" content="v217">/.test(DEMO) &&
    /<meta name="app-version" content="v217">/.test(TPLOPS) && OPS.includes('똑똑쌤 v217') && DEMO.includes('똑똑쌤 v217') &&
    /version:\s*'v217'/.test(TPLOPS) && /updatedAt:\s*'2026-12-28'/.test(TPLOPS) && !/content="v216"/.test(OPS) && !/content="v216"/.test(DEMO));
  ok('A3 빌드 잔여물 0 — index 에 __V3_ 0 · demo 가드 0 · ops/demo 에 __LOGODATA__ 0 · demo 에 demo156Guard',
    !/__V3_/.test(HTML) && HTML.includes('__ttokttok') && !HTML.includes('demo156Guard') &&
    !OPS.includes('__LOGODATA__') && !DEMO.includes('__LOGODATA__') && DEMO.includes('demo156Guard') && !OPS.includes('window.__TT_DEMO156__ = true'));

  const idxBytes = sizeOf('index.html'), opsBytes = sizeOf('ops.html'), demoBytes = sizeOf('demo.html');
  const idxCss = cssLen(HTML), opsCss = cssLen(OPS);
  ok('A4 크기 예산 — index ' + idxBytes + 'B ≤ ' + BUDGET['index.html bytes'].limit + 'B · CSS ' + idxCss + ' ≤ ' + BUDGET['index.html CSS chars'].limit,
    idxBytes <= BUDGET['index.html bytes'].limit && idxCss <= BUDGET['index.html CSS chars'].limit);
  ok('A4 크기 예산 — ops ' + opsBytes + 'B ≤ ' + BUDGET['ops.html bytes'].limit + 'B · CSS ' + opsCss + ' ≤ ' + BUDGET['ops.html CSS chars'].limit,
    opsBytes <= BUDGET['ops.html bytes'].limit && opsCss <= BUDGET['ops.html CSS chars'].limit);
  ok('A4 크기 예산 — demo ' + demoBytes + 'B ≤ ' + BUDGET['demo.html bytes'].limit + 'B', demoBytes <= BUDGET['demo.html bytes'].limit);

  /* ══ B. 정책 상수 · 고객 화면 비노출 ═════════════════════════════≈ */
  ok('B1 정책 상수 POLICY — 90,000 / 900,000 / 45,000 / 40분 / 24시간 / 30% / 12개월 / 90일 한 곳',
    /export const POLICY = \{/.test(DATA3JS) && /price: 90000/.test(DATA3JS) && /pack10: 900000/.test(DATA3JS) &&
    /reward: 45000/.test(DATA3JS) && /evalMin: 40/.test(DATA3JS) && /refundHours: 24/.test(DATA3JS) &&
    /pointUsePct: 30/.test(DATA3JS) && /pointMonths: 12/.test(DATA3JS) && /passDays: 90/.test(DATA3JS));
  ok('B2 확정 정책 숫자 유지 — index 에 90,000원·900,000원·45,000P·24시간 전 100% 환불·40분',
    HTML.includes('90,000') && HTML.includes('900,000') && HTML.includes('45,000P') && HTML.includes('24시간 전까지 100% 환불') && HTML.includes('40분'));
  const HTML_NOCMT = HTML.replace(/\/\*[\s\S]*?\*\//g, '').replace(/<!--[\s\S]*?-->/g, '');
  ok('B3 고객 화면(index.html) 내부 수수료·선생님 수당·채널 ID 비노출',
    !/수수료\s*20,000/.test(HTML_NOCMT) && !/선생님\s*수당/.test(HTML_NOCMT) && !/70,000원/.test(HTML_NOCMT) && !/pf\.kakao\.com\/_RiTxmX[^'\"]/.test(HTML_NOCMT) && !HTML.includes('공식 채널 _RiTxmX') && !/정산\/운영/.test(HTML_NOCMT));
  ok('B4 선생님·관리자 화면(ops/demo)에는 수수료 20,000원·수당 70,000원 유지',
    OPS.includes('수수료 20,000원') && /70,000/.test(OPS) && DEMO.includes('수수료 20,000원'));
  ok('B5 옛 기준 회귀 0 — index·ops·demo', !Object.keys(staleHits(HTML)).length && !Object.keys(staleHits(OPS)).length && !Object.keys(staleHits(DEMO)).length,
    [staleHits(HTML), staleHits(OPS)]);
  ok('B6 심사 중 신뢰 문구 시점 — 데모 공지·자동답변에 "지금은 일산동구·파주에서 바로 예약할 수 있어요" 0 · 미래형/상담 중심',
    !/지금은 일산동구·파주에서 바로 예약할 수 있어요/.test(TPLOPS) && /프로필 심사가 끝나면 일산동구·파주에서 예약이 열려요/.test(TPLOPS));
  ok('B7 고객 홈 이용권/포인트 유효기간 조건형 — 구매 후 90일 · 적립 후 12개월 · 확정 만료일 날짜(YYYY.MM.DD) 0',
    HOMEJS.includes('구매 후 90일') && HOMEJS.includes('적립 후 12개월') && !/homeValidDates212/.test(HOMEJS) && !/validityDates212\(\)/.test(HOMEJS));
  ok('B8 왼쪽 패널 문구 — 상담 중심 미래형(상담 가능한 선생님·집으로 방문해요·무료로 시작하세요 0)',
    !/상담 가능한 선생님/.test(TPL3) && !/집으로 방문해요/.test(TPL3) && !/무료로 시작하세요/.test(TPL3) && /무료 평가 상담만 먼저 받고 있어요/.test(TPL3));

  /* ══ C. 보안 — 이스케이프 + CSP ══════════════════════════════════ */
  ok('C1 consult.js — 이름·연락처·본문 escA() 적용(원문 ${c.name}/${c.phone}/${c.body} 0)',
    CONSULTJS.includes('value="${escA(c.name)}"') && CONSULTJS.includes('value="${escA(c.phone)}"') && CONSULTJS.includes('${escA(c.body)}</textarea>') &&
    !CONSULTJS.includes('value="${c.name}"') && !CONSULTJS.includes('value="${c.phone}"') && !CONSULTJS.includes('>${c.body}</textarea>'));
  ok('C2 my.js·booking.js·home.js·sheets.js — 사용자 입력(r.addr·u.name·b.name·b.addr·b.memo) 이스케이프',
    MYJS.includes('${esc(r.addr)}') && MYJS.includes('${esc(u.name)}') && BOOKINGJS.includes('value="${escA(b.name)}"') &&
    BOOKINGJS.includes('value="${escA(b.addr)}"') && BOOKINGJS.includes('>${escA(b.memo)}</textarea>') && HOMEJS.includes('${esc(r.addr || \'\')}') &&
    DATA3JS.includes("replace(/\"/g, '&quot;')") && SHEETSJS.includes('${escHtml(pf.addr)}') && !SHEETSJS.includes('function escHtml'));
  ok('C3 CSP meta — index.html·ops.html·demo.html 모두 Content-Security-Policy 베이스라인',
    /http-equiv="Content-Security-Policy"/.test(HTML) && /http-equiv="Content-Security-Policy"/.test(OPS) && /http-equiv="Content-Security-Policy"/.test(DEMO) &&
    /script-src 'self' 'unsafe-inline' https:\/\/js\.tosspayments\.com/.test(HTML) && /connect-src 'self' https:\/\/49-247-132-133\.sslip\.io/.test(HTML) &&
    /object-src 'none'/.test(HTML) && !/frame-ancestors/.test(HTML) && !/frame-ancestors/.test(OPS));
  const GATEJS = readFile(path.join('src', 'v3', 'js', 'core', 'gate.js'));
  ok('C4 gate.js 저장형 XSS 3곳 — 최근 로그인 계정 이름·카카오 닉네임 모두 공용 escHtml 로 이스케이프',
    /<b>\$\{escHtml\(a\.name \|\| '회원'\)\}<\/b>/.test(GATEJS) && /data-saved-acc="\$\{escHtml\(a\.phone\)\}"/.test(GATEJS) &&
    /\$\{escHtml\(A\.kakao\.nickname\)\} 님, 반가워요/.test(GATEJS) && /escHtml\(kk\.nickname\) \+ ' 님, '/.test(GATEJS) &&
    !/<b>\$\{a\.name \|\| '회원'\}<\/b>/.test(GATEJS) && !/\$\{A\.kakao\.nickname\} 님/.test(GATEJS) && !/kk\.nickname \+ ' 님, '/.test(GATEJS) && GATEJS.includes("import { TUTORIAL_STEPS, BRAND, FONT_SCALES, escHtml } from '../data.js'"));
  ok('C5 공용 이스케이프 단일 정의 — data.js escHtml·escA, sheets.js 는 중복 정의 제거', /export function escHtml\(s\)/.test(DATA3JS) && /export const escA = escHtml;/.test(DATA3JS) && !/function escHtml\(s\)/.test(SHEETSJS));

  /* ══ D. Visit 단일 엔티티(SSOT) ══════════════════════════════════ */
  ok('D1 v216 단일 Visit 시드 — 다음 방문 1건(현수 님·박○○·10:30·4회차·확정) + 어제 경과 미처리 1건(김○○ 님·14:00·6회차·예정)',
    /function seedVisits216\(\)/.test(TPLOPS) && /var TT_VISITS214 = seedVisits216\(\);/.test(TPLOPS) &&
    /id: 'v216-next'[\s\S]{0,140}?time: '10:30'[\s\S]{0,240}?patient: '현수 님'[\s\S]{0,120}?teacher: '박○○ 선생님'[\s\S]{0,260}?round: '4회차'[\s\S]{0,80}?status: 'confirmed'/.test(TPLOPS) &&
    /id: 'v216-overdue'[\s\S]{0,140}?time: '14:00'[\s\S]{0,240}?patient: '김○○ 님'[\s\S]{0,200}?round: '6회차'[\s\S]{0,80}?status: 'scheduled'/.test(TPLOPS) &&
    /var yday = nextIso\(-1\);/.test(TPLOPS));
  ok('D2 v216 고객 예약·선생님 일정·관리자·알림이 같은 Visit 시드에서 파생(3역할 공통 next — 별도 nextIso 시드 제거)',
    /var vOver216 = visitSsot214\('overdue'\), vUp214 = visitSsot214\('upcoming'\);/.test(TPLOPS) &&
    /vUp214\.time, teacher: vUp214\.teacher/.test(TPLOPS) && /function visitNextLabel216\(\)/.test(TPLOPS) &&
    /function visitRoundOfBooking216\(b\)/.test(TPLOPS) && !/patient: '박○○ 님', region: '경기 파주시 야당동', date: TtModel\.mdSlashOf\(nextIso\(1\)\)/.test(TPLOPS));
  ok('D3 역할 간 교차 검증 창구 — window.__ttVisits214 노출', /window\.__ttVisits214 = \{ all: TT_VISITS214/.test(TPLOPS));
  const STOREJS = readFile(path.join('src', 'v3', 'js', 'core', 'store.js'));
  ok('D4 v3 최소 Visit selector — visitLedger215(다음 방문·오늘·알림 파생) · 홈/알림함이 같은 selector 를 쓴다',
    /export function visitLedger215\(state\)/.test(STOREJS) && /export function todayVisits215\(state\)/.test(STOREJS) && /export function visitNotifs215\(state, prefs\)/.test(STOREJS) &&
    /store\.visitLedger215\(ctx\.state\)/.test(SHEETSJS) && /store\.visitNotifs215\(ctx\.state, prefs\)/.test(SHEETSJS) && /visits: \(\) => \{ const l = store\.visitLedger215\(state\)/.test(APP3JS) &&
    /store\.nextVisit213\(ctx\.state\)/.test(HOMEJS) && /export function visitLedger215[\s\S]{0,900}?next: upcoming\[0\] \|\| null, upcoming, todayVisits/.test(STOREJS));

  /* ══ E. 경과 방문 late 복구 전이 ════════════════════════════════ */
  ok('E1 경과 방문 버튼 — disabled 출발 대신 "늦게 출발"(data-tp-latedepart214) + 지각/당일취소/노쇼 분리',
    /data-tp-latedepart214/.test(TPLOPS) && (TPLOPS.match(/data-depart-off212="1" disabled/g) || []).length <= 1 &&
    /function applyLateDepart214\(s, reason\)/.test(TPLOPS) && /late: true, lateReason: rsn/.test(TPLOPS));
  ok('E2 늦게 출발 사유 선택 시트 — lateSheet214 · 사유 4종 · 확인 버튼', /id="lateSheet214"/.test(TPLOPS) && /data-late-reason214="교통 지연"/.test(TPLOPS) && /id="lateConfirm214"/.test(TPLOPS));
  ok('E3 홈·상세 동일 상태 함수 — visitPastActionButtons213 하나를 둘 다 사용', (TPLOPS.match(/visitPastActionButtons213\(/g) || []).length >= 4);
  ok('E4 취소·노쇼와 데이터 분리 — late 는 별도 필드(status 는 canceled/no_show 그대로)', /s\.late = true; s\.lateReason = rsn/.test(TPLOPS) && /statusHistory\.push\(\{ status: s\.status \|\| 'confirmed', from: 'scheduled', to: 'departed'/.test(TPLOPS));

  /* ══ F. 숫자 SSOT ═══════════════════════════════════════════════ */
  ok('F1 관리자 처리할 일 = 대기 큐 합계 + 경과 방문(overdueVisits216)', /var total214 = apps214 \+ recv214 \+ cb214 \+ cs214 \+ rv214 \+ ov216;/.test(TPLOPS) && /today: ops188,/.test(TPLOPS) && /visitOverdue: ov216/.test(TPLOPS));
  ok('F2 알림 회복 리포트 회차 = 완료 회차(SEED_P8_USED186)와 같은 출처 — "5회차 회복 리포트" 0', /SEED_P8_USED186 \+ '회차 회복 리포트/.test(TPLOPS) && !/5회차 회복 리포트/.test(TPLOPS));
  ok('F3 기록 통증 추세 — 평가 전(assessCount 0)이면 KPI·추세 모두 "첫 평가 후 채워져요"', /assessOk190 = Number\(rec\.assessCount\) > 0/.test(TPLOPS) && /if \(assessOk190 && pain\.series/.test(TPLOPS));
  ok('F4 정책 상수 사용 — PLANS 가격이 POLICY 참조', /price: POLICY\.price/.test(DATA3JS) && /price: POLICY\.pack10/.test(DATA3JS));

  /* ══ G. 라우팅 · 알림 정렬/카테고리 ══════════════════════════════ */
  ok('G1 예약 다음 카드 클릭 → 예약 상세 시트(openManage·resvDetail214), 기록 탭 아님', /showTab\('booking'\);\s*openManage\(vno214\);/.test(TPLOPS) && /id="resvDetail214"/.test(TPLOPS) && /openSheetEl\('#manageSheet'\);/.test(TPLOPS));
  ok('G2 예약 상세 — 일시·상태·채팅 개방 조건 표시', /예약 확정 — 채팅 열림|예약 확정 후 열려요/.test(TPLOPS) && /<span>예약 상태<\/span>/.test(TPLOPS));
  ok('G3 알림 최신순 정렬 — notifListOf 가 sentAt/createdAt 내림차순', /function notifSort214\(a, b\)/.test(TPLOPS) && /list\.sort\(notifSort214\)/.test(TPLOPS));
  ok('G4 고객 알림 카테고리 — 예약·기록·혜택·안내 (정산/운영 라벨 미사용)', /NOTIF_CUSTOMER_CAT214 = \{ visit: '예약', report: '기록', ops: '혜택·안내' \}/.test(TPLOPS) && /var catLabel = notifCatLabel214\(scope, TtModel\.notificationCategoryOf\(n\)\);/.test(TPLOPS));

  /* ══ H. 심사 중 화면 ════════════════════════════════════════════ */
  ok('H1 bookable=false 죽은 달력 제거 → 상담 전환 화면 1장(달력·시간칩 0)', !/blockedCalHTML/.test(BOOKINGJS) && /consult-turn214/.test(BOOKINGJS) && !/class="time-pick" type="button" disabled/.test(BOOKINGJS));
  ok('H2 딥링크 #/booking (파라미터 없음) → 선생님 목록으로(선생님 A 기본값 제거)', /if \(name === 'booking' && !param\) \{ name = 'find'; param = null; \}/.test(APP3JS) && /rawParts0\[0\] === 'booking' && !rawParts0\[1\]/.test(APP3JS));
  ok('H3 bookOrConsult — 심사 중이면 상담으로 전환(예약 화면 대신)', /state\._consultKeepPlan = true;\s*ctx\.go\('consult'\);/.test(APP3JS));
  ok('H4 홈 첫 뷰포트 — 주 CTA "무료 평가 상담하기" 1개 · 캐러셀 내부 파란 CTA(.btn) 제거 · 심사 중 안내 1회 · 빠른 칩 제거',
    HOMEJS.includes('무료 평가 상담하기') && HOMEJS.includes('homeReviewNotice214') && HOMEJS.includes('trust-chip214') && !HOMEJS.includes('homeQuickFind') &&
    HOMEJS.includes('cap-go') && !/<span class="btn">\$\{s\.cta\}/.test(HOMEJS));
  ok('H4b 홈 도착 토스트 제거 · 심사 중 카드 최소화(reco-review215) · 신뢰 칩 짧은 라벨(chip)',
    !/ctx\.toast\('현재 선생님 프로필 심사 중이라/.test(HOMEJS) && HOMEJS.includes('reco-review215') && /t\.chip \|\| t\.title/.test(HOMEJS));
  ok('H5 상세 — 컴팩트 헤더(140px대) + 가능/준비 중 1박스 + 심사 중 가격 비노출', /detail-head214/.test(DETAILJS) && /avail-box214/.test(DETAILJS) && /이용 금액은 공개 후 안내/.test(DETAILJS) && !DETAILJS.includes('수수료'));
  ok('H6 찾기 — 8명 미만 단순 목록(필터/정렬/2열 숨김) · 중첩 버튼 0 · "상담으로 안내"+"상담" 중복 제거(금액 공개 후 안내)',
    /simpleList214/.test(FINDJS) && !/role="button" tabindex="0"/.test(FINDJS) && /tnamebtn214/.test(FINDJS) &&
    !FINDJS.includes('상담으로 안내') && FINDJS.includes('금액 공개 후 안내'));
  ok('H6b 심사 중 찜 버튼 진짜 disabled — 찾기 카드·상세 하트', /data-fav="\$\{p\.id\}" aria-pressed="false" disabled/.test(FINDJS) && /data-act="fav" aria-pressed="\$\{fav0\}"\$\{reviewing \? ' disabled' : ''\}/.test(DETAILJS));
  ok('H7 상담 — 채널 ID(_RiTxmX) 노출 제거 · 영업일 1일 SLA 1줄 · FAQ 접힘', !/공식 채널 \$\{BRAND\.kakaoId\}/.test(CONSULTJS) && CONSULTJS.includes('영업일 1일 이내에 답변드려요') && /faq-all214/.test(CONSULTJS));

  /* ══ I. 접근성 · 성능 · 용어 ═════════════════════════════════════ */
  ok('I1 주 CTA 대비 — .hello-main209 background:var(--blue-d) (#1B64DA · 5.44:1)',
    /\.hello-cta \.btn\.hello-main209\{background:var\(--blue-d\)\}/.test(SCREENS_CSS) && !/\.hello-cta \.btn\.hello-main209\{min-height:56px;background:var\(--blue\)/.test(SCREENS_CSS));
  ok('I2 44px 타깃 보정 CSS — hero-pause·hero-dot·지역칩·게이트 링크', /\.hero-pause\{width:44px;height:44px\}/.test(SCREENS_CSS) && /\.hero-dot\{min-width:44px;height:44px\}/.test(SCREENS_CSS));
  ok('I3 offscreen 이미지 data-src 지연 — 첫 슬라이드만 src, 2·3번째는 data-src · 활성 슬라이드에서만 로드(loadSlideImg)',
    HOMEJS.includes('data-src="${s.img}"') && HOMEJS.includes('fetchpriority="high"') && HOMEJS.includes('const loadSlideImg = (i) =>') && !/ loading="lazy"/.test(HOMEJS));
  ok('I5 44px 터치 타깃(v215) — 홈 지역 칩 .loc-pill·.price-policy 44px · 게이트 구분점 대비(#5B6B80)',
    /\.loc-pill\{height:44px;min-height:44px\}/.test(SCREENS_CSS) && /\.price-policy\{min-height:44px;padding:10px 0\}/.test(SCREENS_CSS) &&
    (readFile(path.join('src','v3','styles','gate.css')).match(/#5B6B80/g) || []).length >= 3 && !/#CBD5E1/.test(readFile(path.join('src','v3','styles','gate.css')).split('.gate-links > span')[1].split('}')[0]));
  ok('I6 용어 통일 — 고객 화면(index.html)에 "회차권" 0건', (HTML.match(/회차권/g) || []).length === 0);
  ok('I4 용어 통일 사전(GLOSSARY.md 11장) — 이용권·기록·마이·고객·무료 평가 상담 고정', (GLOSSARY.includes('## 11. v214 환자 앱') || GLOSSARY.includes('## 12. v215')) && GLOSSARY.includes('**이용권**') && GLOSSARY.includes('무료 평가 상담'));

  /* ══ J. 관리자 ══════════════════════════════════════════════════ */
  ok('J1 관리자 탭 배지 — 숫자만(문자열 라벨 제거) + pill CSS(nowrap 정렬)', /function adminBadgeText210\(tab, n\) \{[^}]*return String\(Number\(n\) \|\| 0\);/.test(TPLOPS) && /\.a104-nav \.tabbtn \.s88-badge\{[^}]*display:inline-flex[^}]*height:22px/.test(TPLOPS));
  ok('J2 이름 마스킹 — maskTeacherName 첫 글자 + *(정하윤 → 정**)', /return s\.charAt\(0\) \+ masked;/.test(TPLOPS) && !/'O'/.test(TPLOPS.split('function maskTeacherName')[1].split('function ')[0]));
  ok('J3 공개 배지 — publicOnly 는 모든 단계(allVerified) 통과 후에만', /if \(o\.publicOnly && !allVerified\(teacher\)\) return \[\];/.test(TPLOPS));
  ok('J4 지역 밖 지원서는 심사 대기 큐 제외(알림 신청으로 분기)', /return appRegionInfo188\(a\)\.code === 'out';/.test(TPLOPS) && /!outOfRegion214\(a\)/.test(TPLOPS));
  ok('J5 v215 관리자 — 탭 배지 absolute 복원(22px pill) · 오늘 탭 요약 칩↔카드 중복 제거 · 카드 부제 말줄임 해제 · v217 처리 N 배지 아이콘 비가림',
    /id="v215Style"/.test(TPLOPS) && /\.a104-nav \.tabbtn \.s88-badge\{position:absolute;top:-3px;right:calc\(50% - 30px\)/.test(TPLOPS) &&
    /id="v217Style"/.test(TPLOPS) && /\.a104-nav \.tabbtn \.s88-badge\[data-badge="admin:today"\]\{[\s\S]{0,220}?top:-11px;left:50%;transform:translateX\(-50%\)/.test(TPLOPS) &&
    /host\.innerHTML = \(t === 'today' \? '' : kpiHtml\) \+ cardHtml \+ menuHtml\(t\);/.test(TPLOPS) && /\.a104-card-t small\{white-space:normal;overflow:visible;text-overflow:clip/.test(TPLOPS));

  /* ══ L. 뮤즈 22:00 재검증(7건 보강) ══════════════════════════════ */
  ok('L1 관리자 오늘 목록 — 경과·처리 필요 배지(visitOverdueBadge214 · 같은 visitStartPassed212)',
    /function visitOverdueBadge214\(s\)/.test(TPLOPS) && /data-visit-overdue214="1">경과·처리 필요<\/span>/.test(TPLOPS) && /var ovBadge214 = \(todayOnly213 && b\.overdue214\)/.test(TPLOPS));
  ok('L2 오늘 방문 단일 쿼리 visitsToday214 — 선생님 홈 건수·목록과 관리자 오늘 목록·건수가 같은 함수',
    /function visitsToday214\(\)/.test(TPLOPS) && /var list = visitsToday214\(\)\.map/.test(TPLOPS) && /var todayN = visitsToday214\(\)\.length;/.test(TPLOPS) && /var out = visitsToday214\(\)\.map/.test(TPLOPS) && !/var out = adminResvList\(\)\.filter/.test(TPLOPS));
  ok('L3 현재형 지역 문구 0 — v3 data.js·find.js·ops 규칙 시트에 "바로 예약할 수 있어요"·"바로 방문합니다" 없음(미래형/상담 중심)',
    !/일산동구·파주에서 바로 예약할 수 있어요/.test(DATA3JS) && !/지금은 일산동구와 파주에서 바로 예약할 수 있어요/.test(DATA3JS) && !/바로 예약할 수 있어요\. 덕양구/.test(FINDJS) &&
    !/파주시에서 바로 방문합니다/.test(TPLOPS) && /프로필 심사가 끝나면 일산동구·파주에서 예약·방문이 열려요/.test(DATA3JS) && /프로필 심사가 끝나면 예약·방문이 열리고/.test(TPLOPS));
  ok('L4 요금·이용 규칙(고객 시트) — 내부 수수료 20,000원·선생님 지급 70,000원 줄 제거',
    !/에는 선생님 지급 ' \+ w\(c\.basePayout\)/.test(TPLOPS) && !/기본 수당은 등급과 무관하게 회당 70,000원/.test(TPLOPS));
  ok('L5 띄어쓰기 — 홈 CTA 이후 문구 "상담만 받고 있어요" 정상 · v3/레거시에 붙은 "상담만받고" 0',
    !/상담만받고/.test(HTML) && !/상담만받고/.test(OPS) && !/상담만받고/.test(DEMO) && !/바로예약/.test(HTML));
  ok('L6 상담 "추가 정보 입력(선택)" 기본 접힘 — 경로·맥락과 무관하게 c._moreOpen209 없으면 닫힘',
    /const moreOpen209 = c\._moreOpen209 != null \? !!c\._moreOpen209 : false;/.test(CONSULTJS));
  ok('L7 데모 고객 홈 회차권 카드 — 확정 만료일 대신 조건형(구매 후 90일)', /meta\.textContent = \(name0 \|\| '회차권'\) \+ ' · 구매 후 90일'/.test(TPLOPS) && !/exp \? ' · ' \+ exp \+ '까지'/.test(TPLOPS));
  ok('L8 구세대·내부 문구 전수 제거 — ops·demo 에 naver.me 0 · 로컬 저장 확인됨 0 · 접수 내용 복사 0 · 복사한 내용을 상담 폼에 0',
    !OPS.includes('naver.me') && !DEMO.includes('naver.me') && !OPS.includes('로컬 저장 확인됨') && !DEMO.includes('로컬 저장 확인됨') &&
    !OPS.includes('접수 내용 복사') && !DEMO.includes('접수 내용 복사') && !OPS.includes('복사한 내용을 상담 폼에') && !DEMO.includes('복사한 내용을 상담 폼에'));
  ok('L9 데모 예약 상세 정합 — 접수·배정·확정 시각 시드(statusHistory) + 예약번호가 접수일에서 파생 · 예약 취소 위험색 · 고정 × 흰 띠',
    /function seedVisitTimes215\(visitIso\)/.test(TPLOPS) && /status: 'received', from: null, to: 'received'/.test(TPLOPS) && /bookingNo: 'TT-' \+ upTimes215\.yymmdd \+ '-7302'/.test(TPLOPS) &&
    /<span>이용권<\/span>/.test(TPLOPS) && /class="btn btn-ghost is-danger" type="button" data-manage-cancel/.test(TPLOPS) &&
    /#manageSheet \.sheet::before\{content:'';position:absolute;left:0;right:0;top:0;height:64px/.test(TPLOPS));
  ok('L10 v215 선생님 홈 — 요약 2열 그리드·말줄임 해제 · 경과 안내 1곳(배너)+버튼 · "배정 확정 후 실명·주소 열람" 안내',
    /#tpMini91 \.sum95\{grid-template-columns:repeat\(2,minmax\(0,1fr\)\)!important/.test(TPLOPS) && /#tpMini91 \.sum95>\.sum95-c em\{white-space:normal!important/.test(TPLOPS) &&
    /배정 확정 후 실명·주소 열람/.test(TPLOPS) && !/data-visit-past-guide212="/.test(TPLOPS));
  ok('L11 320px 시연 바 1줄 — 축약 문구(시연 · 차단 모드) + nowrap 미디어 쿼리', DEMO.includes('dm156-badge-mini') && DEMO.includes('시연 · 차단 모드') && DEMO.includes('@media(max-width:380px){#demo156Bar{flex-wrap:nowrap'));

  /* ══ K. jsdom 부팅 — index.html v3 ══════════════════════════════ */
  {
    const { window, doc, errs } = openIndex('#/home');
    await until(() => doc.querySelector('.hello-main209'), 3000);
    const homeTxt = text(doc, '#screen');
    ok('K1 index.html 부팅 — 홈 렌더 · 오류 0', !!doc.querySelector('.hello-main209') && !errs.length, errs.slice(0, 2));
    ok('K2 홈 주 CTA "무료 평가 상담하기" · 첫 방문 40분 무료 평가', homeTxt.includes('무료 평가 상담하기') && homeTxt.includes('첫 방문 40분 무료 평가'));
    ok('K3 홈에 내부 수수료·확정 만료일 0 · 조건형 유효기간 표기', !homeTxt.includes('수수료 20,000') && !/2027\.\d/.test(homeTxt) && homeTxt.includes('구매 후 90일') && homeTxt.includes('적립 후 12개월'));
    ok('K4 홈 신뢰 칩 1줄(3칩) · 심사 중 안내 1회 · FAQ/비교표 접힘', doc.querySelectorAll('.trust-chip214').length === 3 && !!doc.getElementById('homeReviewNotice214') && !doc.getElementById('homeFaqMore214').open);
    ok('K5 홈 빠른 찾기 칩 제거 · 심사 중 선생님 카드는 컴팩트 안내 1줄(파트너 선생님 A 0 · 카드 가격 0)', !doc.getElementById('homeQuickFind') && !!doc.querySelector('.reco-review215') && doc.querySelectorAll('.ccard').length === 0 && !homeTxt.includes('파트너 선생님'));
    ok('K5b 홈 — 캐러셀 내부 파란 버튼(.hero-card .btn) 0 · 이미지 2·3번째 data-src 만(첫 장만 src)',
      doc.querySelectorAll('.hero-card .btn').length === 0 && doc.querySelectorAll('.hero-card .cap-go').length === 3 &&
      doc.querySelectorAll('.hero-card img[data-src]').length === 2 && doc.querySelectorAll('.hero-card img[src]').length === 1);
    ok('K5c 홈 — 도착 토스트 없음(안내 카드와 같은 문장 중복 제거)', !/심사 중이라 무료 평가 상담만 먼저/.test(text(doc, '#toast')));
  }
  {
    const { window, doc, errs } = openIndex('#/find');
    await until(() => doc.querySelector('.tcard209'), 3000);
    ok('K6 찾기 — 단순 목록(필터·정렬 버튼 숨김) · 중첩 role=button 0 · 카드 4장',
      !doc.querySelector('[data-act="filter"]') && !doc.querySelector('[data-act="sort"]') && doc.querySelectorAll('[role="button"] button').length === 0 && doc.querySelectorAll('.tcard209').length === 4 && !errs.length, errs.slice(0, 2));
    ok('K7 찾기 심사 중 카드 가격 0건(금액 공개 후 안내) · 상담 버튼 4개 · 상담으로 안내 0 · 찜 버튼 disabled', !/90,000원/.test(text(doc, '#teacherList')) && doc.querySelectorAll('.tbtn209').length === 4 && !text(doc, '#teacherList').includes('상담으로 안내') && doc.querySelectorAll('.tcard209 .heart[disabled]').length === 4);
  }
  {
    const { window, doc, errs } = openIndex('#/detail/A');
    await until(() => doc.querySelector('.detail-head214'), 3000);
    const dtxt = text(doc, '#screen');
    ok('K8 상세 — 컴팩트 헤더 + 가능/준비 중 박스 · 자격과 검증(빈 값) 숨김 · 수수료 0', !!doc.querySelector('.detail-head214') && !!doc.getElementById('detailAvailBox214') && !dtxt.includes('자격과 검증') && !dtxt.includes('수수료') && !errs.length, errs.slice(0, 2));
    ok('K9 상세 — 예약·결제는 준비 중으로 표기(심사 중 현재형 0)', dtxt.includes('예약·결제 — 프로필 심사 완료 후 열려요'));
    ok('K9b 상세 — 심사 중 찜 버튼 진짜 disabled', doc.querySelectorAll('#fixed .heartbtn[disabled]').length === 1);
  }
  {
    const { window, doc } = openIndex('#/booking/A');
    await until(() => doc.getElementById('bookingBlocked'), 3000);
    ok('K10 #/booking/A(심사 중) — 상담 전환 화면 1장 · 달력/시간칩 0 · 선생님 A 이름 0',
      !!doc.getElementById('bookingBlocked') && !doc.querySelector('#bookMcal') && doc.querySelectorAll('.time-pick').length === 0 && !text(doc, '#screen').includes('파트너 선생님 A'));
  }
  {
    const { window, doc } = openIndex('#/booking');
    await until(() => doc.querySelector('.screen'), 3000);
    ok('K11 #/booking (파라미터 없음) — 선생님 찾기로 이동 · 예약하기/선생님 A 맥락 0', window.location.hash === '#/find' && !text(doc, '#screen').includes('예약하기') && !text(doc, '#screen').includes('상담 문의하기'));
  }
  {
    const { window, doc } = openIndex('#/consult');
    await until(() => doc.getElementById('consultSla214'), 3000);
    const ctxt = text(doc, '#screen');
    ok('K12 상담 — 채널 ID 0 · SLA 1줄 · FAQ 접힘(details)', !ctxt.includes('_RiTxmX') && ctxt.includes('영업일 1일 이내에 답변드려요') && !doc.getElementById('faqAll214').open);
  }
  {
    // XSS 재주입 회귀 — consult 저장값에 따옴표·태그가 있어도 실행되지 않는다
    const seed = { ttokttok_v3_state_v1: JSON.stringify({ consult: { name: '"><img src=x onerror="window.__xss=1">', phone: '010"><svg onload="window.__xss=2">', body: '<img src=x onerror="window.__xss=3">' }, find: {} }) };
    const { window, doc } = openIndex('#/consult', seed);
    await until(() => doc.querySelector('#inqOpen211'), 3000);
    const openBtn = doc.querySelector('#inqOpen211');
    if (openBtn) openBtn.click();
    await sleep(120);
    ok('K13 저장형 XSS 회귀 0 — consult 이름·번호·본문이 속성/텍스트를 깨지 않는다',
      !window.__xss && !doc.querySelector('#screen img[src="x"]') && !doc.querySelector('#screen svg[onload]'));
  }

  {
    // v215 — gate.js 저장형 XSS 주입 회귀: 최근 로그인 계정 이름·카카오 닉네임에 img onerror 를 넣어도 실행되지 않는다
    const inj = '<img src=x onerror="window.__xss=1">';
    const seed = {
      ttokttok_saved_accounts_v1: JSON.stringify([{ phone: '01012345678', name: inj, role: 'customer', at: Date.now() }]),
      ttokttok_kakao_v1: JSON.stringify({ id: 'k1', nickname: inj, at: new Date().toISOString() }),
    };
    const { window, doc } = openIndex('#/home', seed);
    await until(() => window.__ttokttok && typeof window.__ttokttok.gate.authOpen === 'function', 3000);
    window.__ttokttok.gate.authOpen({ intent: 'login', mode: 'phone' });
    await sleep(160);
    const ab = doc.getElementById('authBody');
    const abTxt = ab ? ab.textContent : '';
    ok('K14 gate.js XSS 주입 회귀 — 계정 이름·카카오 닉네임 <img onerror> 가 실행되지 않는다(window.__xss 미설정 · img[src=x] 0)',
      !window.__xss && ab && ab.querySelectorAll('img[src="x"]').length === 0 && abTxt.includes('<img src=x onerror=') && abTxt.includes('최근 로그인 계정') && abTxt.includes('휴대폰 본인확인만 하면'),
      [!!window.__xss, ab ? ab.querySelectorAll('img[src=x]').length : -1]);
  }
  {
    // v215 — v3 Visit selector: 다음 방문·오늘 방문·알림 파생이 한 selector 에서 나온다
    const today = new Date(); const p2 = (n) => (n < 10 ? '0' : '') + n;
    const iso = (off) => { const d = new Date(today.getFullYear(), today.getMonth(), today.getDate() + off, 12); return `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())}`; };
    const st = {
      reservation: { id: 'b1', status: 'confirmed', partnerId: 'A', planId: 'eval', dateIso: iso(2), time: '10:30', name: '현수', addr: '파주' },
      bookings: [{ id: 'b1', status: 'confirmed', partnerId: 'A', planId: 'eval', dateIso: iso(2), time: '10:30', name: '현수', addr: '파주' },
                 { id: 'b2', status: 'confirmed', partnerId: 'A', planId: 'p10', dateIso: iso(0), time: '00:05', name: '현수', addr: '파주' }],
    };
    const { window, doc } = openIndex('#/my', { ttokttok_v3_state_v1: JSON.stringify(st) });
    await until(() => window.__ttokttok && typeof window.__ttokttok.visits === 'function', 3000);
    const led = window.__ttokttok.visits();
    const vn = window.__ttokttok.visitNotifs();
    ok('K15 v3 Visit selector — next=b1(다음 방문) · today=b2(오늘) · 알림도 같은 selector 에서 파생', led && led.next && led.next.id === 'b1' && led.todayVisits.length === 1 && led.todayVisits[0].id === 'b2' && vn.length >= 1 && vn[0].bookingId === 'b1' && !!window.__ttVisits215, [led && led.next && led.next.id, vn.length]);
  }
  /* ══ M. v216 수용 기준 ══════════════════════════════════════════ */
  ok('M1 고객 화면(선생님 상세) 내부 수당 70,000원 제거 · 보험은 미래형(보험 가입 후 활동 · 가입 예정)',
    !/기본 수당\(회당 70,000원\)/.test(TPLOPS) && /등급이 달라도 환자 결제액은 같고/.test(TPLOPS) &&
    /보험 가입 후 활동 · 가입 예정/.test(TPLOPS) && /배상책임보험은 회사\(똑똑쌤\)가 일괄 가입할 예정이며, 보험 가입 후 활동을 시작합니다/.test(TPLOPS) &&
    !/배상책임보험 회사\(똑똑쌤\) 일괄 가입 · 활동 시작 전 적용/.test(TPLOPS) && !/일괄 가입하며, 활동 시작 전 적용됩니다/.test(TPLOPS));
  ok('M2 과거 날짜 휴무 마감 가드 — 버튼 disabled(data-past-guard216) + calToggleClosed 차단',
    /data-past-guard216="1"/.test(TPLOPS) && /지난 날짜는 휴무로 마감할 수 없어요/.test(TPLOPS) && /if \(!closed && iso < todayIsoLocal\(\)\)/.test(TPLOPS));
  ok('M3 경과 미처리 = 지난 날짜까지 — overdueVisits216/overduePastVisits216(처리 필요, scheduled) · v217 inProgressPastVisits216(진행 중) 분리 · 홈·관리자 경과 카드',
    !/schedIso187\(s\) !== todayIsoLocal\(\)\) return 0/.test(TPLOPS) && /function overdueVisits216\(\)/.test(TPLOPS) && /function overduePastVisits216\(\)/.test(TPLOPS) &&
    /function inProgressPastVisits216\(\)/.test(TPLOPS) && /id="tpOverdueCard216"/.test(TPLOPS) && /id="tpInProgressCard217"/.test(TPLOPS) && /id="adminOverdueBoard216"/.test(TPLOPS) && /data-tp-latedepart214/.test(TPLOPS) && /data-tp-noshow/.test(TPLOPS));
  ok('M4 관리자 — 오늘 탭 부제에 단일 시드 다음 방문·경과 방문 보드·탭 배지 "처리 N" 라벨·오늘 방문 목록 대체 카드',
    /visitNextLabel216\(\)\)/.test(TPLOPS) && /if \(tab === 'today'\) return '처리 ' \+ \(Number\(n\) \|\| 0\);/.test(TPLOPS) &&
    /data-admin-next216="1"/.test(TPLOPS) && /data-overdue216=/.test(TPLOPS) && /오늘 예정된 방문이 없어요 · 다음 방문 /.test(TPLOPS));
  ok('M5 정산 지급 예정 기간 라벨 — 11~12월 합산(물결) · "합산 합산" 중복 제거',
    /months\[0\] \+ '~' \+ months\[months\.length - 1\] \+ '월 합산'/.test(TPLOPS) && !/d\.duePeriod \+ ' 합산 · '/.test(TPLOPS));
  ok('M6 데모 내 정보 이용권 — 결제일·만료일 병기(mpPassMeta216) · 기록 "누적 일지" · 주간 카드 누적 방문',
    /id="mpPassMeta216"/.test(TPLOPS) && /' · 결제 ' \+ \(act216\[0\]\.purchased \|\| '-'\) \+ ' · 만료 '/.test(TPLOPS) &&
    /<span>누적 일지<\/span>/.test(TPLOPS) && /누적 방문<\/span><b>' \+ rec\.completed \+ '회 완료/.test(TPLOPS));
  ok('M7 v216 (뮤즈 id:789) index 홈 — "선생님 심사 중" 숫자 비노출 · 캐러셀 9초(≥8초) · 찾기 하단 여백',
    /<b>선생님 심사 중<\/b>/.test(HOMEJS) && !/심사 중인 선생님 \$\{/.test(HOMEJS) && !/findReviewing216/.test(HOMEJS) &&
    /const HERO_INTERVAL = 9000;/.test(HOMEJS) && /find-foot-space216/.test(FINDJS) && /\.find-foot-space216\{height:32px\}/.test(SCREENS_CSS));
  ok('M8 index.v3 — home.js 는 find.js 를 import 하지 않는다(모듈 순서 home→find 유지)', !/import \{ filtered \} from '\.\/find\.js';/.test(HOMEJS));
  {
    const { window, doc } = openIndex('#/home');
    await until(() => doc.querySelector('.hello-main209'), 3000);
    const t = text(doc, '#screen');
    const mm = /심사 중인 선생님 (\d+)/.exec(t);
    ok('M9 v216 jsdom index 홈 — "선생님 심사 중" 숫자 없이 표기(심사 중인 선생님 N명 0)', t.includes('선생님 심사 중') && !mm, mm && mm[0]);
  }
  {
    const { window, doc } = openIndex('#/consult');
    await until(() => doc.querySelector('#inqMore209'), 3000);
    const det = doc.querySelector('#inqMore209');
    const fw = doc.getElementById('inqFormWrap');
    ok('M10 jsdom index 상담 — 선택 항목(#inqMore209 details) 기본 접힘(open=false) · 전화 문의 폼 기본 닫힘',
      !!det && det.open === false && !!fw && fw.hidden === true, det ? det.open : null);
  }


  /* ══ N. v217 — 5인 감사 P0/P1 긴급 패치 ════════════════════════════════ */
  {
    const { pathToFileURL } = require('url');
    const D = await import(pathToFileURL(path.join(ROOT, 'src', 'v3', 'js', 'data.js')).href);
    const XSS = '<img src=x onerror="window.__xss217=1">';

    /* N1 — XSS 입력 화이트리스트·이스케이프 */
    const bad = D.partnerFromApprovedServer({
      id: 't-xss', name: XSS, license: '<svg onload=alert(1)>', field: XSS, career: '<script>alert(1)</script>',
      intro: XSS, districts: [XSS], days: ['월'], times: [XSS], verified: {}, insuranceChecked: false,
      photo: 'javascript:alert(1)', cert: 'data:text/html,<script>alert(1)</script>',
    });
    const badStr = JSON.stringify(bad);
    ok('N1 partnerFromApprovedServer — 내려오는 모든 문자열에서 태그 제거(< > 0) · javascript:/data: URL 차단',
      !/[<>]/.test(badStr) && !badStr.includes('javascript:') && !badStr.includes('data:text') && bad.photo === '' && bad.cert === '',
      badStr.slice(0, 200));
    const goodUrl = D.partnerFromApprovedServer({ id: 'u1', name: '김O', photo: 'https://cdn.example.com/a.jpg', cert: '/assets/cert.png', verified: {}, insuranceChecked: false });
    ok('N1b 이미지·서류 URL 화이트리스트 — https:·상대경로(/)만 허용', goodUrl.photo === 'https://cdn.example.com/a.jpg' && goodUrl.cert === '/assets/cert.png', [goodUrl.photo, goodUrl.cert]);
    ok('N1c escHtml — 따옴표·작은따옴표까지 이스케이프(공용 헬퍼)', D.escHtml(`<img src=x onerror="a('1')">`) === '&lt;img src=x onerror=&quot;a(&#39;1&#39;)&quot;&gt;', D.escHtml(`<a href='x'>`));

    /* N2 — 렌더 지점 6곳 이스케이프(정적 소스 검증) */
    ok('N2 홈·상세·채팅·완료·시트 — 승인 선생님 필드(fieldLabel·license·name·areas)를 원문 innerHTML 로 넣지 않는다',
      HOMEJS.includes('${esc(p.fieldLabel)} · ${esc(p.areas.join(\' · \'))}') && HOMEJS.includes('${esc(p.name)}') &&
      DETAILJS.includes('${esc(p.fieldLabel)}') && DETAILJS.includes('${esc(p.license)}') &&
      DETAILJS.includes('function credRow(ic, b, s)') && DETAILJS.includes('<b>${esc(b)}</b><span>${esc(s)}</span>') &&
      DETAILJS.includes('const row = (k, v) => `<div class="row"><span class="k">${esc(k)}</span><span class="v">${esc(v)}</span></div>`') &&
      readFile(path.join('src','v3','js','screens','chat.js')).includes('<b>${esc(p.name)}<span class="badge">담당 선생님</span></b>') &&
      readFile(path.join('src','v3','js','screens','done.js')).includes('const row = (k, v) => `<div class="row"><span class="k">${esc(k)}</span><span class="v">${esc(v)}</span></div>`') &&
      SHEETSJS.includes('${escHtml(p.name)}<br><small') && SHEETSJS.includes('${escHtml(p.fieldLabel)} · ${escHtml(p.areas.join(\' · \'))}'));

    /* N3 — POLICY.insuranceActive=false 불변성 · 승인 1명 주입해도 미래형·결제 차단 */
    ok('N3 POLICY.insuranceActive === false (보험 계약 전) · 정책 상수에 명시', D.POLICY.insuranceActive === false && /insuranceActive: false/.test(DATA3JS));
    D.applyApprovedPartners([{ id: 't1', name: '김O', license: '물리치료사', field: '정형·통증', districts: ['고양시 일산동구'], days: ['월','수'], verified: {}, insuranceChecked: false }]);
    ok('N4 승인 1명(verified:{} · insuranceChecked:false) 주입 — bookable false · hasBookablePartner false · 신뢰 칩 미래형(면허 확인 후·보험 가입 후)',
      D.hasBookablePartner() === false && D.isPartnerBookable(D.PARTNERS[0]) === false &&
      D.trustItems().some((t) => t.id === 'license' && t.chip === '면허 확인 후') &&
      D.trustItems().some((t) => t.id === 'insurance' && t.chip === '보험 가입 후') &&
      !D.trustItems().some((t) => /보험 가입 완료|면허 검증 완료/.test(t.chip)) &&
      D.partnerNextLabel(D.PARTNERS[0]).includes('예약 준비 중') && D.partnerVerifyLabel(D.PARTNERS[0]) === '면허 확인 후 공개',
      [D.trustItems().map((t) => t.chip), D.partnerNextLabel(D.PARTNERS[0])]);
    D.applyApprovedPartners([{ id: 't2', name: '김O', license: '물리치료사', field: '정형·통증', districts: ['파주'], days: ['월'], verified: { license: 'verified' }, insuranceChecked: true, bookable: true }]);
    ok('N5 승인 1명(면허·보험 확인·서버 bookable=true) 이어도 POLICY.insuranceActive=false 면 bookable false · 보험 가입 완료 0 · trustItems 보험 미래형',
      D.hasBookablePartner() === false && D.isPartnerBookable(D.PARTNERS[0]) === false &&
      D.partnerFromApprovedServer({ id: 'z', name: '김O', verified: { license: 'verified' }, insuranceChecked: true, bookable: true }).bookable === false &&
      !D.trustItems().some((t) => t.chip === '보험 가입 완료') && D.trustItems().some((t) => t.id === 'license' && t.chip === '면허 검증 완료'),
      D.PARTNERS[0] && D.PARTNERS[0].bookable);
    const bookingGuardSrc = BOOKINGJS;
    ok('N6 예약 개방 가드 — partner.bookable && POLICY.insuranceActive && licenseVerified && insuranceCovered (isPartnerBookable) 로 잠김 · booking.js 는 isPartnerBookable 로 차단',
      /export const isPartnerBookable = \(p\) => !!\(p && p\.approved === true && p\.bookable === true/.test(DATA3JS) &&
      /POLICY\.insuranceActive === true && p\.licenseVerified === true && p\.insuranceCovered === true/.test(DATA3JS) &&
      bookingGuardSrc.includes('if (!isPartnerBookable(partnerOf(b.partnerId))) return blockedHTML(') &&
      bookingGuardSrc.includes('if (!isPartnerBookable(p0)) {') && !/if \(isPartnerReviewing\(partnerOf/.test(bookingGuardSrc));
    D.applyApprovedPartners([]);

    /* N7 — 분야 taxonomy 매핑 */
    const cases = [
      ['정형·통증', '근골격계·수술 후', true], ['허리·디스크', '근골격계·수술 후', true], ['어깨·목', '근골격계·수술 후', true],
      ['무릎·관절', '근골격계·수술 후', true], ['스포츠 재활', '근골격계·수술 후', true], ['뇌졸중·신경계', '뇌졸중·신경계', false],
      ['노인·보행 재활', '노인·보행 재활', false], ['작업치료·일상생활', '작업치료·일상생활', false], ['언어·연하', '언어·연하치료', false], ['소아 재활', '소아 재활', false],
    ];
    const badCase = cases.map(([raw, want, ortho]) => {
      const fp = D.partnerFromApprovedServer({ id: 'f1', name: '김O', field: raw, verified: {}, insuranceChecked: false });
      const okc = fp.field === want && D.isOrthoPartner(fp) === ortho && (ortho ? fp.fieldLabel.length > 0 : true);
      return okc ? null : [raw, fp.field, D.isOrthoPartner(fp)];
    }).filter(Boolean);
    ok('N7 지원서 분야 10종 → 표준 taxonomy 매핑(정형·통증 → 근골격계·수술 후 · isOrthoPartner true · 환자 카테고리·검색 매칭)',
      badCase.length === 0 && D.livePartnerFieldOf('정형·통증') === '근골격계·수술 후' && D.livePartnerFieldOf('정형') === '근골격계·수술 후', badCase);
    const orthoP = D.partnerFromApprovedServer({ id: 'f2', name: '김O', field: '정형·통증', districts: ['고양시 일산동구'], verified: {}, insuranceChecked: false });
    ok('N8 정형·통증 승인 선생님 — 근골격계·정형외과(ORTHO) 카테고리 매칭 + 무릎수술·허리디스크 검색 매칭', D.isOrthoPartner(orthoP) && D.matchPartner(orthoP, '무릎수술') && D.matchPartner(orthoP, '허리디스크'), [orthoP.field, orthoP.fieldLabel, orthoP.keywords]);

    /* N9 — isLegacySeedPartner195 비재시드 */
    ok('N9 isLegacySeedPartner195 — 현재 시드(오명희 님)를 초구 시드로 오인하지 않는다 · seedVersion 가드 · seedPartner seedVersion v217',
      /function isLegacySeedPartner195\(p\)[\s\S]{0,900}?if \(p\.seedVersion\) return false;/.test(TPLOPS) &&
      !/function isLegacySeedPartner195\(p\)[\s\S]{0,1200}?최은자\|오명희\|/.test(TPLOPS) &&
      /function seedPartner\(\) \{\s*return \{\s*\/\*[^*]*\*\/\s*seedVersion: 'v217',/.test(TPLOPS));

    /* N10 — draft 저장 연결(상담·예약 입력) */
    ok('N10 상담·예약 입력 핸들러 ctx.save()/saveDraft 연결 — 새로고침해도 이름·번호·본문 유지',
      /el\.addEventListener\('input', \(e\) => \{[\s\S]{0,1800}?ctx\.save\(\);\s*\}\);\s*el\.addEventListener\('change'/.test(CONSULTJS) &&
      /if \(agree\) \{[\s\S]{0,220}?ctx\.save\(\);\s*return;/.test(CONSULTJS) &&
      /else if \(t\.id === 'inMemo'\) \{ b\.memo = t\.value; \}\s*else return;\s*saveDraft\(\);/.test(BOOKINGJS));

    /* N11 — 상담 문의 절단 개선(1,000자 허용 + ops note 표시) */
    ok('N11 상담 문의 1,000자 허용 — symptoms/note slice 1000 · ops 접수 큐에 note 표시 + 줄바꿈 CSS',
      CONSULTJS.includes('.slice(0, 1000)') && !CONSULTJS.includes('.slice(0, 200)') && !CONSULTJS.includes('note: bodyText.slice(0, 300)') &&
      TPLOPS.includes("if (it.note && String(it.note).trim() && String(it.note).trim() !== String(it.symptoms || '').trim()) bits.push(it.note);") &&
      TPLOPS.includes('.intake-meta-full217{white-space:pre-wrap;overflow-wrap:anywhere'));

    /* N12 — demo/ops 정리: 튜토리얼 가짜 4.9 제거 · rv87Seed 빈 배열 · 회차권 → 이용권 · 보험 D-day 배지 제거 */
    ok('N12 demo 튜토리얼·가짜 후기 정리 — 튜토리얼 선생님 프로필 예시(박서연·★ 4.9 0) · rv87Seed [] · 옛 rv87 시드 필터',
      !/박서연 선생님/.test(TPLOPS) && !/★ 4\.9/.test(TPLOPS) && !/★ 4\.9/.test(OPS) && !/★ 4\.9/.test(DEMO) &&
      /<b>선생님 프로필 예시<\/b>/.test(TPLOPS) && /function rv87Seed\(\) \{ return \[\]; \}/.test(TPLOPS) && /seedIds = \{ rv87a: 1, rv87b: 1, rv87c: 1 \}/.test(TPLOPS));
    ok('N13 demo 고객 화면 용어 통일 — 보유 이용권 · 이용권 결제 최대 30% · 아래 이용권은(회차권 4곳 0)',
      TPLOPS.includes('<b>보유 이용권</b>') && TPLOPS.includes('이용권 결제 최대 30% 사용') && TPLOPS.includes('아래 이용권은 심사 완료 후') &&
      TPLOPS.includes('<h2>보유 이용권</h2>') && TPLOPS.includes('<span>보유 이용권</span>'));
    ok('N14 demo/ops 보험 배지 통일 — INS_ACTIVE217=false · D-day 배지 미생성 · 가입 예정만 표시',
      /var INS_ACTIVE217 = false;/.test(TPLOPS) && /function insuranceBadge195\(iso\) \{\s*if \(!INS_ACTIVE217\) return null;/.test(TPLOPS) && TPLOPS.includes("? '가입 예정'"));

    /* N15 — 디자인 P1 CSS: 히어로 잉크 패널 · 가격 카드 대비 · 입력 16px */
    ok('N15 히어로 캡션 잉크 패널(정적 배치 · overflow 해소) · 가격 카드 --brand-grad(#1552B8→#1B64DA) · 캡션 --on-brand-sub/warn',
      SCREENS_CSS.includes('.hero-card .cap { display: block; position: static;') && SCREENS_CSS.includes('.hero-card .shade { display: none; }') &&
      SCREENS_CSS.includes('.price-card { background: var(--brand-grad);') && SCREENS_CSS.includes('color: var(--on-brand-sub);') && SCREENS_CSS.includes('color: var(--on-brand-warn);'));
    const TOKENS_CSS = readFile(path.join('src','v3','styles','tokens.css'));
    ok('N16 토큰 — --brand-grad(#1552B8→#1B64DA) · --hero-ink(#0E1B33) · --blue-d(#1B64DA) 주 CTA 유지 · 입력 컨트롤 16px 하한',
      TOKENS_CSS.includes('--brand-grad: linear-gradient(135deg, #1552B8 0%, #1B64DA 100%)') && TOKENS_CSS.includes('--hero-ink: #0E1B33') &&
      SCREENS_CSS.includes('.search input { font-size: max(16px, 1rem); }') && SCREENS_CSS.includes('.inq-opt select { font-size: max(16px, 1rem); }') &&
      /--blue-d:\s*#1B64DA/i.test(TOKENS_CSS));
  }
  {
    /* N17 — jsdom: 승인 1명 XSS 주입 후 홈·찾기·상세·예약·채팅·완료 화면에서 실행 0 · DOM 에 img[onerror] 0 */
    const XSS = '<img src=x onerror="window.__xss217=1">';
    const row = [{ id: 't-xss', name: XSS, license: '물리치료사', field: XSS, districts: [XSS], days: ['월','수'], verified: {}, insuranceChecked: false, intro: XSS, career: XSS }];
    const { window, doc } = openIndex('#/home', null, { approved: row });
    await until(() => window.__ttPartnerSyncSettled === true, 3000);
    await sleep(80);
    const homeTxt = text(doc, '#screen');
    ok('N17 승인 1명(XSS) 주입 홈 — 스크립트 실행 0 · img[src=x] 0 · 예약 가능/90,000원 카드 0 · 보험 가입 완료 0',
      !window.__xss217 && doc.querySelectorAll('#screen img[src="x"]').length === 0 && doc.querySelectorAll('.ccard').length === 0 &&
      !/보험 가입 완료/.test(homeTxt) && !/예약 요청 가능/.test(homeTxt), [!!window.__xss217, homeTxt.slice(0, 120)]);
    window.location.hash = '#/find';
    await sleep(120);
    const findTxt = text(doc, '#screen');
    ok('N18 승인 1명(XSS) 주입 찾기 — 실행 0 · img[src=x] 0 · "활동 준비 중" 배지(예약 가능 아님) · 상담 버튼',
      !window.__xss217 && doc.querySelectorAll('#screen img[src="x"]').length === 0 && findTxt.includes('활동 준비 중') && !/예약 가능/.test(findTxt) && doc.querySelectorAll('.tbtn209').length === 5,
      [findTxt.slice(0, 160), doc.querySelectorAll('.tbtn209').length]);
    window.location.hash = '#/detail/live-t-xss';
    await sleep(150);
    const detTxt = text(doc, '#screen');
    const fixedTxt = (doc.getElementById('fixed') || {}).textContent || '';
    ok('N19 승인 1명(XSS) 상세 — 실행 0 · "보험 가입 예정 · 활동 시작 전 적용" · "면허 확인 후 공개" · 고정바 상담 문의하기(예약하기 0) · 바로 예약 문구 0',
      !window.__xss217 && doc.querySelectorAll('#screen img[src="x"]').length === 0 && detTxt.includes('보험 가입 예정 · 활동 시작 전 적용') &&
      detTxt.includes('면허 확인 후 공개') && detTxt.includes('예약·결제 — 보험 가입·활동 시작 후 열려요') && !detTxt.includes('바로 예약할 수 있어요') &&
      fixedTxt.includes('상담 문의하기') && !fixedTxt.includes('예약하기') && detTxt.includes('활동 준비 중'),
      [detTxt.slice(0, 160), fixedTxt]);
    ok('N19b 상세 HTML에 실행 가능한 img/svg 요소 0 (텍스트로만 존재)', doc.querySelectorAll('#screen img[src="x"], #screen svg[onload], #screen script').length === 0);
    window.location.hash = '#/booking/live-t-xss';
    await sleep(150);
    ok('N20 승인 1명(XSS) — #/booking/live-t-xss 상담 전환 화면(달력 0 · 시간칩 0 · 예약 준비 중) · 실행 0',
      !!doc.getElementById('bookingBlocked') && doc.querySelectorAll('.time-pick').length === 0 && text(doc, '#screen').includes('예약 준비 중') && !window.__xss217,
      text(doc, '#screen').slice(0, 140));
    window.location.hash = '#/consult';
    await sleep(120);
    ok('N21 승인 1명(XSS) 상담 화면 — 실행 0 · DOM img[src=x] 0', !window.__xss217 && doc.querySelectorAll('#screen img[src="x"]').length === 0);
  }
  {
    /* N22 — jsdom: 승인 1명(보험 미계약)이라도 홈 CTA 는 상담(#/consult) 으로(예약 열림 0) */
    const okRow = [{ id: 't-101', name: '김O', license: '물리치료사', field: '정형·통증', districts: ['고양시 일산동구'], days: ['월','수'], verified: { license: 'verified' }, insuranceChecked: true, bookable: true }];
    const { window, doc } = openIndex('#/home', null, { approved: okRow });
    await until(() => window.__ttPartnerSyncSettled === true, 3000);
    await sleep(80);
    const btn = doc.querySelector('.hello-main209');
    if (btn) btn.click();
    await sleep(120);
    ok('N22 승인 1명(bookable=true) 이어도 보험 미계약(POLICY.insuranceActive=false) — 홈 CTA → #/consult · 예약 달력 0',
      window.location.hash === '#/consult' && !doc.getElementById('bookMcal'), window.location.hash);
    window.location.hash = '#/find';
    await sleep(120);
    const card = doc.querySelector('.tcard209[data-id="live-t-101"]');
    ok('N22b 찾기 카드 — 승인 선생님 실명(김O 선생님) + "활동 준비 중" · 예약 가능 칩 0 · 금액 0',
      !!card && /김O 선생님/.test(card.textContent) && /활동 준비 중/.test(card.textContent) && !/예약 가능/.test(card.textContent) && !/90,000원/.test(card.textContent),
      card ? card.textContent.replace(/\s+/g, ' ').slice(0, 120) : 'no card');
  }
  {
    /* N23 — jsdom: #/consult 입력 → 저장(state) · #/booking 2단계 입력 → 초안 저장 */
    const { window, doc } = openIndex('#/consult');
    await until(() => doc.querySelector('#inqOpen211'), 3000);
    doc.querySelector('#inqOpen211').click();
    await sleep(100);
    const nm = doc.querySelector('#inqName'), ph = doc.querySelector('#inqPhone'), bd = doc.querySelector('#inqBody');
    if (nm && ph && bd) {
      nm.value = '홍길동'; nm.dispatchEvent(new window.Event('input', { bubbles: true }));
      ph.value = '01012345678'; ph.dispatchEvent(new window.Event('input', { bubbles: true }));
      bd.value = '무릎 수술 후 회복 운동을 집에서 하고 싶어요. '.repeat(10); bd.dispatchEvent(new window.Event('input', { bubbles: true }));
    }
    await sleep(60);
    const savedC = JSON.parse(window.localStorage.getItem('ttokttok_v3_state_v1') || '{}').consult || {};
    ok('N23 상담 입력 → localStorage 저장(이름·번호·본문 유지 · 새로고침 복원 가능)',
      savedC.name === '홍길동' && savedC.phone === '010-1234-5678' && String(savedC.body || '').includes('무릎 수술 후'), [savedC.name, savedC.phone, String(savedC.body || '').length]);
    const { window: w2, doc: d2 } = openIndex('#/consult', { ttokttok_v3_state_v1: window.localStorage.getItem('ttokttok_v3_state_v1') });
    await until(() => d2.querySelector('#inqOpen211'), 3000);
    d2.querySelector('#inqOpen211').click();
    await sleep(100);
    const nm2 = d2.querySelector('#inqName');
    ok('N23b 상담 새로고침 복원 — 저장된 이름·본문이 입력칸에 그대로 남는다', !!nm2 && nm2.value === '홍길동', nm2 ? nm2.value : 'none');
  }

  console.log('\n===== v217 jsdom 결과: ' + pass + ' / ' + (pass + fails.length) + ' =====');
  if (fails.length) {
    console.log('FAIL:');
    fails.forEach((f) => console.log('  ✗ ' + f));
    process.exit(1);
  }
  console.log('전부 통과');
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
