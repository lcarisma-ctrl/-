import { icon, bustSVG } from '../icons.js';
import { BRAND, PARTNERS, daysLabel, won, isPartnerReviewing, REFUND_FULL, normalizeCond, partnerMatchBasis, condLabelOf, RECOVERY_GUIDE, consultPrefillFor } from '../data.js';
import { live, loadReviews, reviewsForTeacher, reviewSummaryOf } from '../core/live.js';
import { reviewCardHtml } from './home.js';

function esc(s) { return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }

export const title = '선생님 소개 — 똑똑쌤';

const partnerOf = (id) => PARTNERS.find((p) => p.id === id) || PARTNERS[0];
/* v186 — 상세 화면 지역 표기도 홈·찾기와 같은 문구로 통일(뮤즈 21:00: 상세 '일산동구만' → '일산동구·파주 상담 가능').
   v189 — '심사 중' 반복 정리로 지역 표기에는 심사 문구를 붙이지 않는다(히어로 배지 + '왜 심사 중인가요?'에만).
   선생님별 세부 권역(p.areas)은 찾기·홈의 지역 필터에만 쓰고, 상세 안내는 고객에게 약속한 상담 가능 지역 한 가지로 쓴다. */
const DETAIL_REGION = '일산동구·파주';
/* v189 — '심사 중' 반복 정리: 지역 표기에는 심사 문구를 붙이지 않는다(히어로 배지 + '왜 심사 중인가요?'에만) */
const detailRegionText = (reviewing) => (reviewing ? `${DETAIL_REGION} 상담 가능` : `${DETAIL_REGION} 바로 예약`);

function credRow(ic, b, s) {
  return `<div class="cred"><span class="ic">${icon(ic, { size: 20, stroke: 2 })}</span><div><b>${b}</b><span>${s}</span></div></div>`;
}
const row = (k, v) => `<div class="row"><span class="k">${k}</span><span class="v">${v}</span></div>`;

