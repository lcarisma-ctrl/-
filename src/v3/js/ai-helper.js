// 똑똑쌤 v227 — 채팅 탭 '똑똑쌤 AI 도우미' 자동 안내 (클라이언트 룰/키워드 매칭)
// · 서버 LLM API 호출 없음(비용 0원) — 확정된 정책·요금·쿠폰·FAQ만 즉시 안내한다.
// · 의학적 진단·처방 가드 / 실제 예약·환불·개인 문의는 상담팀 대화방으로 연결.
import { POLICY, FAQ, BRAND, REFUND_FULL, won, supplyState, SUPPLY_STATE } from './data.js';

export const AI_QUICK = [
  '비용이 얼마예요?',
  '무료 평가 쿠폰 조건',
  '선생님 어떻게 골라요?',
  '취소·환불 규정',
  '결제는 언제 열려요?',
];

export const AI_GREETING = '안녕하세요, 똑똑쌤 AI 자동 안내 도우미예요. 비용·쿠폰·이용 방법은 여기서 바로 답해 드려요. 아래 빠른 질문을 누르거나 궁금한 점을 직접 입력해 주세요.';
export const AI_NOTICE_LEAD = 'AI 자동 안내 도우미';
export const AI_NOTICE_BODY = '사람 상담원이 아닌 자동 응답이에요. 확정된 요금·쿠폰·이용 방법만 자동으로 안내하고, 의학적 진단·처방은 할 수 없어요. 입력한 질문은 서버로 보내지 않고 이 기기에서만 처리돼요.';
export const AI_TEAM_LEAD = '실제 예약·환불·개인 문의는 똑똑쌤 상담팀이 직접 도와드려요.';
export const AI_TEAM_BTN = '똑똑쌤 상담팀 대화방으로 가기';
export const AI_MEDICAL = '의학적 진단·처방·약 복용에 대해서는 답해 드릴 수 없어요. 똑똑쌤은 의료기관이 아니고, 진단·처방·치료를 대신하지 않아요.\n통증이 심하거나 마비·호흡곤란·가슴 통증·의식 저하 같은 증상이 있으면 운동을 멈추고, 지금 바로 119에 연락하거나 가까운 의료기관(응급실)에서 진료를 받아 주세요.';

const S = (v) => String(v == null ? '' : v).toLowerCase().replace(/\s+/g, ' ').trim();

/* 의학적 진단·처방·응급 가드 — '예약·약관·계약·약속'의 '약'은 오탐하지 않는다.
   v228 — '약' 단독 매칭 제거('약간'·'약사' 오탐 차단) · 응급·신경 증상 확장(두통·어지럼·가슴 답답·호흡 곤란·숨 막힘) · 조사(이/가/도/은/는/에) 허용 */
export function isMedicalQuery(raw) {
  const s = S(raw);
  if (!s) return false;
  const t = s.replace(/예약|약관|계약|약속/g, ' ');
  if (/진단|처방|조제|복약|투약|약물|진통제|소염제|항생제|수면제|혈압약|혈당약|인슐린/.test(t)) return true;
  if (/약\s*(?:을|은|이|도|는|좀)?\s*(?:먹|복용|바꿔|바꾸|줄여|줄이|추가|처방|써도|쓰|끊|중단|드셔|드시|추천|부작용)/.test(t)) return true;
  if (/응급|마비|호흡\s*(?:이|가|도|은|는)?\s*곤란|숨\s*(?:이|가|도|은|는)?\s*(?:차|막|가[쁘빠뻐]|쉽지|못\s*쉬)|가슴\s*(?:이|가|도|은|는|에|쪽)?\s*(?:통증|아|답답|조이|뻐근|두근)|의식\s*(?:이|가|도|은|는)?\s*(?:저하|혼미|없|잃)|쓰러|기절|두통|어지|구토|발작|경련|저리|저려|저림|말이?\s*안|시야\s*흐림/.test(t)) return true;
  if (/통증/.test(t) && /(심함|심해|심한|심하고|심각|극심|너무|매우|아주)/.test(t)) return true;
  return false;
}

