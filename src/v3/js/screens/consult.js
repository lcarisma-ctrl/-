import { icon } from '../icons.js';
import { BRAND, FAQ, INQ_TYPES, INQ_TIMES, PARTNERS, CONSULT_PLAN_LABEL, CONSULT_PROGRAM, CONSULT_PARTS, CONSULT_GOALS, PROXY_RELATIONS, PROXY_AGE_BANDS, PROXY_TARGET_REGIONS, PROXY_CONSENT_TEXT, SUPPORT_TEL, consultPrefillFor, avatarHtml, supplyState, SUPPLY_STATE, condLabelOf, FREE_EVAL_SENTENCE } from '../data.js';
import { api } from '../core/api.js';
import { digits } from '../core/auth.js';
import { live } from '../core/live.js';
import { AI_QUICK, AI_GREETING, AI_NOTICE_LEAD, AI_NOTICE_BODY, AI_TEAM_BTN, aiReply } from '../ai-helper.js';

export const title = '상담 — 똑똑쌤';
const RM = !!(typeof window !== 'undefined' && window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);

const escA = (v) => String(v == null ? '' : v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
/* v197 — 선택 입력(민감정보 포함) 안전 처리: 태그 문자 제거·공백 정리·길이 제한 후에만 저장·전송한다 */
const clean197 = (v, n) => String(v == null ? '' : v).replace(/[<>]/g, '').replace(/\s+/g, ' ').trim().slice(0, n || 40);

/* v176 — FAQ 검색 정규화: 소문자·공백 무시, 여러 낱말은 모두 포함(질문·답변 모두 대상) */
const normFaq = (v) => String(v == null ? '' : v).toLowerCase().replace(/\s+/g, '');
const faqTokens = (q) => String(q == null ? '' : q).trim().split(/\s+/).map(normFaq).filter(Boolean);
const faqMatches = (f, tokens) => { const hay = normFaq(`${f.q} ${f.a}`); return tokens.every((t) => hay.includes(t)); };

/* v227 — 똑똑쌤 AI 도우미 방: 말풍선 1개(사용자=오른쪽 파란 버블, AI=왼쪽 스파크 아바타) */
function aiBubble227(m) {
  if (!m) return '';
  if (m.who === 'me') {
    return `<div class="cr-msg226 me227" data-ai-who="me"><div class="cr-bubble226 me227"><p>${escA(m.text)}</p></div></div>`;
  }
  return `<div class="cr-msg226 ai227" data-ai-who="ai"><span class="cr226-av cr226-av--ai" aria-hidden="true">${icon('spark', { size: 18, stroke: 2 })}</span>`
    + `<div class="cr-bubble226 ai227"><b>똑똑쌤 AI 도우미</b><p>${escA(m.text)}</p>`
    + (m.medical ? `<a class="btn ai-119227" href="tel:119">${icon('phone', { size: 16, stroke: 2 })}119에 전화하기</a>` : '')
    + (m.toTeam ? `<button class="btn line ai-tobubble227" type="button" data-act="toTeamRoom">${icon('users', { size: 16, stroke: 2 })}${escA(AI_TEAM_BTN)}</button>` : '')
    + '</div></div>';
}

/* v228 — D-01: AI 방 입력창은 ctx.setFixed 로 .fixed-layer(탭바 위)에 고정한다 */
function aiCompose228Html() {
  return `
    <div class="ai-fixed228">
      <div class="ai-compose227" id="aiCompose227">
        <input id="aiInput227" type="text" placeholder="궁금한 점을 입력해 주세요" aria-label="질문 입력" autocomplete="off" maxlength="200">
        <button class="send ai-send227" type="button" data-act="aiSend" id="aiSend227" aria-label="보내기" disabled>${icon('send', { size: 21, stroke: 2 })}</button>
      </div>
    </div>`;
}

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
  /* v235 — 찾기 분야(조건)에서 상담으로 넘어온 맥락 */
  const fieldCtx = String(c.fieldCtx || '').trim();
  /* v192 — 기존 문의 본문 보호: 검색어 프리필과 다른 본문이 이미 있으면 덮어쓰지 않고 맥락 칩·‘문구 넣기’로만 반영 */
  const prefillQ = contextQ ? consultPrefillFor(contextQ) : '';
  const bodyNow = String(c.body || '');
  const ctxFillShown = !!contextQ && bodyNow.trim() !== prefillQ;
  /* v203 — 검색 맥락으로 자동 사전입력된 본문이면 '검색에서 자동으로 채워진 문구예요' 라벨 + 1탭 '비우기'를 보여 준다.
     직접 수정하거나 비우면 라벨이 사라지고, 다시 같아지면 다시 보인다 */
  const autoPrefill203 = !!contextQ && !!prefillQ && bodyNow.trim() === prefillQ;
  const ctxBits = [teacher ? `${teacher.name} 관련 문의` : '', planLabel ? `${planLabel} 관련 문의` : '', fieldCtx ? `${escA(fieldCtx)} 분야 문의` : ''].filter(Boolean);
  if (contextQ) ctxBits.push(`검색어: ${escA(contextQ)}`);
  const ctxLine = ctxBits.join(' · ');
  const ctxTail = contextQ ? ' 맥락과 함께 전달돼요.' : '로 전달돼요.';
  /* v242 — 뮤즈 P0-4: 상세·가격·홈·찾기 어디로 들어와도 같은 요약 칩(분야·프로그램·가격)이 보인다.
     값이 없는 진입(예: 상담팀 대화방 기본)은 기본값(전체 · 첫 방문 무료 평가 40분 · 무료 쿠폰)으로 같은 칩을 보여 준다. */
  const teacherField = teacher ? (condLabelOf(teacher.field) || teacher.fieldLabel || '') : '';
  const fieldChip = fieldCtx || teacherField || '전체';
  const progChip = CONSULT_PROGRAM(c.planId);
  const ctxChipsHtml = `<div class="inq-ctx-chips" id="inqCtxChips242" role="list" aria-label="상담 맥락 요약">`
    + `<span class="inq-ctx-chip" role="listitem" data-ctx="field"><i>분야</i>${escA(fieldChip)}</span>`
    + `<span class="inq-ctx-chip" role="listitem" data-ctx="program"><i>프로그램</i>${escA(progChip.name)}</span>`
    + `<span class="inq-ctx-chip" role="listitem" data-ctx="price"><i>가격</i>${escA(progChip.price)}</span>`
    + (teacher ? `<span class="inq-ctx-chip" role="listitem" data-ctx="teacher"><i>선생님</i>${escA(teacher.name)}</span>` : '')
    + '</div>';
  const proxyOn = !!c.proxy;
  /* v209 — 상담 폼 대폭 간소화: 이름·전화번호만 필수, 문의 내용·수술·진단 3칸은 기본 접힌 '추가 정보 입력(선택)' 아코디언으로 정리 */
  const baseOk207 = String(c.name || '').trim().length >= 2 &&
    /^01[0-9]-?\d{3,4}-?\d{4}$/.test(String(c.phone || '').trim().replace(/\s/g, ''));
  /* v209 — 추가 정보(선택) 아코디언: 기본 접힘, 값이 있거나 검색 맥락으로 본문이 채워지면 펼친 상태로 시작한다(사용자가 접으면 그 상태 유지) */
  const optFilled209 = !!(String(c.body || '').trim() || c.part || c.goal || String(c.surgeryKind || '').trim() || String(c.phase || '').trim() || String(c.doctorNote || '').trim() || String(c.doctorMemo || '').trim());
  /* v214 — '추가 정보 입력(선택)' 은 어떤 경로(홈 CTA·맥락·검색어)로 들어와도 기본 접힘. 사용자가 펼친 경우에만 연다 */
  const moreOpen209 = c._moreOpen209 != null ? !!c._moreOpen209 : false;
  /* v211 — 문의 폼 접힘: 기본은 접힌 1줄 버튼, '전화 문의 남기기'·맥락(검색어·상세 상담)·입력값이 있으면 펼친다 */
  const formOpen211 = c._formOpen211 != null ? !!c._formOpen211 : (optFilled209 || !!c.contextQ || !!fieldCtx);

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
    chatBlock = `<button class="chat-open-card" type="button" data-act="openchat" aria-label="${ctx.teacherAnd(p)} 상담하기">
      ${avatarHtml(p, { cls: 'm223 m223-54' })}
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
      <h4>${kg ? '휴대폰 번호를 연결하면 선생님 상담이 열려요' : (requested ? '예약 요청을 확인하고 있어요' : '예약 확정 후 선생님 상담이 열려요')}</h4>
      <p>${kg
    ? '카카오 로그인됨 · 휴대폰 번호를 연결하면 예약 상태 확인과 선생님 상담이 열려요. 그 전에는 카카오 채널이나 상담 신청으로 먼저 물어보세요.'
    : (requested
      ? `${p.name}의 일정이 확정되면 이곳에서 1:1 상담이 열려요. 그 전에는 카카오 채널이나 상담 신청으로 먼저 물어보세요.`
      : '예약 전에는 카카오톡 채널이나 상담 신청으로 먼저 물어보세요. 예약이 확정되면 담당 선생님과의 1:1 상담이 열립니다.')}</p>
    </div>`;
  }

  const typeChips = INQ_TYPES.map((t) => `<button class="chip" type="button" data-inq-type="${t}" aria-pressed="${c.type === t}">${t}</button>`).join('');
  const timeOpts = INQ_TIMES.map((t) => `<option ${c.time === t ? 'selected' : ''}>${t}</option>`).join('');
  /* v191 — 전부 선택(Optional)인 운동 상담 참고 항목. 진단명·수술일 필수 입력이나 파일 업로드는 두지 않는다 */
  const partChips = CONSULT_PARTS.map((p) => `<button class="chip" type="button" data-inq-part="${p}" aria-pressed="${c.part === p}">${p}</button>`).join('');
  const goalChips = CONSULT_GOALS.map((g) => `<button class="chip" type="button" data-inq-goal="${g}" aria-pressed="${c.goal === g}">${g}</button>`).join('');
  const phaseOpts = [['', '선택 안 함'], ['1개월 미만', '1개월 미만'], ['1~3개월', '1~3개월'], ['3개월 이상', '3개월 이상'], ['수술 없음', '수술 없음']]
    .map(([v, l]) => `<option value="${v}"${String(c.phase || '') === v ? ' selected' : ''}>${l}</option>`).join('');
  const doctorOpts = [['', '선택 안 함'], ['있음', '있음 · 아래에 적어 주세요'], ['없음', '없음']]
    .map(([v, l]) => `<option value="${v}"${String(c.doctorNote || '') === v ? ' selected' : ''}>${l}</option>`).join('');
  /* v197 — 상담 폼 선택(Optional) 3칸 신설: 수술·진단 종류 / 시기 / 의사 주의사항.
     셋 중 하나라도 입력하면 민감정보(건강정보) 수집·이용 별도 선택 동의가 필수로 연결된다(미입력이면 동의 없이 제출 가능). */
  const sensFilled197 = !!(String(c.surgeryKind || '').trim() || String(c.phase || '').trim() || String(c.doctorNote || '').trim() || String(c.doctorMemo || '').trim());
  const optionalBlock = `
      <div class="inq-opt" id="inqOptional">
        <p class="inq-opt-h">선택 입력 <small>비의료 운동 상담 참고 · 하나도 고르지 않아도 문의할 수 있어요</small></p>
        <div class="field"><label>관심 부위·상황 (선택)</label>
          <div class="inq-chips" role="group" aria-label="관심 부위·상황">${partChips}</div></div>
        <div class="field" id="fInqSurgeryKind"><label for="inqSurgeryKind">수술·진단 종류 (선택)</label>
          <input id="inqSurgeryKind" type="text" maxlength="40" autocomplete="off" placeholder="예) 무릎 인공관절 수술, 허리디스크 (모르면 비워 두세요)" value="${escA(c.surgeryKind || '')}"></div>
        <div class="field" id="fInqPhase"><label for="inqPhase">시기 (선택)</label>
          <select id="inqPhase">${phaseOpts}</select></div>
        <div class="field" id="fInqDoctor"><label for="inqDoctor">의사 주의사항 (선택)</label>
          <select id="inqDoctor">${doctorOpts}</select>
          <div id="inqDoctorMemoWrap" style="margin-top:8px"${c.doctorNote === '있음' ? '' : ' hidden'}>
            <input id="inqDoctorMemo" type="text" maxlength="40" aria-label="의사 주의사항 내용" placeholder="예) 계단 오르기 제한, 보조기 착용 중 (선택)" value="${escA(c.doctorMemo || '')}"></div>
        </div>
        <button class="agree${sensFilled197 ? ' is-req' : ''}" type="button" id="inqSensitiveConsent" aria-pressed="${!!c.sensitiveConsent}" aria-required="${sensFilled197 ? 'true' : 'false'}" style="margin:2px 0 12px">
          <span class="check">${icon('check', { size: 13, stroke: 3 })}</span>
          <span><span class="req" id="inqSensitiveReq"${sensFilled197 ? '' : ' hidden'} aria-hidden="true">*</span> 민감정보(건강정보) 수집·이용에 동의해요
            <small>수술·진단 종류, 시기, 의사 주의사항은 건강에 관한 민감정보예요. 하나라도 적으면 동의가 필요하고, 적지 않으면 동의하지 않아도 문의할 수 있어요. 동의하지 않아도 상담·예약 이용에 제한이 없어요.</small></span>
        </button>
        <div class="field"><label>희망 목표 (선택)</label>
          <div class="inq-chips" role="group" aria-label="희망 목표">${goalChips}</div></div>
        <p class="inq-opt-note">선택 항목은 운동 상담 참고용이에요. 수술·진단 종류·시기·의사 주의사항은 입력한 경우에만 별도 선택 동의와 함께 저장되고, 의료기관의 진단·처방을 대신하지 않는 방문 운동·회복 관리 서비스입니다.</p>
      </div>`;

  /* v192 — 보호자 대리 신청('가족이 대신 신청') ON일 때만 보이는 신청자 관계·방문 대상자 정보·본인 동의 확인 */
  const proxyFields = proxyOn ? `
      <div class="inq-proxy" id="inqProxyFields">
        <p class="inq-proxy-h">신청자(보호자) 정보 <small>위의 이름·연락처는 신청자(보호자) 기준이에요</small></p>
        <div class="field" id="fInqRelation"><label for="inqRelation">보호자 관계 <span class="req" aria-hidden="true">*</span></label>
          <select id="inqRelation" aria-required="true" aria-invalid="false" aria-describedby="errInqRelation">
            <option value="">관계를 선택해 주세요</option>
            ${PROXY_RELATIONS.map((x) => `<option value="${x}"${c.relation === x ? ' selected' : ''}>${x}</option>`).join('')}
          </select>
          <p class="err" id="errInqRelation">보호자 관계를 선택해 주세요</p></div>
        <p class="inq-proxy-h" style="margin-top:6px">방문 대상자 정보 <small>상담과 방문 일정 안내에만 사용해요</small></p>
        <div class="field" id="fInqTargetName"><label for="inqTargetName">방문 대상자 성함 <span class="req" aria-hidden="true">*</span></label>
          <input id="inqTargetName" type="text" maxlength="20" placeholder="예) 김순자" autocomplete="off" aria-required="true" aria-invalid="false" aria-describedby="errInqTargetName" value="${escA(c.targetName || '')}">
          <p class="err" id="errInqTargetName">방문 대상자 성함을 입력해 주세요</p></div>
        <div class="field" id="fInqTargetAge"><label for="inqTargetAge">연령대 <span class="req" aria-hidden="true">*</span></label>
          <select id="inqTargetAge" aria-required="true" aria-invalid="false" aria-describedby="errInqTargetAge">
            <option value="">선택해 주세요</option>
            ${PROXY_AGE_BANDS.map((x) => `<option value="${x}"${c.targetAge === x ? ' selected' : ''}>${x}</option>`).join('')}
          </select>
          <p class="err" id="errInqTargetAge">연령대를 선택해 주세요</p></div>
        <div class="field" id="fInqTargetRegion"><label for="inqTargetRegion">거주 지역 <span class="req" aria-hidden="true">*</span></label>
          <select id="inqTargetRegion" aria-required="true" aria-invalid="false" aria-describedby="errInqTargetRegion">
            <option value="">선택해 주세요</option>
            ${PROXY_TARGET_REGIONS.map((x) => `<option value="${x}"${c.targetRegion === x ? ' selected' : ''}>${x}</option>`).join('')}
          </select>
          <p class="err" id="errInqTargetRegion">거주 지역을 선택해 주세요</p></div>
        <button class="agree" type="button" id="inqProxyConsent" aria-pressed="${!!c.proxyConsent}" aria-required="true" style="margin:2px 0 12px">
          <span class="check">${icon('check', { size: 13, stroke: 3 })}</span>
          <span><span class="req" aria-hidden="true">*</span> ${escA(PROXY_CONSENT_TEXT)}</span>
        </button>
      </div>` : '';

  const formOpenBtn211 = `<button class="inq-open211" type="button" id="inqOpen211" data-act="openform" aria-expanded="${formOpen211 ? 'true' : 'false'}" aria-controls="inqFormWrap">
      <span class="io-t"><b>상담 신청</b><small>이름과 연락처만 남기면 돼요 · 1분이면 끝나요</small></span>
      <span class="io-c">${formOpen211 ? '접기 −' : '펼치기 +'}</span>
    </button>`;
  const form = `
    ${c.done ? '' : formOpenBtn211}
    <div id="inqFormWrap" ${(c.done || !formOpen211) ? 'hidden' : ''}>
      <p class="inq-lead209" id="inqLead209">1분이면 돼요 · 이름과 연락처만 필수예요</p>
      <div class="inq-context" id="inqContext">
        ${ctxChipsHtml}
        ${ctxLine ? `<p class="inq-ctx-line">${ctxLine}${ctxTail} 답변은 카카오 또는 똑똑쌤 상담팀 전화로 드립니다.</p>
        <div class="inq-ctx-acts">
          ${ctxFillShown ? `<button type="button" id="inqCtxFill" data-act="ctx-fill">문구 넣기</button>` : ''}
          <button type="button" data-act="clear-teacher" aria-label="고른 상담 항목 빼기">선택 취소</button>
        </div>` : ''}
      </div>
      <div class="who234" id="inqWho234">
        <p class="who234-q" id="inqWhoQ234">누가 상담을 신청하나요?</p>
        <div class="who234-seg" role="radiogroup" aria-labelledby="inqWhoQ234">
          <button class="who234-opt" type="button" role="radio" aria-checked="${!proxyOn}" data-inq-who="self" tabindex="${proxyOn ? '-1' : '0'}">본인</button>
          <button class="who234-opt" type="button" role="radio" aria-checked="${proxyOn}" data-inq-who="proxy" tabindex="${proxyOn ? '0' : '-1'}">가족·보호자가 대신 신청</button>
        </div>
        <p class="who234-hint" id="inqWhoHint234">${proxyOn ? '자녀·배우자 등 가족이 대신 상담을 남길 수 있어요. 아래에는 신청자(보호자) 정보를 적어 주세요.' : '본인 이름과 연락처만 남기면 돼요. 가족이 대신 신청할 때는 오른쪽을 골라 주세요.'}</p>
      </div>
      <div class="field" id="fInqName"><label for="inqName">${proxyOn ? '신청자(보호자) 성함' : '이름'} <span class="req" aria-hidden="true">*</span></label>
        <input id="inqName" type="text" placeholder="${proxyOn ? '예) 김지연' : '예) 홍길동'}" autocomplete="name" aria-required="true" aria-invalid="false" aria-describedby="errInqName" value="${escA(c.name)}">
        <p class="err" id="errInqName">${proxyOn ? '신청자(보호자) 성함을 입력해 주세요' : '이름을 입력해 주세요'}</p></div>
      <div class="field" id="fInqPhone"><label for="inqPhone">${proxyOn ? '신청자(보호자) 연락처' : '연락받을 휴대폰 번호'} <span class="req" aria-hidden="true">*</span></label>
        <input id="inqPhone" type="tel" inputmode="numeric" placeholder="010-0000-0000" autocomplete="tel" aria-required="true" aria-invalid="false" aria-describedby="errInqPhone" value="${escA(c.phone)}">
        <p class="err" id="errInqPhone">휴대폰 번호를 정확히 입력해 주세요</p></div>
      ${proxyFields}
      <details class="inq-more209" id="inqMore209"${moreOpen209 ? ' open' : ''}>
        <!-- v219 — 선택 항목은 어떤 경로로 들어와도 기본 접힘: summary aria-expanded 를 실제 open 상태와 맞춘다 -->
        <summary id="inqMoreSummary209" aria-expanded="${moreOpen209 ? 'true' : 'false'}" aria-controls="inqMoreBody209">
          <span class="im-t">더 알려주실 내용 (선택)</span>
          <small class="im-s">문의 내용·수술·진단 정보 — 안 적어도 돼요</small>
        </summary>
        <div class="inq-more-body209" id="inqMoreBody209">
          <div class="inq-types" role="group" aria-label="문의 유형">${typeChips}</div>
          <div class="field" id="fInqTime"><label for="inqTime">통화 희망 시간 (선택)</label>
            <select id="inqTime">${timeOpts}</select></div>
          <div class="field" id="fInqBody"><label for="inqBody">문의 내용 (선택)</label>
            ${autoPrefill203 ? `<div class="inq-autofill203" id="inqAutofill203" role="note" data-autofill203="1">
              <span class="ia-msg">${icon('search', { size: 14, stroke: 2 })}검색에서 자동으로 채워진 문구예요</span>
              <button type="button" class="ia-clear" id="inqPrefillClear203" data-act="prefill-clear">비우기</button>
            </div>` : ''}
            <textarea id="inqBody" rows="4" aria-required="false" aria-invalid="false" placeholder="예) 무릎 수술 후 회복 운동을 집에서 하고 싶어요. 방문 가능한지 궁금합니다.">${escA(c.body)}</textarea></div>
          ${optionalBlock}
        </div>
      </details>
      <button class="agree" type="button" id="inqAgree" aria-pressed="${c.agree}" style="margin-bottom:14px">
        <span class="check">${icon('check', { size: 13, stroke: 3 })}</span>
        <span><span class="req" aria-hidden="true">*</span> 상담을 위한 개인정보 수집에 동의해요
          <small>이름·휴대폰 번호는 문의 확인과 똑똑쌤 상담팀 전화와 문의 관련 문자·알림톡 발송에만 사용합니다</small></span>
      </button>
      <p class="inq-pre209" id="inqPre209">제출 전에는 전송되지 않아요</p>
      <button class="btn" type="button" id="inqSubmit"${baseOk207 ? '' : ' disabled'} aria-disabled="${baseOk207 ? 'false' : 'true'}">상담 신청 보내기</button>
      <p class="fine" id="inqSubmitHint" role="status" style="margin:8px 0 0;text-align:center"${baseOk207 ? ' hidden' : ''}>이름과 번호를 입력하면 신청할 수 있어요.</p>
      <p class="notice" style="margin-top:14px;text-align:center">남긴 문의는 똑똑쌤 상담팀이 확인한 뒤 남겨주신 번호로 전화드려요.<br>급하지 않은 문의는 카카오가 더 빨라요.<br>긴급 연락·고객센터 <a class="tel-link" href="tel:${SUPPORT_TEL}">${SUPPORT_TEL}</a></p>
    </div>`;

  const done = `
    <div id="inqDone" ${c.done ? '' : 'hidden'}>
      <div class="inq-done">
        <div class="mark">${icon('check-lg', { size: 30, stroke: 2.6 })}</div>
        <h3>문의를 남겼어요</h3>
        <p>${escA(c.type)}${teacher ? ` · ${escA(teacher.name)} 관련` : ''} 문의예요.<br>똑똑쌤 상담팀이 확인한 뒤 남겨주신 번호로 직접 전화드리고, 간단한 내용은 카카오로 답해 드립니다.${c.lastId ? `<br>문의 번호 ${escA(c.lastId)}` : ''}</p>
        <a class="btn" href="${BRAND.kakaoUrl}" target="_blank" rel="noopener" style="background:#FEE500;color:#191919">${icon('chat', { size: 19, stroke: 2 })}카카오로 바로 문의하기</a>
        <button class="btn line" type="button" data-act="inqAgain" style="margin-top:9px">문의 내용 수정하기</button>
      </div>
    </div>`;

  /* v226 — 상담팀 대화방 → 채팅 탭(대화방 리스트 중심) · 똑똑쌤 상담팀 방(대화형)
     v227 — 채팅 화면 맨 아래 '똑똑쌤 AI 도우미' 카드 + 대화형 AI 방(클라이언트 자동 안내) */
  const supplySt = supplyState();
  const statusLine = supplySt === SUPPLY_STATE.S0 ? '지금은 상담만 받고 있어요'
    : (supplySt === SUPPLY_STATE.S1 ? '예약 전 궁금한 점을 먼저 물어보세요' : '');
  const inRoom = c.room === 'team';
  const aiRoom = c.room === 'ai';
  const aiHistory = (Array.isArray(c.aiMsgs) ? c.aiMsgs : []).map(aiBubble227).join('');

  /* v228 — UX-04: gofaq("상담팀 대화방 Q&A 전체 보기")는 채팅 화면 FAQ가 열린 상태로 진입한다 */
  const faqOpen228 = !!ctx.state._consultFaqOpen228;
  const faqBlock = `
    <div class="sec" id="faq">
      <details class="faq-all214" id="faqAll214"${faqOpen228 ? ' open' : ''}>
        <summary><span><b>자주 묻는 질문</b><small>${FAQ.length}개 · 검색해서 찾아보세요</small></span><em>펼치기 +</em></summary>
        <label class="search" style="margin-top:10px">${icon('search', { size: 20, stroke: 2 })}
          <input id="faqQ" type="search" placeholder="예) 환불, 가격, 지역" aria-label="자주 묻는 질문 검색" value="${fq.replace(/"/g, '&quot;')}">
        </label>
        <div class="chips" role="group" aria-label="질문 분류" style="margin-top:6px">${faqCats.map((c) => `<button class="chip" type="button" data-faq-cat="${c}" aria-pressed="${fcat === c}">${c}</button>`).join('')}</div>
        <div id="faqResetRow198" style="display:flex;justify-content:flex-end;margin-top:6px"${(fq || fcat !== '전체') ? '' : ' hidden'}><button class="sec-link" type="button" id="faqReset198" data-faq-reset198="1">검색어·분류 초기화</button></div>
        <div class="faq" id="faqList">
          ${faqList.map((f) => `<details data-faq-i="${FAQ.indexOf(f)}"${faqVisible(f) ? '' : ' hidden'}><summary aria-expanded="false">${f.q}<span class="chev">${icon('chev-right', { size: 18, stroke: 2 })}</span></summary><div class="faq-a"><p>${f.a}</p></div></details>`).join('')}
          <p class="notice" id="faqEmpty" style="padding:12px 4px"${faqShownCount ? ' hidden' : ''}>검색 결과가 없어요. 카카오톡 채널로 직접 물어보세요.</p>
        </div>
        <div style="display:grid;gap:8px;margin-top:14px">
          ${ctx.user().loggedIn ? `<button class="btn line" type="button" data-act="notifpreview">${icon('bell', { size: 18, stroke: 2 })}알림 문구 미리보기</button>` : ''}
        </div>
      </details>
    </div>`;

  if (aiRoom) {
    return `
  <div class="topbar">
    <button class="iconbtn" type="button" data-act="roomBack" aria-label="뒤로">${icon('chev-left', { size: 23, stroke: 2 })}</button>
    <h1 class="ttl">똑똑쌤 AI 도우미</h1>
    <span class="cobadge226 ai-badge227">AI</span>
    <div class="spacer"></div>
    <button class="iconbtn" type="button" data-act="toTeamRoom" aria-label="똑똑쌤 상담팀 대화방 열기">${icon('users', { size: 22, stroke: 2 })}</button>
  </div>
  <div class="chatroom226 airoom227" id="aiRoom227">
    <div class="chat-notice" id="aiNotice227" role="note"><b>${AI_NOTICE_LEAD}</b> ${AI_NOTICE_BODY}</div>
    <p class="cr-day226">오늘</p>
    <div class="ai-msgs227" id="aiMsgs227" aria-live="polite">
      ${aiBubble227({ who: 'ai', text: AI_GREETING })}
      ${aiHistory}
    </div>
    <div class="ai-quick227" id="aiQuick227" role="group" aria-label="빠른 질문">
      ${AI_QUICK.map((q) => `<button class="ai-qchip227" type="button" data-act="aiAsk" data-q="${escA(q)}">${escA(q)}</button>`).join('')}
    </div>
    <div class="ai-team227" id="aiTeam227">
      <p>실제 예약·환불·개인 문의는 똑똑쌤 상담팀이 도와드려요.</p>
      <button class="btn line ai-toTeam227" type="button" data-act="toTeamRoom" id="aiToTeam227">${icon('users', { size: 16, stroke: 2 })}${AI_TEAM_BTN}</button>
    </div>
    <p class="cr-help226">통화가 필요하면 상담팀 대화방에서 ‘전화로 답변받기’로 번호를 남겨 주세요 · 응급 상황은 <a class="tel-link" href="tel:119">119</a></p>
  </div>`;
  }

  if (inRoom) {
    return `
  <div class="topbar">
    <button class="iconbtn" type="button" data-act="roomBack" aria-label="뒤로">${icon('chev-left', { size: 23, stroke: 2 })}</button>
    <h1 class="ttl">똑똑쌤 상담팀</h1>
    <span class="cobadge226">공식</span>
    <div class="spacer"></div>
    <a class="iconbtn" href="${BRAND.kakaoUrl}" target="_blank" rel="noopener" aria-label="카카오톡 채널 열기 (새 창)">${icon('kakao', { size: 22, stroke: 2 })}</a>
  </div>
  <div class="chatroom226" id="consultRoom226">
    <p class="cr-day226">오늘</p>
    <div class="cr-msg226">
      <span class="cr226-av" aria-hidden="true">${icon('chat', { size: 18, stroke: 2 })}</span>
      <div class="cr-bubble226">
        <b>똑똑쌤 상담팀</b>
        <p>안녕하세요, 똑똑쌤 상담팀이에요. 궁금한 점을 편하게 메시지로 남겨 주세요. 영업일 기준 하루 안에 답변드려요.</p>
      </div>
    </div>
    <div class="cr-quick226">
      <a class="btn kk" id="consultKakao211" href="${BRAND.kakaoUrl}" target="_blank" rel="noopener">${icon('kakao', { size: 19, stroke: 2 })}카카오톡으로 상담하기</a>
      <button class="btn line" id="consultPhone211" type="button" data-act="toInquiry">${icon('phone', { size: 18, stroke: 2 })}전화로 답변받기</button>
    </div>
    <p class="cr-help226">통화가 필요하면 ‘전화로 답변받기’에 번호를 남겨 주세요. 확인한 뒤 남겨주신 번호로 전화드려요 · 응급 상황은 <a class="tel-link" href="tel:119">119</a></p>
    <div class="sec" id="inquiry">
      <div class="sec-head"><div><h3>메시지 남기기</h3><p>이름과 번호를 남기면 상담팀이 확인 후 답변드려요</p></div></div>
      ${form}
      ${done}
    </div>
  </div>`;
  }

  return `
  <div class="topbar">
    <button class="iconbtn" type="button" data-act="chatExit" aria-label="뒤로">${icon('chev-left', { size: 23, stroke: 2 })}</button>
    <h1 class="ttl">상담</h1>
    <div class="spacer"></div>
    <button class="iconbtn" type="button" data-act="noti" aria-label="알림">${icon('bell', { size: 23, stroke: 2 })}</button>
  </div>
  <div class="chat-tab226">
    ${statusLine ? `<p class="chat-status226" id="consultReviewNotice" role="note">${statusLine}</p>` : ''}
    <div class="chatlist226">
      <button class="chatrow226" type="button" data-act="openTeamRoom" id="chatTeamRow226" aria-label="똑똑쌤 상담팀 대화방 열기">
        <span class="cr226-av cr226-av--team" aria-hidden="true">${icon('chat', { size: 22, stroke: 2 })}</span>
        <span class="cr226-body">
          <span class="cr226-top"><b>똑똑쌤 상담팀</b><span class="cobadge226">공식</span></span>
          <span class="cr226-sub">궁금한 점은 편하게 메시지 남겨 주세요</span>
        </span>
        <span class="cr226-chev">${icon('chev-right', { size: 18, stroke: 2 })}</span>
      </button>
    </div>
    <p class="chatsec226">담당 선생님</p>
    ${ctx.chatOpen() ? `<div class="chatlist226 chatlist226--teacher">${chatBlock}</div>` : '<p class="chat-empty226" id="consultTeacherEmpty">선생님과 매칭되면 여기에 대화방이 열려요</p>'}
    ${faqBlock}
    <div class="chatlist226 chatlist226--ai227" id="chatAiWrap227">
      <button class="chatrow226 chatrow226--ai227" type="button" data-act="openAiRoom" id="chatAiRow227" aria-label="똑똑쌤 AI 도우미 대화방 열기">
        <span class="cr226-av cr226-av--ai" aria-hidden="true">${icon('spark', { size: 22, stroke: 2 })}</span>
        <span class="cr226-body">
          <span class="cr226-top"><b>똑똑쌤 AI 도우미</b><span class="cobadge226 ai-badge227">AI</span></span>
          <span class="cr226-sub ai-sub227">비용·쿠폰·이용 방법, 바로 답해 드려요</span>
        </span>
        <span class="cr226-chev">${icon('chev-right', { size: 18, stroke: 2 })}</span>
      </button>
    </div>
    ${!ctx.chatOpen() ? `<section class="consult-eval242" id="consultEvalCard242" aria-label="무료 평가 쿠폰 안내">
      <p class="eyebrow">무료 평가 쿠폰</p>
      <b class="ce-t242">${supplySt === SUPPLY_STATE.S0 ? '선생님이 합류하면 무료 평가로 시작해요' : '무료로 첫 평가부터 시작해 보세요'}</b>
      <p class="ce-p242">${FREE_EVAL_SENTENCE} 휴대폰 번호 기준 1회예요.</p>
      <button class="btn soft" type="button" data-act="goFind242" id="consultGoFind242">${supplySt === SUPPLY_STATE.S0 ? '선생님 목록 보기' : '선생님 고르고 시작하기'}</button>
    </section>` : ''}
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

  /* v209 — 추가 정보(선택) 아코디언: 사용자가 펼침/접힘을 바꾸면 이 화면 안에서는 유지한다.
     v219 — 저장(localStorage)에는 남기지 않고 화면에 들어올 때마다 닫힌 상태로 시작한다(새로고침·재진입에도 기본 접힘) */
  const moreD209 = el.querySelector('#inqMore209');
  const moreS209 = el.querySelector('#inqMoreSummary209');
  if (moreD209) moreD209.addEventListener('toggle', () => {
    c._moreOpen209 = !!moreD209.open;
    if (moreS209) moreS209.setAttribute('aria-expanded', moreD209.open ? 'true' : 'false');
    ctx.save();
  });

  /* v197 — 민감정보 3항목(수술·진단 종류 / 시기 / 의사 주의사항) 중 하나라도 입력되면 동의 버튼을 필수(*)로 표시 */
  const sensitiveFilled197 = () => {
    const sk = el.querySelector('#inqSurgeryKind');
    const ph = el.querySelector('#inqPhase');
    const dc = el.querySelector('#inqDoctor');
    const dm = el.querySelector('#inqDoctorMemo');
    const dmw = el.querySelector('#inqDoctorMemoWrap');
    return !!(String(sk && sk.value || '').trim() || String(ph && ph.value || '').trim() || String(dc && dc.value || '').trim() || (dmw && !dmw.hidden && String(dm && dm.value || '').trim()));
  };
  const syncSensitive197 = () => {
    const on = sensitiveFilled197();
    const btn = el.querySelector('#inqSensitiveConsent');
    const st = el.querySelector('#inqSensitiveReq');
    if (btn) { btn.classList.toggle('is-req', on); btn.setAttribute('aria-required', on ? 'true' : 'false'); }
    if (st) st.hidden = !on;
    try { window.__ttSensitive197 = { required: on, consent: !!c.sensitiveConsent }; } catch (_) {}
  };
  syncSensitive197();
  el.addEventListener('input', (e) => {
    const t = e.target;
    if (t.id === 'inqName') c.name = t.value;
    else if (t.id === 'inqPhone') { c.phone = fmtPhone(t.value); t.value = c.phone; }
    else if (t.id === 'inqBody') {
      c.body = t.value;
      /* v203 — 자동 사전입력 문구에서 벗어나면(직접 수정·비우기) 안내 라벨을 바로 숨긴다 */
      const note203 = el.querySelector('#inqAutofill203');
      if (note203) {
        const pre203 = consultPrefillFor(c.contextQ);
        const still203 = !!pre203 && t.value.trim() === pre203;
        note203.hidden = !still203;
        if (!still203) c._bodyPrefill = false;
      }
    }
    else if (t.id === 'inqSurgeryKind') { c.surgeryKind = t.value; syncSensitive197(); }
    else if (t.id === 'inqDoctorMemo') { c.doctorMemo = t.value; syncSensitive197(); }
    else if (t.id === 'inqTargetName') c.targetName = t.value;
    /* v207 — 필수 필드: 한 번 blur된(또는 이미 오류로 표시된) 필드는 입력 변경 즉시 다시 검사하고, 제출 버튼 활성도 바로 맞춘다 */
    if (t.id) {
      const def207 = reqDef207(t.id);
      if (def207) {
        const w207 = el.querySelector('#' + def207.wrap);
        if (w207 && (w207.getAttribute('data-touched') === '1' || w207.classList.contains('invalid'))) paintField207(def207);
      }
      if (t.id === 'inqName' || t.id === 'inqPhone') syncSubmitState207();
    }
    /* v217 — 입력할 때마다 초안 저장: 새로고침·웹뷰 복귀에도 이름·번호·본문이 유지된다 */
    c._draftSavedAt = Date.now();
    ctx.save();
  });
  el.addEventListener('change', (e) => {
    if (e.target.id === 'inqTime') c.time = e.target.value;
    else if (e.target.id === 'inqRelation') c.relation = e.target.value;
    else if (e.target.id === 'inqTargetAge') c.targetAge = e.target.value;
    else if (e.target.id === 'inqTargetRegion') c.targetRegion = e.target.value;
    else if (e.target.id === 'inqPhase') { c.phase = e.target.value; syncSensitive197(); }
    else if (e.target.id === 'inqDoctor') {
      c.doctorNote = e.target.value;
      const w = el.querySelector('#inqDoctorMemoWrap');
      if (w) w.hidden = c.doctorNote !== '있음';
      if (c.doctorNote !== '있음') { c.doctorMemo = ''; const m = el.querySelector('#inqDoctorMemo'); if (m) m.value = ''; }
      syncSensitive197();
    }
    /* v207 — 선택형 필수 필드(관계·연령대·지역)도 선택이 바뀌면 즉시 검사 */
    if (e.target.id) {
      const defc207 = reqDef207(e.target.id);
      if (defc207) paintField207(defc207);
    }
    /* v217 — 선택 항목 변경도 초안 저장 */
    c._draftSavedAt = Date.now();
    ctx.save();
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
    const rst = el.querySelector('#faqResetRow198');
    if (rst) rst.hidden = !(tokens.length || cat !== '전체');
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

  /* v207 — 필수 필드 검증 단일 기준: blur·입력 변경·제출 모두 같은 규칙을 쓴다.
     v209 — 이름·전화번호만 필수(문의 내용은 선택으로 완화) */
  const nameOk207 = (v) => String(v == null ? '' : v).trim().length >= 2;
  const phoneOk207 = (v) => /^01[0-9]-?\d{3,4}-?\d{4}$/.test(String(v == null ? '' : v).trim().replace(/\s/g, ''));
  const reqDefs207 = () => {
    const list = [
      { wrap: 'fInqName', input: 'inqName', test: nameOk207 },
      { wrap: 'fInqPhone', input: 'inqPhone', test: phoneOk207 }
    ];
    if (c.proxy) {
      list.push(
        { wrap: 'fInqRelation', input: 'inqRelation', test: (v) => !!String(v == null ? '' : v).trim() },
        { wrap: 'fInqTargetName', input: 'inqTargetName', test: nameOk207 },
        { wrap: 'fInqTargetAge', input: 'inqTargetAge', test: (v) => !!String(v == null ? '' : v).trim() },
        { wrap: 'fInqTargetRegion', input: 'inqTargetRegion', test: (v) => !!String(v == null ? '' : v).trim() }
      );
    }
    return list;
  };
  /* v209 — 오류 시 첫 오류 필드로 스크롤·포커스 */
  const focusFirstInvalid209 = () => {
    try {
      const bad = reqDefs207().map((d) => el.querySelector('#' + d.wrap)).filter((w) => w && w.classList.contains('invalid'))[0];
      const inp = bad && bad.querySelector('input,select,textarea');
      if (inp) { inp.focus(); if (inp.scrollIntoView) inp.scrollIntoView({ block: 'center' }); }
    } catch (_) {}
  };
  const reqDef207 = (inputId) => reqDefs207().filter((d) => d.input === inputId)[0] || null;
  const paintField207 = (def) => {
    const w = el.querySelector('#' + def.wrap);
    const i = el.querySelector('#' + def.input);
    if (!w || !i) return true;
    const ok = def.test(i.value);
    w.classList.toggle('invalid', !ok);
    i.setAttribute('aria-invalid', ok ? 'false' : 'true');
    return ok;
  };
  const syncSubmitState207 = () => {
    const btn = el.querySelector('#inqSubmit');
    if (!btn) return true;
    const nEl = el.querySelector('#inqName'); const pEl = el.querySelector('#inqPhone');
    const ok = nameOk207(nEl && nEl.value) && phoneOk207(pEl && pEl.value);
    const busy = !!ctx.state._inqBusy;
    btn.disabled = !ok || busy;
    btn.setAttribute('aria-disabled', (!ok || busy) ? 'true' : 'false');
    const hint = el.querySelector('#inqSubmitHint');
    if (hint) hint.hidden = ok || busy;
    return ok;
  };
  syncSubmitState207();
  /* v207 — 필수 필드를 벗어나는 순간(blur) 인라인 오류를 즉시 표시한다(캡처 단계라 blur가 버블하지 않아도 잡힌다) */
  el.addEventListener('blur', (e) => {
    const t = e.target;
    if (!t || !t.id) return;
    const def = reqDef207(t.id);
    if (!def) return;
    const w = el.querySelector('#' + def.wrap);
    if (w) w.setAttribute('data-touched', '1');
    paintField207(def);
    syncSubmitState207();
  }, true);

  const validate = (wrapId, inputId, test) => {
    const w = el.querySelector(`#${wrapId}`); const i = el.querySelector(`#${inputId}`);
    if (!w || !i) return true;
    const ok = test(i.value.trim());
    w.classList.toggle('invalid', !ok);
    w.setAttribute('data-touched', '1');
    i.setAttribute('aria-invalid', ok ? 'false' : 'true');
    return ok;
  };

  const setRoom227 = (room) => { c.room = room; ctx.state._consultFaqOpen228 = false; ctx.save(); ctx.rerender(); try { const sc = document.getElementById('scroll'); if (sc) sc.scrollTop = 0; } catch (_) {} };
  /* v227 — AI 도우미 방: 클라이언트 즉시 응답(서버 호출 없음) · 말풍선만 덧붙여 스크롤·입력 포커스 유지 */
  let aiSubmit227 = () => {};
  /* v228 — D-01: AI 도우미 방 입력창을 선생님 대화방과 같은 setFixed(.fixed-layer) 패턴으로 탭바 위에 고정 */
  if (c.room === 'ai') {
    ctx.setFixed(aiCompose228Html());
    const aiFixedEl = document.getElementById('fixed');
    const aiWrap = aiFixedEl ? aiFixedEl.querySelector('.ai-fixed228') : null;
    const tabEl228 = document.getElementById('tabbar');
    const tabH228 = tabEl228 && tabEl228.getBoundingClientRect ? Math.round(tabEl228.getBoundingClientRect().height) : 0;
    if (aiWrap) aiWrap.style.setProperty('--ai-tabbar-h228', `${tabH228 > 0 ? tabH228 : 0}px`);
  }
  /* v228 — UX-02: 상담 폼 입력칸 포커스·키보드(뷰포트 축소) 시 하단 탭바에 가리지 않게 스크롤 여백 보강 */
  const ensureInqVisible228 = () => {
    try {
      const t = document.activeElement;
      const sc = document.getElementById('scroll');
      if (!t || !sc || !t.closest || !t.closest('#inqFormWrap')) return;
      const fr = t.getBoundingClientRect();
      const field = t.closest('.field') || t;
      const r = field.getBoundingClientRect();
      const b = sc.getBoundingClientRect();
      const tab = document.getElementById('tabbar');
      const tb = tab && !tab.hidden ? tab.getBoundingClientRect() : null;
      const tabTop = (tb && tb.height > 0) ? tb.top : b.bottom;
      const safeBottom = Math.min(b.bottom, tabTop) - 16;
      const safeTop = b.top + 68;
      if (fr.bottom > safeBottom) sc.scrollTop += fr.bottom - safeBottom;
      else if (r.top < safeTop) sc.scrollTop -= safeTop - r.top;
    } catch (_) {}
  };
  const onInqFocus228 = (e) => {
    const t = e.target;
    if (!t || !t.closest || !t.closest('#inqFormWrap')) return;
    setTimeout(ensureInqVisible228, 60);
    setTimeout(ensureInqVisible228, 260);
  };
  el.addEventListener('focusin', onInqFocus228);
  const onVpResize228 = () => {
    const a = document.activeElement;
    if (a && a.closest && a.closest('#inqFormWrap')) { ensureInqVisible228(); setTimeout(ensureInqVisible228, 140); }
  };
  window.addEventListener('resize', onVpResize228);
  if (window.visualViewport) window.visualViewport.addEventListener('resize', onVpResize228);
  ctx.onLeave(() => {
    window.removeEventListener('resize', onVpResize228);
    if (window.visualViewport) { try { window.visualViewport.removeEventListener('resize', onVpResize228); } catch (_) {} }
  });
  if (c.room === 'ai') {
    const aiFixed228 = document.getElementById('fixed');
    const aiInput = aiFixed228 ? aiFixed228.querySelector('#aiInput227') : null;
    const aiSendBtn = aiFixed228 ? aiFixed228.querySelector('#aiSend227') : null;
    const aiMsgsEl = el.querySelector('#aiMsgs227');
    const syncAi227 = () => { if (aiSendBtn) aiSendBtn.disabled = !(aiInput && aiInput.value.trim()); };
    const scrollAi227 = () => { requestAnimationFrame(() => { const sc = document.getElementById('scroll'); if (sc) sc.scrollTop = sc.scrollHeight; }); };
    aiSubmit227 = (raw) => {
      const q = String(raw == null ? '' : raw).trim().slice(0, 200);
      if (!q || !aiMsgsEl) return;
      const reply = aiReply(q);
      const items = [{ who: 'me', text: q }, { who: 'ai', text: reply.text, medical: !!reply.medical, toTeam: !!reply.toTeam }];
      if (!Array.isArray(c.aiMsgs)) c.aiMsgs = [];
      items.forEach((m) => c.aiMsgs.push(m));
      if (c.aiMsgs.length > 30) c.aiMsgs = c.aiMsgs.slice(c.aiMsgs.length - 30);
      ctx.save();
      aiMsgsEl.insertAdjacentHTML('beforeend', items.map(aiBubble227).join(''));
      if (aiInput) aiInput.value = '';
      syncAi227();
      scrollAi227();
    };
    if (aiInput) {
      aiInput.addEventListener('input', syncAi227);
      aiInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); aiSubmit227(aiInput.value); }
      });
    }
    if (aiFixed228) {
      aiFixed228.addEventListener('click', (e) => {
        const b = e.target.closest('[data-act]');
        if (b && b.dataset.act === 'aiSend') aiSubmit227(aiInput ? aiInput.value : '');
      });
    }
    syncAi227();
  }

  el.addEventListener('click', (e) => {
    const b = e.target.closest('[data-act]');
    if (b) {
      const a = b.dataset.act;
      if (a === 'noti') ctx.sheets.openNotifs(ctx);
      else if (a === 'goFind242') ctx.go('find');
      else if (a === 'openchat') ctx.go('chat', { push: true });
      else if (a === 'openTeamRoom' || a === 'toTeamRoom') setRoom227('team');
      else if (a === 'openAiRoom') setRoom227('ai');
      else if (a === 'roomBack') setRoom227('');
      else if (a === 'chatExit') ctx.back('home');
      else if (a === 'aiAsk') aiSubmit227(b.dataset.q || '');
      else if (a === 'aiSend') { const aiIn = document.getElementById('aiInput227'); if (aiIn) aiSubmit227(aiIn.value); }
      /* v173 — data-act 버튼은 여기서 모두 처리된다: callback·notifpreview 분기가 아래에 있어 닿지 못하던 문제 수정 */
      else if (a === 'callback') ctx.sheets.openCallback(ctx);
      else if (a === 'notifpreview') ctx.sheets.openNotifPreview(ctx);
      else if (a === 'toInquiry') {
        /* v211 — 보조 CTA '전화 문의 남기기': 접힌 문의 폼을 펼치고 그 자리로 이동 */
        c._formOpen211 = true;
        ctx.save(); ctx.rerender();
        requestAnimationFrame(() => { const t = document.getElementById('inqFormWrap') || document.getElementById('inquiry'); if (t) t.scrollIntoView({ behavior: RM ? 'auto' : 'smooth', block: 'start' }); });
      } else if (a === 'openform') {
        const wasOpen211 = b.getAttribute('aria-expanded') === 'true';
        c._formOpen211 = !wasOpen211;
        ctx.save(); ctx.rerender();
        if (!wasOpen211) requestAnimationFrame(() => { const t = document.getElementById('inqFormWrap') || document.getElementById('inquiry'); if (t) t.scrollIntoView({ block: 'start' }); });
      } else if (a === 'ctx-fill') {
        /* v192 — 사용자가 누르는 '문구 넣기'로만 검색어 프리필을 반영한다.
           기존 본문이 있으면 교체 전 확인 모달을 띄우고, 비어 있거나 이미 같은 문구면 바로 넣는다. */
        const pre = consultPrefillFor(c.contextQ);
        if (!pre) return;
        const cur = String(c.body || '').trim();
        if (!cur) { c.body = pre; c._bodyPrefill = true; ctx.save(); ctx.rerender(); return; }
        if (cur === pre) { ctx.toast('이미 검색어 문구가 들어가 있어요'); return; }
        ctx.sheets.openSheet('문의 내용을 바꿀까요?',
          '<p class="sheet-lead">이미 적어 둔 문의 내용이 있어요. 지금 내용을 지우고 검색어 문구로 바꿀지 골라 주세요. 그대로 두면 기존 내용은 바뀌지 않아요.</p>'
          + '<div class="card" style="padding:14px 16px"><b style="display:block;font-size: var(--fs-13);color:var(--sub)">지금 적어 둔 내용</b>'
          + `<p id="inqCtxOldBody" style="margin:6px 0 0;font-size: var(--fs-14);line-height:1.6;color:var(--ink);white-space:pre-wrap">${escA(c.body)}</p></div>`
          + '<div class="card" style="padding:14px 16px"><b style="display:block;font-size: var(--fs-13);color:var(--sub)">검색어 문구</b>'
          + `<p id="inqCtxNewBody" style="margin:6px 0 0;font-size: var(--fs-14);line-height:1.6;color:var(--ink)">${escA(pre)}</p></div>`
          + '<button class="btn" type="button" id="inqCtxReplace">문구로 바꾸기</button>'
          + '<button class="btn line" type="button" id="inqCtxKeep" style="margin-top:9px">기존 내용 그대로 두기</button>');
        const sb = document.getElementById('sheetBody');
        if (!sb) return;
        const rep = sb.querySelector('#inqCtxReplace');
        const keep = sb.querySelector('#inqCtxKeep');
        if (rep) rep.addEventListener('click', () => {
          c.body = pre; c._bodyPrefill = true;
          ctx.save(); ctx.sheets.closeSheet(); ctx.toast('검색어 문구로 바꿨어요'); ctx.rerender();
        });
        if (keep) keep.addEventListener('click', () => ctx.sheets.closeSheet());
        return;
      } else if (a === 'prefill-clear') {
        /* v203 — 자동으로 채워진 검색 맥락 문구 1탭 비우기: 본문만 비우고 검색 맥락 칩·'문구 넣기'는 남긴다 */
        const pre203c = consultPrefillFor(c.contextQ);
        if (String(c.body || '').trim() === pre203c) c.body = '';
        c._bodyPrefill = false;
        ctx.save(); ctx.rerender();
        ctx.toast('문의 내용을 비웠어요. 직접 적어 주세요');
        try { const tb203 = document.getElementById('inqBody'); if (tb203) tb203.focus(); } catch (_) {}
        return;
      } else if (a === 'clear-teacher') {
        /* v191 — 검색어 맥락까지 함께 해제(프리필로 채워진 본문은 비운다) · v192 — 사용자가 쓴 본문은 그대로 둔다 */
        if (c.contextQ) {
          const pre = consultPrefillFor(c.contextQ);
          if (String(c.body || '').trim() === pre) c.body = '';
          c.contextQ = '';
        }
        c.teacherId = null; c.planId = ''; c.fieldCtx = '';
        /* v181 — 상품(가격 카드) 맥락으로 바뀜 유형은 맥락을 해제할 때 기본 유형으로 되돌린다 */
        if (c.type === '가격·이용권') c.type = '첫 방문 평가';
        ctx.toast('문의 맥락을 해제했어요'); ctx.rerender();
      } else if (a === 'inqAgain') {
        c.done = false; ctx.save(); ctx.rerender();
      }
      return;
    }
    const faqResetB = e.target.closest('[data-faq-reset198]');
    if (faqResetB) {
      /* v198 — FAQ 검색어·분류 초기화 버튼: 입력창·목록·분류 칩을 한 번에 되돌린다 */
      if (ctx.state.find) ctx.state.find.faqQ = '';
      ctx.state.faqCat = '전체';
      ctx.save(); ctx.rerender(); return;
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
    /* v192 — '가족이 대신 신청' 토글: 켜면 신청자(보호자) 관계·방문 대상자 정보·본인 동의 확인 칸을 보여 준다 */
    const proxyToggle = e.target.closest('#inqProxyToggle');
    if (proxyToggle) {
      c.proxy = !c.proxy;
      if (!c.proxy) c.proxyConsent = false;
      ctx.save();
      ctx.rerender();
      return;
    }
    /* v234 — 누가 신청하나요: 본인 / 가족·보호자가 대신 신청 분기 세그먼트 */
    const whoOpt = e.target.closest('[data-inq-who]');
    if (whoOpt) {
      const want = whoOpt.getAttribute('data-inq-who') === 'proxy';
      if (want !== !!c.proxy) {
        c.proxy = want;
        if (!c.proxy) c.proxyConsent = false;
        ctx.save();
        ctx.rerender();
      }
      return;
    }
    const proxyConsent = e.target.closest('#inqProxyConsent');
    if (proxyConsent) {
      c.proxyConsent = !c.proxyConsent;
      proxyConsent.setAttribute('aria-pressed', String(c.proxyConsent));
      ctx.save();
      return;
    }
    const agree = e.target.closest('#inqAgree');
    if (agree) {
      c.agree = !c.agree;
      agree.setAttribute('aria-pressed', String(c.agree));
      c._draftSavedAt = Date.now();
      ctx.save();
      return;
    }
    /* v197 — 민감정보(선택) 별도 동의 체크 */
    const sensConsent = e.target.closest('#inqSensitiveConsent');
    if (sensConsent) {
      c.sensitiveConsent = !c.sensitiveConsent;
      sensConsent.setAttribute('aria-pressed', String(c.sensitiveConsent));
      try { window.__ttSensitive197 = { required: sensitiveFilled197(), consent: !!c.sensitiveConsent }; } catch (_) {}
      ctx.save();
      return;
    }
    if (e.target.closest('#inqSubmit')) {
      if (ctx.state._inqBusy) return;
      const okName = validate('fInqName', 'inqName', (v) => v.length >= 2);
      const okPhone = validate('fInqPhone', 'inqPhone', (v) => /^01[0-9]-?\d{3,4}-?\d{4}$/.test(v.replace(/\s/g, '')));
      if (!okName || !okPhone) {
        ctx.toast('입력하지 않은 항목을 확인해 주세요');
        focusFirstInvalid209();
        return;
      }
      /* v192 — '가족이 대신 신청' ON일 때만 신청자 관계·방문 대상자 정보·본인 동의 확인을 검사한다.
         OFF(기본)일 때는 기존 상담 폼 흐름과 똑같이 가볍게 제출된다. */
      if (c.proxy) {
        const okRel = validate('fInqRelation', 'inqRelation', (v) => !!v);
        const okTN = validate('fInqTargetName', 'inqTargetName', (v) => v.length >= 2);
        const okTA = validate('fInqTargetAge', 'inqTargetAge', (v) => !!v);
        const okTR = validate('fInqTargetRegion', 'inqTargetRegion', (v) => !!v);
        if (!okRel || !okTN || !okTA || !okTR) { ctx.toast('방문 대상자 정보를 확인해 주세요'); focusFirstInvalid209(); return; }
        if (!c.proxyConsent) { ctx.toast('방문 대상자 본인의 동의 확인이 필요해요'); return; }
      }
      if (!c.agree) { ctx.toast('연락을 위한 개인정보 동의가 필요해요'); return; }
      /* v197 — 수술·진단 종류·시기·의사 주의사항 중 하나라도 입력했으면 민감정보 수집·이용 동의가 필수.
         셋 다 비어 있으면 동의 체크 없이 그대로 제출된다. */
      const sensOn197 = sensitiveFilled197();
      if (sensOn197 && !c.sensitiveConsent) {
        ctx.toast('수술·진단 종류·시기·의사 주의사항을 입력했어요. 민감정보 수집·이용 동의에 체크해 주세요');
        const more209 = el.querySelector('#inqMore209');
        if (more209 && !more209.open) { more209.open = true; c._moreOpen209 = true; }
        const sBtn = el.querySelector('#inqSensitiveConsent');
        if (sBtn && sBtn.scrollIntoView) { try { sBtn.scrollIntoView({ block: 'center' }); } catch (_) {} }
        if (sBtn) { try { sBtn.focus(); } catch (_) {} }
        return;
      }
      const teacher = c.teacherId ? PARTNERS.find((x) => x.id === c.teacherId) : null;
      const planLabel = c.planId ? CONSULT_PLAN_LABEL(c.planId) : '';
      const fieldCtx = String(c.fieldCtx || '').trim();
      /* v191 — 선택 항목은 고른 것만 참고로 덧붙인다(고르지 않아도 문의는 그대로 전송) */
      const opts = [];
      if (c.part) opts.push(`관심 부위 ${c.part}`);
      /* v197 — 상담 폼 선택 3칸: 수술·진단 종류 / 시기 / 의사 주의사항(입력값은 정리·길이 제한 후 전송) */
      if (String(c.surgeryKind || '').trim()) opts.push(`수술·진단 종류 ${clean197(c.surgeryKind, 40)}`);
      if (c.phase) opts.push(`시기 ${c.phase}`);
      if (c.doctorNote === '있음') opts.push(`의사 주의사항 있음${String(c.doctorMemo || '').trim() ? `(${clean197(c.doctorMemo, 40)})` : ''}`);
      else if (c.doctorNote === '없음') opts.push('의사 주의사항 없음');
      if (c.goal) opts.push(`희망 목표 ${c.goal}`);
      const sensTag197 = sensOn197 ? ' [민감정보 선택 동의]' : '';
      const optText = (opts.length ? ` [참고 · ${opts.join(' · ')}]` : '') + sensTag197;
      /* v192 — 보호자 대리 신청 정보는 전송 본문 앞에 분명히 남긴다 */
      const proxyTag = c.proxy
        ? `[가족이 대신 신청 · 신청자 보호자(${c.relation || '관계 미선택'}) · 방문 대상자 ${String(c.targetName || '').trim()}(${[c.targetAge, c.targetRegion].filter(Boolean).join(' · ') || '정보 미기재'}) · 본인 동의 확인] `
        : '';
      /* v192 — 본문을 덮어쓰지 않은 경우에도 검색어 맥락은 전송 내용에 함께 남긴다 */
      const ctxTag = (c.contextQ && !String(c.body || '').includes(`[${c.contextQ}]`)) ? `[검색어 맥락: ${c.contextQ}] ` : '';
      const bodyText = `${teacher ? `[${teacher.name} 관련] ` : ''}${planLabel ? `[${planLabel} 관련] ` : ''}${fieldCtx ? `[분야 문의: ${clean197(fieldCtx, 30)}] ` : ''}${proxyTag}${ctxTag}${c.body.trim()}${optText}`;
      const payload = {
        name: c.name.trim().slice(0, 40), phone: digits(c.phone),
        region: '', symptoms: `[전화 문의] ${bodyText}`.slice(0, 1000), wishTime: `${c.type} · ${c.time}`.slice(0, 80),
        passId: 'consult', passName: '전화 문의', field: c.type.slice(0, 80), note: bodyText.slice(0, 1000),
        localNo: '', source: 'consult',
      };
      ctx.state._inqBusy = true;
      const btn = e.target.closest('#inqSubmit');
      if (btn) { btn.disabled = true; btn.textContent = '문의 보내는 중…'; }
      api.intakeBooking(payload).then((d) => {
        ctx.state._inqBusy = false;
        c.done = true; c.lastId = (d && d.id) || '';
        ctx.save();
        ctx.toast('문의를 남겼어요. 똑똑쌤 상담팀이 확인 후 전화드려요');
        ctx.rerender();
        const t = document.getElementById('inquiry');
        if (t) t.scrollIntoView({ block: 'start' });
      }).catch((err) => {
        ctx.state._inqBusy = false;
        if (btn) { btn.disabled = false; btn.textContent = '상담 신청 보내기'; }
        syncSubmitState207();
        const code = (err && err.code) || '';
        if (code === 'network' || code === 'timeout') ctx.toast('인터넷 연결을 확인해 주세요. 문의가 보내지지 않았어요');
        else if (code === 'text_too_long') ctx.toast('문의 내용이 너무 길어요. 조금 줄여서 다시 보내 주세요');
        else if (code === 'invalid_phone') ctx.toast('휴대폰 번호를 다시 확인해 주세요');
        else if (code === 'name_required') ctx.toast('이름을 2자 이상 입력해 주세요');
        else ctx.toast('문의를 보내지 못했어요. 잠시 뒤 다시 시도해 주세요');
      });
    }
  });
}
