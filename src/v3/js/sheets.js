// 똑똑쌤 v3 — 바텀 시트 (지역·필터·정렬·알림·첨부·채팅 안내·정책·약관·공지·사업자·자가 측정·예약 내역·이용권·로그인·리포트·지원·자가 측정 퀴즈)
import { icon, bustSVG } from './icons.js';
import {
  BRAND, REGIONS, PARTNERS, PLANS, TIMES, DAY_KO, FILTERS, SORTS, FAQ, FALL_Q, FALL_LEVELS, CHAIR,
  REPORT_ITEMS, NOTICES, TERMS, INQ_TYPES, INQ_TIMES, NOTIF_PREFS, GUIDE_STEPS, GUIDE_PREP, SAFETY_ITEMS, daysLabel, won,
} from './data.js';
import { requestOtp, verifyOtp, otpErrorText, normPhone, fmtPhone, maskPhone, digits, sessionPhone, sessionToken, accountRole } from './core/auth.js';
import { api } from './core/api.js';
import * as store from './core/store.js';

const wrap = document.getElementById('sheetWrap');
const dim = document.getElementById('sheetDim');
const titleEl = document.getElementById('sheetTitle');
const bodyEl = document.getElementById('sheetBody');
const closeBtn = document.getElementById('sheetClose');
closeBtn.innerHTML = icon('x', { size: 22, stroke: 2 });

let timer = null;
let closeTimer = null;

export function isOpen() { return wrap.classList.contains('on'); }

export function openSheet(title, html) {
  if (closeTimer) { clearTimeout(closeTimer); closeTimer = null; }
  if (timer) { clearInterval(timer); timer = null; }
  titleEl.textContent = title;
  bodyEl.innerHTML = html;
  wrap.classList.add('on');
  wrap.setAttribute('aria-hidden', 'false');
  requestAnimationFrame(() => requestAnimationFrame(() => wrap.classList.add('show')));
  bodyEl.scrollTop = 0;
}

export function closeSheet(instant = false) {
  if (timer) { clearInterval(timer); timer = null; }
  wrap.classList.remove('show');
  wrap.setAttribute('aria-hidden', 'true');
  if (instant) { wrap.classList.remove('on'); return; }
  closeTimer = setTimeout(() => { wrap.classList.remove('on'); closeTimer = null; }, 380);
}

dim.addEventListener('click', () => closeSheet());
closeBtn.addEventListener('click', () => closeSheet());

/* ---------- 지역 선택 (홈) ---------- */
export function openRegion(ctx) {
  openSheet('방문 지역을 골라 주세요',
    '<p class="sheet-lead">일산동구·파주는 바로 예약할 수 있어요. 덕양구·일산서구는 오픈 알림을 신청해 주세요.</p>'
    + '<div class="fgroup"><div class="opts" id="locOpts">'
    + REGIONS.filter((r) => r.id !== 'all').map((r) => `<button class="chip" type="button" data-loc="${r.id}" aria-pressed="${ctx.state.homeRegion === r.id}">${r.label}${r.sub ? `<small>${r.sub}</small>` : ''}</button>`).join('')
    + '</div></div>');
  bodyEl.querySelectorAll('[data-loc]').forEach((c) => c.addEventListener('click', () => {
    const r = ctx.region(c.dataset.loc);
    if (r.status !== 'open') { closeSheet(); openNotify(ctx, r.label); return; }
    ctx.state.homeRegion = c.dataset.loc;
    ctx.save();
    closeSheet();
    ctx.rerender();
  }));
}

/* ---------- 오픈 알림 신청 ---------- */
export function openNotify(ctx, regionName) {
  openSheet(`${regionName} 오픈 알림 신청`,
    `<p class="sheet-lead">${regionName}는 아직 예약 오픈 전이에요. 휴대폰 번호를 남겨 주시면 예약이 열리는 즉시 가장 먼저 알려드릴게요. 남긴 번호는 이 기기에만 저장돼요.</p>`
    + '<div class="field" id="fNotify"><label for="inNotify">휴대폰 번호</label>'
    + '<input id="inNotify" type="tel" inputmode="numeric" placeholder="010-0000-0000" autocomplete="tel"><p class="err">휴대폰 번호를 정확히 입력해 주세요</p></div>'
    + '<button class="btn" type="button" id="notifySubmit">오픈 알림 신청하기</button>');
  bodyEl.querySelector('#notifySubmit').addEventListener('click', () => {
    const wrapEl = bodyEl.querySelector('#fNotify');
    const v = bodyEl.querySelector('#inNotify').value.trim();
    const ok = /^01[0-9]-?\d{3,4}-?\d{4}$/.test(v.replace(/\s/g, ''));
    wrapEl.classList.toggle('invalid', !ok);
    if (!ok) return;
    const list = ctx.state.regionNotice || (ctx.state.regionNotice = []);
    list.unshift({ region: regionName, phone: normPhone(v), at: new Date().toISOString() });
    ctx.state.regionNotice = list.slice(0, 20);
    ctx.save();
    closeSheet();
    ctx.toast(`${regionName} 오픈 알림을 신청했어요. 열리는 즉시 알려드릴게요`);
  });
}

/* ---------- 찾기 필터 ---------- */
export function openFilter(ctx) {
  const f = ctx.state.find;
  const groups = Object.entries(FILTERS).map(([key, g]) => `<div class="fgroup"><p class="flabel">${g.label}</p><div class="opts">`
    + g.options.map((o) => `<button class="chip" type="button" data-fkey="${key}" data-fval="${o}" aria-pressed="${f[key] === o}">${o}</button>`).join('')
    + '</div></div>').join('');
  openSheet('필터', groups + '<button class="btn" type="button" id="filterApply">선생님 보기</button>'
    + '<button class="btn line" type="button" id="filterReset" style="margin-top:9px">필터 초기화</button>');
  bodyEl.querySelectorAll('[data-fkey]').forEach((c) => c.addEventListener('click', () => {
    ctx.state.find[c.dataset.fkey] = c.dataset.fval;
    bodyEl.querySelectorAll(`[data-fkey="${c.dataset.fkey}"]`).forEach((x) => x.setAttribute('aria-pressed', String(x === c)));
  }));
  bodyEl.querySelector('#filterApply').addEventListener('click', () => { ctx.save(); closeSheet(); ctx.rerender(); });
  bodyEl.querySelector('#filterReset').addEventListener('click', () => {
    Object.keys(FILTERS).forEach((k) => { ctx.state.find[k] = '전체'; });
    ctx.save();
    closeSheet(); ctx.rerender();
  });
}

/* ---------- 찾기 정렬 ---------- */
export function openSort(ctx) {
  openSheet('정렬 기준', '<div class="fgroup"><div class="opts" id="sortOpts">'
    + SORTS.map((s) => `<button class="chip" type="button" data-sort="${s.id}" aria-pressed="${ctx.state.find.sort === s.id}">${s.label}</button>`).join('')
    + '</div></div>');
  bodyEl.querySelectorAll('[data-sort]').forEach((c) => c.addEventListener('click', () => {
    ctx.state.find.sort = c.dataset.sort; ctx.save(); closeSheet(); ctx.rerender();
  }));
}

