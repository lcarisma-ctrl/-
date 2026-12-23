import { icon, bustSVG } from '../icons.js';
import { PARTNERS, CHAT_QUICK } from '../data.js';

export const title = '선생님 채팅 — 똑똑쌤';

function nowTime() {
  const d = new Date();
  const h = d.getHours();
  const m = d.getMinutes();
  const ap = h < 12 ? '오전' : '오후';
  let hh = h % 12; if (hh === 0) hh = 12;
  return `${ap} ${hh}:${m < 10 ? '0' : ''}${m}`;
}

export function html(ctx) {
  const r = ctx.state.reservation;
  const p = PARTNERS.find((x) => x.id === r.partnerId) || PARTNERS[0];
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

  const msgs = ctx.state.chat.messages;
  const bubbles = msgs.map((m) => `<div class="msg me"><div class="bubble">${m.text}</div>`
    + `<span class="stamp">${m.time}</span></div>`).join('');

  return `
  <div class="chat-head">
    <button class="iconbtn" type="button" data-act="back" aria-label="뒤로">${icon('chev-left', { size: 23, stroke: 2 })}</button>
    <span class="avabox" style="width:46px;height:46px;border-radius:16px;flex:none">${bustSVG()}</span>
    <div class="who">
      <b>${p.name}<span class="badge">담당 선생님</span></b>
      <span><i></i>${p.fieldLabel} · 보통 당일 답변해요</span>
    </div>
    <button class="iconbtn" type="button" data-act="info" aria-label="채팅 안내">${icon('info', { size: 23, stroke: 2 })}</button>
  </div>
  <div class="chat-notice"><b>채팅 안내</b> · 방문 중에는 답변이 늦을 수 있어요. 통증이 심하거나 응급 상황이면 채팅보다 의료기관·119가 먼저입니다. 보낸 메시지는 이 기기에 저장되고, 선생님 답장은 아직 앱에 자동으로 표시되지 않아요. 급한 문의는 카카오 채널이나 전화 문의 남기기를 이용해 주세요.</div>
  <div class="chat-room" aria-live="polite">
    <div class="chat-date"><span>오늘</span></div>
    <div class="chat-list">
      <div class="msg-sys"><span>${ctx.teacherAnd(p)}의 채팅이 시작됐어요. 방문 전 궁금한 점을 편하게 남겨 주세요.</span></div>
      ${bubbles}
      ${msgs.length ? '<div class="msg-sys"><span>보낸 메시지는 이 기기에 저장돼요.</span></div>' : ''}
    </div>
  </div>
  <div class="detail-end" aria-hidden="true" style="height:120px"></div>`;
}

export function mount(host, ctx) {
  const r = ctx.state.reservation;
  const p = PARTNERS.find((x) => x.id === r.partnerId) || PARTNERS[0];

  if (ctx.chatOpen()) {
    ctx.setFixed(`<div class="chat-cta">
      <div class="chat-quick">${CHAT_QUICK.map((q) => `<button type="button" data-quick="${q}">${q}</button>`).join('')}</div>
      <div class="chat-compose">
        <button class="attach-btn" type="button" data-act="attach" aria-label="사진·영상 보내기">+</button>
        <input id="chatInput" type="text" placeholder="선생님께 메시지 보내기" aria-label="메시지 입력" autocomplete="off">
        <button class="send" type="button" data-act="send" aria-label="보내기" disabled>${icon('send', { size: 21, stroke: 2 })}</button>
      </div>
    </div>`);

    const input = document.querySelector('#chatInput');
    const sendBtn = document.querySelector('#fixed [data-act="send"]');
    const sync = () => { if (sendBtn) sendBtn.disabled = !input.value.trim(); };
    const send = (raw) => {
      const text = (raw || '').trim();
      if (!text) return;
      ctx.state.chat.messages.push({ from: 'me', text, time: nowTime() });
      ctx.save();
      ctx.rerender();
      requestAnimationFrame(() => { const sc = document.getElementById('scroll'); if (sc) sc.scrollTop = sc.scrollHeight; });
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
    requestAnimationFrame(() => { const sc = document.getElementById('scroll'); if (sc) sc.scrollTop = sc.scrollHeight; });
  }

  host.addEventListener('click', (e) => {
    const b = e.target.closest('[data-act]');
    if (!b) return;
    if (b.dataset.act === 'back') ctx.back('consult');
    else if (b.dataset.act === 'info') ctx.sheets.openChatInfo(ctx);
    else if (b.dataset.act === 'toConsult') ctx.go('consult');
  });
}
