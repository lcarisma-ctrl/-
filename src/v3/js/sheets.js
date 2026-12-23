// 똑똑쌤 v3 — 바텀 시트 (지역·필터·정렬·알림·첨부·채팅 안내·정책·약관·공지·사업자·자가 측정·예약 내역·이용권·로그인·리포트·지원·자가 측정 퀴즈)
import { icon, bustSVG } from './icons.js';
import {
  BRAND, REGIONS, PARTNERS, PLANS, FILTERS, SORTS, FAQ, FALL_Q, FALL_LEVELS, CHAIR,
  REPORT_ITEMS, NOTICES, TERMS, INQ_TYPES, INQ_TIMES, daysLabel, won,
} from './data.js';
import { requestOtp, verifyOtp, otpErrorText, normPhone, fmtPhone, maskPhone } from './core/auth.js';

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
    + '<p class="sheet-lead" style="margin-top:16px">선생님 사정으로 취소되는 경우 전액 환불 또는 일정 변경 중 선택하실 수 있어요. 결제는 1회 90,000원, 10회 이용권 900,000원(완주 시 45,000P 적립)이며 모든 상품의 유효기간은 결제일로부터 90일이에요. 카드 결제 취소·환불은 카드사 영업일 기준 3~5일이 걸릴 수 있어요.</p>');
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
  openSheet('자가 측정 기록',
    (recent ? `<div class="card rows"><div class="row"><span class="k">최근 측정</span><span class="v">${recent}</span></div></div>`
      : '<p class="sheet-lead">아직 측정 기록이 없어요. 홈에서 1분 자가 측정을 해보세요.</p>')
    + '<button class="btn soft" type="button" id="goTools">홈에서 측정하기</button>');
  bodyEl.querySelector('#goTools').addEventListener('click', () => { closeSheet(); ctx.go('home'); });
}

/* ---------- 예약 내역 (실제 저장된 예약) ---------- */
const STATUS_CLS = { requested: 'requested', confirmed: 'confirmed', canceled: 'none', completed: 'confirmed' };
const STATUS_KO = { requested: '예약 요청 · 선생님 확인 대기', confirmed: '예약 확정', canceled: '취소됨', completed: '방문 완료', noshow: '노쇼' };
export function openBookings(ctx) {
  const list = (ctx.state.bookings || []);
  if (!list.length) { ctx.toast('아직 예약 내역이 없어요'); return; }
  const rows = list.map((b) => {
    const p = ctx.partner(b.partnerId);
    const plan = ctx.plan(b.planId);
    const st = STATUS_KO[b.status] || ctx.reservationStatus().label;
    const when = b.dateIso ? `${ctx.dateLabelIso(b.dateIso)} ${b.time || ''}`.trim() : '-';
    return `<div class="card" style="margin-bottom:10px;padding:16px 16px 14px">`
      + `<div style="display:flex;justify-content:space-between;gap:8px;align-items:center"><b style="font-size:.95rem;color:var(--ink-title)">${plan.name}</b>`
      + `<span class="status-pill status-pill--${STATUS_CLS[b.status] || 'requested'}" data-status-pill><i></i>${st}</span></div>`
      + `<p style="margin-top:6px;font-size:.85rem;color:var(--sub);line-height:1.6">${p.name} · ${when}<br>${b.addr || ''}</p>`
      + `<p style="margin-top:6px;font-size:.78rem;color:var(--faint)">${b.id ? `예약번호 ${b.id}` : ''}${b.paymentStatus === 'paid' ? ` · 결제 ${won(Number(b.amount) || 0)}원` : (Number(b.amount) ? ` · 결제 ${won(Number(b.amount))}원` : ' · 무료')}</p>`
      + '</div>';
  }).join('');
  openSheet('예약 내역', rows
    + '<p class="sheet-lead" style="margin-top:6px">예약 상태는 선생님 확인 후 확정으로 바뀌어요. 로그인 상태면 마이의 <b>예약 상태 새로고침</b>으로 최신 상태를 확인할 수 있어요.</p>'
    + '<button class="btn soft" type="button" id="bookingsSync" style="margin-top:12px">예약 상태 새로고침</button>');
  const sb = bodyEl.querySelector('#bookingsSync');
  if (sb) sb.addEventListener('click', () => { ctx.syncMine(true).then(() => { closeSheet(); }); });
}

