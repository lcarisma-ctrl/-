import { icon, bustSVG } from '../icons.js';
import { BRAND, PARTNERS, REGIONS, CONDS, FILTERS, SORTS, daysLabel, won } from '../data.js';

export const title = '선생님 찾기 — 똑똑쌤';

export function filtered(ctx) {
  const f = ctx.state.find;
  let list = PARTNERS.slice();
  if (f.favOnly) list = list.filter((p) => ctx.state.favs.has(p.id));
  if (f.region !== 'all') { const rl = ctx.region(f.region).label; list = list.filter((p) => p.areas.includes(rl)); }
  if (f.cond !== '전체') list = list.filter((p) => p.field === f.cond);
  const q = (f.q || '').trim();
  if (q) list = list.filter((p) => `${p.name} ${p.field} ${p.fieldLabel} ${p.license} ${p.tags.join(' ')}`.includes(q));
  // 성별·경력·요일·시간대 값은 면허·경력 검증 후 공개 — 고른 필터가 있으면 검증 전 안내
  const unverified = f.gender !== '전체' || f.career !== '전체' || f.day !== '전체' || f.time !== '전체';
  if (unverified) return { list: [], unverified: true };
  if (f.sort === 'name') list.sort((a, b) => a.name.localeCompare(b.name, 'ko'));
  return { list, unverified: false };
}

function card(p, ctx) {
  const fav = ctx.state.favs.has(p.id);
  return `
  <article class="tcard" data-act="tcard" data-id="${p.id}" role="button" tabindex="0" aria-label="${p.name} 상세 보기">
    <div class="top">
      <span class="ph"><span class="avabox" style="width:92px;height:116px;border-radius:16px">${bustSVG()}</span></span>
      <div class="who">
        <div class="name">${p.name}<span class="badge">${p.license}</span></div>
        <div class="field"><b>${p.fieldLabel}</b> · ${p.status}<br>${p.areas.join(' · ')} · ${daysLabel(p.days)} 가능</div>
        <div class="verify">${icon('badge-check', { size: 14, stroke: 2 })}면허 검증 · 배상책임보험 가입</div>
      </div>
      <button class="heart" type="button" data-fav="${p.id}" aria-pressed="${fav}" aria-label="${p.name} 찜하기">${icon('heart', { size: 22, stroke: 2 })}</button>
    </div>
    <div class="tags">${p.tags.map((t) => `<span class="tag">${t}</span>`).join('')}</div>
    <div class="foot">
      <span class="next"><i></i>프로필 심사   중· 심사 완료 후 예약 가능</span>
      <span class="price">${won(BRAND.price)}원 <small>/ 60분</small></span>
    </div>
  </article>`;
}