/* 실제 예약·취소·환불 신청·결제 오류 같은 개인 문의 — 규정 질문('취소·환불 규정')은 통과 */
const PERSONAL_RE = /(내\s*예약|예약\s*(확인|조회|취소|변경|바꿔|바꾸|해\s*줘|해주)|취소\s*(해|신청|하고)|환불\s*(해|신청|하고|요청|받)|결제\s*(오류|실패|가\s*안|가\s*안\s*돼|안\s*돼|문제)|이중\s*결제|일정\s*변경|연기|미루|바꾸고\s*싶|변경\s*(해|신청|하고)|신청\s*(해|하고)|접수)/;

function costReply() {
  return `방문 재활은 60분 1회 ${won(POLICY.price)}원(VAT 포함)이에요.\n· 10회 이용권 ${won(POLICY.pack10)}원 (회당 ${won(POLICY.price)}원 · 결제일부터 ${POLICY.passDays}일 안에 사용)\n· 첫 방문 평가 40분 무료 (휴대폰 번호당 1회)\n이동비·주차비 같은 추가 비용은 없어요.`;
}

function couponReply() {
  return `첫 결제 시 40분 무료 평가 쿠폰이 함께 적용돼요.\n· 대상: 휴대폰 번호당 1회\n· 기간: 예약 확정 후 ${POLICY.evalValidDays}일 안\n· 내용: ${POLICY.evalMin}분 동안 움직임·근력·균형과 집 안 동선을 살펴보고 목표 상담\n이미 평가를 받으셨다면 방문 재활 1회(${won(POLICY.price)}원)부터 시작해요.`;
}

function refundReply() {
  return `${REFUND_FULL}\n선생님 사정으로 취소되면 전액 환불 또는 일정 변경을 고를 수 있어요.\n실제 취소·환불 신청은 아래 똑똑쌤 상담팀 대화방에서 도와드려요.`;
}

function paymentReply() {
  const st = supplyState();
  if (st === SUPPLY_STATE.S2 || st === SUPPLY_STATE.S3) {
    return '예약·결제가 열려 있어요. 결제는 토스페이먼츠로 카드 결제·계좌이체·간편결제를 이용하실 수 있어요.\n결제 전 예약 내용과 취소·환불 규정을 꼭 확인해 주세요.';
  }
  return '지금은 상담만 받고 있어요. 면허·경력을 확인한 선생님이 합류하고 보험 계약까지 끝나면 예약·결제가 열려요.\n결제가 열리면 토스페이먼츠로 카드 결제·계좌이체·간편결제를 이용하실 수 있고, 열리는 즉시 앱에서 안내해 드려요.';
}

/* v228 — 선생님 선택 안내(찜 기능 안내 제거 · 상태별 정직) */
function teacherReply() {
  const st = supplyState();
  const tail = st === SUPPLY_STATE.S0
    ? '지금은 확인을 마친 선생님이 아직 없어서, 선생님이 등록되면 찾기 탭에 바로 보여 드려요.'
    : (st === SUPPLY_STATE.S1 ? '확인을 마친 선생님이 찾기 탭에 보여요.' : '예약할 수 있는 선생님은 찾기 탭에서 바로 고를 수 있어요.');
  return `찾기 탭에서 분야·지역을 고르고 선생님 카드를 비교해 보세요.\n· 국가면허(물리치료사·작업치료사)와 경력·분야·지역을 확인한 선생님만 공개돼요\n· 마음에 드는 선생님은 상세 화면에서 더 살펴볼 수 있어요\n${tail}`;
}
/* v228 — '선생님 계신가요?'류 질문: S0(합류 0명) 사실을 정직하게 안내하고 상담팀·소식 받기로 연결 */
function teacherAvailReply() {
  const st = supplyState();
  if (st === SUPPLY_STATE.S0) {
    return '지금은 확인을 마친 선생님이 아직 없어서 바로 예약하기는 어려워요.\n선생님이 등록되면 찾기 탭에 바로 보여 드리고, 찾기 탭의 「지역·분야 소식 받기」를 남겨 주시면 가장 먼저 알려드려요.\n상담은 아래 똑똑쌤 상담팀 대화방에서 도와드려요.';
  }
  if (st === SUPPLY_STATE.S1) {
    return '확인을 마친 선생님은 있지만 아직 예약·결제는 열리지 않았어요.\n예약이 열리면 앱에서 바로 안내해 드리고, 상담은 아래 똑똑쌤 상담팀 대화방에서 도와드려요.';
  }
  return '지금 예약할 수 있는 선생님이 찾기 탭에 있어요. 분야·지역을 고르고 선생님 카드에서 예약해 주세요.\n궁금한 점은 아래 똑똑쌤 상담팀 대화방에서도 도와드려요.';
}