/* ---------- 담당 선생님 변경 (예약) ---------- */
export function openPartnerPick(ctx, onPick) {
  openSheet('담당 선생님 변경', '<div class="card rows">'
    + PARTNERS.map((p) => `<button class="row" type="button" data-bk-partner="${p.id}" style="width:100%;background:none;text-align:left;min-height:56px">`
      + `<span class="k" style="flex:1">${p.name}<br><small style="color:var(--sub);font-weight:500">${p.fieldLabel} · ${p.areas.join(' · ')}</small></span>`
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
    '<p class="sheet-lead">운동 자세 영상이나 집 안 동선 사진을 선생님께 보내는 기능은 준비 중이에요. 급한 사진이 있으면 카카오톡 채널로 보내 주세요.</p>'
    + '<button class="btn soft" type="button" id="attachClose">확인했어요</button>');
  bodyEl.querySelector('#attachClose').addEventListener('click', () => closeSheet());
}

/* ---------- 채팅 안내 ---------- */
export function openChatInfo(ctx) {
  const rows = [
    ['chat', '선생님과 직접 이야기해요', '예약이 확정된 뒤 방문 전후 궁금한 점, 운동 방법, 상태 변화를 담당 선생님과 나눠요.'],
    ['timer', '답변 시간', '방문 중에는 답변이 늦을 수 있어요. 보통 당일 안에 답해 드립니다.'],
    ['shield', '안전 기준', '통증이 심하거나 응급 상황이면 채팅보다 의료기관·119가 먼저예요. 채팅은 진단·치료를 대신하지 않습니다.'],
    ['users', '고객센터와 나눠요', '가격·결제·환불·일정 확정은 상담 탭의 카카오 문의나 전화 문의 남기기로 처리해요. 개인 전화번호는 주고받지 않습니다.'],
  ].map(([ic, b, s]) => `<div class="cred"><span class="ic">${icon(ic, { size: 20 })}</span><div><b>${b}</b><span>${s}</span></div></div>`).join('');
  openSheet('채팅 안내', `<div class="card">${rows}</div>`
    + '<button class="btn soft" type="button" id="chatToConsult" style="margin-top:16px">고객센터에 문의하기</button>');
  bodyEl.querySelector('#chatToConsult').addEventListener('click', () => { closeSheet(); ctx.go('consult'); });
}

/* ---------- 취소·환불 정책 ---------- */
export function openPolicy(ctx) {
  const rows = [
    ['방문 24시간 전까지', '100% 환불'],
    ['방문 24시간 이내 취소', '이용권 1회 차감'],
    ['노쇼 (연락 없는 부재)', '이용권 1회 차감'],
    ['이용권 유효기간', '결제일로부터 90일'],
    ['첫 방문 무료 평가', '휴대폰 번호 기준 1회'],
  ].map(([k, v]) => `<div class="row"><span class="k">${k}</span><span class="v">${v}</span></div>`).join('');
  openSheet('취소·환불 정책', `<div class="card rows">${rows}</div>`
    + '<p class="sheet-lead" style="margin-top:16px">선생님 사정으로 취소되는 경우 전액 환불 또는 일정 변경 중 선택하실 수 있어요. 결제는 1회 90,000원, 10회 이용권 900,000원(완주 시 45,000P 적립)이며 모든 상품의 유효기간은 결제일로부터 90일이에요. 카드 결제 취소·환불은 카드사 영업일 기준 3~5일이 걸릴 수 있어요.</p>'
    + '<button class="btn soft" type="button" id="policyRefundAsk" style="margin-top:12px">환불·취소 문의 남기기</button>');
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
    + `<b style="display:block;font-size:.95rem;color:var(--ink-title)">${n.pin ? '<span class="status-pill" style="margin-right:6px"><i></i>안내</span>' : ''}${n.title}</b>`
    + `<p style="margin-top:6px;font-size:.86rem;color:var(--sub);line-height:1.65">${n.body}</p></div>`).join('');
  openSheet('공지사항', html);
}

/* ---------- 약관 · 정책 요약 ---------- */
export function openTerms(ctx) {
  const rows = TERMS.map((t) => `<div class="row"><span class="k" style="flex:0 0 84px">${t.k}</span><span class="v" style="text-align:left">${t.v}</span></div>`).join('');
  openSheet('이용약관 · 정책', `<div class="card rows">${rows}</div>`
    + `<p class="sheet-lead" style="margin-top:14px">${BRAND.disclaimer}</p>`);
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
    + `<div class="row"><span class="k">문의 방식</span><span class="v">카카오 채널 · 문의 남기기</span></div>`
    + `<div class="row"><span class="k">전화 안내</span><span class="v">문의 확인 후 대표님이 전화</span></div>`
    + '</div>'
    + `<p class="sheet-lead" style="margin-top:16px">${BRAND.name}은 의료기관이 아니며, 진단·치료를 대신하지 않습니다. ${BRAND.disclaimer}</p>`);
}

/* ---------- 자가 측정 기록 ---------- */
export function openTools(ctx) {
  const t = ctx.state.tools;
  const recent = [t.fall ? `낙상 위험 ${t.fall}` : '', t.chair ? `의자 일어나기 ${t.chair}` : ''].filter(Boolean).join(' · ');
  const hist = (t.history || []).slice(0, 8).map((h) => `<div class="row"><span class="k">${h.label}</span><span class="v">${h.value}</span></div>`).join('');
  openSheet('자가 측정 기록',
    (recent ? `<div class="card rows"><div class="row"><span class="k">최근 측정</span><span class="v">${recent}</span></div></div>`
      : '<p class="sheet-lead">아직 측정 기록이 없어요. 홈에서 1분 자가 측정을 해보세요.</p>')
    + (hist ? `<p class="menu-head" style="margin:18px 4px 10px">측정 기록</p><div class="card rows">${hist}</div>` : '')
    + '<button class="btn soft" type="button" id="goTools">홈에서 측정하기</button>');
  bodyEl.querySelector('#goTools').addEventListener('click', () => { closeSheet(); ctx.go('home'); });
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
  return `<div class="card bk-card" style="margin-bottom:10px;padding:16px 16px 14px" data-booking-id="${b.id}">`
    + `<div style="display:flex;justify-content:space-between;gap:8px;align-items:center"><b style="font-size:.95rem;color:var(--ink-title)">${plan.name}</b>`
    + `<span class="status-pill status-pill--${STATUS_CLS[b.status] || 'requested'}" data-status-pill><i></i>${st}</span></div>`
    + `<p style="margin-top:6px;font-size:.85rem;color:var(--sub);line-height:1.6">${p.name} · ${when}<br>${b.addr || ''}</p>`
    + `<p style="margin-top:6px;font-size:.78rem;color:var(--faint)">${b.id ? `예약번호 ${b.id}` : ''}${b.refundId ? ` · 환불 확인 중 (${b.refundId})` : ''} · ${payLine}</p>`
    + (actions.length ? `<div class="bk-acts" style="display:grid;grid-template-columns:repeat(${Math.min(actions.length, 3)},1fr);gap:6px;margin-top:11px">${actions.join('')}</div>` : '')
    + '</div>';
}

export function openBookings(ctx) {
  const list = (ctx.state.bookings || []);
  if (!list.length) { ctx.toast('아직 예약 내역이 없어요'); return; }
  const rows = list.map((b) => bookingCard(ctx, b, b.id === ctx.state.reservation.id)).join('');
  openSheet('예약 내역', rows
    + '<p class="sheet-lead" style="margin-top:6px">예약 상태는 선생님 확인 후 확정으로 바뀌어요. 로그인 상태면 <b>예약 상태 새로고침</b>으로 최신 상태를 확인할 수 있어요.</p>'
    + '<button class="btn soft" type="button" id="bookingsSync" style="margin-top:12px">예약 상태 새로고침</button>');
  const findBk = (id) => (ctx.state.bookings || []).find((x) => x && x.id === id);
  bodyEl.querySelectorAll('[data-bk-receipt]').forEach((el) => el.addEventListener('click', () => {
    const b = findBk(el.dataset.bkReceipt); if (b) openReceipt(ctx, b);
  }));
  bodyEl.querySelectorAll('[data-bk-refund]').forEach((el) => el.addEventListener('click', () => {
    const b = findBk(el.dataset.bkRefund); if (b) openRefund(ctx, b);
  }));
  bodyEl.querySelectorAll('[data-bk-manage]').forEach((el) => el.addEventListener('click', () => openManage(ctx)));
  bodyEl.querySelectorAll('[data-bk-again]').forEach((el) => el.addEventListener('click', () => {
    const b = findBk(el.dataset.bkAgain); if (!b) return;
    const prod = b.planId === 'pack' || b.planId === 'once' ? b.planId : 'eval';
    ctx.state.booking = { ...ctx.state.booking, partnerId: b.partnerId || 'A', product: ctx.state.evalUsed ? 'once' : prod, step: 1, dateIso: '', time: null, name: b.name || '', phone: b.phone || '', addr: b.addr || '', memo: b.memo || '', agree: false };
    closeSheet();
    ctx.go('booking');
  }));
  const sb = bodyEl.querySelector('#bookingsSync');
  if (sb) sb.addEventListener('click', () => { ctx.syncMine(true).then(() => { closeSheet(); }); });
}

