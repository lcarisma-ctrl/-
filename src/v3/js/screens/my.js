import { icon } from '../icons.js';
import { BRAND, PARTNERS, PLANS, won, GUEST_POLICY, COMPARE_ROWS, isPartnerReviewing, FREE_EVAL_SENTENCE, supplyState, SUPPLY_STATE } from '../data.js';
import { loadReviews } from '../core/live.js';
import { reviewCardHtml } from './home.js';
import * as store from '../core/store.js';
import * as auth from '../core/auth.js';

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

/* v239 — 서버가 발급한 관리자 토큰(OTP·카카오 로그인 응답의 admin_token)이 있고,
   지금 로그인한 번호와 같은 번호일 때만 '모드 전환' 밴드를 노출한다(일반 고객·게스트 비노출). */
export function serverAdmin239() {
  try {
    const s = auth.currentSession();
    if (!s || s.admin !== true) return false;
    const a = auth.adminSession();
    if (!a || !a.token) return false;
    const p = auth.normPhone(s.phone || '');
    const ap = auth.normPhone(a.phone || '');
    return !!p && ap === p;
  } catch (_) { return false; }
}

export function html(ctx) {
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

  /* v240 — 마이 하단 중복 블록(#myMore227 · 더 알아보기 · FAQ 13개 · 병원 비교 · 도움이 필요하세요?)은 제거됐다 */
  const moreOpen227 = false;
  const bookable227 = ctx.hasBookable();
  const reviews227 = [];

  const nextCard = has
    ? `<div class="next-card ff240-band ff240-next">
        <p class="eyebrow">다음 방문</p>
        <h3>${ctx.dateLabelIso(r.dateIso)} ${r.time}<br>${ctx.teacherSubject(p)} 방문해요</h3>
        <p>${plan.name} · ${esc(r.addr)}</p>
        <p style="margin-top:-6px"><span class="status-pill status-pill--${r.status === 'confirmed' ? 'confirmed' : 'requested'}" data-status-pill="${r.status}"><i></i>${STATUS_KO[r.status] || st.label}</span></p>
        <div class="btns">
          <button class="btn soft" type="button" data-act="chat">${icon(ctx.chatOpen() ? 'chat' : 'lock', { size: 17, stroke: 2 })}선생님 상담</button>
          <button class="btn line" type="button" data-act="manage">일정 변경·취소</button>
        </div>
        ${u.loggedIn
    ? '<button class="btn line" type="button" data-act="sync" style="margin-top:8px;width:100%">예약 상태 새로고침</button>'
    : '<button class="btn line" type="button" data-act="login" style="margin-top:8px;width:100%">로그인하고 확정 상태 받기</button>'}
      </div>`
    : '';

  const kg = u.kakaoGuest;
  const adminMode239 = u.loggedIn && serverAdmin239();
  const roleBand239 = adminMode239 ? `<section class="my-role239" id="myRoleSwitch239" aria-label="모드 전환">
    <div class="my-role239-top">
      <p class="my-role239-ttl">모드 전환</p>
      <p class="my-role239-sub">관리자 권한으로 로그인됐어요 · 세 화면을 오갈 수 있어요</p>
    </div>
    <div class="my-role239-seg" role="tablist" aria-label="환자·선생님·관리자 모드 전환">
      <button class="my-role239-btn is-on" type="button" role="tab" aria-selected="true" data-role239="patient" id="role239Patient" aria-label="환자 모드(현재)">${icon('user', { size: 17, stroke: 2 })}<span>환자</span></button>
      <a class="my-role239-btn" role="tab" aria-selected="false" data-role239="teacher" id="role239Teacher" href="ops.html#screen=tp-home" aria-label="선생님 모드로 이동">${icon('verified', { size: 17, stroke: 2 })}<span>선생님</span></a>
      <a class="my-role239-btn" role="tab" aria-selected="false" data-role239="admin" id="role239Admin" href="ops.html#screen=admin" aria-label="관리자 모드로 이동">${icon('shield', { size: 17, stroke: 2 })}<span>관리자</span></a>
    </div>
  </section>` : '';
  const profile = u.loggedIn
    ? `<div class="profile">
        <div class="row1">
          <span class="avatar">${icon('user', { size: 28, stroke: 2 })}</span>
          <div><h2>${esc(u.name)}</h2><p>${u.masked}${u.admin ? ' · 관리자' : (u.teacher ? ' · 선생님' : ` · ${u.kakao ? '카카오 로그인됨' : '로그인됨'}`)}</p></div>
          <button class="btn line" type="button" data-act="account" style="margin-left:auto;width:auto;padding:0 14px;min-height:48px;font-size: var(--fs-15);font-weight:600;white-space:nowrap">내 정보</button>
        </div>
        <div class="wallet">
          <button type="button" data-act="passes" style="background:none;text-align:left"><span>남은 이용권</span><b>${wPass}</b></button>
          <button type="button" data-act="points" style="background:none;text-align:left"><span>포인트</span><b>${wPoints}</b></button>
          <div><span>무료 평가 쿠폰</span><b>${wEval}</b></div>
        </div>
      </div>`
    : (kg ? `<div class="profile" id="myKakaoPending">
        <div class="row1">
          <span class="avatar">${icon('user', { size: 28, stroke: 2 })}</span>
          <div><h2>${esc(kg.nickname || '카카오')}</h2><p>카카오 로그인됨 · 휴대폰 번호 미연결</p></div>
          <button class="btn line" type="button" data-act="kakaoLink" style="margin-left:auto;width:auto;padding:0 14px;min-height:48px;font-size: var(--fs-15);font-weight:600;white-space:nowrap">번호 연결</button>
        </div>
        <p class="notice" style="margin-top:12px">카카오 로그인됨 · 예약할 때 번호 인증 한 번만 하면 되고, 번호를 연결하면 이용권·포인트·기록을 볼 수 있어요</p>
      </div>` : `<div class="profile">
        <div class="row1">
          <span class="avatar">${icon('user', { size: 28, stroke: 2 })}</span>
          <div><h2>로그인 전</h2><p>로그인하면 내 재활 메뉴가 열려요</p></div>
          <button class="btn line" type="button" data-act="login" style="margin-left:auto;width:auto;padding:0 14px;min-height:48px;font-size: var(--fs-15);font-weight:600;white-space:nowrap">로그인</button>
        </div>
        <p class="notice" style="margin-top:12px">로그인하면 남은 이용권·포인트·무료 평가 쿠폰 상태와 예약·기록을 이어서 볼 수 있어요. 예약은 마지막 단계에서 본인확인(1회) 후 요청돼요.</p>
      </div>`);

  /* v242 — 뮤즈 P0-5: 마이 게스트/빈 상태에도 무료 평가 쿠폰 안내 + 다음 행동 1개를 둔다(화면 절반이 비어 보이지 않게)
     v246 — S0(승인 선생님 0명)에서는 지금 할 수 없는 '선생님 고르기' 대신 '선생님 목록 보기'로 문구를 맞춘다 */
  const myIsS0 = supplyState() === SUPPLY_STATE.S0;
  const guestEvalCard = !u.loggedIn ? `
  <section class="my-eval242 ff240-band" id="myEvalCoupon242" aria-label="무료 평가 쿠폰 안내">
    <p class="eyebrow">무료 평가 쿠폰</p>
    <h3>${myIsS0 ? '선생님이 합류하면 무료 평가로 시작해요' : '무료로 첫 평가부터 시작해 보세요'}</h3>
    <p>${FREE_EVAL_SENTENCE} 휴대폰 번호 기준 1회예요.</p>
    <button class="btn soft" type="button" data-act="findStart242" id="myEvalFind242">${myIsS0 ? '선생님 목록 보기' : '선생님 고르고 시작하기'}</button>
  </section>` : '';

  return `
  <div class="topbar">
    <h1 class="ttl">마이</h1>
    <div class="spacer"></div>
    <button class="iconbtn chat-hdr231" type="button" data-act="chatTop" aria-label="상담">${icon('chat', { size: 23, stroke: 2 })}</button>
    <button class="iconbtn" type="button" data-act="notifs" aria-label="알림함">${icon('bell', { size: 23, stroke: 2 })}</button>
    <button class="iconbtn" type="button" data-act="settings" id="mySettingsBtn238" aria-label="설정">${icon('settings', { size: 23, stroke: 2 })}</button>
  </div>

  ${profile}
  ${guestEvalCard}
  ${roleBand239}
  ${nextCard}

  <!-- v240 풀프레임 — 그룹 둥근 박스를 걷어내고 전부 풀폭 흰 밴드 + 1px #ECEEF1 헤어라인 + 8px #F2F4F6 섹션 디바이더 -->
  <div class="my-groups" id="myGroups240">

    <section class="my-group ff240-band ff240-mygroup" aria-labelledby="myGH240rehab">
      <h3 class="menu-head my-gh240" id="myGH240rehab">내 재활</h3>
      ${!u.loggedIn ? `<div class="menu-card menu my-rows240" id="myGuestLock">
        <button type="button" data-act="${kg ? 'kakaoLink' : 'login'}"><span class="mic">${icon('lock', { size: 20, stroke: 2 })}</span>예약 내역<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
        <button type="button" data-act="${kg ? 'kakaoLink' : 'login'}"><span class="mic">${icon('lock', { size: 20, stroke: 2 })}</span>이용권 · 포인트<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
        <button type="button" data-act="${kg ? 'kakaoLink' : 'login'}"><span class="mic">${icon('lock', { size: 20, stroke: 2 })}</span>기록 · 보호자 리포트<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      </div>` : `<div class="menu-card menu my-rows240">
        <button type="button" data-act="chat"><span class="mic">${icon('chat', { size: 20, stroke: 2 })}</span>선생님 상담<span class="val">${ctx.chatOpen() ? '열림' : '예약 확정 후 열림'}</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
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
        <button type="button" data-act="callbacks"><span class="mic">${icon('phone', { size: 20, stroke: 2 })}</span>전화로 답변받기<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      </div>`}
    </section>

    <section class="my-group ff240-band ff240-mygroup" aria-labelledby="myGH240set">
      <h3 class="menu-head my-gh240" id="myGH240set">설정</h3>
      <div class="menu-card menu my-rows240">
        <button type="button" data-act="notiset"><span class="mic">${icon('bell', { size: 20, stroke: 2 })}</span>알림 설정<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
        <button type="button" data-act="policy"><span class="mic">${icon('file', { size: 20, stroke: 2 })}</span>취소·환불 정책<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      </div>
    </section>

    <section class="my-group ff240-band ff240-mygroup my-group-more240" aria-labelledby="myGH240more">
      <details class="menu-more my-more240" id="myMoreMenu">
        <summary id="myGH240more">공지사항 · 약관 · 사업자 정보</summary>
        <div class="menu-card menu my-rows240">
          <button type="button" data-act="notices"><span class="mic">${icon('megaphone', { size: 20, stroke: 2 })}</span>공지사항<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
          <button type="button" data-act="terms"><span class="mic">${icon('doc', { size: 20, stroke: 2 })}</span>이용약관 · 정책<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
          <button type="button" data-act="biz"><span class="mic">${icon('info', { size: 20, stroke: 2 })}</span>사업자 정보<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
        </div>
      </details>
    </section>

    <section class="my-group ff240-band ff240-mygroup" aria-labelledby="myGH240help">
      <h3 class="menu-head my-gh240" id="myGH240help">도움말</h3>
      <div class="menu-card menu my-rows240">
        <button type="button" data-act="guide"><span class="mic">${icon('file', { size: 20, stroke: 2 })}</span>이용 안내<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
        <button type="button" data-act="tutorial"><span class="mic">${icon('help', { size: 20, stroke: 2 })}</span>처음 안내 다시 보기<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
        <button type="button" data-act="safety"><span class="mic">${icon('shield', { size: 20, stroke: 2 })}</span>긴급 연락 · 안전 안내<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
      </div>
    </section>

    <section class="my-group ff240-band ff240-mygroup" aria-labelledby="myGH240teacher">
      <h3 class="menu-head my-gh240" id="myGH240teacher">선생님이신가요?</h3>
      <div class="menu-card menu my-rows240">
        <button type="button" data-act="apply"><span class="mic">${icon('user-plus', { size: 20, stroke: 2 })}</span>똑똑쌤 선생님 지원하기<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></button>
        ${!adminMode239 && u.admin ? `<a href="ops.html#screen=admin" class="ops-link" data-ops="admin"><span class="mic">${icon('shield', { size: 20, stroke: 2 })}</span>운영 콘솔로 가기<span class="val">관리자</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></a>` : ''}
        ${!adminMode239 && u.teacher ? `<a href="ops.html#screen=tp-home" class="ops-link" data-ops="teacher-home"><span class="mic">${icon('verified', { size: 20, stroke: 2 })}</span>선생님 홈으로 가기<span class="val">선생님</span><span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></a>` : ''}
        ${!adminMode239 && !u.admin && !u.teacher ? `<a href="ops.html" class="ops-link" data-ops="teacher"><span class="mic">${icon('badge-check', { size: 20, stroke: 2 })}</span>선생님 로그인 · 업무 화면<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></a>` : ''}
      </div>
    </section>

  </div>

  <!-- v240 — 마이는 법정 고지 + 버전에서 깔끔하게 끝난다(중복 더 알아보기·FAQ·병원 비교·상담 버튼 0) -->
  <div class="my-legal240" id="myLegal240">
    <div class="legal">
      <p><b>똑똑쌤</b> 문의는 카카오 채널이나 상담팀 대화방에서 남겨 주세요 · 긴급·안전 문의 고객센터 <a class="tel-link" href="tel:031-919-8577">031-919-8577</a></p>
      <p>똑똑쌤은 의료기관이 아니며, 진단·치료를 대신하지 않습니다.</p>
      <p class="biz-line">똑똑쌤 · 대표 ${BRAND.biz.ceo} · 사업자등록번호 ${BRAND.biz.regNo} · 통신판매업 신고 ${BRAND.biz.mailOrder} · ${BRAND.biz.addr}</p>
      <p>선생님 프로필은 면허·경력 검증이 끝나면 실제 정보로 표시돼요.</p>
    </div>
    <p class="my-ver240" id="myVer240">똑똑쌤 ${esc(appVersion())}</p>
  </div>`;
}

