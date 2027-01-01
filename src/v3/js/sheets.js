// 똑똑쌤 v3 — 바텀 시트 (지역·필터·정렬·알림·첨부·채팅 안내·정책·약관·공지·사업자·자가 측정·예약 내역·이용권·로그인·리포트·지원·자가 측정 퀴즈)
import { icon } from './icons.js';
import {
  BRAND, REGIONS, PARTNERS, PLANS, TIMES, DAY_KO, FILTERS, SORTS, FAQ, FALL_Q, FALL_LEVELS, CHAIR,
  REPORT_ITEMS, NOTICES, TERMS, INQ_TYPES, INQ_TIMES, NOTIF_PREFS, GUIDE_STEPS, GUIDE_PREP, SAFETY_ITEMS, daysLabel, won,
  couponDefOf, CONSENT_ITEMS, NOTIF_TEMPLATES, REVIEW_TAGS, holidayNameOf, SELF_MOTION_LABEL,
  REGION_SHEET_LEAD, regionSubOf, monthCalendarHTML, isPartnerReviewing,
  REPORT_TARGETS, reportTargetOf, SUPPORT_TEL, escHtml, escA,
  CONDS, normalizeCond, ORTHO_COND, isOrthoPartner, realPartners, supplyState, SUPPLY_STATE, isExamplePartner, isPartnerApproved, isPartnerBookable,
  FREE_EVAL_SENTENCE, condLabelOf, consultTypeForPlan, trustItems,
} from './data.js';
import { requestOtp, verifyOtp, otpErrorText, normPhone, fmtPhone, maskPhone, digits, sessionPhone, sessionToken, accountRole, appendConsent, wipeDeviceStorage } from './core/auth.js';
import { api } from './core/api.js';
import * as store from './core/store.js';
import { live, loadReviews, loadPoints, submitReview } from './core/live.js';
import { statusChips } from './core/ui238.js';

const wrap = document.getElementById('sheetWrap');
const dim = document.getElementById('sheetDim');
const titleEl = document.getElementById('sheetTitle');
const bodyEl = document.getElementById('sheetBody');
const footEl = document.getElementById('sheetFoot');
const closeBtn = document.getElementById('sheetClose');
closeBtn.innerHTML = icon('x', { size: 22, stroke: 2 });

let timer = null;
let closeTimer = null;
/* v230 — 닫기 시퀀스 번호: 닫히던 시트의 지연 마무리(transitionend·타이머)가 그사이 새로 연 시트를 닫지 않게 한다.
   (예: 시트 닫기 + 라우트 이동 → closeSheet(true) → 다시 열기 하면 옛 transitionend 가 새 시트의 'on' 을 떼어 내던 문제) */
let closeSeq = 0;
let lastFocus = null;
/* v232 — 허브(＋ 시작)를 포인터로 열었는지 기억해, 닫을 때 #tabStart 에 파란 포커스 링이 남지 않게 한다 */
let lastFocusPointer = false;
let lastPointerAt = 0;
try { document.addEventListener('pointerdown', () => { lastPointerAt = Date.now(); }, true); } catch (_) {}
/* v207 — 바텀 시트도 뒤로가기 1회로 먼저 닫는다(모달 뒤로가기 = 이전 탭으로 이동 방지).
   열 때 같은 주소의 히스토리 항목을 하나 쌓아 두고(pushState), popstate 가 오면 그 항목을 닫는 데만 쓴다.
   닫기 버튼·배경 탭·Esc 로 닫으면 쌓아 둔 항목을 history.back() 으로 되돌려 히스토리를 깨끗이 유지한다. */
let histOpen = false;
let histUrl = '';
let popFromClose = false;

export function isOpen() { return wrap.classList.contains('on'); }

function pushSheetHistory() {
  if (histOpen) return;
  try {
    const prev = (history.state && typeof history.state === 'object') ? history.state : {};
    history.pushState(Object.assign({}, prev, { __ttSheet: 1 }), '', location.href);
    histUrl = location.href;
    histOpen = true;
  } catch (_) { histOpen = false; histUrl = ''; }
}

function releaseSheetHistory(fromBack) {
  if (!histOpen) return;
  const hadUrl = histUrl;
  histOpen = false;
  histUrl = '';
  if (fromBack) return;
  let st = null;
  try { st = history.state; } catch (_) { st = null; }
  const sameUrl = !!hadUrl && location.href === hadUrl;
  const marker = !!(st && typeof st === 'object' && st.__ttSheet);
  /* 그 위에 로그인 시트가 열려 있으면(closeSheet → openAuth) 그 시트의 히스토리를 건드리지 않는다 */
  let authAbove = !!(st && typeof st === 'object' && st.__ttAuthSheet);
  if (!authAbove) {
    try { const a = document.getElementById('authSheet'); authAbove = !!(a && !a.hidden && a.classList.contains('is-open')); } catch (_) { authAbove = false; }
  }
  if (!sameUrl || !marker || authAbove) return;
  popFromClose = true;
  try { history.back(); } catch (_) { popFromClose = false; }
  setTimeout(() => { popFromClose = false; }, 600);
}

/* v207 — popstate 처리: ① closeSheet 가 부른 history.back() 이면 화면을 그대로 둔다
   ② 시트가 열려 있으면 시트만 먼저 닫고 현재 탭을 유지한다 ③ 닫힌 시트의 남은 표식은 정리하고 평소 화면 전환에 맡긴다 */
export function handleSheetPopstate() {
  if (popFromClose) { popFromClose = false; return true; }
  if (isOpen()) {
    histOpen = false;
    histUrl = '';
    closeSheet(true, true);
    return true;
  }
  try {
    if (history.state && typeof history.state === 'object' && history.state.__ttSheet) {
      const s = Object.assign({}, history.state);
      delete s.__ttSheet;
      history.replaceState(Object.keys(s).length ? s : null, '', location.href);
    }
  } catch (_) {}
  return false;
}

/* v182 — 시트가 열으면 포커스를 시트 안으로 들이고, Tab 포커스가 배경 화면으로 빠져나가지 않게 가둔다 */
function sheetFocusables() {
  return Array.from(wrap.querySelectorAll('button,[href],input,select,textarea,[tabindex]:not([tabindex="-1"])'))
    .filter((x) => !x.disabled && x.getAttribute('aria-hidden') !== 'true' && x.getClientRects().length > 0);
}
wrap.addEventListener('keydown', (e) => {
  if (e.key !== 'Tab' || !isOpen()) return;
  const list = sheetFocusables();
  if (!list.length) return;
  const i = list.indexOf(document.activeElement);
  if (e.shiftKey) {
    if (i <= 0) { e.preventDefault(); list[list.length - 1].focus(); }
  } else if (i === -1 || i === list.length - 1) {
    e.preventDefault(); list[0].focus();
  }
});

const SHEET_OUT = 240; /* motion.css --m-out 과 같은 값 */
export function openSheet(title, html, footHtml, opts) {
  if (closeTimer) { clearTimeout(closeTimer); closeTimer = null; }
  closeSeq++;                                   /* v230 — 이전에 닫던 시트의 마무리 콜백 무효화 */
  if (timer) { clearInterval(timer); timer = null; }
  if (!wrap.classList.contains('on')) {
    try { lastFocus = document.activeElement; } catch (_) { lastFocus = null; }
    lastFocusPointer = (Date.now() - lastPointerAt < 800);
    pushSheetHistory();
  }
  /* v231 — 허브 시트 등에서 닫힘 후 포커스 복귀 대상을 지정할 수 있다 */
  if (opts && opts.returnFocus) lastFocus = opts.returnFocus;
  /* v225 — 필터 시트 전용 변형(.fs225)은 이전 시트에서 남기지 않는다 · v231 허브 변형(.hub231)도 정리 */
  try { wrap.classList.remove('fs225', 'hub231'); const se = wrap.querySelector('.sheet'); if (se) se.classList.remove('fs225'); } catch (_) {}
  if (opts && opts.enterClass) { try { wrap.classList.add(opts.enterClass); } catch (_) {} }
  titleEl.textContent = title;
  bodyEl.innerHTML = html;
  bodyEl.scrollTop = 0;
  /* v226 — 시트 하단 고정 푸터(내부 스크롤 분리): 키보드가 올라와도 제출 버튼이 보인다 */
  if (footEl) {
    footEl.innerHTML = footHtml || '';
    footEl.hidden = !footHtml;
  }
  wrap.classList.add('on');
  wrap.setAttribute('aria-hidden', 'false');   /* 닫힘 완료 때까지 SR에 남긴다 */
  void wrap.offsetWidth;                        /* v218 — 2중 rAF 제거: 첫 프레임부터 이동 */
  wrap.classList.add('show');
  setTimeout(() => {
    try { if (isOpen() && !wrap.contains(document.activeElement)) closeBtn.focus({ preventScroll: true }); } catch (_) {}
  }, 90);
}

export function closeSheet(instant = false, fromBack = false) {
  if (timer) { clearInterval(timer); timer = null; }
  const sheetEl = wrap.querySelector('.sheet');
  const seq = ++closeSeq;
  const refocus = () => {
    try {
      if (lastFocus && lastFocus.isConnected && typeof lastFocus.focus === 'function') {
        /* v232 — 포인터로 연 ＋ 시작 허브를 닫을 때는 탭 버튼에 포커스 링을 남기지 않는다(키보드 열기는 링 유지) */
        if (lastFocusPointer && lastFocus.id === 'tabStart') lastFocus.blur();
        else lastFocus.focus({ preventScroll: true });
      }
    } catch (_) {}
    lastFocus = null;
  };
  let done = false;
  const onEnd = (e) => { if (e.target === sheetEl && e.propertyName === 'transform') finish(); };
  const finish = () => {
    if (done) return;
    done = true;
    try { sheetEl.removeEventListener('transitionend', onEnd); } catch (_) {}
    if (seq !== closeSeq) return;                 /* v230 — 그사이 새 시트가 열렸으면 이전 닫기 마무리는 건너뛴다 */
    if (closeTimer) { clearTimeout(closeTimer); closeTimer = null; }
    wrap.classList.remove('on', 'hub231');
    wrap.setAttribute('aria-hidden', 'true');
    /* v231 — '＋ 시작' 허브가 닫히면 탭 버튼 상태를 원래대로 되돌리고 포커스를 복귀한다 */
    try { const ts = document.getElementById('tabStart'); if (ts) ts.setAttribute('aria-expanded', 'false'); } catch (_) {}
    refocus();
    releaseSheetHistory(fromBack);
  };
  wrap.classList.remove('show');
  /* v218 — 즉시 여닫기(라우트 전환)는 바로 끝내고, 일반 닫힘은 CSS 전환이 끝날 때 한 번만 마무리한다 */
  if (instant) { finish(); return; }
  if (closeTimer) clearTimeout(closeTimer);
  try { sheetEl.addEventListener('transitionend', onEnd); } catch (_) {}
  closeTimer = setTimeout(finish, SHEET_OUT + 80);   /* 백그라운드 탭·감속 모드 안전망 */
}

dim.addEventListener('click', () => closeSheet());
closeBtn.addEventListener('click', () => closeSheet());

/* ---------- v231 — 중앙 '＋ 시작' 허브 시트 ----------
   v242 — 뮤즈 20시 지시 P0-3: 다른 탭과 중복되는 3항목(상담·기록·소식)을 걷어내고
     핵심 행동 2개만 남긴다: ① 선생님 고르고 시작하기(찾기) ② 상담 신청하기(상담팀 대화방 + 상담 폼).
   v243 — 홈에 있던 무거운 딥네이비 요금 블록을 홈에서 걷어내고, ＋ 시트의 '이용 요금 보기' 행으로
     옮긴다(탭 → openPricing243 요금표 시트).
   v247 — 대표님 확정: 2행(예약하기 · 이용 요금 보기)뿐 · 390·320 화면 안에 스크롤 없이 들어온다. */
export function openStartHub231(ctx) {
  /* v247 — 대표님 확정(2026-12-31 10:49): 홈과 같은 동선으로 통일
     · '예약 오픈 안내 받기'·'먼저 상담하기'를 빼고 '예약하기'(→ #/find) + '이용 요금 보기' 2행만(S0·S1+ 동일)
     · 상담 문의는 상단 말풍선 아이콘·마이 등 보조 경로로 남긴다 */
  const items = [
    { k: 'find', ic: 'calendar', t: '예약하기', s: '분야와 지역을 보고 선생님 찾아보기' },
    { k: 'pricing', ic: 'ticket', t: '이용 요금 보기', s: '무료 평가 · 1회 9만 · 10회 90만' },
  ];
  openSheet('무엇을 시작할까요?',
    '<div class="hub-list" id="startHubList">'
    + items.map((it) => `<button class="hub-item" type="button" data-hub="${it.k}" id="hub-${it.k}">`
      + `<span class="hub-ic" aria-hidden="true">${icon(it.ic, { size: 22, stroke: 2 })}</span>`
      + `<span class="hub-tx"><span class="hub-t">${it.t}</span><span class="hub-s">${it.s}</span></span>`
      + `<span class="hub-chev" aria-hidden="true">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>`).join('')
    + '</div>',
    '', { enterClass: 'hub231', returnFocus: document.getElementById('tabStart') });
  const tabStart = document.getElementById('tabStart');
  if (tabStart) tabStart.setAttribute('aria-expanded', 'true');
  const go = (k) => {
    /* v231 — 먼저 화면을 바꾸고 즉시 닫는다. closeSheet(true) 뒤에 해시를 바꾸면
       releaseSheetHistory 의 history.back() 이 뒤늦게 도착해 방금 바꾸는 해시를 되돌린다. */
    if (k === 'find') {
      /* v231 주석: 화면을 먼저 바꾸고 즉시 닫는다 */
      ctx.go('find');
      closeSheet(true);
    } else if (k === 'notify') {
      /* v246 — S0 '예약 오픈 안내 받기' → 합류 소식 알림 시트(같은 시트 프레임에서 내용 교체 · 히스토리 항목 유지) */
      openSupplyNotify(ctx, { source: 'supply-notice', field: '전체 분야', region: '일산동구·파주', state: supplyState() });
      try { const ts = document.getElementById('tabStart'); if (ts) ts.setAttribute('aria-expanded', 'false'); } catch (_) {}
      return;
    } else if (k === 'consult') {
      /* 기존 상담 딥링크와 같은 동선 — 상담팀 방 + 상담 폼 펼침 */
      ctx.state.consult = Object.assign({}, ctx.state.consult, { _formOpen211: true });
      ctx.state._consultKeepForm = true;
      ctx.go('consult', { anchor: 'inquiry' });
      closeSheet(true);
    } else if (k === 'pricing') {
      /* v243 — 허브 시트를 요금표 시트로 교체(같은 시트 프레임 · 히스토리 항목 유지) */
      openPricing243(ctx);
    }
  };
  bodyEl.querySelectorAll('[data-hub]').forEach((b) => b.addEventListener('click', () => go(b.dataset.hub)));
  /* 포커스는 시트 첫 항목으로 */
  setTimeout(() => {
    try {
      if (isOpen() && wrap.classList.contains('hub231')) {
        const first = bodyEl.querySelector('.hub-item');
        if (first) first.focus({ preventScroll: true });
      }
    } catch (_) {}
  }, 120);
}

/* ---------- v243 — 이용 요금 시트 (홈에서 옮긴 요금표) ----------
   홈 화면을 미니멀하게 정리하기 위해 홈의 딥네이비 요금 블록(3행·무료 평가 정의 문장·포인트/유효기간·환불 정책)을
   이 시트로 그대로 옮겼다. ＋ 시트의 '이용 요금 보기' 행에서 열린다.
   · 요금 행 탭 → 홈에서 누르던 것과 같은 동선: 예약 가능한 선생님이 있으면 bookOrConsult(plan)
     (10회권 pack 은 _pendingBookPlan 으로 찾기 → 상세 → 예약까지 product:'pack' 유지),
     아직 없으면 상담 폼을 펼친 상담 화면으로 보낸다.
   · '환불 정책 · 문의 보기' → openPolicy 시트. */
export function openPricing243(ctx) {
  const bookable = ctx.hasBookable();
  const row = (plan, id, l, lsub, r, rsub) => `<button class="price-row" type="button" data-pricing-plan="${plan}" id="${id}">`
    + `<span class="l"><b>${l}</b><span>${lsub}</span></span>`
    + `<span class="r"><b>${r}</b><span>${rsub}</span></span></button>`;
  openSheet('이용 요금',
    `<section class="sec home-price220 pricing243" id="pricingSheet243" aria-label="이용 요금">
      <div class="price-card" id="pricingCard243">
        <h3>가격은 이게 전부예요</h3>
        <p class="price-meta225">VAT 포함 · 이동비·주차비 없음 · 결제일부터 90일 · 방문 24시간 전 100% 환불</p>
        <button class="price-policy" type="button" id="pricingPolicy243">환불 정책 · 문의 보기 ${icon('chev-right', { size: 13, stroke: 2 })}</button>
        ${bookable ? '' : '<p class="price-prehint225">지금 누르면 상담 신청으로 이어져요</p>'}
        <div class="price-rows">
          ${row('eval', 'pricingPlanEval243', '첫 방문 무료 평가 40분', '움직임·근력·균형 평가', '신규 가입 쿠폰', '휴대폰 번호 기준 1회')}
          ${row('once', 'pricingPlanOnce243', '방문 재활 1회', '60분 · 맞춤 운동 1회', `${won(BRAND.price)}원`, '회당 결제')}
          <button class="price-row" type="button" data-pricing-plan="pack" id="pricingPlanPack243">
            <span class="l"><b>10회 이용권</b><span class="price-pack-meta227">60분 × 10회 · <span class="nw227">회당 ${won(BRAND.price)}원</span></span></span>
            <span class="r"><b>${won(BRAND.pack10)}원</b><span>완주 시 ${won(BRAND.reward)}P</span></span>
          </button>
        </div>
        <p class="price-coupon-note242" id="pricingEvalNote243">${icon('ticket', { size: 14, stroke: 2 })}<span>${FREE_EVAL_SENTENCE}</span></p>
        <details class="price-rule-more219" id="pricingRules243">
          <summary>포인트 · 유효기간 안내 <span aria-hidden="true">+</span></summary>
          <div class="price-rule198" id="pricingRulesBody243">
            <p id="pricingPointRule243"><b>포인트</b> 10회를 마치고 결제가 확정되면 7일 뒤 ${won(BRAND.reward)}P · 결제 금액의 30%까지 사용 · 12개월 유효</p>
            <p id="pricingValidDates243"><b>이용권 유효기간</b> 구매 후 90일 · <b>포인트 유효기간</b> 적립 후 12개월</p>
          </div>
        </details>
      </div>
    </section>`);
  /* 허브(.hub231)에서 교체되어 열리면 탭 버튼의 펼침 상태를 내린다 */
  try { const ts = document.getElementById('tabStart'); if (ts) ts.setAttribute('aria-expanded', 'false'); } catch (_) {}
  setTimeout(() => { try { if (isOpen()) closeBtn.focus({ preventScroll: true }); } catch (_) {} }, 90);
  const policy = bodyEl.querySelector('#pricingPolicy243');
  if (policy) policy.addEventListener('click', () => openPolicy(ctx));
  bodyEl.querySelectorAll('[data-pricing-plan]').forEach((b) => b.addEventListener('click', () => {
    const planId = ['eval', 'once', 'pack', 'pass'].includes(b.dataset.pricingPlan) ? b.dataset.pricingPlan : 'eval';
    if (!ctx.hasBookable()) {
      ctx.state.consult = Object.assign({}, ctx.state.consult, { planId, type: consultTypeForPlan(planId), _formOpen211: true });
      ctx.state._consultKeepPlan = true;
      ctx.state._consultKeepForm = true;
      ctx.go('consult', { anchor: 'inquiry' });
      closeSheet(true);
      return;
    }
    /* 예약 가능한 선생님이 1명이면 그 선생님 예약으로, 여럿이면 찾기로(선택 상품 _pendingBookPlan 유지) */
    ctx.bookOrConsult(planId);
    closeSheet(true);
  }));
}

/* ---------- 지역 선택 (홈) ---------- */
export function openRegion(ctx) {
  /* v168 · 활동 중 선생님이 없으면(모두 심사 중) '바로 예약' 대신 '상담 가능'으로 안내 */
  openSheet('방문 지역을 골라 주세요',
    `<p class="sheet-lead">${REGION_SHEET_LEAD()}</p>`
    + '<div class="fgroup"><div class="opts" id="locOpts">'
    + REGIONS.map((r) => { const sub = r.id === 'all' ? '' : regionSubOf(r); return `<button class="chip" type="button" data-loc="${r.id}" aria-pressed="${ctx.state.homeRegion === r.id}">${r.label}${sub ? ` <small>${sub}</small>` : ''}</button>`; }).join('')
    + '</div></div>');
  bodyEl.querySelectorAll('[data-loc]').forEach((c) => c.addEventListener('click', () => {
    const r = ctx.region(c.dataset.loc);
    if (r.status !== 'open') { closeSheet(); openNotify(ctx, r.label); return; }
    /* v176 — 홈에서 고른 지역(전체 지역 포함)을 홈 헤더·추천 목록·찾기 필터에 한 번에 동기화 */
    ctx.state.homeRegion = c.dataset.loc;
    if (ctx.state.find) { ctx.state.find.region = c.dataset.loc; ctx.state.find.q = ''; ctx.state.find.showAll = false; }
    ctx.state._findFavKeep = false;
    ctx.save();
    closeSheet();
    ctx.rerender();
  }));
}

/* ---------- 예약 오픈 안내 신청 (지역 오픈 전 · source region-notice) ---------- */
export function openNotify(ctx, regionName) {
  let agreed = false;
  openSheet(`${regionName} 소식이 생기면 알려드릴게요`,
    `<p class="sheet-lead">${regionName}는 아직 준비 중이에요. 예약이 열리면 휴대폰으로 가장 먼저 알려드려요.</p>`
    + '<div class="field" id="fNotify"><label for="inNotify">휴대폰 번호</label>'
    + '<input id="inNotify" type="tel" inputmode="numeric" placeholder="010-0000-0000" autocomplete="tel"><p class="err">휴대폰 번호를 정확히 입력해 주세요</p>'
    + '<p class="sheet-help225">알림을 받을 번호예요</p></div>'
    /* v173 — 예약 오픈 안내 신청에도 필수 개인정보 수집·이용 동의를 받는다 */
    + '<button class="agree" type="button" id="notifyAgree" aria-pressed="false" style="margin-bottom:12px"><span class="check">' + icon('check', { size: 13, stroke: 3 }) + '</span><span>예약 오픈 안내·연락을 위한 개인정보(휴대폰 번호) 수집·이용에 동의해요<small>예약이 열릴 때 알림·안내에만 사용해요</small></span></button>',
    '<button class="btn" type="button" id="notifySubmit">알림 받기</button>');
  bodyEl.querySelector('#notifyAgree').addEventListener('click', () => { agreed = !agreed; bodyEl.querySelector('#notifyAgree').setAttribute('aria-pressed', String(agreed)); });
  wrap.querySelector('#notifySubmit').addEventListener('click', () => {
    const wrapEl = bodyEl.querySelector('#fNotify');
    const v = bodyEl.querySelector('#inNotify').value.trim();
    const ok = /^01[0-9]-?\d{3,4}-?\d{4}$/.test(v.replace(/\s/g, ''));
    wrapEl.classList.toggle('invalid', !ok);
    if (!ok) return;
    if (!agreed) { ctx.toast('개인정보 수집·이용 동의가 필요해요'); return; }
    const phone = normPhone(v);
    const list = ctx.state.regionNotice || (ctx.state.regionNotice = []);
    /* v235 — 같은 번호·같은 지역의 알림 신청은 한 번만 보낸다(중복 신청 방지) */
    if (list.some((x) => x && normPhone(x.phone) === phone && x.region === regionName)) { ctx.toast('이미 신청했어요. 소식이 생기면 가장 먼저 알려드릴게요'); return; }
    list.unshift({ region: regionName, phone, at: new Date().toISOString() });
    ctx.state.regionNotice = list.slice(0, 20);
    ctx.save();
    const btn = wrap.querySelector('#notifySubmit');
    if (btn) { btn.disabled = true; btn.textContent = '전달 중…'; }
    api.intakeBooking({
      name: '예약 오픈 안내 신청', phone, region: regionName, symptoms: `[예약 오픈 안내] ${regionName} 예약 오픈 안내 신청`,
      wishTime: regionName, passId: 'consult', passName: '예약 오픈 안내', field: '예약 오픈 안내 신청', note: `${regionName} 예약 오픈 안내 신청`, source: 'region-notice',
    }).then(() => {
      closeSheet();
      ctx.toast(`${regionName} 소식이 생기면 가장 먼저 알려드릴게요`);
    }).catch(() => {
      closeSheet();
      ctx.toast('지금은 신청이 전달되지 않았어요. 잠시 뒤 다시 눌러 주세요');
      ctx.rerender();
    });
  });
}

/* ---------- v230 — S0(승인 선생님 0명) 홈 '선생님 선택하기' 안내 시트 ----------
   v228 의 홈 상태 1줄(#homeS0Strip228)을 없애고, S0일 때만 주 버튼을 탭하면 이 시트를 띄운다.
   승인 선생님이 1명 이상 생기면(S1+) 홈은 곧바로 찾기로 이동하므로 이 시트는 뜨지 않는다. */
