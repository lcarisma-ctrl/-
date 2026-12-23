import { icon, bustSVG } from '../icons.js';
import { BRAND, TRUST, CONDS, PARTNERS, PLANS, won } from '../data.js';

export const title = '똑똑쌤 — 병원 밖에서도, 재활은 계속돼야 하니까요';

function recoList(ctx) {
  const reg = ctx.state.homeRegion;
  const regLabel = ctx.region(reg).label;
  let list = PARTNERS.filter((p) => (reg === 'all' ? true : p.areas.includes(regLabel)));
  if (!list.length) list = PARTNERS;
  return list;
}

export function html(ctx) {
  const reg = ctx.region(ctx.state.homeRegion);
  const r = ctx.state.reservation;
  const hasNext = !!r.id && (r.status === 'requested' || r.status === 'confirmed');
  const nextP = hasNext ? (PARTNERS.find((x) => x.id === r.partnerId) || PARTNERS[0]) : null;
  const nextPlan = hasNext ? ((PLANS.find((x) => x.id === r.planId) || PLANS[0]).name) : '';

  const trust = TRUST.map((t) => `
    <div role="listitem">
      ${icon(t.icon, { size: 22, stroke: 2 })}
      <b>${t.title}</b>
      <span>${t.sub}</span>
    </div>`).join('');

  const conds = CONDS.map((c) => `
    <button class="cond" type="button" data-act="cond" data-cond="${c.id}">
      <span class="ic">${icon(c.icon, { size: 22, stroke: 2 })}</span><b>${c.label}</b>
    </button>`).join('');

  const cards = recoList(ctx).map((p) => `
    <button class="ccard" type="button" data-act="pcard" data-id="${p.id}" aria-label="${p.name} 상세 보기">
      <span class="ph">
        <span class="avabox" style="height:212px">${bustSVG()}</span>
        <span class="badge">${p.status}</span>
      </span>
      <span class="txt">
        <span class="nm">${p.name}</span>
        <span class="meta">${p.fieldLabel} · ${p.areas.join(' · ')}</span>
        <span class="foot">
          <span class="next"><i></i>프로필 심사 중</span>
          <span class="pr">${won(BRAND.price)}원<small> /회</small></span>
        </span>
      </span>
    </button>`).join('');

  return `
  <div class="home-head">
    <p class="logo">똑똑<i>쌤</i></p>
    <div class="spacer"></div>
    <button class="loc-pill" id="locPill" type="button" data-act="region" aria-label="방문 지역 선택">
      ${icon('pin', { size: 14, stroke: 2 })}<span data-home-region>${reg.short}</span>${icon('chev-down', { size: 14, stroke: 2 })}
    </button>
    <button class="iconbtn" type="button" data-act="noti" aria-label="알림">${icon('bell', { size: 23, stroke: 2 })}</button>
  </div>

  <div class="hello">
    <h1>병원 밖에서도,<br>재활은 <em>계속</em>돼야 하니까요</h1>
    <p>국가면허를 검증한 물리치료사·작업치료사가 집으로 방문해요.<br>첫 방문 평가는 무료로 시작하세요.</p>
  </div>

  <button class="hero-card" type="button" data-act="book" data-plan="eval" aria-label="첫 방문 무료 평가 예약하기">
    <img src="./assets/hero-home.jpg"  onerror="this.onerror=null;this.src='https://lcarisma-ctrl.github.io/-/assets/hero-home.jpg' width="700" height="712" alt="집에서 어머님의 손목과 손을 살피며 이야기하는 선생님">
    <span class="shade" aria-hidden="true"></span>
    <span class="cap">
      <span class="badge coral">첫 방문 한정</span>
      <h2>움직임·근력·균형,<br>40분 무료 평가부터</h2>
      <p>평가 결과를 보고 계속할지 결정하세요.<br>부담 없이, 강요 없이 시작합니다.</p>
      <span class="btn">무료 평가 예약하기</span>
    </span>
  </button>

  <div class="trust" role="list" aria-label="똑똑쌤 신뢰 기준">${trust}</div>

  ${hasNext ? `<button class="next-card" type="button" data-act="my" style="display:block;width:calc(100% - 40px);text-align:left;margin:16px 20px 0">
    <p class="eyebrow">다음 방문</p>
    <h3>${ctx.dateLabelIso(r.dateIso)} ${r.time}<br>${ctx.teacherSubject(nextP)} 방문해요</h3>
    <p style="margin-bottom:6px">${nextPlan} · ${r.addr || ''}</p>
    <span class="status-pill status-pill--${r.status === 'confirmed' ? 'confirmed' : 'requested'}"><i></i>${r.status === 'confirmed' ? '예약 확정' : '예약 요청 · 선생님 확인 대기'}</span>
  </button>` : ''}

  <div class="pad">
    <div class="sec">
      <div class="sec-head"><div><h3>어떤 재활이 필요하세요?</h3><p>상태를 고르면 맞는 선생님만 보여드려요</p></div></div>
      <div class="cond-grid">${conds}</div>
    </div>

    <div class="sec">
      <div class="sec-head"><div><h3>1분 자가 측정</h3><p>지금 상태를 숫자로 확인해 보세요</p></div></div>
      <div class="tool-grid">
        <button class="tool a" type="button" data-act="tool" data-kind="fall">
          <span class="ic">${icon('activity', { size: 22, stroke: 2 })}</span>
          <b>낙상 위험<br>체크</b>
          <span>5개 질문으로<br>위험도를 확인해요</span>
          <span class="go">시작하기 ${icon('chev-right', { size: 14, stroke: 2.2 })}</span>
        </button>
        <button class="tool b" type="button" data-act="tool" data-kind="chair">
          <span class="ic">${icon('timer', { size: 22, stroke: 2 })}</span>
          <b>30초 의자<br>일어나기</b>
          <span>하지 근력을<br>직접 재봐요</span>
          <span class="go">측정하기 ${icon('chev-right', { size: 14, stroke: 2.2 })}</span>
        </button>
      </div>
    </div>

    <div class="sec">
      <div class="sec-head">
        <div><h3>지금 예약 가능한 선생님</h3><p data-reco-sub>${reg.id === 'all' ? '일산동구 · 파주 바로 예약' : `${reg.label} · 파주 바로 예약`}</p></div>
        <button class="more" type="button" data-act="find">전체 보기 ${icon('chev-right', { size: 15, stroke: 2 })}</button>
      </div>
      <div class="hscroll" data-reco>${cards}</div>
    </div>

    <div class="sec">
      <div class="sec-head"><div><h3>이렇게 시작해요</h3></div></div>
      <div class="steps">
        <div class="step"><span class="n">1</span><div><b>무료 평가 예약</b><p>선생님과 날짜만 고르면 끝. 궁금한 점은 카카오 채널이나 전화 문의 남기기로 먼저 물어보세요. 예약이 확정되면 선생님과 채팅할 수 있어요.</p></div></div>
        <div class="step"><span class="n">2</span><div><b>집에서 평가</b><p>움직임·근력·균형과 집 안 동선을 살펴보고, 목표를 함께 정해요.</p></div></div>
        <div class="step"><span class="n">3</span><div><b>맞춤 재활 시작</b><p>회차마다 기록이 남아 가족과 공유할 수 있어요. 10회 완주 시 45,000P를 드려요.</p></div></div>
      </div>
    </div>

    <div class="sec">
      <div class="sec-head">
        <div><h3>평가에서 끝나지 않아요</h3><p>회차마다 기록이 쌓이고, 가족과 공유돼요</p></div>
        <button class="more" type="button" data-act="records">기록 보기 ${icon('chev-right', { size: 15, stroke: 2 })}</button>
      </div>
      <div class="steps">
        <div class="step"><span class="n">평</span><div><b>평가 결과</b><p>움직임·근력·균형 상태와 목표가 첫 기록으로 남아요.</p></div></div>
        <div class="step"><span class="n">회</span><div><b>회차 기록</b><p>방문마다 한 운동과 반응을 선생님이 남겨요.</p></div></div>
        <div class="step"><span class="n">리</span><div><b>보호자 리포트</b><p>재평가 결과와 변화를 가족이 한눈에 확인해요.</p></div></div>
      </div>
    </div>

    <div class="sec">
      <div class="price-card">
        <h3>가격, 숨기지 않아요</h3>
        <p>모든 상품 유효기간 90일 · 방문 24시간 전 100% 환불</p>
        <div class="price-rows">
          <button class="price-row" type="button" data-act="book" data-plan="eval">
            <span class="l"><b>첫 방문 평가</b><span>40분 · 움직임·근력·균형 평가와 목표 상담</span></span>
            <span class="r"><b>무료</b><span>휴대폰 번호 기준 1회</span></span>
          </button>
          <button class="price-row" type="button" data-act="book" data-plan="once">
            <span class="l"><b>방문 재활 1회</b><span>60분 · 맞춤 운동 1회</span></span>
            <span class="r"><b>${won(BRAND.price)}원</b></span>
          </button>
          <button class="price-row" type="button" data-act="book" data-plan="pack">
            <span class="l"><b>10회 이용권</b><span>60분 × 10회 · 회당 90,000원</span></span>
            <span class="r"><b>${won(BRAND.pack10)}원</b><span>완주 시 ${won(BRAND.reward)}P 적립</span></span>
          </button>
        </div>
      </div>
    </div>

    <div class="legal">
      <p><b>똑똑쌤</b> · 선생님과는 예약 확정 후 상담 탭 채팅으로, 고객센터 문의는 <a href="${BRAND.kakaoUrl}" target="_blank" rel="noopener" style="color:var(--blue-d);font-weight:700">카카오 채널</a> 또는 상담 탭에서 문의를 남겨 주세요. 전화 상담은 운영하지 않으며, 문의를 남기시면 대표님이 확인 후 전화드립니다.</p>
      <p>똑똑쌤은 의료기관이 아니며, 진단·치료를 대신하지 않습니다. 재활 운동은 담당 의료진의 소견을 확인한 뒤 진행해 주세요.</p>
      <p class="biz-line">똑똑쌤 · 대표 ${BRAND.biz.ceo} · 사업자등록번호 ${BRAND.biz.regNo} · 통신판매업 신고 ${BRAND.biz.mailOrder} · ${BRAND.biz.addr}</p>
      <p>선생님 프로필은 면허·경력 검증이 끝나면 실제 정보로 표시돼요.</p>
    </div>
  </div>`;
}

export function mount(el, ctx) {
  el.addEventListener('click', (e) => {
    const b = e.target.closest('[data-act]');
    if (!b) return;
    const act = b.dataset.act;
    if (act === 'noti') ctx.sheets.openNotifs(ctx);
    else if (act === 'my') ctx.go('my');
    else if (act === 'region') ctx.sheets.openRegion(ctx);
    else if (act === 'cond') {
      ctx.state.find.cond = b.dataset.cond;
      ctx.go('find');
    } else if (act === 'tool') {
      if (b.dataset.kind === 'fall') ctx.sheets.openFallCheck(ctx); else ctx.sheets.openChairCheck(ctx);
    } else if (act === 'pcard') ctx.go(`detail/${b.dataset.id}`, { push: true });
    else if (act === 'find') ctx.go('find');
    else if (act === 'records') ctx.go('records');
    else if (act === 'book') {
      ctx.state.booking = { ...ctx.state.booking, partnerId: ctx.state.booking.partnerId || 'A', product: b.dataset.plan || 'eval', step: 1, dateIso: '', time: null, agree: false };
      ctx.go('booking');
    }
  });
}
