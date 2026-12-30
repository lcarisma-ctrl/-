import { icon } from '../icons.js';
import { BRAND, trustItems, PARTNERS, PLANS, won, CONDS, supplyState, SUPPLY_STATE, realPartners, FREE_EVAL_SENTENCE, consultTypeForPlan } from '../data.js';
import * as store from '../core/store.js';
import { gateSkipped } from '../core/gate.js';

export const title = '똑똑쌤 — 병원 밖에서도, 재활은 계속되어야 하니까요';

/* v225 — 홈 A안: 웜 히어로 → 분야 6타일 → peek 캐러셀 → 딥네이비 가격 → 조용한 링크 2개
   → 의료기관 아님(얇은 1줄) → 안내·사업자 정보 펼치기
   · v227 — '더 알아보기'(자가 측정·이용 과정·후기)와 '자주 묻는 질문·병원 통원 비교' 아코디언은 마이 페이지 맨 아래로 이동
   · 무료 평가 쿠폰은 홈에서 히어로 칩 + 가격 첫 행(무료 쿠폰) + 한 문장 안내(#homeEvalNote242)로만
   · 캐러셀 1번 슬라이드는 '진행 순서' — 쿠폰 반복 문구·가격 benefit 줄 삭제 */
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
  /* v231 — S0(승인 선생님 0명) 히어로 보조 CTA는 v239에서 '상담 신청하기'로 통일(합류 소식 받기는 찾기 탭 대표 버튼 1곳으로) */
  const isS0 = supplyState() === SUPPLY_STATE.S0;
  /* v225 — S1+: 신뢰 칩 앞 '선생님 N명 합류'(텍스트, 탭→찾기) 1개 */
  const countChip = realCount >= 1
    ? `<button class="trust-chip214 trust-count225" type="button" data-act="pick" role="listitem" aria-label="합류한 선생님 ${realCount}명 · 선생님 찾기로 이동">선생님 ${realCount}명 합류</button>`
    : '';
  const trust = trustItems().map((t) => `<span class="trust-chip214" role="listitem" title="${esc(t.title)} — ${esc(t.sub)}" aria-label="${esc(t.title)} — ${esc(t.sub)}">${icon(t.icon, { size: 13, stroke: 2 })}${esc(t.chip || t.title)}</span>`).join('');

  /* v226 — 히어로 서브(첫 뷰포트 단어 예산 ≤50: S0·S1 8단어) — S2는 보험 완료형 */
  const helloSub223 = bookable
    ? '집으로 오는 재활, 경력과 분야를 보고 선생님을 고르세요. 면허·보험 확인 선생님이 방문해요.'
    : '집으로 오는 재활, 경력과 분야를 보고 선생님을 고르세요.';

  /* v225 — peek 캐러셀 3장(진행 순서 · 통증 · 수술 후). 문토 f_01/f_02 감각의 85.5% 폭 + 다음 카드 peek, 4:3 사진, 1 / 3 배지, 자동 전환 OFF */
  const heroSlides = [
    {
      img: 'assets/hero-home.jpg', w: 664, h: 675, alt: '집에서 손목과 손을 살피며 이야기하는 선생님',
      badge: '처음이라면', title: '평가로 시작해, 목표를 함께 정해요',
      desc: '움직임·근력·균형을 보고 운동을 정해요.',
      label: '평가부터 운동까지 진행 순서. 탭하면 이용 과정을 봐요',
    },
    {
      img: 'assets/promo-pain.jpg', w: 664, h: 831, alt: '거실에서 50대 남성 고객의 어깨를 살피는 선생님',
      badge: '어깨·허리·무릎 통증', title: '오래 앉아 생긴 통증, 함께 풀어요',
      desc: '퇴근 후나 주말, 집에서 1:1 운동 지도.',
      label: '어깨·허리 통증 재활. 탭하면 이 분야 선생님을 봐요',
    },
    {
      img: 'assets/promo-ortho.jpg', w: 664, h: 831, alt: '거실에서 50대 여성 고객의 무릎 운동을 지도하는 선생님',
      badge: '수술 후 재활', title: '수술하고 나서가 더 중요하니까요',
      desc: '퇴원 후 집에서 이어지는 1:1 재활 지도.',
      label: '수술 후 재활. 탭하면 이 분야 선생님을 봐요',
    },
  ];
  /* v226 — 첫 화면에서 바로 옆(다음) peek 카드까지 실제 src 로 즉시 로드해 #E9E5DD 빈 면 제거. 3번째는 data-src 지연 */
  const peekImgTag = (s, i) => {
    if (!gateShowing(ctx) && i <= 1) {
      /* v238 — 1번 슬라이드는 eager + sync 디코딩(첫 프레임부터 바로 그림) */
      return `<img src="${s.img}" ${i === 0 ? 'loading="eager" decoding="sync" fetchpriority="high"' : 'loading="lazy" decoding="async"'} width="${s.w}" height="${s.h}" alt="${s.alt}" onerror="if(!this.dataset.fb){this.dataset.fb='1';this.src='https://lcarisma-ctrl.github.io/-/assets/${s.img.split('/').pop()}';}else{this.closest('.peek225-card').classList.add('is-noimg');this.style.visibility='hidden';}">`;
    }
    return `<img src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7" data-src="${s.img}" ${i === 0 ? 'loading="eager" decoding="sync" fetchpriority="high"' : 'loading="lazy" decoding="async"'} width="${s.w}" height="${s.h}" alt="${s.alt}" onerror="if(!this.dataset.fb){this.dataset.fb='1';this.src='https://lcarisma-ctrl.github.io/-/assets/${s.img.split('/').pop()}';}else{this.closest('.peek225-card').classList.add('is-noimg');this.style.visibility='hidden';}">`;
  };

  /* v225 — 게스트 로그인 배너: 큰 카드 → 한 줄 스트립(요금 블록 아래) */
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

  const catTiles = CONDS.map((c) => `<button class="cat225-tile" type="button" data-act="cat" data-cond="${esc(c.id)}" aria-label="${esc(c.label)} 분야 선생님 보기">${icon(c.icon, { size: 26, stroke: 1.5 })}<span>${esc(c.label)}</span>${c.sub ? `<small class="cat225-sub231" aria-hidden="true">${esc(c.sub)}</small>` : ''}</button>`).join('');

  return `
  <div class="home-head">
    <!-- v229 — D-03: 로고 락업 1종 — 네이비 집 마크 + 똑똑쌤(끝글자 블루) 워드마크 (데스크톱 stage__brand·로그인 시트와 같은 조합) -->
    <p class="logo brand-lockup229"><img class="bl-mark229" src="assets/logo-180.png" alt="" width="24" height="24" decoding="async"><span>똑똑<em>쌤</em></span></p>
    <div class="spacer"></div>
    <button class="loc-pill" id="locPill" type="button" data-act="region" aria-label="방문 지역 선택">
      ${icon('pin', { size: 14, stroke: 2 })}<span data-home-region>${pillLabel}</span>${icon('chev-down', { size: 14, stroke: 2 })}
    </button>
    <!-- v231 — 채팅 화면을 대신하는 상시 입구: 상단 헤더 채팅 아이콘(44×44) -->
    <button class="iconbtn chat-hdr231" type="button" data-act="chatTop" aria-label="상담">${icon('chat', { size: 23, stroke: 2 })}</button>
    <button class="iconbtn" type="button" data-act="noti" aria-label="알림">${icon('bell', { size: 23, stroke: 2 })}</button>
  </div>

  <!-- v225 · 히어로 — v240: 둥근 외곽 박스 제거 → 좌우 풀폭 흰 밴드(padding 20/20/22) · 하단 8px #F2F4F6 디바이더 -->
  <section class="hello hello223 hello224 hello225 ff240-band ff240-hero" aria-label="똑똑쌤 소개">
    <p class="coupon-chip224" id="homeCouponChip224">${icon('ticket', { size: 15, stroke: 2 })}<span>처음 결제할 때 무료 평가 쿠폰</span></p>
    <h1>원하는 선생님을<br>직접 고르세요</h1>
    <p class="hello-sub223 hello-sub224" id="homeSub223">${esc(helloSub223)}</p>
    <div class="hello-cta hello-cta231">
      <button class="btn hello-main209 pick223" type="button" data-act="pick">선생님 선택하기</button>
      <button class="btn hello-sub-btn231" type="button" data-act="consult" data-plan="eval" id="homeConsultBtn239" aria-label="상담 신청하기"><span class="hsb-long">상담 신청하기</span><span class="hsb-short">상담</span></button>
    </div>
    <div class="trust-line214 trust-line224" id="homeTrust209" role="list" aria-label="똑똑쌤 신뢰 기준">${countChip}${trust}</div>
  </section>

  <!-- v230 — S0(승인 선생님 0명) 상태는 홈 화면에 배너로 두지 않는다: '선생님 선택하기'를 누를 때 시트로 안내한다(아래 pick 핸들러 · sheets.openS0Pick230) -->

  <!-- v225 · 분야 6타일 — v240: 풀폭 흰 밴드(헤더 20px 인셋) · 6개 타일 버튼만 포인트 예외(1px #ECEEF1 · 반경 14 · 무그림자) -->
  <section class="cat225 ff240-band ff240-cats" id="homeCats225" role="group" aria-label="재활 분야 선택">
    <div class="sec-head cat225-head"><div><h3>어떤 재활이 필요하세요?</h3><p>6가지 분야로 선생님을 찾아보세요</p></div><button class="sec-more" type="button" data-act="morecats">더보기${icon('chev-right', { size: 14, stroke: 2 })}</button></div>
    <div class="cat225-grid">${catTiles}</div>
  </section>

  <!-- v225 · peek 캐러셀 — v240: 풀폭 흰 밴드 · 카드 85.5% 폭 + 다음 카드 peek · 4:3 사진 · 우하단 1 / 3 배지 · 자동 전환 OFF -->
  <section class="peek225 ff240-band ff240-peek" id="heroCarousel" aria-roledescription="carousel" aria-label="똑똑쌤 안내 슬라이드">
    <div class="peek225-track" id="heroTrack" role="group" aria-label="안내 슬라이드 전체 보기">
      ${heroSlides.map((s, i) => `
      <div class="peek225-card${i === 0 ? ' is-first' : ''}" data-slide="${i + 1}" data-slide-go="${i + 1}">
        <span class="peek225-media">
          ${peekImgTag(s, i)}
          <span class="peek225-count" aria-hidden="true">${i + 1} / ${heroSlides.length}</span>
        </span>
        <div class="peek225-cap" role="button" tabindex="${i === 0 ? '0' : '-1'}" aria-roledescription="슬라이드" aria-label="${i + 1} / ${heroSlides.length} 슬라이드 — ${esc(s.label)}" data-slide-go="${i + 1}">
          <span class="peek-badge225">${esc(s.badge)}</span>
          <h2 class="peek225-h2">${esc(s.title)}</h2>
          <p class="peek225-p">${esc(s.desc)}</p>
        </div>
      </div>`).join('')}
    </div>
    <div class="peek225-sr" role="group" aria-label="안내 슬라이드 선택">
      ${heroSlides.map((s, i) => `<button type="button" data-hero-dot="${i}" aria-current="${i === 0 ? 'true' : 'false'}" aria-label="${i + 1} / ${heroSlides.length} 슬라이드${i === 0 ? ' · 현재' : ''}">${i + 1} / ${heroSlides.length} 슬라이드 보기</button>`).join('')}
    </div>
  </section>

  ${hasNext ? `<button class="next-card ff240-band ff240-next" type="button" data-act="manage">
    <p class="eyebrow">다음 방문</p>
    <h3>${esc(ctx.dateLabelIso(r.dateIso))} ${esc(r.time)}<br>${esc(ctx.teacherSubject(nextP))} 방문해요</h3>
    <p style="margin-bottom:6px">${esc(nextPlan)} · ${esc(r.addr || '')}</p>
    <span class="status-pill status-pill--${r.status === 'confirmed' ? 'confirmed' : 'requested'}"><i></i>${r.status === 'confirmed' ? '예약 확정' : '예약 요청 · 선생님 확인 대기'}</span>
  </button>` : ''}

  <div class="pad" style="padding:0">
    <!-- v225 · 가격 — v240: 딥네이비(#0F1F3D) 풀폭 밴드(반경 0 · 좌우 여백 0) · 헤어라인 행 -->
    <section class="sec home-price220 ff240-band ff240-price" id="homePrice220">
      <div class="price-card">
        <h3>가격은 이게 전부예요</h3>
        <p class="price-meta225">VAT 포함 · 이동비·주차비 없음 · 결제일부터 90일 · 방문 24시간 전 100% 환불</p>
        <button class="price-policy" type="button" data-act="policy">환불 정책 · 문의 보기 ${icon('chev-right', { size: 13, stroke: 2 })}</button>
        ${bookable ? '' : '<p class="price-prehint225">지금 누르면 상담 신청으로 이어져요</p>'}
        <div class="price-rows">
          <button class="price-row" type="button" data-act="${bookable ? 'book' : 'consult'}" data-plan="eval" id="homePriceEval">
            <span class="l"><b>첫 방문 무료 평가 40분</b><span>움직임·근력·균형 평가</span></span>
            <span class="r"><b>무료 쿠폰</b><span>휴대폰 번호 기준 1회</span></span>
          </button>
          <button class="price-row" type="button" data-act="${bookable ? 'book' : 'consult'}" data-plan="once">
            <span class="l"><b>방문 재활 1회</b><span>60분 · 맞춤 운동 1회</span></span>
            <span class="r"><b>${won(BRAND.price)}원</b><span>회당 결제</span></span>
          </button>
          <button class="price-row" type="button" data-act="${bookable ? 'book' : 'consult'}" data-plan="pack">
            <span class="l"><b>10회 이용권</b><span class="price-pack-meta227">60분 × 10회 · <span class="nw227">회당 ${won(BRAND.price)}원</span></span></span>
            <span class="r"><b>${won(BRAND.pack10)}원</b><span>완주 시 ${won(BRAND.reward)}P</span></span>
          </button>
        </div>
        <!-- v242 — 무료 평가 정의 단일 문장(뮤즈 P0-1): 쿠폰·0원 상품·상담 신청으로 갈라지지 않게 홈 가격 카드에 한 줄로 못박는다 -->
        <p class="price-coupon-note242" id="homeEvalNote242">${icon('ticket', { size: 14, stroke: 2 })}<span>${FREE_EVAL_SENTENCE}</span></p>
        <!-- v214 — 고객 화면에는 내부 수수료를 두지 않고, 구매 전 게스트에게는 확정 날짜 대신 조건형 유효기간만 보여 준다 -->
        <!-- v219 — 작은 안내문은 기본 접힘(details) -->
        <details class="price-rule-more219" id="homePriceRules219">
          <summary>포인트 · 유효기간 안내 <span aria-hidden="true">+</span></summary>
          <div class="price-rule198" id="homeRules198">
            <p id="homePointRule198"><b>포인트</b> 10회를 마치고 결제가 확정되면 7일 뒤 ${won(BRAND.reward)}P · 결제 금액의 30%까지 사용 · 12개월 유효</p>
            <p id="homeValidDates214"><b>이용권 유효기간</b> 구매 후 90일 · <b>포인트 유효기간</b> 적립 후 12개월</p>
          </div>
        </details>
      </div>
    </section>

    ${loginBanner}

    <!-- v240 · 하단 풀폭 흰 밴드 — 조용한 텍스트 링크 2개 + 얇은 고지 1줄 + '안내·사업자 정보 펼치기 +' -->
    <section class="ff240-band ff240-foot" id="homeFoot240">
      <div class="quiet-links223" id="homeQuietLinks223">
        <button class="qlink223" type="button" data-act="consult" data-plan="eval">${icon('chat', { size: 15, stroke: 2 })}상담 문의</button>
        <span class="qsep223" aria-hidden="true"></span>
        <button class="qlink223" type="button" data-act="teacherApply">${icon('user-plus', { size: 15, stroke: 2 })}선생님 지원하기</button>
      </div>

      <!-- v227 — 홈 최하단: 아주 얇은 고지 1줄 + '안내·사업자 정보 펼치기 +'(전자상거래법·토스 심사 요건은 details 안에 유지) -->
      <div class="home-legal-strip227" id="homeLegalStrip227">
        <p class="home-legal-note225" id="homeLegalNote225">똑똑쌤은 의료기관이 아니에요. 진단·치료를 대신하지 않아요.</p>
        <details class="legal-more219 home-legal-more227" id="homeLegal219">
          <summary>안내·사업자 정보</summary>
          <div class="legal">
          <p>문의는 <a href="${BRAND.kakaoUrl}" target="_blank" rel="noopener" style="color:var(--blue-d);font-weight:700">카카오 채널</a>이나 상담팀 대화방에서 남겨 주세요.</p>
          <p>똑똑쌤은 의료기관이 아니에요. 진단이나 치료를 대신하지 않아요. 재활 운동은 담당 의료진과 상의한 뒤 진행해 주세요.</p>
          <p class="biz-line">똑똑쌤 · 대표 ${BRAND.biz.ceo} · 사업자등록번호 ${BRAND.biz.regNo} · 통신판매업 신고 ${BRAND.biz.mailOrder} · ${BRAND.biz.addr}</p>
          <p>선생님 정보는 확인이 끝나면 실제 정보로 보여드려요.</p>
          <p class="biz-line">특허 제10-2490501호 보유 · 지식경제부(현 산업통상자원부) 국가 R&D 사업 연구원 출신이 직접 개발</p>
          </div>
        </details>
      </div>
    </section>
  </div>`;
}

