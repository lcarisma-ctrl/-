// 똑똑쌤 v238 — 문토(Munto) 5인 수석 벤치마크 P0 공통 UI
//  · statusChips() — 리스트 상태 필터 칩 + 개수 (선택 = 다크 필 #191F28 + 흰 글자, 44px 터치, tabular-nums)
//  · emptyState()  — 빈 상태 규격 (44pt tint 원형 아이콘 → 제목 17 Bold → 안내 14 --cap → 단일 CTA 48px + 보조 텍스트 링크)
//  · 검색 필터·옵션 선택은 기존 블루 tint(#EAF3FF + #1B64DA) 문법을 그대로 둔다(2문법 분리).

function escHtml(v) {
  return String(v == null ? '' : v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}
function escAttr(v) {
  return escHtml(v).replace(/'/g, '&#39;');
}

/* 리스트 상태 필터 칩 행
   items: [{ key, label, count, active }]
   opts:  { id, label, attr }  — attr 기본 'schip' → 버튼에 data-schip="key" */
export function statusChips(items, opts = {}) {
  const o = opts || {};
  const id = o.id ? ` id="${escAttr(o.id)}"` : '';
  const label = escAttr(o.label || '상태 필터');
  const attr = escAttr(o.attr || 'schip');
  const list = Array.isArray(items) ? items : [];
  const btns = list.map((it) => {
    const on = !!it.active;
    const n = Number(it.count) || 0;
    return `<button class="status-chip${on ? ' is-on' : ''}" type="button" role="tab" aria-selected="${on ? 'true' : 'false'}" tabindex="${on ? '0' : '-1'}" data-${attr}="${escAttr(it.key)}">${escHtml(it.label)}<span class="status-chip-n">${n}</span></button>`;
  }).join('');
  return `<div class="status-chips"${id} role="tablist" aria-label="${label}">${btns}</div>`;
}

/* 빈 상태 규격
   o: { id, cls, aria, icon(미리 그린 svg 문자열), title, desc, cta:{act,label,extra}, links:[{act,label,extra}] } */
export function emptyState(o) {
  const x = o || {};
  const id = x.id ? ` id="${escAttr(x.id)}"` : '';
  const cls = x.cls ? ' ' + escAttr(x.cls) : '';
  const aria = x.aria ? ` aria-label="${escAttr(x.aria)}"` : '';
  const icon = x.icon ? `<span class="es-ic" aria-hidden="true">${x.icon}</span>` : '';
  const cta = x.cta
    ? `<button class="btn es-cta" type="button" data-act="${escAttr(x.cta.act || '')}"${x.cta.extra || ''}>${escHtml(x.cta.label)}</button>`
    : '';
  const links = (Array.isArray(x.links) ? x.links : []).map((l) => `<button class="es-link" type="button" data-act="${escAttr(l.act || '')}"${l.extra || ''}>${escHtml(l.label)}</button>`).join('');
  return `<div class="empty-state${cls}"${id}${aria}>`
    + icon
    + `<h3>${escHtml(x.title || '')}</h3>`
    + `<p>${escHtml(x.desc || '')}</p>`
    + (x.extra || '')
    + cta + links + '</div>';
}

/* 상태 필터 칩 키보드 이동(좌우 화살표·Home·End) — 컨테이너에 한 번 바인딩 */
export function bindChipKeys(container, onPick) {
  if (!container) return;
  container.addEventListener('keydown', (e) => {
    const keys = ['ArrowLeft', 'ArrowRight', 'Home', 'End'];
    if (!keys.includes(e.key)) return;
    const btns = Array.from(container.querySelectorAll('[role="tab"]'));
    if (!btns.length) return;
    const cur = btns.findIndex((b) => b.getAttribute('aria-selected') === 'true');
    let next = cur < 0 ? 0 : cur;
    if (e.key === 'ArrowLeft') next = (cur - 1 + btns.length) % btns.length;
    else if (e.key === 'ArrowRight') next = (cur + 1) % btns.length;
    else if (e.key === 'Home') next = 0;
    else if (e.key === 'End') next = btns.length - 1;
    e.preventDefault();
    const b = btns[next];
    if (b && typeof onPick === 'function') onPick(b);
  });
}