function insuranceReply() {
  if (POLICY.insuranceActive === true) {
    return '선생님 활동 전 회사(똑똑쌤)가 단체 배상책임보험을 일괄 가입하고, 보험 적용이 확인된 선생님이 활동해요. 선생님 개인 가입은 필요 없어요.';
  }
  return '회사(똑똑쌤)가 단체 배상책임보험을 일괄 가입할 예정이에요. 보험 가입 후 활동을 시작하고, 선생님 개인 가입은 필요 없어요.';
}

const RULES = [
  { re: /^(안녕|하이|반가|hello|hi\b)/, reply: '안녕하세요, 똑똑쌤 AI 자동 안내 도우미예요. 비용·쿠폰·이용 방법이 궁금하면 아래 빠른 질문을 누르거나 직접 입력해 주세요.' },
  { re: /(고마|감사|땡큐|thanks)/, reply: '도움이 됐다니 다행이에요. 더 궁금한 점이 있으면 이어서 물어보세요.' },
  { re: /(쿠폰|무료\s*평가|평가\s*(는|가)?\s*무료|무료로|공짜|무료인)/, reply: couponReply },
  { re: /(몇\s*분|시간|소요|걸려|오래\s*걸|방문\s*시간|진행\s*시간)/, reply: `방문 재활은 1회 60분, 첫 방문 평가는 ${POLICY.evalMin}분이에요. 첫 방문 평가는 예약 확정 후 ${POLICY.evalValidDays}일 안에 받을 수 있어요.` },
  { re: /(비용|가격|요금|얼마|금액|가격표|회당|비싸|저렴|할인)/, reply: costReply },
  { re: /(취소|환불|노쇼)/, reply: refundReply, toTeam: true },
  { re: /(결제|토스|카드|카카오페이|네이버페이|계좌이체|간편결제|언제\s*열|오픈|열려요|열리나|열려\s*있)/, reply: paymentReply },
  { re: /(계신|계세요|계시나요|계십니까|계시는지|선생님.{0,12}(?:있어요|있나요|있나|있습니까|가능한가요|가능해요))/, reply: teacherAvailReply, toTeam: true },
  { re: /(선생님|치료사|어떻게\s*고르|고르|선택|찾기|분야|면허|경력|자격|프로필)/, reply: teacherReply },
  { re: /(지역|일산|파주|덕양|일산서구|방문\s*가능|우리\s*동네|어디까지|동네)/, reply: `${BRAND.customerRegions}에서 상담을 받고 있어요. 덕양구·일산서구는 오픈 준비 중이고, 오픈 알림을 남겨 주시면 열리는 즉시 알려드려요.\n확인을 마친 선생님이 합류하면 예약·방문이 열려요.` },
  { re: /(유효|기간|언제까지|포인트|적립|소멸|환급|양도)/, reply: `1회·10회 이용권은 결제일부터 ${POLICY.passDays}일 안에 사용해요.\n10회 이용권(${won(POLICY.pack10)}원)을 모두 완주하면 결제 확정 후 ${POLICY.pointSettleDays}일 뒤 ${won(POLICY.reward)}P(결제액의 ${POLICY.rewardPct}%)가 적립되고, 이용권 결제에 결제액의 최대 ${POLICY.pointUsePct}%까지 쓸 수 있어요.\n적립일로부터 ${POLICY.pointMonths}개월 뒤 소멸하고 현금 환급은 되지 않아요.` },
  { re: /(보험|배상)/, reply: insuranceReply },
  { re: /(준비물|준비할|준비\s*사항|옷|운동복|공간|기구|매트|의자|무엇을\s*가져)/, reply: '따로 준비하실 건 없어요. 편한 옷차림이면 충분하고, 운동 도구는 선생님이 가져가요.\n의자 하나와 누울 공간만 있으면 돼요.' },
  { re: /(보호자|가족|자녀|대리|동석|함께\s*(있|와)|같이\s*(있|와)|어르신)/, reply: '가족·보호자가 어르신을 대신해 상담과 방문 신청을 남길 수 있고, 방문 운동 때 함께 계셔도 돼요.\n상담팀 대화방의 상담 신청에서 ‘가족이 대신 신청’을 켜면 보호자 정보와 방문 대상자 정보를 나눠 적을 수 있어요. 대리 신청도 진단·처방을 대신하지 않는 방문 운동·회복 관리 상담이에요.' },
  { re: /(무엇|뭐\s*하는|서비스|재활|운동|작업치료|물리치료|언어|연하|소아|뇌졸중|파킨슨|치매|치료)/, reply: '똑똑쌤은 국가면허를 가진 물리치료사·작업치료사가 집으로 방문해 1:1 재활 운동과 일상 기능 관리를 돕는 서비스예요.\n뇌졸중·신경계, 수술 후 재활, 보행·낙상 예방, 일상생활 동작, 언어·연하, 소아 재활 분야가 있어요.\n의료기관이 아니며 진단·처방·치료를 대신하지 않아요.' },
  { re: /(이용\s*방법|사용\s*방법|어떻게\s*하|어떻게\s*시작|시작|예약|신청|절차|과정|순서)/, reply: '이용 방법은 분야·지역 고르기 → 선생님 비교 → 예약 요청 → 확정 후 방문 순서예요.\n지금은 상담만 받고 있어서, 예약·결제가 열리기 전에는 똑똑쌤 상담팀 대화방이나 카카오톡 채널로 먼저 물어보세요.', toTeam: true },
  { re: /(카카오|카톡|전화|상담|문의|연락|채팅|사람)/, reply: '가장 빠른 건 카카오톡 채널이고, 똑똑쌤 상담팀 대화방에서 메시지를 남겨 주시면 영업일 기준 하루 안에 답변드려요.\n전화 상담은 운영하지 않고, 통화가 필요하면 상담팀에 남겨 주신 번호로 똑똑쌤 상담팀이 확인 후 전화드려요.', toTeam: true },
];