/* v225 — peek 캐러셀: 가로 스크롤 스냅(카드 85.5% 폭 · gap 10) · 자동 전환 OFF · 카드 전체 탭 · 스와이프 직후 클릭 무시
   · v227 — 1번 슬라이드 → 마이 맨 아래 '더 알아보기'를 열고 '이렇게 시작해요'로 스크롤/포커스 · 2·3번 → 찾기(수술 후 재활 분야) */
let heroCleanup = null;
function stopHeroCarousel() {
  if (heroCleanup) { try { heroCleanup(); } catch (_) {} heroCleanup = null; }
  try { if (window.__ttHeroCarousel) window.__ttHeroCarousel.autoplay = false; } catch (_) {}
  try { delete window.__ttHeroPauseToggle; } catch (_) {}
}
function setupHeroCarousel(el, ctx) {
  const track = el.querySelector('#heroTrack');
  if (!track) return;
  const cards = Array.from(track.querySelectorAll('.peek225-card'));
  const srBtns = Array.from(el.querySelectorAll('[data-hero-dot]'));
  const n = cards.length;
  if (!n) return;
  let idx = 0;
  let lockUntil = 0;
  let raf = 0;
  let reduce = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  const step = () => {
    const a = cards[0];
    const b = cards[1];
    return b ? Math.max(1, Math.round(b.getBoundingClientRect().left - a.getBoundingClientRect().left)) : Math.max(1, Math.round(a.offsetWidth + 10));
  };
  /* v218 — 게이트 첫 화면 뒤에선 홈 히어로 사진을 받지 않는다(첫 로드 절감). 게이트가 닫히면 활성 슬라이드만 로드 */
  let gateDeferTimer = 0;
  let heroGateBlock = gateShowing(ctx);
  /* v226 — 활성 슬라이드와 다음 인접 슬라이드까지 로드해 peek 슬라이버 회색 면을 없앤다 */
  const loadSlideImg = (i) => {
    if (heroGateBlock) return;
    [i, i + 1].forEach((k) => {
      const j = ((k % n) + n) % n;
      const img = cards[j] && cards[j].querySelector('img[data-src]');
      if (img) { img.setAttribute('src', img.getAttribute('data-src')); img.removeAttribute('data-src'); }
    });
  };
  const stopGateDefer = () => { if (gateDeferTimer) { clearInterval(gateDeferTimer); gateDeferTimer = 0; } };
  if (heroGateBlock) {
    gateDeferTimer = setInterval(() => {
      if (gateShowing(ctx)) return;
      heroGateBlock = false;
      clearInterval(gateDeferTimer); gateDeferTimer = 0;
      loadSlideImg(idx);
    }, 200);
  }
  const setActive = (i) => {
    idx = ((i % n) + n) % n;
    loadSlideImg(idx);
    srBtns.forEach((d, k) => {
      const on = k === idx;
      d.setAttribute('aria-current', on ? 'true' : 'false');
      d.setAttribute('aria-label', `${k + 1} / ${n} 슬라이드${on ? ' · 현재' : ''}`);
    });
    cards.forEach((c, k) => {
      const on = k === idx;
      const cap = c.querySelector('.peek225-cap');
      if (cap) cap.setAttribute('tabindex', on ? '0' : '-1');
      if (on) c.removeAttribute('aria-hidden'); else c.setAttribute('aria-hidden', 'true');
    });
    try { window.__ttHeroCarousel = { index: idx, count: n, autoplay: false, intervalMs: 0 }; } catch (_) {}
  };
  const go = (i) => {
    const to = ((i % n) + n) % n;
    const animate = !reduce;
    lockUntil = Date.now() + (animate ? 600 : 0);
    const left = to * step();
    try { track.scrollTo({ left, behavior: animate ? 'smooth' : 'auto' }); } catch (_) { track.scrollLeft = left; }
    setActive(to);
  };
  const onScroll = () => {
    if (raf) return;
    raf = requestAnimationFrame(() => {
      raf = 0;
      if (Date.now() < lockUntil) return;
      const i = Math.round(track.scrollLeft / step());
      if (i !== idx && i >= 0 && i < n) setActive(i);
    });
  };
  const onSrClick = (e) => {
    const d = e.target.closest ? e.target.closest('[data-hero-dot]') : null;
    if (!d) return;
    e.preventDefault(); e.stopPropagation();
    go(Number(d.dataset.heroDot));
  };
  /* 스와이프 판정 — 포인터 이동이 8px 넘으면 그 직후 클릭(탭)을 무시한다 */
  let down = null;
  let swipedAt = 0;
  const onDown = (e) => { down = { x: e.clientX, y: e.clientY }; };
  const onUp = (e) => {
    if (!down) return;
    const dx = e.clientX - down.x; const dy = e.clientY - down.y;
    down = null;
    if (Math.abs(dx) > 8 || Math.abs(dy) > 8) { if (Math.abs(dx) > Math.abs(dy)) swipedAt = Date.now(); }
  };
  const onCardClick = (e) => {
    const c = e.target.closest ? e.target.closest('.peek225-card') : null;
    if (!c) return;
    if (Date.now() < lockUntil || Date.now() - swipedAt < 350) return;
    const to = Number(c.dataset.slideGo);
    if (to === 1) {
      /* v240 — 마이 하단 '더 알아보기' 제거에 따라 1번 슬라이드(진행 순서)는 '이용 안내' 시트로 연결 */
      if (ctx.sheets && typeof ctx.sheets.openGuide === 'function') ctx.sheets.openGuide(ctx);
    } else {
      ctx.state.find = { ...ctx.state.find, cond: '근골격계·수술 후', q: '', favOnly: false, showAll: false };
      ctx.go('find');
    }
  };
  const onCardKey = (e) => {
    if (e.key !== 'Enter' && e.key !== ' ') return;
    const c = e.target.closest ? e.target.closest('.peek225-card') : null;
    if (!c) return;
    e.preventDefault();
    onCardClick({ target: c });
  };
  track.addEventListener('scroll', onScroll, { passive: true });
  track.addEventListener('click', onCardClick);
  track.addEventListener('keydown', onCardKey);
  track.addEventListener('pointerdown', onDown, { passive: true });
  track.addEventListener('pointerup', onUp, { passive: true });
  track.addEventListener('pointercancel', () => { down = null; }, { passive: true });
  const srWrap = el.querySelector('.peek225-sr');
  if (srWrap) srWrap.addEventListener('click', onSrClick);
  heroCleanup = () => {
    stopGateDefer();
    try { track.removeEventListener('scroll', onScroll); } catch (_) {}
    try { track.removeEventListener('click', onCardClick); } catch (_) {}
    try { track.removeEventListener('keydown', onCardKey); } catch (_) {}
    try {
      track.removeEventListener('pointerdown', onDown); track.removeEventListener('pointerup', onUp);
    } catch (_) {}
    try { if (srWrap) srWrap.removeEventListener('click', onSrClick); } catch (_) {}
    try { if (raf) cancelAnimationFrame(raf); } catch (_) {}
  };
  setActive(0);
  try {
    const mq = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)');
    if (mq && mq.addEventListener) mq.addEventListener('change', (e) => { reduce = e.matches; });
  } catch (_) {}
  if (ctx && ctx.onLeave) ctx.onLeave(() => { stopHeroCarousel(); });
}

