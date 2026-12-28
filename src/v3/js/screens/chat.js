import { icon, bustSVG } from '../icons.js';
import { PARTNERS, CHAT_QUICK } from '../data.js';
import { sessionToken, sessionPhone } from '../core/auth.js';
import { live, loadChat, sendChat } from '../core/live.js';

export const title = '선생님 채팅 — 똑똑쌤';

function nowTime() {
  const d = new Date();
  const h = d.getHours();
  const m = d.getMinutes();
  const ap = h < 12 ? '오전' : '오후';
  let hh = h % 12; if (hh === 0) hh = 12;
  return `${ap} ${hh}:${m < 10 ? '0' : ''}${m}`;
}
function esc(s) {
  return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}
function atLabel(iso) {
  const d = new Date(iso);
  if (isNaN(d.getTime())) return '';
  const h = d.getHours(); const m = d.getMinutes();
  const ap = h < 12 ? '오전' : '오후'; let hh = h % 12; if (hh === 0) hh = 12;
  const hm = `${ap} ${hh}:${m < 10 ? '0' : ''}${m}`;
  const today = new Date();
  if (d.toDateString() === today.toDateString()) return hm;
  return `${d.getMonth() + 1}.${d.getDate()} ${hm}`;
}
function activeBooking(ctx) {
  const r = ctx.state.reservation;
  return (ctx.state.bookings || []).find((b) => b && b.id === r.id) || null;
}
function partnerOf(ctx) {
  const r = ctx.state.reservation;
  return PARTNERS.find((x) => x.id === r.partnerId) || PARTNERS[0];
}

function bubblesHtml(ctx, serverMode) {
  const p = partnerOf(ctx);
  if (serverMode && live.chat.bookingId) {
    const msgs = live.chat.msgs || [];
    const out = msgs.map((m) => {
      const mine = m.from === 'patient';
      const who = mine ? '' : (m.from === 'admin' ? '운영팀' : '선생님');
      return `<div class="msg ${mine ? 'me' : 'you'}" data-msg-from="${esc(m.from)}"><div class="bubble">${esc(m.text)}</div>`
        + `<span class="stamp">${who ? esc(who) + ' · ' : ''}${esc(atLabel(m.at))}</span></div>`;
    }).join('');
    const eCode = live.chat.error || '';
    const authErr = eCode === 'auth_required' || eCode === 'auth_failed';
    const errNote = live.chat.error
      ? (authErr
        ? '<div class="msg-sys" id="chatAuthNote"><span>본인확인이 만료됐어요. 문자 인증 한 번 하면 대화를 이어서 볼 수 있어요. <button class="auth-link" type="button" data-act="reauth">다시 인증하기</button></span></div>'
        : '<div class="msg-sys"><span>서버에 연결하지 못했어요. 잠시 뒤 다시 시도해 주세요.</span></div>')
      : '';
    const emptyNote = (!msgs.length && !live.chat.error)
      ? `<div class="msg-sys"><span>${esc(ctx.teacherAnd(p))}의 채팅이 열렸어요. 방문 전 궁금한 점을 편하게 남겨 주세요.</span></div>`
      : '';
    return `${errNote}${emptyNote}${out}`;
  }
  const msgs = ctx.state.chat.messages || [];
  const local = msgs.map((m) => `<div class="msg me"><div class="bubble">${esc(m.text)}</div><span class="stamp">${esc(m.time || '')}</span></div>`).join('');
  return `<div class="msg-sys"><span>${esc(ctx.teacherAnd(p))}의 채팅이 열렸어요. 방문 전 궁금한 점을 편하게 남겨 주세요.</span></div>${local}`
    + (msgs.length ? '<div class="msg-sys"><span>지금 보내는 메시지는 이 기기에만 저장돼요.</span></div>' : '');
}