export function openS0Pick230(ctx) {
  openSheet('지금은 합류 선생님 확인 중이에요',
    '<div id="s0Pick230">'
    + '<p class="sheet-lead s0pick230-lead" id="s0PickLead230">지금은 확인을 마친 선생님이 아직 없어요. 상담 신청이나 소식 받기를 남기실 수 있어요.</p>'
    + '<div class="s0pick230-btns">'
    + `<button class="btn" type="button" id="s0PickNotify230">${icon('bell', { size: 18, stroke: 2 })}합류 소식 받기</button>`
    + `<button class="btn soft" type="button" id="s0PickConsult230">${icon('chat', { size: 18, stroke: 2 })}상담 신청하기</button>`
    + `<button class="btn line" type="button" id="s0PickBrowse230">${icon('users', { size: 18, stroke: 2 })}둘러보기</button>`
    + '</div>'
    + '<p class="s0pick230-note">선생님이 합류하면 찾기 탭에 바로 보여 드려요.</p>'
    + '</div>');
  const notify = bodyEl.querySelector('#s0PickNotify230');
  if (notify) notify.addEventListener('click', () => {
    closeSheet();
    openSupplyNotify(ctx, { source: 'supply-notice', field: '전체 분야', region: '일산동구·파주', state: supplyState() });
  });
  const consult = bodyEl.querySelector('#s0PickConsult230');
  if (consult) consult.addEventListener('click', () => {
    /* v218 — 상담 화면에서 이름·연락처 폼을 펼친 채 문의 앵커로 이동(home 의 consult 동선과 같다) */
    ctx.state.consult = Object.assign({}, ctx.state.consult, { planId: 'eval', type: '첫 방문 평가', _formOpen211: true });
    ctx.state._consultKeepPlan = true;
    ctx.state._consultKeepForm = true;
    closeSheet();
    ctx.go('consult', { anchor: 'inquiry' });
  });
  const browse = bodyEl.querySelector('#s0PickBrowse230');
  if (browse) browse.addEventListener('click', () => {
    /* 둘러보기 — 찾기 화면(예시 프로필·분야 안내)으로 */
    closeSheet();
    ctx.go('find');
  });
}

/* ---------- v225 — 합류·분야 소식 알림 시트 (source: supply-notice / cond-notice · 서버 변경 0, 기존 intakeBooking payload 재사용) ---------- */
export function openSupplyNotify(ctx, opts) {
  const o = opts || {};
  const source = o.source === 'cond-notice' ? 'cond-notice' : 'supply-notice';
  const field = String(o.field || '전체 분야');
  const region = String(o.region || '일산동구·파주');
  const title = source === 'cond-notice' ? `${field} 선생님이 합류하면 알려드려요` : '합류하면 가장 먼저 알려드려요';
  const lead = source === 'cond-notice'
    ? `아직 확인을 마친 ${field} 선생님이 없어요. 합류하면 가장 먼저 알려드려요. 예약이 열리면 신규 가입 시 무료 평가 쿠폰이 적용돼요.`
    : '선택한 지역·분야에 맞는 선생님이 합류하면 가장 먼저 알려드려요. 예약이 열리면 신규 가입 시 무료 평가 쿠폰이 적용돼요.';
  const note = source === 'cond-notice' ? `${field} 선생님 합류 알림 신청` : `S0 합류 소식 신청 · ${field} · ${region}`;
  let agreed = false;
  openSheet(title,
    `<p class="sheet-lead">${escHtml(lead)}</p>`
    + `<p class="sheet-lead sheet-ctx225"><b>${escHtml(region)}</b> · ${escHtml(field)}</p>`
    + '<div class="field" id="fSupplyNotify"><label for="inSupplyNotify">휴대폰 번호</label>'
    + '<input id="inSupplyNotify" type="tel" inputmode="numeric" placeholder="010-0000-0000" autocomplete="tel"><p class="err">휴대폰 번호를 정확히 입력해 주세요</p>'
    + '<p class="sheet-help225">알림을 받을 번호예요</p></div>'
    + '<button class="agree" type="button" id="supplyNotifyAgree" aria-pressed="false" style="margin-bottom:12px"><span class="check">' + icon('check', { size: 13, stroke: 3 }) + '</span><span>예약 오픈 안내·연락을 위한 개인정보(휴대폰 번호) 수집·이용에 동의해요<small>예약이 열릴 때 알림·안내에만 사용해요</small></span></button>',
    '<button class="btn" type="button" id="supplyNotifySubmit">합류 소식 받기</button>'
    + '<button class="btn line" type="button" id="supplyNotifyConsult">상담으로 먼저 문의하기</button>');
  bodyEl.querySelector('#supplyNotifyAgree').addEventListener('click', () => { agreed = !agreed; bodyEl.querySelector('#supplyNotifyAgree').setAttribute('aria-pressed', String(agreed)); });
  wrap.querySelector('#supplyNotifySubmit').addEventListener('click', () => {
    const wrapEl = bodyEl.querySelector('#fSupplyNotify');
    const v = bodyEl.querySelector('#inSupplyNotify').value.trim();
    const ok = /^01[0-9]-?\d{3,4}-?\d{4}$/.test(v.replace(/\s/g, ''));
    wrapEl.classList.toggle('invalid', !ok);
    if (!ok) return;
    if (!agreed) { ctx.toast('개인정보 수집·이용 동의가 필요해요'); return; }
    const phone = normPhone(v);
    const list = ctx.state.teacherNotice || (ctx.state.teacherNotice = []);
    /* v235 — 같은 번호로 같은 분야·지역 소식을 이미 신청했으면 다시 보내지 않는다 */
    if (list.some((x) => x && normPhone(x.phone) === phone && x.source === source && x.field === field)) { ctx.toast('이미 신청했어요. 소식이 생기면 가장 먼저 알려드릴게요'); return; }
    list.unshift({ teacherId: '', teacherName: field, phone, source, field, region, at: new Date().toISOString() });
    ctx.state.teacherNotice = list.slice(0, 20);
    ctx.save();
    const btn = wrap.querySelector('#supplyNotifySubmit');
    if (btn) { btn.disabled = true; btn.textContent = '전달 중…'; }
    api.intakeBooking({
      name: '예약 오픈 안내 신청', phone, region, symptoms: `[${source === 'cond-notice' ? field + ' 합류' : '합류 소식'}] ${field}`,
      wishTime: field, passId: 'consult', passName: '합류 알림', field, note, source,
    }).then(() => {
      closeSheet();
      ctx.toast('신청했어요. 합류 소식이 생기면 가장 먼저 알려드릴게요');
    }).catch(() => {
      closeSheet();
      ctx.toast('지금은 신청이 전달되지 않았어요. 잠시 뒤 다시 눌러 주세요');
      ctx.rerender();
    });
  });
  wrap.querySelector('#supplyNotifyConsult').addEventListener('click', () => {
    closeSheet();
    /* v242 — 상담 맥락 칩: 분야를 보고 있던 경우 그 분야를 승계한다 */
    const f242 = field && field !== '전체 분야' ? field : '';
    ctx.state.consult = Object.assign({}, ctx.state.consult, { fieldCtx: f242, _formOpen211: true });
    ctx.state._consultKeepField = !!f242;
    ctx.state._consultKeepForm = true;
    ctx.go('consult', { push: true });
  });
}

/* ---------- v256 — 예약하기 시트 안 신뢰 3항목(홈 하단에서 옮김) ----------
   홈 하단 시트에 있던 '면허 확인 · 보험 예정 · 24시간 전 환불' 한 줄을 예약 시트 안으로 옮겼다(대표님 선택 A안).
   문구는 trustItems() 단일 소스(보험 미가입 insuranceActive:false 이면 '보험 예정', 면허 확인 전에는 '면허 확인' — 가입·확인으로 오인되는 문구 0).
   같은 내용은 이 카드 한 곳에서만 1회 보여 준다. */
function trustCard256() {
  return '<div class="trust-card256" id="tNotifyTrust256" role="list" aria-label="똑똑쌤 신뢰 기준">'
    + trustItems().map((t) => `<div class="trust-row256" role="listitem" data-trust="${escHtml(t.id)}">`
      + `<span class="trust-ic256" aria-hidden="true">${icon(t.icon, { size: 16, stroke: 2 })}</span>`
      + `<span class="trust-tx256"><b>${escHtml(t.chip || t.title)}</b><small>${escHtml(t.sub)}</small></span></div>`).join('')
    + '</div>';
}

/* ---------- v225 — 상세 알림 시트: 예시(S0 example-notice) · 확인 완료·예약 준비 중(S1 teacher-notice) ---------- */
export function openTeacherNotify(ctx, p) {
  const nm = (p && (p.shortName || p.name)) || '선생님';
  const approved = isPartnerApproved(p) || isPartnerBookable(p);
  const example = !approved;
  const source = example ? 'example-notice' : 'teacher-notice';
  const title = example ? '합류하면 가장 먼저 알려드려요' : '예약이 열리면 알려드릴게요';
  const lead = example
    ? '이 분야 선생님이 합류하면 가장 먼저 알려드려요. 예약이 열리면 신규 가입 시 무료 평가 쿠폰이 적용돼요.'
    : `${escHtml(nm)} 확인을 마쳤어요. 보험 가입이 끝나 예약·결제가 열리면 휴대폰으로 가장 먼저 알려드려요.`;
  const ctxLine = example
    ? `${escHtml((p && p.fieldLabel) || '')} · ${escHtml(((p && p.areas) || []).join(' · '))}`
    : `${escHtml(nm)} · ${escHtml((p && p.fieldLabel) || '')} · ${escHtml(((p && p.areas) || []).join(' · '))}`;
  const submitLabel = example ? '합류 소식 받기' : '예약 오픈 소식 받기';
  const note = example ? `예시 프로필 ${(p && p.fieldLabel) || ''} 합류 알림 신청` : `${nm} 예약 오픈 안내 신청 (신규 가입 시 무료 평가 쿠폰 안내)`;
  const okToast = example ? '신청했어요. 합류 소식이 생기면 가장 먼저 알려드릴게요' : '신청했어요. 예약이 열리면 가장 먼저 알려드릴게요';
  let agreed = false;
  openSheet(title,
    `<p class="sheet-lead">${lead}</p>`
    + `<p class="sheet-lead sheet-ctx225"><b>${ctxLine}</b></p>`
    + trustCard256()
    + '<div class="field" id="fTNotify"><label for="inTNotify">휴대폰 번호</label>'
    + '<input id="inTNotify" type="tel" inputmode="numeric" placeholder="010-0000-0000" autocomplete="tel"><p class="err">휴대폰 번호를 정확히 입력해 주세요</p>'
    + '<p class="sheet-help225">알림을 받을 번호예요</p></div>'
    + '<button class="agree" type="button" id="tNotifyAgree" aria-pressed="false" style="margin-bottom:12px"><span class="check">' + icon('check', { size: 13, stroke: 3 }) + '</span><span>예약 오픈 안내·연락을 위한 개인정보(휴대폰 번호) 수집·이용에 동의해요<small>예약이 열릴 때 알림·안내에만 사용해요</small></span></button>',
    `<button class="btn" type="button" id="tNotifySubmit">${submitLabel}</button>`
    + '<button class="btn line" type="button" id="tNotifyConsult">상담으로 먼저 문의하기</button>');
  bodyEl.querySelector('#tNotifyAgree').addEventListener('click', () => { agreed = !agreed; bodyEl.querySelector('#tNotifyAgree').setAttribute('aria-pressed', String(agreed)); });
  wrap.querySelector('#tNotifySubmit').addEventListener('click', () => {
    const wrapEl = bodyEl.querySelector('#fTNotify');
    const v = bodyEl.querySelector('#inTNotify').value.trim();
    const ok = /^01[0-9]-?\d{3,4}-?\d{4}$/.test(v.replace(/\s/g, ''));
    wrapEl.classList.toggle('invalid', !ok);
    if (!ok) return;
    if (!agreed) { ctx.toast('개인정보 수집·이용 동의가 필요해요'); return; }
    const phone = normPhone(v);
    const list = ctx.state.teacherNotice || (ctx.state.teacherNotice = []);
    /* v235 — 같은 번호로 같은 선생님·분야 소식을 이미 신청했으면 다시 보내지 않는다 */
    if (list.some((x) => x && normPhone(x.phone) === phone && x.source === source && x.teacherId === ((p && p.id) || '') && x.field === ((p && p.fieldLabel) || ''))) { ctx.toast(example ? '이미 신청했어요. 소식이 생기면 가장 먼저 알려드릴게요' : '이미 신청했어요. 예약이 열리면 가장 먼저 알려드릴게요'); return; }
    list.unshift({ teacherId: (p && p.id) || '', teacherName: nm, phone, source, field: (p && p.fieldLabel) || '', recordType: source, at: new Date().toISOString() });
    ctx.state.teacherNotice = list.slice(0, 20);
    ctx.save();
    const btn = wrap.querySelector('#tNotifySubmit');
    if (btn) { btn.disabled = true; btn.textContent = '전달 중…'; }
    api.intakeBooking({
      name: '예약 오픈 안내 신청', phone, region: ((p && (p.areas || [])[0]) || '일산동구'), symptoms: `[${example ? '합류 알림' : '예약 오픈 안내'}] ${nm}`,
      wishTime: nm, passId: 'consult', passName: example ? '합류 알림' : '예약 오픈 안내', field: (p && p.fieldLabel) || '예약 오픈 안내 신청', note, source,
    }).then(() => {
      closeSheet();
      ctx.toast(okToast);
    }).catch(() => {
      closeSheet();
      ctx.toast('지금은 신청이 전달되지 않았어요. 잠시 뒤 다시 눌러 주세요');
      ctx.rerender();
    });
  });
  wrap.querySelector('#tNotifyConsult').addEventListener('click', () => {
    closeSheet();
    const pfT = (p && (condLabelOf(p.field) || p.fieldLabel)) || '';
    ctx.state.consult.teacherId = (p && p.id) || null;
    ctx.state.consult.planId = '';
    ctx.state.consult.fieldCtx = pfT;
    ctx.state._consultKeepField = !!pfT;
    ctx.state._consultKeepTeacher = true;
    ctx.go('consult', { push: true });
  });
}

/* ---------- 찾기 필터 (v225 — 문토 f_06: 재설정 · 필터 · ✕ 헤더 / 지역·직종·분야·방문 시기 / 하단 결과 N명 보기) ---------- */
function filterDraftCount(ctx, d, isS2plus) {
  const cond = normalizeCond(d.cond);
  let list = realPartners().slice();
  if (d.region !== 'all') { const rl = ctx.region(d.region).label; list = list.filter((p) => p.areas.includes(rl)); }
  if (cond !== '전체') list = list.filter((p) => (cond === ORTHO_COND ? isOrthoPartner(p) : (p.field === cond || p.fieldLabel === cond)));
  if (d.license && d.license !== '전체') list = list.filter((p) => String(p.license || '').includes(d.license));
  if (isS2plus && d.day !== '전체') { const dow = ['일', '월', '화', '수', '목', '금', '토'].indexOf(d.day); if (dow >= 0) list = list.filter((p) => p.days.includes(dow)); }
  if (isS2plus && d.time !== '전체') list = list.filter((p) => (p.times || []).includes(d.time));
  return list.length;
}

export function openFilter(ctx) {
  const f = ctx.state.find;
  if (!f.license) f.license = '전체';
  const state = supplyState();
  const isS2plus = state === SUPPLY_STATE.S2 || state === SUPPLY_STATE.S3;
  const applied = () => JSON.stringify({ region: f.region, license: f.license, cond: normalizeCond(f.cond), day: f.day, time: f.time });
  const draft = { region: f.region, license: f.license, cond: normalizeCond(f.cond), day: f.day, time: f.time };
  const defaults = { region: 'all', license: '전체', cond: '전체', day: '전체', time: '전체' };
  const opt = (key, val, label, dis) => `<button class="fopt225" type="button" data-fkey="${key}" data-fval="${escHtml(val)}" aria-pressed="${draft[key] === val}"${dis ? ' disabled aria-disabled="true"' : ''}>${escHtml(label)}</button>`;
  const condOpts = [{ id: '전체', label: '전체' }, ...CONDS.map((c) => ({ id: c.id, label: c.label }))];
  const dis = !isS2plus ? ' disabled aria-disabled="true"' : '';

  openSheet('필터',
    '<div class="fs225-head">'
    + '<b class="fs225-title" id="fsTitle225" aria-hidden="true">필터</b>'
    + `<button class="fs225-reset is-off" type="button" id="fsReset225">재설정</button>`
    + `<button class="fs225-close" type="button" id="fsClose225" aria-label="필터 닫기">${icon('close', { size: 22, stroke: 1.8 })}</button>`
    + '</div>'
    + '<div class="fs225-body" id="fsBody225">'
    + '<div class="fs225-group"><h4>지역</h4><div class="fs225-opts" role="group" aria-label="지역 선택">'
    + opt('region', 'all', '전체', '') + opt('region', 'ilsandong', '일산동구', '') + opt('region', 'paju', '파주', '')
    + '</div><p class="fs225-cap">덕양구·일산서구는 준비 중이에요. <button class="fs225-link" type="button" id="fsRegionMore">예약 오픈 안내 받기 ›</button></p></div>'
    + '<div class="fs225-group"><h4>직종</h4><div class="fs225-opts" role="group" aria-label="직종 선택">'
    + opt('license', '전체', '전체', '') + opt('license', '물리치료사', '물리치료사', '') + opt('license', '작업치료사', '작업치료사', '')
    + '</div><p class="fs225-cap">둘 다 국가면허를 가진 선생님이에요</p></div>'
    + '<div class="fs225-group"><h4>전문 분야</h4><div class="fs225-opts" role="group" aria-label="전문 분야 선택">'
    + condOpts.map((c) => opt('cond', c.id, c.label, '')).join('')
    + '</div></div>'
    + `<div class="fs225-group${isS2plus ? '' : ' is-locked'}" id="fsVisitGroup225"><h4>방문 가능 시기 <small>${isS2plus ? '선생님이 가능한 요일만 보여요' : '예약이 열리면 고를 수 있어요'}</small></h4>`
    + `<p class="fs225-sub">가능 요일</p><div class="fs225-opts" role="group" aria-label="가능 요일">${FILTERS.day.options.map((o) => opt('day', o, o, dis)).join('')}</div>`
    + `<p class="fs225-sub">시간대</p><div class="fs225-opts" role="group" aria-label="시간대">${FILTERS.time.options.map((o) => opt('time', o, o, dis)).join('')}</div>`
    + (isS2plus ? '' : '<p class="fs225-cap">보험 가입·예약 오픈 후 고를 수 있어요</p>')
    + '</div>'
    + '</div>'
    + `<div class="fs225-foot"><button class="btn" type="button" id="filterApply">결과 ${filterDraftCount(ctx, draft, isS2plus)}명 보기</button></div>`);
  try { wrap.classList.add('fs225'); const se = wrap.querySelector('.sheet'); if (se) se.classList.add('fs225'); } catch (_) {}

  const resetBtn = bodyEl.querySelector('#fsReset225');
  const applyBtn = bodyEl.querySelector('#filterApply');
  const paint = () => {
    bodyEl.querySelectorAll('[data-fkey]').forEach((b) => b.setAttribute('aria-pressed', String(draft[b.dataset.fkey] === b.dataset.fval)));
    if (resetBtn) resetBtn.classList.toggle('is-off', JSON.stringify(draft) === applied());
    if (applyBtn) applyBtn.textContent = `결과 ${filterDraftCount(ctx, draft, isS2plus)}명 보기`;
  };
  bodyEl.querySelectorAll('[data-fkey]').forEach((b) => b.addEventListener('click', () => {
    if (b.disabled) return;
    draft[b.dataset.fkey] = b.dataset.fval;
    paint();
  }));
  if (resetBtn) resetBtn.addEventListener('click', () => {
    if (resetBtn.classList.contains('is-off')) return;
    Object.assign(draft, defaults);
    paint();
  });
  const closeEl = bodyEl.querySelector('#fsClose225');
  if (closeEl) closeEl.addEventListener('click', () => closeSheet());
  const regMore = bodyEl.querySelector('#fsRegionMore');
  if (regMore) regMore.addEventListener('click', () => { closeSheet(); openRegion(ctx); });
  if (applyBtn) applyBtn.addEventListener('click', () => {
    ctx.state.find.region = draft.region;
    ctx.state.find.license = draft.license;
    ctx.state.find.cond = draft.cond;
    ctx.state.find.day = draft.day;
    ctx.state.find.time = draft.time;
    if (draft.region === 'all') { /* 홈 지역 선택은 유지 */ } else { const rr = ctx.region(draft.region); if (rr && rr.status === 'open') ctx.state.homeRegion = draft.region; }
    ctx.state.find.showAll = false;
    ctx.save();
    closeSheet();
    ctx.rerender();
  });
  paint();
}

/* ---------- 찾기 정렬 ---------- */
export function openSort(ctx) {
  openSheet('정렬 기준', '<div class="fgroup"><div class="opts" id="sortOpts">'
    + SORTS.map((s) => `<button class="chip" type="button" data-sort="${s.id}" aria-pressed="${ctx.state.find.sort === s.id}">${s.label}</button>`).join('')
    + '</div></div><p class="sort-geo-note" id="sortGeoNote" hidden>거리순은 내 위치가 있어야 정렬돼요. 위치 권한을 허용하면 가까운 지역 순으로 보여드려요.</p>');
  const geoNote = bodyEl.querySelector('#sortGeoNote');
  bodyEl.querySelectorAll('[data-sort]').forEach((c) => c.addEventListener('click', () => {
    const s = c.dataset.sort;
    /* v173 — 위치가 없는데 '거리순'을 고르면 아무 반응이 없던 문제: 위치 확인을 바로 요청하고, 허용되면 거리순으로 정렬한다
       v182 — 거부·미지원이면 시트가 그대로 남았는데 아무 안내도 없이 막히지 않도록 시트 안에 이유와 다음 행동을 적는다 */
    const g = ctx.state.gps;
    if (s === 'distance' && !(g && (g.lat || g.lng))) {
      if (!navigator.geolocation) {
        if (geoNote) { geoNote.hidden = false; geoNote.textContent = '이 기기에서는 위치를 사용할 수 없어요. 가나다순이나 추천순을 골라 주세요.'; }
        ctx.toast('이 기기에서는 위치를 사용할 수 없어요'); return;
      }
      if (geoNote) { geoNote.hidden = false; geoNote.textContent = '내 위치를 확인하고 있어요…'; }
      ctx.toast('내 위치를 확인하고 있어요');
      navigator.geolocation.getCurrentPosition((pos) => {
        ctx.state.gps = { lat: pos.coords.latitude, lng: pos.coords.longitude, at: Date.now() };
        ctx.state.find.sort = 'distance';
        ctx.save(); closeSheet(); ctx.rerender();
        ctx.toast('가까운 지역 순으로 정렬했어요');
      }, () => {
        if (geoNote) { geoNote.hidden = false; geoNote.textContent = '위치 권한이 꺼져 있어 거리순으로 정렬하지 못했어요. 기기 설정에서 위치 권한을 허용하거나 다른 정렬을 골라 주세요.'; }
        ctx.toast('위치 권한을 허용하면 거리순으로 볼 수 있어요');
      }, { enableHighAccuracy: false, timeout: 8000, maximumAge: 60000 });
      return;
    }
    ctx.state.find.sort = s; ctx.save(); closeSheet(); ctx.rerender();
  }));
}

/* ---------- 담당 선생님 변경 (예약) — 선택한 방문 지역이 가능한 선생님만 ---------- */
export function openPartnerPick(ctx, onPick) {
  const regId = (ctx.state.find && ctx.state.find.region && ctx.state.find.region !== 'all') ? ctx.state.find.region : ctx.state.homeRegion;
  const reg = REGIONS.find((r) => r.id === regId) || null;
  const regLbl = reg && reg.status === 'open' ? reg.label : '';
  let list = regLbl ? PARTNERS.filter((p) => p.areas.includes(regLbl)) : PARTNERS;
  if (!list.length) list = PARTNERS;
  openSheet('담당 선생님 변경',
    (regLbl ? `<p class="sheet-lead">${regLbl} 방문이 가능한 선생님만 보여드려요.</p>` : '')
    + '<div class="card rows">'
    + list.map((p) => `<button class="row" type="button" data-bk-partner="${p.id}" style="width:100%;background:none;text-align:left;min-height:56px">`
      + `<span class="k" style="flex:1">${escHtml(p.name)}<br><small style="color:var(--sub);font-weight: 600">${escHtml(p.fieldLabel)} · ${escHtml(p.areas.join(' · '))}</small></span>`
      + `<span class="v">${p.id === ctx.state.booking.partnerId ? '선택됨' : '선택'}</span></button>`).join('')
    + '</div>');
  bodyEl.querySelectorAll('[data-bk-partner]').forEach((b) => b.addEventListener('click', () => {
    onPick(b.dataset.bkPartner);
    closeSheet();
  }));
}

/* ---------- 사진·영상 보내기 안내 ---------- */
export function openAttach(ctx) {
  openSheet('사진·영상 보내기',
    '<p class="sheet-lead">운동 자세 영상이나 집 안 동선 사진은 앱 채팅에 아직 첨부할 수 없어요. 지금은 카카오톡 채널로 보내 주시면 담당 선생님이 확인해요.</p>'
    + `<a class="btn" href="${BRAND.kakaoUrl}" target="_blank" rel="noopener" style="background:#FEE500;color:#191919">${icon('chat', { size: 19, stroke: 2 })}카카오톡 채널로 보내기</a>`
    + '<button class="btn line" type="button" id="attachCopy" style="margin-top:9px">채팅에 글로 설명하기</button>'
    + '<button class="btn soft" type="button" id="attachClose" style="margin-top:9px">확인했어요</button>');
  bodyEl.querySelector('#attachClose').addEventListener('click', () => closeSheet());
  bodyEl.querySelector('#attachCopy').addEventListener('click', () => { closeSheet(); ctx.toast('채팅 입력창에 어떤 사진인지 글로 적어 보내 주세요'); });
}