export function mount(el, ctx) {
  stopHeroCarousel();
  setupHeroCarousel(el, ctx);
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
      /* v230 — S0(승인 선생님 0명)일 때만 안내 시트를 띄우고, 승인 선생님이 1명 이상이면(S1+) 기존처럼 곧바로 찾기로 간다 */
      if (supplyState() === SUPPLY_STATE.S0) ctx.sheets.openS0Pick230(ctx);
      else ctx.go('find');
    } else if (act === 'cat') {
      /* v225 — 분야 타일 → 해당 분야 필터로 찾기 */
      ctx.state.find = { ...ctx.state.find, cond: b.dataset.cond || '전체', q: '', favOnly: false, showAll: false };
      ctx.save();
      ctx.go('find');
    }
    else if (act === 'morecats') {
      /* v238 — 분야 섹션 헤더 '더보기' → 전체 분야 찾기 */
      ctx.state.find = { ...ctx.state.find, cond: '전체', q: '', favOnly: false, showAll: false };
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
      /* v180 — 히어로의 가격/평가 버튼에서 상담으로 이어질 때도 상품 맥락을 유지한다
         v218 — 40~60대 1탭 단축: 상담 화면에서 이름·연락처 폼을 바로 펼친 채로 문의 앵커로 이동 */
      const pid = b.dataset.plan || 'eval';
      ctx.state.consult = Object.assign({}, ctx.state.consult, { planId: pid, type: consultTypeForPlan(pid), _formOpen211: true });
      ctx.state._consultKeepPlan = true;
      ctx.state._consultKeepForm = true;
      ctx.go('consult', { anchor: 'inquiry' });
    }
  });
}
