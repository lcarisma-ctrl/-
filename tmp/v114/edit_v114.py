import re, sys
p = 'src/app.template.html'
t = open(p, encoding='utf-8').read()

# ---------- 1) markup ----------
subs = [
("""      <!-- v107 · 휴대폰 번호 경로도 같은 무게의 한 칸으로 — 머리에 아이콘·이름·설명 -->
      <div class="ph107" id="phoneCard107">
      <div class="ph107-head">
        <span class="ph107-ico" aria-hidden="true"><svg class="ic"><use href="#i-phone"/></svg></span>
        <span class="ph107-t"><b>휴대폰 번호로 시작</b><span>문자 인증 6자리면 끝나요</span></span>
      </div>
      <div id="signupFlow" class="su" hidden>""",
"""      <!-- v114 · 휴대폰 번호 경로 — 카드 박스 없이 흰 바탕에 그대로(화면 제목은 위 리드가 맡는다) -->
      <div class="ph107" id="phoneCard107">
      <div id="signupFlow" class="su" hidden>"""),
("""          <button class="su-cta" type="button" id="suSend">인증번호 받기</button>
          <p class="su-note" id="suPhoneNote">이미 쓰고 계신 번호라면 그대로 이어져요. 인증 문자는 1회만 보내 드려요.</p>""",
"""          <p class="su-note" id="suPhoneNote">이미 쓰고 계신 번호라면 그대로 이어져요. 인증 문자는 1회만 보내 드려요.</p>
          <button class="su-cta" type="button" id="suSend">인증번호 받기</button>"""),
("""          <h3 class="su-title" id="suT2">문자로 온 6자리를 넣어 주세요</h3>
          <p class="su-desc" id="suCodeLead">문자로 보내 드렸어요.</p>""",
"""          <h3 class="su-title" id="suT2">문자로 온 6자리를 입력해 주세요</h3>
          <p class="su-desc" id="suCodeLead">인증번호를 보냈어요.</p>"""),
("""          <p class="su-err" id="suCodeErr" role="alert" aria-live="assertive"></p>
          <button class="su-cta" type="button" id="suVerify" disabled>인증하고 계속</button>
          <p class="su-timer" id="suTimer" aria-live="polite"></p>
          <div class="su-links">
            <button class="su-link" type="button" id="suResend" disabled>인증번호 다시 받기</button>
            <span class="gate-sep" aria-hidden="true"></span>
            <button class="su-link" type="button" id="suEditPhone">번호 고치기</button>
          </div>""",
"""          <p class="su-err" id="suCodeErr" role="alert" aria-live="assertive"></p>
          <p class="su-timer" id="suTimer" aria-live="polite"></p>
          <div class="su-links">
            <button class="su-link" type="button" id="suResend" disabled>다시 받기</button>
            <button class="su-link" type="button" id="suEditPhone">번호 바꾸기</button>
          </div>
          <button class="su-cta" type="button" id="suVerify" disabled>인증하고 계속</button>"""),
("""          <button class="su-cta su-cta-start" type="button" id="suStart">전체 동의하고 시작</button>
          <p class="su-note">이 버튼을 누르면 <b>이용약관</b>과 <b>개인정보 수집·이용</b>(필수 2개)에 동의해요.<br>만 14세 이상만 가입할 수 있어요.</p>

          <button class="su-opt" type="button" id="suOpt" aria-pressed="false">
            <span class="su-chk" id="suOptChk" aria-hidden="true"><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg></span>
            <span class="su-opt-body">광고성 정보 받기 (선택)<small>안 받아도 괜찮아요 · 언제든 끌 수 있어요</small></span>
          </button>""",
"""          <button class="su-opt" type="button" id="suOpt" aria-pressed="false">
            <span class="su-chk" id="suOptChk" aria-hidden="true"><svg class="ic" aria-hidden="true"><use href="#i-check"/></svg></span>
            <span class="su-opt-body">광고성 정보 받기 (선택)<small>안 받아도 괜찮아요 · 언제든 끌 수 있어요</small></span>
          </button>

          <button class="su-cta su-cta-start" type="button" id="suStart">전체 동의하고 시작</button>
          <p class="su-note">이 버튼을 누르면 <b>이용약관</b>과 <b>개인정보 수집·이용</b>(필수 2개)에 동의해요.<br>만 14세 이상만 가입할 수 있어요.</p>"""),
]
for a, b in subs:
    assert t.count(a) == 1, ('markup', t.count(a), a[:50])
    t = t.replace(a, b)

# 3-1) 3단계: 약관 안내문을 CTA 위로 (버튼은 화면 맨 아래)
a3 = """          <button class="su-cta su-cta-start" type="button" id="suStart">전체 동의하고 시작</button>
          <p class="su-note">이 버튼을 누르면 <b>이용약관</b>과 <b>개인정보 수집·이용</b>(필수 2개)에 동의해요.<br>만 14세 이상만 가입할 수 있어요.</p>"""
b3 = """          <p class="su-note">이 버튼을 누르면 <b>이용약관</b>과 <b>개인정보 수집·이용</b>(필수 2개)에 동의해요.<br>만 14세 이상만 가입할 수 있어요.</p>
          <button class="su-cta su-cta-start" type="button" id="suStart">전체 동의하고 시작</button>"""
assert t.count(a3) == 1, ('note order', t.count(a3))
t = t.replace(a3, b3)