/* ---------- 상담 안내 (v242 — 채팅 → 상담 명칭 통일) ---------- */
export function openChatInfo(ctx) {
  const rows = [
    ['chat', '선생님과 직접 이야기해요', '예약이 확정된 뒤 방문 전후 궁금한 점, 운동 방법, 상태 변화를 담당 선생님과 상담해요.'],
    ['timer', '답변 시간', '방문 중에는 답변이 늦을 수 있어요. 보통 당일 안에 답해 드립니다.'],
    ['shield', '안전 기준', '통증이 심하거나 응급 상황이면 상담보다 의료기관·<a class="tel-link" href="tel:119">119</a>가 먼저예요. 상담은 진단·치료를 대신하지 않습니다.'],
    ['users', '고객센터와 나눠요', '가격·결제·환불·일정 확정은 상담팀 대화방의 카카오 문의나 전화로 답변받기로 처리해요. 개인 전화번호는 주고받지 않습니다.'],
  ].map(([ic, b, s]) => `<div class="cred"><span class="ic">${icon(ic, { size: 20 })}</span><div><b>${b}</b><span>${s}</span></div></div>`).join('');
  openSheet('상담 안내', `<div class="card">${rows}</div>`
    + '<button class="btn soft" type="button" id="chatToConsult" style="margin-top:16px">고객센터에 문의하기</button>');
  bodyEl.querySelector('#chatToConsult').addEventListener('click', () => { closeSheet(); ctx.go('consult'); });
}

/* ---------- 취소·환불 정책 ---------- */
export function openPolicy(ctx) {
  const vd212 = store.validityDates212();
  const rows = [
    ['방문 24시간 전까지', '100% 환불'],
    ['방문 24시간 이내 취소', '이용권 1회 차감'],
    ['노쇼 (연락 없는 부재)', '이용권 1회 차감'],
    ['이용권 만료일', `결제일 + 90일 (오늘 결제 시 ${vd212.passLabel}까지)`],
    ['포인트 만료', `적립일 + 12개월 (오늘 적립 시 ${vd212.pointLabel}까지) · 10회 완주·결제 확정 7일 뒤 적립 · 결제액 최대 30% 사용`],
    ['신규 가입 쿠폰', '무료 평가 40분 · 신규 가입 시 적용 · 휴대폰 번호 기준 1회 · 예약 확정 후 30일'],
  ].map(([k, v]) => `<div class="row"><span class="k">${k}</span><span class="v">${v}</span></div>`).join('');
  openSheet('취소·환불 정책', `<div class="card rows">${rows}</div>`
    + '<p class="sheet-lead" style="margin-top:16px">선생님 사정으로 취소되는 경우 전액 환불 또는 일정 변경 중 선택하실 수 있어요. 결제는 1회 90,000원, 10회 이용권 900,000원(완주 시 45,000P 적립)이며 고객이 따로 더 내는 비용은 없어요. 이용권 유효기간은 구매 후 90일, 무료 평가 쿠폰은 예약 확정 후 30일 이내에 사용해요. 카드 결제 취소·환불은 카드사 영업일 기준 3~5일이 걸릴 수 있어요.</p>'
    + '<button class="btn soft" type="button" id="policyRefundAsk" style="margin-top:12px">환불·취소 상담 신청하기</button>');
  const ask = bodyEl.querySelector('#policyRefundAsk');
  if (ask) ask.addEventListener('click', () => {
    ctx.state.consult.type = '환불 신청';
    closeSheet();
    ctx.go('consult', { anchor: 'inquiry' });
  });
}

/* ---------- 공지사항 ---------- */
export function openNotices(ctx) {
  const html = NOTICES.map((n) => `<div class="card" style="margin-bottom:10px">`
    + `<b style="display:block;font-size: var(--fs-15);color:var(--ink-title)">${n.pin ? '<span class="status-pill" style="margin-right:6px"><i></i>안내</span>' : ''}${n.title}</b>`
    + (n.date ? `<span class="notice-date212">${n.date}</span>` : '')
    + `<p style="margin-top:6px;font-size: var(--fs-14);color:var(--sub);line-height:1.65">${n.body}</p></div>`).join('');
  openSheet('공지사항', html);
}

/* ---------- 약관 · 정책 요약 ---------- */
export function openTerms(ctx) {
  const rows = TERMS.map((t) => `<div class="row"><span class="k" style="flex:0 0 84px">${t.k}</span><span class="v" style="text-align:left">${t.v}</span></div>`).join('');
  /* v176 — 개인정보 처리방침 등 안내 페이지는 같은 사이트의 pages/ 상대 경로로 통일 */
  const PAGES = 'pages/';
  openSheet('이용약관 · 정책', `<div class="card rows">${rows}</div>`
    + '<div class="card" style="margin-top:10px;padding:14px 16px"><b style="display:block;font-size: var(--fs-14);color: var(--ink)">개인정보 수집 항목</b>'
    + '<p style="margin:6px 0 0;font-size: var(--fs-13);color:var(--sub);line-height:1.65">회원·본인확인: 이름, 휴대폰 번호 · 로그인: 카카오 닉네임·카카오 회원번호(연결 시) · 예약: 방문 주소, 희망 일시, 증상·안심 옵션 · 상담·문의: 연락처, 문의 내용, 통화 희망 시간, 예약 오픈 안내 신청 · 자가 측정·몸 상태 기록: 불편감(0~10), 움직임 범위, 오늘의 통증(1~5), 오늘의 운동 체크, 낙상 위험 점수, 30초 의자 일어나기 횟수 · 방문 기록·리포트 · 결제·이용권·포인트 내역. 위치는 「현재 위치로 주소 채우기」를 선택할 때만 주소 입력 용도로 쓰고 저장하지 않아요.</p></div>'
    /* v197 — 개인정보 처리방침 v1.2(2026.12.26 시행): 민감정보 별도 선택 동의 · 가족 리포트 수신 동의·철회 */
    + '<div class="card" style="margin-top:10px;padding:14px 16px"><b style="display:block;font-size: var(--fs-14);color: var(--ink)">개인정보 처리방침 v1.2 <small style="font-weight:600;color:var(--sub)">· 2026.12.26 시행</small></b>'
    + `<p id="termsPrivacyVersion197" style="margin:6px 0 0;font-size: var(--fs-13);color:var(--sub);line-height:1.65">수술·진단 종류, 시기, 의사 주의사항 같은 건강 정보(민감정보)는 선택 입력이며 별도 선택 동의를 한 경우에만 받아요. 동의하지 않아도 상담·예약을 이용할 수 있어요. 가족 리포트 수신·공유 동의는 앱 내 설정에서 철회하거나 고객센터 <a class="tel-link" href="tel:${SUPPORT_TEL}">${SUPPORT_TEL}</a>로 요청할 수 있어요.</p></div>`
    + `<p class="sheet-lead" style="margin-top:14px">${BRAND.disclaimer}</p>`
    + `<div class="card rows" style="margin-top:6px">`
    + `<a class="row" href="${PAGES}privacy.html" target="_blank" rel="noopener noreferrer" style="text-decoration:none"><span class="k">개인정보 처리방침 전문</span><span class="v" style="color:var(--blue-d)">v1.2 열기</span></a>`
    + `<a class="row" href="${PAGES}account-deletion.html" target="_blank" rel="noopener noreferrer" style="text-decoration:none"><span class="k">계정 삭제 안내</span><span class="v" style="color:var(--blue-d)">열기</span></a>`
    + '</div>');
}

/* ---------- v249 — 약관 · 환불 (마이 최하단 한 줄 링크 '약관·환불'을 누르면 열리는 시트) ---------- */
export function openTermsRefund249(ctx) {
  openSheet('약관 · 환불',
    '<div class="card rows">'
    + '<button class="tr249" type="button" data-tr249="policy"><span class="k">취소·환불 정책</span><span class="v">보기</span></button>'
    + '<button class="tr249" type="button" data-tr249="terms"><span class="k">이용약관 · 정책</span><span class="v">보기</span></button>'
    + '<a class="tr249" href="pages/privacy.html" target="_blank" rel="noopener noreferrer"><span class="k">개인정보 처리방침</span><span class="v">v1.2 열기</span></a>'
    + '</div>'
    + '<p class="sheet-lead" style="margin-top:14px">방문 24시간 전까지 취소하면 100% 환불돼요. 24시간 이내 취소·노쇼는 이용권 1회가 차감돼요. 자세한 기준은 취소·환불 정책에서 확인해 주세요.</p>');
  bodyEl.querySelectorAll('[data-tr249]').forEach((b) => b.addEventListener('click', () => {
    if (b.dataset.tr249 === 'policy') openPolicy(ctx);
    else openTerms(ctx);
  }));
}

/* ---------- 사업자 정보 ---------- */
export function openBiz(ctx) {
  const b = BRAND.biz;
  openSheet('사업자 정보',
    '<div class="card rows">'
    + `<div class="row"><span class="k">상호</span><span class="v">${b.name}</span></div>`
    + `<div class="row"><span class="k">대표</span><span class="v">${b.ceo}</span></div>`
    + `<div class="row"><span class="k">사업자등록번호</span><span class="v">${b.regNo}</span></div>`
    + `<div class="row"><span class="k">통신판매업 신고</span><span class="v">${b.mailOrder}</span></div>`
    + `<div class="row"><span class="k">사업장 주소</span><span class="v">${b.addr}</span></div>`
    + `<div class="row"><span class="k">문의 방식</span><span class="v">카카오 채널 · 상담 신청</span></div>`
    + `<div class="row"><span class="k">고객센터</span><span class="v"><a class="tel-link" href="tel:${SUPPORT_TEL}">${SUPPORT_TEL}</a></span></div>`
    + `<div class="row"><span class="k">전화 안내</span><span class="v">문의 확인 후 똑똑쌤 상담팀이 전화</span></div>`
    + '</div>'
    + `<p class="sheet-lead" style="margin-top:16px">${BRAND.name}은 의료기관이 아니며, 진단·치료를 대신하지 않습니다. ${BRAND.disclaimer}</p>`);
}

/* ---------- 자가 측정 기록 ---------- */
export function openTools(ctx) {
  if (loginBlocked(ctx, '자가 측정 기록')) return;
  const t = ctx.state.tools;
  const recent = [t.fall ? `낙상 위험 ${t.fall}` : '', t.chair ? `의자 일어나기 ${t.chair}` : ''].filter(Boolean).join(' · ');
  const hist = (t.history || []).slice(0, 8).map((h) => `<div class="row"><span class="k">${h.label}</span><span class="v">${h.value}</span></div>`).join('');
  /* v240 — 마이 하단 '더 알아보기'(#myMore227)가 걷어내지면서 1분 자가 측정 두 가지 진입을 이 시트로 옮겼다 */
  openSheet('자가 측정 기록',
    (recent ? `<div class="card rows"><div class="row"><span class="k">최근 측정</span><span class="v">${recent}</span></div></div>`
      : '<p class="sheet-lead">아직 측정 기록이 없어요. 1분 자가 측정으로 지금 상태를 숫자로 확인해 보세요.</p>')
    + (hist ? `<p class="menu-head" style="margin:18px 4px 10px">측정 기록</p><div class="card rows">${hist}</div>` : '')
    + '<p class="menu-head" id="toolsSelfHead240" style="margin:18px 4px 10px">1분 자가 측정</p>'
    + '<div class="tool-grid" id="toolsSelfGrid240">'
    + `<button class="tool a" type="button" data-tool240="fall" id="toolFall240"><span class="ic">${icon('activity', { size: 22, stroke: 2 })}</span><b>낙상 위험<br>체크</b><span>5개 질문으로 위험도를 확인해요</span><span class="go">시작하기 ${icon('chev-right', { size: 14, stroke: 2.2 })}</span></button>`
    + `<button class="tool b" type="button" data-tool240="chair" id="toolChair240"><span class="ic">${icon('timer', { size: 22, stroke: 2 })}</span><b>30초 의자<br>일어나기</b><span>일어나는 횟수를 직접 세요</span><span class="go">측정하기 ${icon('chev-right', { size: 14, stroke: 2.2 })}</span></button>`
    + '</div>'
    + '<p class="sl-safety" id="toolsSafety240" style="margin-top:10px">통증·<wbr>어지러움·<wbr>호흡곤란이 있으면 바로 멈추고, 응급 시 <a class="tel-link" href="tel:119">119</a>에 연락하세요.</p>');
  bodyEl.querySelectorAll('[data-tool240]').forEach((b) => b.addEventListener('click', () => {
    if (b.dataset.tool240 === 'fall') openFallCheck(ctx); else openChairCheck(ctx);
  }));
}

/* ---------- 예약 내역 (실제 저장된 예약 + 영수증·환불·일정 변경·다시 예약) ---------- */
const STATUS_CLS = { requested: 'requested', confirmed: 'confirmed', canceled: 'none', completed: 'confirmed', noshow: 'none' };
const STATUS_KO = { requested: '예약 요청 · 선생님 확인 대기', confirmed: '예약 확정', canceled: '취소됨', completed: '방문 완료', noshow: '노쇼' };
const PLAN_OF = (ctx, id) => ctx.plan(id);

function bookingCard(ctx, b, active) {
  const p = ctx.partner(b.partnerId);
  const plan = PLAN_OF(ctx, b.planId);
  const st = STATUS_KO[b.status] || ctx.reservationStatus().label;
  const when = b.dateIso ? `${ctx.dateLabelIso(b.dateIso)} ${b.time || ''}`.trim() : '-';
  const paid = b.paymentStatus === 'paid';
  const usedPass = b.paymentStatus === 'pass';
  const canManage = active && (b.status === 'requested' || b.status === 'confirmed');
  const canRefund = paid && (b.status === 'requested' || b.status === 'confirmed');
  let payLine = '무료';
  if (paid) payLine = `결제 ${won(Number(b.amount) || 0)}원`;
  else if (usedPass) payLine = '이용권 1회 사용';
  else if (Number(b.amount)) payLine = `결제 ${won(Number(b.amount))}원`;
  const actions = [];
  if (paid) actions.push(`<button class="btn soft sm" type="button" data-bk-receipt="${b.id}">영수증</button>`);
  if (canRefund) actions.push(`<button class="btn line sm" type="button" data-bk-refund="${b.id}">환불 신청</button>`);
  if (canManage) actions.push(`<button class="btn line sm" type="button" data-bk-manage="${b.id}">일정 변경·취소</button>`);
  if (b.status === 'canceled' || b.status === 'completed' || b.status === 'noshow') actions.push(`<button class="btn soft sm" type="button" data-bk-again="${b.id}">다시 예약</button>`);
  if (b.status === 'completed') actions.push(`<button class="btn line sm" type="button" data-bk-review="${b.id}">${b.reviewed ? '후기 등록됨' : '후기 작성'}</button>`);
  if (b.status === 'completed') actions.push(`<button class="btn line sm" type="button" data-bk-visitdoc="${b.id}">방문 확인서</button>`);
  return `<div class="ff-row bk-card" data-booking-id="${b.id}">`
    + `<div class="ff-top"><b class="ff-title">${plan.name}</b>`
    + `<span class="status-pill status-pill--${STATUS_CLS[b.status] || 'requested'}" data-status-pill><i></i>${st}</span></div>`
    + `<p class="ff-meta">${escHtml(p.name)} · ${escHtml(when)}${b.addr ? `<br>${escHtml(b.addr)}` : ''}</p>`
    + `<p class="ff-sub">${b.id ? `예약번호 ${b.id}` : ''}${b.refundId ? ` · 환불 확인 중 (${b.refundId})` : ''} · ${payLine}</p>`
    + (actions.length ? `<div class="bk-acts" style="display:grid;grid-template-columns:repeat(${Math.min(actions.length, 3)},1fr);gap:6px;margin-top:8px">${actions.join('')}</div>` : '')
    + '</div>';
}

export function openBookings(ctx, filter) {
  /* v173 — 예약 내역에는 방문 주소·결제 정보가 들어가므로 비로그인(게스트·번호 미연결 카카오)에는 열지 않는다 */
  if (loginBlocked(ctx, '예약 내역')) return;
  const list = (ctx.state.bookings || []);
  if (!list.length) { ctx.toast('아직 예약 내역이 없어요'); return; }
  /* v238 — 문토 P0-1 상태 필터 칩 + 개수 (다크 필 = 선택) · 풀프레임 헤어라인 행 */
  const f = ['all', 'upcoming', 'done', 'canceled'].includes(filter) ? filter : 'all';
  const isOpen = (b) => b.status === 'requested' || b.status === 'confirmed';
  const isDone = (b) => b.status === 'completed';
  const isCancel = (b) => b.status === 'canceled' || b.status === 'noshow';
  const chips = statusChips([
    { key: 'all', label: '전체', count: list.length, active: f === 'all' },
    { key: 'upcoming', label: '예정', count: list.filter(isOpen).length, active: f === 'upcoming' },
    { key: 'done', label: '완료', count: list.filter(isDone).length, active: f === 'done' },
    { key: 'canceled', label: '취소·노쇼', count: list.filter(isCancel).length, active: f === 'canceled' },
  ], { id: 'bookingsChips238', label: '예약 상태 필터', attr: 'bkfilter' });
  const shown = f === 'all' ? list : list.filter((b) => (f === 'upcoming' ? isOpen(b) : f === 'done' ? isDone(b) : isCancel(b)));
  const rows = shown.length
    ? `<div class="ff-list ff-list--sheet" id="bookingsList238">${shown.map((b) => bookingCard(ctx, b, b.id === ctx.state.reservation.id)).join('')}</div>`
    : `<div class="sheet-empty" id="bookingsEmpty238"><span class="es-ic" aria-hidden="true">${icon('calendar', { size: 22, stroke: 2 })}</span><h3>이 상태의 예약이 없어요</h3><p>다른 상태를 눌러 보거나 전체 예약을 확인해 보세요.</p><button class="es-link" type="button" data-bkfilter="all">전체 예약 보기</button></div>`;
  openSheet('예약 내역', chips + rows
    + '<p class="sheet-lead" style="margin-top:14px">예약 상태는 선생님 확인 후 확정으로 바뀌어요. 로그인 상태면 <b>예약 상태 새로고침</b>으로 최신 상태를 확인할 수 있어요.</p>'
    + '<button class="btn soft" type="button" id="bookingsSync" style="margin-top:12px">예약 상태 새로고침</button>');
  bodyEl.querySelectorAll('[data-bkfilter]').forEach((el) => el.addEventListener('click', () => {
    openBookings(ctx, el.dataset.bkfilter);
  }));
  const findBk = (id) => (ctx.state.bookings || []).find((x) => x && x.id === id);
  bodyEl.querySelectorAll('[data-bk-receipt]').forEach((el) => el.addEventListener('click', () => {
    const b = findBk(el.dataset.bkReceipt); if (b) openReceipt(ctx, b);
  }));
  bodyEl.querySelectorAll('[data-bk-refund]').forEach((el) => el.addEventListener('click', () => {
    const b = findBk(el.dataset.bkRefund); if (b) openRefund(ctx, b);
  }));
  bodyEl.querySelectorAll('[data-bk-manage]').forEach((el) => el.addEventListener('click', () => openManage(ctx, el.dataset.bkManage)));
  bodyEl.querySelectorAll('[data-bk-again]').forEach((el) => el.addEventListener('click', () => {
    const b = findBk(el.dataset.bkAgain); if (!b) return;
    const prod = b.planId === 'pack' || b.planId === 'once' ? b.planId : 'eval';
    ctx.state.booking = { ...ctx.state.booking, partnerId: b.partnerId || 'A', product: ctx.state.evalUsed ? 'once' : prod, step: 1, dateIso: '', time: null, name: b.name || '', phone: b.phone || '', addr: b.addr || '', memo: b.memo || '', agree: false };
    closeSheet();
    /* v175 — 다시 예약도 심사 중 선생님이면 상담으로 분기 */
    ctx.bookOrConsult(ctx.state.evalUsed ? 'once' : prod);
  }));
  bodyEl.querySelectorAll('[data-bk-review]').forEach((el) => el.addEventListener('click', () => {
    const b = findBk(el.dataset.bkReview); if (b) openReview(ctx, b);
  }));
  bodyEl.querySelectorAll('[data-bk-visitdoc]').forEach((el) => el.addEventListener('click', () => {
    const b = findBk(el.dataset.bkVisitdoc); if (b) printVisitDoc(ctx, b);
  }));
  const sb = bodyEl.querySelector('#bookingsSync');
  if (sb) sb.addEventListener('click', () => {
    /* v172 — 예약 상태 새로고침은 로그인 후(GUEST_POLICY) */
    if (!ctx.user().loggedIn) { openLoginRequired(ctx, '예약 상태 새로고침'); return; }
    ctx.syncMine(true).then(() => { closeSheet(); });
  });
}

/* ---------- 이용권 · 포인트 ---------- */
export function openPasses(ctx) {
  if (loginBlocked(ctx, '내 이용권')) return;
  const list = ctx.state.passes || [];
  const html = list.length ? list.map((p) => {
    const st = p.status === 'active' ? '사용 가능' : '모두 사용';
    const used = Number(p.used) || 0;
    const usedIn = (ctx.state.bookings || []).filter((b) => b && b.passUseId === p.id).map((b) => `${ctx.dateLabelIso(b.dateIso)} ${b.time || ''}`.trim());
    return `<div class="card" style="margin-bottom:10px;padding:16px" data-pass-id="${p.id}">`
      + `<div style="display:flex;justify-content:space-between;gap:8px"><b style="font-size: var(--fs-15);color:var(--ink-title)">${p.name}</b><b style="color:var(--blue-d)">${p.remaining}/${p.total}회</b></div>`
      + `<p style="margin-top:6px;font-size: var(--fs-14);color:var(--sub)">결제일 ${p.purchased} · 유효기간 ${p.expire}까지 · ${won(Number(p.amount) || 0)}원 · ${st}</p>`
      + `<p style="margin-top:4px;font-size: var(--fs-13);color:var(--faint)">사용 ${used}회${usedIn.length ? ` · ${usedIn.slice(0, 2).join(', ')}${usedIn.length > 2 ? ' 외' : ''}` : ''}${p.passId === 'p10' ? ' · 10회 완주 시 45,000P 적립' : ''}</p>`
      + '</div>';
  }).join('')
    : `<p class="sheet-lead">아직 보유한 이용권이 없어요. ${FREE_EVAL_SENTENCE} 방문 재활은 1회 90,000원부터 시작해요.</p>`;
  const active = store.activePass(ctx.state);
  const canBook180 = ctx.hasBookable();
  openSheet('내 이용권', html
    + (active
      ? (canBook180
        ? `<button class="btn" type="button" id="passesUse">${won(0)}원 추가 결제 없이 이용권으로 예약하기</button>`
        : '<p class="notice" id="passesUseWait180" style="margin-top:10px">지금은 예약 준비 중이라 이용권 사용 예약은 예약이 열린 뒤에 할 수 있어요. 이용권은 그대로 남아 있어요.</p>')
      : '')
    + '<button class="btn soft" type="button" id="passesPay" style="margin-top:9px">결제 내역 · 영수증</button>'
    + '<button class="btn line" type="button" id="passesGoFind" style="margin-top:9px">선생님 찾아보기</button>');
  const ub = bodyEl.querySelector('#passesUse');
  if (ub) ub.addEventListener('click', () => { closeSheet(); ctx.state.booking = { ...ctx.state.booking, product: 'pass', agree: false }; ctx.bookOrConsult('pass'); });
  const pb = bodyEl.querySelector('#passesPay');
  if (pb) pb.addEventListener('click', () => openPayments(ctx));
  const b = bodyEl.querySelector('#passesGoFind');
  if (b) b.addEventListener('click', () => { closeSheet(); ctx.go('find'); });
}

export function openPoints(ctx) {
  if (loginBlocked(ctx, '포인트')) return;
  const pts = Number(ctx.state.points) || 0;
  const led = (live.points.loaded && live.points.ledger && live.points.ledger.length ? live.points.ledger : ((ctx.state.pointsLedger && ctx.state.pointsLedger.ledger) || []));
  const cached = !live.points.loaded && !!(ctx.state.pointsLedger && ctx.state.pointsLedger.ledger);
  const rows = led.slice().reverse().map((r) => {
    const amt = Number(r.amount) || 0;
    const when = String(r.at || '').slice(0, 10).replace(/-/g, '.');
    return `<div class="card" style="padding:13px 15px;margin-bottom:8px"><div style="display:flex;justify-content:space-between;gap:8px;align-items:center">`
      + `<b style="font-size: var(--fs-14);color: var(--ink)">${r.reason === 'p10_complete' ? '10회 이용권 완주 적립' : (r.type === 'adjust' ? '관리자 조정' : '포인트 적립')}</b>`
      + `<b style="color:${amt >= 0 ? 'var(--blue-d)' : 'var(--red)'}">${amt >= 0 ? '+' : ''}${won(amt)}P</b></div>`
      + `<p style="margin:5px 0 0;font-size: var(--fs-13);color:var(--faint)">${escHtml(r.note || r.reason || '')}${when ? ` · ${when}` : ''}</p></div>`;
  }).join('');
  openSheet('포인트',
    `<div class="card rows"><div class="row"><span class="k">보유 포인트</span><span class="v">${won(pts)}P</span></div>`
    + '<div class="row"><span class="k">적립 안내</span><span class="v">10회 이용권 완주 · 결제 확정 7일 뒤 45,000P</span></div></div>'
    + '<p class="sheet-lead" style="margin-top:14px">10회 이용권(900,000원)으로 10회 방문을 모두 완주하면 결제가 확정된 날로부터 7일 뒤에 45,000P가 적립돼요. 1P=1원 · 이용권 결제에 결제액의 최대 30%까지 사용 · 적립일로부터 12개월 뒤 소멸(30일 전 안내) · 현금 환급 없음. 적립 내역은 서버 원장에 한 줄씩 남고, 지우거나 고치지 않아요.</p>'
    + (cached ? '<p class="notice" style="margin-bottom:10px">서버에 연결하지 못해 최근에 받아둔 포인트 내역만 보여드려요.</p>' : '')
    + (rows ? `<p class="menu-head" style="margin:16px 4px 8px">적립 내역</p>${rows}` : (sessionToken() ? '<p class="notice">아직 포인트 내역이 없어요. 10회 이용권 10회를 모두 완주하면 결제 확정 7일 뒤에 45,000P가 적립돼요.</p>' : '<p class="notice">로그인하면 포인트 적립 내역을 확인할 수 있어요.</p>')));
  if (sessionToken()) loadPoints(ctx, true).then((r) => {
    if (r && r.ok && !r.cached && !r.loading) {
      /* v173 — 포인트 원장 시트를 보고 있는 중에 새 원장이 오면 시트 내용도 바로 갱신한다 */
      try { if (document.getElementById('sheetWrap').classList.contains('on') && (document.getElementById('sheetTitle') || {}).innerText === '포인트') openPoints(ctx); } catch (_) {}
      ctx.rerenderSoon(); return;
    }
    /* v173 — 토큰 만료(401)면 조용히 지나가지 않고 재인증 후 포인트 원장을 다시 불러온다 */
    if (r && (r.error === 'auth_required' || r.error === 'auth_failed')) {
      reauthThen(ctx, () => { try { openPoints(ctx); } catch (_) {} });
    }
  });
}
/* v215 — escHtml/escA 는 data.js 의 공용 헬퍼 하나만 쓴다(중복 정의 제거) */