export function html(ctx, id) {
  const p = partnerOf(id);
  const reviewing = isPartnerReviewing(p);
  const revs = reviewsForTeacher(ctx.serverReviews(), p);
  const rsum = reviewSummaryOf(revs);
  const intro = reviewing
    ? '프로필 심사가 끝나면 선생님의 전문 영역과 소개가 이곳에 표시돼요. 면허·경력 검증이 끝난 선생님의 사진과 소개가 이 자리에 표시됩니다.'
    : `${p.fieldLabel} 분야의 ${p.license} 선생님이 ${DETAIL_REGION}에서 집으로 방문해 1:1 운동을 함께해요.`;
  /* v184 — 매칭 근거: 찾기에서 고른 분야·검색어와 이 선생님의 실제 프로필(전문 분야·태그·키워드)이 맞는 지점만 보여준다 */
  const fState = (ctx.state && ctx.state.find) || {};
  const basis = partnerMatchBasis(p, fState.q, fState.cond);
  const basisHit = basis.fieldHit || basis.tagHits.length || basis.kw.length || (!!basis.q && (basis.tagHits.length || basis.kw.length));
  const basisCard = basisHit
    ? `<div class="card" id="detailBasis" style="margin-bottom:10px">`
      + (basis.fieldHit ? credRow('activity', `선택한 분야 · ${esc(basis.label || p.fieldLabel)}`, `${esc(p.name)} 선생님의 전문 분야(${esc(p.fieldLabel)})와 맞아요`) : '')
      + (basis.q ? credRow('search', `검색어 '${esc(basis.q)}' 매칭`, `프로필 ${[].concat(basis.tagHits, basis.kw).length ? [].concat(basis.tagHits, basis.kw).slice(0, 4).map(esc).join(' · ') : p.fieldLabel}`) : '')
      + `<div class="cred"><span class="ic">${icon('verified', { size: 20, stroke: 2 })}</span><div><b>프로필 태그</b><span>${p.tags.map(esc).join(' · ')}</span></div></div>`
      + `</div>`
    : `<div class="card" id="detailBasis" style="margin-bottom:10px">`
      + credRow('activity', `전문 분야 · ${esc(p.fieldLabel)}`, reviewing ? '분야·경력은 검증 후 확정돼요' : `${esc(p.license)} 선생님이 직접 등록한 전문 분야예요`)
      + `<div class="cred"><span class="ic">${icon('verified', { size: 20, stroke: 2 })}</span><div><b>프로필 태그</b><span>${p.tags.map(esc).join(' · ')}</span></div></div>`
      + `</div>`;
  return `
  <div class="topbar">
    <button class="iconbtn" type="button" data-act="back" aria-label="뒤로">${icon('chev-left', { size: 23, stroke: 2 })}</button>
    <span class="ttl">선생님 소개</span>
    <div class="spacer"></div>
    <button class="share-pill" type="button" data-act="share" aria-label="선생님 소개 공유">${icon('share', { size: 18, stroke: 2 })}<span>공유</span></button>
  </div>

  <div class="detail-photo">
    <span class="avabox">${bustSVG()}</span>
    <span class="shade" aria-hidden="true"></span>
    <div class="cap">
      <span class="badge">${p.license} · ${p.status}</span>
      <h2>${p.name}</h2>
      <p>${p.fieldLabel} · ${reviewing ? `경력 검증 중 · ${DETAIL_REGION} 상담 가능` : `경력 검증 완료 · ${DETAIL_REGION} 바로 예약`}</p>
    </div>
  </div>

  <div class="stat-row">
    <div><b>무료</b><span>첫 방문 평가</span></div>
    <div><b>${won(BRAND.price)}원</b><span>회당 60분</span></div>
    <div><b>${won(BRAND.reward)}P</b><span>10회 완주</span></div>
  </div>

  ${reviewing ? `<div style="padding:0 20px"><details class="why-review" id="detailWhyReview"><summary>왜 심사 중인가요?</summary><p>선생님의 면허 원본·경력·배상책임보험 가입 서류를 확인하는 동안이에요. 심사가 끝나면 실제 사진과 경력이 표시되고 예약이 열려요. 지금은 상담으로 먼저 문의하시면 심사 완료 후 우선 안내드려요.</p></details></div>` : ''}

  <div class="pad">
    <div class="sec" style="margin-top:30px">
      <div class="sec-head"><h3>선생님 소개</h3></div>
      <p class="detail-intro">${intro}</p>
      <div class="tags" style="display:flex;flex-wrap:wrap;gap:6px;margin-top:17px">${p.tags.map((t) => `<span class="tag">${t}</span>`).join('')}</div>
      <p class="notice" style="margin-top:14px">* ${BRAND.disclaimer}</p>
    </div>

    <div class="sec">
      <div class="sec-head"><h3>자격과 검증</h3></div>
      <div class="card">
        ${credRow('badge-check', `${p.license} 국가면허`, reviewing ? '면허 원본 확인·검증 진행 중' : '등록 시 면허 원본을 확인해요')}
        ${credRow('shield', '신원 · 배상책임보험', reviewing ? '보험 가입 준비 중 · 활동 시작 전 적용' : BRAND.insurance)}
        ${credRow('users', '임상 경력', reviewing ? '경력·병원 정보는 면허·경력 검증 후 공개돼요' : '면허·경력 검증을 마친 정보만 표시해요')}
        ${credRow('file', '전문 교육 이수', reviewing ? '교육 이수 내역은 검증 후 공개돼요' : '교육 이수 내역을 확인했어요')}
      </div>
    </div>

    <div class="sec">
      <div class="sec-head"><div><h3>방문 후기</h3><p>실제 방문 후기에만 남겨요</p></div></div>
      ${revs.length
    ? `<div class="card" style="padding:14px 16px;margin-bottom:10px;display:flex;align-items:center;justify-content:space-between;gap:10px"><b style="font-size:1rem;color:var(--navy)">별점 ${rsum.avgStars} / 5</b><span style="font-size:.82rem;color:var(--sub);font-weight:700">후기 ${rsum.count}개 · 운영 확인 완료</span></div>`
      + revs.slice(0, 5).map(reviewCardHtml).join('')
    : `<div class="rec-empty">
        <h3>첫 방문 후기가 곧 쌓여요</h3>
        <p>평가와 방문 운동 일지가 쌓이면 여기에 보여드려요. 가짜 후기와 별점은 만들지 않습니다.</p>
      </div>`}
    </div>

    <div class="sec">
      <div class="sec-head"><h3>방문 안내</h3></div>
      <div class="card rows">
        ${row('방문 지역', detailRegionText(reviewing))}
        ${row('가능 요일', `${daysLabel(p.days)}요일`)}
        ${row('가장 빠른 일정', reviewing ? '상담 후 안내' : '예약 화면에서 날짜 선택')}
        ${row('첫 방문 평가', '무료 · 40분 (휴대폰 번호 기준 1회)')}
        ${row('방문 재활', `60분 · ${won(BRAND.price)}원`)}
        ${row('10회 이용권', `${won(BRAND.pack10)}원 · 완주·결제 확정 7일 뒤 ${won(BRAND.reward)}P 적립`)}
        ${row('포인트', '회차권 결제에 최대 30% 사용 · 적립일로부터 12개월 유효')}
        ${row('수수료', '회당 90,000원에 선생님 지급 70,000원 + 수수료 20,000원 포함')}
        ${row('취소·환불', REFUND_FULL)}
      </div>
      <p class="notice" id="detailRegionNotice" style="margin-top:10px">일산동구·파주 상담 가능. 덕양구·일산서구는 오픈 알림을 신청할 수 있어요.</p>
    </div>

    <div class="sec" id="detailRecoverySec">
      <details class="why-review recovery-guide" id="detailRecoveryGuide">
        <summary>${esc(RECOVERY_GUIDE.title)}</summary>
        <p class="rg-lead">${esc(RECOVERY_GUIDE.lead)}</p>
        <div class="rg-row"><span class="rg-k">단계 예시</span><div class="rg-v"><div class="rg-steps">${RECOVERY_GUIDE.stages.map((s, i) => `${i ? '<span class="rg-arrow" aria-hidden="true">→</span>' : ''}<span class="rg-step">${esc(s)}</span>`).join('')}</div><p style="margin:7px 0 0">${esc(RECOVERY_GUIDE.stageNote)}</p></div></div>
        <div class="rg-row"><span class="rg-k">권장 빈도</span><p class="rg-v">${esc(RECOVERY_GUIDE.frequency)}</p></div>
        <div class="rg-row"><span class="rg-k">주의·중단</span><ul class="rg-list rg-v">${RECOVERY_GUIDE.cautions.map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div>
        <div class="rg-row"><span class="rg-k">첫 방문 준비물</span><ul class="rg-list rg-v">${RECOVERY_GUIDE.prepare.map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div>
        <p class="rg-notice" id="detailRecoveryNotice">${esc(RECOVERY_GUIDE.notice)}</p>
      </details>
    </div>

    <div class="sec">
      <div class="sec-head"><h3>기록으로 이어져요</h3></div>
      <div class="card">
        ${credRow('activity', '평가 → 방문 운동 일지', '첫 평가 결과와 회차별 운동·반응이 관리 탭 기록에 방문 운동 일지로 쌓여요')}
        ${credRow('chat', '선생님 채팅', '예약이 확정되면 방문 전 궁금한 점부터 방문 후 운동 질문까지 선생님과 앱에서 직접 이야기해요')}
        ${credRow('users', '보호자 리포트', '재평가 때 변화를 정리해 가족과 공유할 수 있어요')}
      </div>
    </div>

    <div class="sec">
      <div class="sec-head"><div><h3>왜 이 선생님인지</h3><p>${reviewing ? '확정 전 안내' : '검증된 정보만으로 정리했어요'}</p></div></div>
      ${basisCard}
      <div class="card">
        ${credRow('pin', reviewing ? `${DETAIL_REGION} 상담 가능` : `${DETAIL_REGION} 방문 가능`, reviewing ? '상담으로 방문 가능 여부를 먼저 확인해요' : '선택하신 방문 지역과 일치해요')}
        ${credRow('activity', `${p.fieldLabel} 전문`, reviewing ? '분야·경력은 검증 후 확정돼요' : '선택하신 재활 분야와 맞아요')}
        ${credRow('calendar', `${daysLabel(p.days)}요일 방문 가능`, reviewing ? '프로필 심사가 끝나면 예약 일정이 열려요' : '예약할 때 가능한 요일만 열려요')}
        ${credRow('badge-check', `${p.license} 국가면허`, reviewing ? '서류·경력 검증 중 · 보험 가입 준비 중' : '면허 원본 확인 · 배상책임보험 가입')}
      </div>
    </div>

    <p class="notice" style="margin-top:18px">${reviewing ? '선생님 프로필은 면허·경력 검증이 끝나면 검증된 사진과 정보로 표시돼요.' : '선생님 프로필은 면허·경력 검증을 마친 정보만 표시해요.'}</p>
  </div>`;
}