/* ---------- 이용권 · 포인트 ---------- */
export function openPasses(ctx) {
  const list = ctx.state.passes || [];
  const html = list.length ? list.map((p) => `<div class="card" style="margin-bottom:10px;padding:16px">`
    + `<div style="display:flex;justify-content:space-between;gap:8px"><b style="font-size:.95rem;color:var(--ink-title)">${p.name}</b><b style="color:var(--blue-d)">${p.remaining}/${p.total}회</b></div>`
    + `<p style="margin-top:6px;font-size:.84rem;color:var(--sub)">결제일 ${p.purchased} · 유효기간 ${p.expire}까지${p.passId === 'p10' ? ' · 10회 완주 시 45,000P 적립' : ''}</p></div>`).join('')
    : '<p class="sheet-lead">아직 보유한 이용권이 없어요. 첫 방문 평가는 무료이고, 방문 재활은 1회 90,000원부터 시작해요.</p>';
  openSheet('내 이용권', html + '<button class="btn soft" type="button" id="passesGoFind">선생님 찾아보기</button>');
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
        verifyOtp(L.phone, code).then(() => {
          L.busy = false;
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
    try { localStorage.setItem('ttokttok_signup_v1', JSON.stringify({ phone: L.phone, role: 'customer', name: ctx.state.profileName, at: new Date().toISOString() })); } catch (_) {}
    ctx.save();
    closeSheet();
    ctx.toast('로그인됐어요');
    ctx.syncMine(false);
    ctx.rerender();
  }

  openSheet(opts.title || '로그인 · 회원가입', '');
  draw();
}

/* ---------- 내 정보(로그아웃) ---------- */
export function openAccount(ctx) {
  const u = ctx.user();
  if (!u.loggedIn) { openLogin(ctx); return; }
  openSheet('내 정보',
    '<div class="card rows">'
    + `<div class="row"><span class="k">이름</span><span class="v">${u.name}</span></div>`
    + `<div class="row"><span class="k">휴대폰</span><span class="v">${u.masked}</span></div>`
    + '</div>'
    + '<button class="btn soft" type="button" id="accSync" style="margin-top:14px">예약 상태 새로고침</button>'
    + '<button class="btn line" type="button" id="accLogout" style="margin-top:9px;color:var(--red)">로그아웃</button>');
  bodyEl.querySelector('#accSync').addEventListener('click', () => ctx.syncMine(true));
  bodyEl.querySelector('#accLogout').addEventListener('click', () => { ctx.logout(); closeSheet(); ctx.toast('로그아웃했어요'); ctx.rerender(); });
}

/* ---------- 보호자 리포트 ---------- */
export function openReport(ctx) {
  const t = ctx.state.tools;
  const self = [t.fall ? `낙상 위험 ${t.fall}` : '', t.chair ? `의자 일어나기 ${t.chair}` : ''].filter(Boolean).join(' · ');
  const rows = REPORT_ITEMS.map((i) => `<div class="row"><span class="k">${i.k}</span><span class="v">${i.k === '자가 측정' && self ? self : i.v}</span></div>`).join('');
  openSheet('보호자 리포트',
    '<p class="sheet-lead">재평가가 끝나면 아래 항목으로 정리돼 가족에게 공유돼요. 지금은 양식이고, 실제 기록이 쌓이기 전에는 값을 채우지 않아요.</p>'
    + `<div class="card rows">${rows}</div>`
    + '<button class="btn" type="button" id="recShareBtn" style="margin-top:16px">가족에게 공유하기</button>');
  bodyEl.querySelector('#recShareBtn').addEventListener('click', () => {
    const text = `똑똑쌤 재활 기록 요약\n${self || '자가 측정 기록 없음'}\n${BRAND.name} ${BRAND.name === '똑똑쌤' ? '' : ''}`.trim();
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