/* ---------- 로그인 (v161 — v158 auth64·signupFlow 이식: 카카오 + 휴대폰 3단계 + 약관 동의) ---------- */
export function openLogin(ctx, opts = {}) {
  closeSheet();
  if (ctx.openAuth) return ctx.openAuth(Object.assign({ intent: 'login' }, opts));
  return null;
}

/* ---------- 내 정보(수정·주소·결제·로그아웃·회원 탈퇴) ---------- */
export function openAccount(ctx) {
  const u = ctx.user();
  if (!u.loggedIn) { openLogin(ctx); return; }
  const pf = ctx.state.profile || {};
  const rows = [
    ['이름', u.name],
    ['휴대폰', `${u.masked}${u.admin ? ' · 관리자' : ''}`],
    pf.guardianName || pf.guardianPhone ? ['가족 연락처', `${pf.guardianName || ''} ${pf.guardianPhone ? fmtPhone(pf.guardianPhone) : ''}`.trim()] : null,
    pf.email ? ['이메일', pf.email] : null,
    ['기본 방문 주소', pf.addr || '등록 안 함'],
  ].filter(Boolean).map(([k, v]) => `<div class="row"><span class="k">${escHtml(k)}</span><span class="v">${escHtml(v)}</span></div>`).join('');
  openSheet('내 정보',
    `<div class="card rows">${rows}</div>`
    + '<button class="btn acct-btn" type="button" id="accEdit" style="margin-top:14px">내 정보 수정</button>'
    + '<button class="btn soft acct-btn" type="button" id="accAddr" style="margin-top:8px">내 주소 관리</button>'
    + '<button class="btn soft acct-btn" type="button" id="accPay" style="margin-top:8px">결제 내역 · 영수증</button>'
    + '<button class="btn soft acct-btn" type="button" id="accConsent" style="margin-top:8px">동의 이력 · 전자 동의서</button>'
    + '<button class="btn soft acct-btn" type="button" id="accPoints" style="margin-top:8px">포인트 원장</button>'
    + '<button class="btn line acct-btn" type="button" id="accSync" style="margin-top:8px">예약 상태 새로고침</button>'
    + '<button class="btn line acct-btn" type="button" id="accLogout" style="margin-top:8px;color:var(--red)">로그아웃</button>'
    + `<a class="btn line acct-btn" href="pages/account-deletion.html" target="_blank" rel="noopener noreferrer" id="accDelPage" style="margin-top:8px;text-decoration:none">계정 삭제 안내 페이지</a>`
    + '<button class="btn line acct-btn" type="button" id="accWipe" style="margin-top:8px">이 기기 기록 지우기</button>'
    + '<button class="link-danger" type="button" id="accLeave" style="margin-top:14px">회원 탈퇴</button>');
  bodyEl.querySelector('#accEdit').addEventListener('click', () => openProfileEdit(ctx));
  bodyEl.querySelector('#accAddr').addEventListener('click', () => openAddresses(ctx));
  bodyEl.querySelector('#accPay').addEventListener('click', () => openPayments(ctx));
  bodyEl.querySelector('#accConsent').addEventListener('click', () => openConsentHistory(ctx));
  bodyEl.querySelector('#accPoints').addEventListener('click', () => openPoints(ctx));
  bodyEl.querySelector('#accSync').addEventListener('click', () => ctx.syncMine(true));
  /* v170 — 로그아웃하면 게이트 통과 표시를 지우고 기본 로그인 첫 화면(#entryGate)으로 돌아간다 */
  bodyEl.querySelector('#accLogout').addEventListener('click', () => { ctx.logout(); closeSheet(true); ctx.rerender(); ctx.toast('로그아웃했어요'); if (ctx.showGate) ctx.showGate(); });
  bodyEl.querySelector('#accWipe').addEventListener('click', () => openWipe(ctx));
  bodyEl.querySelector('#accLeave').addEventListener('click', () => openLeave(ctx));
}

/* ---------- 내 정보 수정 (v158 settingsSheet 계승) ---------- */
export function openProfileEdit(ctx) {
  const u = ctx.user();
  if (!u.loggedIn) { openLogin(ctx); return; }
  const pf = ctx.state.profile || {};
  openSheet('내 정보 수정',
    '<p class="sheet-lead">예약할 때 이 이름·연락처·기본 방문 주소를 불러와요.</p>'
    + `<div class="field" id="fPfName"><label for="epName">이름</label><input id="epName" type="text" autocomplete="name" value="${escHtml(pf.name || u.name || '')}"><p class="err">이름을 2자 이상 입력해 주세요</p></div>`
    + `<div class="field" id="fPfGuardian"><label for="epGuardianName">가족 이름 (선택)</label><input id="epGuardianName" type="text" placeholder="예) 홍보호" value="${escHtml(pf.guardianName || '')}"></div>`
    + `<div class="field" id="fPfGPhone"><label for="epGPhone">가족 연락처 (선택)</label><input id="epGPhone" type="tel" inputmode="numeric" placeholder="010-0000-0000" value="${pf.guardianPhone ? fmtPhone(pf.guardianPhone) : ''}"><p class="err">휴대폰 번호를 정확히 입력해 주세요</p></div>`
    + `<div class="field" id="fPfEmail"><label for="epEmail">이메일 (선택)</label><input id="epEmail" type="email" autocomplete="email" placeholder="name@example.com" value="${escHtml(pf.email || '')}"><p class="err">이메일 형식을 확인해 주세요</p></div>`
    + `<div class="field" id="fPfAddr"><label for="epAddr">기본 방문 주소 (선택)</label><input id="epAddr" type="text" placeholder="예) 고양시 일산동구 중앙로 1080" value="${escHtml(pf.addr || '')}"><p class="err" id="epAddrErr">주소를 확인해 주세요. '시·구·도로명·동·호수'까지 적어 주세요.</p></div>`
    + '<p class="mini-note" id="epAddrWarn" style="margin:-8px 0 10px" hidden></p>'
    + '<p class="notice" style="margin-bottom:14px">휴대폰 번호는 로그인 번호예요. 바꾸려면 로그아웃 후 새 번호로 인증해 주세요.</p>'
    + '<button class="btn" type="button" id="epSave">저장</button>');
  const v = (id) => String(bodyEl.querySelector('#' + id).value || '').trim();
  const bad = (w, on) => bodyEl.querySelector('#' + w).classList.toggle('invalid', !!on);
  bodyEl.querySelector('#epSave').addEventListener('click', () => {
    const name = v('epName');
    const gname = v('epGuardianName');
    const gphone = digits(v('epGPhone'));
    const email = v('epEmail');
    const addr = v('epAddr');
    const okName = name.length >= 2;
    const okG = !v('epGPhone') || /^01[0-9]\d{8,9}$/.test(gphone);
    const okEmail = !email || /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
    const ac = addrCheck(addr);
    const okAddr = !addr || ac.ok;
    bad('fPfName', !okName); bad('fPfGPhone', !okG); bad('fPfEmail', !okEmail); bad('fPfAddr', !okAddr);
    const pw = bodyEl.querySelector('#epAddrWarn');
    if (pw) { pw.textContent = ac.warn || ''; pw.hidden = !ac.warn; }
    const ae = bodyEl.querySelector('#epAddrErr');
    if (ae) ae.textContent = ac.err || "주소를 확인해 주세요. '시·구·도로명·동·호수'까지 적어 주세요.";
    if (!okName || !okG || !okEmail || !okAddr) { ctx.toast('입력하지 않은 항목을 확인해 주세요'); return; }
    ctx.state.profile = { name, guardianName: gname, guardianPhone: gphone ? normPhone(gphone) : '', email, addr };
    ctx.state.profileName = name;
    try {
      const sg = JSON.parse(localStorage.getItem('ttokttok_signup_v1') || 'null');
      if (sg && sg.phone) localStorage.setItem('ttokttok_signup_v1', JSON.stringify(Object.assign({}, sg, { name })));
    } catch (_) {}
    ctx.save(); closeSheet(); ctx.toast('내 정보를 저장했어요'); ctx.rerender();
  });
}

/* ---------- v172 — 로그인 필수 기능 안내(게스트 · 번호 미연결 카카오) ----------
   GUEST_POLICY: 내 주소·결제 카드/내역·이용권·포인트·보호자 리포트는 로그인(또는 번호 연결) 후.
   비로그인 접근이면 기능 화면을 열지 않고 로그인 안내 시트만 띄운다. */
export function openLoginRequired(ctx, what) {
  const kg = ctx.user().kakaoGuest;
  openSheet(kg ? '휴대폰 번호를 연결하면 이용할 수 있어요' : '로그인하면 이용할 수 있어요',
    `<div class="locked-card" id="loginRequiredCard" style="padding:20px"><span class="lock-ic">${icon('lock', { size: 22, stroke: 2 })}</span>`
    + `<h4>${escHtml(what)} · 로그인 후 이용할 수 있어요</h4>`
    + '<p>' + (kg ? '카카오 로그인은 됐어요. 휴대폰 번호를 한 번 연결하면 내 주소·결제 수단·보호자 리포트가 이 기기와 서버에 이어져요.' : '이름·주소·결제 수단·보호자 리포트 같은 개인 정보는 로그인한 계정에만 저장하고 보여드려요.') + '</p>'
    + `<div class="lk-btns"><button class="btn soft" type="button" id="lrGo">${kg ? '번호 연결하기' : '로그인하기'}</button></div></div>`
    + '<p class="notice" style="margin-top:12px">로그인하면 예약 상태·이용권·선생님 기록이 이 기기와 서버에 이어져요.</p>');
  const b = bodyEl.querySelector('#lrGo');
  if (b) b.addEventListener('click', () => {
    closeSheet();
    if (kg) ctx.openAuth({ intent: 'login', mode: 'phone', purpose: 'link' });
    else ctx.openAuth({ intent: 'login' });
  });
}
function loginBlocked(ctx, what) {
  if (ctx.user().loggedIn) return false;
  openLoginRequired(ctx, what);
  return true;
}

/* ---------- 내 주소 관리 ---------- */
/* v182 — 주소 안내: 형식이 이상하면 이유를 적어 막고, 방문 가능 지역 밖이면 막지 않되 안내를 남긴다 */
function addrCheck(addr) {
  const a = String(addr || '').trim();
  if (!a) return { ok: true, err: '', warn: '' };
  const structOk = a.length >= 6 && /[가-힣]/.test(a) && /(시|군|구|로|길|동|읍|면|리)/.test(a);
  if (!structOk) return { ok: false, err: "주소를 확인해 주세요. '시·구·도로명·동·호수'까지 적어 주세요(예: 고양시 일산동구 중앙로 1080 101동 202호).", warn: '' };
  const inArea = /(고양|일산|파주|덕양|탄현|교하|운정|금촌|문산|조리|법원|광탄|비전|백석|마두|장항|주엽|대화|정발산|중산|풍산|고봉)/.test(a);
  return { ok: true, err: '', warn: inArea ? '' : '현재 방문 가능 지역은 일산동구·파주예요. 그 밖의 주소는 상담 후 방문 가능 여부를 안내해요.' };
}

export function openAddresses(ctx) {
  if (loginBlocked(ctx, '내 주소 관리')) return;
  const pf = ctx.state.profile || {};
  const list = ctx.state.addresses || (ctx.state.addresses = []);
  const cards = (pf.addr ? `<div class="card addr-card" style="padding:15px 16px;margin-bottom:10px"><div style="display:flex;align-items:center;gap:8px"><b style="font-size: var(--fs-15);color:var(--ink-title)">기본 방문 주소</b><span class="badge">기본</span></div><p style="margin-top:5px;font-size: var(--fs-14);color:var(--sub);line-height:1.55">${escHtml(pf.addr)}</p></div>` : '')
    + list.map((a) => `<div class="card addr-card" style="padding:15px 16px;margin-bottom:10px" data-addr-id="${a.id}">`
      + `<div style="display:flex;align-items:center;gap:8px"><b style="font-size: var(--fs-15);color:var(--ink-title)">${escHtml(a.label || '주소')}</b>${pf.addr === a.addr ? '<span class="badge">기본</span>' : ''}</div>`
      + `<p style="margin-top:5px;font-size: var(--fs-14);color:var(--sub);line-height:1.55">${escHtml(a.addr)}</p>`
      + `<div style="display:flex;gap:6px;margin-top:10px">${pf.addr === a.addr ? '' : `<button class="btn soft sm" type="button" data-addr-default="${a.id}">기본으로</button>`}<button class="btn line sm" type="button" data-addr-del="${a.id}">삭제</button></div></div>`).join('');
  openSheet('내 주소 관리',
    (cards || '<p class="sheet-lead">저장한 주소가 없어요. 자주 가는 방문 주소를 저장해 두면 예약할 때 바로 불러와요.</p>')
    + '<div class="card" style="padding:16px;margin-top:12px"><p class="flabel" style="margin-bottom:8px">주소 추가</p>'
    + '<div class="field" style="margin-bottom:10px"><label for="adLabel">이름</label><input id="adLabel" type="text" placeholder="예) 집, 부모님 댁" value=""></div>'
    + '<div class="field" id="fAdAddr" style="margin-bottom:10px"><label for="adAddr">주소</label><input id="adAddr" type="text" placeholder="예) 고양시 일산동구 중앙로 1080 101동 202호"><p class="err">주소를 확인해 주세요. \'시·구·도로명·동·호수\'까지 적어 주세요.</p><p class="mini-note" id="adAddrWarn" hidden></p></div>'
    + '<button class="btn" type="button" id="adAdd">주소 저장</button></div>'
    + '<p class="notice" style="margin-top:12px">주소는 이 기기에만 저장되고 예약할 때 불러와요.</p>');
  const refresh = () => { ctx.save(); openAddresses(ctx); };
  bodyEl.querySelectorAll('[data-addr-default]').forEach((el) => el.addEventListener('click', () => {
    const a = list.find((x) => x.id === el.dataset.addrDefault); if (!a) return;
    ctx.state.profile = Object.assign({}, ctx.state.profile, { addr: a.addr });
    ctx.toast('기본 방문 주소로 정했어요'); refresh();
  }));
  bodyEl.querySelectorAll('[data-addr-del]').forEach((el) => el.addEventListener('click', () => {
    const i = list.findIndex((x) => x.id === el.dataset.addrDel); if (i < 0) return;
    const a = list[i];
    if (ctx.state.profile && ctx.state.profile.addr === a.addr) ctx.state.profile.addr = '';
    list.splice(i, 1); ctx.toast('주소를 삭제했어요'); refresh();
  }));
  bodyEl.querySelector('#adAdd').addEventListener('click', () => {
    const label = String(bodyEl.querySelector('#adLabel').value || '').trim() || '방문 주소';
    const addr = String(bodyEl.querySelector('#adAddr').value || '').trim();
    const chk = addrCheck(addr);
    /* v182 — 잘못된 주소(글자·도로명 없음 등)는 이유를 보여 주고, 방문 가능 지역 밖 주소는 안내와 함께 저장 */
    const ok = !!addr && chk.ok;
    bodyEl.querySelector('#fAdAddr').classList.toggle('invalid', !ok);
    const we = bodyEl.querySelector('#adAddrWarn');
    if (we) { we.textContent = ok ? (chk.warn || '') : ''; we.hidden = !(ok && chk.warn); }
    if (!ok) { if (!addr) ctx.toast('주소를 입력해 주세요'); return; }
    list.unshift({ id: 'addr-' + Date.now(), label: label.slice(0, 20), addr: addr.slice(0, 120) });
    if (!ctx.state.profile.addr) ctx.state.profile = Object.assign({}, ctx.state.profile, { addr });
    ctx.toast(chk.warn ? '주소를 저장했어요. 서비스 지역 밖이라 상담 후 방문 가능 여부를 안내해요' : '주소를 저장했어요'); refresh();
  });
}

/* ---------- 알림 설정 (실제 저장 · 알림함과 연동) ---------- */
export function openNotiSet(ctx) {
  /* v212 — 게스트 기본값을 예약 ON · 채팅 '예약 확정 후' · 혜택 OFF 로 통일하고, 게스트는 '로그인 후 저장' 안내 */
  const prefs = Object.assign({ booking: true, chat: true, promo: false }, ctx.state.notifPrefs || {});
  ctx.state.notifPrefs = prefs;
  const guest212 = !(ctx.user && ctx.user().loggedIn);
  const rows = NOTIF_PREFS.map((p) => `<div class="set-row"><div><b>${p.label}${p.id === 'chat' ? ' <span class="notiset-when212">예약 확정 후</span>' : ''}</b><span>${p.desc}</span></div>`
    + `<button class="switch" type="button" role="switch" data-npref="${p.id}" aria-checked="${!!prefs[p.id]}" aria-label="${p.label}"><i></i></button></div>`).join('');
  /* v192 — 아주 크게·짧은 화면에서 '완료' 버튼이 시트 하단에 잘리지 않도록 충분한 하단 여백(96px + 안전영역)을 둔다 */
  openSheet('알림 설정',
    '<div class="notiset-body">'
    + '<p class="sheet-lead">앱 안 알림함에 쌓이는 안내를 골라요. 운영 공지와 예약·안전 안내는 꺼도 남아요.</p>'
    + (guest212 ? '<p class="notice" id="notiGuestNote212" style="margin-top:0">로그인 후 저장돼요 — 지금은 기본값(예약 켜짐 · 채팅은 예약 확정 후 · 혜택 꺼짐)으로 보여드려요.</p>' : '')
    + `<div class="card set-list">${rows}</div>`
    + '<p class="notice" style="margin-top:12px">문자·알림톡 발송은 예약·문의 화면에서 동의하신 경우에만 이뤄져요.</p>'
    + '<button class="btn " type="button" id="notisetDone" style="margin-top:12px">완료</button>'
    + '<button class="btn line" type="button" id="notisetOpen" style="margin-top:9px">알림함 보기</button>'
    + '</div>');
  bodyEl.querySelectorAll('[data-npref]').forEach((sw) => sw.addEventListener('click', () => {
    const id = sw.dataset.npref;
    prefs[id] = !prefs[id];
    sw.setAttribute('aria-checked', String(!!prefs[id]));
    ctx.save();
    ctx.toast(`${NOTIF_PREFS.find((p) => p.id === id).label}을 ${prefs[id] ? '켰어요' : '껐어요'}`);
  }));
  const doneBtn = bodyEl.querySelector('#notisetDone');
  if (doneBtn) doneBtn.addEventListener('click', () => { closeSheet(); ctx.rerender(); });
  bodyEl.querySelector('#notisetOpen').addEventListener('click', () => openNotifs(ctx));
}

/* ---------- 알림함 (실제 상태 + 상시 안내) ---------- */
export function openNotifs(ctx) {
  const prefs = Object.assign({ booking: true, chat: true, promo: false }, ctx.state.notifPrefs || {});
  /* v215 — 알림함의 내 소식도 Visit selector(store.visitLedger215 → visitNotifs215) 하나에서 다음 방문·오늘 방문을 파생 */
  const ledger = store.visitLedger215(ctx.state);
  const items = [];
  /* v174 — 게스트에게는 이 기기에 남은 예약·이용권·자가 측정값을 알림으로 보여주지 않는다 */
  const loggedIn = !!ctx.user().loggedIn;
  const vnotifs = loggedIn ? store.visitNotifs215(ctx.state, prefs) : [];
  vnotifs.forEach((n) => {
    const b = ledger.all.find((x) => x && x.id === n.bookingId) || {};
    const when = `${ctx.dateLabelIso(b.dateIso)} ${b.time || ''}`.trim();
    if (n.title === '예약 요청을 보냈어요') items.push({ ic: n.icon, b: n.title, s: `${when} · 선생님 확인 대기`, act: n.act });
    else items.push({ ic: n.icon, b: n.title, s: `${when}${b.partnerId ? ` · ${ctx.partner(b.partnerId).name}` : ''}`, act: n.act });
  });
  const pass = loggedIn ? store.activePass(ctx.state) : null;
  if (pass && prefs.promo !== false) items.push({ ic: 'card', b: `${pass.name} ${pass.remaining}/${pass.total}회 남음`, s: `유효기간 ${pass.expire}까지`, act: 'passes' });
  if (loggedIn && ctx.state.tools && (ctx.state.tools.fall || ctx.state.tools.chair) && prefs.booking !== false) {
    items.push({ ic: 'activity', b: '자가 측정 기록이 있어요', s: [ctx.state.tools.fall, ctx.state.tools.chair].filter(Boolean).join(' · '), act: 'records' });
  }
  const always = [
    ['refund', '취소·환불 규정', '방문 24시간 전까지 100% 환불 · 24시간 이내 취소·노쇼는 이용권 1회 차감'],
    ['badge-check', '신규 가입 무료 평가 쿠폰', '신규 가입 시 무료 평가 쿠폰이 적용돼요. 휴대폰 번호당 1회 · 예약 확정 후 30일 이내예요.'],
    ['info', '서비스 안내', '똑똑쌤은 진단·처방·치료를 하지 않는 비의료 방문 운동 서비스예요.'],
  ].map(([ic, b, s]) => `<div class="cred"><span class="ic">${icon(ic, { size: 20, stroke: 2 })}</span><div><b>${b}</b><span>${s}</span></div></div>`).join('');
  const live = items.map((it) => `<button class="list-row card" type="button" data-noti-act="${it.act}" style="width:100%;text-align:left;padding:14px 16px;margin-bottom:9px;display:flex;gap:11px;align-items:flex-start"><span class="ic" style="flex:none;width:34px;height:34px;border-radius: var(--r-sm);background:var(--blue-bg);color:var(--blue-d);display:grid;place-items:center">${icon(it.ic, { size: 18, stroke: 2 })}</span><span><b style="display:block;font-size: var(--fs-15);color:var(--ink-title)">${it.b}</b><span style="display:block;margin-top:3px;font-size: var(--fs-13);color:var(--sub);line-height:1.5">${it.s}</span></span></button>`).join('');
  openSheet('알림함',
    (live ? `<p class="menu-head" style="margin:2px 4px 10px">내 소식</p>${live}` : '<p class="sheet-lead">아직 새 알림이 없어요. 예약 상태가 바뀌면 이곳에 알려드려요.</p>')
    + `<p class="menu-head" style="margin:18px 4px 4px">항상 보여드리는 안내</p><p class="sheet-lead" style="margin:0 4px 10px;font-size: var(--fs-13)">알림이 아니라 늘 참고할 수 있는 규정·안내예요.</p><div class="card">${always}</div>`
    + '<button class="btn soft" type="button" id="notiSetBtn" style="margin-top:12px">알림 설정 바꾸기</button>');
  bodyEl.querySelectorAll('[data-noti-act]').forEach((b) => b.addEventListener('click', () => {
    const a = b.dataset.notiAct;
    if (a === 'passes') { openPasses(ctx); return; }
    /* v181 — '자가 측정 기록이 있어요' 알림은 관리 > 기록 세그먼트로 바로 연다(일정으로 떨어지던 것) */
    if (a === 'records') { ctx.state.manageTab = 'logs'; ctx.state._manageSegKeep = true; ctx.save(); }
    closeSheet(); ctx.go(a === 'my' ? 'my' : 'records');
  }));
  bodyEl.querySelector('#notiSetBtn').addEventListener('click', () => openNotiSet(ctx));
}

/* ---------- 이용 안내 · 안전 안내 (v158 guideSheet/safetySheet 계승) ---------- */
export function openGuide(ctx) {
  openSheet('이용 안내',
    '<p class="sheet-lead">예약부터 방문까지 이렇게 진행돼요.</p>'
    + '<div class="card">' + GUIDE_STEPS.map(([n, b, s]) => `<div class="cred"><span class="ic">${n}</span><div><b>${b}</b><span>${s}</span></div></div>`).join('') + '</div>'
    + '<p class="menu-head" style="margin:18px 4px 10px">첫 방문 준비</p><div class="card">'
    + GUIDE_PREP.map(([b, s]) => `<div class="cred"><span class="ic">${icon('check', { size: 18, stroke: 2 })}</span><div><b>${b}</b><span>${s}</span></div></div>`).join('') + '</div>'
    + '<p class="notice" style="margin-top:14px">준비물은 3가지만 챙기시면 돼요. 이동비는 따로 없고, 방문 24시간 전까지 무료로 변경·취소할 수 있어요.</p>');
}

