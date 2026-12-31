import { icon } from '../icons.js';
import { trustItems, PARTNERS, PLANS, CONDS, supplyState, SUPPLY_STATE, realPartners, isPartnerBookable, consultTypeForPlan } from '../data.js';
import * as store from '../core/store.js';
import { gateSkipped } from '../core/gate.js';

export const title = '똑똑쌤 — 병원 밖에서도, 재활은 계속되어야 하니까요';

/* v244 — 홈 A안 (풀블리드 사진 히어로 · 에어비앤비 감성)
   · 상단: 사진이 화면 맨 위 가장자리까지 꽉 차는 풀블리드 히어로(약 54% 높이) + 투명 헤더(흰 로고·지역 글래스 필·알림/상담)
     사진 아래쪽 다크 스크림 위에 2줄 헤드라인("우리 집으로 오는 / 1:1 재활") + 무료 평가 쿠폰 글래스 필 1개
   · 하단: 흰 둥근 오버랩 시트(margin-top -24 · 위 모서리 라운드) — "어떤 재활이 필요하신가요?" · 분야 칩 가로 스크롤 6
     → 단 하나의 Toss 블루 메인 버튼 "선생님 선택하기 →"(#/find) → 정직한 상태 카드 1줄(S0 모집 중 / S1+ 실제 인원)
   · v243 미니멀 원칙 유지: 딥네이비 요금 블록·법적 고지/사업자 푸터 없음(요금표 → ＋ 시트 '이용 요금 보기' · 사업자 정보 → 마이)
   · v245 — 최하단 상담·지원 링크 줄 제거: 상담은 상단 헤더 상담 아이콘·＋ 시트·마이,
     선생님 지원은 찾기 모집 링크·마이에 이미 있다. 홈은 시트(신뢰 칩) → (비로그인) 로그인 스트립에서 깔끔하게 끝난다
   · v246 — CTA 상태별 규칙(뮤즈 id 911) 반영:
     · S0(모집 중): 주 버튼 "오픈 알림 받기"(합류 소식 시트) · 보조 버튼 "먼저 상담하기"(상담팀 방+폼) · 배지 "선생님이 합류하면 처음 결제할 때 무료 평가 쿠폰이 적용돼요"
     · 예약이 열리면(S1+): 주 버튼 "선생님 고르고 시작하기"(찾기) · 배지 "처음 결제할 때 무료 평가 쿠폰이 적용돼요"
   · 시안(concept-a)의 가짜 숫자(예약 가능 42명 · 리뷰 2,410개)는 넣지 않는다 — 모든 숫자는 실제 승인 선생님에서만 파생 */
