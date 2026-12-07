  /* ===================================================================
     v80 · 요금·이용 규칙 공개 페이지 (TT_RULES)
     =================================================================== */
  var TT_RULES = (function () {
    var openedBy = null;
    function w(n) { return TT_FEES.won0(n); }
    function pct(v) { return TT_FEES.pct0(v); }
    function card(title, body, extra) {
      return '<div class="rules-card">' + (title ? '<b>' + esc(title) + '</b>' : '') + body + (extra || '') + '</div>';
    }
    function priceTable() {
      var rows = TT_FEES.passList().map(function (x) {
        return '<tr' + (x.id === 'p8' ? ' class="is-best"' : '') + '><td>' + esc(x.name) + ' · ' + x.sessions + '회</td><td>' +
          (x.listPrice ? w(x.listPrice) : '-') + '</td><td>' + w(x.price) + '</td><td>' + w(x.perValue) + '</td><td>' + (x.off ? x.off + '%' : '-') + '</td></tr>';
      }).join('');
      return '<table class="rules-table"><thead><tr><th>회차권</th><th>정가</th><th>판매가</th><th>회당</th><th>할인</th></tr></thead><tbody>' + rows + '</tbody></table>';
    }
    function payoutTable() {
      var c = TT_FEES.config(), list = [c.payoutMin, c.basePayout, c.payoutMax];
      var rows = list.map(function (p) {
        return '<tr><td>' + w(p) + (p === c.basePayout ? ' (기준)' : '') + '</td><td>' + w(c.platformFee) + '</td><td><b>' + w(Number(p) + Number(c.platformFee)) + '</b></td></tr>';
      }).join('');
      return '<table class="rules-table"><thead><tr><th>선생님 수당</th><th>똑똑쌤 수수료</th><th>회당 결제액</th></tr></thead><tbody>' + rows + '</tbody></table>';
    }
    function pointTable() {
      var c = TT_FEES.config().points;
      return '<table class="rules-table"><thead><tr><th>회차권</th><th>환자 적립</th><th>선생님 적립</th></tr></thead><tbody>' +
        '<tr><td>4회권</td><td>' + pct(c.p4) + '</td><td>' + pct(c.p4) + '</td></tr>' +
        '<tr><td>8회권</td><td>' + pct(c.p8) + '</td><td>' + pct(c.p8) + '</td></tr>' +
        '<tr><td>12회권 이상</td><td>' + pct(c.p12) + '</td><td>' + pct(c.p12) + '</td></tr></tbody></table>';
    }
    function loyaltyTable() {
      var c = TT_FEES.config().loyalty;
      function row(k, n) {
        var t = c[k];
        return '<tr><td>' + t.badge + ' ' + n + '회 완주</td><td>' + pct(t.pct) + '</td><td>' + (t.enabled ? '운영 중' : '준비 중') + '</td></tr>';
      }
      return '<table class="rules-table"><thead><tr><th>단골 등급</th><th>다음 결제 할인</th><th>상태</th></tr></thead><tbody>' +
        row('p4', 4) + row('p8', 8) + row('p12', 12) + '</tbody></table>';
    }
    function html() {
      var c = TT_FEES.config(), no = c.noShow, tn = c.teacherNoShow, rf = c.refund;
      var out = '';
      out += '<div class="rules-hero"><b>숨은 비용은 없습니다.</b>' +
        '<p>똑똑쌤은 회당 <b>' + w(c.consumerUnit) + '</b>(선생님 수당 ' + w(c.basePayout) + ' + 똑똑쌤 수수료 ' + w(c.platformFee) + ')을 기준으로 합니다. ' +
        '수수료는 <b>고정 ' + w(c.platformFee) + '</b>이라, 선생님이 희망 수당을 올려도 똑똑쌤이 가져가는 몫은 그대로입니다. ' +
        '회차권 가격표·포인트·단골 할인·취소·노쇼 규칙을 아래에 모두 공개합니다.</p>' +
        '<span class="rules-free">1회 ' + c.visitMinutes + '분 · 기준 회당 ' + w(c.consumerUnit) + '</span></div>';
      out += '<h2>1. 회차권 가격표</h2>' + card('', priceTable() +
        '<p class="mt-8">회차권 유효기간은 구매일로부터 ' + c.passValidDays + '일입니다. 표시 금액은 부가세를 포함한 최종 결제 금액입니다.</p>');
      out += '<h2>2. 수수료 구조 — 고정 ' + w(c.platformFee) + '</h2>' + card('',
        '<p>선생님은 희망 수당을 <b>' + w(c.payoutMin) + '~' + w(c.payoutMax) + '</b> 범위에서 직접 정합니다. 똑똑쌤 수수료는 어떤 경우에도 <b>' + w(c.platformFee) + ' 고정</b>입니다.</p>' + payoutTable() +
        '<ul><li>수당 변경은 <b>월 1회</b>이며, 이미 판 회차권에는 소급하지 않습니다. 변경한 수당은 <b>다음 회차권</b>부터 적용됩니다.</li>' +
        '<li>하한 ' + w(c.payoutMin) + '원 아래로는 설정할 수 없습니다.</li>' +
        '<li>신규 선생님은 첫 ' + c.newTeacherMaxSessions + '회를 완주하기 전까지 기준가(' + w(c.newTeacherMaxPayout) + ') 이하로만 설정할 수 있습니다.</li>' +
        '<li>' + w(c.premiumPayout) + ' 구간은 서류·방문 검증을 마친 선생님만 설정할 수 있습니다.</li></ul>');
      out += '<h2>3. 선생님 한시 할인</h2>' + card('',
        '<p>선생님은 최대 <b>3개월</b>까지 한시 할인을 설정할 수 있습니다. 정가에 취소선을 그어 할인가와 함께 보여 주고, 기간이 끝나면 원가로 돌아갑니다.</p>' +
        '<p class="mt-6"><s>' + w(c.consumerUnit) + '</s> → 할인가 (기간 한정)</p>');
      out += '<h2>4. 첫 방문 평가</h2>' + card('',
        '<p>평가는 <b>' + c.eval.minutes + '분 1회</b>입니다. <b>첫 평가는 계정(휴대폰 번호)당 평생 1회 무료</b>이고 조건은 없습니다.</p>' +
        '<ul><li>두 번째부터 다른 선생님의 평가는 <b>' + w(c.eval.price) + '</b>입니다. 평가 뒤 회차권을 결제하면 <b>결제액에서 ' + w(c.eval.price) + '을 차감</b>해 실질 부담이 없습니다.</li>' +
        '<li>선생님 평가비는 등록 여부와 관계없이 <b>' + w(c.eval.teacherPay) + '</b>을 지급합니다.</li>' +
        '<li>교체 사유는 <b>지역·이동 거리 / 증상 미스매치 / 성향 불화 / 선생님 과실</b> 4가지로 기록합니다. 앞 3가지는 선생님 평점에 반영하지 않고, 다음 배정에서 같은 분야·같은 권역 우선 배정으로 보상합니다.</li>' +
        '<li>선생님 과실은 누적 ' + tn.warningAt + '회 경고, ' + tn.suspendWeekAt + '회 배정 정지 1주, ' + tn.terminateAt + '회 계약 해지 기준을 따릅니다.</li></ul>');
      out += '<h2>5. 포인트</h2>' + card('', pointTable() +
        '<ul><li>1P = 1원. 적립은 <b>결제 확정 ' + c.points.delayDays + '일 뒤</b>입니다(취소·환불 대비).</li>' +
        '<li>선생님 포인트는 결제 시 ' + pct(c.points.teacherPayHalfAt) + ', 회차 ' + pct(0.8) + ' 이상 완주 시 나머지를 적립합니다.</li>' +
        '<li>환자는 회차권 결제에 1P=1원, <b>결제액의 최대 ' + pct(c.points.useMaxPct) + '</b>까지 사용할 수 있습니다. 현금 환급은 되지 않습니다.</li>' +
        '<li>선생님은 <b>' + w(c.points.teacherWithdrawMin) + 'P부터 ' + w(c.points.teacherWithdrawUnit) + 'P 단위, 월 ' + c.points.teacherWithdrawPerMonth + '회</b> 현금 출금을 신청할 수 있습니다.</li>' +
        '<li>포인트는 적립일로부터 <b>' + c.points.expireMonths + '개월</b> 뒤 소멸하며, 소멸 ' + c.points.expireNoticeDays + '일 전에 안내합니다.</li>' +
        '<li>선생님 적립액의 <b>' + pct(c.points.depositBackingPct) + '를 정산 전용 계좌에 현금으로 보관</b>하고, 월 마감 때 적립 잔액과 예치금 잔액을 대사합니다.</li></ul>');
      out += '<h2>6. 단골 등급 — 같은 선생님 유지 혜택</h2>' + card('', loyaltyTable() +
        '<p class="mt-8">회차권을 끝까지 완주하면 다음 결제에 할인이 붙고, 배지(' + c.loyalty.p4.badge + ' / ' + c.loyalty.p8.badge + ' / ' + c.loyalty.p12.badge + ')로 표시됩니다. <b>' + c.loyalty.keepMonths + '개월</b> 안에 이어서 결제해야 유지됩니다.</p>' +
        '<p class="mt-6">선생님 유지 보상: 같은 환자 8회 완주 +' + w(c.loyalty.teacherReward[8]) + ', 12회 완주 +' + w(c.loyalty.teacherReward[12]) + '</p>');
      out += '<h2>7. 노쇼</h2>' + card('환자 노쇼',
        '<p>도착 후 <b>' + no.waitMinutes + '분 대기 + ' + no.contactTries + '회 연락</b>, ' + no.leaveMinutes + '분 뒤 철수합니다. 선생님께 이동·대기비 <b>' + w(no.teacherComp) + '</b>을 지급하고 환자 회차 <b>' + no.patientDeduct + '회</b>를 차감합니다. <b>' + no.freeNoticeHours + '시간 전</b>까지 알리면 차감하지 않습니다. ' + no.blockAfter + '회 누적 시 재결제를 요청합니다.</p>') +
        card('선생님 노쇼',
        '<p>환자 회차는 차감하지 않고, <b>사과 포인트 ' + w(tn.apologyPoints) + 'P</b>와 대체 배정을 드립니다. 해당 회차 수당은 0이며, ' + tn.warningAt + '회 경고 → ' + tn.suspendWeekAt + '회 배정 정지 1주 → ' + tn.terminateAt + '회 계약 해지 순으로 처리합니다.</p>');
      out += '<h2>8. 교체 · 환불</h2>' + card('',
        '<ul><li>회차권은 선생님에게 귀속되지 않고 <b>똑똑쌤에 귀속</b>됩니다. 교체해도 남은 회차는 위약금 없이 그대로 이관되고, 새 선생님은 평가를 생략하되 인수인계 노트를 반드시 남깁니다.</li>' +
        '<li>무료 교체는 회차권 1장당 <b>' + c.replace.freePerPass + '회</b>입니다. ' + c.replace.consultFrom + '회째부터 사유 상담, ' + c.replace.reassignFrom + '회 이상은 선생님 재배정과 보호자 상담, ' + c.replace.endFrom + '회 이상은 서비스 종료를 안내합니다.</li>' +
        '<li>중도 환불: 이미 받은 회차는 정가로 계산하고, 남은 회차는 <b>' + pct(rf.remainPct) + ' 환불</b>합니다(7일 이내). 이미 지급한 선생님 수당은 똑똑쌤이 부담하며 선생님에게 환수하지 않습니다.</li>' +
        '<li>결제 시 <b>「선생님 고정」</b>을 체크하면 배정이 자동으로 승계됩니다.</li></ul>');
      out += '<h2>9. 선생님 노출 순서</h2>' + card('',
        '<p><b>노출 순서는 가격이 아니라 재구매율·완주율·권역 일치로 정합니다.</b> 가격은 노출 정렬에 반영하지 않습니다. 더 비싼 선생님이 위에 오는 일은 없습니다.</p>');
      out += '<div class="rules-foot">시행일 ' + esc(TT_FEES.get('updatedAt', '2026-12-07')) + ' · 똑똑쌤 요금·이용 규칙 v80<br>이 문서는 운영 기준이며 법률 자문이 아닙니다. 결제·정산 전 최종 약관과 함께 안내합니다.<br>화면의 금액은 모두 원 단위이며 부가세를 포함합니다.</div>';
      return out;
    }
    function render() { var body = $('#rulesBody'); if (body) body.innerHTML = html(); }
    function open(source) {
      var el = $('#rulesSheet');
      if (!el) return false;
      render(); el.hidden = false; document.body.classList.add('rules-open');
      openedBy = source || document.activeElement;
      var btn = $('#rulesClose'); if (btn) { try { btn.focus({ preventScroll: true }); } catch (e) {} }
      try { window.__ttokttokRules80 = { open: true, at: Date.now() }; } catch (e) {}
      return true;
    }
    function close() {
      var el = $('#rulesSheet');
      if (!el || el.hidden) return false;
      el.hidden = true; document.body.classList.remove('rules-open');
      try { if (openedBy && openedBy.focus) openedBy.focus({ preventScroll: true }); } catch (e) {}
      try { window.__ttokttokRules80 = { open: false, at: Date.now() }; } catch (e) {}
      return true;
    }
    function isOpen() { var el = $('#rulesSheet'); return !!(el && !el.hidden); }
    function shareText() {
      var c = TT_FEES.config();
      return '[똑똑쌤 요금·이용 규칙]\n· 숨은 비용 없음 — 회당 ' + w(c.consumerUnit) + ' (수당 ' + w(c.basePayout) + ' + 수수료 ' + w(c.platformFee) + ' 고정)\n' +
        TT_FEES.passList().map(function (x) { return '· ' + x.name + ' ' + w(x.price) + ' (회당 ' + w(x.perValue) + ')'; }).join('\n') +
        '\n· 첫 방문 평가 ' + c.eval.minutes + '분 · 계정당 평생 1회 무료\n' +
        '· 포인트 4회 ' + pct(c.points.p4) + ' / 8회 ' + pct(c.points.p8) + ' / 12회 ' + pct(c.points.p12) + ' (결제 확정 ' + c.points.delayDays + '일 뒤 적립)\n· 노쇼·교체·환불 규칙은 앱의 「요금·이용 규칙」에서 확인하세요.';
    }
    function share() {
      var text = shareText();
      if (navigator.share) { navigator.share({ title: '똑똑쌤 요금·이용 규칙', text: text }).catch(function () {}); return 'share'; }
      try { if (navigator.clipboard) { navigator.clipboard.writeText(text); toast('요금·이용 규칙을 복사했어요.'); return 'copy'; } } catch (e) {}
      toast(text); return 'text';
    }
    document.addEventListener('click', function (e) {
      var t = e.target;
      if (!t || !t.closest) return;
      if (t.closest('[data-open-rules]')) { e.preventDefault(); open(t.closest('[data-open-rules]')); return; }
      if (t.closest('#rulesClose')) { e.preventDefault(); close(); return; }
      if (t.closest('#rulesPrint')) { e.preventDefault(); try { window.print(); } catch (err) {} return; }
      if (t.closest('#rulesShare')) { e.preventDefault(); share(); return; }
    }, true);
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && isOpen()) { e.preventDefault(); e.stopPropagation(); close(); }
    }, true);
    try { if (/[?&]rules=1(?:&|$)/.test(String(location.search || ''))) setTimeout(function () { open(); }, 400); } catch (e) {}
    return { open: open, close: close, isOpen: isOpen, html: html, shareText: shareText, share: share };
  })();

  /* ===================================================================
     v80 · 서버 접수 (TT_INTAKE)
     =================================================================== */
  var TT_INTAKE = (function () {
    var BASE = (TT_AUTH && TT_AUTH.config && TT_AUTH.config.base) || 'https://49-247-132-133.sslip.io';
    function isTestEnv() { try { if (window.__ttIntakeForceLive) return false; return /jsdom/i.test(String(navigator.userAgent || '')); } catch (e) { return false; } }
    function post(path, body, headers) {
      var h = Object.assign({ 'Content-Type': 'application/json' }, headers || {});
      return fetch(BASE + path, { method: 'POST', headers: h, body: JSON.stringify(body || {}), cache: 'no-store' })
        .then(function (r) { return r.json().then(function (d) { return { status: r.status, body: d }; }); })
        .then(function (x) {
          if (!x.body || x.body.ok !== true) { var err = new Error((x.body && x.body.error) || 'intake_failed'); err.code = (x.body && x.body.error) || ''; err.status = x.status; throw err; }
          return x.body;
        });
    }
    function send(kind, payload) {
      if (isTestEnv()) { try { window.__ttokttokIntake80 = { ok: true, synthetic: true, kind: kind }; } catch (e) {} return Promise.resolve({ ok: true, id: (kind === 'booking' ? 'BK' : 'TC') + 'TEST', synthetic: true }); }
      return post(kind === 'booking' ? '/api/intake/booking' : '/api/intake/teacher', payload)
        .then(function (d) { try { window.__ttokttokIntake80 = { ok: true, id: d.id, kind: kind }; } catch (e) {} return d; });
    }
    function adminToken() { try { return (TT_ADMIN.stored() || {}).token || ''; } catch (e) { return ''; } }
    function list() {
      var t = adminToken();
      if (!t) return Promise.resolve({ ok: false, items: [] });
      return fetch(BASE + '/api/intake/list?limit=200', { headers: { 'X-Admin-Token': t }, cache: 'no-store' })
        .then(function (r) { return r.json(); }).catch(function () { return { ok: false, items: [] }; });
    }
    function setStatus(kind, id, status) {
      var t = adminToken();
      if (!t) return Promise.resolve({ ok: false });
      return post('/api/intake/status', { kind: kind, id: id, status: status }, { 'X-Admin-Token': t }).catch(function () { return { ok: false }; });
    }
    return { sendBooking: function (p) { return send('booking', p); }, sendTeacher: function (p) { return send('teacher', p); }, list: list, setStatus: setStatus, isTestEnv: isTestEnv };
  })();

  /* ===================================================================
     v80 · 대표 관리자 모드 (TT_ADMIN) — OTP 서버가 서명한 admin_token 으로만
     =================================================================== */
  var TT_ADMIN = (function () {
    var KEY = 'ttokttok_admin_session_v1';
    var BASE = (TT_AUTH && TT_AUTH.config && TT_AUTH.config.base) || 'https://49-247-132-133.sslip.io';
    var TRUST_SEC = 30 * 24 * 3600;
    var state = { admin: false, checkedAt: 0, phone: '' };
    function nowSec() { return Math.floor(Date.now() / 1000); }
    function read() { try { var raw = SafeStorage.getItem(ttDataKey(KEY)); return raw ? JSON.parse(raw) : null; } catch (e) { return null; } }
    function write(v) { try { SafeStorage.setItem(ttDataKey(KEY), JSON.stringify(v)); } catch (e) {} }
    function clear() { try { SafeStorage.removeItem(ttDataKey(KEY)); } catch (e) {} }
    function stored() { var s = read(); if (!s || !s.token) return null; if (Number(s.trust_until || 0) <= nowSec()) return null; return s; }
    function adopt(sess) {
      if (!sess || !sess.admin || !sess.admin_token) return false;
      var s = { token: String(sess.admin_token), phone: String(sess.phone || ''), saved_at: new Date().toISOString(), trust_until: nowSec() + TRUST_SEC };
      write(s); state.admin = true; state.checkedAt = Date.now(); state.phone = s.phone; syncUI(); return true;
    }
    function post(path, body) {
      try {
        return fetch(BASE + path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}), cache: 'no-store' })
          .then(function (r) { return r.json(); });
      } catch (e) { return Promise.resolve(null); }
    }
    function verify() {
      var s = stored();
      if (!s) { state.admin = false; syncUI(); return Promise.resolve(false); }
      return post('/api/admin/session', { token: s.token }).then(function (d) {
        state.checkedAt = Date.now();
        if (d && d.admin === true) { state.admin = true; state.phone = d.phone || s.phone || ''; }
        else if (d && d.ok === true && d.admin === false) { state.admin = false; clear(); }
        else { state.admin = !!(d === null); }
        syncUI(); return state.admin;
      }).catch(function () { state.admin = true; syncUI(); return true; });
    }
    function isAdmin() { if (state.admin) return true; var s = stored(); return !!(s && s.token); }
    function leave() { clear(); state.admin = false; syncUI(); }
    function syncUI() {
      var on = isAdmin();
      try { document.body.classList.toggle('is-admin80', on); } catch (e) {}
      var badge = $('#adminBadge80'); if (badge) badge.hidden = !on;
      var btn = $('#adminOpen80'); if (btn) btn.hidden = !on;
      var sec = $('#adminAll80'); if (sec) sec.hidden = !on;
      if (on) { try { setTimeout(renderAdminAll80, 0); } catch (e) {} }
      try { window.__ttokttokAdmin80state = { version: 'v80', admin: on, verified: !!state.admin, at: Date.now() }; } catch (e) {}
    }
    return { adopt: adopt, verify: verify, isAdmin: isAdmin, leave: leave, syncUI: syncUI, stored: stored,
      phone: function () { var s = read(); return (s && s.phone) || ''; },
      state: function () { return { admin: isAdmin(), verified: !!state.admin, checkedAt: state.checkedAt }; } };
  })();

  /* v80 · 대표 전체 현황 — 예약·환자·회차권·정산·선생님·포인트·교체/노쇼 요약 */
  function statusKey80(v) {
    var s = String(v == null ? '' : v);
    var map = { '접수': 'received', '접수 대기': 'received', '배정': 'assigned', '확정': 'confirmed',
      '변경': 'rescheduled', '완료': 'completed', '취소': 'canceled', '노쇼': 'no_show' };
    return map[s] || s;
  }
  function passIdOfReceipt80(item) {
    var t = String(item || '');
    if (/12/.test(t)) return 'p12';
    if (/8/.test(t)) return 'p8';
    if (/4/.test(t)) return 'p4';
    return '';
  }
  function pointSummary80() {
    var c = TT_FEES.config(), earn = 0, available = 0, pending = 0, now = Date.now();
    ((account && account.receipts) || []).forEach(function (r) {
      if (!r || (r.status !== 'paid' && r.status !== '무료')) return;
      var amt = Number(r.amount) || 0, p = TT_FEES.pointRateOf(passIdOfReceipt80(r.item));
      if (!p || amt <= 0) return;
      var pts = Math.round(amt * p); earn += pts;
      var at = parseYmd(r.date), due = at ? at.getTime() + Number(c.points.delayDays) * 86400000 : now;
      if (due <= now) available += pts; else pending += pts;
    });
    var teacher = 0;
    ((partner && partner.ledger) || []).forEach(function (r) {
      var g = Number(r && r.grossAmount) || 0;
      if (g > 0) teacher += Math.round(g * (Number(c.points.p8) || 0));
    });
    return { earn: earn, available: available, pending: pending, teacher: teacher };
  }
  function replaceLog80() { try { var raw = SafeStorage.getItem(ttDataKey('ttokttok_replace_log_v1')); return raw ? (JSON.parse(raw) || []) : []; } catch (e) { return []; } }
  function adminAllHtml80() {
    var c = TT_FEES.config(), bookings = (account && account.bookings) || [];
    var st = { received: 0, assigned: 0, confirmed: 0, rescheduled: 0, completed: 0, canceled: 0, no_show: 0 }, patients = {};
    bookings.forEach(function (b) {
      var k = statusKey80(b.status); if (st[k] == null) st[k] = 0; st[k]++;
      var key = String(b.memberName || b.name || '') + '|' + String(b.phone || '');
      if (key !== '|') patients[key] = 1;
    });
    var remain = 0, passCount = 0, today = todayLabel();
    ((account && account.passes) || []).forEach(function (p) { remain += Number(p.remaining) || 0; passCount++; });
    var ledger = (partner && partner.ledger) || [], todayDue = 0, todayPaid = 0, monthGross = 0, monthPayout = 0, thisMonth = today.slice(0, 7);
    ledger.forEach(function (r) {
      var g = Number(r.grossAmount) || 0;
      if (g <= 0) return;
      if (String(r.visitDate || r.date || '').slice(0, 7) === thisMonth) { monthGross += g; monthPayout += Number(r.payoutAmount || r.payout) || 0; }
      if (String(r.dueDate || '').slice(0, 10) === today.replace(/\./g, '-')) {
        if (r.status === 'paid') todayPaid += Number(r.payoutAmount || r.payout) || 0; else todayDue += Number(r.payoutAmount || r.payout) || 0;
      }
    });
    if (!todayDue && !todayPaid) ledger.forEach(function (r) {
      if (Number(r.grossAmount) > 0 && String(r.visitDate || r.date || '') === today && r.status !== 'paid') todayDue += Number(r.payoutAmount || r.payout) || 0;
    });
    var tlist = (typeof teachers !== 'undefined' && teachers) ? teachers : [];
    var activeTeachers = tlist.filter(function (t) { return t && (t.status === 'active' || t.status === 'approved' || t.verified); }).length;
    var pt = pointSummary80(), rlog = replaceLog80();
    var noshow = bookings.filter(function (b) { return statusKey80(b.status) === 'no_show'; });
    var cards = [
      ['예약 전체', bookings.length + '건', '확정 ' + st.confirmed + ' · 완료 ' + st.completed + ' · 접수 ' + st.received],
      ['환자', Object.keys(patients).length + '명', '이 기기 예약 기준'],
      ['회차권', passCount + '장', '남은 회차 ' + remain + '회'],
      ['오늘 정산', won(todayDue) + ' 예정', '지급 완료 ' + won(todayPaid)],
      ['이번 달', won(monthGross) + ' 결제', '선생님 지급 ' + won(monthPayout)],
      ['선생님', tlist.length + '명', '활동·승인 ' + activeTeachers + '명'],
      ['포인트(환자)', TT_FEES.won0(pt.available) + 'P', '적립 예정 ' + TT_FEES.won0(pt.pending) + 'P'],
      ['포인트(선생님)', TT_FEES.won0(pt.teacher) + 'P', '출금 가능 추정'],
      ['교체·노쇼', (noshow.length + rlog.length) + '건', '노쇼 ' + noshow.length + ' · 교체 ' + rlog.length]
    ];
    var cardsEl = $('#adminAllCards80');
    if (cardsEl) cardsEl.innerHTML = cards.map(function (x) {
      return '<div class="admin-stat"><span>' + esc(x[0]) + '</span><b>' + esc(x[1]) + '</b><em>' + esc(x[2]) + '</em></div>';
    }).join('');
    var rows = [];
    rows.push('<div class="admin-card"><p class="admin-name" style="display:block">예약 상태</p>' +
      Object.keys(st).map(function (k) { return '<div class="sum-row"><span>' + esc(k) + '</span><b>' + st[k] + '</b></div>'; }).join('') + '</div>');
    var logs = noshow.slice(0, 5).map(function (b) {
      return '<div class="sum-row"><span>' + esc(b.no || '-') + ' · ' + esc(b.memberName || b.name || '') + '</span><b>노쇼' + (b.noShowReason ? ' · ' + esc(b.noShowReason) : '') + '</b></div>';
    }).concat(rlog.slice(0, 5).map(function (r) {
      return '<div class="sum-row"><span>' + esc(r.no || '-') + ' · ' + esc(r.memberName || '') + '</span><b>교체 · ' + esc(r.reasonLabel || r.reason || '-') + '</b></div>';
    }));
    if (logs.length) rows.push('<div class="admin-card"><p class="admin-name" style="display:block">교체·노쇼 로그</p>' + logs.join('') + '</div>');
    var listEl = $('#adminAllList80'); if (listEl) listEl.innerHTML = rows.join('');
    var f = $('#adminFeeForm80');
    if (f) f.innerHTML = '<div class="card-head mb-6"><h2>요금 파라미터</h2><span class="status">설정값</span></div>' +
      '<p class="cc-line">바꾸면 이 기기의 요금 계산·규칙 페이지에 바로 반영되고, 이전 값은 조정 이력에 남아요. 이미 판 회차권에는 소급하지 않아요.</p>' +
      '<div class="af-grid">' +
      '<label>기준 수당(원)<input type="number" inputmode="numeric" autocomplete="off" id="afBase" value="' + Number(c.basePayout) + '" min="0" step="1000"></label>' +
      '<label>수수료(원)<input type="number" inputmode="numeric" autocomplete="off" id="afFee" value="' + Number(c.platformFee) + '" min="0" step="1000"></label>' +
      '<label>4회권(원)<input type="number" inputmode="numeric" autocomplete="off" id="afP4" value="' + Number(c.passes.p4.price) + '" min="0" step="1000"></label>' +
      '<label>8회권(원)<input type="number" inputmode="numeric" autocomplete="off" id="afP8" value="' + Number(c.passes.p8.price) + '" min="0" step="1000"></label>' +
      '<label>12회권(원)<input type="number" inputmode="numeric" autocomplete="off" id="afP12" value="' + Number(c.passes.p12.price) + '" min="0" step="1000"></label>' +
      '<label>포인트 4회(%)<input type="number" inputmode="numeric" autocomplete="off" id="afPt4" value="' + (Number(c.points.p4) * 100) + '" min="0" max="30" step="0.5"></label>' +
      '<label>포인트 8회(%)<input type="number" inputmode="numeric" autocomplete="off" id="afPt8" value="' + (Number(c.points.p8) * 100) + '" min="0" max="30" step="0.5"></label>' +
      '<label>포인트 12회(%)<input type="number" inputmode="numeric" autocomplete="off" id="afPt12" value="' + (Number(c.points.p12) * 100) + '" min="0" max="30" step="0.5"></label>' +
      '</div>' +
      '<button class="btn btn-teal mt-10" type="button" id="afSave80">요금 설정 저장</button>' +
      '<p class="fine mt-8">저장은 이 기기에만 적용돼요. 기본값으로 되돌리려면 <button class="sec-link" type="button" id="afReset80">기본값 복원</button></p>';
    var h = $('#adminFeeHist80');
    if (h) {
      var hist = TT_FEES.history().slice(0, 3);
      h.innerHTML = hist.length ? '<div class="admin-card"><p class="admin-name" style="display:block">요금 조정 이력</p>' + hist.map(function (r) {
        return '<div class="sum-row"><span>' + esc(String(r.at || '').replace('T', ' ').slice(0, 16)) + '</span><b>' + esc(r.reason || '변경') + '</b></div>';
      }).join('') + '</div>' : '';
    }
  }
  function refreshPasses80() {
    var list = [TT_FEES.passOf('eval')].concat(TT_FEES.passList().map(function (x) {
      var row = { id: x.id, name: x.name, sessions: x.sessions, price: x.price, listPrice: x.listPrice, per: x.per, tag: x.tag, sub: x.sub, note: '' };
      if (x.id === 'p8') row.best = true;
      return row;
    }));
    passes.length = 0; Array.prototype.push.apply(passes, list);
    try { renderPasses(); } catch (e) {}
    try { updateTotal(); } catch (e) {}
  }
  function renderAdminAll80() {
    if (!TT_ADMIN.isAdmin()) return;
    var sec = $('#adminAll80'); if (!sec) return;
    sec.hidden = false;
    try { adminAllHtml80(); } catch (e) {}
    try { renderIntake80(); } catch (e) {}
  }
  var INTAKE_STATUS_LABEL80 = { received: '접수', contacted: '연락 완료', assigned: '배정 완료', done: '처리 완료', canceled: '취소' };
  function renderIntake80() {
    var box = $('#adminIntake80'); if (!box) return;
    var sub = $('#adminIntakeSub80');
    box.innerHTML = '<div class="intake-row"><div class="intake-meta">서버에서 접수 목록을 불러오는 중…</div></div>';
    TT_INTAKE.list().then(function (d) {
      if (!d || !d.ok) { box.innerHTML = '<div class="intake-row"><div class="intake-meta">접수 목록을 불러오지 못했어요. 서버 연결과 관리자 인증을 확인해 주세요.</div></div>'; if (sub) sub.textContent = '서버 연결 실패 · 대표 인증 필요'; return; }
      var items = d.items || [];
      if (sub) sub.textContent = '서버에 저장된 접수 ' + items.length + '건 · 최신순';
      if (!items.length) { box.innerHTML = '<div class="intake-row"><div class="intake-meta">아직 서버로 들어온 접수가 없어요.</div></div>'; return; }
      box.innerHTML = items.map(function (it) {
        var isT = it.kind === 'teacher', label = isT ? '선생님 지원' : '예약';
        var when = String(it.receivedAt || '').replace('T', ' ').slice(0, 16), bits = [];
        if (it.region) bits.push(it.region);
        if (it.symptoms) bits.push(it.symptoms);
        if (it.field) bits.push(it.field);
        if (it.wishTime) bits.push('희망 ' + it.wishTime);
        if (it.career) bits.push('경력 ' + it.career);
        var acts = ['contacted', 'assigned', 'done'].map(function (k) {
          return '<button class="chip' + (it.status === k ? ' is-on' : '') + '" type="button" data-intake-status="' + k + '" data-intake-kind="' + (isT ? 'teacher' : 'booking') + '" data-intake-id="' + esc(it.id) + '" aria-pressed="' + (it.status === k) + '">' + INTAKE_STATUS_LABEL80[k] + '</button>';
        }).join('');
        return '<div class="intake-row" data-intake-item="' + esc(it.id) + '">' +
          '<div class="intake-top"><b>' + esc(label) + ' · ' + esc(it.name || '') + '</b><span>' + esc(when) + '</span></div>' +
          '<div class="intake-meta">' + esc(String(it.phone || '').replace(/^(\d{3})-?(\d{3,4})-?(\d{4})$/, '$1-****-$3')) + ' · ' + esc(it.id) + ' · ' + esc(INTAKE_STATUS_LABEL80[it.status] || it.status) + '</div>' +
          (bits.length ? '<div class="intake-meta">' + esc(bits.join(' · ')) + '</div>' : '') +
          '<div class="intake-acts">' + acts + '</div></div>';
      }).join('');
    });
  }
  document.addEventListener('click', function (e) {
    var t = e.target;
    if (!t || !t.closest) return;
    if (t.closest('#adminOpen80') || t.closest('#adminBadge80')) {
      e.preventDefault();
      try { setRole('admin', 'admin'); } catch (err) {}
      try { setTimeout(renderAdminAll80, 30); } catch (err) {}
      return;
    }
    var st = t.closest('[data-intake-status]');
    if (st) {
      e.preventDefault();
      st.disabled = true;
      TT_INTAKE.setStatus(st.getAttribute('data-intake-kind'), st.getAttribute('data-intake-id'), st.getAttribute('data-intake-status')).then(function (r) {
        st.disabled = false;
        if (r && r.ok) { try { toast('접수 상태를 바꿨어요.'); } catch (err) {} renderIntake80(); }
        else { try { toast('상태를 바꾸지 못했어요.'); } catch (err) {} }
      });
      return;
    }
    if (t.closest('#afSave80')) {
      e.preventDefault();
      TT_FEES.update({
        basePayout: Math.max(0, Number(($('#afBase') || {}).value) || 0),
        platformFee: Math.max(0, Number(($('#afFee') || {}).value) || 0),
        passes: { p4: { price: Math.max(0, Number(($('#afP4') || {}).value) || 0) }, p8: { price: Math.max(0, Number(($('#afP8') || {}).value) || 0) }, p12: { price: Math.max(0, Number(($('#afP12') || {}).value) || 0) } },
        points: { p4: Math.max(0, Number(($('#afPt4') || {}).value) || 0) / 100, p8: Math.max(0, Number(($('#afPt8') || {}).value) || 0) / 100, p12: Math.max(0, Number(($('#afPt12') || {}).value) || 0) / 100 }
      }, { actor: 'admin', reason: '대표 요금 설정 변경' });
      TT_FEES.reload(); refreshPasses80(); renderAdminAll80();
      try { toast('요금 설정을 저장했어요. 조정 이력에 남겼어요.'); } catch (err) {}
      return;
    }
    if (t.closest('#afReset80')) {
      e.preventDefault();
      TT_FEES.update({ basePayout: TT_FEES.DEFAULTS.basePayout, platformFee: TT_FEES.DEFAULTS.platformFee, passes: TT_FEES.DEFAULTS.passes, points: TT_FEES.DEFAULTS.points }, { actor: 'admin', reason: '기본값 복원' });
      TT_FEES.reload(); refreshPasses80(); renderAdminAll80();
      try { toast('요금 설정을 기본값으로 되돌렸어요.'); } catch (err) {}
      return;
    }
    if (t.closest('#retryIntake80')) {
      e.preventDefault();
      var lb = lastBooking || {};
      TT_INTAKE.sendBooking({ name: lb.name || '', phone: lb.phone || '', region: lb.region || '', symptoms: '', wishTime: (lb.dateLabel || '') + ' ' + (lb.time || ''), passName: lb.passName || '', note: '' })
        .then(function (r) { var v = $('#doneServerVal'); if (v) v.textContent = '접수 완료 · ' + r.id; var box = $('#intakeFail80'); if (box) box.remove(); toast('예약이 서버로 접수됐어요.'); })
        .catch(function () { toast('다시 전송하지 못했어요. 문자로 보내 주세요.'); });
      return;
    }
    var rb = t.closest('[data-replace-reason]');
    if (rb) {
      e.preventDefault();
      var code = rb.getAttribute('data-replace-reason'), no = rb.getAttribute('data-replace-no') || '';
      var labels = { area: '지역·이동 거리', symptom: '증상 미스매치', style: '성향 불화', fault: '선생님 과실' };
      try {
        var raw = SafeStorage.getItem(ttDataKey('ttokttok_replace_log_v1')), list = raw ? (JSON.parse(raw) || []) : [];
        list.unshift({ id: 'rep_' + Date.now(), at: new Date().toISOString(), no: no, reason: code, reasonLabel: labels[code] || code });
        SafeStorage.setItem(ttDataKey('ttokttok_replace_log_v1'), JSON.stringify(list.slice(0, 100)));
        toast('교체 사유를 기록했어요 · ' + (labels[code] || code)); renderAdminAll80();
      } catch (err) {}
      return;
    }
  }, true);

  /* v80 · 점검용 읽기 훅 — 비밀값은 담지 않는다. */
  try {
    window.__ttokttokFees80 = { config: TT_FEES.config, get: TT_FEES.get, passList: TT_FEES.passList, passOf: TT_FEES.passOf,
      quote: TT_FEES.quote, pointRateOf: TT_FEES.pointRateOf, tierOf: TT_FEES.tierOf, update: TT_FEES.update,
      history: TT_FEES.history, defaults: TT_FEES.DEFAULTS };
    window.__ttokttokRules80open = TT_RULES.open;
    window.__ttokttokAdmin80 = { isAdmin: TT_ADMIN.isAdmin, state: TT_ADMIN.state, adopt: TT_ADMIN.adopt, verify: TT_ADMIN.verify, leave: TT_ADMIN.leave };
    window.__ttokttokIntake80api = { booking: TT_INTAKE.sendBooking, teacher: TT_INTAKE.sendTeacher, list: TT_INTAKE.list };
  } catch (e) { try { window.__ttokttokHookError80 = String(e && e.message || e); } catch (x) {} }
  try {
    setTimeout(function () { try { TT_ADMIN.verify(); } catch (e) {} }, 900);
    setTimeout(function () { try { TT_ADMIN.syncUI(); } catch (e) {} }, 1200);
  } catch (e) {}