export function openSafety(ctx) {
  /* v192 — 119·고객센터 번호를 글자가 아닌 전화 걸기(tel:) 링크로 안내 */
  openSheet('긴급 연락 · 안전 안내',
    '<p class="sheet-lead" id="safetyLead">방문 중 위급하면 먼저 <a class="tel-link" href="tel:119">119</a>에 연락해 주세요.</p>'
    + '<div class="card">' + SAFETY_ITEMS.map(([b, s]) => `<div class="cred"><span class="ic">${icon('shield', { size: 20, stroke: 2 })}</span><div><b>${b}</b><span>${s}</span></div></div>`).join('') + '</div>'
    + `<p class="notice" style="margin-top:14px">${BRAND.name}은 의료기관이 아니며, 진단·치료를 대신하지 않습니다.</p>`
    + `<p class="sheet-lead" id="safetySupport" style="margin-top:10px">긴급 연락·고객센터 <a class="tel-link" href="tel:${SUPPORT_TEL}">${SUPPORT_TEL}</a></p>`);
}

/* ---------- v250 — 자주 묻는 질문 (채팅 탭에서 내 정보 > 고객센터 시트로 이동) ---------- */
const normFaq250 = (v) => String(v == null ? '' : v).toLowerCase().replace(/\s+/g, '');
const faqTokens250 = (q) => String(q == null ? '' : q).trim().split(/\s+/).map(normFaq250).filter(Boolean);
const faqMatches250 = (f, tokens) => { const hay = normFaq250(`${f.q} ${f.a}`); return tokens.every((t) => hay.includes(t)); };
export function openFaq(ctx) {
  const cats = ['전체', '이용방법', '가격·이용권', '취소·환불', '지역'];
  openSheet('자주 묻는 질문',
    `<div class="faq250" id="faqSheet250">
      <p class="sheet-lead" id="faqLead250">${FAQ.length}개 · 검색해서 찾아보세요</p>
      <label class="search">${icon('search', { size: 20, stroke: 2 })}
        <input id="faqQ" type="search" placeholder="예) 환불, 가격, 지역" aria-label="자주 묻는 질문 검색" autocomplete="off">
      </label>
      <div class="chips inline faq250-chips" role="group" aria-label="질문 분류">${cats.map((c) => `<button class="chip" type="button" data-faq-cat="${c}" aria-pressed="${c === '전체'}">${c}</button>`).join('')}</div>
      <div class="faq250-resetrow"><button class="sec-link" type="button" id="faqReset198" data-faq-reset198="1" hidden>검색어·분류 초기화</button></div>
      <div class="faq" id="faqList">
        ${FAQ.map((f, i) => `<details data-faq-i="${i}"><summary aria-expanded="false">${f.q}<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></summary><div class="faq-a"><p>${f.a}</p></div></details>`).join('')}
        <p class="notice" id="faqEmpty" style="padding:12px 4px" hidden>검색 결과가 없어요. 카카오톡 채널로 직접 물어보세요.</p>
      </div>
      <p class="notice faq250-foot">답을 찾지 못했어요? <a class="tel-link" href="${BRAND.kakaoUrl}" target="_blank" rel="noopener">카카오톡 채널</a>로 물어보시거나, 내 정보 · 고객센터의 ‘전화로 답변받기’를 이용해 주세요.</p>
    </div>`);
  let cat = '전체';
  let q = '';
  const apply = () => {
    const wrapEl = bodyEl.querySelector('#faqList');
    if (!wrapEl) return;
    const tokens = faqTokens250(q);
    let shown = 0;
    wrapEl.querySelectorAll('details').forEach((d) => {
      const f = FAQ[Number(d.dataset.faqI)];
      const ok = !!f && (cat === '전체' || f.cat === cat) && (!tokens.length || faqMatches250(f, tokens));
      d.hidden = !ok;
      if (ok) shown += 1;
    });
    const empty = bodyEl.querySelector('#faqEmpty');
    if (empty) empty.hidden = shown > 0;
    const rst = bodyEl.querySelector('#faqReset198');
    if (rst) rst.hidden = !(tokens.length || cat !== '전체');
  };
  bodyEl.querySelectorAll('#faqList details').forEach((d) => {
    const sm = d.querySelector('summary');
    if (!sm) return;
    const sync = () => sm.setAttribute('aria-expanded', d.open ? 'true' : 'false');
    d.addEventListener('toggle', sync);
  });
  const qi = bodyEl.querySelector('#faqQ');
  if (qi) {
    qi.addEventListener('input', () => { q = qi.value; apply(); });
    qi.addEventListener('search', () => { q = qi.value; apply(); });
  }
  bodyEl.querySelectorAll('[data-faq-cat]').forEach((b) => b.addEventListener('click', () => {
    cat = b.dataset.faqCat || '전체';
    bodyEl.querySelectorAll('[data-faq-cat]').forEach((x) => x.setAttribute('aria-pressed', String(x.dataset.faqCat === cat)));
    apply();
  }));
  const rstb = bodyEl.querySelector('#faqReset198');
  if (rstb) rstb.addEventListener('click', () => {
    cat = '전체'; q = '';
    if (qi) qi.value = '';
    bodyEl.querySelectorAll('[data-faq-cat]').forEach((x) => x.setAttribute('aria-pressed', String(x.dataset.faqCat === '전체')));
    apply();
  });
  apply();
}

/* ---------- 보호자 리포트 (실제 기록만) · 인쇄(L5) ---------- */
function reportData(ctx) {
  const t = ctx.state.tools;
  const self = [t.fall ? `낙상 위험 ${t.fall}` : '', t.chair ? `의자 일어나기 ${t.chair}` : ''].filter(Boolean).join(' · ');
  const bookings = ctx.state.bookings || [];
  const done = bookings.filter((b) => b && b.status === 'completed');
  const pass = store.activePass(ctx.state);
  const recs = ctx.serverRecords();
  const assessments = recs.filter((r) => r.kind === 'assessment').sort((a, b) => String(a.at || '').localeCompare(String(b.at || '')));
  const journals = recs.filter((r) => r.kind === 'journal');
  const latest = assessments.length ? assessments[assessments.length - 1] : null;
  /* v168 · 사용자가 기록한 오늘의 통증(1~5)과 최근 기록 — 보호자 리포트·공유·인쇄에 실제 값으로 반영 */
  const todayIso = store.isoToday();
  const todayCond = (t.todayPain && t.todayPain.date === todayIso && t.todayPain.pain != null)
    ? { date: t.todayPain.date, pain: Number(t.todayPain.pain), memo: String(t.todayPain.memo || '') } : null;
  const condHist = (t.history || []).filter((h) => h && h.kind === 'condition' && h.value).slice(0, 5);
  if (todayCond && !condHist.some((h) => String(h.at || '').slice(0, 10) === todayIso)) {
    condHist.unshift({ kind: 'condition', label: '오늘의 통증', value: `${todayCond.pain}/5`, memo: todayCond.memo, at: new Date().toISOString() });
  }
  const condText = todayCond ? `${todayCond.pain}/5${todayCond.memo ? ' · ' + todayCond.memo : ''}` : (condHist.length ? `${condHist[0].value}${condHist[0].memo ? ' · ' + condHist[0].memo : ''}` : '');
  const condHistText = condHist.length
    ? condHist.map((h) => `${String(h.at || '').slice(5, 10).replace('-', '.')} ${h.value}${h.memo ? ' (' + h.memo + ')' : ''}`).join(' · ')
    : '';
  /* v170 — 날짜별 몸 상태 기록(불편감 0~10 · 움직임 범위)을 리포트에 실제 값으로 반영 */
  const selfLogs = ctx.state.selfLogs || {};
  const selfLogValue = (log) => {
    if (!log) return '';
    const bits = [];
    if (log.discomfort != null) bits.push(`불편감 ${Number(log.discomfort)}/10`);
    if (log.motion) bits.push(`움직임 ${SELF_MOTION_LABEL[log.motion] || log.motion}`);
    return bits.join(' · ');
  };
  const selfLogDates = Object.keys(selfLogs)
    .filter((d) => selfLogs[d] && (selfLogs[d].discomfort != null || selfLogs[d].motion || String(selfLogs[d].memo || '').trim()))
    .sort();
  const todayLog = selfLogs[todayIso] || null;
  const selfLogTodayText = todayLog ? selfLogValue(todayLog) : '';
  const selfLogRecent = selfLogDates.slice(-4).reverse().map((d) => ({ date: d, text: selfLogValue(selfLogs[d]), memo: String((selfLogs[d] && selfLogs[d].memo) || '') }));
  const selfLogRecentText = selfLogRecent.filter((x) => x.text).map((x) => `${x.date.slice(5).replace('-', '.')} ${x.text}`).join(' · ');
  return { t, self, bookings, done, pass, assessments, journals, latest, todayCond, condHist, condText, condHistText, todayLog, selfLogTodayText, selfLogRecent, selfLogRecentText };
}
/* v180 — 가족 공유 복사: 비보안 컨텍스트·클립보드 거부 시 textarea 방식으로 한 번 더 시도하고,
   실제로 복사가 끝났을 때만 성공 토스트를 띄운다 */