function gateShowing(ctx) {
  try {
    if (document.documentElement.classList.contains('gate-open')) return true;
    /* v229 — gate-skip(첫 페인트부터 게이트 숨김)이면 maybeShowGate 전 첫 렌더에서도 게이트가 없는 것으로 본다 */
    if (document.documentElement.classList.contains('gate-skip')) return false;
    const g = document.getElementById('entryGate');
    if (g && !g.hidden) return true;
    if (ctx && ctx.user && ctx.user().loggedIn) return false;
    return !gateSkipped();
  } catch (_) { return false; }
}
function esc(s) { return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;'); }
export function reviewCardHtml(r) {
  return `<div class="review-card" data-review-id="${esc(r.id || '')}">`
    + `<div class="rc-top"><span class="rc-stars">별점 ${Number(r.stars) || 0} / 5</span><span class="rc-who">${esc(r.maskedName || '방문 완료 고객')}${r.teacherName ? ` · ${esc(r.teacherName)}` : ''}</span></div>`
    + `<p>${esc(r.text || '')}</p>`
    + ((r.tags && r.tags.length) ? `<div class="tags">${r.tags.map((t) => `<span class="tag">${esc(t)}</span>`).join('')}</div>` : '')
    + '</div>';
}

export function html(ctx) {
  const u = ctx.user();
  /* v213 — 다음 방문 단일 소스: 기록·마이·알림함과 같은 원장(store.nextVisit213)에서 파생 · 과거·경과 건 제외 */
  const nv213 = u.loggedIn ? store.nextVisit213(ctx.state) : null;
  const r = nv213 || ctx.state.reservation;
  /* v173 — 예약(주소 포함)은 로그인한 계정의 홈에만 보여준다 */
  const hasNext = !!nv213;
  const nextP = hasNext ? (PARTNERS.find((x) => x.id === r.partnerId) || PARTNERS[0]) : null;
  const nextPlan = hasNext ? ((PLANS.find((x) => x.id === r.planId) || PLANS[0]).name) : '';

  const bookable = ctx.hasBookable();
  const realCount = realPartners().length;
  const bookableCount = realPartners().filter(isPartnerBookable).length;
  /* v231 → v244 — S0(승인 선생님 0명)는 홈 히어로가 아니라 하얀 시트 안 '정직한 상태 카드' 1줄로 알린다 */
  const isS0 = supplyState() === SUPPLY_STATE.S0;

  /* v244 — 정직한 상태 카드 1줄: 시안의 가짜 숫자 대신 실제 승인 선생님에서만 파생 */
  let statusCard;
  if (isS0) {
    /* v246 — CTA 상태별 규칙(뮤즈 id 911): S0 홈은 주 버튼 '오픈 알림 받기' + 보조 버튼 '먼저 상담하기' 두 개.
       상태 카드는 버튼을 걷어내고 한 줄 캡션(호박 점 + 현황)으로 줄여 홈이 한 화면에 그대로 들어오게 한다 */
    statusCard = `<p class="home-status246" id="homeStatus244" role="note" aria-label="선생님 합류 현황"><span class="status246-dot" aria-hidden="true"></span><span id="homeStatusTxt244">면허·경력 확인 중인 선생님 모집 중</span></p>`;
  } else {
    const sTxt = bookableCount >= 1
      ? `지금 예약할 수 있는 선생님 ${bookableCount}명`
      : `확인을 마친 선생님 ${realCount}명 · 예약 준비 중`;
    statusCard = `<button class="status244 is-link" id="homeStatus244" type="button" data-act="pick" aria-label="${esc(sTxt)} · 선생님 찾기로 이동">
      <span class="status244-dot" aria-hidden="true"></span>
      <span class="status244-txt" id="homeStatusTxt244">${esc(sTxt)}</span>
      ${icon('chev-right', { size: 18, stroke: 2 })}
    </button>`;
  }

  /* v244 — 신뢰 칩 3개(면허 · 보험 · 환불): 시트 아래 조용한 한 줄. 합류 인원은 상태 카드가 맡는다 */
  const trust = trustItems().map((t) => `<span class="trust-chip214" role="listitem" title="${esc(t.title)} — ${esc(t.sub)}" aria-label="${esc(t.title)} — ${esc(t.sub)}">${icon(t.icon, { size: 13, stroke: 2 })}${esc(t.chip || t.title)}</span>`).join('');

  /* v244 — 분야 칩 6개(가로 스크롤 · CONDS 순서). 탭 → 해당 분야 필터로 #/find */
  const condChips = CONDS.map((c) => `<button class="cond-chip244" type="button" data-act="cat" data-cond="${esc(c.id)}" aria-label="${esc(c.label)} 분야 선생님 보기">${icon(c.icon, { size: 16, stroke: 2 })}<span>${esc(c.label)}</span></button>`).join('');

  /* v225 — 게스트 로그인 배너: 한 줄 스트립(시트 아래 · 비로그인 시) */
  const kg = u.kakaoGuest;
  const loginBanner = !u.loggedIn ? (kg ? `
  <div class="login-strip225 ff240-band ff240-strip" id="homeKakaoBanner">
    <span>${esc(kg.nickname || '카카오')} 님, 카카오 로그인됨 · 번호를 연결하면 예약 기록이 이어져요</span>
    <button class="btn line sm login-strip-btn225" type="button" data-act="kakaoLink">번호 연결하기</button>
  </div>` : `
  <div class="login-strip225 ff240-band ff240-strip" id="homeLoginBanner">
    <span>상담·예약 기록을 남기려면 로그인이 필요해요</span>
    <button class="btn line sm login-strip-btn225" type="button" data-act="loginKakao">로그인</button>
  </div>`) : '';

  /* v189 — 지역 칩: '전체' 대신 고객이 실제로 예약·상담하는 두 지역을 그대로 적는다 */
  const pillLabel = ctx.region(ctx.state.homeRegion).id === 'all' ? '일산동구·파주' : ctx.region(ctx.state.homeRegion).short;
  /* v244 — 히어로 사진: 글자/UI 없는 원본 780×1040 · 첫 페인트부터 eager+sync 로 로드(검은 깜빡임 0)
     · 첫 방문 게이트가 화면을 덮고 있을 때만 placeholder + data-src 로 미루고, 게이트가 닫히면 바로 바꿔 단다(ENG-16 게이트 LCP 보존) */
  const heroImg = 'assets/hero-home-v244.jpg';
  const heroDefer = gateShowing(ctx);
  const heroSrc = heroDefer ? 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7' : heroImg;
  const heroData = heroDefer ? ` data-src="${heroImg}"` : '';

  return `
  <section class="hero244" id="homeHero244" aria-label="똑똑쌤 소개">
    <img class="hero244-img" src="${heroSrc}"${heroData} loading="eager" decoding="sync" fetchpriority="high" width="780" height="1040" alt="거실에서 어머니와 손을 잡고 함께 서 있는 선생님" onerror="if(!this.dataset.fb){this.dataset.fb='1';this.src='https://lcarisma-ctrl.github.io/-/assets/hero-home-v244.jpg';}">
    <div class="hero244-scrim" aria-hidden="true"></div>
    <!-- v244 — 투명 헤더: 흰 로고 락업 + 반투명 글래스 지역 필 + 조용한 상담·알림 아이콘 (v229 로고 락업 1종 유지) -->
    <div class="home-head hero244-head">
      <p class="logo brand-lockup229 hero244-logo"><img class="bl-mark229" src="assets/logo-180.png" alt="" width="26" height="26" decoding="async"><span>똑똑<em>쌤</em></span></p>
      <div class="spacer"></div>
      <button class="loc-pill hero244-loc" id="locPill" type="button" data-act="region" aria-label="방문 지역 선택">
        ${icon('pin', { size: 14, stroke: 2 })}<span data-home-region>${pillLabel}</span>${icon('chev-down', { size: 14, stroke: 2 })}
      </button>
      <!-- v231 — 채팅 화면을 대신하는 상시 입구: 상단 헤더 채팅 아이콘 -->
      <button class="iconbtn chat-hdr231 hero244-ic" type="button" data-act="chatTop" aria-label="상담">${icon('chat', { size: 22, stroke: 2 })}</button>
      <button class="iconbtn hero244-ic" type="button" data-act="noti" aria-label="알림">${icon('bell', { size: 22, stroke: 2 })}</button>
    </div>
    <div class="hero244-copy">
      <h1 class="hero244-h1">우리 집으로 오는<br><span>1:1 재활</span></h1>
      <p class="coupon-chip224 hero244-coupon${isS0 ? ' is-long246' : ''}" id="homeCouponChip224">${icon('ticket', { size: 15, stroke: 2 })}<span>${isS0 ? '선생님이 합류하면 처음 결제할 때 무료 평가 쿠폰이 적용돼요' : '처음 결제할 때 무료 평가 쿠폰이 적용돼요'}</span></p>
    </div>
  </section>

  <!-- v244 · 하얀 둥근 오버랩 시트 — 사진 하단 위로 -24px 겹쳐 올라온다 -->
  <section class="sheet244" id="homeSheet244" aria-label="재활 분야 선택">
    <div class="sheet244-head">
      <h2>어떤 재활이 필요하신가요?</h2>
      <p>${isS0 ? '분야별 예시 프로필과 합류 현황을 볼 수 있어요' : '내 상태에 맞는 전문 선생님을 만나보세요'}</p>
    </div>
    <div class="chips244" id="homeConds244" role="group" aria-label="재활 분야">${condChips}</div>
    ${isS0
    ? `<button class="btn hero244-main" id="homePick244" type="button" data-act="supplyNotify">오픈 알림 받기 ${icon('arrow-right', { size: 19, stroke: 2 })}</button>
    <button class="btn soft hero244-sub246" id="homeConsult246" type="button" data-act="consult" data-plan="eval">${icon('chat', { size: 18, stroke: 2 })}먼저 상담하기</button>`
    : `<button class="btn hero244-main" id="homePick244" type="button" data-act="pick">선생님 고르고 시작하기 ${icon('arrow-right', { size: 19, stroke: 2 })}</button>`}
    ${statusCard}
    <div class="trust-line214 trust-line244" id="homeTrust209" role="list" aria-label="똑똑쌤 신뢰 기준">${trust}</div>
  </section>

  ${hasNext ? `<button class="next-card ff240-band ff240-next" type="button" data-act="manage">
    <p class="eyebrow">다음 방문</p>
    <h3>${esc(ctx.dateLabelIso(r.dateIso))} ${esc(r.time)}<br>${esc(ctx.teacherSubject(nextP))} 방문해요</h3>
    <p style="margin-bottom:6px">${esc(nextPlan)} · ${esc(r.addr || '')}</p>
    <span class="status-pill status-pill--${r.status === 'confirmed' ? 'confirmed' : 'requested'}"><i></i>${r.status === 'confirmed' ? '예약 확정' : '예약 요청 · 선생님 확인 대기'}</span>
  </button>` : ''}

  ${loginBanner}`;
}

export function mount(el, ctx) {
  /* v244 — 게이트가 덮고 있는 첫 방문에서는 히어로 사진을 미뤄 두었다가, 게이트가 닫히면(또는 건너뛰면) 바로 붙인다 */
  const deferred = el.querySelector('.hero244-img[data-src]');
  if (deferred) {
    const t = setInterval(() => {
      if (gateShowing(ctx)) return;
      clearInterval(t);
      const im = el.querySelector('.hero244-img[data-src]');
      if (im) { im.setAttribute('src', im.getAttribute('data-src')); im.removeAttribute('data-src'); }
    }, 150);
    if (ctx && ctx.onLeave) ctx.onLeave(() => clearInterval(t));
  }
  el.addEventListener('click', (e) => {
    const b = e.target.closest('[data-act]');
    if (!b) return;
    const act = b.dataset.act;
    if (act === 'loginKakao') { ctx.openAuth({ intent: 'login' }); setTimeout(() => { const k = document.getElementById('authKakao'); if (k) k.click(); }, 40); }
    else if (act === 'loginPhone') ctx.openAuth({ intent: 'login', mode: 'phone' });
    else if (act === 'kakaoLink') ctx.openAuth({ intent: 'login', mode: 'phone', purpose: 'link' });
    else if (act === 'noti') ctx.sheets.openNotifs(ctx);
    else if (act === 'policy') ctx.sheets.openPolicy(ctx);
    else if (act === 'supplyNotify') ctx.sheets.openSupplyNotify(ctx, { source: 'supply-notice', field: '전체 분야', region: '일산동구·파주', state: supplyState() });
    else if (act === 'teacherApply') ctx.sheets.openApply(ctx);
    else if (act === 'pick') {
      /* v244 — 메인 버튼 "선생님 선택하기 →" 와 S1+ 상태 카드는 언제나 곧바로 찾기(#/find)로 간다 (S0 안내는 상태 카드의 '합류 소식 받기') */
      ctx.go('find');
    } else if (act === 'cat') {
      /* v244 — 분야 칩 → 해당 분야 필터로 찾기 */
      ctx.state.find = { ...ctx.state.find, cond: b.dataset.cond || '전체', q: '', favOnly: false, showAll: false };
      ctx.save();
      ctx.go('find');
    }
    else if (act === 'gofaq') { ctx.state._consultFaqOpen228 = true; ctx.go('consult', { anchor: 'faq' }); }
    else if (act === 'my') ctx.go('my');
    else if (act === 'region') ctx.sheets.openRegion(ctx);
    else if (act === 'tool') {
      if (b.dataset.kind === 'fall') ctx.sheets.openFallCheck(ctx); else ctx.sheets.openChairCheck(ctx);
    }
    else if (act === 'records') { ctx.state.manageTab = 'logs'; ctx.state._manageSegKeep = true; ctx.save(); ctx.go('records'); }
    else if (act === 'manage') { ctx.state.manageTab = 'schedule'; ctx.state._manageSegKeep = true; ctx.save(); ctx.go('records'); }
    else if (act === 'book') {
      /* v214 — 심사 중(bookable=false)에는 예약 화면 대신 무료 평가 상담으로 보낸다 */
      if (!ctx.hasBookable()) {
        const pid0 = b.dataset.plan || 'eval';
        ctx.state.consult = Object.assign({}, ctx.state.consult, { planId: pid0, type: consultTypeForPlan(pid0), _formOpen211: true });
        ctx.state._consultKeepPlan = true;
        ctx.state._consultKeepForm = true;
        ctx.go('consult', { anchor: 'inquiry' });
        return;
      }
      ctx.bookOrConsult(b.dataset.plan || 'eval');
    } else if (act === 'consult') {
      /* v180 — 상담으로 이어질 때도 상품 맥락을 유지한다
         v218 — 40~60대 1탭 단축: 상담 화면에서 이름·연락처 폼을 바로 펼친 채로 문의 앵커로 이동 */
      const pid = b.dataset.plan || 'eval';
      ctx.state.consult = Object.assign({}, ctx.state.consult, { planId: pid, type: consultTypeForPlan(pid), _formOpen211: true });
      ctx.state._consultKeepPlan = true;
      ctx.state._consultKeepForm = true;
      ctx.go('consult', { anchor: 'inquiry' });
    }
  });
}
