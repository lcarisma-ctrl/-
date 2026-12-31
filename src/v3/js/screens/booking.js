import { icon } from '../icons.js';
import { BRAND, PARTNERS, PLANS, TIMES, DAY_KO, won, daysLabel, SYMPTOMS, SAFE_OPTIONS, CONSENT_ITEMS, isPartnerReviewing, isPartnerBookable, isPartnerApproved, POLICY, holidayNameOf, monthCalendarHTML, avatarHtml, FREE_EVAL_SENTENCE, condLabelOf, consultTypeForPlan } from '../data.js';
import { api } from '../core/api.js';
import * as store from '../core/store.js';
import * as pay from '../core/pay.js';
import { digits } from '../core/auth.js';

export const title = '예약하기 — 똑똑쌤';

/* v214 — 입력값을 innerHTML 로 다시 그릴 때는 항상 이스케이프한다(저장형 XSS 방지) */
const escA = (v) => String(v == null ? '' : v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

const partnerOf = (id) => PARTNERS.find((p) => p.id === id) || PARTNERS[0];
const planOf = (id) => PLANS.find((p) => p.id === id) || PLANS[0];
const PAID_PRODUCTS = ['once', 'pack', 'pass'];
const isPaidProduct = (id) => PAID_PRODUCTS.includes(String(id || ''));
/* v165 — 방문 전 전자 동의서 필수 3항목(서비스·안전·개인정보) 동의 여부 */
function consentReady(ctx) {
  const ag = ctx.state.consentSheet && ctx.state.consentSheet.agreed;
  if (!ag) return false;
  return CONSENT_ITEMS.filter((it) => it.required).every((it) => ag[it.key] === true);
}
/* 이용권 사용(pass)은 PLANS 밖의 동적 상품 — 잔여 이용권 1장을 1회 차감 */
function planInfo(ctx, id) {
  if (id === 'pass') {
    const p = store.activePass(ctx.state);
    if (p) return { id: 'pass', passId: 'pass', name: `${p.name} 사용`, badge: '이용권', badgeCls: 'green', price: 0, free: true, isPass: true,
      meta: `남은 ${p.remaining}/${p.total}회 · 유효기간 ${p.expire}까지 · 1회 차감`, note: '추가 결제 0원' };
    return planOf('once');
  }
  return planOf(id);
}
const fmtPhone = (raw) => {
  const d = digits(raw).slice(0, 11);
  if (d.length > 7) return `${d.slice(0, 3)}-${d.slice(3, 7)}-${d.slice(7)}`;
  if (d.length > 3) return `${d.slice(0, 3)}-${d.slice(3)}`;
  return d;
};

function dateAtIso(iso) { return store.dateFromIso(iso); }

function slotTaken(partnerId, iso, time) {
  const m=time.match(/(오전|오후) (\d+):(\d+)/);if(m){let h=+m[2]%12;if(m[1]==='오후')h+=12;const at=new Date(iso+'T00:00:00');at.setHours(h,+m[3],0,0);if(at.getTime()<=Date.now())return true;}
  const pi = PARTNERS.findIndex((p) => p.id === partnerId);
  const off = store.offsetOfIso(iso) || 0;
  const seed = (pi * 7 + off * 13 + TIMES.indexOf(time) * 5) % 9;
  return seed === 0 || seed === 4;
}

/* v233 — 3단계 진행 표시: 예약 정보 → 확인·동의 → 결제(무료 평가는 요청) */
function progressHTML(step, paid) {
  const third = paid ? '결제' : '요청';
  if (step === 1) {
    return `<span class="pstep on"><i>1</i>예약 정보</span><span class="bar"></span><span class="pstep"><i>2</i>확인·동의</span><span class="bar"></span><span class="pstep"><i>3</i>${third}</span>`;
  }
  return `<span class="pstep done"><i>${icon('check', { size: 13 })}</i>예약 정보</span><span class="bar is-done"></span><span class="pstep on"><i>2</i>확인·동의</span><span class="bar"></span><span class="pstep"><i>3</i>${third}</span>`;
}

/* v163 · 날짜 칩 상태 — 지난(past) · 휴무(closed) · 마감(full, 남은 시간 없음) · 예약 가능(open)
   v168 — 대표님 결정(2026-12-24): "공휴일은 프리랜서니까 하고 싶으면 하는거지"
   → 공휴일·대체공휴일도 일괄 차단하지 않는다. 선생님 가능 요일이면 open(예약 가능)으로 열고,
     '공휴일' 표기(data-holiday · 라벨 · aria-label)만 남긴다. 선생님이 개별 휴무로 막은 날만 closed. */
function dateStateOf(partnerId, iso) {
  const p = partnerOf(partnerId);
  const d = dateAtIso(iso);
  if (!d) return { key: 'closed', label: '휴무', disabled: true };
  if (iso < store.isoToday()) return { key: 'past', label: '지난 날', disabled: true };
  const hol = holidayNameOf(iso);
  const holTag = hol ? { holiday: hol } : {};
  if (!p.days.includes(d.getDay())) return { key: 'closed', label: '휴무', disabled: true, ...holTag };
  if (!TIMES.some((tm) => !slotTaken(partnerId, iso, tm))) return { key: 'full', label: '마감', disabled: true, ...holTag };
  return { key: 'open', label: '예약 가능', disabled: false, ...holTag };
}

/* v177 — 예약 날짜 선택: 가로 날짜 줄 → 월간 달력 (이전 달·다음 달·오늘 · 일~토 7열 · 범례)
   · 공휴일: 호박색 '공휴일' 표시만 남기고 예약 가능 상태 유지(프리랜서 자율 · 일괄 차단 안 함)
   · 선생님 개별 휴무 요일 · 지난 날 · 마감: 회색 비활성 */
const CAL_LEGEND = [
  { cls: 'is-sel', label: '선택' },
  { cls: 'is-open', label: '예약 가능' },
  { cls: 'is-offbg', label: '휴무' },
  { cls: 'is-hol', label: '공휴일' },
];
function calYmOfBooking(b) {
  return /^\d{4}-(0[1-9]|1[0-2])$/.test(String(b.calYM || '')) ? String(b.calYM)
    : (b.dateIso && /^\d{4}-\d{2}/.test(b.dateIso) ? b.dateIso.slice(0, 7) : store.isoToday().slice(0, 7));
}
function bookingCalHTML(b, ctx) {
  const ym = calYmOfBooking(b);
  const y = Number(ym.slice(0, 4));
  const m = Number(ym.slice(5, 7)) - 1;
  return monthCalendarHTML({
    y, m, today: store.isoToday(), selected: b.dateIso || '', ns: 'book', id: 'bookMcal', titleId: 'bookCalTitle', ariaLabel: '예약 날짜 월간 달력',
    legend: CAL_LEGEND,
    cellOf: (iso, d) => {
      const st = dateStateOf(b.partnerId, iso);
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
function pickedDateHTML(b) {
  if (!b.dateIso) return '<p class="mcal-picked" id="bookCalPicked">날짜를 골라 주세요</p>';
  const d = dateAtIso(b.dateIso);
  if (!d) return '';
  const hol = holidayNameOf(b.dateIso);
  const label = `${d.getMonth() + 1}월 ${d.getDate()}일 (${DAY_KO[d.getDay()]})${hol ? ` · ${hol}` : ''}`;
  return `<p class="mcal-picked" id="bookCalPicked">고른 날짜 <b>${label}</b>${b.time ? ` · ${b.time}` : ''}</p>`;
}

function timeGridHTML(b) {
  if (!b.dateIso) return '<p class="notice" style="grid-column:1/-1">날짜를 먼저 골라 주세요.</p>';
  return TIMES.map((tm) => {
    const taken = slotTaken(b.partnerId, b.dateIso, tm);
    return `<button class="time-pick" type="button" data-time="${tm}" aria-pressed="${b.time === tm}" aria-label="${tm}${taken ? ' 마감' : ''}" ${taken ? 'disabled' : ''}>${tm}</button>`;
  }).join('');
}

function planListHTML(b, ctx) {
  const pass = store.activePass(ctx.state);
  const passBtn = pass ? `<button class="plan" type="button" data-plan="pass" aria-pressed="${b.product === 'pass'}">`
    + `<span class="check">${icon('check', { size: 13, stroke: 3 })}</span>`
    + `<span class="body"><span class="name">${pass.name} 사용<span class="badge green">잔여 ${pass.remaining}회</span></span>`
    + `<span class="meta">1회 차감 · 유효기간 ${pass.expire}까지</span></span>`
    + '<span class="amt"><b class="free">0원</b><span>추가 결제 없음</span></span></button>' : '';
  return passBtn + PLANS.map((p) => `<button class="plan" type="button" data-plan="${p.id}" aria-pressed="${b.product === p.id}">`
    + `<span class="check">${icon('check', { size: 13, stroke: 3 })}</span>`
    + `<span class="body"><span class="name">${p.name}${p.badge ? `<span class="badge ${p.badgeCls}">${p.badge}</span>` : ''}</span>`
    + `<span class="meta">${p.meta}</span></span>`
    + `<span class="amt"><b class="${p.free ? 'free' : ''}">${p.price === 0 ? '무료' : `${won(p.price)}원`}</b>`
    + `${p.note ? `<span>${p.note}</span>` : ''}</span></button>`).join('');
}

function couponOf(ctx, id) {
  if (!id) return null;
  const c = (ctx.state.coupons || []).find((x) => x && x.id === id && !x.used);
  return c || null;
}
function sumRowsHTML(plan, coupon) {
  /* v176 — 상품(무료 평가·1회권·10회권)과 쿠폰이 바뀌면 할인액·카드 결제액·최종 부담·환불 안내를 한 번에 다시 계산한다.
     쿠폰 할인액은 상품 금액을 넘지 않게 자르고(cap), 무료 평가처럼 0원 상품에는 쿠폰을 붙이지 않는다.
     v233 — Linear식 영수증 레이아웃: 얇은 보더 · 좌측 라벨 / 우측 우측정렬 숫자(tabular-nums). */
  const cp = (plan.price > 0 && coupon) ? coupon : null;
  const cpAmt = cp ? Math.min(Number(cp.amount) || 0, plan.price) : 0;
  const payNow = plan.price;
  const finalPay = Math.max(0, payNow - cpAmt);
  const cpTitle = cp ? String(cp.title || '쿠폰').replace(/</g, '&lt;') : '';
  const vd212 = store.validityDates212();
  return `<div class="receipt233-rows">
    <div class="sum-row"><span class="rk">${plan.name}</span><b class="rv">${plan.price === 0 ? '무료' : `${won(plan.price)}원`}</b></div>
    ${plan.id === 'pack' ? `<div class="sum-row"><span class="rk">10회 완주 포인트 <small>결제 확정 7일 뒤 · 최대 30% 사용 · 12개월 유효</small></span><b class="rv is-point">+${won(BRAND.reward)}P</b></div>` : ''}
    ${plan.isPass ? '<div class="sum-row"><span class="rk">이용권 차감</span><b class="rv is-point">1회</b></div>' : ''}
    ${plan.price > 0 && !plan.isPass ? '<div class="sum-row"><span class="rk">신규 가입 무료 평가 쿠폰 <small>첫 방문 무료 평가 40분 · 휴대폰 번호 기준 1회</small></span><b class="rv is-point">무료 제공</b></div>' : ''}
    ${cp ? `<div class="sum-row"><span class="rk">${cpTitle} 할인 <small>상담팀 확인 후 카드 취소·환불</small></span><b class="rv is-point">-${won(cpAmt)}원</b></div>` : ''}
    <div class="sum-row total"><span class="rk">${plan.price === 0 ? '결제 금액' : '카드 결제 금액'}</span><b class="rv">${plan.price === 0 ? '0원' : `${won(payNow)}원`}</b></div>
    ${cp ? `<div class="sum-row" data-final-pay><span class="rk">쿠폰 반영 최종 부담</span><b class="rv">${won(finalPay)}원</b></div>` : ''}
  </div>`
    + (cp ? `<p class="mini-note">카드 결제는 정가 ${won(payNow)}원으로 이뤄지고, 쿠폰 할인 ${won(cpAmt)}원은 똑똑쌤 상담팀 확인 후 카드 취소(환불)로 적용돼요. 실제 부담은 ${won(finalPay)}원이에요.</p>` : '')
    + (plan.price > 0 ? `<div class="sum-valid212" id="sumValid212">`
      + `<div class="sum-row"><span class="rk">이용권 만료일 <small>결제일 + 90일</small></span><b class="rv">${vd212.passLabel}</b></div>`
      + (plan.id === 'pack' ? `<div class="sum-row"><span class="rk">포인트 만료 <small>적립일 + 12개월</small></span><b class="rv">${vd212.pointLabel}</b></div>` : '')
      + '</div>' : '')
    + `<div class="receipt-rule233">`
    + `<div class="sum-row"><span class="rk">취소·환불 규정</span><b class="rv">방문 24시간 전 100% 환불</b></div>`
    + `<p class="receipt-rule-p">이후 취소·노쇼는 이용권 1회 차감${plan.price === 0 ? ' · 무료 평가 예약 확정 후 30일' : ` · 이용권 만료일 ${vd212.passLabel}(결제일 + 90일)`}${cp ? ` · 쿠폰 할인 ${won(cpAmt)}원은 카드 취소(환불)로 함께 돌려드려요` : ''}</p>`
    + `</div>`;
}

/* v176 — 쿠폰을 쓸 수 없는 상품(무료 평가·이용권 사용)에서는 쿠폰 칩을 비활성으로 보여 준다 */
function couponChipsHTML(ctx, b, plan) {
  const usable = plan.price > 0 && !plan.isPass;
  const list = (ctx.state.coupons || []).filter((c) => c && !c.used);
  if (!list.length) return '<button class="chip" type="button" data-act="coupons">쿠폰 등록 · 쿠폰함</button>';
  return list.map((c) => `<button class="chip" type="button" data-coupon-pick="${c.id}" aria-pressed="${usable && b.couponId === c.id}" ${usable ? '' : 'disabled aria-disabled="true"'}>${String(c.title || '쿠폰').replace(/</g, '&lt;')} -${won(Math.min(Number(c.amount) || 0, Math.max(0, plan.price)))}원</button>`).join('')
    + (usable ? '' : '<span class="mini-note" style="flex-basis:100%">할인 쿠폰은 무료 평가·이용권 사용에는 적용되지 않아요</span>')
    + '<button class="chip" type="button" data-act="coupons">쿠폰 등록 · 쿠폰함</button>';
}

function payReturnHTML(ctx) {
  const r = ctx.state.payReturn;
  if (!r) return '';
  if (r.type === 'confirming') {
    return '<div class="card" id="payReturnBox" style="margin-bottom:12px;border:1px solid var(--blue-ring);background:var(--blue-soft)"><b style="color:var(--ink-title)">결제를 확인하고 있어요…</b>'
      + '<p style="margin-top:6px;font-size: var(--fs-14);color:var(--sub)">카드를 닫지 마세요. 잠시만 기다려 주세요.</p></div>';
  }
  const title = r.type === 'timeout' ? '결제가 아직 확인되지 않았어요.' : (r.type === 'mismatch' ? '결제 금액을 확인하지 못해 확정하지 않았어요.' : '결제를 마치지 못했어요.');
  return `<div class="card" id="payReturnBox" role="alert" style="margin-bottom:12px;border:1px solid #F3C9C9;background:#FFF7F7">`
    + `<b style="color:#B42318">${title}</b>`
    + `<p style="margin-top:6px;font-size: var(--fs-14);color:var(--sub)">${escA(r.message || '')}${r.orderId ? `<br>주문번호 ${escA(r.orderId)}` : ''}</p>`
    + '<p style="margin-top:6px;font-size: var(--fs-13);color:var(--sub)">금액이 청구되지 않았거나 자동으로 취소돼요. 다시 시도하거나 고객센터로 문의해 주세요.</p></div>';
}

function ctaHTML(ctx) {
  const b = ctx.state.booking;
  const p = partnerOf(b.partnerId);
  const plan = planInfo(ctx, b.product);
  if (b.step === 1) {
    const ready = !!b.dateIso && !!b.time;
    const sum = ready
      ? `${p.name} · ${plan.name} · ${ctx.dateLabelIso(b.dateIso)} ${b.time}`
      : `${p.name} · ${plan.name} · 날짜와 시간을 골라 주세요`;
    return `<p class="cta-sum">${sum}</p><button class="btn" type="button" id="bookNext" ${ready ? '' : 'disabled'}>다음 단계로</button>`;
  }
  const busy = !!ctx.state._payBusy;
  const consentOk = consentReady(ctx);
  const label = plan.isPass ? '이용권 1회 사용하고 예약 요청하기' : (plan.price === 0 ? '무료 평가 요청하기' : `${won(plan.price)}원 결제하고 예약 요청하기`);
  /* v167 — 왜 안 눌리지? 대신 무엇이 남았는지 직상단 안내 + 안내/버튼 탭으로 바로 동의 화면·동의 칸으로 이동 (제출 차단은 그대로) */
  const canSubmit = b.agree && consentOk && !busy;
  const keep = busy ? 'disabled' : '';
  const hintKind = !consentOk ? 'consent' : (!b.agree ? 'agree' : '');
  const hintText = hintKind === 'consent'
    ? (b.agree ? '전자 동의서 필수 3항목 동의 필요 · 눌러서 동의하기' : '전자 동의서 3항목·개인정보 동의 · 눌러서 동의하기')
    : (hintKind === 'agree' ? '개인정보 수집·이용·환불 정책 동의 필요 · 눌러서 동의하기' : '');
  return `<p class="cta-sum">${p.name} · ${ctx.dateLabelIso(b.dateIso)} ${b.time}</p>`
    + (hintKind ? `<button class="cta-hint-btn" type="button" id="ctaConsentHint" data-hint="${hintKind}">${hintText}</button>` : '')
    + `<button class="btn" type="button" id="bookNext" aria-disabled="${canSubmit ? 'false' : 'true'}" ${keep}>${busy ? '처리 중…' : label}</button>`;
}

/* v167 — 심사 중 선생님은 예약·결제 차단 · 상담만 가능 (직접 URL #/booking/A 로 들어와도 막힌다)
   v214 — 죽은 달력·시간칩을 통째로 렌더하던 화면을 깔끔한 상담 전환 화면 1장으로 바꾼다(예약 가능으로 읽히는 UI 0건) */
function blockedHTML(p, ctx) {
  /* v217 — 예약 개방 가드: 승인 선생님이어도 보험 계약(활동 시작 전 적용)·면허 확인 전에는 예약·결제를 열지 않는다 */
  const approvedPending = isPartnerApproved(p);
  const badge = approvedPending ? '예약 준비 중' : '예시';
  const body = approvedPending
    ? '배상책임보험 가입(활동 시작 전 적용)과 활동 시작이 확인되면 예약·결제가 열려요. 지금은 카카오톡 채널이나 상담 신청으로 먼저 물어봐 주세요. 상담을 남겨 주시면 예약이 열릴 때 우선 안내해 드려요.'
    : '선생님이 합류하면 예약·결제가 열려요. 지금은 카카오톡 채널이나 상담 신청으로 먼저 물어봐 주세요. 상담을 남겨 주시면 합류 소식을 우선 안내해 드려요.';
  return `
  <div class="topbar">
    <button class="iconbtn" type="button" data-act="back" aria-label="뒤로">${icon('chev-left', { size: 23, stroke: 2 })}</button>
    <h1 class="ttl">상담 신청</h1>
  </div>
  <div class="pad" style="padding-top:8px">
    <section class="card consult-turn214" id="bookingBlocked" role="note">
      <span class="consult-turn-ic214" aria-hidden="true">${icon('chat', { size: 24 })}</span>
      <span class="badge consult-turn-badge214">${escA(badge)}</span>
      <h3>지금은 상담만 먼저 받아요</h3>
      <p>${body}</p>
      <a class="btn consult-turn-kakao214" href="${BRAND.kakaoUrl}" target="_blank" rel="noopener">카카오톡으로 상담하기</a>
      <button class="btn line" type="button" data-act="consult">상담 신청하기</button>
      <button class="btn line" type="button" data-act="find">선생님 찾기로 돌아가기</button>
      <p class="consult-sla214">영업일 1일 이내에 답변드려요</p>
    </section>
  </div>`;
}

export function html(ctx) {
  const b = ctx.state.booking;
  const consentOk = consentReady(ctx);
  if (!isPartnerBookable(partnerOf(b.partnerId))) return blockedHTML(partnerOf(b.partnerId), ctx);
  /* v163 · 지난·휴무·마감(공휴일 포함)으로 바뀐 날짜가 남아 있으면 비운다(초안 복원·자정 경과 포함) */
  if (b.step === 1 && b.dateIso && dateStateOf(b.partnerId, b.dateIso).disabled) { b.dateIso = ''; b.time = null; }
  const p = partnerOf(b.partnerId);
  const dr = ctx.state.draft && ctx.state.draft.booking && ctx.state.draft.at && (Date.now() - ctx.state.draft.at < 86400000) ? ctx.state.draft.booking : null;
  const drPlan = dr ? planInfo(ctx, dr.product || 'eval') : null;
  const drHas = !!(dr && (dr.dateIso || dr.step === 2 || isPaidProduct(dr.product)));
  const resumeBanner = (b.step === 1 && dr && drHas && !b._fromDraft && !b.dateIso)
    ? `<div class="card" id="draftBanner" style="margin-bottom:12px;border:1px solid var(--blue-ring);background:var(--blue-soft);padding:14px 15px"><b style="display:block;font-size: var(--fs-15);color: var(--ink)">작성 중인 예약이 있어요</b>`
      + `<p style="margin:5px 0 10px;font-size: var(--fs-13);color:var(--sub)">${dr.partnerId ? (PARTNERS.find((x) => x.id === dr.partnerId) || PARTNERS[0]).name : ''} · ${drPlan ? drPlan.name : ''} · ${dr.dateIso ? ctx.dateLabelIso(dr.dateIso) : '날짜 미선택'} ${dr.time || ''}</p>`
      + '<div style="display:grid;grid-template-columns:1fr 1fr;gap:6px"><button class="btn sm" type="button" data-act="draftResume">이어서 하기</button><button class="btn line sm" type="button" data-act="draftDiscard">지우기</button></div></div>'
    : '';
  if (b.step === 2) {
    const plan = planInfo(ctx, b.product);
    const pf = ctx.state.profile || {};
    const saved = [];
    if (pf.addr) saved.push({ label: '기본 주소', addr: pf.addr });
    (ctx.state.addresses || []).forEach((a) => { if (a && a.addr && a.addr !== pf.addr) saved.push({ label: a.label || '주소', addr: a.addr }); });
    return `
    <div class="topbar">
      <button class="iconbtn" type="button" data-act="back" aria-label="이전 단계">${icon('chev-left', { size: 23, stroke: 2 })}</button>
      <h1 class="ttl">예약하기</h1>
    </div>
    <div class="pad" style="padding-top:4px;padding-bottom:250px">
      ${payReturnHTML(ctx)}
      <div class="psteps" aria-label="예약 단계 2 / 3 · 확인·동의">${progressHTML(2, plan.price > 0)}</div>
      <div class="book-card">
        <h3>방문 정보</h3>
        <p class="hint">선생님이 찾아가실 주소와 연락처를 확인해 주세요.</p>
        <div class="field" id="fName"><label for="inName">이름</label>
          <input id="inName" type="text" placeholder="예) 홍길동" autocomplete="name" value="${escA(b.name)}">
          <p class="err">이름을 입력해 주세요</p></div>
        <div class="field" id="fPhone"><label for="inPhone">휴대폰 번호</label>
          <input id="inPhone" type="tel" inputmode="numeric" placeholder="010-0000-0000" autocomplete="tel" value="${escA(b.phone)}">
          <p class="err">휴대폰 번호를 정확히 입력해 주세요</p></div>
        <p class="who-hint234">가족·보호자가 대신 예약하시나요? 이름과 연락처는 신청하시는 분(보호자) 기준으로 적어 주세요.</p>
        <div class="field" id="fAddr"><label for="inAddr">방문 주소</label>
          <input id="inAddr" type="text" placeholder="예) 고양시 일산동구 중앙로 1080" autocomplete="street-address" value="${escA(b.addr)}">
          <p class="err">방문 주소를 입력해 주세요</p></div>
        ${saved.length ? `<div class="chips inline" style="margin:0 0 14px" role="group" aria-label="저장한 주소">${saved.map((a) => `<button class="chip" type="button" data-addr-pick="${escA(a.addr)}" aria-pressed="${b.addr === a.addr}">${escA(a.label)}</button>`).join('')}</div>` : ''}
        <div style="display:flex;gap:6px;margin:-4px 0 14px">
          <button class="btn soft sm" type="button" data-act="addrSearch">주소 검색</button>
          <button class="btn line sm" type="button" data-act="addrNow">현재 위치로 찾기</button>
        </div>
        <div style="margin-bottom:12px"><p class="flabel" style="margin:0 0 6px;font-size: var(--fs-13);font-weight:700;color:var(--sub)">불편한 곳 (선택)</p>
          <div class="chips inline" role="group" aria-label="불편한 곳 선택">${SYMPTOMS.map((sy) => `<button class="chip" type="button" data-symp="${sy}" aria-pressed="${(b.symptoms || []).includes(sy)}">${sy}</button>`).join('')}</div></div>
        <div class="field" style="margin-bottom:0"><label for="inMemo">선생님께 전할 말 (선택)</label>
          <textarea id="inMemo" rows="3" placeholder="예) 뇌졸중 이후 왼쪽 다리가 약해요. 엘리베이터가 있습니다.">${escA(b.memo)}</textarea></div>
      </div>
      <div class="book-card">
        <h3>안심 옵션 <span class="badge gray">선택</span></h3>
        <p class="hint">나중에 바꿀 수 있어요.</p>
        ${SAFE_OPTIONS.map((o) => `<button class="agree" type="button" data-safe="${o.key}" aria-pressed="${!!(b.safe && b.safe[o.key])}" style="margin-top:8px"><span class="check">${icon('check', { size: 13, stroke: 3 })}</span><span>${o.title} <span class="badge gray">${o.badge}</span><small>${o.desc}</small></span></button>`).join('')}
        <div class="consent-row">
          <button class="btn ${consentOk ? 'soft' : 'line'} sm" type="button" id="consentBtn" data-act="consent" aria-pressed="${consentOk}">${icon(consentOk ? 'check' : 'doc', { size: 16, stroke: 2 })}${consentOk ? '전자 동의서 동의 완료' : '전자 동의서 확인 · 필수 3항목'}</button>
          <span class="badge ${consentOk ? 'green' : 'coral'}" id="consentBadge">${consentOk ? '동의 완료 ✓' : '미동의 · 필수'}</span>
        </div>
      </div>
      <div class="book-card" id="payCard" ${plan.price === 0 ? 'hidden' : ''}>
        <h3>결제 수단</h3>
        <p class="hint">토스페이먼츠 결제창에서 카드·계좌이체·간편결제를 골라요.</p>
        <div class="card rows" style="margin-top:6px">
          <div class="row"><span class="k">결제</span><span class="v">토스페이먼츠</span></div>
          <div class="row"><span class="k">결제 금액</span><span class="v">${won(plan.price)}원 (VAT 포함)</span></div>
        </div>
        <p class="notice" style="margin-top:10px">${pay.TT_PAY_BANK_NOTICE}</p>
      </div>
      <div class="book-card receipt-card233" id="receiptCard233">
        <h3>결제 금액</h3>
        <div class="receipt233" data-sum-host>${sumRowsHTML(plan, couponOf(ctx, b.couponId))}</div>
        <div class="receipt-coupon233">
          <p class="rc-label">쿠폰</p>
          <div class="chips inline" role="group" aria-label="쿠폰 선택">
            ${couponChipsHTML(ctx, b, plan)}
          </div>
        </div>
        <p class="book-rule198" id="bookRulePay198"><b>포인트</b> 10회 완주·결제 확정 7일 뒤 ${won(BRAND.reward)}P 적립 · 이용권 결제 최대 30% 사용 · 적립 후 12개월 유효</p>
        <div class="pay-secure233" id="paySecure233">${icon('shield', { size: 20 })}<div><b>토스페이먼츠 보안 결제</b><span>카드 정보는 똑똑쌤에 저장되지 않아요. 이름·휴대폰·주소는 예약 확인과 방문 안내에만 사용해요.</span></div></div>
      </div>
      <button class="agree" type="button" id="agreeBtn" aria-pressed="${b.agree}">
        <span class="check">${icon('check', { size: 13, stroke: 3 })}</span>
        <span style="flex:1;min-width:0"><span style="display:flex;align-items:center;gap:6px;flex-wrap:wrap"><span>개인정보 수집·이용과 취소·환불 정책에 동의해요</span><span class="badge ${b.agree ? 'green' : 'coral'}" id="agreeBadge">${b.agree ? '동의 완료 ✓' : '미동의 · 필수'}</span></span><small>이름·휴대폰 번호·방문 주소는 예약 확인·방문 안내와 예약 관련 문자·알림톡 발송에만 사용해요  · 방문 24시간 전까지 100% 환불 · 이후 취소 시 1회 차감 · ${plan.price === 0 ? '무료 평가 예약 확정 후 30일' : '유효기간 90일'}</small></span>
      </button>
    </div>`;
  }

  return `
  <div class="topbar">
    <button class="iconbtn" type="button" data-act="back" aria-label="뒤로">${icon('chev-left', { size: 23, stroke: 2 })}</button>
    <h1 class="ttl">예약하기</h1>
  </div>
  <div class="pad" style="padding-top:4px;padding-bottom:180px">
    ${resumeBanner}
    <div class="psteps" aria-label="예약 단계 1 / 3 · 예약 정보">${progressHTML(1, planInfo(ctx, b.product).price > 0)}</div>
    <div class="book-card">
      <h3>담당 선생님</h3>
      <div class="teacher-mini">
        ${avatarHtml(p, { cls: 'm223 m223-56' })}
        <div class="body">
          <b data-bk-partner>${escA(p.name)} · ${escA(p.license)}</b>
          <span data-bk-meta>${escA(p.fieldLabel)} · ${escA(p.areas.join(' · '))} · ${daysLabel(p.days)} 가능</span>
        </div>
        <button class="chg" type="button" data-act="change">변경</button>
      </div>
    </div>
    <div class="book-card">
      <h3>무엇을 예약할까요?</h3>
      <p class="hint" id="bookEvalHint242">${FREE_EVAL_SENTENCE} 무료 평가는 휴대폰 번호 기준 1회 · 이미 사용하셨다면 1회권 ${won(BRAND.price)}원으로 자동 전환됩니다.</p>
      <div id="planList">${planListHTML(b, ctx)}</div>
      <p class="book-rule198" id="bookRule198"><b>포인트</b> 10회 완주·결제 확정 7일 뒤 ${won(BRAND.reward)}P 적립 · 이용권 결제 최대 30% 사용 · 적립 후 12개월 유효</p>
    </div>
    <div class="book-card is-cal">
      <h3>날짜와 시간</h3>
      <p class="hint">선생님이 가능한 요일만 열려 있어요. 공휴일도 선생님이 가능한 날이면 예약할 수 있어요.</p>
      <div id="dateRow" role="group" aria-label="날짜 선택">${bookingCalHTML(b, ctx)}${pickedDateHTML(b)}</div>
      <div class="time-grid" id="timeGrid" role="group" aria-label="시간 선택">${timeGridHTML(b)}</div>
    </div>
  </div>`;
}

function finalizeEval(ctx, b, d, localNo) {
  const plan = planOf('eval');
  const booking = store.makeBooking({
    id: localNo, orderId: localNo, serverId: (d && d.id) || '', status: 'requested',
    partnerId: b.partnerId, planId: 'eval', dateIso: b.dateIso, time: b.time,
    name: b.name.trim(), phone: digits(b.phone), addr: b.addr.trim(), memo: (b.memo || '').trim(),
    pay: '무료', amount: 0, paymentStatus: 'free',
  });
  store.upsertBooking(ctx.state, booking);
  ctx.state.reservation = Object.assign({}, booking);
  ctx.state.evalUsed = true;
  try {
    const cs = ctx.state.consents || (ctx.state.consents = []);
    cs.unshift({ id: 'cs-' + Date.now(), kind: 'booking', at: new Date().toISOString(), bookingId: localNo, refundPolicy: true });
    ctx.state.consents = cs.slice(0, 30);
    ctx.state.draft = null;
  } catch (_) {}
  ctx.state.booking = {
    step: 1, partnerId: b.partnerId, product: 'eval', dateIso: '', time: null,
    name: '', phone: '', addr: '', memo: '', pay: '토스페이먼츠', agree: false,
  };
  ctx.state.payReturn = null;
  ctx.save();
  ctx.go('done');
}

function submitEval(ctx, b) {
  const localNo = store.genOrderId(ctx.state.bookings);
  ctx.state._payBusy = true;
  ctx.rerender();
  const p = partnerOf(b.partnerId);
  const payload = {
    name: b.name.trim().slice(0, 40), phone: digits(b.phone),
    region: b.addr.trim().slice(0, 80), symptoms: `${(b.symptoms || []).join(', ')} ${(b.memo || '').trim()}`.trim().slice(0, 1000),
    wishTime: `${b.dateIso} ${b.time}`.trim(),
    passId: 'eval', passName: '첫 방문 평가',
    dateIso: b.dateIso, time: b.time, note: `${(b.memo || '').trim()}${b.safe && b.safe.recordShare ? ' [일지·사진 공유 동의]' : ''}${b.safe && b.safe.observe ? ' [실시간 참관 희망]' : ''}`.trim().slice(0, 1000),
    localNo, source: 'web',
  };
  return api.intakeBooking(payload).then((d) => {
    ctx.state._payBusy = false;
    finalizeEval(ctx, b, d, localNo);
    ctx.toast('무료 평가 요청을 보냈어요');
  }).catch((err) => {
    ctx.state._payBusy = false;
    const c = (err && err.code) || '';
    if (c === 'free_eval_used') {
      ctx.toast(`이 번호로는 무료 평가를 이미 사용했어요. 1회권 ${won(BRAND.price)}원으로 바뀌었어요`);
      b.product = 'once';
      ctx.rerender();
      return;
    }
    ctx.rerender();
    if (c === 'network' || c === 'timeout') ctx.toast('인터넷 연결을 확인해 주세요. 요청이 전송되지 않았어요');
    else if (c === 'invalid_phone') ctx.toast('휴대폰 번호를 다시 확인해 주세요');
    else if (c === 'name_required') ctx.toast('이름을 2자 이상 입력해 주세요');
    else ctx.toast('예약 요청을 보내지 못했어요. 잠시 뒤 다시 시도해 주세요');
  });
}

function submitPay(ctx, b) {
  const plan = planOf(b.product);
  if (!pay.payAllowedPass(plan.passId)) {
    ctx.toast(`지금은 1회권(${won(BRAND.price)}원)과 10회권(${won(BRAND.pack10)}원)만 결제할 수 있어요`);
    return Promise.resolve();
  }
  const orderId = store.genOrderId(ctx.state.bookings);
  const amount = plan.price;
  store.savePendingPay({
    orderId, localNo: orderId, passId: plan.passId, planId: plan.id, amount,
    partnerId: b.partnerId, dateIso: b.dateIso, time: b.time,
    name: b.name.trim(), phone: digits(b.phone), addr: b.addr.trim(), memo: (b.memo || '').trim(),
    /* v173 — 결제 실패·취소·뒤로가기 복귀 때도 쿠폰·증상·안심 옵션을 그대로 복원한다 */
    couponId: b.couponId || '', symptoms: Array.isArray(b.symptoms) ? b.symptoms.slice() : [], safe: Object.assign({}, b.safe || {}),
    at: Date.now(),
  });
  ctx.state._payBusy = true;
  ctx.rerender();
  const orderName = plan.id === 'pack' ? '똑똑쌤 10회 이용권 (60분×10회)' : '똑똑쌤 방문 재활 1회 (60분)';
  return pay.PAY.createOrder({
    orderId, passId: plan.passId, amount, kind: 'booking',
    name: b.name.trim().slice(0, 40), phone: digits(b.phone),
    region: b.addr.trim().slice(0, 80), symptoms: `${(b.symptoms || []).join(', ')} ${(b.memo || '').trim()}`.trim().slice(0, 1000),
    wishTime: `${b.dateIso} ${b.time}`.trim(),
    dateIso: b.dateIso, time: b.time, note: `${(b.memo || '').trim()}${b.safe && b.safe.recordShare ? ' [일지·사진 공유 동의]' : ''}${b.safe && b.safe.observe ? ' [실시간 참관 희망]' : ''}`.trim().slice(0, 1000), localNo: orderId,
  }).then((resp) => {
    const oid = String((resp && resp.orderId) || orderId);
    const amt = Number(resp && resp.amount) || amount;
    const cur = store.loadPendingPay();
    if (cur) { cur.orderId = oid; store.savePendingPay(cur); }
    const req = {
      /* v236 — 토스 v2 requestPayment() 필수값: 결제 수단(CARD). 없으면 INVALID_PARAMETERS 로 결제창이 열리지 않는다 */
      method: 'CARD',
      orderId: oid, orderName,
      successUrl: `${pay.payBaseUrl()}?payment=success`,
      failUrl: `${pay.payBaseUrl()}?payment=fail`,
      amount: { currency: 'KRW', value: amt },
    };
    if (b.name) req.customerName = b.name.trim().slice(0, 100);
    const ph = digits(b.phone);
    if (ph.length >= 8 && ph.length <= 15) req.customerMobilePhone = ph;
    return pay.requestTossPayment(req);
  }).then(() => {
    // 토스 결제창으로 이동했다면 이 아래는 실행되지 않는다.
    ctx.state._payBusy = false;
    ctx.rerender();
  }).catch((err) => {
    ctx.state._payBusy = false;
    store.clearPendingPay();
    const c = String((err && err.code) || '');
    const code = /^SDK/.test(c) ? 'SDK' : c;
    const msg = code === 'SDK' ? '결제 모듈을 열지 못했어요. 인터넷 연결을 확인하고 다시 시도해 주세요.'
      : (/^PAY_|^NEED_|^REJECT_|^EXCEED_|^INVALID_|^NOT_SUPPORTED/.test(c) ? pay.tossPayErr(c) : pay.payErrorText(err));
    ctx.state.payReturn = { type: 'failed', code: c, message: msg };
    ctx.rerender();
    ctx.toast('결제를 시작하지 못했어요. 다시 시도해 주세요');
  });
}

function submitPass(ctx, b) {
  const p = store.activePass(ctx.state);
  if (!p) { ctx.toast('사용할 수 있는 이용권이 없어요'); b.product = ctx.state.evalUsed ? 'once' : 'eval'; ctx.rerender(); return Promise.resolve(); }
  const localNo = store.genOrderId(ctx.state.bookings);
  ctx.state._payBusy = true;
  ctx.rerender();
  const payload = {
    name: b.name.trim().slice(0, 40), phone: digits(b.phone),
    region: b.addr.trim().slice(0, 80), symptoms: `${(b.symptoms || []).join(', ')} ${(b.memo || '').trim()}`.trim().slice(0, 1000),
    wishTime: `${b.dateIso} ${b.time}`.trim(),
    passId: 'pass', passName: `${p.name} 사용`,
    dateIso: b.dateIso, time: b.time, note: (b.memo || '').trim().slice(0, 1000),
    localNo, source: 'web',
  };
  return api.intakeBooking(payload).then((d) => {
    ctx.state._payBusy = false;
    store.usePass(ctx.state, p.id);
    const booking = store.makeBooking({
      id: localNo, orderId: '', serverId: (d && d.id) || '', status: 'requested',
      partnerId: b.partnerId, planId: 'once', dateIso: b.dateIso, time: b.time,
      name: b.name.trim(), phone: digits(b.phone), addr: b.addr.trim(), memo: (b.memo || '').trim(),
      pay: `${p.name} 사용`, amount: 0, paymentStatus: 'pass', passUseId: p.id,
    });
    store.upsertBooking(ctx.state, booking);
    ctx.state.reservation = Object.assign({}, booking);
    ctx.state.booking = {
      step: 1, partnerId: b.partnerId, product: 'eval', dateIso: '', time: null,
      name: '', phone: '', addr: '', memo: '', pay: '토스페이먼츠', agree: false,
    };
    ctx.state.payReturn = null;
    try { const cs = ctx.state.consents || (ctx.state.consents = []); cs.unshift({ id: 'cs-' + Date.now(), kind: 'booking', at: new Date().toISOString(), bookingId: localNo, refundPolicy: true }); ctx.state.consents = cs.slice(0, 30); ctx.state.draft = null; } catch (_) {}
    ctx.save();
    ctx.go('done');
    ctx.toast('이용권 1회를 사용해 예약 요청을 보냈어요');
  }).catch((err) => {
    ctx.state._payBusy = false;
    ctx.rerender();
    const c = (err && err.code) || '';
    if (c === 'network' || c === 'timeout') ctx.toast('인터넷 연결을 확인해 주세요. 요청이 전송되지 않았어요');
    else if (c === 'invalid_phone') ctx.toast('휴대폰 번호를 다시 확인해 주세요');
    else if (c === 'name_required') ctx.toast('이름을 2자 이상 입력해 주세요');
    else ctx.toast('예약 요청을 보내지 못했어요. 잠시 뒤 다시 시도해 주세요');
  });
}

export function mount(el, ctx) {
  const b = ctx.state.booking;
  const p0 = partnerOf(b.partnerId);
  /* v167 — 심사 중 선생님: 예약·결제 제출 경로 전체를 막고 상담으로 보낸다 */
  if (!isPartnerBookable(p0)) {
    ctx.state._bookingResumeSubmit = false;
    ctx.setFixed('');
    el.addEventListener('click', (e) => {
      const act = e.target.closest('[data-act]');
      if (!act) return;
      const a = act.dataset.act;
      if (a === 'consult') {
        const pf0 = condLabelOf(p0.field) || p0.fieldLabel || '';
        ctx.state.consult.teacherId = p0.id; ctx.state.consult.planId = (b && b.product) || 'eval'; ctx.state.consult.type = consultTypeForPlan(ctx.state.consult.planId);
        ctx.state.consult.fieldCtx = pf0; ctx.state._consultKeepField = !!pf0;
        ctx.state._consultKeepTeacher = true; ctx.state._consultKeepPlan = true; ctx.state._consultKeepForm = true; ctx.state.consult._formOpen211 = true;
        ctx.go('consult', { push: true, anchor: 'inquiry' });
      }
      else if (a === 'back') ctx.back('home');
      else if (a === 'find') ctx.go('find');
    });
    return;
  }
  const saveDraft = () => {
    try {
      /* v165 — 유료 상품 선택도 초안으로 저장(날짜를 고르기 전에 새로고침·이동해도 선택이 사라지지 않게)
         v174 — 동의 체크(agree)는 초안에 저장하지 않는다(재방문·새로고침 때 기본 미동의) */
      if (b.dateIso || b.step === 2 || b.addr || (b.symptoms && b.symptoms.length) || isPaidProduct(b.product)) {
        ctx.state.draft = { booking: JSON.parse(JSON.stringify({ step: b.step, partnerId: b.partnerId, product: b.product, dateIso: b.dateIso, time: b.time, name: b.name, phone: b.phone, addr: b.addr, memo: b.memo, symptoms: b.symptoms || [], safe: b.safe || {}, couponId: b.couponId || '', agree: false })), at: Date.now() };
        ctx.save();
      }
    } catch (_) {}
  };
  // 무료 평가를 이미 사용한 번호면 이용권(있으면) 또는 1회권으로 바꿔 둔다
  if (b.step === 1 && b.product === 'eval' && ctx.state.evalUsed) b.product = store.activePass(ctx.state) ? 'pass' : 'once';
  if (b.step === 1 && b.product === 'pass' && !store.activePass(ctx.state)) b.product = ctx.state.evalUsed ? 'once' : 'eval';
  // 2단계 — 저장한 내 정보로 빈 칸을 채운다
  if (b.step === 2) {
    const u = ctx.user();
    const pf = ctx.state.profile || {};
    const fill = (id, key, val) => {
      const inp = el.querySelector('#' + id);
      if (inp && !inp.value && val) { inp.value = val; b[key] = val; }
    };
    fill('inName', 'name', pf.guardianName || pf.name || u.name || '');
    fill('inPhone', 'phone', u.loggedIn ? fmtPhone(u.phone) : '');
    fill('inAddr', 'addr', pf.addr || '');
  }
  const focusAgree = () => {
    const ag = el.querySelector('#agreeBtn');
    if (ag) {
      ag.scrollIntoView({ behavior: 'smooth', block: 'center' });
      ag.classList.add('is-need');
      clearTimeout(mount._agT);
      mount._agT = setTimeout(() => ag.classList.remove('is-need'), 2000);
    }
    ctx.toast('개인정보 수집·이용·취소·환불 정책 동의가 필요해요');
  };
  const syncCta = () => {
    const bar = document.querySelector('#fixed .cta-bar');
    if (bar) { bar.innerHTML = ctaHTML(ctx); bindNext(); }
  };
  /* v177 — 예약 날짜 달력만 다시 그린다(월 이동·날짜 선택 때 화면 스크롤 유지) */
  const refreshCal = () => {
    const host = el.querySelector('#dateRow');
    if (host) host.innerHTML = bookingCalHTML(b, ctx) + pickedDateHTML(b);
    const tg = el.querySelector('#timeGrid');
    if (tg) tg.innerHTML = timeGridHTML(b);
    saveDraft();
    syncCta();
  };

  const bindNext = () => {
    const btn = document.querySelector('#bookNext');
    if (!btn) return;
    const hint = document.querySelector('#ctaConsentHint');
    if (hint) hint.addEventListener('click', () => {
      if (hint.dataset.hint === 'consent') ctx.sheets.openConsentSheet(ctx);
      else focusAgree();
    });
    btn.addEventListener('click', () => {
      if (b.step === 1) {
        if (b.dateIso && dateStateOf(b.partnerId, b.dateIso).disabled) { b.dateIso = ''; b.time = null; ctx.toast('날짜와 시간을 골라 주세요'); ctx.rerender(); return; }
        if (!b.dateIso || !b.time) { ctx.toast('날짜와 시간을 골라 주세요'); return; }
        b.step = 2;
        ctx.rerender();
        return;
      }
      const okName = validate('fName', 'inName', (v) => v.length >= 2);
      const okPhone = validate('fPhone', 'inPhone', (v) => /^01[0-9]-?\d{3,4}-?\d{4}$/.test(v.replace(/\s/g, '')));
      const okAddr = validate('fAddr', 'inAddr', (v) => v.length >= 6);
      if (!okName || !okPhone || !okAddr) { ctx.toast('입력하지 않은 항목을 확인해 주세요'); return; }
      /* v167 — 동의 전에는 제출을 막되, 탭하면 바로 동의서 시트를 열거나 동의 칸으로 안내한다 */
      if (!consentReady(ctx)) { ctx.toast('방문 전 전자 동의서 필수 3항목에 먼저 동의해 주세요'); ctx.sheets.openConsentSheet(ctx); return; }
      if (!b.agree) { focusAgree(); return; }
      if (ctx.state._payBusy) return;
      /* v166 — 실제 예약 확정·결제 시점: 로그인(OTP) 세션이 없으면 휴대폰 본인확인을 한 번 받는다.
         인증이 끝나면 finishAuth → 다시 그려질 때 _bookingResumeSubmit 으로 자동 이어간다. */
      if (!ctx.user().loggedIn) {
        ctx.state._bookingResumeSubmit = true;
        ctx.openAuth({ intent: 'login', mode: 'phone', phone: digits(b.phone), purpose: 'booking' });
        ctx.toast('예약을 마치려면 휴대폰 본인확인 한 번만 해 주세요');
        return;
      }
      submitNow();
    });
  };

  function submitNow() {
    /* v167 — 버튼이 눌리는 UX 로 바뀌어도 제출 직전에 동의(전자 동의서 필수 3 + 정책 동의)를 다시 확인한다 */
    if (!b.agree || !consentReady(ctx)) { ctx.rerender(); return; }
    const plan = planInfo(ctx, b.product);
    if (plan.isPass) submitPass(ctx, b);
    else if (plan.price === 0) submitEval(ctx, b);
    else submitPay(ctx, b);
  }

  function validate(wrapId, inputId, test) {
    const wrapEl = el.querySelector(`#${wrapId}`);
    const input = el.querySelector(`#${inputId}`);
    if (!wrapEl || !input) return true;
    const ok = test(input.value.trim());
    wrapEl.classList.toggle('invalid', !ok);
    return ok;
  }

  ctx.onLeave(saveDraft);
  ctx.setFixed(`<div class="cta-bar">${ctaHTML(ctx)}</div>`);
  bindNext();

  /* v166 — 예약 본인확인(OTP)을 마치고 돌아오면 예약 제출을 자동으로 이어간다 */
  if (ctx.state._bookingResumeSubmit) {
    if (b.step === 2 && ctx.user().loggedIn) {
      ctx.state._bookingResumeSubmit = false;
      setTimeout(() => { try { if (!ctx.state._payBusy) submitNow(); } catch (_) {} }, 40);
    } else if (!ctx.user().loggedIn) {
      ctx.state._bookingResumeSubmit = false;
    }
  }

  el.addEventListener('click', (e) => {
    const act = e.target.closest('[data-act]');
    if (act) {
      if (act.dataset.act === 'back') {
        if (b.step === 2) { b.step = 1; saveDraft(); ctx.rerender(); } else ctx.back('home');
      } else if (act.dataset.act === 'addrSearch') {
        ctx.sheets.openPostcode(ctx, (addr) => {
          b.addr = addr.slice(0, 120);
          const inp = el.querySelector('#inAddr'); if (inp) inp.value = b.addr;
          saveDraft();
        });
      } else if (act.dataset.act === 'addrNow') {
        ctx.sheets.openCurrentLocation(ctx, (addr) => {
          b.addr = addr.slice(0, 120);
          const inp = el.querySelector('#inAddr'); if (inp) inp.value = b.addr;
          saveDraft();
        });
      } else if (act.dataset.act === 'consent') {
        ctx.sheets.openConsentSheet(ctx);
      } else if (act.dataset.act === 'coupons') {
        ctx.sheets.openCoupons(ctx);
      } else if (act.dataset.act === 'draftResume') {
        const dr = ctx.state.draft && ctx.state.draft.booking;
        if (dr) {
          Object.assign(ctx.state.booking, JSON.parse(JSON.stringify(dr)), { _fromDraft: true, agree: false });
          ctx.rerender();
        }
      } else if (act.dataset.act === 'draftDiscard') {
        ctx.state.draft = null; ctx.save(); ctx.rerender();
      } else if (act.dataset.act === 'change') {
        ctx.sheets.openPartnerPick(ctx, (id) => {
          b.partnerId = id; b.dateIso = ''; b.time = null;
          ctx.rerender();
        });
      }
      return;
    }
    const planBtn = e.target.closest('#planList .plan');
    if (planBtn) {
      b.product = planBtn.dataset.plan;
      el.querySelectorAll('#planList .plan').forEach((x) => x.setAttribute('aria-pressed', String(x === planBtn)));
      const plan = planInfo(ctx, b.product);
      const payCard = el.querySelector('#payCard');
      if (payCard) payCard.hidden = plan.price === 0;
      const sumHost = el.querySelector('[data-sum-host]');
      if (sumHost) sumHost.innerHTML = sumRowsHTML(plan, couponOf(ctx, b.couponId));
      saveDraft();
      syncCta();
      return;
    }
    const sym = e.target.closest('[data-symp]');
    if (sym) {
      const sy = sym.dataset.symp;
      const list = b.symptoms || (b.symptoms = []);
      const i = list.indexOf(sy);
      if (i >= 0) list.splice(i, 1); else list.push(sy);
      sym.setAttribute('aria-pressed', String(i < 0));
      saveDraft();
      return;
    }
    const safe = e.target.closest('[data-safe]');
    if (safe) {
      b.safe = b.safe || {};
      b.safe[safe.dataset.safe] = !b.safe[safe.dataset.safe];
      safe.setAttribute('aria-pressed', String(!!b.safe[safe.dataset.safe]));
      saveDraft();
      return;
    }
    const cpn = e.target.closest('[data-coupon-pick]');
    if (cpn) {
      if (cpn.disabled) return;
      b.couponId = b.couponId === cpn.dataset.couponPick ? '' : cpn.dataset.couponPick;
      const plan2 = planInfo(ctx, b.product);
      const sumHost2 = el.querySelector('[data-sum-host]');
      if (sumHost2) sumHost2.innerHTML = sumRowsHTML(plan2, couponOf(ctx, b.couponId));
      el.querySelectorAll('[data-coupon-pick]').forEach((x) => x.setAttribute('aria-pressed', String(x.dataset.couponPick === b.couponId)));
      saveDraft();
      return;
    }
    const addrPick = e.target.closest('[data-addr-pick]');
    if (addrPick) {
      b.addr = addrPick.dataset.addrPick;
      const inp = el.querySelector('#inAddr'); if (inp) { inp.value = b.addr; }
      el.querySelectorAll('[data-addr-pick]').forEach((x) => x.setAttribute('aria-pressed', String(x === addrPick)));
      return;
    }
    const mcalEl = e.target.closest('[data-mcal-ns="book"]');
    if (mcalEl) {
      if (mcalEl.disabled) return;
      if (mcalEl.hasAttribute('data-mcal-nav')) {
        const [cy, cm] = calYmOfBooking(b).split('-').map(Number);
        const nd = new Date(cy, cm - 1 + (Number(mcalEl.getAttribute('data-mcal-nav')) || 0), 1);
        b.calYM = `${nd.getFullYear()}-${String(nd.getMonth() + 1).padStart(2, '0')}`;
        ctx.save();
        refreshCal();
        return;
      }
      if (mcalEl.hasAttribute('data-mcal-today')) {
        const today = store.isoToday();
        b.calYM = today.slice(0, 7);
        if (!dateStateOf(b.partnerId, today).disabled) { b.dateIso = today; b.time = null; }
        refreshCal();
        return;
      }
      const dIso = mcalEl.getAttribute('data-mcal-day');
      if (dIso && !mcalEl.disabled && mcalEl.getAttribute('aria-disabled') !== 'true') {
        b.dateIso = dIso; b.time = null; b.calYM = dIso.slice(0, 7);
        refreshCal();
      }
      return;
    }
    const timeBtn = e.target.closest('#timeGrid .time-pick');
    if (timeBtn && !timeBtn.disabled) {
      b.time = timeBtn.dataset.time;
      const host = el.querySelector('#dateRow');
      if (host) host.innerHTML = bookingCalHTML(b, ctx) + pickedDateHTML(b);
      el.querySelectorAll('#timeGrid .time-pick').forEach((x) => x.setAttribute('aria-pressed', String(x === timeBtn)));
      saveDraft();
      syncCta();
      return;
    }
    const agree = e.target.closest('#agreeBtn');
    if (agree) {
      b.agree = !b.agree;
      agree.setAttribute('aria-pressed', String(b.agree));
      agree.classList.remove('is-need');
      const ab = agree.querySelector('#agreeBadge');
      if (ab) { ab.textContent = b.agree ? '동의 완료 ✓' : '미동의 · 필수'; ab.className = `badge ${b.agree ? 'green' : 'coral'}`; }
      saveDraft();
      syncCta();
    }
  });

  // 2단계 입력값 동기화 — v217 입력할 때마다 초안을 저장해 새로고침·웹뷰 복귀에도 값이 남는다
  el.addEventListener('input', (e) => {
    const t = e.target;
    if (t.id === 'inName') { b.name = t.value; }
    else if (t.id === 'inPhone') { b.phone = fmtPhone(t.value); t.value = b.phone; }
    else if (t.id === 'inAddr') { b.addr = t.value; }
    else if (t.id === 'inMemo') { b.memo = t.value; }
    else return;
    saveDraft();
  });
}