/* ---------- 이용권 · 포인트 ---------- */
export function openPasses(ctx) {
  const list = ctx.state.passes || [];
  const html = list.length ? list.map((p) => {
    const st = p.status === 'active' ? '사용 가능' : '모두 사용';
    const used = Number(p.used) || 0;
    const usedIn = (ctx.state.bookings || []).filter((b) => b && b.passUseId === p.id).map((b) => `${ctx.dateLabelIso(b.dateIso)} ${b.time || ''}`.trim());
    return `<div class="card" style="margin-bottom:10px;padding:16px" data-pass-id="${p.id}">`
      + `<div style="display:flex;justify-content:space-between;gap:8px"><b style="font-size:.95rem;color:var(--ink-title)">${p.name}</b><b style="color:var(--blue-d)">${p.remaining}/${p.total}회</b></div>`
      + `<p style="margin-top:6px;font-size:.84rem;color:var(--sub)">결제일 ${p.purchased} · 유효기간 ${p.expire}까지 · ${won(Number(p.amount) || 0)}원 · ${st}</p>`
      + `<p style="margin-top:4px;font-size:.79rem;color:var(--faint)">사용 ${used}회${usedIn.length ? ` · ${usedIn.slice(0, 2).join(', ')}${usedIn.length > 2 ? ' 외' : ''}` : ''}${p.passId === 'p10' ? ' · 10회 완주 시 45,000P 적립' : ''}</p>`
      + '</div>';
  }).join('')
    : '<p class="sheet-lead">아직 보유한 이용권이 없어요. 첫 방문 평가는 무료이고, 방문 재활은 1회 90,000원부터 시작해요.</p>';
  const active = store.activePass(ctx.state);
  openSheet('내 이용권', html
    + (active ? `<button class="btn" type="button" id="passesUse">${won(0)}원 추가 결제 없이 이용권으로 예약하기</button>` : '')
    + '<button class="btn soft" type="button" id="passesPay" style="margin-top:9px">결제 내역 · 영수증</button>'
    + '<button class="btn line" type="button" id="passesGoFind" style="margin-top:9px">선생님 찾아보기</button>');
  const ub = bodyEl.querySelector('#passesUse');
  if (ub) ub.addEventListener('click', () => { closeSheet(); ctx.state.booking = { ...ctx.state.booking, partnerId: ctx.state.booking.partnerId || 'A', product: 'pass', step: 1, dateIso: '', time: null, agree: false }; ctx.go('booking'); });
  const pb = bodyEl.querySelector('#passesPay');
  if (pb) pb.addEventListener('click', () => openPayments(ctx));
  const b = bodyEl.querySelector('#passesGoFind');
  if (b) b.addEventListener('click', () => { closeSheet(); ctx.go('find'); });
}

export function openPoints(ctx) {
  const pts = Number(ctx.state.points) || 0;
  openSheet('포인트',
    `<div class="card rows"><div class="row"><span class="k">보유 포인트</span><span class="v">${won(pts)}P</span></div>`
    + '<div class="row"><span class="k">적립 안내</span><span class="v">10회 이용권 완주 시 45,000P</span></div></div>'
    + '<p class="sheet-lead" style="margin-top:14px">10회 이용권(900,000원)으로 10회 방문을 모두 마치면 45,000P가 적립돼요. 포인트는 다음 방문 예약 결제에 사용할 수 있어요.</p>');
}

/* ---------- 로그인 (휴대폰 문자 인증 — relay /api/otp/*) ---------- */
export function openLogin(ctx, opts = {}) {
  const L = { step: 1, phone: '', code: '', name: ctx.state.profileName || '', busy: false, err: '', sentAt: 0 };

  function draw() {
    let body = '';
    if (L.step === 1) {
      body = '<p class="sheet-lead">휴대폰 번호로 인증번호를 보내 드려요. 가입과 로그인이 한 번에 돼요.</p>'
        + '<div class="field" id="fLgPhone"><label for="lgPhone">휴대폰 번호</label>'
        + `<input id="lgPhone" type="tel" inputmode="numeric" autocomplete="tel" placeholder="010-0000-0000" value="${L.phone ? fmtPhone(L.phone) : ''}">`
        + '<p class="err">휴대폰 번호를 정확히 입력해 주세요</p></div>'
        + `<p class="err" id="lgErr" role="alert" style="min-height:18px;font-size:.82rem;color:var(--red);margin:2px 0 8px">${L.err || ''}</p>`
        + `<button class="btn" type="button" id="lgSend" ${L.busy ? 'disabled' : ''}>${L.busy ? '인증번호 보내는 중…' : '인증번호 받기'}</button>`;
    } else if (L.step === 2) {
      body = `<p class="sheet-lead"><b>${maskPhone(L.phone)}</b>로 6자리 인증번호를 보냈어요. 문자를 확인해 주세요.</p>`
        + '<div class="field" id="fLgCode"><label for="lgCode">인증번호 6자리</label>'
        + '<input id="lgCode" type="tel" inputmode="numeric" maxlength="6" autocomplete="one-time-code" placeholder="000000">'
        + '<p class="err">6자리 인증번호를 입력해 주세요</p></div>'
        + `<p class="err" id="lgErr" role="alert" style="min-height:18px;font-size:.82rem;color:var(--red);margin:2px 0 8px">${L.err || ''}</p>`
        + `<button class="btn" type="button" id="lgVerify" ${L.busy ? 'disabled' : ''}>${L.busy ? '확인 중…' : '인증하고 계속하기'}</button>`
        + '<button class="btn line" type="button" id="lgBack" style="margin-top:9px">번호 다시 입력</button>'
        + '<button class="btn line" type="button" id="lgResend" style="margin-top:9px">인증번호 다시 받기</button>';
    } else {
      body = '<p class="sheet-lead">인증이 끝났어요. 예약 안내에 쓸 이름을 알려 주세요.</p>'
        + '<div class="field" id="fLgName"><label for="lgName">이름</label>'
        + `<input id="lgName" type="text" autocomplete="name" placeholder="예) 홍보호" value="${L.name}">`
        + '<p class="err">이름을 2자 이상 입력해 주세요</p></div>'
        + '<button class="btn" type="button" id="lgNameDone">로그인 마치기</button>';
    }
    titleEl.textContent = opts.title || '로그인 · 회원가입';
    bodyEl.innerHTML = body;
    bodyEl.scrollTop = 0;

    if (L.step === 1) {
      const btn = bodyEl.querySelector('#lgSend');
      btn.addEventListener('click', () => {
        const inp = bodyEl.querySelector('#lgPhone');
        const v = (inp.value || '').trim();
        const d = normPhone(v);
        const ok = /^01[0-9]\d{8,9}$/.test(d);
        bodyEl.querySelector('#fLgPhone').classList.toggle('invalid', !ok);
        if (!ok) return;
        L.phone = d; L.busy = true; L.err = ''; draw();
        requestOtp(d).then(() => {
          L.busy = false; L.step = 2; L.sentAt = Date.now(); L.err = ''; draw();
          const c = bodyEl.querySelector('#lgCode'); if (c) c.focus();
          ctx.toast('인증번호를 보냈어요. 문자를 확인해 주세요');
        }).catch((err) => {
          L.busy = false; L.err = otpErrorText(err, 'send'); draw();
        });
      });
    } else if (L.step === 2) {
      const btn = bodyEl.querySelector('#lgVerify');
      btn.addEventListener('click', () => {
        const inp = bodyEl.querySelector('#lgCode');
        const code = String((inp && inp.value) || '').replace(/\D/g, '');
        const ok = code.length === 6;
        bodyEl.querySelector('#fLgCode').classList.toggle('invalid', !ok);
        if (!ok) return;
        L.busy = true; L.err = ''; draw();
        verifyOtp(L.phone, code).then((sess) => {
          L.busy = false;
          L.session = sess || null;
          if (L.name && L.name.trim().length >= 2) finish();
          else { L.step = 3; draw(); const n = bodyEl.querySelector('#lgName'); if (n) n.focus(); }
        }).catch((err) => {
          L.busy = false; L.err = otpErrorText(err, 'verify'); draw();
        });
      });
      bodyEl.querySelector('#lgBack').addEventListener('click', () => { L.step = 1; L.err = ''; draw(); });
      bodyEl.querySelector('#lgResend').addEventListener('click', () => {
        L.busy = true; L.err = ''; draw();
        requestOtp(L.phone).then(() => { L.busy = false; L.err = ''; draw(); ctx.toast('인증번호를 다시 보냈어요'); })
          .catch((err) => { L.busy = false; L.err = otpErrorText(err, 'send'); draw(); });
      });
    } else {
      bodyEl.querySelector('#lgNameDone').addEventListener('click', () => {
        const inp = bodyEl.querySelector('#lgName');
        const v = String((inp && inp.value) || '').trim();
        bodyEl.querySelector('#fLgName').classList.toggle('invalid', v.length < 2);
        if (v.length < 2) return;
        L.name = v;
        finish();
      });
    }
  }

  function finish() {
    ctx.state.profileName = (L.name || '').trim() || ctx.state.profileName || '회원';
    const role = accountRole(L.phone, L.session);
    const signupRole = role === 'teacher' ? 'therapist' : role;
    try { localStorage.setItem('ttokttok_signup_v1', JSON.stringify({ phone: L.phone, role: signupRole, name: ctx.state.profileName, at: new Date().toISOString() })); } catch (_) {}
    ctx.save();
    closeSheet();
    /* v160 · 계정 역할 분기 — 선생님이면 ops.html 선생님 홈, 관리자면 ops.html 운영 콘솔로 바로 이동 */
    if (role === 'admin') {
      ctx.syncMine(false);
      ctx.toast('관리자 계정으로 로그인했어요. 운영 콘솔로 이동합니다');
      setTimeout(() => { try { location.href = 'ops.html#screen=admin'; } catch (_) {} }, 500);
      return;
    }
    if (role === 'teacher') {
      ctx.syncMine(false);
      ctx.toast('선생님 계정으로 로그인했어요. 선생님 화면으로 이동합니다');
      setTimeout(() => { try { location.href = 'ops.html#screen=tp-home'; } catch (_) {} }, 500);
      return;
    }
    ctx.toast('로그인됐어요');
    ctx.syncMine(false);
    ctx.rerender();
  }

  openSheet(opts.title || '로그인 · 회원가입', '');
  draw();
}

