import { icon } from '../icons.js';
import { BRAND, FONT_SCALES, PARTNERS, PLANS, won } from '../data.js';
import { api } from '../core/api.js';
import { sessionToken, sessionPhone } from '../core/auth.js';

export const title = '마이 — 똑똑쌤';

const STATUS_KO = { requested: '예약 요청 · 선생님 확인 대기', confirmed: '예약 확정', canceled: '취소됨', completed: '방문 완료' };

export function html(ctx) {
  const cur = ctx.fontScale();
  const r = ctx.state.reservation;
  const st = ctx.reservationStatus();
  const p = PARTNERS.find((x) => x.id === r.partnerId) || PARTNERS[0];
  const plan = PLANS.find((x) => x.id === r.planId) || PLANS[0];
  const has = !!r.id && r.status !== 'canceled';
  const u = ctx.user();

  const passes = (ctx.state.passes || []).reduce((n, x) => n + (x && x.status === 'active' && Number(x.remaining) > 0 ? Number(x.remaining) : 0), 0);
  const points = Number(ctx.state.points) || 0;
  const favCount = ctx.state.favs.size;
  const bkCount = (ctx.state.bookings || []).filter((b) => b && b.status !== 'canceled').length;
  const toolsText = [ctx.state.tools.fall ? `낙상 위험 ${ctx.state.tools.fall}` : '', ctx.state.tools.chair ? `의자 일어나기 ${ctx.state.tools.chair}` : ''].filter(Boolean).join(' · ');

  const nextCard = has
    ? `<div class="next-card">
        <p class="eyebrow">다음 방문</p>
        <h3>${ctx.dateLabelIso(r.dateIso)} ${r.time}<br>${ctx.teacherSubject(p)} 방문해요</h3>
        <p>${plan.name} · ${r.addr}</p>
        <p style="margin-top:-6px"><span class="status-pill status-pill--${r.status === 'confirmed' ? 'confirmed' : 'requested'}" data-status-pill="${r.status}"><i></i>${STATUS_KO[r.status] || st.label}</span></p>
        <div class="btns">
          <button class="btn soft" type="button" data-act="chat">${icon(ctx.chatOpen() ? 'chat' : 'lock', { size: 17, stroke: 2 })}선생님 채팅</button>
          <button class="btn line" type="button" data-act="manage">일정 변경·취소</button>
        </div>
        ${u.loggedIn
    ? '<button class="btn line" type="button" data-act="sync" style="margin-top:8px;width:100%">예약 상태 새로고침</button>'
    : '<button class="btn line" type="button" data-act="login" style="margin-top:8px;width:100%">로그인하고 확정 상태 받기</button>'}
      </div>`
    : `<div class="next-card">
        <p class="eyebrow">첫 방문 평가 무료</p>
        <h3>아직 예약이 없어요.<br>무료 평가부터 시작해 보세요</h3>
        <p>평가 결과를 보고 계속할지 결정하시면 돼요. 강요하지 않습니다.</p>
        <button class="btn" type="button" data-act="book">무료 평가 예약하기</button>
      </div>`;

  const profile = u.loggedIn
    ? `<div class="profile">
        <div class="row1">
          <span class="avatar">${icon('user', { size: 28, stroke: 2 })}</span>
          <div><h2>${u.name}</h2><p>${u.masked} · 로그인됨</p></div>
          <button class="btn line" type="button" data-act="account" style="margin-left:auto;width:auto;padding:8px 12px;min-height:44px;font-size:.82rem;white-space:nowrap">내 정보</button>
        </div>
        <div class="wallet">
          <button type="button" data-act="passes" style="background:none;text-align:left"><span>남은 이용권</span><b>${passes}<small> 회</small></b></button>
          <button type="button" data-act="points" style="background:none;text-align:left"><span>포인트</span><b>${won(points)}<small> P</small></b></button>
          <div><span>무료 평가</span><b>${ctx.state.evalUsed ? '사용 완료' : '사용 가능'}</b></div>
        </div>
      </div>`
    : `<div class="profile">
        <div class="row1">
          <span class="avatar">${icon('user', { size: 28, stroke: 2 })}</span>
          <div><h2>게스트</h2><p>로그인 전이에요</p></div>
          <button class="btn line" type="button" data-act="login" style="margin-left:auto;width:auto;padding:8px 12px;min-height:44px;font-size:.82rem;white-space:nowrap">로그인</button>
        </div>
        <div class="wallet">
          <button type="button" data-act="passes" style="background:none;text-align:left"><span>남은 이용권</span><b>${passes}<small> 회</small></b></button>
          <button type="button" data-act="points" style="background:none;text-align:left"><span>포인트</span><b>${won(points)}<small> P</small></b></button>
          <div><span>무료 평가</span><b>${ctx.state.evalUsed ? '사용 완료' : '사용 가능'}</b></div>
        </div>
        <p class="notice" style="margin-top:12px">${ctx.state.bookings.length ? '예약 내역이 이 기기에 저장돼 있어요. 로그인하면 선생님 확인(확정) 상태를 이어서 받아볼 수 있어요.' : '로그인하면 예약 내역·이용권·포인트를 관리할 수 있어요. 로그인 전에도 예약과 결제는 할 수 있어요.'}</p>
      </div>`;

  return `
  <div class="topbar">
    <span class="ttl">마이</span>
    <div class="spacer"></div>
    <button class="iconbtn" type="button" data-act="notices" aria-label="공지사항">${icon('bell', { size: 23, stroke: 2 })}</button>
  </div>

  ${profile}
  ${nextCard}

  <div class="pad" style="padding-top:2px">
    <p class="menu-head">내 재활</p>
    <div class="menu-card menu">
      <button type="button" data-act="chat"><span class="mic">${icon('chat', { size: 20, stroke: 2 })}</span>선생님 채팅<span class="val">${ctx.chatOpen() ? '열림' : '예약 확정 후 열림'}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="bookings"><span class="mic">${icon('calendar', { size: 20, stroke: 2 })}</span>예약 내역<span class="val">${bkCount ? `${bkCount}건` : ''}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="favs"><span class="mic">${icon('heart', { size: 20, stroke: 2 })}</span>찜한 선생님<span class="val">${favCount ? `${favCount}명` : ''}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="records"><span class="mic">${icon('activity', { size: 20, stroke: 2 })}</span>재활 기록 보기<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="share"><span class="mic">${icon('users', { size: 20, stroke: 2 })}</span>가족과 기록 공유<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="tools"><span class="mic">${icon('activity', { size: 20, stroke: 2 })}</span>자가 측정 기록<span class="val">${toolsText}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
    </div>

    <p class="menu-head">설정</p>
    <div class="menu-card menu">
      <div style="display:flex;align-items:center;gap:13px;padding:12px 0;border-bottom:1px solid var(--line2);min-height:65px">
        <span class="mic">${icon('type', { size: 20, stroke: 2 })}</span>
        <span style="font-size:1rem;font-weight:700;color:var(--navy)">글자 크기</span>
        <span class="seg" id="fsSeg" role="group" aria-label="글자 크기">
          ${FONT_SCALES.map((f) => `<button type="button" data-fs="${f.id}" aria-pressed="${cur === f.id}">${f.label}</button>`).join('')}
        </span>
      </div>
      <button type="button" data-act="notiset"><span class="mic">${icon('bell', { size: 20, stroke: 2 })}</span>알림 설정<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="policy"><span class="mic">${icon('file', { size: 20, stroke: 2 })}</span>취소·환불 정책<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="notices"><span class="mic">${icon('megaphone', { size: 20, stroke: 2 })}</span>공지사항<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="terms"><span class="mic">${icon('doc', { size: 20, stroke: 2 })}</span>이용약관 · 정책<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="biz"><span class="mic">${icon('info', { size: 20, stroke: 2 })}</span>사업자 정보<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
    </div>

    <button class="btn line my-apply" type="button" data-act="apply">${icon('user-plus', { size: 19, stroke: 2 })}똑똑쌤 선생님 지원하기</button>

    <p class="menu-head">도움이 필요하세요?</p>
    <div class="contact-row">
      <a class="contact kakao" href="${BRAND.kakaoUrl}" target="_blank" rel="noopener">${icon('chat', { size: 20, stroke: 2 })}카카오로 문의</a>
      <button class="contact ask" type="button" data-act="ask">${icon('file', { size: 20, stroke: 2 })}문의 남기기</button>
    </div>
    <p class="notice" style="margin-top:16px;text-align:center">전화 상담은 운영하지 않아요. 문의를 남기시면 대표님이 확인 후 전화드립니다.</p>

    <div class="legal">
      <p><b>똑똑쌤</b> · 문의는 카카오 채널 또는 상담 탭 문의 남기기</p>
      <p>똑똑쌤은 의료기관이 아니며, 진단·치료를 대신하지 않습니다.</p>
      <p class="biz-line">똑똑쌤 · 대표 ${BRAND.biz.ceo} · 사업자등록번호 ${BRAND.biz.regNo} · 통신판매업 신고 ${BRAND.biz.mailOrder} · ${BRAND.biz.addr}</p>
      <p>선생님 프로필은 면허·경력 검증이 끝나면 실제 정보로 표시돼요.</p>
    </div>
  </div>`;
}