function faqAnswer(raw) {
  const toks = S(raw).replace(/[?.,!~·'"“”‘’()\[\]{}:;]/g, ' ').split(' ').filter((t) => t.length >= 2);
  if (!toks.length) return '';
  let best = null;
  let bestHit = 0;
  FAQ.forEach((f) => {
    const hay = S(`${f.q} ${f.a}`).replace(/\s+/g, '');
    let hit = 0;
    toks.forEach((t) => { if (hay.includes(t)) hit += 1; });
    const need = Math.max(1, Math.ceil(toks.length * 0.6));
    if (hit >= need && hit > bestHit) { best = f; bestHit = hit; }
  });
  return best ? best.a : '';
}

export function aiReply(raw) {
  const text = S(raw);
  if (!text) return { text: '궁금한 점을 입력해 주세요.' };
  if (isMedicalQuery(text)) return { text: AI_MEDICAL, medical: true };
  if (PERSONAL_RE.test(text)) {
    return { text: `${AI_TEAM_LEAD}\n아래 버튼으로 똑똑쌤 상담팀 대화방에서 말씀해 주세요.`, toTeam: true };
  }
  for (let i = 0; i < RULES.length; i += 1) {
    const r = RULES[i];
    if (!r.re.test(text)) continue;
    const reply = typeof r.reply === 'function' ? r.reply() : r.reply;
    const out = { text: reply };
    if (r.toTeam) out.toTeam = true;
    return out;
  }
  const faq = faqAnswer(text);
  if (faq) return { text: `자주 묻는 질문에서 찾은 답이에요.\n${faq}` };
  return { text: '아직 이 질문에 대한 답을 찾지 못했어요.\n실제 예약·환불·개인 문의는 똑똑쌤 상담팀 대화방에서 직접 물어보시면 확인 후 답변드려요.', toTeam: true };
}
