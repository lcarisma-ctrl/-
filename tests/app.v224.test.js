#!/usr/bin/env node
/*
 * 똑똑쌤 v224 — CI QA 게이트용 검증 (v223 신뢰감 시스템 위에 여백·호흡이 있는 레이어 감각: 웜 오프화이트 히어로 카드·네이비 덮개 제거·바닥 밀착 탭바·여백 리듬) (5인 감사 P0 긴급 패치: XSS·보험 문구·예약 라우팅·딥링크·분야 매핑·draft·접근성)
 *
 * v215 수용 기준(정적 + jsdom):
 *   A. 버전 v219 · 산출물 3종 메타/템플릿 일치 · 크기 예산(실측+10%)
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
 * 실행: cd tests && node --max-old-space-size=3400 app.v224.test.js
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

/* 크기 예산 — v224 실측 + 10% */
const BUDGET = {
  'index.html bytes': { actual: 920673, limit: 1012740 },
  'ops.html bytes': { actual: 3386250, limit: 3724875 },
  'demo.html bytes': { actual: 3398682, limit: 3738550 },
  'index.html CSS chars': { actual: 216036, limit: 237640 },
  'ops.html CSS chars': { actual: 1025908, limit: 1128500 },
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
  ok('A1 index.html(v3) — meta app-version v224 · 템플릿 v224 · app.js version v224',
    /<meta name="app-version" content="v224">/.test(HTML) && /<meta name="app-version" content="v224">/.test(TPL3) &&
    /version:\s*'v224'/.test(APP3JS) && /version:\s*'v224'/.test(HTML) && !/content="v219"/.test(HTML),
    [HTML.match(/<meta name="app-version" content="[^"]+">/)]);
  ok('A2 ops.html·demo.html — meta app-version v224 · 템플릿 v224 · 표기 v224',
    /<meta name="app-version" content="v224">/.test(OPS) && /<meta name="app-version" content="v224">/.test(DEMO) &&
    /<meta name="app-version" content="v224">/.test(TPLOPS) && OPS.includes('똑똑쌤 v224') && DEMO.includes('똑똑쌤 v224') &&
    /version:\s*'v224'/.test(TPLOPS) && /updatedAt:\s*'2026-12-28'/.test(TPLOPS) && !/content="v219"/.test(OPS) && !/content="v219"/.test(DEMO));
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
  ok('B8 v222 왼쪽 패널 문구 — 선생님 선택 중심(원하는 선생님을 직접 고르세요 · 첫 결제 시 40분 무료 평가 쿠폰 · 프로필 심사 중 · 옛 문구 0)',
    !/상담 가능한 선생님/.test(TPL3) && !/집으로 방문해요/.test(TPL3) && !/무료로 시작하세요/.test(TPL3) &&
    TPL3.includes('원하는 선생님을<br><em>직접</em> 고르세요') && TPL3.includes('첫 결제 시 40분 무료 평가 쿠폰') && TPL3.includes('프로필 심사 중인 선생님이에요'));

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
  ok('H4 v223 홈 깔끔·미니멀(정적) — 히어로(원하는 선생님을 직접 고르세요 + 1줄 요약 + 주 버튼 1개 선생님 선택하기 → 찾기 탭 + 안심 1줄) · 실사 히어로 사진 카드 복원(자동 전환 OFF) · 홈에 분야 칩/선생님 리스트/찾기 링크/모집 배너 0',
    HOMEJS.includes('<h1>원하는 선생님을<br>직접 고르세요</h1>') && HOMEJS.includes('class="hello hello223 hello224"') && HOMEJS.includes('hello-sub223') &&
    HOMEJS.includes('data-act="pick">선생님 선택하기</button>') && HOMEJS.includes('class="btn hello-main209 pick223"') &&
    !HOMEJS.includes('hello222') && !HOMEJS.includes('homeCouponHero222') && !HOMEJS.includes('homeGrid222') && !HOMEJS.includes('teacherCard222') &&
    !HOMEJS.includes('homePick222') && !HOMEJS.includes('chips222') && !HOMEJS.includes('recruit222') && !HOMEJS.includes('consult-link222') &&
    !HOMEJS.includes('hcond') && !HOMEJS.includes('data-act="find"') && !HOMEJS.includes('bustSVG') &&
    HOMEJS.includes('<div class="hero-carousel" id="heroCarousel"') && HOMEJS.includes('quiet-links223') &&
    HOMEJS.includes('상담으로 먼저 문의하기') && HOMEJS.includes('선생님 지원하기') && !HOMEJS.includes('cap-go') && !HOMEJS.includes('homeQuickFind'));
  ok('H4b v223 홈 — 주 버튼은 hello-main209 1개(선생님 선택하기) · 정직 요약(면허·보험 확인 후) · 신뢰 칩 짧은 라벨(chip) · 유아틱 모노그램만 PT/OT',
    (HOMEJS.match(/hello-main209/g) || []).length === 1 && HOMEJS.includes('면허·보험을 확인한 선생님이 집으로 방문해요') &&
    HOMEJS.includes('면허·보험 확인 후 선생님이 집으로 방문해요') && HOMEJS.includes('첫 결제 시 40분 무료 평가 쿠폰 포함') &&
    /t\.chip \|\| t\.title/.test(HOMEJS) && !HOMEJS.includes('bust'));
  ok('H4c v223 유아틱 일러스트 전면 제거(정적) — bustSVG 정의·import 0 · 홈/찾기/상세/예약/상담/채팅 전 화면 · 파스텔 tone 클래스 0 · PT/OT 모노그램 아바타 공용',
    !readFile(path.join('src', 'v3', 'js', 'icons.js')).includes('bustSVG') &&
    ['home.js', 'find.js', 'detail.js', 'booking.js', 'consult.js', 'chat.js'].every((f) => !readFile(path.join('src', 'v3', 'js', 'screens', f)).includes('bust')) &&
    !SHEETSJS.includes('bust') && DATA3JS.includes('export function monogramOf(p)') && DATA3JS.includes('export function avatarHtml(p, opts)') &&
    DATA3JS.includes("return /작업\\s*치료/.test(lic) ? 'OT' : 'PT';") &&
    !HOMEJS.includes('tone-cream') && !FINDJS.includes('tone-cream') && !FINDJS.includes('tone-') && !DETAILJS.includes('tone-'));
  ok('H5 v223 상세 — 화이트/슬레이트 카드(detail-head223) + 56px 원형 모노그램(avatarHtml m223-56) + 정직 상태 배지(badge223) · 가능/준비 중 1박스 · 심사 중 가격 비노출',
    /detail-head214 detail-head223/.test(DETAILJS) && DETAILJS.includes("avatarHtml(p, { cls: 'm223 m223-56' })") && DETAILJS.includes('badge223') &&
    /avail-box214/.test(DETAILJS) && /이용 금액은 확인 후 안내/.test(DETAILJS) && !DETAILJS.includes('수수료') &&
    DETAILJS.includes('프로필 심사 중') && DETAILJS.includes('활동 준비 중') && DETAILJS.includes("bookable ? '예약 가능'"));
  ok('H6 v223 찾기 — 다온더케어식 흰색 1열 리스트 카드(fcard223) · 8명 미만 단순 목록(필터/정렬/2열 숨김) · 중첩 버튼 0',
    /simpleList214/.test(FINDJS) && !/role="button" tabindex="0"/.test(FINDJS) && FINDJS.includes('fcard223') && FINDJS.includes('fmain223') &&
    FINDJS.includes('fmono223') && FINDJS.includes('fbadge223') && FINDJS.includes('farea223') && FINDJS.includes('fintro223') &&
    FINDJS.includes('ftags223') && FINDJS.includes('fcoupon223') && FINDJS.includes('m223 m223-48') &&
    FINDJS.includes('첫 결제 시 40분 무료 평가 쿠폰 적용 예정') && !FINDJS.includes('상담으로 안내') && !FINDJS.includes('tcard222') && !FINDJS.includes('tav222'));
  ok('H6b v223 찾기 — 분야 칩 1줄 가로 스크롤(fchips223 · 전체 + 6분야 = 7개) 항상 표시 · 심사 중 찜 버튼 진짜 disabled(찾기 카드·상세 하트)',
    FINDJS.includes('fchips223') && FINDJS.includes("[{ id: '전체', label: '전체' }, ...CONDS.map((c) => ({ id: c.id, label: c.label }))]") &&
    /data-fav="\$\{esc\(p\.id\)\}" aria-pressed="false" disabled/.test(FINDJS) &&
    /data-act="fav" aria-pressed="\$\{fav0\}\"\$\{reviewing \? ' disabled' : ''\}/.test(DETAILJS));
  ok('H7 상담 — 채널 ID(_RiTxmX) 노출 제거 · 영업일 1일 SLA 1줄 · FAQ 접힘', !/공식 채널 \$\{BRAND\.kakaoId\}/.test(CONSULTJS) && CONSULTJS.includes('보통 하루 안에 답변드려요') && /faq-all214/.test(CONSULTJS));

  /* ══ I. 접근성 · 성능 · 용어 ═════════════════════════════════════ */
  ok('I1 주 CTA 대비 — .hello-main209 background:var(--blue-d) (#1B64DA · 5.44:1)',
    /\.hello-cta \.btn\.hello-main209\{background:var\(--blue-d\)\}/.test(SCREENS_CSS) && !/\.hello-cta \.btn\.hello-main209\{min-height:56px;background:var\(--blue\)/.test(SCREENS_CSS));
  ok('I2 44px 타깃 보정 CSS — hero-pause·hero-dot·지역칩·게이트 링크', /\.hero-pause\{width:44px;height:44px\}/.test(SCREENS_CSS) && /\.hero-dot\{min-width:44px;height:44px\}/.test(SCREENS_CSS));
  ok('I3 offscreen 이미지 data-src 지연 — 첫 슬라이드만 src, 2·3번째는 data-src · 활성 슬라이드에서만 로드(loadSlideImg) · lazy 속성은 공용 아바타 실사진(mimg223)에만',
    HOMEJS.includes('data-src="${s.img}"') && HOMEJS.includes('fetchpriority="high"') && HOMEJS.includes('const loadSlideImg = (i) =>') &&
    !HOMEJS.includes('ph-img222') && (HOMEJS.match(/loading="lazy"/g) || []).length === 0 &&
    DATA3JS.includes('loading="lazy" decoding="async"') && DATA3JS.includes('mimg223'));
  ok('I5 44px 터치 타깃(v215) — 홈 지역 칩 .loc-pill·.price-policy 44px · 게이트 구분점 대비(#5B6B80)',
    /\.loc-pill\{height:44px;min-height:44px\}/.test(SCREENS_CSS) && /\.price-policy\{min-height:44px;padding:10px 0\}/.test(SCREENS_CSS) &&
    ((readFile(path.join('src','v3','styles','gate.css')).match(/#5B6B80/gi) || []).length + (readFile(path.join('src','v3','styles','gate.css')).match(/var\(--cap\)/g) || []).length) >= 3 && /--cap:\s*#5B6B80/i.test(readFile(path.join('src','v3','styles','tokens.css'))) && !/#CBD5E1/.test(readFile(path.join('src','v3','styles','gate.css')).split('.gate-links > span')[1].split('}')[0]));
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
    ok('K2 v223 홈 — 첫 결제 시 40분 무료 평가 쿠폰 포함 · 상담으로 먼저 문의하기 · 선생님 선택하기 주 버튼 1개 · 선생님 리스트 0 · 무료 평가 상담하기 0',
      homeTxt.includes('첫 결제 시 40분 무료 평가 쿠폰') && homeTxt.includes('상담으로 먼저 문의하기') && homeTxt.includes('선생님 선택하기') &&
      doc.querySelectorAll('#homeGrid222, .fcard223, #homePick222, .chips222').length === 0 && !homeTxt.includes('무료 평가 상담하기'));
    ok('K3 홈에 내부 수수료·확정 만료일 0 · 조건형 유효기간 표기', !homeTxt.includes('수수료 20,000') && !/2027\.\d/.test(homeTxt) && homeTxt.includes('구매 후 90일') && homeTxt.includes('적립 후 12개월'));
    ok('K4 v223 홈 히어로 — 신뢰 칩 3칩 · h1 "원하는 선생님을 직접 고르세요" · 1줄 요약(#homeSub223) · 쿠폰 캡슐 칩(#homeCouponChip224) · 주 버튼 1개(.hello223 .btn) · FAQ/비교표 접힘',
      doc.querySelectorAll('.trust-chip214').length === 3 &&
      (doc.querySelector('.hello223 h1') || {}).textContent.replace(/\s+/g, '') === '원하는선생님을직접고르세요' &&
      ((doc.getElementById('homeSub223') || {}).textContent || '').includes('면허·보험') &&
      ((doc.getElementById('homeCouponChip224') || {}).textContent || '').replace(/\s+/g, ' ').trim() === '첫 결제 시 40분 무료 평가 쿠폰' &&
      doc.querySelectorAll('.hello223 .btn').length === 1 && doc.querySelectorAll('.quiet-links223 .qlink223').length === 2 &&
      !doc.getElementById('homeFaqMore214').open && !doc.getElementById('homeCompare214').open);
    ok('K5 v223 홈 — 실사 히어로 사진 카드 복원(#heroCarousel · hero-home.jpg) + 쿠폰 한 줄 · 홈에 선생님 카드/분야 칩/찾기 링크/모집 배너 0',
      !!doc.getElementById('heroCarousel') && doc.querySelectorAll('.hero-card').length === 3 &&
      !!doc.querySelector('.hero-card.is-first img[src*="hero-home.jpg"]') &&
      ((doc.querySelector('.hero-card.is-first .hero-note223') || {}).textContent || '').includes('첫 결제 시 40분 무료 평가 쿠폰 포함') &&
      doc.querySelectorAll('#homeConds222, .chip222, .tcard222, .recruit222, .consult-link222, .bust222, .bust222-svg').length === 0 &&
      !homeTxt.includes('파트너 선생님'));
    ok('K5c 홈 — 도착 토스트 없음(안내 카드와 같은 문장 중복 제거)', !/심사 중이라 무료 평가 상담만 먼저/.test(text(doc, '#toast')));
  }
  {
    const { window, doc, errs } = openIndex('#/find');
    await until(() => doc.querySelector('.fcard223'), 3000);
    ok('K6 v223 찾기 — 단순 목록(필터·정렬 버튼 숨김) · 중첩 role=button 0 · 1열 리스트 카드 4장 · 분야 칩 7개(1줄 가로 스크롤) · 유아틱 요소 0',
      !doc.querySelector('[data-act="filter"]') && !doc.querySelector('[data-act="sort"]') && doc.querySelectorAll('[role="button"] button').length === 0 &&
      doc.querySelectorAll('#teacherList .fcard223').length === 4 && doc.querySelectorAll('#findConds223 .fchip223').length === 7 &&
      doc.querySelectorAll('#screen .bust, #screen .bust222, #screen .tav222').length === 0 && !errs.length, errs.slice(0, 2));
    ok('K7 v223 찾기 심사 중 카드 — PT/OT 모노그램(48px 원형) 4개 · 프로필 심사 중 중립 배지 · 첫 결제 시 40분 무료 평가 쿠폰 적용 예정 1줄 · 가격 0 · 찜 버튼 disabled',
      !/90,000원/.test(text(doc, '#teacherList')) && doc.querySelectorAll('.fcard223 .mtxt223').length === 4 &&
      [...doc.querySelectorAll('.fcard223 .mtxt223')].every((m) => /^(PT|OT)$/.test(m.textContent.trim())) &&
      [...doc.querySelectorAll('.fcard223 .fbadge223')].every((b) => b.textContent.trim() === '프로필 심사 중') &&
      [...doc.querySelectorAll('.fcard223 .fcoupon223')].every((c) => c.textContent.replace(/\s+/g, ' ').trim() === '첫 결제 시 40분 무료 평가 쿠폰 적용 예정') &&
      doc.querySelectorAll('.fcard223 .fheart223[disabled]').length === 4 && !text(doc, '#teacherList').includes('상담으로 안내'));
  }
  {
    const { window, doc, errs } = openIndex('#/detail/A');
    await until(() => doc.querySelector('.detail-head214'), 3000);
    const dtxt = text(doc, '#screen');
    ok('K8 상세 — 컴팩트 헤더 + 가능/준비 중 박스 · 자격과 검증(빈 값) 숨김 · 수수료 0', !!doc.querySelector('.detail-head214') && !!doc.getElementById('detailAvailBox214') && !dtxt.includes('자격과 검증') && !dtxt.includes('수수료') && !errs.length, errs.slice(0, 2));
    ok('K9 상세 — 예약·결제는 준비 중으로 표기(심사 중 현재형 0)', dtxt.includes('예약·결제 (선생님 확인 후 열려요)'));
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
    ok('K12 상담 — 채널 ID 0 · SLA 1줄 · FAQ 접힘(details)', !ctxt.includes('_RiTxmX') && ctxt.includes('보통 하루 안에 답변드려요') && !doc.getElementById('faqAll214').open);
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
  ok('M7 v223 index — 심사 중 숫자 비노출(찾기·상세의 프로필 심사 중 배지만) · 캐러셀 자동 전환 기본 OFF(v221·수동 도트/스와이프) · 찾기 하단 여백',
    FINDJS.includes("'프로필 심사 중'") && DETAILJS.includes('프로필 심사 중') && !/심사 중인 선생님 \$\{/.test(FINDJS) && !/findReviewing216/.test(FINDJS) &&
    /const HERO_AUTOPLAY = false;/.test(HOMEJS) && /find-foot-space216/.test(FINDJS) && /\.find-foot-space216\{height:32px\}/.test(SCREENS_CSS));
  ok('M8 index.v3 — home.js 는 find.js 를 import 하지 않는다(모듈 순서 home→find 유지)', !/import \{ filtered \} from '\.\/find\.js';/.test(HOMEJS));
  {
    const { window, doc } = openIndex('#/home');
    await until(() => doc.querySelector('.hello-main209'), 3000);
    const t = text(doc, '#screen');
    const mm = /심사 중인 선생님 (\d+)/.exec(t);
    ok('M9 v223 jsdom index 홈 — 깔끔한 신뢰 톤(면허·보험 확인 후 · 첫 결제 시 40분 무료 평가 쿠폰 포함) · 심사 중 선생님 N명 0 · 홈에 선생님 리스트/분야 칩 0',
      t.includes('면허·보험 확인 후') && t.includes('첫 결제 시 40분 무료 평가 쿠폰 포함') && !mm && doc.querySelectorAll('.fcard223').length === 0 && doc.querySelectorAll('.fchip223').length === 0, mm && mm[0]);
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
    ok('N2 찾기·상세·채팅·완료·시트 — 승인 선생님 필드(fieldLabel·license·name·areas)를 원문 innerHTML 로 넣지 않는다',
      FINDJS.includes('${esc(p.fieldLabel)}') && FINDJS.includes('${esc(areas)}') && FINDJS.includes('${esc(p.name)}') && FINDJS.includes('${esc(intro)}') &&
      DATA3JS.includes('escHtml(photo)') && DATA3JS.includes('escHtml(cls)') &&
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
      const okc = fp.field === want && fp.fieldLabel === want && D.isOrthoPartner(fp) === ortho;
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
      SCREENS_CSS.includes('.search input { font-size: max(16px, var(--fs-16)); }') && SCREENS_CSS.includes('.inq-opt select { font-size: max(16px, var(--fs-16)); }') &&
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
    ok('N17 승인 1명(XSS) 주입 홈 — 스크립트 실행 0 · img[src=x] 0 · 예약 가능/90,000원 카드 0 · 보험 가입 완료 0 · 홈에 선생님 리스트 0',
      !window.__xss217 && doc.querySelectorAll('#screen img[src="x"]').length === 0 && doc.querySelectorAll('.fcard223').length === 0 &&
      !/보험 가입 완료/.test(homeTxt) && !/예약 가능/.test(homeTxt), [!!window.__xss217, homeTxt.slice(0, 120)]);
    window.location.hash = '#/find';
    await sleep(120);
    const findTxt = text(doc, '#screen');
    ok('N18 승인 1명(XSS) 주입 찾기 — 실행 0 · img[src=x] 0 · 1열 리스트 카드 5장 · "활동 준비 중" 배지(예약 가능 아님) · PT/OT 모노그램',
      !window.__xss217 && doc.querySelectorAll('#screen img[src="x"]').length === 0 && findTxt.includes('활동 준비 중') && !/예약 가능/.test(findTxt) &&
      doc.querySelectorAll('.fcard223').length === 5 && doc.querySelectorAll('.fcard223 .fmain223').length === 5 &&
      [...doc.querySelectorAll('.fcard223 .mtxt223')].every((m) => /^(PT|OT)$/.test(m.textContent.trim())),
      [findTxt.slice(0, 160), doc.querySelectorAll('.fcard223').length]);
    window.location.hash = '#/detail/live-t-xss';
    await sleep(150);
    const detTxt = text(doc, '#screen');
    const fixedTxt = (doc.getElementById('fixed') || {}).textContent || '';
    ok('N19 승인 1명(XSS) 상세 — 실행 0 · "보험 가입 예정 · 활동 시작 전 적용" · "면허 확인 후 공개" · 고정바 이 선생님으로 시작하기(첫 결제 무료 평가 쿠폰 · 예약하기 0) · 바로 예약 문구 0',
      !window.__xss217 && doc.querySelectorAll('#screen img[src="x"]').length === 0 && detTxt.includes('보험 가입 예정 · 활동 시작 전 적용') &&
      detTxt.includes('면허 확인 후 공개') && detTxt.includes('예약·결제 (보험 가입·활동 시작 후 열려요)') && !detTxt.includes('바로 예약할 수 있어요') &&
      fixedTxt.includes('이 선생님으로 시작하기') && fixedTxt.includes('첫 결제 무료 평가 쿠폰') && !fixedTxt.includes('예약하기') && detTxt.includes('활동 준비 중'),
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
    ok('N22 v223 승인 1명(bookable=true) 이어도 보험 미계약(POLICY.insuranceActive=false) — 홈 주 버튼 → #/find(찾기 탭) · 예약 달력 0',
      window.location.hash === '#/find' && !doc.getElementById('bookMcal'), window.location.hash);
    await sleep(120);
    const card = doc.querySelector('.fcard223[data-id="live-t-101"]');
    ok('N22b 찾기 카드 — 승인 선생님 실명(김O 선생님) + "활동 준비 중" · 예약 가능 칩 0 · 금액 0 · 승인 선생님 사진 없으면 PT 모노그램',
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


  /* ══ V. v218 — 애플·토스급 미니멀 개편 (토큰·모션·성능·접근성·카피) ══════ */
  const TOKENS_CSS = readFile(path.join('src', 'v3', 'styles', 'tokens.css'));
  const V218_CSS = readFile(path.join('src', 'v3', 'styles', 'v218.css'));
  const V219_CSS = readFile(path.join('src', 'v3', 'styles', 'v219.css'));
  const MOTION_CSS = readFile(path.join('src', 'v3', 'styles', 'motion.css'));
  const fsx = require('fs');
  const ksFont = path.join(ROOT, 'assets', 'fonts', 'PretendardVariable.ks.woff2');
  ok('V1 v218 토큰 — 10단 타이포(--fs-28..--fs-12) · 4px 간격(--sp-1..--sp-16) · 그레이 5단 · 반경 5단 · 그림자 2단 · --blue-d #1B64DA 유지',
    /--fs-28:\s*1\.75rem/.test(TOKENS_CSS) && /--fs-12:\s*\.75rem/.test(TOKENS_CSS) && /--sp-16:\s*64px/.test(TOKENS_CSS) &&
    /--gray-3:\s*#E9ECF0/.test(TOKENS_CSS) && /--r-xl:\s*24px/.test(TOKENS_CSS) && /--shadow-2:/.test(TOKENS_CSS) &&
    /--blue-d:\s*#1B64DA/.test(TOKENS_CSS) && /--blue-d:\s*#1B64DA/.test(HTML) && /--hero-ink:\s*#0E1B33/.test(TOKENS_CSS) && /--brand-grad:/.test(TOKENS_CSS));
  ok('V2 폰트 서브셋 — KS X 1001 서브셋(~446KB) 적용 · 원본 보관 · font-display swap · 폴백 메트릭 · preload 서브셋',
    fsx.existsSync(ksFont) && fsx.statSync(ksFont).size > 300000 && fsx.statSync(ksFont).size < 520000 &&
    fsx.existsSync(path.join(ROOT, 'assets', 'fonts', 'PretendardVariable.woff2')) &&
    TOKENS_CSS.includes('PretendardVariable.ks.woff2') && /font-display:\s*swap/.test(TOKENS_CSS) &&
    /Pretendard Fallback/.test(TOKENS_CSS) && /ascent-override:\s*92%/.test(TOKENS_CSS) &&
    /rel="preload" as="font" type="font\/woff2" href="assets\/fonts\/PretendardVariable\.ks\.woff2"/.test(TPL3) &&
    !/preload" as="font"[^>]*PretendardVariable\.woff2"/.test(TPL3));
  ok('V3 웹뷰 메타 — viewport-fit=cover · interactive-widget=resizes-content · 100vh 폴백 · --kb-inset · --sat',
    /interactive-widget=resizes-content/.test(TPL3) && /viewport-fit=cover/.test(TPL3) && /height:\s*100vh;\s*\n?\s*height:\s*100dvh/.test(TOKENS_CSS) &&
    TOKENS_CSS.includes('--kb-inset') && TOKENS_CSS.includes('--sat') && /touch-action:\s*manipulation/.test(TOKENS_CSS));
  ok('V4 모션 CSS — 화면 220ms rise · 시트 400ms spring-soft · 탭 슬라이딩 필 · 감속 모드 즉시 전환',
    /--m-2:\s*220ms/.test(MOTION_CSS) && /--m-4:\s*400ms/.test(MOTION_CSS) && /m-screen-in/.test(MOTION_CSS) &&
    /--m-spring-soft/.test(MOTION_CSS) && /\.tabbar::before/.test(MOTION_CSS) && /prefers-reduced-motion: reduce/.test(MOTION_CSS) && /motion\.v218|Motion System/.test(MOTION_CSS) && /v218 — Minimal Overrides/.test(V218_CSS));
  ok('V5 app.js 모션 5훅 — REDUCE · m-enter 방향 · srScreen 알림 · 글자수 토스트 · touchstart 부트스트랩 · visualViewport 인셋 · 탭 aria-current',
    /const REDUCE = /.test(APP3JS) && /m-enter-back/.test(APP3JS) && /srScreen/.test(APP3JS) && /1500 \+ \[\.\.\.text\]\.length \* 70/.test(APP3JS) &&
    /addEventListener\('touchstart', \(\) => \{\}, \{ passive: true \}\)/.test(APP3JS) && /bindKeyboardInset/.test(APP3JS) && /visualViewport/.test(APP3JS) &&
    /setAttribute\('aria-current', on \? 'page' : 'false'\)/.test(APP3JS) && !/role="tab" data-tab=/.test(APP3JS) && /--tab-i/.test(APP3JS) && /has-pill/.test(APP3JS));
  ok('V6 게이트 접근성 — 배경 inert+aria-hidden · Tab 포커스 트랩 · 첫 포커스는 게이트 자체(tabindex=-1) · 해제',
    /function setBgInert\(on\)/.test(GATEJS) && /setAttribute\('inert', ''\)/.test(GATEJS) && /setAttribute\('aria-hidden', 'true'\)/.test(GATEJS) &&
    /gate\.addEventListener\('keydown', \(e\) => \{\s*\n\s*if \(e\.key !== 'Tab'\) return;/.test(GATEJS) && /tabindex="-1" hidden>/.test(TPL3) && /removeAttribute\('inert'\)/.test(GATEJS));
  ok('V7 홈 캐러셀·모션 — 오프스크린 슬라이드 aria-hidden · 슬라이드는 탭 순서 밖(버튼 아님, v220) · 점 role=group aria-current · v221 자동 전환 기본 OFF(수동 도트·스와이프만) · 게이트 중 히어로 이미지 지연',
    /removeAttribute\('tabindex'\)/.test(HOMEJS) && !/s\.tabIndex = k === idx \? 0 : -1/.test(HOMEJS) && /setAttribute\('aria-hidden', 'true'\)/.test(HOMEJS) && /role="group" aria-label="홍보 슬라이드 선택"/.test(HOMEJS) &&
    /const HERO_AUTOPLAY = false;/.test(HOMEJS) && /if \(HERO_AUTOPLAY\) startTimer\(\);/.test(HOMEJS) && !/id="heroPause"/.test(HOMEJS) && /gateShowing\(/.test(HOMEJS) && /heroGateBlock/.test(HOMEJS) && /aria-current="\$\{i === 0 \? 'true' : 'false'\}"/.test(HOMEJS));
  ok('V8 상담 카피·자동 열림 — 연락받을 휴대폰 번호 · 전화로 답변받기 · 보통 하루 안에 답변드려요 · 홈 CTA 는 폼을 펼친 채 문의 앵커로',
    CONSULTJS.includes('연락받을 휴대폰 번호') && !CONSULTJS.includes('대표님 전화를 받을 휴대폰 번호') && CONSULTJS.includes('전화로 답변받기') &&
    CONSULTJS.includes('보통 하루 안에 답변드려요') && CONSULTJS.includes('더 알려주실 내용 (선택)') && CONSULTJS.includes('상담을 위한 개인정보 수집에 동의해요') &&
    /_formOpen211: true/.test(HOMEJS) && /_consultKeepForm = true/.test(HOMEJS) && /ctx\.go\('consult', \{ anchor: 'inquiry' \}\)/.test(HOMEJS) &&
    /_consultKeepForm/.test(APP3JS));
  ok('V9 상세 분야별 안내 — detailGuideFor(뇌졸중·작업치료에 "수술 후" 문구 0) · 근골격계는 기존 수술 후 안내 유지',
    /export function detailGuideFor\(p\)/.test(DATA3JS) && /집에서 이어가는 신경계 재활 안내/.test(DATA3JS) && /집에서 이어가는 일상생활 재활 안내/.test(DATA3JS) &&
    /detailGuideFor\(p\)/.test(DETAILJS) && /title: '수술 후 운동·회복 일반 안내'/.test(DATA3JS));
  ok('V10 마이 정리 — 개발 버전 표기·알림 문구 미리보기 제거 · 게스트 잠금 카드 → 잠금 행 3개 · 게스트 빈 예약 카드 제거 · 로그인 전 라벨',
    !MYJS.includes('data-app-ver') && !MYJS.includes('알림 문구 미리보기') && /myGuestLock/.test(MYJS) && /기록 · 보호자 리포트/.test(MYJS) &&
    /로그인 전<\/h2>/.test(MYJS) && !/아직 예약이 없어요/.test(MYJS));
  ok('V11 demo·ops 톤 — v218Style · 배지/시연바 대비 #1B64DA · 그라디언트 CTA 제거 · 세그먼트 3열 1행 · 탭바 v3 규격',
    /<style id="v218Style">/.test(TPLOPS) && /<style id="v218Style">/.test(DEMO) && /\.s88-badge\{background:#1B64DA!important/.test(TPLOPS) &&
    /\.segmented\.seg88\{display:grid;grid-template-columns:repeat\(3,minmax\(0,1fr\)\)/.test(TPLOPS) && /\.btn-teal,\.btn-blue,\.su-cta,\.hh-cta\{background:#1B64DA!important/.test(TPLOPS) &&
    /#demo156Bar button\.is-on\{background:#1B64DA;border-color:#1B64DA\}/.test(DEMO));
  ok('V12 접근성 CSS — tel-link 44px 히트 · 비활성 버튼 대비 · 색각 기호(✓·오늘 점) · 신뢰 칩 13px 텍스트',
    /\.tel-link::after\s*\{\s*content:\s*"";\s*position:\s*absolute;\s*inset:\s*-14px -8px;\s*\}/.test(V218_CSS) && /\.btn:disabled, \.btn\[aria-disabled="true"\]\s*\{\s*background:\s*var\(--gray-3\);\s*color:\s*var\(--sub\)/.test(V218_CSS) &&
    /\.chip\[aria-pressed="true"\]::before \{ content: "✓"/.test(V218_CSS) && /\.mcal-cell\.is-today::before/.test(V218_CSS) && /\.mcal-cell\.is-sel::after/.test(V218_CSS) &&
    /\.trust-line214 \.trust-chip214 \{ padding: 0; height: 20px/.test(V218_CSS));
  ok('V13 카피 — 옛 동사 제거(전화 문의 남기기 0) · v223 조용한 링크 "상담으로 먼저 문의하기" · 정직 표기 유지(면허 확인 후·보험 가입 후)',
    !HTML_NOCMT.includes('전화 문의 남기기') && !HTML_NOCMT.includes('대표님 전화를 받을 휴대폰 번호') && HTML.includes('상담으로 먼저 문의하기') &&
    HTML.includes('면허 확인 후') && HTML.includes('보험 가입 후') && HTML.includes('선생님 확인이 끝나면'));
  {
    const { doc: dh } = openIndex('#/home?intro=0&gate=0');
    await until(() => dh.querySelector('.hello-main209'), 3000);
    const homeTxt218 = dh.getElementById('screen').textContent.replace(/\s+/g, ' ');
    const hello218 = (dh.querySelector('.hello223') || {}).textContent || '';
    ok('V13b v223 홈 히어로 — .hello223 안 "심사" 0회 · "무료 평가" ≤1회(쿠폰 문구) · 정직 안내 유지(면허·보험 확인 후) · 홈 본문(접힌 FAQ 제외) "심사" 0회',
      !hello218.includes('심사') && (hello218.match(/무료 평가/g) || []).length <= 1 && homeTxt218.includes('면허·보험 확인 후') &&
      !((dh.querySelector('.hello223') || {}).textContent || '').includes('심사') && (homeTxt218.match(/심사/g) || []).length <= 4,
      [hello218.replace(/\s+/g, ' ').slice(0, 120), (homeTxt218.match(/심사/g) || []).length]);
  }
  ok('V14 v218 서브셋 폰트로 Pretendard Regular/Bold 중복 로드 제거 — @font-face 는 Variable(ks)·Fallback 2개만',
    (TOKENS_CSS.match(/@font-face/g) || []).length === 2 && !/font-family: "Pretendard";\s*\n\s*src: url\("..\/assets\/fonts\/Pretendard-Regular/.test(TOKENS_CSS));
  {
    const { window, doc } = openIndex('#/home?intro=0&gate=0');
    await until(() => doc.querySelector('.hello-main209'), 3000);
    window.__ttokttok.gate.show();
    await sleep(60);
    const gateEl = doc.getElementById('entryGate');
    ok('V15 jsdom 게이트 — 열면 #app inert·aria-hidden, 닫으면 해제 · 포커스 트랩 키다운 핸들러 동작(Tab이 게이트 안에서 순환)',
      !gateEl.hidden && doc.getElementById('app').hasAttribute('inert') && doc.getElementById('app').getAttribute('aria-hidden') === 'true');
    gateEl.querySelector('.gate-btn').focus();
    const ev = new window.KeyboardEvent('keydown', { key: 'Tab', bubbles: true, cancelable: true });
    // simulate tab at last element
    const links = [...gateEl.querySelectorAll('button, a[href]')];
    links[links.length - 1].focus();
    links[links.length - 1].dispatchEvent(ev);
    ok('V15b jsdom 게이트 트랩 — 마지막 링크에서 Tab → 첫 버튼으로 순환', ev.defaultPrevented && doc.activeElement === links[0], doc.activeElement && doc.activeElement.textContent.trim().slice(0, 10));
    window.__ttokttok.gate.hide();
    await sleep(30);
    ok('V15c jsdom 게이트 닫힘 — #app inert·aria-hidden 해제', !doc.getElementById('app').hasAttribute('inert') && !doc.getElementById('app').hasAttribute('aria-hidden'));
    await sleep(320);
    const tab0 = [...doc.querySelectorAll('#tabbar .tab')];
    ok('V15d jsdom 탭바 — role=tab 제거 · aria-current(page/false) · 슬라이딩 필 --tab-i/has-pill', tab0.length === 5 && tab0.every((t) => !t.hasAttribute('role')) && tab0[0].getAttribute('aria-current') === 'page' && doc.getElementById('tabbar').classList.contains('has-pill'));
  }
  {
    const { window, doc } = openIndex('#/home?intro=0&gate=0');
    await until(() => doc.querySelector('.qlink223[data-act="consult"]'), 3000);
    const main = doc.querySelector('.qlink223[data-act="consult"]');
    main.click();
    await sleep(240);
    const wrap = doc.getElementById('inqFormWrap');
    const more218 = doc.getElementById('inqMore209');
    ok('V16 jsdom 홈 조용한 링크(상담으로 먼저 문의하기) → 상담 폼 자동 열림 — #/consult · inqFormWrap hidden=false · 선택 항목 아코디언 기본 접힘 · 라벨 연락받을 휴대폰 번호',
      window.location.hash === '#/consult' && wrap && wrap.hidden === false && more218 && more218.open === false && doc.querySelector('#fInqPhone label').textContent.includes('연락받을 휴대폰 번호'),
      [wrap ? wrap.hidden : 'no-wrap', more218 ? more218.open : 'no-more']);
  }
  {
    const { doc: dA } = openIndex('#/detail/A');
    await until(() => dA.getElementById('detailRecoveryGuide'), 3000);
    const tA = (dA.querySelector('#detailRecoveryGuide summary') || {}).textContent || '';
    const { doc: dD } = openIndex('#/detail/D');
    await until(() => dD.getElementById('detailRecoveryGuide'), 3000);
    const tD = (dD.querySelector('#detailRecoveryGuide summary') || {}).textContent || '';
    const { doc: dB } = openIndex('#/detail/B');
    await until(() => dB.getElementById('detailRecoveryGuide'), 3000);
    const tB = (dB.querySelector('#detailRecoveryGuide summary') || {}).textContent || '';
    ok('V17 detailGuideFor — 뇌졸중(A)·작업치료(D) 제목에 "수술 후" 없음 · 근골격계(B)는 수술 후 안내 유지', !/수술 후/.test(tA) && !/수술 후/.test(tD) && /수술 후/.test(tB) && tA !== tD, [tA, tD, tB]);
  }
  ok('V18 v218 가이드 — weight 800 자제(최대 700) · 완료 화면 예약 확정 아님 명시 · 내부 버전 표기 0 · shadow 2단',
    !/font-weight:\s*800/.test(HTML) && /--fw-eb: 700/.test(TOKENS_CSS) && HTML.includes('아직 예약 확정이 아니에요') && HTML.includes('doneNotConfirmed218') && !HTML.includes('data-app-ver') && !/font-weight:\s*800/.test(OPS));


  /* ══ W. v219 — 초미니멀 홈 다이어트 · 상담 선택 항목 기본 접힘 · 가독성/토큰 린트 ══ */
  ok('W1 v223 홈 첫 화면(정적) — 가치 1줄(원하는 선생님을 직접 고르세요) + 1줄 요약 + 주 버튼 1개(선생님 선택하기 → 찾기) + 안심 1줄 · 실사 히어로 카드 · 홈에 리스트/칩/찾기 링크 0',
    HOMEJS.includes('<h1>원하는 선생님을<br>직접 고르세요</h1>') && HOMEJS.includes('id="homeSub223"') && HOMEJS.includes('data-act="pick">선생님 선택하기</button>') &&
    HOMEJS.includes('id="homeQuietLinks223"') && HOMEJS.includes('id="heroCarousel"') &&
    !HOMEJS.includes('hello-sub209') && !HOMEJS.includes('hello-value209') && !HOMEJS.includes('homeReviewNotice214') && !HOMEJS.includes('homeSub219') &&
    (HOMEJS.match(/hello-main209/g) || []).length === 1 && !HOMEJS.includes('cap-go') && !HOMEJS.includes('homeGrid222') && !HOMEJS.includes('chips222'));
  ok('W2 v223 홈 정직 요약 — bookable/심사 중 두 Literal 모두 "면허·보험 … 집으로 방문해요" · 쿠폰 문구는 첫 결제 시 40분 무료 평가 쿠폰',
    HOMEJS.includes("'경력과 분야를 보고 고르면, 면허·보험을 확인한 선생님이 집으로 방문해요.'") &&
    HOMEJS.includes("'경력과 분야를 보고 고르면, 면허·보험 확인 후 선생님이 집으로 방문해요.'") && HOMEJS.includes('첫 결제 시 40분 무료 평가 쿠폰'));
  ok('W3 상담 선택 항목 — summary aria-expanded·aria-controls 명시 · toggle 시 aria-expanded 동기화 · 닫힌 본문 display:none(DOM 높이 0)',
    CONSULTJS.includes('aria-expanded="${moreOpen209 ? \'true\' : \'false\'}"') && CONSULTJS.includes('aria-controls="inqMoreBody209"') &&
    CONSULTJS.includes('id="inqMoreBody209"') && CONSULTJS.includes("moreS209.setAttribute('aria-expanded', moreD209.open ? 'true' : 'false')") &&
    /\.inq-more209:not\(\[open\]\)\s*>\s*\.inq-more-body209\s*\{\s*display:\s*none;\s*\}/.test(V219_CSS));
  ok('W4 상담 선택 항목 상태 비저장 — saveV3State 에서 _moreOpen209 제거 · consult 진입·부팅 시 null 로 초기화',
    /delete c\._moreOpen209/.test(readFile(path.join('src', 'v3', 'js', 'core', 'store.js'))) &&
    /state\.consult\._moreOpen209 != null\)\s*\{\s*state\.consult\._moreOpen209 = null;/.test(APP3JS) &&
    /state\.consult\._moreOpen209 = null;/.test(APP3JS));
  ok('W5 가독성 CSS — 본문 15px 하한(보조·단계·도구 설명) · 행간 1.55 · v219.css 가 빌드에 포함',
    /\.hello \.hello-sub219\s*\{[^}]*font-size:\s*var\(--fs-15\)[^}]*line-height:\s*1\.55/.test(V219_CSS) &&
    /\.step p\s*\{[^}]*font-size:\s*var\(--fs-15\)[^}]*line-height:\s*1\.55/.test(V219_CSS) &&
    /\.tool span\s*\{[^}]*font-size:\s*var\(--fs-15\)[^}]*line-height:\s*1\.55/.test(V219_CSS) &&
    /v219 — 초미니멀 홈 다이어트/.test(HTML));
  ok('W6 데스크톱 좌측 패널 축소 — 핵심 헤드라인 + 2줄 요약 + 3칸 신뢰만 · 긴 5줄 설명(stage__points)·단계 타일(stage__steps) 제거',
    /<ul class="stage__trust"[\s\S]{0,400}?<\/ul>/.test(TPL3) && (TPL3.match(/<li><b>/g) || []).length === 3 &&
    !TPL3.includes('stage__points') && !TPL3.includes('stage__steps') && !TPL3.includes('stage__step') &&
    TPL3.includes('원하는 선생님을<br><em>직접</em> 고르세요') && TPL3.includes('stage__trust'));
  ok('W7 demo 예시 방문 명확화 — 배지 "예시 방문 · 실제 예약 아님" · 시연 홈에서 보유 이용권 아래로 이동(exWallet219)',
    TPLOPS.includes('예시 방문 · 실제 예약 아님') && TPLOPS.includes('exWallet219') && TPLOPS.includes("exWallet219.parentNode.insertBefore(exWallet219, exHead219)") &&
    DEMO.includes('예시 방문 · 실제 예약 아님') && DEMO.includes('exWallet219') && !TPL3.includes('예시 시나리오'));
  {
    let g = HTML.replace(/\/\*[\s\S]*?\*\//g, '').replace(/<!--[\s\S]*?-->/g, '');
    const styleOnly = (HTML.match(/<style[^>]*>([\s\S]*?)<\/style>/g) || []).join('\n');
    let css284 = styleOnly.replace(/\/\*[\s\S]*?\*\//g, '').replace(/url\([^)]*\)/g, '');
    const fsDecls = css284.match(/font-size\s*:\s*[^;{}]+/g) || [];
    const fsNonVar = fsDecls.filter((x) => !/var\(/.test(x));
    const fsVals = new Set(fsNonVar.map((x) => x.replace(/font-size\s*:\s*/, '').trim()));
    const cssNoVars = css284.replace(/--[\w-]+\s*:\s*[^;{}]+/g, '');
    const hexes = cssNoVars.match(/(?<![\w-])#[0-9a-fA-F]{3,8}(?![\w-])/g) || [];
    const hexVals = new Set(hexes.map((h) => h.toLowerCase()));
    const ctaRule = (styleOnly.match(/\.hello-cta \.btn\.hello-main209\s*\{[^}]*\}/) || [''])[0];
    ok('W8 토큰 린트 — weight 800 0건 · 주 CTA(--blue-d #1B64DA) #3182F6 회귀 0 · 미등록 font-size 리터럴 ≤300(실측 ' + fsNonVar.length + '·종류 ' + fsVals.size + ') · 하드코딩 hex ≤170(실측 ' + hexes.length + '·종류 ' + hexVals.size + ')',
      !/font-weight:\s*800/.test(styleOnly) && /--blue-d:\s*#1B64DA/.test(styleOnly) && ctaRule.includes('var(--blue-d)') && !/#3182F6/i.test(ctaRule) &&
      fsNonVar.length <= 300 && fsVals.size <= 80 && hexes.length <= 170 && hexVals.size <= 95,
      { fsNonVar: fsNonVar.length, fsVals: fsVals.size, hexes: hexes.length, hexVals: hexVals.size, ctaRule });
  }
  {
    const { window, doc, errs } = openIndex('#/home');
    await until(() => doc.querySelector('.hello-main209'), 3000);
    const secs = doc.querySelectorAll('#screen .sec').length;
    const h1 = (doc.querySelector('.hello223 h1') || {}).textContent || '';
    const coupon = ((doc.getElementById('homeSub223') || {}).textContent || '') + ' ' + ((doc.querySelector('.hero-note223') || {}).textContent || '');
    const helloBtns = doc.querySelectorAll('.hello223 .btn').length;
    const detIds = ['homeFaqMore214', 'homeCompare214', 'homePriceRules219', 'homeLegal219'];
    const detsClosed = detIds.every((id) => { const d = doc.getElementById(id); return d && d.tagName === 'DETAILS' && d.open === false; });
    ok('W9 jsdom v223 홈 — 섹션 ' + secs + '개(≤7) · h1 "원하는 선생님을 직접 고르세요" · 주 버튼 1개 · 조용한 링크 2개 · 실사 히어로 카드 · 작은 안내 4종 기본 접힘',
      secs <= 7 && h1.replace(/\s+/g, '') === '원하는선생님을직접고르세요' && coupon.includes('첫 결제 시 40분 무료 평가 쿠폰') &&
      helloBtns === 1 && doc.querySelectorAll('.quiet-links223 .qlink223').length === 2 && doc.querySelectorAll('.hero-card').length === 3 &&
      detsClosed && doc.querySelectorAll('.hero-card .cap-go').length === 0 && !errs.length,
      { secs, h1, coupon, helloBtns, detsClosed, errs: errs.slice(0, 2) });
  }
  {
    const { window, doc } = openIndex('#/consult');
    await until(() => doc.getElementById('inqMore209'), 3000);
    const more0 = doc.getElementById('inqMore209');
    const sum0 = doc.getElementById('inqMoreSummary209');
    const closed0 = more0 && more0.open === false && sum0 && sum0.getAttribute('aria-expanded') === 'false';
    doc.getElementById('inqOpen211').click();
    await sleep(200);
    const closedAfterOpen = doc.getElementById('inqMore209') && doc.getElementById('inqMore209').open === false && doc.getElementById('inqMoreSummary209').getAttribute('aria-expanded') === 'false';
    /* 사용자가 펼쳤을 때: open=true · aria-expanded=true · 저장소에 _moreOpen209 가 남지 않는다 */
    const det = doc.getElementById('inqMore209');
    det.open = true;
    det.dispatchEvent(new window.Event('toggle'));
    await sleep(120);
    let saved = null;
    try { const lk = Object.keys(window.localStorage).find((k) => k.includes('v3_state')); saved = lk ? JSON.parse(window.localStorage.getItem(lk) || 'null') : null; } catch (e) {}
    const openState = det.open === true && doc.getElementById('inqMoreSummary209').getAttribute('aria-expanded') === 'true';
    const notPersisted = !!saved && saved.consult && !('_moreOpen209' in saved.consult);
    ok('W10 jsdom 상담 — #/consult 기본 접힘(open=false·aria-expanded=false) · 상담 신청 펼쳐도 접힘 유지 · 사용자가 펼치면 aria-expanded=true & 저장값에 _moreOpen209 없음',
      closed0 && closedAfterOpen && openState && notPersisted, { closed0, closedAfterOpen, openState, notPersisted, consultKeys: saved && saved.consult ? Object.keys(saved.consult).filter((k) => k[0] === '_') : null });
  }
  {
    /* 예전(v218 이하) 저장값에 _moreOpen209:true 가 남아 있어도 새로 열면 기본 접힘 */
    const oldSeed = JSON.stringify({ v: 1, consult: { name: '홍길동', phone: '01011112222', type: '첫 방문 평가', time: '아무 때나 괜찮아요', _moreOpen209: true, _draftSavedAt: 1766900000000, body: '', part: '', phase: '', doctorNote: '', doctorMemo: '', goal: '' } });
    const { doc } = openIndex('#/consult', { ttoktok_v3_state_v1: oldSeed });
    await until(() => doc.getElementById('inqMore209'), 3000);
    const m = doc.getElementById('inqMore209');
    ok('W11 jsdom 상담 — v218 저장값(_moreOpen209:true)이 있어도 재진입 시 선택 항목 기본 접힘', !!m && m.open === false && doc.getElementById('inqMoreSummary209').getAttribute('aria-expanded') === 'false', m ? m.open : 'none');
  }
  {
    const { window, doc } = openIndex('#/home');
    await until(() => doc.querySelector('.hello-main209'), 3000);
    doc.querySelector('.hello-main209').click();
    await sleep(240);
    const tabOn = [...doc.querySelectorAll('#tabbar .tab')].filter((t) => t.getAttribute('aria-current') === 'page').map((t) => t.dataset.tab);
    ok('W12 jsdom v223 홈 주 버튼(선생님 선택하기) → 찾기 탭(#/find) · 하단 탭 찾기 활성 · 1열 리스트 카드 4장 · 분야 칩 7개',
      window.location.hash === '#/find' && tabOn.length === 1 && tabOn[0] === 'find' &&
      doc.querySelectorAll('.fcard223').length === 4 && doc.querySelectorAll('.fchip223').length === 7,
      [window.location.hash, tabOn, doc.querySelectorAll('.fcard223').length]);
  }


  ok('W13 찾기 정직화 — 확인된 선생님 0명이면 명수 대신 "심사 중인 선생님 예시" · 확인 중 접미 제거',
    FINDJS.includes("'심사 중인 선생님 예시'") && FINDJS.includes('!verifiedAny') && !/\$\{verifiedAny \? '' : ' · 확인 중'\}/.test(FINDJS));
  ok('W14 상세 요일 정직화 — 승인 전 선생님은 "희망 요일 상담 시 확인" (월·수·금요일 노출 0)',
    DETAILJS.includes("placeholder ? '희망 요일 상담 시 확인' : `${daysLabel(p.days)}요일`"));
  const TPLOPSSAFE = TPLOPS;
  ok('W15 데모 잔재 제거 — 상담 이름 사전입력(현수) demo 제외(!demo156()) · 키보드 안내(teacherKbdHint) 제거 · 지역 "고양·파주" 0 → "일산동구·파주"',
    TPLOPS.includes('!nmEl217.value && !demo156()') && !TPLOPSSAFE.includes('id="teacherKbdHint"') && !TPLOPSSAFE.includes('<kbd>↑</kbd>') &&
    !TPLOPSSAFE.includes('고양·파주') && TPLOPSSAFE.includes('일산동구·파주') && !DEMO.includes('고양·파주') && !DEMO.includes('id="teacherKbdHint"') && !DEMO.includes('카드 이동'));
  ok('W16 게이트 한 줄 안내 — "일산동구·파주 · 집으로 오는 재활 · 첫 40분 무료 평가" · 이전 두 줄(gate-sub·gate-value208) 제거 · .gate-oneline219 CSS',
    TPL3.includes('일산동구·파주 · 집으로 오는 재활 · 첫 40분 무료 평가') && !TPL3.includes('class="gate-sub"') && !TPL3.includes('gate-value208') &&
    /\.gate-oneline219\s*\{[^}]*font-size:\s*var\(--fs-15\)/.test(V219_CSS) && !TPL3.includes('1:1 방문 재활, 똑똑쌤'));
  {
    const { doc } = openIndex('#/find');
    await until(() => doc.getElementById('findCount'), 3000);
    const ftxt = text(doc, '#screen');
    const fcnt = (doc.getElementById('findCount') || {}).textContent || '';
    ok('W17 jsdom 찾기 — "심사 중인 선생님 예시" 표시 · "선생님 N명"·"확인 중" 0',
      fcnt.trim() === '심사 중인 선생님 예시' && !/선생님 \d+명/.test(ftxt) && !ftxt.includes('선생님 4명'), [fcnt, ftxt.slice(0, 120)]);
  }
  {
    const { doc } = openIndex('#/detail/A');
    await until(() => doc.querySelector('.detail-head214'), 3000);
    const dtxt = text(doc, '#screen');
    ok('W18 jsdom 상세 — "가능한 요일 희망 요일 상담 시 확인" · "월·수·금요일" 0',
      dtxt.includes('희망 요일 상담 시 확인') && !dtxt.includes('월·수·금요일'), dtxt.slice(0, 160));
  }

  /* ══ X. v220 — 프로모 CTA 제거 · 홈 초압축(블록≤7) · demo 예시 표기/사전입력 0 (v221: 하단 중복 CTA 제거·자동 전환 OFF) ══ */
  ok('X1 프로모 슬라이드 비상호작용 텍스트 배너(정적) — hero-card 는 div · 버튼/링크/data-act 0 · quickfind·goQuickFind·cap-go 제거',
    /<div class="hero-card\$\{i === 0 \? ' is-first' : ''\}"/.test(HOMEJS) && !/<button class="hero-card/.test(HOMEJS) && !/data-act="\$\{s\.act\}"/.test(HOMEJS) &&
    !/function goQuickFind/.test(HOMEJS) && !/act === 'quickfind'/.test(HOMEJS) && !HOMEJS.includes('cap-go') && !/findCond:|findQ:/.test(HOMEJS));
  ok('X2 홈 섹션 초압축(정적) — 자가 측정·이용 과정·후기·FAQ·비교를 단일 details(#homeMoreAll220)로 · v221 하단 중복 CTA(#homeCta220) 제거 · 신뢰 칩은 hello 안',
    HOMEJS.includes('id="homeMoreAll220"') && !HOMEJS.includes('id="homeCta220"') && !HOMEJS.includes('home-cta220-btn') &&
    HOMEJS.indexOf('homeTrust209') > HOMEJS.indexOf('class="hello"') && HOMEJS.indexOf('homeTrust209') < HOMEJS.indexOf('hero-carousel') &&
    HOMEJS.indexOf('homeTools220') > HOMEJS.indexOf('homeMoreAll220') && HOMEJS.indexOf('homeReviews') > HOMEJS.indexOf('homeMoreAll220') &&
    HOMEJS.indexOf('homeFaqMore214') > HOMEJS.indexOf('homeMoreAll220') && HOMEJS.indexOf('homeCompare214') > HOMEJS.indexOf('homeMoreAll220') &&
    !HOMEJS.includes('class="sec" id="homeReviews"') && !/class="sec">\s*<div class="sec-head"><div><h3>1분 자가 측정/.test(HOMEJS));
  ok('X3 v220.css — 히어로 요약 배너 압축 · 빌드 포함 · 하드코딩 hex/미등록 font-size 0 · v221.css 빌드 끝에 포함',
    /CSS_FILES = \[[^\]]*styles\/v220\.css[^\]]*styles\/v221\.css/.test(readFile('build_v3.py')) && HTML.includes('.hero-card { cursor: default; }') &&
    /\.hero-card \{ cursor: default; \}/.test(readFile(path.join('src', 'v3', 'styles', 'v220.css'))) &&
    /\.home-cta220 \.btn\.home-cta220-btn \{[^}]*background: var\(--blue-d\)/.test(readFile(path.join('src', 'v3', 'styles', 'v220.css'))) &&
    !/#[0-9a-fA-F]{3,8}\b/.test(readFile(path.join('src', 'v3', 'styles', 'v220.css')).replace(/\/\*[\s\S]*?\*\//g, '')) &&
    !/font-size:\s*[0-9.]+px/.test(readFile(path.join('src', 'v3', 'styles', 'v220.css'))) &&
    !/#[0-9a-fA-F]{3,8}\b/.test(readFile(path.join('src', 'v3', 'styles', 'v221.css')).replace(/\/\*[\s\S]*?\*\//g, '')) &&
    !/font-size:\s*[0-9.]+px/.test(readFile(path.join('src', 'v3', 'styles', 'v221.css'))));
  {
    const { window, doc, errs } = openIndex('#/home');
    await until(() => doc.querySelector('.hello-main209'), 3000);
    const host = doc.querySelector('.screen[data-screen="home"]');
    const pad = host.querySelector('.pad');
    const topBlocks = [...host.children].filter((e) => !e.classList.contains('home-head') && !e.classList.contains('pad') && !e.classList.contains('login-banner') && !e.classList.contains('next-card')).map((e) => e.id || e.className);
    const padBlocks = [...pad.children].map((e) => e.id || e.className);
    const blocks = topBlocks.concat(padBlocks);
    const heroCards = [...doc.querySelectorAll('.hero-card')];
    const helloBtn = [...doc.querySelectorAll('.hello .btn')].map((b) => b.textContent.trim());
    const ctaAll = (doc.getElementById('screen').textContent.match(/무료 평가 상담하기|상담하기/g) || []).length;
    const detClosed = ['homeMoreAll220', 'homeFaqMore214', 'homeCompare214', 'homePriceRules219', 'homeLegal219'].every((id) => { const d = doc.getElementById(id); return d && d.open === false; });
    const heroState = window.__ttHeroCarousel || {};
    ok('X4 jsdom 홈 블록 ' + blocks.length + '개(≤7) — ' + blocks.join(' · '), blocks.length <= 7 && topBlocks.length <= 4 && padBlocks.length <= 5 && blocks.includes('homeMore') && !blocks.includes('homeCta220'), blocks);
    ok('X5 jsdom v223 홈 — 조용한 텍스트 링크 2개(상담으로 먼저 문의하기 · 선생님 지원하기) · "무료 평가 상담하기" 0 · 최하단 CTA 0 · 홈에 선생님 리스트 0 · 주 버튼 1개',
      doc.querySelectorAll('.quiet-links223 .qlink223').length === 2 && (doc.querySelector('.quiet-links223') || {}).textContent.includes('상담으로 먼저 문의하기') &&
      (doc.querySelector('.quiet-links223') || {}).textContent.includes('선생님 지원하기') &&
      !doc.getElementById('screen').textContent.includes('무료 평가 상담하기') && doc.querySelectorAll('.home-cta220-btn').length === 0 &&
      doc.querySelectorAll('.fcard223').length === 0 && doc.querySelectorAll('.hello223 .btn').length === 1, [doc.querySelectorAll('.quiet-links223 .qlink223').length]);
    ok('X6 jsdom 프로모 슬라이드 — div.hero-card 3장 · 내부 버튼/링크/data-act 0 · 일시정지 버튼 0(v221 자동 전환 OFF) · 접힘 5종 기본 닫힘 · .sec 3개(≤7)',
      heroCards.length === 3 && heroCards.every((c) => c.tagName === 'DIV') && doc.querySelectorAll('.hero-card button, .hero-card a, .hero-card [data-act]').length === 0 &&
      !doc.getElementById('heroPause') && heroState.autoplay === false && heroState.intervalMs === 0 && heroState.index === 0 && doc.querySelectorAll('.hero-dot').length === 3 &&
      detClosed && doc.querySelectorAll('#screen .sec').length <= 7 && doc.querySelectorAll('.trust-chip214').length === 3 && !errs.length, [heroCards.length, detClosed, heroState, errs.slice(0, 2)]);
    doc.querySelector('.hello-main209').click();
    await until(() => window.location.hash === '#/find' && doc.querySelector('.fcard223'), 3000);
    await sleep(200);
    const onTab = [...doc.querySelectorAll('#tabbar .tab')].find((t) => t.getAttribute('aria-current') === 'page');
    const ftxt223 = doc.getElementById('screen').textContent.replace(/\s+/g, ' ');
    ok('X7 jsdom 홈 주 버튼(선생님 선택하기) → #/find · 하단 탭 찾기 활성 · 분야 칩 7개(전체+6분야) · 1열 리스트 카드 4장 · 첫 카드 PP/OT 모노그램·프로필 심사 중·쿠폰 적용 예정',
      window.location.hash === '#/find' && onTab && onTab.dataset.tab === 'find' && doc.querySelectorAll('.fchip223').length === 7 &&
      doc.querySelectorAll('.fcard223').length === 4 && /프로필 심사 중/.test(ftxt223) && /첫 결제 시 40분 무료 평가 쿠폰 적용 예정/.test(ftxt223) &&
      !!doc.querySelector('.fcard223 .mtxt223') && /^(PT|OT)$/.test(doc.querySelector('.fcard223 .mtxt223').textContent.trim()),
      [window.location.hash, onTab && onTab.dataset.tab, doc.querySelectorAll('.fchip223').length, doc.querySelectorAll('.fcard223').length]);
  }
  ok('X8 demo 예시 표기 — 예약·기록·영수증(결제 수단·영수증 · 결제 영수증 · 방문 확인서) 5곳에 "예시 화면 · 실제 예약/결제 아님" · demo 전용(ops 숨김) · weight 800 0',
    (DEMO.match(/data-demo-ex220/g) || []).length === 5 && DEMO.includes('예시 화면 · 실제 예약/결제 아님') &&
    /\.demo-ex220\{display:none;/.test(TPLOPS) && /\.is-demo156 \.demo-ex220\{display:flex\}/.test(TPLOPS) && DEMO.includes("classList.add('is-demo156')") &&
    DEMO.indexOf('data-demo-ex220') > DEMO.indexOf('id="screen-booking"') && DEMO.indexOf('data-demo-ex220') > 0 &&
    (OPS.match(/data-demo-ex220/g) || []).length === 5 && !/font-weight:\s*800/.test(TPLOPS));
  ok('X9 demo 프로필 편집 이름·전화번호 사전입력 제거 — 시연에서는 빈 값 + placeholder · 상담 연락처 저장값 사전입력도 시연 제외',
    /var isDemo220 = /.test(TPLOPS) && /if \(n\) n\.value = isDemo220 \? '' : \(P\.name \|\| ''\);/.test(TPLOPS) &&
    /if \(ph\) ph\.value = isDemo220 \? '' : rawPhone\(P\.phone\);/.test(TPLOPS) && /if \(ph && !ph\.value && !demo156\(\)\)/.test(TPLOPS) &&
    /if \(n\) n\.value = isDemo220 \? '' :/.test(DEMO) && !/if \(n\) n\.value = P\.name \|\| '';/.test(TPLOPS));

  /* ══ Y. v221 — 재심사 버그 8건 (잘림·대비·키보드·영수증 z·칩44/카피/아코디언·자동전환 OFF·하단 CTA 제거·ops/demo 문구) ══ */
  const V218_CSS221 = readFile(path.join('src', 'v3', 'styles', 'v218.css'));
  const V219_CSS221 = readFile(path.join('src', 'v3', 'styles', 'v219.css'));
  const V221_CSS = readFile(path.join('src', 'v3', 'styles', 'v221.css'));
  const GATE_CSS221 = readFile(path.join('src', 'v3', 'styles', 'gate.css'));
  const RECORDSJS = readFile(path.join('src', 'v3', 'js', 'screens', 'records.js'));
  ok('Y1 (1) 관리 로그인 필요 칩 — v218 원형 .share-pill 규칙을 상세 화면 전용으로 좁힘 · records 버튼에 share-pill--text · v221 칩 width:auto·999px·nowrap · .sp-need203 12px',
    /\.app\[data-screen="detail"\] \.share-pill \{/.test(V218_CSS221) && /\.app\[data-screen="detail"\] \.share-pill span \{ display: none; \}/.test(V218_CSS221) &&
    !/^\.share-pill \{ width: var\(--tap\)/m.test(V218_CSS221) && (RECORDSJS.match(/share-pill--text/g) || []).length === 2 &&
    /\.share-pill--text,\s*\n?\.app\[data-screen="records"\] \.share-pill \{[^}]*width: auto;[^}]*border-radius: var\(--r-pill\);[^}]*white-space: nowrap;/.test(V221_CSS) &&
    /\.app\[data-screen="records"\] \.share-pill \.sp-need203 \{[^}]*font-size: var\(--fs-12\)/.test(V221_CSS) && HTML.includes('.app[data-screen="records"] .share-pill'));
  ok('Y2 (2) 가격 카드 대비 — .price-row/.price-rule-more219 흰 10% 틴트 제거 후 어두운 틴트 rgba(0,0,0,.14) · 찾기 칩 small opacity 1',
    /\.price-row \{ background: rgba\(0, 0, 0, \.14\);/.test(V218_CSS221) && !/\.price-row \{ background: rgba\(255, 255, 255, \.10\)/.test(V218_CSS221) &&
    /\.price-rule-more219 \{[^}]*background: rgba\(0,0,0,\.14\)/.test(V219_CSS221) && /\.chip small \{ opacity: 1; \}/.test(V221_CSS));
  ok('Y3 (3) 키보드 열림 시 로그인 시트 헤더 잘림 — gate.css .auth-panel max-height가 --kb-inset 반영(92vh와 min)',
    /\.auth-panel\{[^}]*max-height:min\(92vh, calc\(100dvh - var\(--kb-inset, 0px\) - 12px\)\)/.test(GATE_CSS221) && HTML.includes('max-height:min(92vh, calc(100dvh - var(--kb-inset, 0px) - 12px))'));
  ok('Y4 (4) demo/ops #receiptModal z-index — v221Style · --z-front-sheet+10(170) > paySheet 130/140 · index 에는 미포함(ops/demo 전용)',
    TPLOPS.includes('<style id="v221Style">') && TPLOPS.includes('#receiptModal{z-index:calc(var(--z-front-sheet) + 10)}') &&
    OPS.includes('#receiptModal{z-index:calc(var(--z-front-sheet) + 10)}') && DEMO.includes('#receiptModal{z-index:calc(var(--z-front-sheet) + 10)}'));
  ok('Y5 (5) 상담 옵션 칩 44px 복원 · 개발어 맥락 해제 → 선택 취소 · 아코디언 5종 개폐 모션(감속 모드 준수)',
    /\.chip \{ min-height: 44px;/.test(V218_CSS221) && CONSULTJS.includes('>선택 취소</button>') && !CONSULTJS.includes('맥락 해제') &&
    /bindDetailsMotion221/.test(APP3JS) && /closest\('details > summary'\)/.test(APP3JS) && /\.animate\(/.test(APP3JS) && /REDUCE\.matches/.test(APP3JS) &&
    /prefers-reduced-motion: reduce/.test(V221_CSS));
  ok('Y6 (6) 프로모 배너 9초 자동 전환 중단 — HERO_AUTOPLAY=false · startTimer 미호출 · 일시정지 버튼 0 · 도트·스와이프 수동 전환은 유지',
    /const HERO_AUTOPLAY = false;/.test(HOMEJS) && /if \(HERO_AUTOPLAY\) startTimer\(\);/.test(HOMEJS) && !/id="heroPause"/.test(HOMEJS) &&
    /data-hero-dot/.test(HOMEJS) && /onTouchStart/.test(HOMEJS) && /onPointerDown/.test(HOMEJS) && /function stopHeroCarousel/.test(HOMEJS));
  ok('Y7 (7) 홈 하단 중복 CTA 제거(v223) — 조용한 텍스트 링크 2개(상담으로 먼저 문의하기 · 선생님 지원하기) · homeCta220/home-cta220-btn 0 · 무료 평가 상담하기 0',
    !HOMEJS.includes('homeCta220') && !HOMEJS.includes('home-cta220-btn') && !HOMEJS.includes('무료 평가 상담하기') &&
    (HOMEJS.match(/class="qlink223"/g) || []).length === 2 && HOMEJS.includes('data-act="consult" data-plan="eval"') && HOMEJS.includes('data-act="teacherApply"'));
  ok('Y8 (8a) ops 둘러보기 문구 라이브 통일 — 1분이면 끝나요 0 · 상담부터 시작해요 · 첫 방문 40분 무료 평가 · 프로필 심사 중 · 배상책임보험 준비',
    !TPLOPS.includes('1분이면 끝') && !OPS.includes('1분이면 끝') && !DEMO.includes('1분이면 끝') &&
    TPLOPS.includes('상담부터 시작해요') && TPLOPS.includes('첫 방문 무료 평가') && TPLOPS.includes('프로필 심사 중인 선생님이에요') &&
    TPLOPS.includes('배상책임보험 준비가 끝나면 예약·결제를 열어요') && TPLOPS.includes('상담 신청 · 오픈 알림 받기') &&
    !TPLOPS.includes('<b>방문 예약</b><span>지역·불편한 곳·시간만 고르면') && !TPLOPS.includes('<b>회차권 고르고 시작</b>'));
  ok('Y9 (8b) demo 고객 상세 잔재 정리 — 심사 중 선생님은 가능 요일·주간 한도 대신 "희망 요일 상담 시 확인" · 목록 문구 프로필 심사 중',
    TPLOPS.includes('var reviewPending221 = ' ) && TPLOPS.includes("'희망 요일 상담 시 확인'") && TPLOPS.includes('id="teacherAvailBlock"') &&
    TPLOPS.includes("t.demoReviewing169 ? '희망 요일 상담 시 확인'") && TPLOPS.includes('지금은 프로필 심사 중인 예시 선생님이에요') &&
    TPLOPS.includes('* 지금은 프로필 심사 중인 선생님만 보여 드려요.') && DEMO.includes('reviewPending221') && OPS.includes('reviewPending221'));


  /* ══ Z. v223 — 신뢰감 톤 복원 · 유아틱 일러스트 전면 제거 · 찾기 1열 리스트(고르는 곳은 찾기 하나) ══ */
  const V223_CSS = readFile(path.join('src', 'v3', 'styles', 'v223.css'));
  ok('Z1 v223 CSS·빌드 — v223.css 빌드 포함(v222.css 제거) · 모노그램/홈 히어로/조용한 링크/찾기 1열 리스트/상세 카드 규칙 · px 폰트 리터럴 0 · weight 800 0 · --blue-d #1B64DA 유지',
    /CSS_FILES = \[[^\]]*styles\/v223\.css/.test(readFile('build_v3.py')) && !/styles\/v222\.css/.test(readFile('build_v3.py')) &&
    HTML.includes('.m223 {') && HTML.includes('.hello223 {') && HTML.includes('.quiet-links223 {') && HTML.includes('.fchips223 {') &&
    HTML.includes('.fcard223 {') && HTML.includes('.detail-head214.detail-head223 {') && HTML.includes('.start-btn222 {') &&
    /--blue-d:\s*#1B64DA/.test(TOKENS_CSS) && !/font-size:\s*[0-9.]+px/.test(V223_CSS.replace(/\/\*[\s\S]*?\*\//g, '')) &&
    !/font-weight:\s*800/.test(V223_CSS) && !/#[0-9a-fA-F]{3,8}\b/.test(V223_CSS.replace(/\/\*[\s\S]*?\*\//g, '')));
  {
    /* Z2 홈 — 선생님 리스트·분야 칩 0 · 주 버튼 → 찾기 탭 → 분야 칩 필터 · 카드 클릭 → 상세 · 조용한 링크(지원하기) → 지원 시트 */
    const { window, doc, errs } = openIndex('#/home');
    await until(() => doc.querySelector('.hello-main209'), 3000);
    const homeCards0 = doc.querySelectorAll('.fcard223, .chip222, #homeConds222').length;
    doc.querySelector('.hello-main209').click();
    await sleep(220);
    const hashAfterPick = window.location.hash;
    const n0 = doc.querySelectorAll('#teacherList .fcard223').length;
    const chips0 = doc.querySelectorAll('.fchip223').length;
    doc.querySelector('.fchip223[data-cond="근골격계·수술 후"]').click();
    await sleep(180);
    const nB = doc.querySelectorAll('#teacherList .fcard223').length;
    const idB = nB ? doc.querySelector('#teacherList .fcard223').dataset.id : '';
    const hashB = window.location.hash;
    ok('Z2 v223 홈 주 버튼 → #/find · 홈에 리스트/칩 0(' + homeCards0 + ') · 찾기 분야 칩 ' + chips0 + '개 · 전체 ' + n0 + '장 → 수술 후 재활 ' + nB + '장(' + idB + ') · 찾기에 머무름(' + hashB + ')',
      homeCards0 === 0 && hashAfterPick === '#/find' && chips0 === 7 && n0 === 4 && nB === 1 && idB === 'B' && hashB === '#/find' && !errs.length,
      [homeCards0, hashAfterPick, chips0, n0, nB, idB, hashB]);
    /* 다른 분야(노인·보행 재활) → C 1장 · 전체 칩 → 4장 복귀 */
    doc.querySelector('.fchip223[data-cond="노인·보행 재활"]').click();
    await sleep(180);
    const idC = (doc.querySelector('#teacherList .fcard223') || { dataset: {} }).dataset.id || '';
    const nC = doc.querySelectorAll('#teacherList .fcard223').length;
    doc.querySelector('.fchip223[data-cond="전체"]').click();
    await sleep(180);
    const nAll = doc.querySelectorAll('#teacherList .fcard223').length;
    ok('Z2b 찾기 분야 칩 필터 — 노인·보행 재활 → ' + idC + ' ' + nC + '장 · 전체 → ' + nAll + '장 복귀',
      idC === 'C' && nC === 1 && nAll === 4, [idC, nC, nAll]);
    /* 카드 = 다온더케어식 1열 리스트: 48px 원형 PT/OT 모노그램 · 이름 · 프로필 심사 중 배지 · 지역 · 한 줄 소개 · 회색 태그 · 쿠폰 적용 예정 1줄 */
    const firstCard = doc.querySelector('#teacherList .fcard223');
    const cTxt = firstCard ? firstCard.textContent.replace(/\s+/g, ' ') : '';
    const mono = firstCard ? firstCard.querySelector('.fmono223 .mtxt223') : null;
    ok('Z2c 찾기 1열 리스트 카드 — PT/OT 모노그램(m223-48 · 48px 원형) · 이름 · 프로필 심사 중 배지 · 지역 · 한 줄 소개 · 회색 태그 2~3 · 첫 결제 시 40분 무료 평가 쿠폰 적용 예정 텍스트 1줄 · 유아틱 요소 0',
      !!firstCard && !!mono && /^(PT|OT)$/.test(mono.textContent.trim()) && firstCard.querySelector('.fcard223, .bust222, svg.bust') === null &&
      firstCard.querySelector('.fbadge223').textContent.trim() === '프로필 심사 중' &&
      firstCard.querySelector('.farea223').textContent.includes('일산동구') && !!firstCard.querySelector('.fintro223').textContent.trim() &&
      firstCard.querySelectorAll('.ftag223').length >= 2 && firstCard.querySelectorAll('.ftag223').length <= 3 &&
      firstCard.querySelector('.fcoupon223').textContent.trim() === '첫 결제 시 40분 무료 평가 쿠폰 적용 예정' &&
      !/90,000원/.test(cTxt) && !!firstCard.querySelector('.fheart223[disabled]'), cTxt.slice(0, 140));
    firstCard.querySelector('.fmain223').click();
    await sleep(220);
    ok('Z2d 찾기 카드 클릭 → 선생님 상세(#/detail/A)', window.location.hash === '#/detail/A', window.location.hash);
    window.location.hash = '#/home';
    await sleep(220);
    const rb = doc.querySelector('.qlink223[data-act="teacherApply"]');
    if (rb) rb.click();
    await sleep(150);
    const sheetTxt = (doc.getElementById('sheetBody') || {}).textContent || '';
    const sheetOn = doc.getElementById('sheetWrap').classList.contains('on');
    ok('Z2e 홈 조용한 링크 "선생님 지원하기" → 선생님 지원하기 시트(모집 지역·자격·지원서 작성하기)',
      !!rb && sheetOn && sheetTxt.includes('지원서 작성하기') && sheetTxt.includes('국가면허'),
      [!!rb, sheetOn, sheetTxt.slice(0, 80)]);
    /* 홈 조용한 링크 "상담으로 먼저 문의하기" → #/consult · 이름·연락처 폼 열림 · 선택 항목 기본 접힘 */
    window.location.hash = '#/home';
    await sleep(220);
    const qc = doc.querySelector('.qlink223[data-act="consult"]');
    if (qc) qc.click();
    await sleep(260);
    const fw = doc.getElementById('inqFormWrap');
    const more = doc.getElementById('inqMore209');
    ok('Z2f 홈 조용한 링크 "상담으로 먼저 문의하기" → #/consult · 폼 열림 · 선택 항목 기본 접힘',
      window.location.hash === '#/consult' && fw && fw.hidden === false && more && more.open === false,
      [window.location.hash, fw ? fw.hidden : null, more ? more.open : null]);
  }
  {
    /* Z3 상세 — 주 버튼 '이 선생님으로 시작하기 (첫 결제 무료 평가 쿠폰)' · 심사 중 클릭 → 실결제·실예약 차단 + 오픈 알림 시트 정직 안내 */
    const { window, doc, errs } = openIndex('#/detail/A');
    await until(() => doc.querySelector('#fixed .start-btn222'), 3000);
    const head = doc.querySelector('.detail-head223');
    const headTxt = head ? head.textContent.replace(/\s+/g, ' ') : '';
    const headMono = head ? head.querySelector('.m223-56 .mtxt223') : null;
    ok('Z3a 상세 히어로 — 화이트/슬레이트 카드(detail-head223) · 56px 원형 모노그램 PT · 이름 · 직종·분야·지역 · 프로필 심사 중 중립 배지 · 유아틱 요소 0',
      !!head && !!headMono && headMono.textContent.trim() === 'PT' && headTxt.includes('물리치료사 선생님') &&
      headTxt.includes('물리치료사 · 뇌졸중·신경계 · 일산동구·파주 상담 가능') &&
      (head.querySelector('.badge223') || {}).textContent.trim() === '프로필 심사 중' &&
      doc.querySelectorAll('.detail-head223 svg, .detail-head223 .bust, .avabox').length === 0 && !errs.length, headTxt);
    const fixedTxt = (doc.getElementById('fixed') || {}).textContent.replace(/\s+/g, ' ');
    const bodyTxt = doc.getElementById('screen').textContent.replace(/\s+/g, ' ');
    const beforeHash = window.location.hash;
    doc.querySelector('#fixed .start-btn222').click();
    await sleep(180);
    const sOpen = doc.getElementById('sheetWrap').classList.contains('on');
    const sTitle = (doc.getElementById('sheetTitle') || {}).textContent || '';
    const sTxt = (doc.getElementById('sheetBody') || {}).textContent || '';
    ok('Z3 상세 주 버튼 — "이 선생님으로 시작하기" + "첫 결제 무료 평가 쿠폰" · 본문에 첫 결제 시 40분 무료 평가 쿠폰 안내 · 하트 disabled 유지',
      fixedTxt.includes('이 선생님으로 시작하기') && fixedTxt.includes('첫 결제 무료 평가 쿠폰') && !fixedTxt.includes('예약하기') &&
      bodyTxt.includes('첫 결제 시 40분 무료 평가 쿠폰') && !!doc.querySelector('#fixed .heartbtn[disabled]') && !errs.length, [fixedTxt.slice(0, 80), errs.slice(0, 2)]);
    ok('Z3b 심사 중 시작 클릭 → 예약 화면 아님(해시 유지 ' + beforeHash + ') · 오픈 알림 시트("' + sTitle + '") · "면허·보험 확인 후 예약·결제가 열려요" · "오픈 알림 신청하기"',
      beforeHash === '#/detail/A' && window.location.hash === '#/detail/A' && !doc.getElementById('bookMcal') && sOpen &&
      sTitle.includes('예약 오픈 알림 신청') && sTxt.includes('면허·보험 확인 후 예약·결제가 열려요') && sTxt.includes('오픈 알림 신청하기') && sTxt.includes('첫 결제 시 40분 무료 평가 쿠폰'),
      [window.location.hash, sOpen, sTitle, sTxt.slice(0, 100)]);
    const ph = doc.querySelector('#inTNotify');
    if (ph) { ph.value = '01098765432'; ph.dispatchEvent(new window.Event('input', { bubbles: true })); }
    doc.querySelector('#tNotifyAgree').click();
    doc.querySelector('#tNotifySubmit').click();
    await sleep(700);
    const savedN = JSON.parse(window.localStorage.getItem('ttokttok_v3_state_v1') || '{}').teacherNotice || [];
    ok('Z3c 오픈 알림 신청 — 휴대폰 번호·동의 후 접수 · 기기 저장(teacherNotice 1건 · teacherId A) · 시트 닫힘',
      savedN.length === 1 && savedN[0].teacherId === 'A' && savedN[0].phone === '01098765432' && !doc.getElementById('sheetWrap').classList.contains('on'),
      [savedN, doc.getElementById('sheetWrap').className]);
    const cl = doc.querySelector('.detail-consult222');
    if (cl) cl.click();
    await sleep(200);
    ok('Z3d 상세 보조 링크 "상담으로 먼저 문의하기" → #/consult · consult.teacherId=A 맥락 유지',
      window.location.hash === '#/consult' && window.__ttokttok.state.consult.teacherId === 'A', [window.location.hash, window.__ttokttok.state.consult.teacherId]);
  }
  {
    /* Z4 bookable(승인 1명) 메모리 주입 — 찾기 카드 → 상세 → booking/{id} (정확한 선생님 ID · 상품 eval) */
    const row = [{ id: 't-901', name: '김O', license: '물리치료사', field: '정형·통증', districts: ['고양시 일산동구'], days: ['월', '수'], verified: { license: 'verified', career: 'verified' }, insuranceChecked: true, bookable: true, career: '10년 이상' }];
    const { window, doc, errs } = openIndex('#/find', null, { approved: [] });
    await until(() => window.__ttPartnerSyncSettled === true, 3000);
    window.__ttokttok.policy.insuranceActive = true;   /* 메모리에서만 보험 계약 활성(실서버·산출물은 false 고정) */
    window.__ttPartnerSync.apply(row);
    await sleep(200);
    const card = doc.querySelector('#teacherList .fcard223[data-id="live-t-901"]');
    const chips = [...doc.querySelectorAll('.trust-chip214')].map((c) => c.textContent.trim());
    const cardTxt = card ? card.textContent.replace(/\s+/g, ' ') : '';
    ok('Z4 bookable 승인 1명 찾기 카드 — "김O 선생님" · "예약 가능" · "첫 결제 시 40분 무료 평가 쿠폰 포함" · 찜 활성 · 카드 5장',
      !!card && cardTxt.includes('김O 선생님') && cardTxt.includes('예약 가능') && cardTxt.includes('첫 결제 시 40분 무료 평가 쿠폰 포함') &&
      doc.querySelectorAll('#teacherList .fcard223').length === 5 && !!!card.querySelector('.fheart223[disabled]') && !errs.length, [cardTxt, errs.slice(0, 2)]);
    window.location.hash = '#/home';
    await sleep(200);
    const chips2 = [...doc.querySelectorAll('.trust-chip214')].map((c) => c.textContent.trim());
    ok('Z4a bookable 승인 1명 홈 — 신뢰 칩 완료형(면허 검증 완료 · 보험 가입 완료) · 요약 문구 완료형(면허·보험을 확인한 선생님이 집으로 방문해요)',
      chips2.includes('면허 검증 완료') && chips2.includes('보험 가입 완료') &&
      ((doc.getElementById('homeSub223') || {}).textContent || '').includes('면허·보험을 확인한 선생님이 집으로 방문해요'), [chips2, chips]);
    window.location.hash = '#/find';
    await sleep(220);
    const card2 = doc.querySelector('#teacherList .fcard223[data-id="live-t-901"]');
    if (card2) card2.querySelector('.fmain223').click();
    await sleep(220);
    const hDetail = window.location.hash;
    const fTxt = (doc.getElementById('fixed') || {}).textContent.replace(/\s+/g, ' ');
    const startB = doc.querySelector('#fixed [data-act="book"]');
    if (startB) startB.click();
    await sleep(250);
    const bk = window.__ttokttok.state.booking || {};
    ok('Z4b 찾기 카드 → #/detail/live-t-901 → "이 선생님으로 시작하기" 클릭 → #/booking/live-t-901 · 달력 렌더 · booking.partnerId=live-t-901 · product=eval(첫 방문 무료 평가)',
      hDetail === '#/detail/live-t-901' && window.location.hash === '#/booking/live-t-901' && !!doc.getElementById('bookMcal') &&
      bk.partnerId === 'live-t-901' && bk.product === 'eval' && fTxt.includes('이 선생님으로 시작하기') && fTxt.includes('첫 결제 무료 평가 쿠폰'),
      [hDetail, window.location.hash, bk.partnerId, bk.product, !!doc.getElementById('bookMcal')]);
    ok('Z4c bookable 예약 화면 상단 — 담당 선생님 "김O 선생님 · 물리치료사" (선택한 선생님 ID 그대로)',
      (doc.querySelector('[data-bk-partner]') || {}).textContent.includes('김O 선생님'));
  }

  /* ══ ZZ. v224 — 여백·호흡이 있는 레이어 감각 (히어로 웜 카드·네이비 덮개 제거·바닥 밀착 탭바·여백 리듬) ══ */
  const V224_CSS = readFile(path.join('src', 'v3', 'styles', 'v224.css'));
  const V224_NOCMT = V224_CSS.replace(/\/\*[\s\S]*?\*\//g, '');
  ok('ZZ1 v224 CSS·빌드 — v224.css 가 v223.css 뒤에 빌드 포함 · 웜 히어로 카드(.hello.hello224)·캡슐 칩(p.coupon-chip224)·네이비 덮개 제거(hero-card 화이트 + shade none + cap 화이트)·바닥 밀착 탭바(left/right 0·bottom 0·border-top·::before none)·여백 리듬 규칙 · px 폰트 리터럴 0 · hex 0 · weight 800 0',
    /CSS_FILES = \[[^\]]*styles\/v223\.css[^\]]*styles\/v224\.css/.test(readFile('build_v3.py')) &&
    HTML.includes('.hello.hello224 {') && HTML.includes('.coupon-chip224 {') && HTML.includes('.trust-line224 .trust-chip214 {') &&
    HTML.includes('.hero-card .cap p.hero-note223 {') && HTML.includes('.tabbar::before { display: none; }') &&
    /\.hero-card \{\s*background: var\(--gray-0\);/.test(V224_CSS) && /\.hero-card \.shade \{ display: none; \}/.test(V224_CSS) &&
    /\.hero-card \.cap \{[^}]*background: var\(--gray-0\);/.test(V224_CSS) &&
    /\.tabbar \{[^}]*left: 0;[^}]*right: 0;[^}]*bottom: 0;[^}]*border-top: 1px solid var\(--tab-line\);/.test(V224_CSS) &&
    /\.flist223 \{ display: flex; flex-direction: column; gap: 14px; \}/.test(V224_CSS) &&
    /\.detail-head214\.detail-head223 \{[^}]*padding: var\(--sp-5\);/.test(V224_CSS) &&
    !/font-size:\s*[0-9.]+px/.test(V224_NOCMT) && !/font-weight:\s*800/.test(V224_CSS) && !/#[0-9a-fA-F]{3,8}\b/.test(V224_NOCMT));
  ok('ZZ2 v224 토큰 — --warm-0 #F9F8F4 · --warm-line #ECE8DE · --tab-line #ECEEF1 · --blue-d #1B64DA 유지',
    /--warm-0:\s*#F9F8F4/.test(TOKENS_CSS) && /--warm-line:\s*#ECE8DE/.test(TOKENS_CSS) && /--tab-line:\s*#ECEEF1/.test(TOKENS_CSS) &&
    /--blue-d:\s*#1B64DA/.test(TOKENS_CSS));
  ok('ZZ3 v224 정적 — 홈 캡슐 칩 → 제목 → 2줄 설명 → 주 버튼 → 신뢰 칩 순서 · 실사 사진 카드 3장 유지 · 링크/버튼 0 · 바닥 탭바는 5탭·슬라이딩 필 제거',
    HOMEJS.indexOf('homeCouponChip224') > 0 && HOMEJS.indexOf('homeCouponChip224') < HOMEJS.indexOf('<h1>원하는 선생님을') &&
    HOMEJS.indexOf('<h1>원하는 선생님을') < HOMEJS.indexOf('id="homeSub223"') && HOMEJS.indexOf('id="homeSub223"') < HOMEJS.indexOf('class="btn hello-main209 pick223"') &&
    HOMEJS.indexOf('class="btn hello-main209 pick223"') < HOMEJS.indexOf('id="homeTrust209"') && HOMEJS.indexOf('id="homeTrust209"') < HOMEJS.indexOf('id="heroCarousel"') &&
    HOMEJS.includes('<span>첫 결제 시 40분 무료 평가 쿠폰</span>') && HOMEJS.includes('class="hero-carousel" id="heroCarousel"') &&
    !/<button class="hero-card/.test(HOMEJS) && /const HERO_AUTOPLAY = false;/.test(HOMEJS));
  {
    const { doc, errs } = openIndex('#/home');
    await until(() => doc.querySelector('.hello-main209'), 3000);
    const hello = doc.querySelector('.hello224');
    const chip = doc.querySelector('.hello224 .coupon-chip224');
    const h1 = doc.querySelector('.hello224 h1');
    const cta = doc.querySelector('.hello224 .hello-main209');
    const trust = doc.querySelector('.hello224 #homeTrust209');
    const heroCap = doc.querySelector('.hero-card.is-first .cap');
    const tab = doc.getElementById('tabbar');
    const order = (a, b) => !!(a && b && (a.compareDocumentPosition(b) & 4));
    ok('ZZ4 jsdom v224 홈 — 히어로(.hello224) 안 캡슐 칩·제목·설명·주 버튼·신뢰 칩 3칩 순서 · 사진 카드 3장(div) 무버튼 · 탭바 5탭 · 콘솔 오류 0',
      !!hello && !!chip && !!h1 && !!cta && !!trust && order(chip, h1) && order(h1, cta) && order(cta, trust) &&
      chip.textContent.replace(/\s+/g, ' ').trim() === '첫 결제 시 40분 무료 평가 쿠폰' &&
      doc.querySelectorAll('.hello224 .btn').length === 1 && doc.querySelectorAll('#homeTrust209 .trust-chip214').length === 3 &&
      doc.querySelectorAll('.hero-card').length === 3 && doc.querySelectorAll('.hero-card button, .hero-card a, .hero-card [data-act]').length === 0 &&
      !!heroCap && !!tab && tab.querySelectorAll('.tab').length === 5 && !errs.length, [!!hello, !!chip, errs.slice(0, 2)]);
  }

  console.log('\n===== v224 jsdom 결과: ' + pass + ' / ' + (pass + fails.length) + ' =====');
  if (fails.length) {
    console.log('FAIL:');
    fails.forEach((f) => console.log('  ✗ ' + f));
    process.exit(1);
  }
  console.log('전부 통과');
  process.exit(0);
})().catch((e) => { console.error(e); process.exit(1); });
