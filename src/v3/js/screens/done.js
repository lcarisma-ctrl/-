import { icon } from '../icons.js';
import { PARTNERS, PLANS, won } from '../data.js';

export const title = '예약 요청 완료 — 똑똑쌤';

const row = (k, v) => `<div class="row"><span class="k">${k}</span><span class="v">${v}</span></div>`;

export function html(ctx) {
  const r = ctx.state.reservation;
  const stale = ctx.state.payReturn && ctx.state.payReturn.type === 'stale';
  if (stale || !r.id) {
    return `
    <div class="done-wrap">
      <div class="done-mark" style="background:#FFF4E5;color:#B54708">${icon('info', { size: 34, stroke: 2.2 })}</div>
      <h2 id="doneTitle">결제 요청 정보를 찾지 못했어요</h2>
      <p id="doneSub">결제가 완료됐다면 예약 내역을 확인해 주세요.<br>금액이 청구됐는데 예약이 보이지 않으면 카카오 채널로 알려 주세요.</p>
      <button class="btn" type="button" data-act="bookings" style="max-width:340px">예약 내역 보기</button>
      <button class="btn line" type="button" data-act="home" style="max-width:340px;margin-top:9px">홈으로 가기</button>
    </div>`;
  }
  const p = PARTNERS.find((x) => x.id === r.partnerId) || PARTNERS[0];
  const plan = PLANS.find((x) => x.id === r.planId) || PLANS[0];
  const st = ctx.reservationStatus();
  const confirmed = r.status === 'confirmed';
  const paid = r.paymentStatus === 'paid';
  const u = ctx.user();

  const heading = plan.price === 0 ? '무료 평가 요청을 보냈어요' : (paid ? '결제가 완료되고 예약 요청을 보냈어요' : '예약 요청을 보냈어요');
  const sub = confirmed
    ? '예약이 확정됐어요. 이제 선생님 채팅이 열려요.<br>방문 전 궁금한 점을 남겨 보세요.'
    : '선생님이 일정을 확인하면 예약이 확정돼요.<br>확정되면 앱에서 상태가 바뀌어요.';

  return `
  <div class="done-wrap">
    <div class="done-mark">${icon('check-lg', { size: 38, stroke: 2.6 })}</div>
    <h2 id="doneTitle">${heading}</h2>
    <p id="doneSub">${sub}</p>

    <p style="margin:-14px 0 18px"><span class="status-pill status-pill--${st.id}" data-status-pill="${st.id}"><i></i>예약 상태 · ${st.label}</span></p>

    <div class="card rows done-card">
      ${row('선생님', `${p.name} · ${p.license}`)}
      ${row('상품', plan.name)}
      ${row('일정', `${ctx.dateLabelIso(r.dateIso)} ${r.time}`)}
      ${row('방문 주소', r.addr)}
      ${row('결제 금액', plan.price === 0 ? '무료' : `${won(plan.price)}원`)}
      ${paid ? row('결제', `토스페이먼츠${r.method ? ` · ${r.method}` : ''}`) : ''}
      ${r.id ? row('예약번호', r.id) : ''}
    </div>

    <p class="notice" style="margin-bottom:18px">방문 전 준비물은 없어요. 편한 옷차림으로 기다려 주세요.<br>일정 변경·취소는 마이에서 할 수 있어요.</p>

    <button class="btn" type="button" data-act="chat" style="max-width:340px">${icon(confirmed ? 'chat' : 'lock', { size: 19, stroke: 2 })}${confirmed ? '선생님과 채팅하기' : '선생님 채팅 (예약 확정 후 열려요)'}</button>
    <button class="btn soft" type="button" data-act="records" style="max-width:340px;margin-top:9px">기록에서 확인하기</button>
    <button class="btn line" type="button" data-act="home" style="max-width:340px;margin-top:9px">홈으로 가기</button>
    ${u.loggedIn
    ? '<button class="btn line" type="button" data-act="sync" style="max-width:340px;margin-top:9px">예약 상태 새로고침</button>'
    : '<button class="btn line" type="button" data-act="login" style="max-width:340px;margin-top:9px">로그인하고 예약 상태 받기</button>'}
    <p class="notice" style="margin-top:16px">예약 상태는 <b>requested</b>(선생님 확인 대기) → <b>confirmed</b>(예약 확정)로 바뀌어요.<br>확정되면 선생님 채팅이 열립니다.</p>
  </div>`;
}

export function mount(el, ctx) {
  el.addEventListener('click', (e) => {
    const b = e.target.closest('[data-act]');
    if (!b) return;
    const a = b.dataset.act;
    if (a === 'chat') {
      if (ctx.chatOpen()) ctx.go('chat');
      else ctx.sheets.openLockedChat(ctx);
    } else if (a === 'records') ctx.go('records');
    else if (a === 'home') { ctx.state.payReturn = null; ctx.go('home'); }
    else if (a === 'bookings') ctx.sheets.openBookings(ctx);
    else if (a === 'sync') ctx.syncMine(true);
    else if (a === 'login') ctx.sheets.openLogin(ctx);
  });
}