function copyShareText180(ctx, text, okMsg) {
  const done = (ok) => ctx.toast(ok ? okMsg : '복사하지 못했어요. 길게 눌러 직접 복사해 주세요');
  const legacy = () => {
    try {
      const ta = document.createElement('textarea');
      ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.top = '-1000px'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select(); try { ta.setSelectionRange(0, text.length); } catch (e) {}
      const ok = typeof document.execCommand === 'function' ? document.execCommand('copy') : false;
      document.body.removeChild(ta); return !!ok;
    } catch (e) { return false; }
  };
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(() => done(true)).catch(() => done(legacy()));
      return;
    }
  } catch (e) {}
  done(legacy());
}
/* v182 — 상세·완료·알림 문구 등 다른 화면의 복사도 같은 방식(대체 복사·정직한 성공 안내)으로 통일 */
export function copyText(ctx, text, okMsg) {
  if (text == null || !String(text).trim()) return;
  copyShareText180(ctx, String(text), okMsg || '복사했어요');
}
export function openReport(ctx) {
  if (loginBlocked(ctx, '보호자 리포트 · 기록 공유')) return;
  const d = reportData(ctx);
  /* v182 — 취소된 예약·내용 없는 기록만 있을 때는 공유할 기록이 없는 것으로 본다(빈 리포트 공유 방지) */
  const liveBookings = d.bookings.filter((b) => b && b.status !== 'canceled');
  const hasSelfLog = Object.keys(ctx.state.selfLogs || {}).some((k) => {
    const log = ctx.state.selfLogs[k];
    return !!(log && (log.discomfort != null || log.motion || String(log.memo || '').trim()));
  });
  const hasAny = !!(liveBookings.length || d.done.length || d.pass || d.self || d.condText || d.selfLogTodayText || d.selfLogRecentText || d.condHistText || d.journals.length || d.assessments.length || d.latest || hasSelfLog);
  if (!hasAny) {
    /* v180 — 기록이 없을 때는 0건 요약 대신 빈 상태 안내만 보여준다(공유·인쇄 버튼 없음) */
    openSheet('보호자 리포트',
      '<div class="locked-card" id="reportEmpty180" style="border-style:solid">'
      + `<span class="lock-ic">${icon('doc', { size: 24, stroke: 2 })}</span>`
      + '<h4>아직 가족과 공유할 기록이 없어요</h4>'
      + '<p>첫 무료 평가와 방문 운동 일지, 자가 측정 기록이 쌓이면 실제 기록만 정리해 보호자 리포트로 공유할 수 있어요.</p>'
      + '<div class="lk-btns"><button class="btn soft" type="button" id="reportEmptyGo180">상담 신청하기</button></div></div>');
    const g = bodyEl.querySelector('#reportEmptyGo180');
    if (g) g.addEventListener('click', () => { closeSheet(); ctx.go('consult'); });
    return;
  }
  const rows = [
    ['예약', `${liveBookings.length}건`],
    ['방문 완료', `${d.done.length}건`],
    ['남은 이용권', d.pass ? `${store.remainingSessions(ctx.state)}회` : '없음'],
    ['자가 측정', d.self || '측정 전'],
    ['오늘의 통증 (1~5)', d.condText ? escHtml(d.condText) : '기록 없음'],
    ['오늘의 몸 상태 · 불편감 (0~10)', d.selfLogTodayText ? escHtml(d.selfLogTodayText) : '기록 없음'],
    ['최근 몸 상태 기록 (0~10)', d.selfLogRecentText ? escHtml(d.selfLogRecentText) : '기록 없음'],
    ['최근 오늘의 통증 기록 (1~5)', d.condHistText ? escHtml(d.condHistText) : '기록 없음'],
    ['방문 운동 일지', d.journals.length ? `${d.journals.length}회` : '기록 없음'],
    ['최근 컨디션 체크 (0~10)', d.latest ? `${d.latest.phase === 'eval' ? '첫 컨디션 체크' : '컨디션 체크'} · 통증 ${d.latest.scores.pain ?? '-'}/10 · 움직임 ${d.latest.scores.motion ?? '-'}/10` : '기록 없음'],
  ].map(([k, v]) => `<div class="row"><span class="k">${k}</span><span class="v">${v}</span></div>`).join('');
  /* v192 — 리포트 본문 미리보기 + 공유 대상 선택(본인 / 보호자 / 본인·보호자 함께) 후 복사·공유 안내 */
  const baseLines = [`· 예약 ${liveBookings.length}건 · 방문 완료 ${d.done.length}건`,
    `· 남은 이용권 ${d.pass ? store.remainingSessions(ctx.state) + '회' : '없음'}`, `· 자가 측정 ${d.self || '측정 전'}`];
  if (d.condText) baseLines.push(`· 오늘의 통증(1~5) ${d.condText}`);
  if (d.selfLogTodayText) baseLines.push(`· 오늘의 몸 상태 · 불편감(0~10) ${d.selfLogTodayText}`);
  if (d.selfLogRecentText) baseLines.push(`· 최근 몸 상태 기록(0~10) ${d.selfLogRecentText}`);
  if (d.condHistText) baseLines.push(`· 최근 오늘의 통증 기록(1~5) ${d.condHistText}`);
  if (d.done.length) baseLines.push('· 방문 완료: ' + d.done.slice(0, 5).map((b) => `${ctx.dateLabelIso(b.dateIso)} ${ctx.plan(b.planId).name}`).join(', '));
  if (d.journals.length) baseLines.push(`· 방문 운동 일지 ${d.journals.length}건` + (d.latest ? ` · 최근 컨디션 체크(0~10) 통증 ${d.latest.scores.pain ?? '-'}/10, 움직임 ${d.latest.scores.motion ?? '-'}/10` : ''));
  baseLines.push('* 이 리포트는 가족에게만 공유해 주세요. 공유는 30일 뒤 만료되거나 언제든 철회할 수 있어요.');
  const maskName199 = (n) => { const b = String(n == null ? '' : n).replace(/\s*님\s*$/, '').trim(); if (b.length <= 1) return b; return b.length === 2 ? b.charAt(0) + '*' : b.charAt(0) + '*'.repeat(b.length - 2) + b.charAt(b.length - 1); };
  const linesForTarget = (tgt) => {
    const t = reportTargetOf(tgt);
    return [`[똑똑쌤 ${ctx.user().loggedIn ? maskName199(ctx.user().name) + ' 님' : ''} 운동 기록 요약 · ${t.label} 공유]`, `· 공유 대상: ${t.label}`, ...baseLines];
  };
  const tgt0 = ['self', 'guardian', 'both'].includes(ctx.state.reportTarget) ? ctx.state.reportTarget : 'guardian';
  const targetBtns = REPORT_TARGETS.map((t) => `<button type="button" data-rec-target="${t.id}" aria-pressed="${t.id === tgt0}">${t.label}</button>`).join('');
  openSheet('보호자 리포트',
    '<p class="sheet-lead">실제 예약·이용권·자가 측정과 선생님이 남긴 방문 운동 일지·컨디션 체크만 정리했어요. 가짜 기록은 넣지 않아요.</p>'
    + `<div class="card rows">${rows}</div>`
    + '<p class="flabel" id="recTargetLabel" style="margin:14px 0 6px">공유 대상 선택</p>'
    + `<div class="seg rec-target" id="recTargetSeg" role="group" aria-label="공유 대상">${targetBtns}</div>`
    + '<p class="mini-note" id="recTargetNote" style="margin-top:8px"></p>'
    + '<div class="card report-preview" id="recReportPreview" aria-label="리포트 본문 미리보기"></div>'
    + '<button class="btn" type="button" id="recShareBtn" style="margin-top:16px">요약 복사하기</button>'
    + '<p class="mini-note" id="recShareGuide" style="margin-top:8px"></p>'
    + '<button class="btn soft" type="button" id="recPrintBtn" style="margin-top:9px">인쇄 · PDF 저장</button>');
  const paintReportTarget = (tgt) => {
    const t = reportTargetOf(tgt);
    const ls = linesForTarget(tgt);
    bodyEl.querySelectorAll('#recTargetSeg [data-rec-target]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.recTarget === tgt)));
    const note = bodyEl.querySelector('#recTargetNote');
    if (note) note.textContent = `${t.label} · ${t.note}`;
    const prev = bodyEl.querySelector('#recReportPreview');
    if (prev) prev.innerHTML = '<b style="display:block;font-size: var(--fs-13);color:var(--sub);margin-bottom:6px">리포트 본문 미리보기</b>' + ls.map((ln) => `<p class="rp-line">${escHtml(ln)}</p>`).join('');
    const guide = bodyEl.querySelector('#recShareGuide');
    if (guide) guide.textContent = `공유 대상은 ${t.label}이에요. 복사한 요약을 카카오톡·문자에 붙여넣어 보내 주세요. 원치 않으면 언제든 공유를 멈출 수 있고, 공유한 요약은 30일 뒤 만료돼요.`;
    const sb = bodyEl.querySelector('#recShareBtn');
    if (sb) sb.textContent = `${t.label} 공유용 요약 복사하기`;
  };
  paintReportTarget(tgt0);
  bodyEl.querySelectorAll('#recTargetSeg [data-rec-target]').forEach((b) => b.addEventListener('click', () => {
    const v = b.dataset.recTarget;
    ctx.state.reportTarget = v;
    ctx.save();
    paintReportTarget(v);
  }));
  bodyEl.querySelector('#recShareBtn').addEventListener('click', () => {
    const tgt = ['self', 'guardian', 'both'].includes(ctx.state.reportTarget) ? ctx.state.reportTarget : tgt0;
    const t = reportTargetOf(tgt);
    const text = linesForTarget(tgt).join('\n');
    copyShareText180(ctx, text, `${t.label} 공유용 요약을 복사했어요. 카카오톡·문자에 붙여넣어 보내 주세요`);
  });
  bodyEl.querySelector('#recPrintBtn').addEventListener('click', () => {
    const u = ctx.user();
    const jrows = d.journals.slice(0, 8).map((j) => `<tr><th>${escHtml(String(j.visitDate || j.date || '').slice(0, 10))}</th><td>통증 ${j.pain ?? '-'}/5 · 컨디션 ${j.condition ?? '-'}/5${j.note ? ' · ' + escHtml(j.note) : ''}</td></tr>`).join('');
    const arows = d.assessments.map((r) => `<tr><th>${r.phase === 'eval' ? '첫 컨디션 체크' : `컨디션 체크 ${r.round || ''}회`} (${escHtml(String(r.date || r.at || '').slice(0, 10))})</th><td>통증 ${r.scores.pain ?? '-'} · 움직임 ${r.scores.motion ?? '-'} · 균형 ${r.scores.balance ?? '-'} · 일상동작 ${r.scores.adl ?? '-'} (0~10)</td></tr>`).join('');
    printDoc('보호자 리포트', `<h1>똑똑쌤 보호자 리포트</h1><p class="pd-meta">${escHtml(u.loggedIn ? maskName199(u.name) + ' 님' : '')} · ${new Date().toLocaleDateString('ko-KR')}</p>`
      + `<p>예약 ${liveBookings.length}건 · 방문 완료 ${d.done.length}건 · 남은 이용권 ${d.pass ? store.remainingSessions(ctx.state) + '회' : '없음'} · 자가 측정 ${escHtml(d.self || '측정 전')}</p>`
      + ((d.condText || d.condHistText) ? `<h2>오늘의 통증 (1~5) · 최근 기록</h2><table><tr><th>오늘의 통증 (1~5)</th><td>${escHtml(d.condText || '기록 없음')}</td></tr>${d.condHist.length ? `<tr><th>최근 오늘의 통증 기록 (1~5)</th><td>${escHtml(d.condHistText)}</td></tr>` : ''}</table>` : '')
      + ((d.selfLogTodayText || d.selfLogRecent.length) ? `<h2>몸 상태 기록 (불편감 0~10 · 움직임 범위)</h2><table><tr><th>오늘의 몸 상태 · 불편감 (0~10)</th><td>${escHtml(d.selfLogTodayText || '기록 없음')}${d.todayLog && d.todayLog.memo ? ' · ' + escHtml(d.todayLog.memo) : ''}</td></tr>${d.selfLogRecent.filter((x) => x.text).map((x) => `<tr><th>${escHtml(x.date)}</th><td>${escHtml(x.text)}${x.memo ? ' · ' + escHtml(x.memo) : ''}</td></tr>`).join('')}</table>` : '')
      + (arows ? `<h2>컨디션 체크 기록 (0~10)</h2><table>${arows}</table>` : '')
      + (jrows ? `<h2>방문 운동 일지 (통증·컨디션 5점 기준)</h2><table>${jrows}</table>` : '')
      + `<p class="pd-foot">${escHtml(BRAND.disclaimer)} 이 리포트는 의료기관의 진단서·처방전이 아닙니다.</p>`);
  });
}

/* 문서 인쇄 — 인쇄 전용 루트(#printRoot)에 넣고 window.print() → 대화상자가 닫히면 치운다. */
export function printDoc(title, html) {
  try { closeSheet(true); } catch (_) {}
  let root = document.getElementById('printRoot');
  if (!root) { root = document.createElement('div'); root.id = 'printRoot'; document.body.appendChild(root); }
  root.innerHTML = `<div class="print-doc">${html}</div>`;
  try { document.title = title + ' — 똑똑쌤'; } catch (_) {}
  const cleanup = () => { try { root.innerHTML = ''; } catch (_) {} };
  try { window.addEventListener('afterprint', cleanup, { once: true }); } catch (_) {}
  setTimeout(() => { try { window.print(); } catch (_) {} }, 60);
  return true;
}

/* 방문 확인서 (D22 · 인쇄/PDF) */
export function printVisitDoc(ctx, b) {
  const p = ctx.partner(b.partnerId); const plan = ctx.plan(b.planId);
  const rows = [
    ['예약번호', b.id || '-'], ['상품', plan.name], ['선생님', `${p.name} · ${p.license}`],
    ['방문 일정', `${ctx.dateLabelIso(b.dateIso)} ${b.time || ''}`.trim()], ['방문 주소', b.addr || '-'],
    ['이용자', b.name || '-'], ['상태', STATUS_KO[b.status] || b.status],
    ['결제', b.paymentStatus === 'paid' ? `${won(Number(b.amount) || 0)}원 (토스페이먼츠)` : (b.paymentStatus === 'pass' ? '이용권 1회 사용' : '무료')],
  ].map(([k, v]) => `<tr><th>${escHtml(k)}</th><td>${escHtml(v)}</td></tr>`).join('');
  const visits = (ctx.state.visitTrack || []).filter((v) => v.bookingId === b.id);
  const tr = visits.map((v) => `<tr><th>${v.type === 'checkin' ? '도착 체크인' : '방문 기록'}</th><td>${new Date(v.at).toLocaleString('ko-KR')}</td></tr>`).join('');
  printDoc('방문 확인서', `<h1>방문 확인서</h1><p class="pd-meta">똑똑쌤 · ${new Date().toLocaleDateString('ko-KR')}</p><table>${rows}${tr}</table>`
    + `<p class="pd-foot">똑똑쌤은 의료기관이 아니며 진단·처방·치료를 대신하지 않는 1:1 방문 재활 운동 서비스입니다. 이 확인서는 방문 사실 확인용입니다.</p>`);
}

/* ---------- 똑똑쌤 선생님 지원하기 → v242 본 앱(390px) 안 지원 화면(#/apply) ----------
   예전에는 시트 → ops.html#screen=partner(넓은 화면)로 튀었다. 이제 같은 앱 프레임 안에서
   [확정 조건 → 지원서 폼 → 제출] 로 이어진다. */
export function openApply(ctx) {
  const cur = ctx.state.apply;
  if (!cur || typeof cur !== 'object' || cur.step === 'done') {
    ctx.state.apply = { step: 'intro', name: '', phone: '', license: '', licenseNo: '', years: '', fields: [], districts: [], days: [], times: [], intro: '', agree: false, busy: false, error: '', appId: '' };
  }
  if (isOpen()) closeSheet(true);
  ctx.go('apply', { push: true });
}

/* ---------- 잠긴 선생님 상담 안내 ---------- */
export function openLockedChat(ctx, p) {
  openSheet('선생님 상담은 예약 확정 후 열려요',
    '<p class="sheet-lead">예약 전에는 카카오톡 채널이나 상담 신청으로 먼저 물어보세요. 예약이 확정되면 담당 선생님과의 1:1 상담이 열립니다.</p>'
    + `<a class="btn" href="${BRAND.kakaoUrl}" target="_blank" rel="noopener" style="background:#FEE500;color:#191919">${icon('chat', { size: 19 })}카카오톡 채널 상담</a>`
    + '<button class="btn soft" type="button" id="lkToConsult" style="margin-top:9px">전화로 답변받기</button>');
  bodyEl.querySelector('#lkToConsult').addEventListener('click', () => {
    closeSheet();
    /* v235 — 상세에서 상담으로 넘어갈 때 선택 선생님 맥락을 그대로 승계한다 */
    if (p && p.id) {
      const pfL = condLabelOf(p.field) || p.fieldLabel || '';
      ctx.state.consult = Object.assign({}, ctx.state.consult, { teacherId: p.id, planId: '', fieldCtx: pfL, _formOpen211: true });
      ctx.state._consultKeepTeacher = true;
      ctx.state._consultKeepField = !!pfL;
      ctx.state._consultKeepForm = true;
      ctx.save();
    }
    ctx.go('consult', { anchor: 'inquiry' });
  });
}

/* ---------- 자가 측정 1: 낙상 위험 체크 (5문항 × 3지선다 → /10점) ---------- */
export function openFallCheck(ctx) {
  /* v181 — 게스트도 로그인 없이 자가 측정을 바로 체험한다. 결과는 계정에 저장하지 않고(이전 기록·기본값 노출 없음),
     로그인하면 기록에 남는다고 안내한다 — 첫 방문 전 '로그인 장벽'(자가측정 로그인 마찰) 해소 */
  const guest = !ctx.user().loggedIn;
  let step = 0; let score = 0;
  const answers = [];
  const draw = () => {
    if (step >= FALL_Q.length) {
      const lv = FALL_LEVELS.find((l) => score <= l.max);
      if (!guest) {
        ctx.state.tools.fall = `${lv.name} · ${score}/10점`;
        const hist = ctx.state.tools.history || (ctx.state.tools.history = []);
        hist.unshift({ kind: 'fall', label: '낙상 위험 체크', value: `${lv.name} · ${score}/10점`, at: new Date().toISOString() });
        ctx.state.tools.history = hist.slice(0, 20);
        ctx.save();
      }
      openSheet('낙상 위험 체크 결과',
        `<div class="result-box"><div class="score">${score}<small> / 10점</small></div>`
        + `<h4>낙상 위험도: ${lv.name}</h4><p>${lv.desc}<br><br>이 결과는 자가 체크일 뿐 의료 진단이 아니에요. 정확한 평가는 무료 방문 평가에서 확인하세요.</p>`
        + (guest ? '<p class="notice" id="fallGuestNote" style="margin:10px 0 0">로그인 전이라 결과는 계정에 저장되지 않아요. 로그인하면 기록에 남아요.</p>' : '')
        + '<button class="btn" type="button" id="fallBook">무료 평가로 정확히 확인하기</button>'
        + (guest ? '<button class="btn soft" type="button" id="fallLogin" style="margin-top:9px">로그인하고 기록 남기기</button>' : '')
        + '<button class="btn line" type="button" id="fallAgain" style="margin-top:9px">다시 측정하기</button></div>');
      /* v175 — 낙상 체크 결과의 무료 평가 CTA도 심사 중 선생님에게 배정되지 않게 bookOrConsult로 분기 */
      bodyEl.querySelector('#fallBook').addEventListener('click', () => { closeSheet(); ctx.bookOrConsult('eval'); });
      const fl = bodyEl.querySelector('#fallLogin');
      if (fl) fl.addEventListener('click', () => { closeSheet(); ctx.openAuth({ intent: 'login' }); });
      bodyEl.querySelector('#fallAgain').addEventListener('click', () => { step = 0; score = 0; answers.length = 0; draw(); });
      if (!guest) ctx.rerender();
      return;
    }
    const item = FALL_Q[step];
    openSheet('낙상 위험 체크',
      /* v173 — 측정 시작 전에도 같은 안전 안내를 한 줄 둔다 */
      (step === 0 ? '<p class="sl-safety" id="fallSafetyNote" style="margin:0 0 10px">측정 전 통증·<wbr>어지러움·<wbr>호흡곤란·<wbr>가슴 통증이 있으면 즉시 멈추고, 응급 시 <a class="tel-link" href="tel:119">119</a>에 연락하세요. (진단이 아닌 자가 체크)</p>' : '')
      + `<p class="quiz-step">${step + 1} / ${FALL_Q.length} 질문</p>`
      + `<div class="quiz-bar"><i style="width:${(step / FALL_Q.length) * 100}%"></i></div>`
      + `<p class="quiz-q">${item.q}</p>`
      + '<div class="quiz-opts" style="margin-top:20px">'
      + item.opts.map((o, i) => `<button type="button" data-opt="${i}">${o[0]}</button>`).join('') + '</div>'
      /* v182 — 잘못 골랐을 때 앞 질문으로 돌아갈 수 있게 '이전 질문' 버튼(점수도 되돌린다) */
      + (step > 0 ? '<button class="btn line" type="button" id="fallBack" style="margin-top:12px">← 이전 질문</button>' : ''));
    bodyEl.querySelectorAll('[data-opt]').forEach((b) => b.addEventListener('click', () => {
      const add = item.opts[Number(b.dataset.opt)][1];
      answers.push(add); score += add; step += 1; draw();
    }));
    const back = bodyEl.querySelector('#fallBack');
    if (back) back.addEventListener('click', () => {
      step -= 1;
      const last = answers.pop();
      if (last != null) score -= last;
      draw();
    });
  };
  draw();
}

/* ---------- 자가 측정 2: 30초 의자 일어나기 ---------- */
export function openChairCheck(ctx) {
  /* v181 — 게스트도 로그인 없이 측정. 결과는 계정에 저장하지 않는다 */
  const guest = !ctx.user().loggedIn;
  openSheet('30초 의자 일어나기',
    `<p class="sheet-lead" id="chairGuide">${CHAIR.guide}</p>`
    + '<div class="counter-ring" id="chairTapArea" role="button" tabindex="0" aria-label="일어났다 앉을 때마다 눌러 횟수 세기"><svg viewBox="0 0 120 120"><circle cx="60" cy="60" r="54" fill="none" stroke="#F2F4F7" stroke-width="9"/>'
    + '<circle id="chairRing" cx="60" cy="60" r="54" fill="none" stroke="#1B64DA" stroke-width="9" stroke-linecap="round" stroke-dasharray="339.3" stroke-dashoffset="0"/></svg>'
    + '<div class="num"><b id="chairCount">0</b><span id="chairTime">준비되면 시작을 누르세요</span></div></div>'
    /* v173 — 측정 시작 버튼 바로 위에 안전 안내 한 줄 */
    + '<p class="sl-safety" id="chairSafetyNote" style="margin:2px 0 10px">통증·<wbr>어지러움·<wbr>호흡곤란·<wbr>가슴 통증이 생기면 즉시 멈추고, 응급 시 <a class="tel-link" href="tel:119">119</a>에 연락하세요. (진단이 아닌 자가 측정)</p>'
    + '<button class="tap-btn" type="button" id="chairBtn">측정 시작하기</button><div id="chairResult"></div>');
  let count = 0; let left = CHAIR.seconds; let running = false;
  const btn = bodyEl.querySelector('#chairBtn');
  const tapArea = bodyEl.querySelector('#chairTapArea');
  const addCount = () => {
    if (!running) return;
    count += 1;
    bodyEl.querySelector('#chairCount').textContent = String(count);
    if (btn) btn.textContent = `일어날 때마다 누르세요 (${count}회)`;
  };
  btn.addEventListener('click', () => {
    if (!running && left === CHAIR.seconds) {
      running = true;
      btn.textContent = '일어날 때마다 누르세요 (0회)';
      const guide = bodyEl.querySelector('#chairGuide');
      if (guide) guide.innerHTML = '한 손으로 화면을 누르며 횟수를 세요. 30초 동안 일어났다 앉을 때마다 버튼이나 위 원을 누르면 숫자가 올라가요. 힘들거나 아프면 바로 멈추세요.';
      bodyEl.querySelector('#chairTime').textContent = `남은 시간 ${CHAIR.seconds}초`;
      timer = setInterval(() => {
        left -= 1;
        const ring = document.getElementById('chairRing');
        if (ring) ring.style.strokeDashoffset = String(339.3 * (1 - left / CHAIR.seconds));
        const tl = document.getElementById('chairTime');
        if (tl) tl.textContent = left > 0 ? `남은 시간 ${left}초` : '측정 완료';
        if (left <= 0) {
          clearInterval(timer); timer = null; running = false;
          btn.disabled = true; btn.textContent = '측정이 끝났어요';
          if (!guest) {
            ctx.state.tools.chair = `${count}회 (30초)`;
            const hist = ctx.state.tools.history || (ctx.state.tools.history = []);
            hist.unshift({ kind: 'chair', label: '30초 의자 일어나기', value: `${count}회 (30초)`, at: new Date().toISOString() });
            ctx.state.tools.history = hist.slice(0, 20);
            ctx.save();
          }
          const res = bodyEl.querySelector('#chairResult');
          if (res) {
            res.innerHTML = `<div class="result-box" style="margin-top:16px"><h4>30초 동안 ${count}회</h4><p>${CHAIR.judge(count)}<br><br>연령대별 기준은 다르니, 정확한 해석은 무료 방문 평가에서 도와드릴게요. ${guest ? '로그인 전이라 결과는 계정에 저장되지 않아요.' : '이 결과는 기기에만 저장돼요.'}</p>`
              + `<button class="btn" type="button" id="chairBook">${ctx.hasBookable() ? '무료 평가 요청하기' : '상담 신청하기'}</button>`
              + (guest ? '<button class="btn soft" type="button" id="chairLogin" style="margin-top:9px">로그인하고 기록 남기기</button>' : '') + '</div>';
            bodyEl.querySelector('#chairBook').addEventListener('click', () => { closeSheet(); ctx.bookOrConsult('eval'); });
            const cl = bodyEl.querySelector('#chairLogin');
            if (cl) cl.addEventListener('click', () => { closeSheet(); ctx.openAuth({ intent: 'login' }); });
          }
          if (!guest) ctx.rerender();
        }
      }, 1000);
      return;
    }
    if (running) {
      count += 1;
      bodyEl.querySelector('#chairCount').textContent = String(count);
    }
  });
  if (tapArea) tapArea.addEventListener('click', addCount);
}

/* ==========================================================================
   v160 — 일정 변경·취소(reschedule) · 결제 내역·영수증·환불 신청 · 회원 탈퇴
   ========================================================================== */
function parseTime24(t) {
  const m = /(오전|오후)\s*(\d{1,2}):(\d{2})/.exec(String(t || ''));
  if (!m) return null;
  let h = Number(m[2]);
  if (m[1] === '오후' && h < 12) h += 12;
  if (m[1] === '오전' && h === 12) h = 0;
  return { h, m: Number(m[3]) };
}
function visitAt(b) {
  const p = String((b && b.dateIso) || '').split('-').map(Number);
  const tm = parseTime24(b && b.time);
  if (p.length !== 3 || !p[0] || !tm) return null;
  return new Date(p[0], p[1] - 1, p[2], tm.h, tm.m, 0);
}
function hoursUntil(b) {
  const d = visitAt(b);
  return d ? (d.getTime() - Date.now()) / 3600000 : null;
}
function slotTaken160(partnerId, iso, time) {
  const tm=parseTime24(time);if(tm&&new Date(iso+'T00:00:00').setHours(tm.h,tm.m,0,0)<=Date.now())return true;
  const pi = PARTNERS.findIndex((p) => p.id === partnerId);
  const off = store.offsetOfIso(iso) || 0;
  const seed = (pi * 7 + off * 13 + TIMES.indexOf(time) * 5) % 9;
  return seed === 0 || seed === 4;
}
function fmtDateTime(iso) {
  if (!iso) return '-';
  const d = new Date(iso);
  if (isNaN(d.getTime())) return String(iso).slice(0, 16).replace('T', ' ');
  const pad = (n) => (n < 10 ? '0' : '') + n;
  return `${d.getFullYear()}.${pad(d.getMonth() + 1)}.${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

/* ---------- 일정 변경·취소 (마이 > 다음 방문 카드 / 예약 내역) ---------- */
/* v172 — 서버 세션 토큰은 30분이면 만료되는데 앱은 30일을 기억한다. 일정 변경·취소·후기가
   서버에서 401(auth_required)을 받으면 조용히 실패하지 않고, 같은 번호로 재인증한 뒤 하던 일을 이어서 보낸다. */
function isAuthErr(err) { const c = String((err && err.code) || ''); return c === 'auth_required' || c === 'auth_failed'; }
function reauthThen(ctx, retry) {
  ctx.openAuth({ intent: 'login', mode: 'phone', phone: sessionPhone(), purpose: 'reauth', onVerified: () => { try { retry(); } catch (_) {} } });
  ctx.toast('본인확인이 만료됐어요. 문자 인증 한 번만 다시 해 주세요');
}

export function openManage(ctx, bkId, opts) {
  const r = ctx.state.reservation || {};
  const list = ctx.state.bookings || [];
  const canM = (b) => b && (b.status === 'requested' || b.status === 'confirmed');
  /* v172 — 예약 내역에서 누른 예약이 있으면 그 예약을 기준으로, 없으면 다음 방문 카드의 예약으로 */
  const bk = (bkId && list.find((b) => b && b.id === bkId)) || store.nextVisit213(ctx.state) || list.find((b) => b && b.id === r.id) || list.find(canM) || null;
  if (!canM(bk)) {
    openSheet('일정 변경·취소', '<p class="sheet-lead">변경하거나 취소할 예약이 없어요.</p><button class="btn soft" type="button" id="mgClose">확인</button>');
    bodyEl.querySelector('#mgClose').addEventListener('click', () => closeSheet());
    return;
  }
  if (bk.id !== r.id) {
    ctx.state.reservation = Object.assign({}, ctx.state.reservation, { id: bk.id, status: bk.status, partnerId: bk.partnerId, planId: bk.planId, dateIso: bk.dateIso, time: bk.time });
    ctx.save();
  }
  const p = ctx.partner(bk.partnerId);
  const plan = ctx.plan(bk.planId);
  openSheet('일정 변경·취소',
    '<div class="card rows" style="margin-bottom:14px">'
    + `<div class="row"><span class="k">선생님</span><span class="v">${escHtml(p.name)}</span></div>`
    + `<div class="row"><span class="k">상품</span><span class="v">${plan.name}</span></div>`
    + `<div class="row"><span class="k">일정</span><span class="v">${ctx.dateLabelIso(bk.dateIso)} ${bk.time || ''}</span></div>`
    + `<div class="row"><span class="k">상태</span><span class="v">${STATUS_KO[bk.status] || ''}</span></div>`
    + '</div>'
    + '<p class="sheet-lead">방문 24시간 전까지는 수수료 없이 일정을 바꾸거나 취소할 수 있어요. 방문 24시간 이내 취소·노쇼는 이용권 1회가 차감되고, 선생님 사정으로 취소되면 전액 환불 또는 일정 변경을 고를 수 있어요.</p>'
    + '<button class="btn" type="button" id="mgChange">일정 변경하기</button>'
    + '<button class="btn line" type="button" id="mgCancel" style="margin-top:9px;color:var(--red)">예약 취소하기</button>');
  const openCancelStep = () => {
    openSheet('예약 취소',
      '<p class="sheet-lead">정말 이 예약을 취소할까요?</p>'
      + `<div class="card rows" style="margin-bottom:14px"><div class="row"><span class="k">일정</span><span class="v">${ctx.dateLabelIso(bk.dateIso)} ${bk.time || ''}</span></div>`
      + `<div class="row"><span class="k">상품</span><span class="v">${plan.name}</span></div></div>`
      + '<p class="notice" style="margin-bottom:14px">방문 24시간 전까지는 100% 환불되고, 24시간 이내 취소·노쇼는 이용권 1회가 차감돼요. 첫 방문 평가를 취소하면 무료 평가를 다시 신청할 수 있어요.</p>'
      + '<button class="btn line" type="button" id="mgCancelNo">예약 유지</button>'
      + '<button class="btn" type="button" id="mgCancelYes" style="margin-top:9px;background:var(--red)">예약 취소하기</button>');
    bodyEl.querySelector('#mgCancelNo').addEventListener('click', () => openManage(ctx, bk.id));
    bodyEl.querySelector('#mgCancelYes').addEventListener('click', () => cancelBooking(ctx, bk));
  };
  /* v175 — 관리 > 일정의 '예약 취소' 버튼은 확인 시트를 바로 연다 */
  if (opts && opts.cancel) { openCancelStep(); return; }
  bodyEl.querySelector('#mgChange').addEventListener('click', () => openReschedule(ctx, bk));
  bodyEl.querySelector('#mgCancel').addEventListener('click', openCancelStep);
}

function cancelBooking(ctx, bk) {
  const done = () => {
    bk.status = 'canceled';
    bk.updatedAt = new Date().toISOString();
    if (bk.planId === 'eval') ctx.state.evalUsed = false;
    if (bk.passUseId) store.restorePass(ctx.state, bk.passUseId);
    ctx.state.reservation = { id: '', status: 'none', partnerId: null, planId: null, dateIso: '', time: '', name: '', phone: '', addr: '', memo: '', pay: '' };
    ctx.state.chat.messages = [];
    ctx.save(); closeSheet(); ctx.rerender(); ctx.toast('예약을 취소했어요');
  };
  const send = () => {
    const tok = sessionToken(); const ph = sessionPhone();
    if (!(tok && ph && bk.serverId)) { done(); return; }
    api.intakeChange(tok, ph, bk.serverId, 'cancel', { reason: '고객 취소' }).then(done).catch((err) => {
      if (err && err.code === 'not_found') { done(); return; }
      if (isAuthErr(err)) { reauthThen(ctx, send); return; }
      ctx.toast(err && err.code === 'network' ? '인터넷 연결을 확인해 주세요' : '예약을 취소하지 못했어요. 카카오 채널로 알려 주세요');
    });
  };
  send();
}

/* ---------- 일정 변경 — 날짜·시간 고르고 서버 action:'reschedule' ---------- */
export function openReschedule(ctx, bk0) {
  const bk = bk0 || (ctx.state.bookings || []).find((b) => b && b.id === ctx.state.reservation.id);
  if (!bk) return;
  const p = ctx.partner(bk.partnerId);
  /* v163 · 날짜 칩 상태 — 지난(past) · 휴무(closed) · 마감(full) · 예약 가능(open)
     v168 — 공휴일·대체공휴일도 일괄 차단하지 않는다(대표님 결정 · 프리랜서 자율). 선생님 가능 요일이면 open + '공휴일' 표기 */
  function dateStateOf(dIso, d) {
    if (dIso < store.isoToday()) return { key: 'past', label: '지난 날', disabled: true };
    const hol = holidayNameOf(dIso);
    const holTag = hol ? { holiday: hol } : {};
    if (!p.days.includes(d.getDay())) return { key: 'closed', label: '휴무', disabled: true, ...holTag };
    if (!TIMES.some((t) => !slotTaken160(bk.partnerId, dIso, t))) return { key: 'full', label: '마감', disabled: true, ...holTag };
    return { key: 'open', label: '예약 가능', disabled: false, ...holTag };
  }
  let iso = bk.dateIso || '';
  if (iso) {
    const d0 = store.dateFromIso(iso);
    if (!d0 || dateStateOf(iso, d0).disabled) iso = '';
  }
  let tm = bk.time || '';
  let busy = false;
  /* v177 — 일정 변경도 예약 화면과 같은 월간 달력(이전·다음 달·오늘 · 일~토 7열 · 범례)을 쓴다 */
  let calYm = (iso && /^\d{4}-\d{2}/.test(iso)) ? iso.slice(0, 7) : store.isoToday().slice(0, 7);
  function calHtml() {
    const y = Number(calYm.slice(0, 4));
    const m = Number(calYm.slice(5, 7)) - 1;
    return monthCalendarHTML({
      y, m, today: store.isoToday(), selected: iso || '', ns: 'rsch', id: 'rsMcal', titleId: 'rsCalTitle', ariaLabel: '일정 변경 날짜 월간 달력',
      legend: [{ cls: 'is-sel', label: '선택' }, { cls: 'is-open', label: '예약 가능' }, { cls: 'is-offbg', label: '휴무' }, { cls: 'is-hol', label: '공휴일' }],
      cellOf: (dIso, d) => {
        const st = dateStateOf(dIso, d);
        const cls = st.key === 'open' ? 'is-open' : (st.disabled ? 'is-off' : '');
        const tag = st.holiday ? '공휴일' : (st.key === 'full' ? '마감' : '');
        return {
          disabled: st.disabled, cls, state: st.key, holiday: st.holiday || '',
          dots: st.key === 'open' ? ['is-open'] : [],
          tag, tagCls: st.holiday ? 'is-hol' : 'is-tag-off',
          aria: `${d.getMonth() + 1}월 ${d.getDate()}일 ${DAY_KO[d.getDay()]}요일 ${st.holiday ? `공휴일(${st.holiday}) · ${st.label}` : st.label}`,
        };
      },
    });
  }
  function timeGrid() {
    if (!iso) return '<p class="notice" style="grid-column:1/-1">날짜를 먼저 골라 주세요.</p>';
    return TIMES.map((t) => {
      const taken = slotTaken160(bk.partnerId, iso, t) && t !== bk.time;
      return `<button class="time-pick" type="button" data-time="${t}" aria-pressed="${tm === t}" aria-label="${t}${taken ? ' 마감' : ''}" ${taken ? 'disabled' : ''}>${t}</button>`;
    }).join('');
  }
  function draw() {
    openSheet('일정 변경',
      '<p class="sheet-lead">선생님이 가능한 요일만 열려 있어요. 바꾼 일정은 선생님 확인 후 확정돼요.</p>'
      + `<div class="card rows" style="margin-bottom:12px"><div class="row"><span class="k">담당 선생님</span><span class="v">${escHtml(p.name)}</span></div>`
      + `<div class="row"><span class="k">지금 일정</span><span class="v">${ctx.dateLabelIso(bk.dateIso)} ${bk.time || ''}</span></div></div>`
      + '<p class="flabel" style="margin:4px 0 8px">날짜</p>'
      + `<div id="rsDateRow" role="group" aria-label="날짜 선택">${calHtml()}</div>`
      + (iso ? `<p class="mcal-picked">고른 날짜 <b>${ctx.dateLabelIso(iso)}</b></p>` : '')
      + '<p class="flabel" style="margin:14px 0 8px">시간</p>'
      + `<div class="time-grid" id="rsTimeGrid" role="group" aria-label="시간 선택">${timeGrid()}</div>`
      + `<button class="btn" type="button" id="rsSubmit" style="margin-top:16px" ${iso && tm && !busy ? '' : 'disabled'}>${busy ? '변경 요청 보내는 중…' : '이 일정으로 변경 요청'}</button>`);
    bodyEl.querySelectorAll('#rsDateRow [data-mcal-ns="rsch"]').forEach((btn) => btn.addEventListener('click', () => {
      if (btn.disabled) return;
      if (btn.hasAttribute('data-mcal-nav')) {
        const [cy, cm] = calYm.split('-').map(Number);
        const nd = new Date(cy, cm - 1 + (Number(btn.getAttribute('data-mcal-nav')) || 0), 1);
        calYm = `${nd.getFullYear()}-${String(nd.getMonth() + 1).padStart(2, '0')}`;
        draw();
        return;
      }
      if (btn.hasAttribute('data-mcal-today')) {
        const today = store.isoToday();
        calYm = today.slice(0, 7);
        if (!dateStateOf(today, store.dateFromIso(today)).disabled) { iso = today; tm = ''; }
        draw();
        return;
      }
      const dIso = btn.getAttribute('data-mcal-day');
      if (dIso) { iso = dIso; tm = ''; calYm = dIso.slice(0, 7); draw(); }
    }));
    bodyEl.querySelectorAll('#rsTimeGrid .time-pick').forEach((btn) => btn.addEventListener('click', () => {
      if (btn.disabled) return;
      tm = btn.dataset.time; draw();
    }));
    const sub = bodyEl.querySelector('#rsSubmit');
    if (sub) sub.addEventListener('click', submit);
  }
  function apply(newIso, newTime) {
    const from = `${bk.dateIso} ${bk.time || ''}`.trim();
    bk.dateIso = newIso;
    bk.time = newTime;
    bk.status = bk.status === 'confirmed' ? 'requested' : bk.status;
    bk.serverStatus = 'rescheduled';
    bk.updatedAt = new Date().toISOString();
    const hist = Array.isArray(bk.history) ? bk.history : (bk.history = []);
    hist.push({ at: bk.updatedAt, action: 'reschedule', from, to: `${newIso} ${newTime}` });
    const cur = (ctx.state.bookings || []).find((b) => b && b.id === bk.id);
    if (cur && cur !== bk) Object.assign(cur, bk);
    if (ctx.state.reservation.id === bk.id) ctx.state.reservation = Object.assign({}, ctx.state.reservation, { dateIso: newIso, time: newTime, status: bk.status });
    ctx.save(); closeSheet(); ctx.rerender();
  }
  function submit() {
    if (busy || !iso || !tm) return;
    if (iso === bk.dateIso && tm === (bk.time || '')) { ctx.toast('지금과 같은 일정이에요'); return; }
    const want = { iso, tm };
    const send = (retry) => {
      const tok = sessionToken(); const ph = sessionPhone();
      if (!(tok && ph && bk.serverId)) {
        apply(want.iso, want.tm);
        ctx.toast('일정 변경을 이 기기에 저장했어요. 로그인하면 선생님께 전달돼요');
        return;
      }
      busy = true; if (!retry) draw();
      api.intakeChange(tok, ph, bk.serverId, 'reschedule', {
        date: want.iso, time: want.tm, wishTime: `${want.iso} ${want.tm}`.trim(), reason: '고객 일정 변경',
      }).then(() => {
        busy = false;
        apply(want.iso, want.tm);
        ctx.toast('일정 변경을 요청했어요. 선생님 확인 후 확정돼요');
      }).catch((err) => {
        busy = false;
        if (err && err.code === 'not_found') { apply(want.iso, want.tm); ctx.toast('일정 변경을 저장했어요'); return; }
        if (isAuthErr(err)) {
          /* v172 — 토큰 만료(401)면 시트를 닫고 재인증 → 같은 변경을 이어서 보낸다 */
          closeSheet();
          reauthThen(ctx, () => send(true));
          return;
        }
        draw();
        ctx.toast(err && err.code === 'network' ? '인터넷 연결을 확인해 주세요' : '일정 변경을 보내지 못했어요. 잠시 뒤 다시 시도해 주세요');
      });
    };
    send(false);
  }
  draw();
}

/* ---------- 결제 내역 · 영수증 ---------- */
export function openPayments(ctx) {
  if (loginBlocked(ctx, '결제 내역 · 영수증')) return;
  const paid = (ctx.state.bookings || []).filter((b) => b && (b.paymentStatus === 'paid' || Number(b.amount) > 0));
  const cards = paid.map((b) => {
    const plan = ctx.plan(b.planId);
    const when = fmtDateTime(b.approvedAt || b.createdAt);
    const st = b.status === 'canceled' ? '취소됨' : (b.refundId ? '환불 확인 중' : '결제 완료');
    const active = b.status === 'requested' || b.status === 'confirmed';
    return `<div class="card" style="margin-bottom:10px;padding:16px" data-pay-id="${b.id}">`
      + `<div style="display:flex;justify-content:space-between;gap:8px;align-items:center"><b style="font-size: var(--fs-15);color:var(--ink-title)">${plan.name}</b><b style="color:var(--ink-title)">${won(Number(b.amount) || 0)}원</b></div>`
      + `<p style="margin-top:6px;font-size: var(--fs-13);color:var(--sub);line-height:1.55">${when}${b.method ? ` · ${b.method}` : ''} · ${st}</p>`
      + `<p style="margin-top:4px;font-size: var(--fs-13);color:var(--faint)">주문번호 ${b.orderId || b.id}</p>`
      + `<div style="display:flex;gap:6px;margin-top:10px"><button class="btn soft sm" type="button" data-pay-receipt="${b.id}">영수증 보기</button>${active && !b.refundId ? `<button class="btn line sm" type="button" data-pay-refund="${b.id}">환불 신청</button>` : ''}</div></div>`;
  }).join('');
  openSheet('결제 내역 · 영수증',
    (cards || `<p class="sheet-lead">아직 결제 내역이 없어요. ${FREE_EVAL_SENTENCE} 방문 재활은 1회 90,000원부터 시작해요.</p>`)
    + '<button class="btn soft" type="button" id="payGoPass" style="margin-top:10px">내 이용권 보기</button>');
  const findBk = (id) => (ctx.state.bookings || []).find((x) => x && x.id === id);
  bodyEl.querySelectorAll('[data-pay-receipt]').forEach((el) => el.addEventListener('click', () => {
    const b = findBk(el.dataset.payReceipt); if (b) openReceipt(ctx, b);
  }));
  bodyEl.querySelectorAll('[data-pay-refund]').forEach((el) => el.addEventListener('click', () => {
    const b = findBk(el.dataset.payRefund); if (b) openRefund(ctx, b);
  }));
  bodyEl.querySelector('#payGoPass').addEventListener('click', () => openPasses(ctx));
}

export function openReceipt(ctx, b) {
  const plan = ctx.plan(b.planId);
  const rows = [
    ['영수증 번호', b.orderId || b.id || '-'],
    ['예약번호', b.id || '-'],
    ['결제일시', fmtDateTime(b.approvedAt || b.createdAt)],
    ['상품', plan.name],
    ['결제 금액', `${won(Number(b.amount) || 0)}원 (VAT 포함)`],
    ['결제 수단', `토스페이먼츠${b.method ? ` · ${b.method}` : ''}`],
    ['결제 상태', b.status === 'canceled' ? '취소됨' : '결제 완료'],
  ].map(([k, v]) => `<div class="row"><span class="k">${k}</span><span class="v">${v}</span></div>`).join('');
  const active = b.status === 'requested' || b.status === 'confirmed';
  openSheet('결제 영수증',
    `<div class="card rows">${rows}</div>`
    + (b.receiptUrl ? `<a class="btn soft" href="${b.receiptUrl}" target="_blank" rel="noopener" style="margin-top:12px">전자 영수증 보기</a>` : '')
    + (active ? `<button class="btn line" type="button" id="rcRefund" style="margin-top:9px">환불 신청</button>` : '')
    + '<p class="notice" style="margin-top:14px">전자 영수증은 결제일로부터 5년간 보관됩니다. 현금영수증·세금계산서 발급은 고객센터로 문의해 주세요.</p>');
  const rf = bodyEl.querySelector('#rcRefund');
  if (rf) rf.addEventListener('click', () => openRefund(ctx, b));
}

/* ---------- 환불 신청 — 실제 전달 경로(상담 문의함) ---------- */
export function openRefund(ctx, b) {
  const plan = ctx.plan(b.planId);
  const h = hoursUntil(b);
  const policy = h === null ? '방문 일정이 확인되지 않아 똑똑쌤 상담팀이 함께 확인해요.'
    : h >= 24 ? '방문 24시간 전까지로 100% 환불 대상이에요.'
      : h > 0 ? '방문 24시간 이내 취소로 이용권 1회 차감 후 환불돼요.'
        : '방문 이후에는 환불이 어려워요. 똑똑쌤 상담팀이 함께 확인해요.';
  openSheet('환불 신청',
    `<div class="card rows" style="margin-bottom:12px"><div class="row"><span class="k">상품</span><span class="v">${plan.name}</span></div>`
    + `<div class="row"><span class="k">결제 금액</span><span class="v">${won(Number(b.amount) || 0)}원</span></div>`
    + `<div class="row"><span class="k">주문번호</span><span class="v">${b.orderId || b.id || '-'}</span></div></div>`
    + `<p class="sheet-lead">${policy}</p>`
    + '<div class="field" id="fRfReason"><label for="rfReason">환불 사유</label><textarea id="rfReason" rows="3" placeholder="예) 일정이 어려워 방문 전에 환불을 받고 싶어요."></textarea><p class="err">환불 사유를 5자 이상 적어 주세요</p></div>'
    /* v173 — 환불 신청에도 필수 개인정보 수집·이용 동의를 받는다 */
    + '<button class="agree" type="button" id="rfAgree" aria-pressed="false" style="margin-bottom:12px"><span class="check">' + icon('check', { size: 13, stroke: 3 }) + '</span><span>환불 처리·연락을 위한 개인정보 수집·이용에 동의해요<small>이름·휴대폰 번호를 환불 확인과 연락에만 사용해요</small></span></button>'
    + '<button class="btn" type="button" id="rfSubmit">환불 신청 보내기</button>'
    + '<p class="notice" style="margin-top:12px">신청을 보내면 똑똑쌤 상담팀이 확인한 뒤 남겨주신 번호로 연락드려요. 카드 환불은 카드사 영업일 기준 3~5일이 걸릴 수 있어요.</p>');
  let rfAgreed = false;
  bodyEl.querySelector('#rfAgree').addEventListener('click', () => { rfAgreed = !rfAgreed; bodyEl.querySelector('#rfAgree').setAttribute('aria-pressed', String(rfAgreed)); });
  bodyEl.querySelector('#rfSubmit').addEventListener('click', () => {
    if (ctx.state._rfBusy) return;
    const reason = String(bodyEl.querySelector('#rfReason').value || '').trim();
    const w = bodyEl.querySelector('#fRfReason');
    w.classList.toggle('invalid', reason.length < 5);
    if (reason.length < 5) { ctx.toast('환불 사유를 5자 이상 적어 주세요'); return; }
    if (!rfAgreed) { ctx.toast('환불 처리·연락을 위한 개인정보 동의가 필요해요'); return; }
    const u = ctx.user();
    const name = String(b.name || u.name || '').trim();
    const phone = digits(b.phone || u.phone || '');
    const payload = {
      name: name.slice(0, 40), phone,
      region: '',
      symptoms: `[환불 신청] ${plan.name} ${won(Number(b.amount) || 0)}원 · 주문 ${b.orderId || '-'} · 사유: ${reason}`.slice(0, 200),
      wishTime: `${ctx.dateLabelIso(b.dateIso)} ${b.time || ''}`.trim() || '환불 신청',
      passId: 'consult', passName: '전화 문의', field: '환불 신청',
      note: `환불 신청 · 예약 ${b.id || '-'} · ${reason}`.slice(0, 300),
      localNo: String(b.id || '').slice(0, 40), source: 'refund',
    };
    ctx.state._rfBusy = true;
    const btn = bodyEl.querySelector('#rfSubmit');
    btn.disabled = true; btn.textContent = '보내는 중…';
    api.intakeBooking(payload).then((d) => {
      ctx.state._rfBusy = false;
      b.refundId = (d && d.id) || '';
      b.refundRequestedAt = new Date().toISOString();
      ctx.save();
      ctx.toast('환불 신청을 보냈어요');
      openSheet('환불 신청 완료',
        `<div class="inq-done"><div class="mark">${icon('check-lg', { size: 30, stroke: 2.6 })}</div>`
        + '<h3>환불 신청을 보냈어요</h3>'
        + `<p>${plan.name} · ${won(Number(b.amount) || 0)}원<br>똑똑쌤 상담팀이 확인한 뒤 남겨주신 번호로 연락드려요.${b.refundId ? `<br>문의 번호 ${b.refundId}` : ''}</p>`
        + '<button class="btn soft" type="button" id="rfDone">확인</button></div>');
      bodyEl.querySelector('#rfDone').addEventListener('click', () => { closeSheet(); ctx.rerender(); });
    }).catch((err) => {
      ctx.state._rfBusy = false;
      btn.disabled = false; btn.textContent = '환불 신청 보내기';
      const code = (err && err.code) || '';
      if (code === 'network' || code === 'timeout') ctx.toast('인터넷 연결을 확인해 주세요. 신청이 보내지지 않았어요');
      else if (code === 'invalid_phone') ctx.toast('휴대폰 번호를 다시 확인해 주세요');
      else ctx.toast('환불 신청을 보내지 못했어요. 잠시 뒤 다시 시도해 주세요');
    });
  });
}

/* ---------- 회원 탈퇴 (OTP 확인 후 /api/account/delete) ---------- */
export function openLeave(ctx) {
  const u = ctx.user();
  const L = { step: 1, phone: u.loggedIn ? u.phone : '', code: '', busy: false, err: '', agree: false };
  function draw() {
    if (L.step === 1) {
      openSheet('회원 탈퇴',
        '<p class="sheet-lead">탈퇴하면 이 기기에 저장된 예약·이용권·포인트·자가 측정·상담 기록과 서버에 저장된 예약·문의·지원서 기록이 함께 삭제돼요. 결제·취소 기록은 전자상거래법에 따라 5년 보관해요(마스킹된 주문 기록). 삭제는 되돌릴 수 없어요.</p>'
        + '<p class="notice" style="margin-bottom:14px">결제한 이용권의 남은 횟수와 환불은 카카오 채널이나 상담팀 대화방의 환불 신청으로 문의해 주세요.</p>'
        + (u.loggedIn
          ? `<div class="card rows" style="margin-bottom:14px"><div class="row"><span class="k">탈퇴 번호</span><span class="v">${u.masked}</span></div></div>`
          : '<div class="field" id="fLvPhone"><label for="lvPhone">휴대폰 번호</label><input id="lvPhone" type="tel" inputmode="numeric" placeholder="010-0000-0000" autocomplete="tel"><p class="err">휴대폰 번호를 정확히 입력해 주세요</p></div>')
        + `<p class="err" id="lvErr" role="alert" style="min-height:18px;font-size: var(--fs-13);color:var(--red);margin:2px 0 8px">${L.err || ''}</p>`
        /* v173 — 삭제는 되돌릴 수 없으므로 확인·동의 체크 없이는 진행하지 않는다 */
        + `<button class="agree" type="button" id="lvAgree" aria-pressed="${L.agree}" style="margin-bottom:12px"><span class="check">${icon('check', { size: 13, stroke: 3 })}</span><span>삭제 내용을 확인했고, 되돌릴 수 없다는 데 동의해요<small>탈퇴하면 이 기기와 서버의 예약·문의·지원서 기록이 함께 삭제돼요</small></span></button>`
        + `<button class="btn" type="button" id="lvSend" style="background:var(--red)" ${L.busy ? 'disabled' : ''}>${L.busy ? '인증번호 보내는 중…' : '인증번호 받기'}</button>`
        + '<button class="btn line" type="button" id="lvNo" style="margin-top:9px">취소</button>');
      bodyEl.querySelector('#lvAgree').addEventListener('click', () => { L.agree = !L.agree; bodyEl.querySelector('#lvAgree').setAttribute('aria-pressed', String(L.agree)); });
      bodyEl.querySelector('#lvSend').addEventListener('click', () => {
        let p = L.phone;
        if (!u.loggedIn) {
          const inp = bodyEl.querySelector('#lvPhone');
          p = normPhone(inp.value);
          const ok = /^01[0-9]\d{8,9}$/.test(p);
          bodyEl.querySelector('#fLvPhone').classList.toggle('invalid', !ok);
          if (!ok) return;
          L.phone = p;
        }
        if (!L.agree) { L.err = '탈퇴 안내 확인·동의에 체크해 주세요.'; draw(); return; }
        L.busy = true; L.err = ''; draw();
        requestOtp(p).then(() => { L.busy = false; L.step = 2; draw(); const c = bodyEl.querySelector('#lvCode'); if (c) c.focus(); ctx.toast('인증번호를 보냈어요. 문자를 확인해 주세요'); })
          .catch((err) => { L.busy = false; L.err = otpErrorText(err, 'send'); draw(); });
      });
      bodyEl.querySelector('#lvNo').addEventListener('click', () => closeSheet());
      return;
    }
    openSheet('회원 탈퇴 확인',
      `<p class="sheet-lead"><b>${maskPhone(L.phone)}</b>로 6자리 인증번호를 보냈어요. 인증번호를 넣으면 탈퇴가 진행되고, 이 동작은 되돌릴 수 없어요.</p>`
      + '<div class="field" id="fLvCode"><label for="lvCode">인증번호 6자리</label><input id="lvCode" type="tel" inputmode="numeric" maxlength="6" autocomplete="one-time-code" placeholder="000000"><p class="err">6자리 인증번호를 입력해 주세요</p></div>'
      + `<p class="err" id="lvErr" role="alert" style="min-height:18px;font-size: var(--fs-13);color:var(--red);margin:2px 0 8px">${L.err || ''}</p>`
      + `<button class="btn" type="button" id="lvGo" style="background:var(--red)" ${L.busy ? 'disabled' : ''}>${L.busy ? '탈퇴 처리 중…' : '탈퇴하기'}</button>`
      + '<button class="btn line" type="button" id="lvBack" style="margin-top:9px">취소</button>');
    bodyEl.querySelector('#lvGo').addEventListener('click', () => {
      const code = String(bodyEl.querySelector('#lvCode').value || '').replace(/\D/g, '');
      const ok = code.length === 6;
      bodyEl.querySelector('#fLvCode').classList.toggle('invalid', !ok);
      if (!ok) return;
      L.busy = true; L.err = ''; draw();
      api.accountDelete({ phone: L.phone, code }).then(() => {
        L.busy = false;
        try {
          ['ttokttok_v3_state_v1', 'ttokttok_auth_session_v1', 'ttokttok_signup_v1', 'ttokttok_v3_pending_pay_v1', 'ttokttok_admin_session_v1', 'ttokttok_chat_v1'].forEach((k) => {
            try { localStorage.removeItem(k); } catch (_) {}
            try { sessionStorage.removeItem(k); } catch (_) {}
          });
        } catch (_) {}
        closeSheet();
        ctx.resetAll();
        ctx.toast('회원 탈퇴를 마쳤어요. 그동안 이용해 주셔서 감사해요');
      }).catch((err) => {
        L.busy = false;
        const c = String((err && err.code) || '');
        L.err = c === 'code_mismatch' || c === 'code_expired' || c === 'no_code' || c === 'too_many_attempts' ? otpErrorText(err, 'verify')
          : c === 'network' || c === 'timeout' ? '인터넷 연결을 확인하고 다시 시도해 주세요.'
            : c === 'auth_required' || c === 'auth_failed' ? '본인확인이 만료됐어요. 인증번호를 다시 받아 주세요.'
            : c === 'mass_delete_blocked' ? '탈퇴 처리를 확인하고 있어요. 잠시 뒤 카카오 채널로 문의해 주세요.'
              : '지금은 탈퇴 처리에 문제가 생겼어요. 잠시 뒤 다시 시도해 주세요.';
        if (c === 'auth_required' || c === 'auth_failed') { L.step = 1; L.code = ''; }
        draw();
      });
    });
    bodyEl.querySelector('#lvBack').addEventListener('click', () => closeSheet());
  }
  draw();
}


/* ==========================================================================
   v161 — 후기 작성(F9) · 주소검색(D2/D3) · 쿠폰함(E8/D10) · 카드 등록(E6) · 알림 미리보기(G13)
         · 전화 예약 요청(D21) · 전자 동의서(D11) · 동의 이력(A3) · 이 기기 기록 지우기(H9)
   ========================================================================== */

/* ---------- 후기 작성 — 방문 완료 환자만, 서버 승인 대기로 등록 ---------- */
export function openReview(ctx, b) {
  if (!b) return;
  if (b.reviewed) { ctx.toast('이 방문의 후기는 이미 등록됐어요. 관리자 확인 후 표시돼요'); return; }
  if (b.status !== 'completed') { ctx.toast('방문 완료 후에만 후기를 남길 수 있어요'); return; }
  if (!b.serverId) { ctx.toast('예약 정보를 서버에서 확인한 뒤 후기를 남길 수 있어요. 예약 상태 새로고침을 눌러 주세요'); return; }
  if (!sessionToken()) { ctx.openAuth({ intent: 'login' }); return; }
  const R = { stars: 0, text: '', tags: [] };
  const p = ctx.partner(b.partnerId);
  function draw() {
    openSheet(`${String(p.name || '').replace(/[<>&"']/g, '')} 후기 작성`,
      '<p class="sheet-lead">실제 방문을 마친 분만 후기를 남길 수 있어요. 운영 확인(승인)을 거쳐 선생님 소개·찾기·홈에 표시돼요.</p>'
      + '<div style="text-align:center;margin:4px 0 10px"><div class="stars-row" role="group" aria-label="별점 선택" id="rvStars">'
      + [1, 2, 3, 4, 5].map((n) => `<button type="button" data-rv-star="${n}" class="${R.stars >= n ? 'on' : ''}" aria-label="별점 ${n}점" aria-pressed="${R.stars === n}">&#9733;</button>`).join('') + '</div>'
      + `<p class="notice" style="text-align:center">${R.stars ? `별점 ${R.stars} / 5` : '별점을 골라 주세요'}</p></div>`
      + '<div class="field" id="fRvText"><label for="rvText">후기 내용</label><textarea id="rvText" rows="4" maxlength="500" placeholder="예) 계단을 오를 때 훨씬 편해지셨어요. 설명도 쉽게 해 주셨어요.">' + escHtml(R.text) + '</textarea><p class="err">후기를 5자 이상 적어 주세요</p></div>'
      + `<div style="display:flex;flex-wrap:wrap;gap:6px;margin:2px 0 12px">${REVIEW_TAGS.map((t) => `<button class="chip" type="button" data-rv-tag="${t}" aria-pressed="${R.tags.includes(t)}">${t}</button>`).join('')}</div>`
      + '<p class="notice" style="margin-bottom:12px">선생님 실명·전화번호 등 개인정보는 적지 말아 주세요. 남겨 주신 후기는 운영 확인 후 표시돼요.</p>'
      + `<button class="btn" type="button" id="rvSubmit">${R.busy ? '등록 중…' : '후기 등록하기'}</button>`);
    bodyEl.querySelectorAll('[data-rv-star]').forEach((el) => el.addEventListener('click', () => { R.stars = Number(el.dataset.rvStar); draw(); }));
    bodyEl.querySelectorAll('[data-rv-tag]').forEach((el) => el.addEventListener('click', () => {
      const t = el.dataset.rvTag; const i = R.tags.indexOf(t);
      if (i >= 0) R.tags.splice(i, 1); else if (R.tags.length < 5) R.tags.push(t);
      draw();
    }));
    const ta = bodyEl.querySelector('#rvText');
    if (ta) ta.addEventListener('input', () => { R.text = ta.value; });
    const sb = bodyEl.querySelector('#rvSubmit');
    if (sb) sb.addEventListener('click', submit);
  }
  function submit() {
    if (R.busy) return;
    const text = String((bodyEl.querySelector('#rvText') || {}).value || R.text || '').trim();
    const okStars = R.stars >= 1 && R.stars <= 5;
    const okText = text.length >= 5;
    const fw = bodyEl.querySelector('#fRvText'); if (fw) fw.classList.toggle('invalid', !okText);
    if (!okStars) { ctx.toast('별점을 골라 주세요'); return; }
    if (!okText) { ctx.toast('후기를 5자 이상 적어 주세요'); return; }
    R.busy = true; draw();
    const payload = { bookingId: b.serverId, stars: R.stars, text, tags: R.tags.slice(), teacherId: b.partnerId };
    const send = () => {
      submitReview(payload).then((d) => {
        R.busy = false;
        b.reviewed = true; b.reviewId = (d && d.id) || ''; b.reviewStatus = (d && d.status) || 'pending';
        ctx.save();
        closeSheet();
        ctx.toast('후기가 등록됐어요. 관리자 확인 후 선생님 소개에 표시돼요');
        loadReviews(ctx, true).then((r) => { if (r && r.ok && !r.cached && !r.loading) ctx.rerenderSoon(); });
        ctx.rerender();
      }).catch((err) => {
        R.busy = false;
        const c = (err && err.code) || '';
        if (c === 'review_exists') { b.reviewed = true; ctx.save(); closeSheet(); ctx.toast('이 방문의 후기는 이미 등록됐어요'); ctx.rerender(); return; }
        if (isAuthErr(err)) { closeSheet(); reauthThen(ctx, send); return; }
        draw();
        if (c === 'visit_required') ctx.toast('방문 완료 후에만 후기를 남길 수 있어요');
        else if (c === 'patient_required' || c === 'forbidden') ctx.toast('방문 완료된 본인 예약에만 후기를 남길 수 있어요');
        else if (c === 'text_too_long') ctx.toast('후기는 500자까지 적을 수 있어요');
        else if (c === 'network' || c === 'timeout') ctx.toast('인터넷 연결을 확인해 주세요. 후기가 등록되지 않았어요');
        else ctx.toast('후기를 등록하지 못했어요. 잠시 뒤 다시 시도해 주세요');
      });
    };
    send();
  }
  draw();
}

/* ---------- 카카오(다음) 우편번호 주소 검색 (D2) ---------- */
let _pcLoading = null;
function loadPostcodeScript() {
  if (window.daum && window.daum.Postcode) return Promise.resolve(true);
  if (_pcLoading) return _pcLoading;
  _pcLoading = new Promise((resolve) => {
    let done = false;
    const finish = (ok) => { if (done) return; done = true; _pcLoading = null; resolve(!!ok); };
    try {
      const sc = document.createElement('script');
      sc.id = 'daumPostcode161';
      sc.src = 'https://t1.kakaocdn.net/mapjsapi/bundle/postcode/prod/postcode.v2.js';
      sc.addEventListener('load', () => finish(true));
      sc.addEventListener('error', () => finish(false));
      (document.head || document.body).appendChild(sc);
      setTimeout(() => finish(false), 8000);
    } catch (_) { finish(false); }
  });
  return _pcLoading;
}
export function openPostcode(ctx, onPick) {
  openSheet('주소 검색', '<div class="pc-embed" id="pcEmbed161"></div><p class="sheet-lead" style="margin-top:12px">주소 검색을 불러오지 못하면 주소를 직접 입력해 주세요.</p>');
  loadPostcodeScript().then((ok) => {
    const host = bodyEl.querySelector('#pcEmbed161');
    if (!ok || !window.daum || !window.daum.Postcode || !host) {
      const lead = bodyEl.querySelector('.sheet-lead');
      if (lead) lead.textContent = '주소 검색을 불러오지 못했어요. 주소를 직접 입력해 주세요.';
      ctx.toast('주소 검색을 불러오지 못했어요. 주소를 직접 입력해 주세요');
      return;
    }
    try {
      new window.daum.Postcode({
        oncomplete: (data) => {
          const addr = data.roadAddress || data.jibunAddress || '';
          const bname = String(data.bname || '').trim();
          const extra = (bname && addr.indexOf(bname) === -1) ? ` ${bname}` : '';
          const full = (addr + extra).trim();
          closeSheet();
          if (full && onPick) onPick(full);
        },
      }).embed(host);
    } catch (_) {
      ctx.toast('주소 검색을 열지 못했어요. 주소를 직접 입력해 주세요');
    }
  });
}

/* ---------- 현재 위치로 주소 찾기 (D3) — 브라우저 위치 + 카카오맵 좌표→주소 ---------- */
let _mapsLoading = null;
function loadKakaoMaps() {
  if (window.kakao && window.kakao.maps && window.kakao.maps.services) return Promise.resolve(true);
  if (_mapsLoading) return _mapsLoading;
  _mapsLoading = new Promise((resolve) => {
    let done = false;
    const finish = (ok) => { if (done) return; done = true; _mapsLoading = null; resolve(!!ok); };
    try {
      const sc = document.createElement('script');
      sc.id = 'kakaoMaps161';
      sc.src = 'https://dapi.kakao.com/v2/maps/sdk.js?appkey=d1425671c21567acb70343849b59d492&libraries=services&autoload=false';
      sc.addEventListener('load', () => {
        try { if (window.kakao && window.kakao.maps && window.kakao.maps.load) window.kakao.maps.load(() => finish(true)); else finish(true); } catch (_) { finish(true); }
      });
      sc.addEventListener('error', () => finish(false));
      (document.head || document.body).appendChild(sc);
      setTimeout(() => finish(false), 8000);
    } catch (_) { finish(false); }
  });
  return _mapsLoading;
}
export function openCurrentLocation(ctx, onPick) {
  if (!navigator.geolocation) { ctx.toast('이 기기에서는 현재 위치를 사용할 수 없어요'); return; }
  ctx.toast('현재 위치를 확인하고 있어요');
  navigator.geolocation.getCurrentPosition((pos) => {
    const lat = pos.coords.latitude; const lng = pos.coords.longitude;
    ctx.state.gps = { lat, lng, at: Date.now() };
    ctx.save();
    loadKakaoMaps().then((ok) => {
      if (!ok || !window.kakao || !window.kakao.maps || !window.kakao.maps.services) {
        ctx.toast('현재 위치를 확인했어요. 주소는 직접 입력해 주세요');
        return;
      }
      try {
        const geocoder = new window.kakao.maps.services.Geocoder();
        geocoder.coord2Address(lng, lat, (result, status) => {
          if (status === window.kakao.maps.services.Status.OK && result && result[0]) {
            const r = result[0];
            const addr = (r.roadAddress && r.roadAddress.address_name) || (r.address && r.address.address_name) || '';
            if (addr && onPick) { onPick(addr); ctx.toast('현재 위치 주소를 채웠어요. 동·호수를 붙여 주세요'); return; }
          }
          ctx.toast('현재 위치 주소를 찾지 못했어요. 주소를 직접 입력해 주세요');
        });
      } catch (_) { ctx.toast('현재 위치 주소를 찾지 못했어요. 주소를 직접 입력해 주세요'); }
    });
  }, () => { ctx.toast('위치 권한을 허용하면 현재 위치로 주소를 찾을 수 있어요'); }, { enableHighAccuracy: false, timeout: 8000, maximumAge: 60000 });
}

/* ---------- 쿠폰함 · 쿠폰 코드 (E8/D10) ---------- */
export function openCoupons(ctx) {
  /* v180 — 쿠폰은 계정에 귀속되는 혜택이라 게스트에게는 이전 계정 쿠폰을 보여주지 않는다 */
  if (loginBlocked(ctx, '쿠폰함')) return;
  const list = ctx.state.coupons || (ctx.state.coupons = []);
  /* v242 — 무료 평가는 별도 상품이 아니라 신규 가입 시 자동 적용되는 쿠폰이다(뮤즈 P0-1 단일 문장) */
  const evalUsed = !!ctx.state.evalUsed;
  const evalCard = `<div class="card coupon-eval242" id="couponEval242" style="padding:15px 16px;margin-bottom:9px">
      <div style="display:flex;justify-content:space-between;gap:8px;align-items:center"><b style="font-size: var(--fs-15);color: var(--ink)">신규 가입 무료 평가 40분 쿠폰</b><b style="color:${evalUsed ? 'var(--cap)' : 'var(--blue-d)'}">${evalUsed ? '사용 완료' : '자동 적용'}</b></div>
      <p style="margin:5px 0 0;font-size: var(--fs-14);color:var(--sub);line-height:1.6">${FREE_EVAL_SENTENCE} 휴대폰 번호 기준 1회예요.</p></div>`;
  function draw() {
    const cards = list.length ? list.map((c) => `<div class="card" style="padding:15px 16px;margin-bottom:9px" data-coupon-id="${c.id}">
        <div style="display:flex;justify-content:space-between;gap:8px;align-items:center"><b style="font-size: var(--fs-15);color: var(--ink)">${escHtml(c.title)}</b><b style="color:var(--blue-d)">${won(c.amount)}원</b></div>
        <p style="margin:5px 0 0;font-size: var(--fs-13);color:var(--sub)">${escHtml(c.desc)} · ${c.used ? '사용됨' : '사용 가능'}</p></div>`).join('')
      : '<p class="sheet-lead">아직 등록한 할인 쿠폰이 없어요. 발급받은 쿠폰 코드가 있으면 아래에서 등록해 보세요.</p>';
    openSheet('쿠폰함',
      '<p class="sheet-lead">신규 가입 시 무료 평가 쿠폰이 적용돼요. 무료 평가는 휴대폰 번호 기준 1회예요.</p>'
      + `<p class="menu-head" style="margin:0 4px 8px">신규 가입 무료 평가 쿠폰</p>${evalCard}`
      + `<p class="menu-head" style="margin:18px 4px 8px">보유 쿠폰 ${list.filter((c) => !c.used).length}장</p>${cards}`
      + '<p class="menu-head" style="margin:18px 4px 8px">할인 쿠폰 코드 등록</p>'
      + '<div class="field" id="fCoupon"><label for="couponCode">쿠폰 코드</label><input id="couponCode" type="text" maxlength="20" autocomplete="off" placeholder="쿠폰 코드 입력" value=""><p class="err">코드를 확인해 주세요</p></div>'
      + '<button class="btn" type="button" id="couponRegister">코드 등록하기</button>'
      + '<p class="notice" style="margin-top:8px">할인 쿠폰은 1회용이에요. 카드 결제는 정가로 결제되고, 쿠폰 할인은 똑똑쌤 상담팀 확인 후 카드 취소(환불)로 적용해 드려요.</p>');
    const rb = bodyEl.querySelector('#couponRegister');
    if (rb) rb.addEventListener('click', () => {
      const inp = bodyEl.querySelector('#couponCode'); const code = String((inp && inp.value) || '').trim().toUpperCase();
      const def = couponDefOf(code);
      const ok = !!def;
      bodyEl.querySelector('#fCoupon').classList.toggle('invalid', !ok);
      if (!ok) { ctx.toast('사용할 수 없는 코드예요. 다시 확인해 주세요'); return; }
      if (list.some((c) => c.code === code && !c.used)) { ctx.toast('이미 보유한 쿠폰이에요'); return; }
      const prev = list.find((c) => c.code === code);
      if (prev && prev.used) { ctx.toast('이미 사용한 코드예요'); return; }
      list.unshift({ id: 'cp-' + Date.now(), code, title: def.title, desc: def.desc, amount: def.amount, used: false, at: new Date().toISOString() });
      ctx.save(); closeSheet(); ctx.toast(`${def.title}(${won(def.amount)}원)을 받았어요`); ctx.rerender();
    });
  }
  draw();
}

/* ---------- 카드 등록 — 끝 4자리만 (E6 · 실제 결제는 토스 결제창) ---------- */
export function openCards(ctx) {
  if (loginBlocked(ctx, '내 카드 · 결제 수단')) return;
  const list = ctx.state.cards || (ctx.state.cards = []);
  const cards = list.length ? list.map((c) => `<div class="card" style="padding:15px 16px;margin-bottom:9px"><div style="display:flex;justify-content:space-between;gap:8px"><b style="font-size: var(--fs-15);color: var(--ink)">${escHtml(c.label || '내 카드')}</b><b>•••• ${escHtml(c.last4)}</b></div><p style="margin:5px 0 0;font-size: var(--fs-13);color:var(--faint)">${escHtml(c.brand || '카드')} · ${escHtml(String(c.at || '').slice(0, 10))} 등록 · 이 기기에만 저장</p></div>`).join('')
    : '<p class="sheet-lead">등록된 카드가 없어요. 결제할 때 토스페이먼츠 결제창에서 카드를 골라요.</p>';
  openSheet('내 카드',
    '<p class="sheet-lead">카드 끝 4자리만 이 기기에 적어 두고 결제 수단을 기억해요. 카드 번호 전체는 저장하지 않아요.</p>'
    + cards
    + '<div class="card" style="padding:15px 16px;margin-top:6px">'
    + '<div class="field"><label for="cdLabel">이름 (선택)</label><input id="cdLabel" type="text" maxlength="20" placeholder="예) 집 카드"></div>'
    + '<div class="field"><label for="cdBrand">카드사 (선택)</label><input id="cdBrand" type="text" maxlength="20" placeholder="예) 신한카드"></div>'
    + '<div class="field" id="fCdLast"><label for="cdLast4">카드 끝 4자리</label><input id="cdLast4" type="tel" inputmode="numeric" maxlength="4" placeholder="1234"><p class="err">숫자 4자리를 입력해 주세요</p></div>'
    + '<button class="btn" type="button" id="cdSave">카드 등록</button></div>');
  bodyEl.querySelector('#cdSave').addEventListener('click', () => {
    const last4 = digits((bodyEl.querySelector('#cdLast4') || {}).value || '').slice(0, 4);
    const ok = /^\d{4}$/.test(last4);
    bodyEl.querySelector('#fCdLast').classList.toggle('invalid', !ok);
    if (!ok) return;
    list.unshift({ id: 'cd-' + Date.now(), label: String((bodyEl.querySelector('#cdLabel') || {}).value || '').trim().slice(0, 20) || '내 카드', brand: String((bodyEl.querySelector('#cdBrand') || {}).value || '').trim().slice(0, 20), last4, at: new Date().toISOString() });
    ctx.save(); closeSheet(); ctx.toast('카드를 등록했어요 (끝 4자리 · 이 기기에만 저장)'); ctx.rerender();
  });
}

/* ---------- 알림 문구 미리보기 (G13 · 실제 발송 없음) ---------- */
export function openNotifPreview(ctx) {
  /* v174 — 알림 문구 템플릿은 비로그인(게스트)에게 열지 않는다 */
  if (!ctx.user().loggedIn) { openLoginRequired(ctx, '알림 문구 미리보기'); return; }
  const T = NOTIF_TEMPLATES;
  openSheet('알림 문구 미리보기',
    '<p class="sheet-lead">문자·알림톡으로 나갈 문구를 발송 전에 확인하는 화면이에요. 지금은 문자·알림톡 발송이 연결되어 있지 않아 이 화면에서 외부로 발송되지 않아요.</p>'
    + T.map((t) => `<div class="card" style="padding:14px 15px;margin-bottom:9px"><b style="font-size: var(--fs-14);color:var(--blue-d)">${escHtml(t.label)}</b>`
      + `<p style="margin:6px 0 0;font-size: var(--fs-14);font-weight:700;color: var(--ink)">${escHtml(t.title)}</p>`
      + `<p style="margin:4px 0 0;font-size: var(--fs-14);color:var(--sub);line-height:1.6">${escHtml(t.body)}</p>`
      + `<button class="btn soft sm" type="button" data-notif-copy="${t.id}" style="margin-top:9px">문구 복사</button></div>`).join('')
    + '<p class="notice">예약·확정 안내 문자는 똑똑쌤 상담팀이 발송 설정을 켜면 이 문구로 나가요.</p>');
  bodyEl.querySelectorAll('[data-notif-copy]').forEach((el) => el.addEventListener('click', () => {
    const t = T.find((x) => x.id === el.dataset.notifCopy); if (!t) return;
    const text = `${t.title}\n${t.body}`;
    if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(() => ctx.toast('알림 문구를 복사했어요')).catch(() => ctx.toast('복사하지 못했어요'));
    else ctx.toast('복사하지 못했어요');
  }));
}

/* ---------- 전화 문의 남기기 (D21 · 콜백 큐 — 이 기기 저장) ---------- */
export function openCallback(ctx) {
  const u = ctx.user();
  /* v180 — 게스트에게는 이전 계정의 전화 예약 요청 목록을 보여주지 않는다 */
  const list = u.loggedIn ? (ctx.state.callbacks || (ctx.state.callbacks = [])) : [];
  openSheet('전화로 답변받기',
    '<p class="sheet-lead">전화 상담은 운영하지 않고, 통화가 필요하면 번호를 남겨 주세요. 똑똑쌤 상담팀이 확인한 뒤 남겨주신 번호로 직접 전화드려요. 남긴 내용은 똑똑쌤 상담팀 문의함으로 전달돼요.</p>'
    + `<div class="field"><label for="cbName">이름</label><input id="cbName" type="text" maxlength="20" value="${escHtml(u.name || '')}" placeholder="예) 홍길동"></div>`
    + `<div class="field"><label for="cbPhone">휴대폰 번호</label><input id="cbPhone" type="tel" inputmode="numeric" value="${u.loggedIn ? fmtPhone(u.phone) : ''}" placeholder="010-0000-0000"></div>`
    + `<div class="field"><label for="cbTime">통화 희망 시간</label><select id="cbTime">${INQ_TIMES.map((t) => `<option>${t}</option>`).join('')}</select></div>`
    /* v173 — 전화 예약 요청에도 필수 개인정보 수집·이용 동의를 받는다 */
    + '<button class="agree" type="button" id="cbAgree" aria-pressed="false" style="margin-bottom:12px"><span class="check">' + icon('check', { size: 13, stroke: 3 }) + '</span><span>전화 안내를 위한 개인정보(이름·번호) 수집·이용에 동의해요<small>통화 안내에만 사용해요</small></span></button>'
    + '<button class="btn" type="button" id="cbSubmit">전화로 답변받기</button>'
    + (list.length ? `<p class="menu-head" style="margin:18px 4px 8px">최근 요청 ${list.length}건</p>` + list.slice(0, 3).map((c) => `<div class="card" style="padding:12px 14px"><p style="margin:0;font-size: var(--fs-13);color:var(--sub)">${escHtml(c.name)} · ${escHtml(c.time)} · ${escHtml(String(c.at || '').slice(0, 16).replace('T', ' '))}</p></div>`).join('') : ''));
  let cbAgreed = false;
  let cbBusy = false;
  bodyEl.querySelector('#cbAgree').addEventListener('click', () => { cbAgreed = !cbAgreed; bodyEl.querySelector('#cbAgree').setAttribute('aria-pressed', String(cbAgreed)); });
  bodyEl.querySelector('#cbSubmit').addEventListener('click', () => {
    if (cbBusy) return;
    const name = String((bodyEl.querySelector('#cbName') || {}).value || '').trim();
    const phone = normPhone((bodyEl.querySelector('#cbPhone') || {}).value || '');
    if (name.length < 2) { ctx.toast('이름을 2자 이상 입력해 주세요'); return; }
    if (!/^01[0-9]\d{8,9}$/.test(phone)) { ctx.toast('휴대폰 번호를 정확히 입력해 주세요'); return; }
    if (!cbAgreed) { ctx.toast('개인정보 수집·이용 동의가 필요해요'); return; }
    const time = (bodyEl.querySelector('#cbTime') || {}).value || '아무 때나 괜찮아요';
    const item = { id: 'cb-' + Date.now(), name, phone, time, at: new Date().toISOString(), serverId: '' };
    const saveLocal = (sid) => {
      item.serverId = sid || '';
      const cur = ctx.state.callbacks || (ctx.state.callbacks = []);
      cur.unshift(item);
      ctx.state.callbacks = cur.slice(0, 10);
      ctx.save();
    };
    /* v174 — 전화 예약 요청을 서버 접수(/api/intake/booking · passId consult)로 전송한다. 실패하면 이 기기에만 저장하고 정직하게 알린다. */
    cbBusy = true;
    const btn = bodyEl.querySelector('#cbSubmit');
    if (btn) { btn.disabled = true; btn.textContent = '보내는 중…'; }
    api.intakeBooking({
      name: name.slice(0, 40), phone, region: '', symptoms: `[전화 문의] ${time}`.slice(0, 200),
      wishTime: time, passId: 'consult', passName: '전화 문의', field: '전화 문의',
      note: `${time} 통화 희망 · 전화로 답변받기`, localNo: '', source: 'callback',
    }).then((d) => {
      cbBusy = false;
      saveLocal((d && d.id) || '');
      closeSheet(); ctx.toast('전화 문의를 남겼어요. 확인 후 전화드려요');
      ctx.rerender();
    }).catch(() => {
      cbBusy = false;
      saveLocal('');
      closeSheet(); ctx.toast('지금은 전화 문의가 전달되지 않았어요. 잠시 뒤 다시 눌러 주세요');
      ctx.rerender();
    });
  });
}

/* ---------- 방문 전 전자 동의서 5항목 (D11) ---------- */
export function openConsentSheet(ctx) {
  const cur = ctx.state.consentSheet || { agreed: {}, at: '' };
  const agreed = cur.agreed || {};
  const items = CONSENT_ITEMS.map((it) => {
    const on = agreed[it.key] !== undefined ? !!agreed[it.key] : (it.required ? false : false);
    return `<label class="consent-row" style="display:flex;gap:10px;align-items:flex-start;padding:12px 0;border-bottom:1px solid var(--line2)">`
      + `<input type="checkbox" data-consent-key="${it.key}" ${on ? 'checked' : ''} style="width:20px;height:20px;flex:none;margin-top:2px;accent-color:var(--blue-d)">`
      + `<span><b style="display:block;font-size: var(--fs-14);color: var(--ink)">${escHtml(it.title)} <em style="font-style:normal;font-size: var(--fs-13);color:${it.required ? 'var(--blue-d)' : 'var(--faint)'}">${it.required ? '필수' : '선택'}</em></b>`
      + `<span style="display:block;margin-top:3px;font-size: var(--fs-13);color:var(--sub);line-height:1.6">${escHtml(it.body)}</span></span></label>`;
  }).join('');
  openSheet('방문 전 전자 동의서',
    '<p class="sheet-lead">방문 전에 한 번만 확인하면 돼요. 필수 3항목에 동의해야 예약을 요청할 수 있고, 나머지 2항목은 직접 고를 수 있어요. 동의는 언제든 이 화면에서 철회할 수 있어요.</p>'
    + `<div class="card" style="padding:6px 16px">`
    + `<button class="agree consent-all" type="button" id="consentAll" aria-pressed="false" style="margin:6px 0 4px;width:100%"><span class="check">${icon('check', { size: 13, stroke: 3 })}</span><span><b style="font-size: var(--fs-15);color: var(--ink)" id="consentAllLabel">모두 동의</b><small>필수 3항목 · 선택 2항목을 한 번에 고르기</small></span></button>`
    + items + `</div>`
    + (cur.at ? `<p class="mini-note">최근 확인: ${escHtml(String(cur.at).slice(0, 16).replace('T', ' '))}</p>` : '')
    + `<button class="btn" type="button" id="consentSave" aria-disabled="${cur.at ? 'false' : 'true'}" style="margin-top:14px">${cur.at ? '변경한 동의 저장' : '동의하고 저장'}</button>`
    + `<p class="consent-err" id="consentErr" role="alert" hidden></p>`
    + `<p class="mini-note" id="consentHint" style="margin-top:6px"></p>`
    + '<p class="notice" style="margin-top:10px">이 동의서는 진단·처방·치료를 위한 문서가 아니며, 방문재활 서비스의 범위와 개인정보 처리 방법을 안내합니다.</p>');
  /* v176 — '모두 동의' 버튼: 누르면 필수·선택 5항목을 한 번에 켜고, 이미 모두 켜져 있으면 '모두 동의됨'으로 표시.
     항목을 하나라도 끄면 표시가 '모두 동의'로 돌아가고, 처음 동의일 때 필수 3항목이 비면 저장 버튼을 비활성화한다. */
  const consentBoxes = () => Array.from(bodyEl.querySelectorAll('[data-consent-key]'));
  const consentAllBtn = bodyEl.querySelector('#consentAll');
  const consentSaveBtn = bodyEl.querySelector('#consentSave');
  const consentHintEl = bodyEl.querySelector('#consentHint');
  const syncConsentAll = () => {
    const boxes = consentBoxes();
    const allOn = boxes.length > 0 && boxes.every((c) => c.checked);
    const requiredOk = CONSENT_ITEMS.filter((it) => it.required).every((it) => { const c = bodyEl.querySelector(`[data-consent-key="${it.key}"]`); return !!(c && c.checked); });
    if (consentAllBtn) {
      consentAllBtn.setAttribute('aria-pressed', String(allOn));
      consentAllBtn.classList.toggle('is-on', allOn);
      const lb = bodyEl.querySelector('#consentAllLabel');
      if (lb) lb.textContent = allOn ? '모두 동의됨' : '모두 동의';
    }
    /* 처음 동의(철회 아닌 경우)에는 필수 3항목이 모두 체크돼야 저장할 수 있다.
       v182 — disabled 대신 aria-disabled 로 '비활성처럼' 보이게 두고, 누르면 무엇이 빠졌는지 오류를 보여 준다(오류가 안 보이던 것 수정) */
    const canSave = !!cur.at || requiredOk;
    if (consentSaveBtn) { consentSaveBtn.removeAttribute('disabled'); consentSaveBtn.setAttribute('aria-disabled', String(!canSave)); }
    const errEl = bodyEl.querySelector('#consentErr');
    if (errEl && canSave) { errEl.hidden = true; errEl.textContent = ''; }
    if (consentHintEl) consentHintEl.textContent = requiredOk ? (allOn ? '필수·선택 항목에 모두 동의했어요' : '필수 항목에 동의했어요') : '필수 항목 3개에 동의하면 저장할 수 있어요';
  };
  if (consentAllBtn) consentAllBtn.addEventListener('click', () => {
    const boxes = consentBoxes();
    const allOn = boxes.length > 0 && boxes.every((c) => c.checked);
    boxes.forEach((c) => { c.checked = !allOn; });
    syncConsentAll();
  });
  bodyEl.querySelectorAll('[data-consent-key]').forEach((c) => c.addEventListener('change', syncConsentAll));
  syncConsentAll();
  bodyEl.querySelector('#consentSave').addEventListener('click', () => {
    const next = {};
    bodyEl.querySelectorAll('[data-consent-key]').forEach((c) => { next[c.dataset.consentKey] = !!c.checked; });
    const missing = CONSENT_ITEMS.filter((it) => it.required && !next[it.key]);
    /* v174 — 이미 동의한 적이 있으면 필수 항목을 해제해 철회하는 것도 저장한다(철회는 언제든 가능, 예약은 다시 동의해야 열림) */
    const withdrawing = !!cur.at && missing.length > 0;
    const changed = !!cur.at && CONSENT_ITEMS.some((it) => !!agreed[it.key] !== !!next[it.key]);
    if (missing.length && !cur.at) {
      const errEl = bodyEl.querySelector('#consentErr');
      const msg = `필수 항목에 아직 동의하지 않았어요: ${missing.map((it) => it.title).join(', ')}`;
      if (errEl) { errEl.textContent = msg; errEl.hidden = false; }
      ctx.toast(`필수 항목에 동의해 주세요: ${missing[0].title}`);
      return;
    }
    const at = new Date().toISOString();
    ctx.state.consentSheet = { agreed: next, at, withdrawn: withdrawing || undefined };
    appendConsent(ctx.state, 'visit_consent', { agreed: next, at, withdrawn: withdrawing || undefined });
    ctx.save(); closeSheet();
    ctx.toast(withdrawing ? '동의를 철회해 저장했어요. 철회한 항목은 예약할 때 다시 동의받아요' : (changed ? '변경한 동의를 저장했어요' : '전자 동의서를 확인했어요'));
    ctx.rerender();
  });
}

/* ---------- 동의 이력 (A3) ---------- */
export function openConsentHistory(ctx) {
  const list = (ctx.state.consents || []).slice();
  const rows = list.length ? list.map((c) => {
    const kind = c.kind === 'signup' ? '회원가입 동의' : (c.kind === 'visit_consent' ? '방문 전 전자 동의서' : (c.kind === 'booking' ? '예약 정책 확인' : c.kind));
    const detail = c.kind === 'signup'
      ? `이용약관·개인정보 필수 동의 · 광고성 정보 ${c.marketing ? '동의' : '거부'}${c.channel === 'kakao' ? ' · 카카오 로그인' : ''}`
      : (c.kind === 'visit_consent' ? Object.keys(c.agreed || {}).filter((k) => c.agreed[k]).length + '개 항목 동의' + (c.withdrawn ? ' · 일부 철회' : '') : '취소·환불 정책 확인');
    return `<div class="card" style="padding:13px 15px;margin-bottom:8px"><div style="display:flex;justify-content:space-between;gap:8px"><b style="font-size: var(--fs-14);color: var(--ink)">${escHtml(kind)}</b><span style="font-size: var(--fs-13);color:var(--faint)">${escHtml(String(c.at || '').slice(0, 16).replace('T', ' '))}</span></div><p style="margin:5px 0 0;font-size: var(--fs-13);color:var(--sub)">${escHtml(detail)}</p></div>`;
  }).join('') : '<p class="sheet-lead">아직 동의 기록이 없어요. 회원가입이나 방문 전 전자 동의서를 확인하면 여기에 남아요.</p>';
  openSheet('동의 이력',
    '<p class="sheet-lead">이 기기에 남은 동의 기록이에요. 이용약관·개인정보 수집·이용(필수)과 광고성 정보(선택)를 따로 남겨요.</p>'
    + rows
    + '<button class="btn soft" type="button" id="consentOpenBtn" style="margin-top:10px">방문 전 전자 동의서 확인</button>');
  const b = bodyEl.querySelector('#consentOpenBtn'); if (b) b.addEventListener('click', () => openConsentSheet(ctx));
}

/* ---------- 이 기기 기록 지우기 (H9) ---------- */
export function openWipe(ctx) {
  openSheet('이 기기 기록 지우기',
    '<p class="sheet-lead">이 기기에 저장된 똑똑쌤 기록(예약 내역·이용권·포인트·동의 이력·로그인)을 지워요. 서버에 저장된 예약·기록은 그대로 남고, 회원 탈퇴는 별도로 해 주세요. 되돌릴 수 없어요.</p>'
    + '<button class="btn line" type="button" id="wipeNo">취소</button>'
    + '<button class="btn" type="button" id="wipeYes" style="margin-top:9px;background:var(--red)">이 기기 기록 지우기</button>');
  bodyEl.querySelector('#wipeNo').addEventListener('click', () => closeSheet());
  bodyEl.querySelector('#wipeYes').addEventListener('click', () => {
    wipeDeviceStorage();
    closeSheet();
    try { window.location.reload(); } catch (_) { ctx.resetAll(); }
  });
}