export function mount(el, ctx, id) {
  loadReviews(ctx, false).then((r) => { if (r && r.ok && !r.cached && !r.loading) ctx.rerenderSoon(); });
  const p = partnerOf(id);
  const reviewing = isPartnerReviewing(p);
  const fav0 = !reviewing && ctx.state.favs.has(p.id);
  const chatOpen = ctx.chatOpen();

  /* v167 — 심사 중 선생님은 예약·결제 대신 상담만: '예약하기' 대신 '상담 문의하기'만 노출 */
  ctx.setFixed(`<div class="cta-bar"><div class="detail-cta${reviewing ? ' is-two' : ''}">
    <button class="heartbtn" type="button" data-act="fav" aria-pressed="${fav0}"${reviewing ? ' aria-disabled="true"' : ''} aria-label="${reviewing ? '프로필 심사 중이라 찜은 심사 후에 할 수 있어요' : (fav0 ? '찜 해제' : '찜하기')}">${icon(fav0 ? 'heart-fill' : 'heart', { size: 23, stroke: 2 })}</button>
    ${reviewing
    ? '<button class="btn" type="button" data-act="consult">상담 문의하기</button>'
    : `<button class="btn line" type="button" data-act="chat">${icon(chatOpen ? 'chat' : 'lock', { size: 18, stroke: 2 })}선생님 채팅</button>
    <button class="btn" type="button" data-act="book">예약하기</button>`}
  </div></div>`);

  const bar = document.querySelector('#fixed .detail-cta');
  bar?.addEventListener('click', (e) => {
    const b = e.target.closest('[data-act]');
    if (!b) return;
    const act = b.dataset.act;
    if (act === 'fav') {
      /* v182 — 프로필 심사 중(예시 자리) 선생님은 찜 대상이 아니다 */
      if (isPartnerReviewing(p)) { ctx.toast('프로필 심사가 끝나면 실제 선생님을 찜할 수 있어요'); return; }
      const on = !ctx.state.favs.has(p.id);
      if (on) ctx.state.favs.add(p.id); else ctx.state.favs.delete(p.id);
      ctx.save();
      b.classList.toggle('is-on', on);
      b.setAttribute('aria-pressed', String(on));
      b.setAttribute('aria-label', on ? '찜 해제' : '찜하기');
      b.innerHTML = icon(on ? 'heart-fill' : 'heart', { size: 23, stroke: 2 });
      ctx.toast(on ? '찜한 선생님에 담았어요' : '찜을 해제했어요');
    } else if (act === 'consult') {
      /* v191 — 검색 → 상세 → 상담 맥락 유지: 찾기 검색어를 상담 문의 문구에 자동 프리필한다
         v192 — 기존 문의 본문이 이미 있으면 절대 덮어쓰지 않는다(데이터 유실 방지).
                비어 있을 때만 자동 프리필하고, 본문이 있으면 맥락 칩 + '문구 넣기' 버튼으로만 반영한다. */
      const qctx = String((ctx.state.find && ctx.state.find.q) || '').trim();
      const c0 = ctx.state.consult;
      const prevQ = String(c0.contextQ || '');
      const prevPrefill = prevQ ? consultPrefillFor(prevQ) : '';
      const curBody = String(c0.body || '');
      if (qctx) {
        if (!curBody.trim()) { c0.body = consultPrefillFor(qctx); c0._bodyPrefill = true; }
        else if (curBody.trim() === consultPrefillFor(qctx)) { c0._bodyPrefill = true; }
        else { c0._bodyPrefill = false; }
      } else if (prevQ && curBody.trim() === prevPrefill) {
        /* 검색 맥락이 사라지고 본문이 그 프리필뿐이면 비운다(v191 동작 유지) — 사용자가 쓴 본문은 건드리지 않는다 */
        c0.body = '';
        c0._bodyPrefill = false;
      }
      c0.contextQ = qctx;
      ctx.state._consultKeepQ = !!qctx;
      ctx.state.consult.teacherId = p.id;
      ctx.state.consult.planId = '';
      ctx.state._consultKeepTeacher = true;
      ctx.go('consult', { push: true, anchor: 'inquiry' });
    } else if (act === 'chat') {
      if (ctx.chatOpen() && ctx.state.reservation.partnerId === p.id) ctx.go('chat', { push: true });
      else if (ctx.chatOpen()) ctx.go('chat', { push: true });
      else ctx.sheets.openLockedChat(ctx);
    } else if (act === 'book') {
      /* v189 — 심사 중에는 몰래 상담 화면으로 넘기지 않고, 예약은 열리지 않았다고 알려 준다 */
      if (isPartnerReviewing(p)) { ctx.toast('심사 완료 후 예약이 열려요'); return; }
      ctx.state.booking = { ...ctx.state.booking, partnerId: p.id, step: 1, product: ctx.state.booking.product || 'eval', dateIso: '', time: null, agree: false };
      ctx.go('booking', { push: true });
    }
  });

  el.addEventListener('click', (e) => {
    const b = e.target.closest('[data-act]');
    if (!b) return;
    if (b.dataset.act === 'back') ctx.back('find');
    else if (b.dataset.act === 'share') {
      /* v182 — 다른 공유 버튼과 같은 방식(복사 실패 시 대체 복사, 실제 성공했을 때만 성공 안내)으로 통일 */
      const text = `똑똑쌤 ${p.name} 선생님 소개\n${location.href}`;
      if (ctx.sheets && ctx.sheets.copyText) ctx.sheets.copyText(ctx, text, '선생님 소개 주소를 복사했어요. 붙여넣어 보내 주세요');
      else ctx.toast('선생님 소개 주소를 복사하지 못했어요');
    }
  });
}
