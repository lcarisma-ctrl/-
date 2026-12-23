import { icon } from '../icons.js';
import { BRAND, PARTNERS, PLANS } from '../data.js';

export const title = '기록 — 똑똑쌤';

function tl(cls, ic, title, body, when) {
  return `<div class="tl-item ${cls}"><span class="tl-dot">${icon(ic, { size: 16, stroke: 2 })}</span><div class="tl-body">`
    + `${when ? `<span class="when">${when}</span>` : ''}<b>${title}</b><p>${body}</p></div></div>`;
}

export function html(ctx) {
  const r = ctx.state.reservation;
  const t = ctx.state.tools;
  const st = ctx.reservationStatus();
  const has = r.status !== 'none';
  const p = PARTNERS.find((x) => x.id === r.partnerId) || PARTNERS[0];
  const plan = PLANS.find((x) => x.id === r.planId) || PLANS[0];

  const heroTitle = has ? `${ctx.teacherAnd(p)}<br>재활 기록이 시작됐어요` : '재활의 변화,<br>기록으로 확인하세요';
  const heroSub = has
    ? (r.status === 'confirmed'
      ? '예약이 확정됐어요. 방문 후 기록이 이곳에 쌓입니다.'
      : '예약 요청이 확정되면 일정이 알림으로 안내돼요. 방문 후 기록이 이곳에 쌓입니다.')
    : '첫 무료 평가를 받으면 평가 결과가 이곳에 첫 기록으로 남아요. 가짜 기록은 만들지 않습니다.';

  const body = has
    ? `<div class="card" style="padding:22px 20px 6px"><div class="timeline">`
      + tl('done', 'check', '예약 요청 완료', `${plan.name} · ${ctx.dateLabelIso(r.dateIso)} ${r.time}`, st.id === 'confirmed' ? '예약 확정' : '선생님 확인 후 확정')
      + tl('now', 'badge-check', '첫 평가 예정', '움직임·근력·균형 상태와 목표가 첫 기록으로 남아요.', r.addr)
      + tl('', 'activity', '회차 기록', '방문마다 한 운동과 반응이 여기에 쌓여요.', '')
      + tl('', 'users', '보호자 리포트', '재평가 후 변화 리포트를 가족과 공유할 수 있어요.', '')
      + '</div></div>'
      + `<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:14px">`
      + `<button class="btn soft" type="button" data-act="chat">${icon(ctx.chatOpen() ? 'chat' : 'lock', { size: 18, stroke: 2 })}선생님 채팅</button>`
      + `<button class="btn line" type="button" data-act="report">리포트 미리보기</button></div>`
    : `<div class="rec-empty"><h3>아직 기록이 없어요</h3>`
      + '<p>무료 평가부터 시작하면 평가 결과, 회차 기록, 재평가 리포트가 이 순서대로 쌓입니다.</p>'
      + `<button class="btn" type="button" data-act="book">무료 평가 예약하기</button>`
      + '<button class="btn line" type="button" data-act="find" style="margin-top:9px">선생님 먼저 보기</button></div>'
      + '<div class="sec"><div class="sec-head"><h3>기록은 이렇게 쌓여요</h3></div>'
      + '<div class="card" style="padding:22px 20px 6px"><div class="timeline">'
      + tl('now', 'badge-check', '1. 첫 평가', '움직임·근력·균형 상태와 목표를 기록해요.', '무료 평가에서 시작')
      + tl('', 'activity', '2. 회차 기록', '방문마다 한 운동, 반응, 다음 목표를 선생님이 남겨요.', '')
      + tl('', 'timer', '3. 재평가', '일정 회차 뒤 같은 기준으로 다시 측정해 변화를 확인해요.', '')
      + tl('', 'users', '4. 보호자 리포트', '변화와 다음 계획을 정리해 가족과 공유해요.', '')
      + '</div></div></div>';

  return `
  <div class="topbar">
    <span class="ttl">기록</span>
    <div class="spacer"></div>
    <button class="iconbtn" type="button" data-act="share" aria-label="가족과 기록 공유">${icon('share', { size: 22, stroke: 2 })}</button>
  </div>
  <div class="rec-hero">
    <p class="eyebrow">평가 → 회차 기록 → 재평가 → 리포트</p>
    <h2>${heroTitle}</h2>
    <p>${heroSub}</p>
  </div>
  <div class="pad" style="padding-top:26px">
    <div id="recBody">${body}</div>
    <div class="sec">
      <div class="sec-head"><div><h3>내 자가 측정</h3><p>홈에서 측정한 결과가 여기에 쌓여요</p></div></div>
      <div class="metric-row">
        <button class="metric" type="button" data-act="fall"><span>낙상 위험 체크</span><b>${t.fall || '아직 측정 전'}</b><small>지금 측정하기</small></button>
        <button class="metric" type="button" data-act="chair"><span>30초 의자 일어나기</span><b>${t.chair || '아직 측정 전'}</b><small>지금 측정하기</small></button>
      </div>
      <p class="notice" style="margin-top:14px">자가 측정은 진단이 아니에요. 측정 결과는 무료 평가 때 선생님과 함께 해석하면 정확합니다.</p>
    </div>
  </div>`;
}

export function mount(el, ctx) {
  el.addEventListener('click', (e) => {
    const b = e.target.closest('[data-act]');
    if (!b) return;
    const a = b.dataset.act;
    if (a === 'share') ctx.sheets.openReport(ctx);
    else if (a === 'book') {
      ctx.state.booking = { ...ctx.state.booking, partnerId: ctx.state.booking.partnerId || 'A', product: 'eval', step: 1, dateIso: '', time: null, agree: false };
      ctx.go('booking');
    } else if (a === 'find') ctx.go('find');
    else if (a === 'chat') {
      if (ctx.chatOpen()) ctx.go('chat');
      else ctx.sheets.openLockedChat(ctx);
    } else if (a === 'report') ctx.sheets.openReport(ctx);
    else if (a === 'fall') ctx.sheets.openFallCheck(ctx);
    else if (a === 'chair') ctx.sheets.openChairCheck(ctx);
  });
}
