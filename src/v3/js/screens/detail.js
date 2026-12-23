import { icon, bustSVG } from '../icons.js';
import { BRAND, PARTNERS, daysLabel, won } from '../data.js';
import { live, loadReviews, reviewsForTeacher, reviewSummaryOf } from '../core/live.js';
import { reviewCardHtml } from './home.js';

function esc(s) { return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }

export const title = '선생님 소개 — 똑똑쌤';

const partnerOf = (id) => PARTNERS.find((p) => p.id === id) || PARTNERS[0];

function credRow(ic, b, s) {
  return `<div class="cred"><span class="ic">${icon(ic, { size: 20, stroke: 2 })}</span><div><b>${b}</b><span>${s}</span></div></div>`;
}
const row = (k, v) => `<div class="row"><span class="k">${k}</span><span class="v">${v}</span></div>`;

export function html(ctx, id) {
  const p = partnerOf(id);
  const revs = reviewsForTeacher(ctx.serverReviews(), p);
  const rsum = reviewSummaryOf(revs);
  return `
  <div class="topbar">
    <button class="iconbtn" type="button" data-act="back" aria-label="뒤로">${icon('chev-left', { size: 23, stroke: 2 })}</button>
    <span class="ttl">선생님 소개</span>
    <div class="spacer"></div>
    <button class="iconbtn" type="button" data-act="share" aria-label="공유">${icon('share', { size: 22, stroke: 2 })}</button>
  </div>

  <div class="detail-photo">
    <span class="avabox">${bustSVG()}</span>
    <span class="shade" aria-hidden="true"></span>
    <div class="cap">
      <span class="badge">${p.license} · ${p.status}</span>
      <h2>${p.name}</h2>
      <p>${p.fieldLabel} · 경력 검증 중 · ${p.areas.join(' · ')}</p>
    </div>
  </div>

  <div class="stat-row">
    <div><b>무료</b><span>첫 방문 평가</span></div>
    <div><b>${won(BRAND.price)}원</b><span>회당 60분</span></div>
    <div><b>${won(BRAND.reward)}P</b><span>10회 완주</span></div>
  </div>

  <div class="pad">
    <div class="sec" style="margin-top:30px">
      <div class="sec-head"><h3>선생님 소개</h3></div>
      <p class="intro">프로필 심사가 끝나면 선생님의 전문 영역과 소개가 이곳에 표시돼요. 면허·경력 검증이 끝난 선생님의 사진과 소개가 이 자리에 표시됩니다.</p>
      <div class="tags" style="display:flex;flex-wrap:wrap;gap:6px;margin-top:17px">${p.tags.map((t) => `<span class="tag">${t}</span>`).join('')}</div>
      <p class="notice" style="margin-top:14px">* ${BRAND.disclaimer}</p>
    </div>

    <div class="sec">
      <div class="sec-head"><h3>자격과 검증</h3></div>
      <div class="card">
        ${credRow('badge-check', `${p.license} 국가면허`, '등록 시 면허 원본을 확인해요')}
        ${credRow('shield', '신원 · 배상책임보험', BRAND.insurance)}
        ${credRow('users', '임상 경력', '경력·병원 정보는 면허·경력 검증 후 공개돼요')}
        ${credRow('file', '전문 교육 이수', '교육 이수 내역은 검증 후 공개돼요')}
      </div>
    </div>

    <div class="sec">
      <div class="sec-head"><h3>방문 안내</h3></div>
      <div class="card rows">
        ${row('방문 지역', `${p.areas.join(' · ')} (바로 예약)`)}
        ${row('가능 요일', `${daysLabel(p.days)}요일`)}
        ${row('가장 빠른 일정', '프로필 심사 후 안내')}
        ${row('첫 방문 평가', '무료 · 40분 (휴대폰 번호 기준 1회)')}
        ${row('방문 재활', `60분 · ${won(BRAND.price)}원`)}
        ${row('10회 이용권', `${won(BRAND.pack10)}원 · 완주 시 ${won(BRAND.reward)}P`)}
        ${row('취소·환불', BRAND.refund)}
      </div>
    </div>

    <div class="sec">
      <div class="sec-head"><h3>기록으로 이어져요</h3></div>
      <div class="card">
        ${credRow('activity', '평가 → 회차 기록', '첫 평가 결과와 회차별 운동·반응이 기록 탭에 쌓여요')}
        ${credRow('chat', '선생님 채팅', '예약이 확정되면 방문 전 궁금한 점부터 방문 후 운동 질문까지 선생님과 앱에서 직접 이야기해요')}
        ${credRow('users', '보호자 리포트', '재평가 때 변화를 정리해 가족과 공유할 수 있어요')}
      </div>
    </div>

    <div class="sec">
      <div class="sec-head"><div><h3>보호자 후기</h3><p>실제 방문 후기에만 남겨요</p></div></div>
      ${revs.length
    ? `<div class="card" style="padding:14px 16px;margin-bottom:10px;display:flex;align-items:center;justify-content:space-between;gap:10px"><b style="font-size:1rem;color:var(--navy)">별점 ${rsum.avgStars} / 5</b><span style="font-size:.82rem;color:var(--sub);font-weight:700">후기 ${rsum.count}개 · 운영 확인 완료</span></div>`
      + revs.slice(0, 5).map(reviewCardHtml).join('')
    : `<div class="rec-empty">
        <h3>첫 방문 후기가 곧 쌓여요</h3>
        <p>평가와 회차 기록이 쌓이면 여기에 보여드려요. 가짜 후기와 별점은 만들지 않습니다.</p>
      </div>`}
    </div>

    <div class="sec">
      <div class="sec-head"><div><h3>왜 이 선생님인지</h3><p>검증된 정보만으로 정리했어요</p></div></div>
      <div class="card">
        ${credRow('pin', `${p.areas.join(' · ')} 방문 가능`, '선택하신 방문 지역과 일치해요')}
        ${credRow('activity', `${p.fieldLabel} 전문`, '선택하신 재활 분야와 맞아요')}
        ${credRow('calendar', `${daysLabel(p.days)}요일 방문 가능`, '예약할 때 가능한 요일만 열려요')}
        ${credRow('badge-check', `${p.license} 국가면허`, '면허 원본 확인 · 배상책임보험 가입')}
      </div>
    </div>

    <p class="notice" style="margin-top:18px">선생님 프로필은 면허·경력 검증이 끝나면 검증된 사진과 정보로 표시돼요.</p>
  </div>

  <div class="detail-end" aria-hidden="true" style="height:96px"></div>`;
}