function cancelCurrent(host, ctx) {
  const r = ctx.state.reservation;
  const bk = (ctx.state.bookings || []).find((b) => b && b.id === r.id);
  const done = () => {
    if (bk) { bk.status = 'canceled'; bk.updatedAt = new Date().toISOString(); if (bk.planId === 'eval') ctx.state.evalUsed = false; }
    ctx.state.reservation = { id: '', status: 'none', partnerId: null, planId: null, dateIso: '', time: '', name: '', phone: '', addr: '', memo: '', pay: '' };
    ctx.state.chat.messages = [];
    ctx.save();
    ctx.rerender();
    ctx.toast('예약을 취소했어요');
  };
  const tok = sessionToken(); const ph = sessionPhone();
  if (tok && ph && bk && bk.serverId) {
    api.intakeChange(tok, ph, bk.serverId, 'cancel', { reason: '고객 취소' }).then(done).catch((err) => {
      if (err && err.code === 'not_found') { done(); return; }
      ctx.toast(err && err.code === 'network' ? '인터넷 연결을 확인해 주세요' : '예약을 취소하지 못했어요. 카카오 채널로 알려 주세요');
    });
  } else done();
}

export function mount(host, ctx) {
  host.addEventListener('click', (e) => {
    const fsBtn = e.target.closest('#fsSeg button');
    if (fsBtn) {
      const v = ctx.setFontScale(fsBtn.dataset.fs);
      host.querySelectorAll('#fsSeg button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.fs === v)));
      const label = (FONT_SCALES.find((f) => f.id === v) || FONT_SCALES[0]).label;
      ctx.toast(`글자 크기를 '${label}'(으)로 바꿨어요`);
      return;
    }
    const b = e.target.closest('[data-act]');
    if (!b) return;
    const a = b.dataset.act;
    if (a === 'noti' || a === 'notices') ctx.sheets.openNotices(ctx);
    else if (a === 'book') {
      ctx.state.booking = { ...ctx.state.booking, partnerId: ctx.state.booking.partnerId || 'A', product: 'eval', step: 1, dateIso: '', time: null, agree: false };
      ctx.go('booking');
    } else if (a === 'chat') {
      if (ctx.chatOpen()) ctx.go('chat', { push: true });
      else ctx.sheets.openLockedChat(ctx);
    } else if (a === 'bookings') ctx.sheets.openBookings(ctx);
    else if (a === 'passes') ctx.sheets.openPasses(ctx);
    else if (a === 'points') ctx.sheets.openPoints(ctx);
    else if (a === 'favs') { ctx.state.find.favOnly = true; ctx.go('find'); }
    else if (a === 'records') ctx.go('records');
    else if (a === 'share') ctx.sheets.openReport(ctx);
    else if (a === 'tools') ctx.sheets.openTools(ctx);
    else if (a === 'login') ctx.sheets.openLogin(ctx);
    else if (a === 'account') ctx.sheets.openAccount(ctx);
    else if (a === 'sync') ctx.syncMine(true);
    else if (a === 'notiset') {
      ctx.sheets.openSheet('알림 설정',
        '<p class="sheet-lead">예약 확정·일정 안내는 예약 화면의 상태와 카카오톡 채널로 알려드려요. 이 기기의 문자·알림톡 수신에 동의하신 경우에만 발송돼요.</p>'
        + '<div class="card rows"><div class="row"><span class="k">예약 상태</span><span class="v">앱 예약 화면에서 확인</span></div>'
        + '<div class="row"><span class="k">문의 답변</span><span class="v">카카오 채널 · 대표님 전화</span></div></div>');
    } else if (a === 'policy') ctx.sheets.openPolicy(ctx);
    else if (a === 'terms') ctx.sheets.openTerms(ctx);
    else if (a === 'biz') ctx.sheets.openBiz(ctx);
    else if (a === 'apply') ctx.sheets.openApply(ctx);
    else if (a === 'ask') ctx.go('consult', { anchor: 'inquiry' });
    else if (a === 'manage') {
      ctx.sheets.openSheet('일정 변경·취소',
        '<p class="sheet-lead">방문 24시간 전까지는 수수료 없이 취소·변경할 수 있어요. 일정 변경은 카카오 채널이나 상담 탭의 전화 문의 남기기로 요청해 주세요.</p>'
        + '<button class="btn line" type="button" id="doCancel" style="color:var(--red)">예약 취소하기</button>'
        + '<button class="btn soft" type="button" id="doAskChange" style="margin-top:9px">일정 변경 문의 남기기</button>');
      const body = document.getElementById('sheetBody');
      body.querySelector('#doCancel').addEventListener('click', () => { ctx.sheets.closeSheet(); cancelCurrent(host, ctx); });
      body.querySelector('#doAskChange').addEventListener('click', () => {
        ctx.state.consult.type = '일정 변경·취소';
        ctx.sheets.closeSheet();
        ctx.go('consult', { anchor: 'inquiry' });
      });
    }
  });
}
