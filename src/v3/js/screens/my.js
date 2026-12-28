import { icon } from '../icons.js';
import { BRAND, FONT_SCALES, PARTNERS, PLANS, won, GUEST_POLICY, isPartnerReviewing } from '../data.js';
import * as store from '../core/store.js';

export const title = '마이 — 똑똑쌤';

const esc = (v) => String(v == null ? '' : v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
/* v186 — 눈으로 확인하는 현재 버전 — index.html 의 meta app-version 을 그대로 읽는다(빌드마다 자동 갱신) */
const appVersion = () => {
  try {
    const m = typeof document !== 'undefined' && document.querySelector('meta[name="app-version"]');
    return (m && m.getAttribute('content')) || 'v217';
  } catch (_) { return 'v215'; }
};

const STATUS_KO = { requested: '예약 요청 · 선생님 확인 대기', confirmed: '예약 확정', canceled: '취소됨', completed: '방문 완료', noshow: '노쇼' };

export function html(ctx) {
  const cur = ctx.fontScale();
  const u0 = ctx.user();
  const nv213 = u0.loggedIn ? store.nextVisit213(ctx.state) : null;
  const r = nv213 || ctx.state.reservation;
  const st = ctx.reservationStatus();
  const p = PARTNERS.find((x) => x.id === r.partnerId) || PARTNERS[0];
  const plan = PLANS.find((x) => x.id === r.planId) || PLANS[0];
  const u = ctx.user();
  /* v173 — 비로그인(게스트·번호 미연결 카카오)에는 예약·이용권·포인트 같은 계정 정보를 보여주지 않는다
     v182 — 카카오 번호 미연결과 게스트를 같은 말(번호 연결 후 / 로그인 후)로 구분한다 */
  const kg0 = ctx.user().kakaoGuest;
  const lockWord = kg0 ? '번호 연결 후' : '로그인 후';
  const has = u.loggedIn && !!nv213;

  const passes = (ctx.state.passes || []).reduce((n, x) => n + (x && x.status === 'active' && Number(x.remaining) > 0 ? Number(x.remaining) : 0), 0);
  const points = Number(ctx.state.points) || 0;
  const wPass = u.loggedIn ? `${passes}<small> 회</small>` : lockWord;
  const wPoints = u.loggedIn ? `${won(points)}<small> P</small>` : lockWord;
  const wEval = u.loggedIn ? (ctx.state.evalUsed ? '사용 완료' : '사용 가능') : lockWord;
  /* v174 — 실제 있는 선생님 id만 센다(찜 목록·개수 불일치 방지). 로그아웃·계정 전환 시 이전 찜은 지워진다. */
  /* v182 — 프로필 심사 중(예시 자리) 선생님은 찜 대상이 아니므로 개수에서 뺀다 */
  const favCount = [...ctx.state.favs].filter((id) => PARTNERS.some((p) => p.id === id && !isPartnerReviewing(p))).length;
  const bkCount = (ctx.state.bookings || []).filter((b) => b && b.status !== 'canceled').length;
  const payCount = (ctx.state.bookings || []).filter((b) => b && (b.paymentStatus === 'paid' || Number(b.amount) > 0)).length;
  /* v174 — 게스트에게는 이 기기에 남은 자가 측정값을 보여주지 않는다 */
  const toolsText = u.loggedIn
    ? [ctx.state.tools.fall ? `낙상 위험 ${ctx.state.tools.fall}` : '', ctx.state.tools.chair ? `의자 일어나기 ${ctx.state.tools.chair}` : ''].filter(Boolean).join(' · ')
    : lockWord;

  const nextCard = has
    ? `<div class="next-card">
        <p class="eyebrow">다음 방문</p>
        <h3>${ctx.dateLabelIso(r.dateIso)} ${r.time}<br>${ctx.teacherSubject(p)} 방문해요</h3>
        <p>${plan.name} · ${esc(r.addr)}</p>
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
        <button class="btn" type="button" data-act="book">${ctx.hasBookable() ? '무료 평가 요청하기' : '상담으로 먼저 문의하기'}</button>
      </div>`;

  const kg = u.kakaoGuest;
  const profile = u.loggedIn
    ? `<div class="profile">
        <div class="row1">
          <span class="avatar">${icon('user', { size: 28, stroke: 2 })}</span>
          <div><h2>${esc(u.name)}</h2><p>${u.masked} · ${u.kakao ? '카카오 로그인됨' : '로그인됨'}${u.admin ? ' · 관리자' : ''}${u.teacher ? ' · 선생님' : ''}</p></div>
          <button class="btn line" type="button" data-act="account" style="margin-left:auto;width:auto;padding:0 14px;min-height:48px;font-size:.9375rem;font-weight:600;white-space:nowrap">내 정보</button>
        </div>
        <div class="wallet">
          <button type="button" data-act="passes" style="background:none;text-align:left"><span>남은 이용권</span><b>${wPass}</b></button>
          <button type="button" data-act="points" style="background:none;text-align:left"><span>포인트</span><b>${wPoints}</b></button>
          <div><span>무료 평가</span><b>${wEval}</b></div>
        </div>
      </div>`
    : (kg ? `<div class="profile" id="myKakaoPending">
        <div class="row1">
          <span class="avatar">${icon('user', { size: 28, stroke: 2 })}</span>
          <div><h2>${esc(kg.nickname || '카카오')}</h2><p>카카오 로그인됨 · 휴대폰 번호 미연결</p></div>
          <button class="btn line" type="button" data-act="kakaoLink" style="margin-left:auto;width:auto;padding:0 14px;min-height:48px;font-size:.9375rem;font-weight:600;white-space:nowrap">번호 연결</button>
        </div>
        <p class="notice" style="margin-top:12px">카카오 로그인됨 · 예약할 때 번호 인증 한 번만 하면 되고, 번호를 연결하면 이용권·포인트·기록을 볼 수 있어요</p>
      </div>` : `<div class="profile">
        <div class="row1">
          <span class="avatar">${icon('user', { size: 28, stroke: 2 })}</span>
          <div><h2>게스트</h2><p>로그인 전이에요</p></div>
          <button class="btn line" type="button" data-act="login" style="margin-left:auto;width:auto;padding:0 14px;min-height:48px;font-size:.9375rem;font-weight:600;white-space:nowrap">로그인</button>
        </div>
        <p class="notice" style="margin-top:12px">로그인하면 남은 이용권·포인트·무료 평가 상태와 예약·기록을 이어서 볼 수 있어요. 예약은 마지막 단계에서 본인확인(1회) 후 요청돼요.</p>
      </div>`);

  return `
  <div class="topbar">
    <span class="ttl">마이</span>
    <div class="spacer"></div>
    <button class="iconbtn" type="button" data-act="notifs" aria-label="알림함">${icon('bell', { size: 23, stroke: 2 })}</button>
  </div>

  ${profile}
  ${nextCard}

  <div class="pad" style="padding-top:2px">
    <p class="menu-head">내 재활</p>
    ${!u.loggedIn ? `<div class="locked-card" id="myGuestLock">
      <span class="lock-ic">${icon('lock', { size: 24, stroke: 2 })}</span>
      <h4>${kg ? '휴대폰 번호를 연결하면 내 재활 메뉴가 열려요' : '로그인하면 내 재활 메뉴가 열려요'}</h4>
      <p>예약 내역·결제 내역·이용권·가족 기록 공유·주소·쿠폰함·내 카드는 ${kg ? '번호를 연결하면' : '로그인하면'} 한곳에서 볼 수 있어요. 재활 기록 안내와 찜한 선생님은 ${kg ? '번호 연결 전에도' : '로그인 전에도'} 볼 수 있어요.</p>
      <div class="lk-btns">
        <button class="btn soft" type="button" data-act="${kg ? 'kakaoLink' : 'login'}">${kg ? '번호 연결하기' : '로그인하기'}</button>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:8px">
          <button class="btn line" type="button" data-act="favs">찜한 선생님</button>
          <button class="btn line" type="button" data-act="records">재활 기록 보기</button>
        </div>
      </div>
    </div>` : `<div class="menu-card menu">
      <button type="button" data-act="chat"><span class="mic">${icon('chat', { size: 20, stroke: 2 })}</span>선생님 채팅<span class="val">${ctx.chatOpen() ? '열림' : '예약 확정 후 열림'}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="bookings"><span class="mic">${icon('calendar', { size: 20, stroke: 2 })}</span>예약 내역<span class="val">${bkCount ? `${bkCount}건` : ''}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="payments"><span class="mic">${icon('card', { size: 20, stroke: 2 })}</span>결제 내역 · 영수증<span class="val">${payCount ? `${payCount}건` : ''}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="favs"><span class="mic">${icon('heart', { size: 20, stroke: 2 })}</span>찜한 선생님<span class="val">${favCount ? `${favCount}명` : ''}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="records"><span class="mic">${icon('activity', { size: 20, stroke: 2 })}</span>재활 기록 보기<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="share"><span class="mic">${icon('users', { size: 20, stroke: 2 })}</span>가족과 기록 공유<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="tools"><span class="mic">${icon('activity', { size: 20, stroke: 2 })}</span>자가 측정 기록<span class="val">${toolsText}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="addresses"><span class="mic">${icon('pin', { size: 20, stroke: 2 })}</span>내 주소 관리<span class="val">${((ctx.state.profile && ctx.state.profile.addr) ? '기본 주소 있음' : '')}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="coupons"><span class="mic">${icon('ticket', { size: 20, stroke: 2 })}</span>쿠폰함<span class="val">${((ctx.state.coupons || []).filter((c) => c && !c.used).length ? `${(ctx.state.coupons || []).filter((c) => c && !c.used).length}장` : '')}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="cards"><span class="mic">${icon('card', { size: 20, stroke: 2 })}</span>내 카드 (끝 4자리)<span class="val">${((ctx.state.cards || []).length ? `${ctx.state.cards.length}장` : '')}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="consent"><span class="mic">${icon('doc', { size: 20, stroke: 2 })}</span>방문 전 전자 동의서<span class="val">${ctx.state.consentSheet && ctx.state.consentSheet.at ? '확인 완료' : '확인 전'}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="callbacks"><span class="mic">${icon('phone', { size: 20, stroke: 2 })}</span>전화 문의 남기기<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
    </div>`}

    <p class="menu-head">설정</p>
    <div class="menu-card menu">
      <div style="display:flex;align-items:center;gap:12px;padding:10px 0;border-bottom:1px solid var(--line2);min-height:58px;flex-wrap:wrap">
        <span class="mic">${icon('type', { size: 20, stroke: 2 })}</span>
        <span style="font-size:0.9375rem;font-weight:600;color:var(--navy);letter-spacing:-.01em">글자 크기</span>
        <span class="seg" id="fsSeg" role="group" aria-label="글자 크기">
          ${FONT_SCALES.map((f) => `<button type="button" data-fs="${f.id}" aria-pressed="${cur === f.id}">${f.label}</button>`).join('')}
        </span>
        ${cur !== 'sm' ? '<button class="fs-reset" type="button" data-fs="sm" aria-label="글자 크기를 기본으로 되돌리기">기본으로</button>' : ''}
      </div>
      <button type="button" data-act="notiset"><span class="mic">${icon('bell', { size: 20, stroke: 2 })}</span>알림 설정<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="policy"><span class="mic">${icon('file', { size: 20, stroke: 2 })}</span>취소·환불 정책<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
    </div>
    <details class="menu-more" id="myMoreMenu" style="margin-top:9px">
      <summary>공지사항 · 약관 · 사업자 정보</summary>
      <div class="menu-card menu">
        <button type="button" data-act="notices"><span class="mic">${icon('megaphone', { size: 20, stroke: 2 })}</span>공지사항<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
        <button type="button" data-act="terms"><span class="mic">${icon('doc', { size: 20, stroke: 2 })}</span>이용약관 · 정책<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
        <button type="button" data-act="biz"><span class="mic">${icon('info', { size: 20, stroke: 2 })}</span>사업자 정보<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      </div>
    </details>

    <p class="menu-head">도움말</p>
    <div class="menu-card menu">
      <button type="button" data-act="guide"><span class="mic">${icon('file', { size: 20, stroke: 2 })}</span>이용 안내<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="tutorial"><span class="mic">${icon('help', { size: 20, stroke: 2 })}</span>처음 안내 다시 보기<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="notifpreview"><span class="mic">${icon('bell', { size: 20, stroke: 2 })}</span>알림 문구 미리보기<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      <button type="button" data-act="safety"><span class="mic">${icon('shield', { size: 20, stroke: 2 })}</span>긴급 연락 · 안전 안내<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
    </div>

    <p class="menu-head">선생님이신가요?</p>
    <div class="menu-card menu">
      <button type="button" data-act="apply"><span class="mic">${icon('user-plus', { size: 20, stroke: 2 })}</span>똑똑쌤 선생님 지원하기<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      ${u.admin ? `<a href="ops.html#screen=admin" class="ops-link" data-ops="admin"><span class="mic">${icon('shield', { size: 20, stroke: 2 })}</span>운영 콘솔로 가기<span class="val">관리자</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></a>` : ''}
      ${u.teacher ? `<a href="ops.html#screen=tp-home" class="ops-link" data-ops="teacher-home"><span class="mic">${icon('verified', { size: 20, stroke: 2 })}</span>선생님 홈으로 가기<span class="val">선생님</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></a>` : ''}
      ${!u.admin && !u.teacher ? `<a href="ops.html" class="ops-link" data-ops="teacher"><span class="mic">${icon('badge-check', { size: 20, stroke: 2 })}</span>선생님 로그인 · 업무 화면<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></a>` : ''}
    </div>

    <p class="menu-head">도움이 필요하세요?</p>
    <div class="contact-row">
      <a class="contact kakao" href="${BRAND.kakaoUrl}" target="_blank" rel="noopener">${icon('chat', { size: 20, stroke: 2 })}카카오로 문의</a>
      <button class="contact ask" type="button" data-act="ask">${icon('file', { size: 20, stroke: 2 })}문의 남기기</button>
    </div>
    <p class="notice" style="margin-top:16px;text-align:center">전화 상담은 운영하지 않아요. 문의를 남기시면 대표님이 확인 후 전화드립니다.<br>긴급 연락·고객센터 <a class="tel-link" href="tel:031-919-8577">031-919-8577</a></p>

    <div class="legal">
      <p><b>똑똑쌤</b> 문의는 카카오 채널 또는 상담 탭 문의 남기기 · 고객센터 <a class="tel-link" href="tel:031-919-8577">031-919-8577</a></p>
      <p>똑똑쌤은 의료기관이 아니며, 진단·치료를 대신하지 않습니다.</p>
      <p class="biz-line">똑똑쌤 · 대표 ${BRAND.biz.ceo} · 사업자등록번호 ${BRAND.biz.regNo} · 통신판매업 신고 ${BRAND.biz.mailOrder} · ${BRAND.biz.addr}</p>
      <p>선생님 프로필은 면허·경력 검증이 끝나면 실제 정보로 표시돼요.</p>
    </div>
    <!-- v186 — 마이 화면 하단 작은 버전 표기(meta app-version 에서 자동 갱신) -->
    <p class="app-ver" id="myAppVer" data-app-ver>${esc(appVersion())}</p>
  </div>`;
}

export function mount(host, ctx) {
  host.addEventListener('click', (e) => {
    const fsBtn = e.target.closest('[data-fs]');
    if (fsBtn) {
      const v = ctx.setFontScale(fsBtn.dataset.fs);
      host.querySelectorAll('#fsSeg button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.fs === v)));
      const label = (FONT_SCALES.find((f) => f.id === v) || FONT_SCALES[0]).label;
      /* v206 — 토스트를 짧게: 아주 크게에서 로그인·상담 버튼을 가리지 않고 한 줄에 들어오게 */
      const josa = (label.charCodeAt(label.length - 1) - 0xAC00) % 28 ? '으로' : '로';
      ctx.toast(`글자 크기를 '${label}'${josa} 바꿨어요`);
      ctx.rerender();
      return;
    }
    const b = e.target.closest('[data-act]');
    if (!b) return;
    const a = b.dataset.act;
    if (a === 'notifs' || a === 'noti') ctx.sheets.openNotifs(ctx);
    else if (a === 'notices') ctx.sheets.openNotices(ctx);
    else if (a === 'book') {
      ctx.bookOrConsult('eval');
    } else if (a === 'chat') {
      if (ctx.chatOpen()) ctx.go('chat', { push: true });
      else ctx.sheets.openLockedChat(ctx);
    } else if (a === 'bookings') { ctx.state.manageTab = 'schedule'; ctx.state._manageSegKeep = true; ctx.save(); ctx.go('records'); }
    else if (a === 'payments') ctx.sheets.openPayments(ctx);
    else if (a === 'passes') ctx.sheets.openPasses(ctx);
    else if (a === 'points') ctx.sheets.openPoints(ctx);
    else if (a === 'favs') { ctx.state.homeRegion = 'all'; ctx.state._findFavKeep = true; ctx.state.find = Object.assign({}, ctx.state.find, { cond: '전체', region: 'all', gender: '전체', career: '전체', day: '전체', time: '전체', q: '', favOnly: true, showAll: false }); ctx.save(); ctx.go('find'); }
    else if (a === 'records') { ctx.state.manageTab = 'logs'; ctx.state._manageSegKeep = true; ctx.save(); ctx.go('records'); }
    else if (a === 'share') ctx.sheets.openReport(ctx);
    else if (a === 'tools') ctx.sheets.openTools(ctx);
    else if (a === 'addresses') ctx.sheets.openAddresses(ctx);
    else if (a === 'coupons') ctx.sheets.openCoupons(ctx);
    else if (a === 'cards') ctx.sheets.openCards(ctx);
    else if (a === 'consent') ctx.sheets.openConsentSheet(ctx);
    else if (a === 'callbacks') ctx.sheets.openCallback(ctx);
    else if (a === 'tutorial') ctx.openTutorial();
    else if (a === 'notifpreview') ctx.sheets.openNotifPreview(ctx);
    else if (a === 'login') ctx.openAuth(ctx.user().kakaoGuest ? { intent: 'login', mode: 'phone', purpose: 'link' } : { intent: 'login' });
    else if (a === 'kakaoLink') ctx.openAuth({ intent: 'login', mode: 'phone', purpose: 'link' });
    else if (a === 'account') ctx.sheets.openAccount(ctx);
    else if (a === 'sync') ctx.syncMine(true);
    else if (a === 'notiset') ctx.sheets.openNotiSet(ctx);
    else if (a === 'policy') ctx.sheets.openPolicy(ctx);
    else if (a === 'terms') ctx.sheets.openTerms(ctx);
    else if (a === 'biz') ctx.sheets.openBiz(ctx);
    else if (a === 'guide') ctx.sheets.openGuide(ctx);
    else if (a === 'safety') ctx.sheets.openSafety(ctx);
    else if (a === 'apply') ctx.sheets.openApply(ctx);
    else if (a === 'ask') ctx.go('consult', { anchor: 'inquiry' });
    else if (a === 'manage') ctx.sheets.openManage(ctx);
  });
}