export function html(ctx) {
  const p = partnerOf(ctx);
  const open = ctx.chatOpen();

  if (!open) {
    return `
    <div class="topbar">
      <button class="iconbtn" type="button" data-act="back" aria-label="뒤로">${icon('chev-left', { size: 23, stroke: 2 })}</button>
      <span class="ttl">선생님 채팅</span>
    </div>
    <div class="pad">
      <div class="locked-card" style="margin-top:24px">
        <div class="lock-ic">${icon('lock', { size: 26, stroke: 2 })}</div>
        <h4>예약 확정 후 선생님 채팅이 열려요</h4>
        <p>예약이 확정되면 담당 선생님과 1:1 채팅을 시작할 수 있어요. 그 전에는 카카오 채널이나 전화 문의로 먼저 물어보세요.</p>
        <div class="lk-btns"><button class="btn soft" type="button" data-act="toConsult">상담 탭으로 가기</button></div>
      </div>
    </div>`;
  }

  const bk = activeBooking(ctx);
  const bookingId = bk && bk.serverId;
  const logged = !!sessionToken();
  const serverMode = !!(bookingId && logged);

  let modeNote = '';
  if (!logged) {
    /* v167 — 게스트·미연결 카카오 모두 같은 기준: 로그인(번호 연결)하면 서버 저장 */
    const kk = !!(ctx.user() || {}).kakaoGuest;
    modeNote = `<div class="msg-sys" id="chatModeNote"><span>${kk ? '휴대폰 번호를 연결하면' : '로그인하면'} 메시지가 서버에 저장되어 선생님께 전달돼요. 지금은 이 기기에만 저장돼요. <button class="auth-link" type="button" data-act="login">${kk ? '번호 연결하기' : '로그인하기'}</button></span></div>`;
  } else if (!bookingId) {
    modeNote = '<div class="msg-sys" id="chatModeNote"><span>예약 번호가 서버와 아직 연결되지 않았어요. 마이의 “예약 상태 새로고침”을 누르면 서버에 연결돼요. 지금은 이 기기에만 저장돼요.</span></div>';
  }

  return `
  <div class="chat-head">
    <button class="iconbtn" type="button" data-act="back" aria-label="뒤로">${icon('chev-left', { size: 23, stroke: 2 })}</button>
    <span class="avabox" style="width:46px;height:46px;border-radius:16px;flex:none">${bustSVG()}</span>
    <div class="who">
      <b>${esc(p.name)}<span class="badge">담당 선생님</span></b>
      <span><i></i>${esc(p.fieldLabel)} · 보통 당일 답변해요</span>
    </div>
    <button class="iconbtn" type="button" data-act="info" aria-label="채팅 안내">${icon('info', { size: 23, stroke: 2 })}</button>
  </div>
  <div class="chat-notice"><b>채팅 안내</b> 예약이 확정된 방문의 담당 선생님·운영팀과 1:1로 대화해요. 메시지는 서버에 저장되어 앱을 다시 열어도 이어져요. 방문 중에는 답변이 늦을 수 있고, 통증이 심하거나 응급 상황이면 채팅보다 의료기관·<a class="tel-link" href="tel:119">119</a>가 먼저입니다.</div>
  <div class="chat-room" aria-live="polite">
    <div class="chat-date"><span>오늘</span></div>
    ${modeNote}
    <div class="chat-list" id="chatList">${bubblesHtml(ctx, serverMode)}</div>
  </div>
  <div class="detail-end" aria-hidden="true" style="height:120px"></div>`;
}