export function mount(el, ctx, id) {
  loadReviews(ctx, false).then((r) => { if (r && r.ok && !r.cached && !r.loading) ctx.rerenderSoon(); });
  const p = partnerOf(id);
  const fav0 = ctx.state.favs.has(p.id);
  const chatOpen = ctx.chatOpen();

  ctx.setFixed(`<div class="cta-bar"><div class="detail-cta">
    <button class="heartbtn" type="button" data-act="fav" aria-pressed="${fav0}" aria-label="찜하기">${icon(fav0 ? 'heart-fill' : 'heart', { size: 23, stroke: 2 })}</button>
    <button class="btn line" type="button" data-act="chat">${icon(chatOpen ? 'chat' : 'lock', { size: 18, stroke: 2 })}선생님 채팅</button>
    <button${p.status==='심사 중'?' disabled':''} class="btn" type="button" data-act="book">${p.status==='심사 중'?'심사 완료 후 예약 가능':'예약하기'}</button>
  </div></div>`);

  const bar = document.querySelector('#fixed .detail-cta');
  bar?.addEventListener('click', (e) => {
    const b = e.target.closest('[data-act]');
    if (!b) return;
    const act = b.dataset.act;
    if (act === 'fav') {
      const on = !ctx.state.favs.has(p.id);
      if (on) ctx.state.favs.add(p.id); else ctx.state.favs.delete(p.id);
      ctx.save();
      b.classList.toggle('is-on', on);
      b.setAttribute('aria-pressed', String(on));
      b.innerHTML = icon(on ? 'heart-fill' : 'heart', { size: 23, stroke: 2 });
      ctx.toast(on ? '찜한 선생님에 담았어요' : '찜을 해제했어요');
    } else if (act === 'chat') {
      if (ctx.chatOpen() && ctx.state.reservation.partnerId === p.id) ctx.go('chat', { push: true });
      else if (ctx.chatOpen()) ctx.go('chat', { push: true });
      else ctx.sheets.openLockedChat(ctx);
    } else if (act === 'book') {
      ctx.state.booking = { ...ctx.state.booking, partnerId: p.id, step: 1, product: ctx.state.booking.product || 'eval', dateIso: '', time: null, agree: false };
      ctx.go('booking', { push: true });
    }
  });

  el.addEventListener('click', (e) => {
    const b = e.target.closest('[data-act]');
    if (!b) return;
    if (b.dataset.act === 'back') ctx.back('find');
    else if (b.dataset.act === 'share') {
      const url = location.href;
      if (navigator.clipboard?.writeText) navigator.clipboard.writeText(url).then(() => ctx.toast('주소를 복사했어요')).catch(() => ctx.toast('주소를 복사하지 못했어요'));
      else ctx.toast('주소를 복사하지 못했어요');
    }
  });
}