/* ---------- 내 정보(수정·주소·결제·로그아웃·회원 탈퇴) ---------- */
export function openAccount(ctx) {
  const u = ctx.user();
  if (!u.loggedIn) { openLogin(ctx); return; }
  const pf = ctx.state.profile || {};
  const rows = [
    ['이름', u.name],
    ['휴대폰', `${u.masked}${u.admin ? ' · 관리자' : ''}`],
    pf.guardianName || pf.guardianPhone ? ['보호자 연락처', `${pf.guardianName || ''} ${pf.guardianPhone ? fmtPhone(pf.guardianPhone) : ''}`.trim()] : null,
    pf.email ? ['이메일', pf.email] : null,
    ['기본 방문 주소', pf.addr || '등록 안 함'],
  ].filter(Boolean).map(([k, v]) => `<div class="row"><span class="k">${k}</span><span class="v">${v}</span></div>`).join('');
  openSheet('내 정보',
    `<div class="card rows">${rows}</div>`
    + '<button class="btn" type="button" id="accEdit" style="margin-top:14px">내 정보 수정</button>'
    + '<button class="btn soft" type="button" id="accAddr" style="margin-top:9px">내 주소 관리</button>'
    + '<button class="btn soft" type="button" id="accPay" style="margin-top:9px">결제 내역 · 영수증</button>'
    + '<button class="btn line" type="button" id="accSync" style="margin-top:9px">예약 상태 새로고침</button>'
    + '<button class="btn line" type="button" id="accLogout" style="margin-top:9px;color:var(--red)">로그아웃</button>'
    + '<button class="link-danger" type="button" id="accLeave" style="margin-top:16px">회원 탈퇴</button>');
  bodyEl.querySelector('#accEdit').addEventListener('click', () => openProfileEdit(ctx));
  bodyEl.querySelector('#accAddr').addEventListener('click', () => openAddresses(ctx));
  bodyEl.querySelector('#accPay').addEventListener('click', () => openPayments(ctx));
  bodyEl.querySelector('#accSync').addEventListener('click', () => ctx.syncMine(true));
  bodyEl.querySelector('#accLogout').addEventListener('click', () => { ctx.logout(); closeSheet(); ctx.toast('로그아웃했어요'); ctx.rerender(); });
  bodyEl.querySelector('#accLeave').addEventListener('click', () => openLeave(ctx));
}

