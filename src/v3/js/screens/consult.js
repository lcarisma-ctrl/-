import { icon, bustSVG } from '../icons.js';
import { BRAND, FAQ, INQ_TYPES, INQ_TIMES, PARTNERS, CONSULT_PLAN_LABEL, CONSULT_PARTS, CONSULT_GOALS } from '../data.js';
import { api } from '../core/api.js';
import { digits } from '../core/auth.js';
import { live } from '../core/live.js';

export const title = '상담 — 똑똑쌤';

const escA = (v) => String(v == null ? '' : v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

/* v176 — FAQ 검색 정규화: 소문자·공백 무시, 여러 낱말은 모두 포함(질문·답변 모두 대상) */
const normFaq = (v) => String(v == null ? '' : v).toLowerCase().replace(/\s+/g, '');
const faqTokens = (q) => String(q == null ? '' : q).trim().split(/\s+/).map(normFaq).filter(Boolean);
const faqMatches = (f, tokens) => { const hay = normFaq(`${f.q} ${f.a}`); return tokens.every((t) => hay.includes(t)); };

const fmtPhone = (raw) => {
  const d = digits(raw).slice(0, 11);
  if (d.length > 7) return `${d.slice(0, 3)}-${d.slice(3, 7)}-${d.slice(7)}`;
  if (d.length > 3) return `${d.slice(0, 3)}-${d.slice(3)}`;
  return d;
};

export function html(ctx) {
  const r = ctx.state.reservation;
  const p = PARTNERS.find((x) => x.id === r.partnerId) || PARTNERS[0];
  const loggedInUser = ctx.user().loggedIn;
  const c = ctx.state.consult;
  const teacher = c.teacherId ? PARTNERS.find((x) => x.id === c.teacherId) : null;
  /* v180 — 가격 버튼에서 넘어온 상품·금액 맥락(예: 10회 이용권 900,000원)을 상담 폼에 그대로 보여 준다 */
  const planLabel = c.planId ? CONSULT_PLAN_LABEL(c.planId) : '';
  const contextQ = String(c.contextQ || '').trim();
  const ctxBits = [teacher ? `${teacher.name} 관련 문의` : '', planLabel ? `${planLabel} 관련 문의` : ''].filter(Boolean);
  if (contextQ) ctxBits.push(`검색어 '${escA(contextQ)}'`);
  const ctxLine = ctxBits.join(' · ');
  const ctxTail = contextQ ? ' 맥락과 함께 전달돼요.' : '로 전달돼요.';

  const fq = (ctx.state.find && ctx.state.find.faqQ) || '';
  const fcat = ctx.state.faqCat || '전체';
  const faqCats = ['전체', '이용방법', '가격·이용권', '취소·환불', '지역'];
  const fTokens = faqTokens(fq);
  /* v182 — FAQ는 항상 전체를 그려 두고(조건에 맞지 않는 것만 hidden) 검색어를 지웠을 때 사라졌던 질문이 돌아오게 한다 */
  const faqVisible = (f) => (fcat === '전체' || f.cat === fcat) && (!fTokens.length || faqMatches(f, fTokens));
  const faqList = FAQ.slice();
  const faqShownCount = faqList.filter(faqVisible).length;
  let chatBlock = '';
  if (ctx.chatOpen()) {
    const srvMsgs = (live.chat.bookingId && live.chat.msgs) ? live.chat.msgs : [];
    const lastText = srvMsgs.length ? srvMsgs[srvMsgs.length - 1].text : (ctx.state.chat.messages.length ? ctx.state.chat.messages[ctx.state.chat.messages.length - 1].text : '대화를 시작해 보세요. 방문 전 궁금한 점을 남겨 주세요.');
    chatBlock = `<button class="chat-open-card" type="button" data-act="openchat" aria-label="${ctx.teacherAnd(p)} 채팅하기">
      <span class="ava">${bustSVG()}</span>
      <span class="body">
        <span class="nm">${p.name}<span class="badge">담당 선생님</span></span>
        <span class="last">${String(lastText).replace(/</g, '&lt;')}</span>
      </span>
      <span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span>
    </button>`;
  } else {
    const requested = loggedInUser && r.status === 'requested';
    const kg = ctx.user().kakaoGuest;
    chatBlock = `<div class="locked-card">
      <div class="lock-ic">${icon('lock', { size: 26, stroke: 2 })}</div>
      <h4>${kg ? '휴대폰 번호를 연결하면 선생님 채팅이 열려요' : (requested ? '예약 요청을 확인하고 있어요' : '예약 확정 후 선생님 채팅이 열려요')}</h4>
      <p>${kg
    ? '카카오 로그인됨 · 휴대폰 번호를 연결하면 예약 상태 확인과 선생님 채팅이 열려요. 그 전에는 카카오 채널이나 전화 문의로 먼저 물어보세요.'
    : (requested
      ? `${p.name}의 일정이 확정되면 이곳에서 1:1 채팅이 열려요. 그 전에는 카카오 채널이나 전화 문의로 먼저 물어보세요.`
      : '무료 평가 신청 전에는 카카오톡 채널 상담과 전화 문의 남기기로 먼저 물어보세요. 예약이 확정되면 담당 선생님과의 1:1 채팅이 열립니다.')}</p>
      <div class="lk-btns">
        <a class="btn" href="${BRAND.kakaoUrl}" target="_blank" rel="noopener" style="background:#FEE500;color:#191919">${icon('chat', { size: 18, stroke: 2 })}카카오톡 채널 상담</a>
        <button class="btn soft" type="button" data-act="toInquiry">${icon('file', { size: 18, stroke: 2 })}전화 문의 남기기</button>
      </div>
    </div>`;
  }

  const typeChips = INQ_TYPES.map((t) => `<button class="chip" type="button" data-inq-type="${t}" aria-pressed="${c.type === t}">${t}</button>`).join('');
  const timeOpts = INQ_TIMES.map((t) => `<option ${c.time === t ? 'selected' : ''}>${t}</option>`).join('');
  /* v191 — 전부 선택(Optional)인 운동 상담 참고 항목. 진단명·수술일 필수 입력이나 파일 업로드는 두지 않는다 */
  const partChips = CONSULT_PARTS.map((p) => `<button class="chip" type="button" data-inq-part="${p}" aria-pressed="${c.part === p}">${p}</button>`).join('');
  const goalChips = CONSULT_GOALS.map((g) => `<button class="chip" type="button" data-inq-goal="${g}" aria-pressed="${c.goal === g}">${g}</button>`).join('');
  const phaseOpts = [['', '선택 안 함'], ['1개월 미만', '1개월 미만'], ['1~3개월', '1~3개월'], ['3개월 이상', '3개월 이상'], ['수술 없음', '수술 없음']]
    .map(([v, l]) => `<option value="${v}"${String(c.phase || '') === v ? ' selected' : ''}>${l}</option>`).join('');
  const doctorOpts = [['', '선택 안 함'], ['있음', '있음 · 메모로 간단히 공유'], ['없음', '없음']]
    .map(([v, l]) => `<option value="${v}"${String(c.doctorNote || '') === v ? ' selected' : ''}>${l}</option>`).join('');
  const optionalBlock = `
      <div class="inq-opt" id="inqOptional">
        <p class="inq-opt-h">선택 입력 <small>비의료 운동 상담 참고 · 하나도 고르지 않아도 문의할 수 있어요</small></p>
        <div class="field"><label>관심 부위·상황 (선택)</label>
          <div class="inq-chips" role="group" aria-label="관심 부위·상황">${partChips}</div></div>
        <div class="field"><label for="inqPhase">운동 시작·수술 경과 시기 (선택)</label>
          <select id="inqPhase">${phaseOpts}</select></div>
        <div class="field"><label for="inqDoctor">담당 의사 안내·주의사항 유무 (선택)</label>
          <select id="inqDoctor">${doctorOpts}</select>
          <div id="inqDoctorMemoWrap" style="margin-top:8px"${c.doctorNote === '있음' ? '' : ' hidden'}>
            <input id="inqDoctorMemo" type="text" maxlength="80" placeholder="예) 계단 오르기 제한, 보조기 착용 중 (선택)" value="${escA(c.doctorMemo || '')}"></div>
        </div>
        <div class="field"><label>희망 목표 (선택)</label>
          <div class="inq-chips" role="group" aria-label="희망 목표">${goalChips}</div></div>
        <p class="inq-opt-note">선택 항목은 운동 상담 참고용이에요. 의료기관의 진단·처방을 대신하지 않는 방문 운동·회복 관리 서비스입니다.</p>
      </div>`;

  const form = `
    <div id="inqFormWrap" ${c.done ? 'hidden' : ''}>
      ${ctxLine ? `<div class="inq-context" id="inqContext">
        <p>${ctxLine}${ctxTail} 답변은 카카오 또는 대표님 전화로 드립니다.</p>
        <button type="button" data-act="clear-teacher" aria-label="문의 맥락 해제">맥락 해제</button>
      </div>` : ''}
      <div class="inq-types" role="group" aria-label="문의 유형">${typeChips}</div>
      <div class="field" id="fInqName"><label for="inqName">이름</label>
        <input id="inqName" type="text" placeholder="예) 홍길동" autocomplete="name" value="${c.name}">
        <p class="err">이름을 입력해 주세요</p></div>
      <div class="field" id="fInqPhone"><label for="inqPhone">대표님 전화를 받을 휴대폰 번호</label>
        <input id="inqPhone" type="tel" inputmode="numeric" placeholder="010-0000-0000" autocomplete="tel" value="${c.phone}">
        <p class="err">휴대폰 번호를 정확히 입력해 주세요</p></div>
      <div class="field"><label for="inqTime">통화 희망 시간</label>
        <select id="inqTime">${timeOpts}</select></div>
      <div class="field" id="fInqBody"><label for="inqBody">문의 내용</label>
        <textarea id="inqBody" rows="4" placeholder="예) 무릎 수술 후 회복 운동을 집에서 하고 싶어요. 방문 가능한지 궁금합니다.">${c.body}</textarea>
        <p class="err">문의 내용을 입력해 주세요</p></div>
      ${optionalBlock}
      <button class="agree" type="button" id="inqAgree" aria-pressed="${c.agree}" style="margin-bottom:14px">
        <span class="check">${icon('check', { size: 13, stroke: 3 })}</span>
        <span>연락을 위한 개인정보 수집에 동의해요
          <small>이름·휴대폰 번호는 문의 확인과 대표님 전화와 문의 관련 문자·알림톡 발송에만 사용합니다</small></span>
      </button>
      <button class="btn" type="button" id="inqSubmit">문의 남기기</button>
      <p class="notice" style="margin-top:14px;text-align:center">남긴 문의는 대표님이 확인한 뒤 남겨주신 번호로 전화드려요.<br>급하지 않은 문의는 카카오가 더 빨라요.</p>
    </div>`;

  const done = `
    <div id="inqDone" ${c.done ? '' : 'hidden'}>
      <div class="inq-done">
        <div class="mark">${icon('check-lg', { size: 30, stroke: 2.6 })}</div>
        <h3>문의를 남겼어요</h3>
        <p>${c.type}${teacher ? ` · ${teacher.name} 관련` : ''} 문의예요.<br>대표님이 확인한 뒤 남겨주신 번호로 직접 전화드리고, 간단한 내용은 카카오로 답해 드립니다.${c.lastId ? `<br>문의 번호 ${c.lastId}` : ''}</p>
        <a class="btn" href="${BRAND.kakaoUrl}" target="_blank" rel="noopener" style="background:#FEE500;color:#191919">${icon('chat', { size: 19, stroke: 2 })}카카오로 바로 문의하기</a>
        <button class="btn line" type="button" data-act="inqAgain" style="margin-top:9px">문의 내용 수정하기</button>
      </div>
    </div>`;

  /* v174 — 예약 진입이 막힌 이유(모든 선생님 프로필 심사 중)를 상담 화면 첫머리에 분명히 안내 */
  const reviewNotice = !ctx.hasBookable()
    ? `<div class="card" id="consultReviewNotice" role="note" style="margin:14px 20px 0;padding:14px 16px;border:1px solid var(--blue-ring);background:var(--blue-soft)">`
      + '<b style="display:block;font-size:.9rem;color:var(--navy);line-height:1.5">현재 선생님 프로필 심사 중이라 상담 문의만 먼저 받고 있어요</b>'
      + '<p style="margin:5px 0 0;font-size:.82rem;color:var(--sub);line-height:1.6">프로필 심사가 끝나면 예약·결제가 열려요. 아래 문의 남기기나 카카오 채널로 먼저 문의해 주세요.</p></div>'
    : '';

  return `
  <div class="topbar">
    <span class="ttl">상담</span>
    <div class="spacer"></div>
    <button class="iconbtn" type="button" data-act="noti" aria-label="알림">${icon('bell', { size: 23, stroke: 2 })}</button>
  </div>

  ${reviewNotice}
  <div class="chat-sec">
    <div class="sec-head"><div><h3>선생님 채팅</h3><p>예약이 확정되면 담당 선생님과 방문·운동을 직접 이야기해요</p></div></div>
    ${chatBlock}
  </div>

  <div class="sec-head consult-sec" style="margin:34px 20px 0"><div><h3>고객센터</h3><p>가격·결제·환불·예약 문의는 이곳으로</p></div></div>
  <a class="kakao-card" href="${BRAND.kakaoUrl}" target="_blank" rel="noopener" style="margin-top:14px">
    <p class="k-eyebrow">가장 빠른 문의</p>
    <h2>대부분의 문의는<br>카톡으로 해결돼요</h2>
    <p>가격·지역·방문 가능 여부, 어떤 재활이 맞는지까지 편하게 물어보세요. 선생님이 여럿이어도 고객센터 문의 창구는 이곳 하나로 모입니다.</p>
    <span class="k-btn">${icon('chat', { size: 20, stroke: 2 })}카카오로 문의하기</span>
    <p style="margin:10px 0 0;font-size:.75rem;font-weight:700;color:#4D4300;text-align:center">공식 채널 ${BRAND.kakaoId}</p>
  </a>

  <div class="callback-note">
    <span class="ic">${icon('phone', { size: 20, stroke: 2 })}</span>
    <div><b>전화 상담은 운영하지 않아요</b>
    <p>대신 아래에 문의를 남겨 주시면, 대표님이 내용을 확인한 뒤 남겨주신 번호로 직접 전화드립니다.</p></div>
  </div>

  <div class="pad" style="padding-top:6px">
    <div class="sec" id="inquiry">
      <div class="sec-head"><div><h3>문의 남기기</h3><p>대표님이 확인 후 전화드릴게요</p></div></div>
      ${form}
      ${done}
    </div>
    <div class="sec" id="faq">
      <div class="sec-head"><div><h3>자주 묻는 질문</h3><p>궁금한 내용을 검색해 보세요</p></div></div>
      <label class="search">${icon('search', { size: 20, stroke: 2 })}
        <input id="faqQ" type="search" placeholder="예) 환불, 가격, 지역" aria-label="자주 묻는 질문 검색" value="${fq.replace(/"/g, '&quot;')}">
      </label>
      <div class="chips" role="group" aria-label="질문 분류" style="margin-top:6px">${faqCats.map((c) => `<button class="chip" type="button" data-faq-cat="${c}" aria-pressed="${fcat === c}">${c}</button>`).join('')}</div>
      <div class="faq" id="faqList">
        ${faqList.map((f) => `<details data-faq-i="${FAQ.indexOf(f)}"${faqVisible(f) ? '' : ' hidden'}><summary aria-expanded="false">${f.q}<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></summary><div class="faq-a"><p>${f.a}</p></div></details>`).join('')}
        <p class="notice" id="faqEmpty" style="padding:12px 4px"${faqShownCount ? ' hidden' : ''}>검색 결과가 없어요. 카카오톡 채널로 직접 물어보세요.</p>
      </div>
      <div style="display:grid;gap:8px;margin-top:14px">
        <button class="btn soft" type="button" data-act="callback">${icon('phone', { size: 18, stroke: 2 })}전화 문의 남기기</button>
        ${ctx.user().loggedIn ? `<button class="btn line" type="button" data-act="notifpreview">${icon('bell', { size: 18, stroke: 2 })}알림 문구 미리보기</button>` : ''}
      </div>
    </div>
  </div>`;
}

export function mount(el, ctx) {
  const c = ctx.state.consult;
  /* v173 — FAQ 접이식 토글: aria-expanded 를 실제 열림 상태와 맞춘다(키보드·스크린리더 포함) */
  el.querySelectorAll('#faq details').forEach((d) => {
    const s = d.querySelector('summary');
    if (!s) return;
    const sync = () => s.setAttribute('aria-expanded', d.open ? 'true' : 'false');
    sync();
    d.addEventListener('toggle', sync);
  });

  el.addEventListener('input', (e) => {
    const t = e.target;
    if (t.id === 'inqName') c.name = t.value;
    else if (t.id === 'inqPhone') { c.phone = fmtPhone(t.value); t.value = c.phone; }
    else if (t.id === 'inqBody') c.body = t.value;
    else if (t.id === 'inqDoctorMemo') c.doctorMemo = t.value;
  });
  el.addEventListener('change', (e) => {
    if (e.target.id === 'inqTime') c.time = e.target.value;
    else if (e.target.id === 'inqPhase') c.phase = e.target.value;
    else if (e.target.id === 'inqDoctor') {
      c.doctorNote = e.target.value;
      const w = el.querySelector('#inqDoctorMemoWrap');
      if (w) w.hidden = c.doctorNote !== '있음';
      if (c.doctorNote !== '있음') { c.doctorMemo = ''; const m = el.querySelector('#inqDoctorMemo'); if (m) m.value = ''; }
    }
  });
  /* v176 — FAQ 검색은 화면을 통째로 다시 그리지 않고 목록만 바로 걸러낸다(한글 입력 중 조합·커서·스크롤 유지)
     질문·본문 모두 검색, 공백 무시, 여러 낱말 모두 포함, 결과 0건 안내·지우기까지 즉시 반영 */
  const applyFaqFilter = () => {
    const q = (ctx.state.find && ctx.state.find.faqQ) || '';
    const tokens = faqTokens(q);
    const cat = ctx.state.faqCat || '전체';
    const wrapEl = el.querySelector('#faqList');
    if (!wrapEl) return;
    let shown = 0;
    wrapEl.querySelectorAll('details').forEach((d) => {
      const idx = Number(d.dataset.faqI);
      const f = FAQ[idx];
      const ok = !!f && (cat === '전체' || f.cat === cat) && (!tokens.length || faqMatches(f, tokens));
      d.hidden = !ok;
      if (ok) shown += 1;
    });
    const empty = el.querySelector('#faqEmpty');
    if (empty) empty.hidden = shown > 0;
  };
  applyFaqFilter();
  el.addEventListener('input', (e) => {
    if (e.target.id === 'faqQ') {
      ctx.state.find.faqQ = e.target.value;
      applyFaqFilter();
    }
  });
  el.addEventListener('search', (e) => {
    if (e.target && e.target.id === 'faqQ') { ctx.state.find.faqQ = e.target.value; applyFaqFilter(); }
  });

  const validate = (wrapId, inputId, test) => {
    const w = el.querySelector(`#${wrapId}`); const i = el.querySelector(`#${inputId}`);
    if (!w || !i) return true;
    const ok = test(i.value.trim());
    w.classList.toggle('invalid', !ok);
    return ok;
  };

  el.addEventListener('click', (e) => {
    const b = e.target.closest('[data-act]');
    if (b) {
      const a = b.dataset.act;
      if (a === 'noti') ctx.sheets.openNotifs(ctx);
      else if (a === 'openchat') ctx.go('chat', { push: true });
      /* v173 — data-act 버튼은 여기서 모두 처리된다: callback·notifpreview 분기가 아래에 있어 닿지 못하던 문제 수정 */
      else if (a === 'callback') ctx.sheets.openCallback(ctx);
      else if (a === 'notifpreview') ctx.sheets.openNotifPreview(ctx);
      else if (a === 'toInquiry') {
        const t = el.querySelector('#inquiry');
        if (t) t.scrollIntoView({ behavior: 'smooth', block: 'start' });
      } else if (a === 'clear-teacher') {
        /* v191 — 검색어 맥락까지 함께 해제(프리필로 채워진 본문은 비운다) */
        if (c.contextQ) {
          const pre = `[${c.contextQ}] 수술 후 회복 운동 상담을 원해요.`;
          if (c.body === pre) c.body = '';
          c.contextQ = '';
        }
        c.teacherId = null; c.planId = '';
        /* v181 — 상품(가격 카드) 맥락으로 바뀜 유형은 맥락을 해제할 때 기본 유형으로 되돌린다 */
        if (c.type === '가격·이용권') c.type = '첫 방문 평가';
        ctx.toast('문의 맥락을 해제했어요'); ctx.rerender();
      } else if (a === 'inqAgain') {
        c.done = false; ctx.save(); ctx.rerender();
      }
      return;
    }
    const fcatB = e.target.closest('[data-faq-cat]');
    if (fcatB) { ctx.state.faqCat = fcatB.dataset.faqCat; ctx.rerender(); return; }
    const type = e.target.closest('[data-inq-type]');
    if (type) { c.type = type.dataset.inqType; ctx.rerender(); return; }
    /* v191 — 선택(Optional) 참고 칩: 화면을 다시 그리지 않고 선택 상태만 바꿔 스크롤을 유지한다 */
    const partChip = e.target.closest('[data-inq-part]');
    if (partChip) {
      const v = partChip.dataset.inqPart;
      c.part = c.part === v ? '' : v;
      el.querySelectorAll('[data-inq-part]').forEach((x) => x.setAttribute('aria-pressed', String(x.dataset.inqPart === c.part)));
      return;
    }
    const goalChip = e.target.closest('[data-inq-goal]');
    if (goalChip) {
      const v = goalChip.dataset.inqGoal;
      c.goal = c.goal === v ? '' : v;
      el.querySelectorAll('[data-inq-goal]').forEach((x) => x.setAttribute('aria-pressed', String(x.dataset.inqGoal === c.goal)));
      return;
    }
    const cb = e.target.closest('[data-act="callback"]');
    if (cb) { ctx.sheets.openCallback(ctx); return; }
    const np = e.target.closest('[data-act="notifpreview"]');
    if (np) { ctx.sheets.openNotifPreview(ctx); return; }
    const agree = e.target.closest('#inqAgree');
    if (agree) {
      c.agree = !c.agree;
      agree.setAttribute('aria-pressed', String(c.agree));
      return;
    }
    if (e.target.closest('#inqSubmit')) {
      if (ctx.state._inqBusy) return;
      const okName = validate('fInqName', 'inqName', (v) => v.length >= 2);
      const okPhone = validate('fInqPhone', 'inqPhone', (v) => /^01[0-9]-?\d{3,4}-?\d{4}$/.test(v.replace(/\s/g, '')));
      const okBody = validate('fInqBody', 'inqBody', (v) => v.length >= 5);
      if (!okName || !okPhone || !okBody) { ctx.toast('입력하지 않은 항목을 확인해 주세요'); return; }
      if (!c.agree) { ctx.toast('연락을 위한 개인정보 동의가 필요해요'); return; }
      const teacher = c.teacherId ? PARTNERS.find((x) => x.id === c.teacherId) : null;
      const planLabel = c.planId ? CONSULT_PLAN_LABEL(c.planId) : '';
      /* v191 — 선택 항목은 고른 것만 참고로 덧붙인다(고르지 않아도 문의는 그대로 전송) */
      const opts = [];
      if (c.part) opts.push(`관심 부위 ${c.part}`);
      if (c.phase) opts.push(`경과 시기 ${c.phase}`);
      if (c.doctorNote === '있음') opts.push(`담당 의사 안내 있음${String(c.doctorMemo || '').trim() ? `(${String(c.doctorMemo).trim().slice(0, 40)})` : ''}`);
      else if (c.doctorNote === '없음') opts.push('담당 의사 안내 없음');
      if (c.goal) opts.push(`희망 목표 ${c.goal}`);
      const optText = opts.length ? ` [참고 · ${opts.join(' · ')}]` : '';
      const bodyText = `${teacher ? `[${teacher.name} 관련] ` : ''}${planLabel ? `[${planLabel} 관련] ` : ''}${c.body.trim()}${optText}`;
      const payload = {
        name: c.name.trim().slice(0, 40), phone: digits(c.phone),
        region: '', symptoms: `[전화 문의] ${bodyText}`.slice(0, 200), wishTime: `${c.type} · ${c.time}`.slice(0, 80),
        passId: 'consult', passName: '전화 문의', field: c.type.slice(0, 80), note: bodyText.slice(0, 300),
        localNo: '', source: 'consult',
      };
      ctx.state._inqBusy = true;
      const btn = e.target.closest('#inqSubmit');
      if (btn) { btn.disabled = true; btn.textContent = '문의 보내는 중…'; }
      api.intakeBooking(payload).then((d) => {
        ctx.state._inqBusy = false;
        c.done = true; c.lastId = (d && d.id) || '';
        ctx.save();
        ctx.toast('문의를 남겼어요. 대표님이 확인 후 전화드려요');
        ctx.rerender();
        const t = document.getElementById('inquiry');
        if (t) t.scrollIntoView({ block: 'start' });
      }).catch((err) => {
        ctx.state._inqBusy = false;
        if (btn) { btn.disabled = false; btn.textContent = '문의 남기기'; }
        const code = (err && err.code) || '';
        if (code === 'network' || code === 'timeout') ctx.toast('인터넷 연결을 확인해 주세요. 문의가 보내지지 않았어요');
        else if (code === 'invalid_phone') ctx.toast('휴대폰 번호를 다시 확인해 주세요');
        else if (code === 'name_required') ctx.toast('이름을 2자 이상 입력해 주세요');
        else ctx.toast('문의를 보내지 못했어요. 잠시 뒤 다시 시도해 주세요');
      });
    }
  });
}