export function mount(host, ctx) {
  host.addEventListener('click', (e) => {
    /* v239 — 모드 전환 밴드: 환자는 현재 화면 안내, 선생님·관리자는 ops.html 해시 링크로 이동 */
    const rs = e.target.closest ? e.target.closest('[data-role239]') : null;
    if (rs) {
      if (rs.dataset.role239 === 'patient') {
        e.preventDefault();
        try { if (ctx.toast) ctx.toast('지금 환자 화면이에요'); } catch (_) {}
      }
      return;
    }
    const b = e.target.closest('[data-act]');
    if (!b) return;
    const a = b.dataset.act;
    if (a === 'settings') ctx.go('settings', { push: true });
    else if (a === 'findStart242') ctx.go('find');
    else if (a === 'notifs' || a === 'noti') ctx.sheets.openNotifs(ctx);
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
    else if (a === 'ask') {
      /* v228 — UX-04: 마이의 '상담 신청하기'는 상담팀 방 + 상담 폼으로 직행 */
      ctx.state.consult = Object.assign({}, ctx.state.consult, { _formOpen211: true });
      ctx.state._consultKeepForm = true;
      ctx.go('consult', { anchor: 'inquiry' });
    }
    else if (a === 'manage') ctx.sheets.openManage(ctx);
    else if (a === 'tool') { if (b.dataset.kind === 'fall') ctx.sheets.openFallCheck(ctx); else ctx.sheets.openChairCheck(ctx); }
    else if (a === 'gofaq') {
      /* v228 — UX-04: "상담팀 대화방 Q&A 전체 보기"는 채팅 화면 FAQ가 열린 상태로 진입 */
      ctx.state._consultFaqOpen228 = true;
      ctx.go('consult', { anchor: 'faq' });
    }
  });
}