export function html(ctx) {
  const f = ctx.state.find;
  const { list, unverified } = filtered(ctx);
  const activeFilters = Object.keys(FILTERS).filter((k) => f[k] !== '전체').length;

  const regionChips = REGIONS.map((r) => `<button class="chip" type="button" data-region="${r.id}" aria-pressed="${f.region === r.id}">${r.label}${r.sub ? `<small>${r.sub}</small>` : ''}</button>`).join('');
  const condChips = [{ id: '전체', label: '전체 분야' }, ...CONDS].map((c) => `<button class="chip" type="button" data-cond="${c.id}" aria-pressed="${f.cond === c.id}">${c.label}</button>`).join('');

  let listHTML = '';
  if (unverified) {
    listHTML = `<div class="empty-box"><h3>검증 후 공개되는 조건이에요</h3>`
      + '<p>성별·경력·가능 요일 조건은 선생님의 면허와 경력을 검증한 뒤 공개돼요. 지금은 지역과 분야로 찾아보세요.</p>'
      + '<button class="btn soft" type="button" data-act="reset">조건 초기화하기</button></div>';
  } else if (!list.length) {
    const msg = f.cond === '소아 재활'
      ? '소아 재활 선생님은 모집 중이에요. 상담 탭에서 카카오로 문의하거나 전화 문의를 남겨 주세요.'
      : '필터를 줄이거나 다른 지역을 골라 보세요.';
    listHTML = `<div class="empty-box"><h3>조건에 맞는 선생님이 없어요</h3><p>${msg}</p>`
      + '<button class="btn soft" type="button" data-act="reset">조건 초기화하기</button></div>';
  } else {
    listHTML = list.map((p) => card(p, ctx)).join('');
  }

  const sortLabel = (SORTS.find((s) => s.id === f.sort) || SORTS[0]).label;

  return `
  <div class="topbar">
    <span class="ttl">선생님 찾기</span>
    <div class="spacer"></div>
    <button class="iconbtn" type="button" data-act="favonly" aria-label="찜한 선생님만 보기" aria-pressed="${f.favOnly}" style="${f.favOnly ? 'color:var(--red)' : ''}">${icon('heart', { size: 23, stroke: 2 })}</button>
  </div>
  <div class="pad" style="padding-top:6px">
    <label class="search">${icon('search', { size: 20, stroke: 2 })}
      <input id="findQ" type="search" placeholder="선생님 이름, 분야로 검색" aria-label="선생님 검색" value="${f.q.replace(/"/g, '&quot;')}">
    </label>
    <div style="height:16px"></div>
    <div class="chips" role="group" aria-label="지역 선택">${regionChips}</div>
    <div class="chips" role="group" aria-label="분야 선택" style="margin-top:2px">${condChips}</div>
    <div class="find-tools">
      <span class="result-count">선생님 <b>${list.length}명</b></span>
      <button class="filter-btn" type="button" data-act="filter">${icon('sliders', { size: 16, stroke: 2 })}필터${activeFilters ? `<span class="cnt">${activeFilters}</span>` : ''}</button>
      <button class="sort-btn" type="button" data-act="sort">${sortLabel}${icon('chev-down', { size: 15, stroke: 2 })}</button>
    </div>
    <div id="teacherList" style="margin-top:12px">${listHTML}</div>
    <p class="notice" style="margin-top:18px">일산동구·파주는 바로 예약할 수 있어요. 덕양구·일산서구는 오픈 알림을 신청하면 예약이 열리는 즉시 알려드립니다. 선생님 프로필은 면허·경력 검증이 끝나면 실제 정보로 표시돼요.</p>
  </div>`;
}

export function mount(el, ctx) {
  const q = el.querySelector('#findQ');
  if (q) {
    q.addEventListener('input', () => {
      ctx.state.find.q = q.value;
      clearTimeout(mount._t);
      mount._t = setTimeout(() => ctx.rerender(), 180);
    });
  }

  el.addEventListener('click', (e) => {
    const fav = e.target.closest('[data-fav]');
    if (fav) {
      e.stopPropagation();
      const id = fav.dataset.fav;
      if (ctx.state.favs.has(id)) { ctx.state.favs.delete(id); ctx.toast('찜을 해제했어요'); }
      else { ctx.state.favs.add(id); ctx.toast('찜한 선생님에 담았어요'); }
      ctx.save();
      ctx.rerender();
      return;
    }
    const act = e.target.closest('[data-act]');
    if (act) {
      const a = act.dataset.act;
      if (a === 'favonly') { ctx.state.find.favOnly = !ctx.state.find.favOnly; ctx.rerender(); }
      else if (a === 'filter') ctx.sheets.openFilter(ctx);
      else if (a === 'sort') ctx.sheets.openSort(ctx);
      else if (a === 'reset') {
        ctx.state.find = { ...ctx.state.find, cond: '전체', region: 'all', q: '', favOnly: false, gender: '전체', career: '전체', day: '전체', time: '전체' };
        ctx.rerender();
      } else if (a === 'tcard') ctx.go(`detail/${act.dataset.id}`, { push: true });
      return;
    }
    const chip = e.target.closest('[data-region],[data-cond]');
    if (chip) {
      if (chip.dataset.region) ctx.state.find.region = chip.dataset.region;
      if (chip.dataset.cond) ctx.state.find.cond = chip.dataset.cond;
      ctx.rerender();
    }
  });

  el.addEventListener('keydown', (e) => {
    if (e.key !== 'Enter' && e.key !== ' ') return;
    const c = e.target.closest('.tcard');
    if (c) { e.preventDefault(); c.click(); }
  });
}