/* ---------- 내 정보 수정 (v158 settingsSheet 계승) ---------- */
export function openProfileEdit(ctx) {
  const u = ctx.user();
  if (!u.loggedIn) { openLogin(ctx); return; }
  const pf = ctx.state.profile || {};
  openSheet('내 정보 수정',
    '<p class="sheet-lead">예약할 때 이 이름·연락처·기본 방문 주소를 불러와요.</p>'
    + `<div class="field" id="fPfName"><label for="epName">이름</label><input id="epName" type="text" autocomplete="name" value="${(pf.name || u.name || '').replace(/"/g, '&quot;')}"><p class="err">이름을 2자 이상 입력해 주세요</p></div>`
    + `<div class="field" id="fPfGuardian"><label for="epGuardianName">보호자 이름 (선택)</label><input id="epGuardianName" type="text" placeholder="예) 홍보호" value="${(pf.guardianName || '').replace(/"/g, '&quot;')}"></div>`
    + `<div class="field" id="fPfGPhone"><label for="epGPhone">보호자 연락처 (선택)</label><input id="epGPhone" type="tel" inputmode="numeric" placeholder="010-0000-0000" value="${pf.guardianPhone ? fmtPhone(pf.guardianPhone) : ''}"><p class="err">휴대폰 번호를 정확히 입력해 주세요</p></div>`
    + `<div class="field" id="fPfEmail"><label for="epEmail">이메일 (선택)</label><input id="epEmail" type="email" autocomplete="email" placeholder="name@example.com" value="${(pf.email || '').replace(/"/g, '&quot;')}"><p class="err">이메일 형식을 확인해 주세요</p></div>`
    + `<div class="field" id="fPfAddr"><label for="epAddr">기본 방문 주소 (선택)</label><input id="epAddr" type="text" placeholder="예) 고양시 일산동구 중앙로 1080" value="${(pf.addr || '').replace(/"/g, '&quot;')}"><p class="err">주소를 6자 이상 입력해 주세요</p></div>`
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
    const okAddr = !addr || addr.length >= 6;
    bad('fPfName', !okName); bad('fPfGPhone', !okG); bad('fPfEmail', !okEmail); bad('fPfAddr', !okAddr);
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

/* ---------- 내 주소 관리 ---------- */
export function openAddresses(ctx) {
  const pf = ctx.state.profile || {};
  const list = ctx.state.addresses || (ctx.state.addresses = []);
  const cards = (pf.addr ? `<div class="card addr-card" style="padding:15px 16px;margin-bottom:10px"><div style="display:flex;align-items:center;gap:8px"><b style="font-size:.93rem;color:var(--ink-title)">기본 방문 주소</b><span class="badge">기본</span></div><p style="margin-top:5px;font-size:.86rem;color:var(--sub);line-height:1.55">${pf.addr}</p></div>` : '')
    + list.map((a) => `<div class="card addr-card" style="padding:15px 16px;margin-bottom:10px" data-addr-id="${a.id}">`
      + `<div style="display:flex;align-items:center;gap:8px"><b style="font-size:.93rem;color:var(--ink-title)">${a.label || '주소'}</b>${pf.addr === a.addr ? '<span class="badge">기본</span>' : ''}</div>`
      + `<p style="margin-top:5px;font-size:.86rem;color:var(--sub);line-height:1.55">${a.addr}</p>`
      + `<div style="display:flex;gap:6px;margin-top:10px">${pf.addr === a.addr ? '' : `<button class="btn soft sm" type="button" data-addr-default="${a.id}">기본으로</button>`}<button class="btn line sm" type="button" data-addr-del="${a.id}">삭제</button></div></div>`).join('');
  openSheet('내 주소 관리',
    (cards || '<p class="sheet-lead">저장한 주소가 없어요. 자주 가는 방문 주소를 저장해 두면 예약할 때 바로 불러와요.</p>')
    + '<div class="card" style="padding:16px;margin-top:12px"><p class="flabel" style="margin-bottom:8px">주소 추가</p>'
    + '<div class="field" style="margin-bottom:10px"><label for="adLabel">이름</label><input id="adLabel" type="text" placeholder="예) 집, 부모님 댁" value=""></div>'
    + '<div class="field" id="fAdAddr" style="margin-bottom:10px"><label for="adAddr">주소</label><input id="adAddr" type="text" placeholder="예) 고양시 일산동구 중앙로 1080 101동 202호"><p class="err">주소를 6자 이상 입력해 주세요</p></div>'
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
    const ok = addr.length >= 6;
    bodyEl.querySelector('#fAdAddr').classList.toggle('invalid', !ok);
    if (!ok) return;
    list.unshift({ id: 'addr-' + Date.now(), label: label.slice(0, 20), addr: addr.slice(0, 120) });
    if (!ctx.state.profile.addr) ctx.state.profile = Object.assign({}, ctx.state.profile, { addr });
    ctx.toast('주소를 저장했어요'); refresh();
  });
}

/* ---------- 알림 설정 (실제 저장 · 알림함과 연동) ---------- */
export function openNotiSet(ctx) {
  const prefs = ctx.state.notifPrefs || (ctx.state.notifPrefs = { booking: true, chat: true, promo: false });
  const rows = NOTIF_PREFS.map((p) => `<div class="set-row"><div><b>${p.label}</b><span>${p.desc}</span></div>`
    + `<button class="switch" type="button" role="switch" data-npref="${p.id}" aria-checked="${!!prefs[p.id]}" aria-label="${p.label}"><i></i></button></div>`).join('');
  openSheet('알림 설정',
    '<p class="sheet-lead">앱 안 알림함에 쌓이는 안내를 골라요. 운영 공지와 예약·안전 안내는 꺼도 남아요.</p>'
    + `<div class="card set-list">${rows}</div>`
    + '<p class="notice" style="margin-top:12px">문자·알림톡 발송은 예약·문의 화면에서 동의하신 경우에만 이뤄져요.</p>'
    + '<button class="btn soft" type="button" id="notisetOpen" style="margin-top:12px">알림함 보기</button>');
  bodyEl.querySelectorAll('[data-npref]').forEach((sw) => sw.addEventListener('click', () => {
    const id = sw.dataset.npref;
    prefs[id] = !prefs[id];
    sw.setAttribute('aria-checked', String(!!prefs[id]));
    ctx.save();
    ctx.toast(`${NOTIF_PREFS.find((p) => p.id === id).label}을 ${prefs[id] ? '켰어요' : '껐어요'}`);
  }));
  bodyEl.querySelector('#notisetOpen').addEventListener('click', () => openNotifs(ctx));
}

/* ---------- 알림함 (실제 상태 + 상시 안내) ---------- */
export function openNotifs(ctx) {
  const prefs = ctx.state.notifPrefs || {};
  const r = ctx.state.reservation;
  const items = [];
  if (r.id && (r.status === 'requested' || r.status === 'confirmed') && prefs.booking !== false) {
    items.push(r.status === 'confirmed'
      ? { ic: 'badge-check', b: '예약이 확정됐어요', s: `${ctx.dateLabelIso(r.dateIso)} ${r.time} · ${ctx.partner(r.partnerId).name}`, act: 'my' }
      : { ic: 'calendar', b: '예약 요청을 보냈어요', s: `${ctx.dateLabelIso(r.dateIso)} ${r.time} · 선생님 확인 대기`, act: 'my' });
  }
  const pass = store.activePass(ctx.state);
  if (pass && prefs.promo !== false) items.push({ ic: 'card', b: `${pass.name} ${pass.remaining}/${pass.total}회 남음`, s: `유효기간 ${pass.expire}까지`, act: 'passes' });
  if (ctx.state.tools && (ctx.state.tools.fall || ctx.state.tools.chair) && prefs.booking !== false) {
    items.push({ ic: 'activity', b: '자가 측정 기록이 있어요', s: [ctx.state.tools.fall, ctx.state.tools.chair].filter(Boolean).join(' · '), act: 'records' });
  }
  const always = [
    ['refund', '취소·환불 규정', '방문 24시간 전까지 100% 환불 · 24시간 이내 취소·노쇼는 이용권 1회 차감'],
    ['badge-check', '첫 방문 평가 무료', '첫 1:1 방문 평가는 휴대폰 번호당 1회 무료예요.'],
    ['info', '서비스 안내', '똑똑쌤은 진단·처방·치료를 하지 않는 비의료 방문 운동 서비스예요.'],
  ].map(([ic, b, s]) => `<div class="cred"><span class="ic">${icon(ic, { size: 20, stroke: 2 })}</span><div><b>${b}</b><span>${s}</span></div></div>`).join('');
  const live = items.map((it) => `<button class="list-row card" type="button" data-noti-act="${it.act}" style="width:100%;text-align:left;padding:14px 16px;margin-bottom:9px;display:flex;gap:11px;align-items:flex-start"><span class="ic" style="flex:none;width:34px;height:34px;border-radius:11px;background:var(--blue-bg);color:var(--blue-d);display:grid;place-items:center">${icon(it.ic, { size: 18, stroke: 2 })}</span><span><b style="display:block;font-size:.92rem;color:var(--ink-title)">${it.b}</b><span style="display:block;margin-top:3px;font-size:.8rem;color:var(--sub);line-height:1.5">${it.s}</span></span></button>`).join('');
  openSheet('알림함',
    (live ? `<p class="menu-head" style="margin:2px 4px 10px">내 소식</p>${live}` : '<p class="sheet-lead">새 알림이 없어요. 예약 상태가 바뀌면 이곳에 알려드려요.</p>')
    + `<p class="menu-head" style="margin:18px 4px 10px">상시 안내</p><div class="card">${always}</div>`
    + '<button class="btn soft" type="button" id="notiSetBtn" style="margin-top:12px">알림 설정 바꾸기</button>');
  bodyEl.querySelectorAll('[data-noti-act]').forEach((b) => b.addEventListener('click', () => {
    const a = b.dataset.notiAct;
    if (a === 'passes') { openPasses(ctx); return; }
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
  openSheet('긴급 연락 · 안전 안내',
    '<p class="sheet-lead">방문 중 위급하면 먼저 119에 연락해 주세요.</p>'
    + '<div class="card">' + SAFETY_ITEMS.map(([b, s]) => `<div class="cred"><span class="ic">${icon('shield', { size: 20, stroke: 2 })}</span><div><b>${b}</b><span>${s}</span></div></div>`).join('') + '</div>'
    + '<p class="notice" style="margin-top:14px">${BRAND.name}은 의료기관이 아니며, 진단·치료를 대신하지 않습니다.</p>');
}

/* ---------- 보호자 리포트 (실제 기록만) ---------- */
export function openReport(ctx) {
  const t = ctx.state.tools;
  const self = [t.fall ? `낙상 위험 ${t.fall}` : '', t.chair ? `의자 일어나기 ${t.chair}` : ''].filter(Boolean).join(' · ');
  const bookings = ctx.state.bookings || [];
  const done = bookings.filter((b) => b && b.status === 'completed');
  const pass = store.activePass(ctx.state);
  const rows = [
    ['예약', `${bookings.filter((b) => b && b.status !== 'canceled').length}건`],
    ['방문 완료', `${done.length}건`],
    ['남은 이용권', pass ? `${store.remainingSessions(ctx.state)}회` : '없음'],
    ['자가 측정', self || '측정 전'],
  ].map(([k, v]) => `<div class="row"><span class="k">${k}</span><span class="v">${v}</span></div>`).join('');
  const lines = [`[똑똑쌤 ${ctx.user().loggedIn ? ctx.user().name + ' 님' : ''} 재활 기록 요약]`, `· 예약 ${bookings.filter((b) => b && b.status !== 'canceled').length}건 · 방문 완료 ${done.length}건`,
    `· 남은 이용권 ${pass ? store.remainingSessions(ctx.state) + '회' : '없음'}`, `· 자가 측정 ${self || '측정 전'}`];
  if (done.length) lines.push('· 방문 완료: ' + done.slice(0, 5).map((b) => `${ctx.dateLabelIso(b.dateIso)} ${ctx.plan(b.planId).name}`).join(', '));
  openSheet('보호자 리포트',
    '<p class="sheet-lead">이 기기에 저장된 실제 예약·이용권·자가 측정 기록만 정리했어요. 선생님 평가·세션 기록은 방문이 쌓이면 함께 표시돼요.</p>'
    + `<div class="card rows">${rows}</div>`
    + '<button class="btn" type="button" id="recShareBtn" style="margin-top:16px">가족에게 공유하기</button>');
  bodyEl.querySelector('#recShareBtn').addEventListener('click', () => {
    const text = lines.join('\n');
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(() => { ctx.toast('요약을 복사했어요. 가족에게 붙여넣어 보내세요'); closeSheet(); }).catch(() => ctx.toast('복사하지 못했어요'));
    } else ctx.toast('복사하지 못했어요');
  });
}

/* ---------- 똑똑쌤 선생님 지원하기 → v158 선생님 지원(ops.html) ---------- */
export function openApply(ctx) {
  openSheet('똑똑쌤 선생님 지원하기',
    '<p class="sheet-lead">똑똑쌤은 물리치료사·작업치료사 선생님과 함께 방문 재활을 만들어 갑니다. 면허와 경력을 검증한 선생님만 활동해요.</p>'
    + '<div class="card rows">'
    + '<div class="row"><span class="k">모집 지역</span><span class="v">고양 전체(덕양·일산서구 포함) · 파주</span></div>'
    + '<div class="row"><span class="k">자격</span><span class="v">물리치료사·작업치료사 국가면허</span></div>'
    + '<div class="row"><span class="k">보험</span><span class="v">배상책임보험 · 회사(똑똑쌤) 일괄 가입</span></div>'
    + '</div>'
    + `<p class="sheet-lead" style="margin-top:14px">${BRAND.insurance} · 선생님 개인 가입은 필요 없어요.</p>`
    + '<a class="btn" href="ops.html#screen=partner" id="applyGo">선생님 지원서 작성하기</a>');
  const a = bodyEl.querySelector('#applyGo');
  if (a) a.addEventListener('click', () => closeSheet());
}

/* ---------- 잠긴 선생님 채팅 안내 ---------- */
export function openLockedChat(ctx) {
  openSheet('선생님 채팅은 예약 확정 후 열려요',
    '<p class="sheet-lead">무료 평가 신청 전에는 카카오톡 채널 상담이나 전화 문의 남기기로 먼저 물어보세요. 예약이 확정되면 담당 선생님과의 1:1 채팅이 열립니다.</p>'
    + `<a class="btn" href="${BRAND.kakaoUrl}" target="_blank" rel="noopener" style="background:#FEE500;color:#191919">${icon('chat', { size: 19 })}카카오톡 채널 상담</a>`
    + '<button class="btn soft" type="button" id="lkToConsult" style="margin-top:9px">전화 문의 남기기</button>');
  bodyEl.querySelector('#lkToConsult').addEventListener('click', () => {
    closeSheet();
    ctx.go('consult', { anchor: 'inquiry' });
  });
}

/* ---------- 자가 측정 1: 낙상 위험 체크 (5문항 × 3지선다 → /10점) ---------- */
export function openFallCheck(ctx) {
  let step = 0; let score = 0;
  const draw = () => {
    if (step >= FALL_Q.length) {
      const lv = FALL_LEVELS.find((l) => score <= l.max);
      ctx.state.tools.fall = `${lv.name} · ${score}/10점`;
      const hist = ctx.state.tools.history || (ctx.state.tools.history = []);
      hist.unshift({ kind: 'fall', label: '낙상 위험 체크', value: `${lv.name} · ${score}/10점`, at: new Date().toISOString() });
      ctx.state.tools.history = hist.slice(0, 20);
      ctx.save();
      openSheet('낙상 위험 체크 결과',
        `<div class="result-box"><div class="score">${score}<small> / 10점</small></div>`
        + `<h4>낙상 위험도: ${lv.name}</h4><p>${lv.desc}<br><br>이 결과는 자가 체크일 뿐 의료 진단이 아니에요. 정확한 평가는 무료 방문 평가에서 확인하세요.</p>`
        + '<button class="btn" type="button" id="fallBook">무료 평가로 정확히 확인하기</button>'
        + '<button class="btn line" type="button" id="fallAgain" style="margin-top:9px">다시 측정하기</button></div>');
      bodyEl.querySelector('#fallBook').addEventListener('click', () => { closeSheet(); ctx.state.booking = { ...ctx.state.booking, partnerId: ctx.state.booking.partnerId || 'A', product: 'eval', step: 1, dateIso: '', time: null }; ctx.go('booking'); });
      bodyEl.querySelector('#fallAgain').addEventListener('click', () => { step = 0; score = 0; draw(); });
      ctx.rerender();
      return;
    }
    const item = FALL_Q[step];
    openSheet('낙상 위험 체크',
      `<p class="quiz-step">${step + 1} / ${FALL_Q.length} 질문</p>`
      + `<div class="quiz-bar"><i style="width:${(step / FALL_Q.length) * 100}%"></i></div>`
      + `<p class="quiz-q">${item.q}</p>`
      + '<div class="quiz-opts" style="margin-top:20px">'
      + item.opts.map((o, i) => `<button type="button" data-opt="${i}">${o[0]}</button>`).join('') + '</div>');
    bodyEl.querySelectorAll('[data-opt]').forEach((b) => b.addEventListener('click', () => {
      score += item.opts[Number(b.dataset.opt)][1]; step += 1; draw();
    }));
  };
  draw();
}

/* ---------- 자가 측정 2: 30초 의자 일어나기 ---------- */
export function openChairCheck(ctx) {
  openSheet('30초 의자 일어나기',
    `<p class="sheet-lead">${CHAIR.guide}</p>`
    + '<div class="counter-ring"><svg viewBox="0 0 120 120"><circle cx="60" cy="60" r="54" fill="none" stroke="#EEF2F8" stroke-width="9"/>'
    + '<circle id="chairRing" cx="60" cy="60" r="54" fill="none" stroke="#1B64DA" stroke-width="9" stroke-linecap="round" stroke-dasharray="339.3" stroke-dashoffset="0"/></svg>'
    + '<div class="num"><b id="chairCount">0</b><span id="chairTime">준비되면 시작을 누르세요</span></div></div>'
    + '<button class="tap-btn" type="button" id="chairBtn">측정 시작하기</button><div id="chairResult"></div>');
  let count = 0; let left = CHAIR.seconds; let running = false;
  const btn = bodyEl.querySelector('#chairBtn');
  btn.addEventListener('click', () => {
    if (!running && left === CHAIR.seconds) {
      running = true;
      btn.textContent = '일어날 때마다 눌러 주세요';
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
          ctx.state.tools.chair = `${count}회 (30초)`;
          const hist = ctx.state.tools.history || (ctx.state.tools.history = []);
          hist.unshift({ kind: 'chair', label: '30초 의자 일어나기', value: `${count}회 (30초)`, at: new Date().toISOString() });
          ctx.state.tools.history = hist.slice(0, 20);
          ctx.save();
          const res = bodyEl.querySelector('#chairResult');
          if (res) {
            res.innerHTML = `<div class="result-box" style="margin-top:16px"><h4>30초 동안 ${count}회</h4><p>${CHAIR.judge(count)}<br><br>연령대별 기준은 다르니, 정확한 해석은 무료 방문 평가에서 도와드릴게요. 이 결과는 기기에만 저장돼요.</p>`
              + '<button class="btn" type="button" id="chairBook">무료 평가 예약하기</button></div>';
            bodyEl.querySelector('#chairBook').addEventListener('click', () => { closeSheet(); ctx.go('booking'); });
          }
          ctx.rerender();
        }
      }, 1000);
      return;
    }
    if (running) {
      count += 1;
      bodyEl.querySelector('#chairCount').textContent = String(count);
    }
  });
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
export function openManage(ctx) {
  const r = ctx.state.reservation;
  const bk = (ctx.state.bookings || []).find((b) => b && b.id === r.id);
  if (!bk || (bk.status !== 'requested' && bk.status !== 'confirmed')) {
    openSheet('일정 변경·취소', '<p class="sheet-lead">변경하거나 취소할 예약이 없어요.</p><button class="btn soft" type="button" id="mgClose">확인</button>');
    bodyEl.querySelector('#mgClose').addEventListener('click', () => closeSheet());
    return;
  }
  const p = ctx.partner(bk.partnerId);
  const plan = ctx.plan(bk.planId);
  openSheet('일정 변경·취소',
    '<div class="card rows" style="margin-bottom:14px">'
    + `<div class="row"><span class="k">선생님</span><span class="v">${p.name}</span></div>`
    + `<div class="row"><span class="k">상품</span><span class="v">${plan.name}</span></div>`
    + `<div class="row"><span class="k">일정</span><span class="v">${ctx.dateLabelIso(bk.dateIso)} ${bk.time || ''}</span></div>`
    + `<div class="row"><span class="k">상태</span><span class="v">${STATUS_KO[bk.status] || ''}</span></div>`
    + '</div>'
    + '<p class="sheet-lead">방문 24시간 전까지는 수수료 없이 일정을 바꾸거나 취소할 수 있어요. 방문 24시간 이내 취소·노쇼는 이용권 1회가 차감되고, 선생님 사정으로 취소되면 전액 환불 또는 일정 변경을 고를 수 있어요.</p>'
    + '<button class="btn" type="button" id="mgChange">일정 변경하기</button>'
    + '<button class="btn line" type="button" id="mgCancel" style="margin-top:9px;color:var(--red)">예약 취소하기</button>');
  bodyEl.querySelector('#mgChange').addEventListener('click', () => openReschedule(ctx, bk));
  bodyEl.querySelector('#mgCancel').addEventListener('click', () => {
    openSheet('예약 취소',
      '<p class="sheet-lead">정말 이 예약을 취소할까요?</p>'
      + `<div class="card rows" style="margin-bottom:14px"><div class="row"><span class="k">일정</span><span class="v">${ctx.dateLabelIso(bk.dateIso)} ${bk.time || ''}</span></div>`
      + `<div class="row"><span class="k">상품</span><span class="v">${plan.name}</span></div></div>`
      + '<p class="notice" style="margin-bottom:14px">방문 24시간 전까지는 100% 환불되고, 24시간 이내 취소·노쇼는 이용권 1회가 차감돼요. 첫 방문 평가를 취소하면 무료 평가를 다시 신청할 수 있어요.</p>'
      + '<button class="btn line" type="button" id="mgCancelNo">예약 유지</button>'
      + '<button class="btn" type="button" id="mgCancelYes" style="margin-top:9px;background:var(--red)">예약 취소하기</button>');
    bodyEl.querySelector('#mgCancelNo').addEventListener('click', () => openManage(ctx));
    bodyEl.querySelector('#mgCancelYes').addEventListener('click', () => cancelBooking(ctx, bk));
  });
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
  const tok = sessionToken(); const ph = sessionPhone();
  if (tok && ph && bk.serverId) {
    api.intakeChange(tok, ph, bk.serverId, 'cancel', { reason: '고객 취소' }).then(done).catch((err) => {
      if (err && err.code === 'not_found') { done(); return; }
      ctx.toast(err && err.code === 'network' ? '인터넷 연결을 확인해 주세요' : '예약을 취소하지 못했어요. 카카오 채널로 알려 주세요');
    });
  } else done();
}

/* ---------- 일정 변경 — 날짜·시간 고르고 서버 action:'reschedule' ---------- */
export function openReschedule(ctx, bk0) {
  const bk = bk0 || (ctx.state.bookings || []).find((b) => b && b.id === ctx.state.reservation.id);
  if (!bk) return;
  const p = ctx.partner(bk.partnerId);
  let iso = bk.dateIso || '';
  let tm = bk.time || '';
  let busy = false;

  function dateRow() {
    let html = '';
    for (let i = 0; i < 10; i += 1) {
      const dIso = ctx.isoOf(i);
      const d = store.dateFromIso(dIso);
      const ok = p.days.includes(d.getDay());
      const cls = d.getDay() === 0 ? ' sun' : d.getDay() === 6 ? ' sat' : '';
      html += `<button class="date-pick${cls}" type="button" data-iso="${dIso}" aria-pressed="${iso === dIso}" aria-label="${d.getMonth() + 1}월 ${d.getDate()}일 ${DAY_KO[d.getDay()]}요일 ${ok ? '예약 가능' : '휴무'}" ${ok ? '' : 'disabled'}>`
        + `<span>${i === 0 ? '오늘' : `${DAY_KO[d.getDay()]}요일`}</span><b>${d.getDate()}</b>`
        + `<span class="avail">${ok ? '예약 가능' : '휴무'}</span></button>`;
    }
    return html;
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
      + `<div class="card rows" style="margin-bottom:12px"><div class="row"><span class="k">담당 선생님</span><span class="v">${p.name}</span></div>`
      + `<div class="row"><span class="k">지금 일정</span><span class="v">${ctx.dateLabelIso(bk.dateIso)} ${bk.time || ''}</span></div></div>`
      + '<p class="flabel" style="margin:4px 0 8px">날짜</p>'
      + `<div class="date-row" id="rsDateRow" role="group" aria-label="날짜 선택">${dateRow()}</div>`
      + '<p class="flabel" style="margin:14px 0 8px">시간</p>'
      + `<div class="time-grid" id="rsTimeGrid" role="group" aria-label="시간 선택">${timeGrid()}</div>`
      + `<button class="btn" type="button" id="rsSubmit" style="margin-top:16px" ${iso && tm && !busy ? '' : 'disabled'}>${busy ? '변경 요청 보내는 중…' : '이 일정으로 변경 요청'}</button>`);
    bodyEl.querySelectorAll('#rsDateRow .date-pick').forEach((btn) => btn.addEventListener('click', () => {
      if (btn.disabled) return;
      iso = btn.dataset.iso; tm = ''; draw();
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
    const tok = sessionToken(); const ph = sessionPhone();
    if (!(tok && ph && bk.serverId)) {
      apply(iso, tm);
      ctx.toast('일정 변경을 이 기기에 저장했어요. 로그인하면 선생님께 전달돼요');
      return;
    }
    busy = true; draw();
    api.intakeChange(tok, ph, bk.serverId, 'reschedule', {
      date: iso, time: tm, wishTime: `${ctx.dateLabelIso(iso)} ${tm}`.trim(), reason: '고객 일정 변경',
    }).then(() => {
      busy = false;
      apply(iso, tm);
      ctx.toast('일정 변경을 요청했어요. 선생님 확인 후 확정돼요');
    }).catch((err) => {
      busy = false; draw();
      if (err && err.code === 'not_found') { apply(iso, tm); ctx.toast('일정 변경을 저장했어요'); return; }
      ctx.toast(err && err.code === 'network' ? '인터넷 연결을 확인해 주세요' : '일정 변경을 보내지 못했어요. 잠시 뒤 다시 시도해 주세요');
    });
  }
  draw();
}

/* ---------- 결제 내역 · 영수증 ---------- */
export function openPayments(ctx) {
  const paid = (ctx.state.bookings || []).filter((b) => b && (b.paymentStatus === 'paid' || Number(b.amount) > 0));
  const cards = paid.map((b) => {
    const plan = ctx.plan(b.planId);
    const when = fmtDateTime(b.approvedAt || b.createdAt);
    const st = b.status === 'canceled' ? '취소됨' : (b.refundId ? '환불 확인 중' : '결제 완료');
    const active = b.status === 'requested' || b.status === 'confirmed';
    return `<div class="card" style="margin-bottom:10px;padding:16px" data-pay-id="${b.id}">`
      + `<div style="display:flex;justify-content:space-between;gap:8px;align-items:center"><b style="font-size:.95rem;color:var(--ink-title)">${plan.name}</b><b style="color:var(--ink-title)">${won(Number(b.amount) || 0)}원</b></div>`
      + `<p style="margin-top:6px;font-size:.82rem;color:var(--sub);line-height:1.55">${when}${b.method ? ` · ${b.method}` : ''} · ${st}</p>`
      + `<p style="margin-top:4px;font-size:.76rem;color:var(--faint)">주문번호 ${b.orderId || b.id}</p>`
      + `<div style="display:flex;gap:6px;margin-top:10px"><button class="btn soft sm" type="button" data-pay-receipt="${b.id}">영수증 보기</button>${active && !b.refundId ? `<button class="btn line sm" type="button" data-pay-refund="${b.id}">환불 신청</button>` : ''}</div></div>`;
  }).join('');
  openSheet('결제 내역 · 영수증',
    (cards || '<p class="sheet-lead">아직 결제 내역이 없어요. 첫 방문 평가는 무료이고, 방문 재활은 1회 90,000원부터 시작해요.</p>')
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
  const policy = h === null ? '방문 일정이 확인되지 않아 대표님이 함께 확인해요.'
    : h >= 24 ? '방문 24시간 전까지로 100% 환불 대상이에요.'
      : h > 0 ? '방문 24시간 이내 취소로 이용권 1회 차감 후 환불돼요.'
        : '방문 이후에는 환불이 어려워요. 대표님이 함께 확인해요.';
  openSheet('환불 신청',
    `<div class="card rows" style="margin-bottom:12px"><div class="row"><span class="k">상품</span><span class="v">${plan.name}</span></div>`
    + `<div class="row"><span class="k">결제 금액</span><span class="v">${won(Number(b.amount) || 0)}원</span></div>`
    + `<div class="row"><span class="k">주문번호</span><span class="v">${b.orderId || b.id || '-'}</span></div></div>`
    + `<p class="sheet-lead">${policy}</p>`
    + '<div class="field" id="fRfReason"><label for="rfReason">환불 사유</label><textarea id="rfReason" rows="3" placeholder="예) 일정이 어려워 방문 전에 환불을 받고 싶어요."></textarea><p class="err">환불 사유를 5자 이상 적어 주세요</p></div>'
    + '<button class="btn" type="button" id="rfSubmit">환불 신청 보내기</button>'
    + '<p class="notice" style="margin-top:12px">신청을 보내면 대표님이 확인한 뒤 남겨주신 번호로 연락드려요. 카드 환불은 카드사 영업일 기준 3~5일이 걸릴 수 있어요.</p>');
  bodyEl.querySelector('#rfSubmit').addEventListener('click', () => {
    if (ctx.state._rfBusy) return;
    const reason = String(bodyEl.querySelector('#rfReason').value || '').trim();
    const w = bodyEl.querySelector('#fRfReason');
    w.classList.toggle('invalid', reason.length < 5);
    if (reason.length < 5) { ctx.toast('환불 사유를 5자 이상 적어 주세요'); return; }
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
        + `<p>${plan.name} · ${won(Number(b.amount) || 0)}원<br>대표님이 확인한 뒤 남겨주신 번호로 연락드려요.${b.refundId ? `<br>문의 번호 ${b.refundId}` : ''}</p>`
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
  const L = { step: 1, phone: u.loggedIn ? u.phone : '', code: '', busy: false, err: '' };
  function draw() {
    if (L.step === 1) {
      openSheet('회원 탈퇴',
        '<p class="sheet-lead">탈퇴하면 이 기기에 저장된 예약·이용권·포인트·자가 측정·상담 기록과 서버에 저장된 예약·문의·지원서 기록이 함께 삭제돼요. 결제·취소 기록은 전자상거래법에 따라 5년 보관해요(마스킹된 주문 기록). 삭제는 되돌릴 수 없어요.</p>'
        + '<p class="notice" style="margin-bottom:14px">결제한 이용권의 남은 횟수와 환불은 카카오 채널이나 상담 탭의 환불 신청으로 문의해 주세요.</p>'
        + (u.loggedIn
          ? `<div class="card rows" style="margin-bottom:14px"><div class="row"><span class="k">탈퇴 번호</span><span class="v">${u.masked}</span></div></div>`
          : '<div class="field" id="fLvPhone"><label for="lvPhone">휴대폰 번호</label><input id="lvPhone" type="tel" inputmode="numeric" placeholder="010-0000-0000" autocomplete="tel"><p class="err">휴대폰 번호를 정확히 입력해 주세요</p></div>')
        + `<p class="err" id="lvErr" role="alert" style="min-height:18px;font-size:.82rem;color:var(--red);margin:2px 0 8px">${L.err || ''}</p>`
        + `<button class="btn" type="button" id="lvSend" style="background:var(--red)" ${L.busy ? 'disabled' : ''}>${L.busy ? '인증번호 보내는 중…' : '인증번호 받기'}</button>`
        + '<button class="btn line" type="button" id="lvNo" style="margin-top:9px">취소</button>');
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
      + `<p class="err" id="lvErr" role="alert" style="min-height:18px;font-size:.82rem;color:var(--red);margin:2px 0 8px">${L.err || ''}</p>`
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
            : c === 'mass_delete_blocked' ? '탈퇴 처리를 확인하고 있어요. 잠시 뒤 카카오 채널로 문의해 주세요.'
              : '지금은 탈퇴 처리에 문제가 생겼어요. 잠시 뒤 다시 시도해 주세요.';
        draw();
      });
    });
    bodyEl.querySelector('#lvBack').addEventListener('click', () => closeSheet());
  }
  draw();
}