export function mount(host, ctx) {
  if (!ctx.chatOpen()) {
    host.addEventListener('click', (e) => {
      const b = e.target.closest('[data-act]');
      if (!b) return;
      if (b.dataset.act === 'back') ctx.back('consult');
      else if (b.dataset.act === 'toConsult') ctx.go('consult');
    });
    return;
  }
  const bk = activeBooking(ctx);
  const bookingId = bk && bk.serverId;
  const logged = !!sessionToken();
  const serverMode = !!(bookingId && logged);

  ctx.setFixed(`<div class="chat-cta">
    <div class="chat-quick">${CHAT_QUICK.map((q) => `<button type="button" data-quick="${q}">${q}</button>`).join('')}</div>
    <div class="chat-compose">
      <button class="attach-btn" type="button" data-act="attach" aria-label="사진·영상 보내기">+</button>
      <input id="chatInput" type="text" placeholder="선생님께 메시지 보내기" aria-label="메시지 입력" autocomplete="off" maxlength="500">
      <button class="send" type="button" data-act="send" aria-label="보내기" disabled>${icon('send', { size: 21, stroke: 2 })}</button>
    </div>
  </div>`);

  const input = document.querySelector('#chatInput');
  const sendBtn = document.querySelector('#fixed [data-act="send"]');
  const listEl = () => document.getElementById('chatList');
  const paint = () => { const l = listEl(); if (l) { l.innerHTML = bubblesHtml(ctx, serverMode); } };
  const scrollBottom = () => { requestAnimationFrame(() => { const sc = document.getElementById('scroll'); if (sc) sc.scrollTop = sc.scrollHeight; }); };
  const sync = () => { if (sendBtn) sendBtn.disabled = !input.value.trim(); };

  const send = (raw) => {
    const text = (raw || '').trim();
    if (!text) return;
    if (serverMode) {
      if (ctx.state._chatBusy) return;
      ctx.state._chatBusy = true;
      sendChat(bookingId, text).then(() => {
        ctx.state._chatBusy = false;
        if (input) input.value = '';
        sync();
        return loadChat(bookingId, true);
      }).then(() => { paint(); scrollBottom(); }).catch((err) => {
        ctx.state._chatBusy = false;
        const c = (err && err.code) || '';
        if (c === 'chat_locked') ctx.toast('예약이 확정된 뒤 선생님 채팅이 열려요');
        else if (c === 'auth_required' || c === 'auth_failed') {
          /* v172 — 서버 토큰(30분) 만료: 재인증 후 같은 메시지를 이어서 보낸다 */
          ctx.openAuth({ intent: 'login', mode: 'phone', phone: sessionPhone(), purpose: 'reauth', onVerified: () => { try { send(text); } catch (_) {} } });
          ctx.toast('본인확인이 만료됐어요. 문자 인증 한 번만 다시 해 주세요');
        }
        else if (c === 'text_too_long') ctx.toast('메시지는 500자까지 보낼 수 있어요');
        else if (c === 'forbidden' || c === 'not_found') ctx.toast('이 예약의 대화만 볼 수 있어요. 예약 상태를 새로고침해 주세요');
        else if (c === 'network' || c === 'timeout') ctx.toast('인터넷 연결을 확인해 주세요. 메시지가 전송되지 않았어요');
        else ctx.toast('메시지를 보내지 못했어요. 잠시 뒤 다시 시도해 주세요');
      });
      return;
    }
    ctx.state.chat.messages.push({ from: 'me', text, time: nowTime() });
    ctx.save();
    if (input) input.value = '';
    sync();
    paint();
    scrollBottom();
  };

  if (input) {
    input.addEventListener('input', sync);
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); send(input.value); }
    });
  }
  document.querySelector('#fixed .chat-cta')?.addEventListener('click', (e) => {
    const act = e.target.closest('[data-act]');
    if (act?.dataset.act === 'send') { send(input.value); return; }
    if (act?.dataset.act === 'attach') { ctx.sheets.openAttach(ctx); return; }
    const q = e.target.closest('[data-quick]');
    if (q) send(q.dataset.quick);
  });
  host.addEventListener('click', (e) => {
    const b = e.target.closest('[data-act]');
    if (!b) return;
    if (b.dataset.act === 'back') ctx.back('consult');
    else if (b.dataset.act === 'info') ctx.sheets.openChatInfo(ctx);
    else if (b.dataset.act === 'reauth') {
      ctx.openAuth({ intent: 'login', mode: 'phone', phone: sessionPhone(), purpose: 'reauth', onVerified: () => { loadChat(bookingId, true).then(() => { live.chat.error = ''; paint(); scrollBottom(); }); } });
      ctx.toast('본인확인이 만료됐어요. 문자 인증 한 번만 다시 해 주세요');
    }
    else if (b.dataset.act === 'login') ctx.openAuth((ctx.user() || {}).kakaoGuest ? { intent: 'login', mode: 'phone', purpose: 'link' } : { intent: 'login' });
  });

  scrollBottom();
  if (serverMode) {
    loadChat(bookingId, false).then(() => { paint(); scrollBottom(); });
    const timer = setInterval(() => {
      loadChat(bookingId, true).then((r) => {
        if (r && r.ok && !r.loading) paint();
      });
    }, 5000);
    ctx.onLeave(() => { clearInterval(timer); });
  }
}
