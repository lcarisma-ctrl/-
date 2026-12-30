import { icon } from '../icons.js';
import { PARTNERS, PLANS, won } from '../data.js';

export const title = '예약 요청 완료 — 똑똑쌤';

const esc = (s) => String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
const row = (k, v) => `<div class="row"><span class="k">${esc(k)}</span><span class="v">${esc(v)}</span></div>`;

/* 방문 시간 → Date (오전/오후 표기) */
function visitStart(iso, time) {
  const p = String(iso || '').split('-').map(Number);
  const m = /(오전|오후)\s*(\d{1,2}):(\d{2})/.exec(String(time || ''));
  if (p.length !== 3 || !p[0] || !m) return null;
  let h = Number(m[2]);
  if (m[1] === '오후' && h < 12) h += 12;
  if (m[1] === '오전' && h === 12) h = 0;
  return new Date(p[0], p[1] - 1, p[2], h, Number(m[3]), 0);
}
function pad2(n) { return (n < 10 ? '0' : '') + n; }
function icsStamp(d) {
  return `${d.getFullYear()}${pad2(d.getMonth() + 1)}${pad2(d.getDate())}T${pad2(d.getHours())}${pad2(d.getMinutes())}00`;
}
function buildIcs(r, p, plan) {
  const st = visitStart(r.dateIso, r.time);
  if (!st) return '';
  const mins = r.planId === 'eval' ? 40 : 60;
  const en = new Date(st.getTime() + mins * 60000);
  const esc = (s) => String(s || '').replace(/\\/g, '\\\\').replace(/;/g, '\\;').replace(/,/g, '\\,').replace(/\n/g, '\\n');
  return ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//ttokttok//v160//KO', 'CALSCALE:GREGORIAN', 'BEGIN:VEVENT',
    `UID:${esc(r.id || r.orderId || Date.now())}@ttokttok`, `DTSTAMP:${icsStamp(new Date())}`, `DTSTART:${icsStamp(st)}`, `DTEND:${icsStamp(en)}`,
    `SUMMARY:${esc(`똑똑쌤 ${plan.name} — ${p.name}`)}`, `LOCATION:${esc(r.addr || '')}`, `DESCRIPTION:${esc(`방문 재활 ${plan.name} · ${r.time} · 예약번호 ${r.id || ''}`)}`, 'END:VEVENT', 'END:VCALENDAR'].join('\r\n');
}
function downloadFile(name, text, type) {
  try {
    const blob = new Blob([text], { type: type || 'text/calendar;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = name; document.body.appendChild(a); a.click();
    setTimeout(() => { try { a.remove(); URL.revokeObjectURL(url); } catch (_) {} }, 400);
    return true;
  } catch (_) { return false; }
}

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
    : '<b>아직 예약 확정이 아니에요.</b> 선생님이 일정을 확인하면 예약이 확정돼요.<br>확정되면 앱에서 상태가 바뀌어요.';

  return `
  <div class="done-wrap">
    <div class="done-mark">${icon('check-lg', { size: 38, stroke: 2.6 })}</div>
    <h2 id="doneTitle">${heading}</h2>
    <p id="doneSub">${sub}</p>

    <p style="margin:-14px 0 18px"><span class="status-pill status-pill--${st.id}" data-status-pill="${st.id}"><i></i>예약 상태 · ${st.label}</span>${confirmed ? '' : ' <span class="badge gray" id="doneNotConfirmed218">예약 확정 아님</span>'}</p>

    <div class="card rows done-card receipt233-done">
      ${row('선생님', `${p.name} · ${p.license}`)}
      ${row('상품', plan.name)}
      ${row('일정', `${ctx.dateLabelIso(r.dateIso)} ${r.time}`)}
      ${row('방문 주소', r.addr)}
      ${row('결제 금액', plan.price === 0 ? (r.paymentStatus === 'pass' ? '이용권 1회 사용' : '무료') : `${won(plan.price)}원`)}
      ${paid ? row('결제', `토스페이먼츠${r.method ? ` · ${r.method}` : ''}`) : ''}
      ${r.id ? row('예약번호', r.id) : ''}
    </div>
    <p class="done-secure233">${icon('shield', { size: 16 })}<span>토스페이먼츠 보안 결제 · 카드 정보는 저장되지 않아요<br>방문 24시간 전까지 100% 환불 · 이후 취소·노쇼는 이용권 1회 차감</span></p>

    <div class="done-tools" style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:16px">
      <button class="btn soft sm" type="button" data-act="ics">${icon('calendar', { size: 17, stroke: 2 })}캘린더에 추가</button>
      <button class="btn soft sm" type="button" data-act="copy">${icon('doc', { size: 17, stroke: 2 })}내용 복사</button>
    </div>

    <p class="notice" style="margin-bottom:18px">방문 전 준비물은 없어요. 편한 옷차림으로 기다려 주세요.<br>일정 변경·취소는 마이에서 할 수 있어요.</p>

    <button class="btn" type="button" data-act="chat" style="max-width:340px">${icon(confirmed ? 'chat' : 'lock', { size: 19, stroke: 2 })}${confirmed ? '선생님과 채팅하기' : '선생님 채팅 (예약 확정 후 열려요)'}</button>
    <button class="btn soft" type="button" data-act="records" style="max-width:340px;margin-top:9px">기록에서 확인하기</button>
    <button class="btn line" type="button" data-act="home" style="max-width:340px;margin-top:9px">홈으로 가기</button>
    ${u.loggedIn
    ? '<button class="btn line" type="button" data-act="sync" style="max-width:340px;margin-top:9px">예약 상태 새로고침</button>'
    : `<button class="btn line" type="button" data-act="login" style="max-width:340px;margin-top:9px">${u.kakaoGuest ? '번호 연결하고 예약 상태 받기' : '로그인하고 예약 상태 받기'}</button>`}
    <p class="notice" id="doneStateNote241" style="margin-top:16px">예약 상태는 <b>선생님 확인 대기</b>에서 <b>예약 확정</b>으로 바뀌어요.<br>확정되면 선생님 채팅이 열립니다.</p>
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
    } else if (a === 'records') {
      /* v181 — '기록에서 확인하기'는 관리 > 기록 세그먼트로 바로 연다(일정으로 떨어지던 것) */
      ctx.state.manageTab = 'logs'; ctx.state._manageSegKeep = true; ctx.save(); ctx.go('records');
    }
    else if (a === 'home') { ctx.state.payReturn = null; ctx.go('home'); }
    else if (a === 'bookings') ctx.sheets.openBookings(ctx);
    else if (a === 'sync') ctx.syncMine(true);
    else if (a === 'login') ctx.openAuth(ctx.user().kakaoGuest ? { intent: 'login', mode: 'phone', purpose: 'link' } : { intent: 'login' });
    else if (a === 'ics') {
      const r = ctx.state.reservation;
      const plan = PLANS.find((x) => x.id === r.planId) || PLANS[0];
      const p = PARTNERS.find((x) => x.id === r.partnerId) || PARTNERS[0];
      const ics = buildIcs(r, p, plan);
      if (ics && downloadFile(`ttokttok-${r.dateIso || 'visit'}.ics`, ics)) ctx.toast('캘린더 파일을 내려받았어요');
      else ctx.toast('캘린더 일정을 만들지 못했어요');
    } else if (a === 'copy') {
      const r = ctx.state.reservation;
      const plan = PLANS.find((x) => x.id === r.planId) || PLANS[0];
      const p = PARTNERS.find((x) => x.id === r.partnerId) || PARTNERS[0];
      const text = `[똑똑쌤 예약] ${plan.name} · ${ctx.dateLabelIso(r.dateIso)} ${r.time} · ${p.name} · ${r.addr || ''} · 예약번호 ${r.id || ''}`;
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(() => ctx.toast('예약 내용을 복사했어요')).catch(() => ctx.toast('복사하지 못했어요'));
      else ctx.toast('복사하지 못했어요');
    }
  });
}