# ---------- 3-2) 진행 바를 머리말 바로 아래로 옮긴다(1단계에서도 맨 위) ----------
a4 = """    <div class="sheet-scroll auth64-body">"""
b4 = """    <div class="auth64-prog" aria-hidden="true"><div class="su-prog"><i data-su-bar="1"></i><i data-su-bar="2"></i><i data-su-bar="3"></i></div></div>
    <div class="sheet-scroll auth64-body">"""
assert t.count(a4) == 1, ('prog move', t.count(a4))
t = t.replace(a4, b4)

a5 = """        <div class="su-prog" aria-hidden="true"><i data-su-bar="1"></i><i data-su-bar="2"></i><i data-su-bar="3"></i></div>\n"""
assert t.count(a5) == 1, ('prog remove', t.count(a5))
t = t.replace(a5, "")

# JS — 진행 바 선택자
j2 = [("$$('#signupFlow [data-su-bar]')", "$$('.su-prog [data-su-bar]')"),
      ("var prog = $('#signupFlow .su-prog'), stepno = $('#suStepNo');", "var prog = $('.auth64-prog'), stepno = $('#suStepNo');"),
      ("var stepNo0 = $('#suStepNo'), prog0 = $('#signupFlow .su-prog');", "var stepNo0 = $('#suStepNo'), prog0 = $('.auth64-prog');")]
for a, b in j2:
    assert t.count(a) == 1, ('prog sel', a, t.count(a))
    t = t.replace(a, b)

# ---------- 2) JS copy ----------
jsubs = [
("if (r) { r.disabled = true; r.textContent = '인증번호 다시 받기'; }",
 "if (r) { r.disabled = true; r.textContent = '다시 받기'; }"),
("""      t.textContent = left > 0
        ? '남은 시간 ' + Math.floor(left / 60) + ':' + pad2(left % 60) + ' · 문자를 받지 못했으면 다시 받기를 눌러 주세요'
        : '인증번호가 만료됐어요. 다시 받기를 눌러 주세요.';""",
 """      t.textContent = left > 0
        ? '남은 시간 ' + Math.floor(left / 60) + ':' + pad2(left % 60)
        : '인증번호가 만료됐어요. 다시 받기를 눌러 주세요.';"""),
("""      if (wait > 0) { r.disabled = true; r.textContent = '인증번호 다시 받기 (' + wait + '초)'; }
      else { r.disabled = false; r.textContent = '인증번호 다시 받기'; }""",
 """      if (wait > 0) { r.disabled = true; r.textContent = '다시 받기 ' + Math.floor(wait / 60) + ':' + pad2(wait % 60); }
      else { r.disabled = false; r.textContent = '다시 받기'; }"""),
("""      if (lead) lead.innerHTML = '<b>' + esc(suMask(SU.phone)) + '</b> 로 인증번호를 보내 드렸어요. 문자에 온 6자리를 넣어 주세요.';""",
 """      if (lead) lead.innerHTML = '<b>' + esc(suMask(SU.phone)) + '</b>로 보냈어요.';"""),
("if (code.length !== 6) { suErr('#suCodeErr', '문자로 온 6자리를 넣어 주세요.'); return; }",
 "if (code.length !== 6) { suErr('#suCodeErr', '문자로 온 6자리를 입력해 주세요.'); return; }"),
]
for a, b in jsubs:
    assert t.count(a) == 1, ('js', t.count(a), a[:50])
    t = t.replace(a, b)

# ---------- 3) 버전 ----------
vsubs = [('<meta name="app-version" content="v113">', '<meta name="app-version" content="v114">'),
         ('검증된 재활 선생님이 집으로 · 똑똑쌤 v113', '검증된 재활 선생님이 집으로 · 똑똑쌤 v114'),
         ('id="setVer98">똑똑쌤 v113 ·', 'id="setVer98">똑똑쌤 v114 ·')]
for a, b in vsubs:
    assert t.count(a) == 1, ('ver', a)
    t = t.replace(a, b)

# ---------- 4) touch floor: 로그인 CTA·입력칸 56px ----------
a = """    if (c.contains('su-cta')) return 54;   /* v64 · 전체 화면 CTA 54px */
    if (c.contains('hh-cta')) return 52;
    if (c.contains('su-input')) return 54;"""
b = """    if (c.contains('su-cta')) return 56;   /* v114 · 로그인 CTA 56px */
    if (c.contains('hh-cta')) return 52;
    if (c.contains('su-input')) return 56;  /* v114 · 입력칸 56px */"""
assert t.count(a) == 1, 'touchFloor'
t = t.replace(a, b)

# ---------- 5) 문자 중계 서버 규격 (실발송은 계속 off) ----------
a = """    var LIVE = ['book.received', 'book.assigned', 'book.confirmed', 'book.changed', 'book.canceled',
      'chat.offline', 'admin.new', 'admin.teacher', 'admin.cancel'];"""
b = """    var LIVE = ['book.received', 'book.assigned', 'book.confirmed', 'book.confirmed.teacher', 'book.changed', 'book.canceled',
      'chat.offline', 'admin.new', 'admin.teacher', 'admin.cancel'];
    /* v114 · 문자 중계 서버(/api/notify/send) 규격 — 헤더 토큰은 서버가 요구하는 값이다. */
    var NOTIFY_TOKEN = 'ttn_042133870d5bb032873a09f27677eda30fc40fb0';"""
assert t.count(a) == 1, 'live list'
t = t.replace(a, b)
a2 = """          method: 'POST', headers: { 'Content-Type': 'application/json' },"""
b2 = """          method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Notify-Token': NOTIFY_TOKEN },"""
assert t.count(a2) == 1, 'notify header'
t = t.replace(a2, b2)

open(p, 'w', encoding='utf-8').write(t)
print('markup+js ok')
