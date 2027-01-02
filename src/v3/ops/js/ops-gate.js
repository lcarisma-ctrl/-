/* ==========================================================================
   똑똑쌤 v253 — 운영 콘솔 관리자 게이트(휴대폰 OTP)
   · POST /api/otp/send {phone} · POST /api/otp/verify {phone, code}
   · 응답이 admin:true + admin_token 일 때만 통과 → ttokttok_admin_session_v1 · ttokttok_auth_session_v1 저장
   · 비관리자 번호는 통과하지 않고 안내만 한다(세션 저장 0).
   ========================================================================== */
(function () {
  'use strict';
  var D = document, OPS = window.OPS;
  if (!OPS) return;
  var esc = OPS.esc;

  function otpErrText(err, stage) {
    var code = String((err && err.code) || '');
    var kind = (code === 'too_soon' || code === 'rate' || code === 'rate_limited' || code === 'phone_daily_limit' || code === 'daily_cap_reached') ? 'rate'
      : (code === 'invalid_phone' || code === 'phone') ? 'phone'
        : code === 'code_mismatch' ? 'invalid'
          : (code === 'code_expired' || code === 'no_code') ? 'expired'
            : code === 'too_many_attempts' ? 'locked'
              : (code === 'network' || code === 'timeout') ? 'network' : 'server';
    if (kind === 'rate') return '문자를 너무 자주 보냈어요. 잠시 뒤에 다시 시도해 주세요.';
    if (kind === 'phone') return '이 번호로는 문자를 보낼 수 없어요. 번호를 다시 확인해 주세요.';
    if (kind === 'invalid') {
      var left = err && err.attemptsLeft;
      return '인증번호가 맞지 않아요. 문자를 다시 확인해 주세요.' + (left != null && left >= 0 ? ' (남은 시도 ' + left + '회)' : '');
    }
    if (kind === 'expired') return '인증번호가 만료됐어요. 다시 받기를 눌러 주세요.';
    if (kind === 'locked') return '인증번호를 여러 번 틀렸어요. 잠시 뒤 인증번호를 다시 받아 주세요.';
    if (kind === 'network') return '인터넷 연결을 확인하고 다시 시도해 주세요.';
    if (stage === 'send') return '지금은 문자를 보내지 못했어요. 잠시 뒤 다시 시도해 주세요.';
    return '인증을 마치지 못했어요. 잠시 뒤에 다시 시도해 주세요.';
  }

  function gateState() { return OPS.state.gate; }
  function phoneValid(p) { return /^01[0-9]{8,9}$/.test(OPS.digits(p)); }

  OPS.gateReset = function (notice) {
    var g = gateState();
    if (g.timer) { clearInterval(g.timer); g.timer = null; }
    g.step = 'phone'; g.phone = ''; g.code = ''; g.sending = false; g.verifying = false;
    g.error = ''; g.notice = notice || ''; g.resendAt = 0;
  };

  OPS.gateHtml = function () {
    var g = gateState();
    var demo = OPS.isDemo();
    var notice = g.notice || OPS.state.gateNotice || '';
    var brand = '<div class="op-gate-brand"><img src="assets/logo-180.png" alt="" width="30" height="30"><span>똑똑<em>쌤</em></span></div>';
    var head = ''
      + '<div class="op-gate-ic" aria-hidden="true">' + OPS.icon('shield', { size: 30 }) + '</div>'
      + '<p class="op-eyebrow">운영 콘솔 · 운영자 전용</p>'
      + '<h1 id="opsGateTitle">운영 콘솔에<br>로그인해요</h1>'
      + '<p class="lead">대표·운영 스태프 번호로 문자 인증을 하면 오늘 · 배정 · 상담 · 정산 · 더보기를 열 수 있어요.</p>';
    var body = '';
    if (g.step === 'phone') {
      body = '<div class="op-gate-form">'
        + '<div class="op-field"><label for="opsGatePhone">휴대폰 번호</label>'
        + '<input id="opsGatePhone" type="tel" inputmode="numeric" autocomplete="tel" maxlength="13" placeholder="010-0000-0000" aria-label="관리자 휴대폰 번호" value="' + esc(OPS.fmtPhoneInput(g.phone)) + '"></div>'
        + '<button class="btn" type="button" id="opsGateSend"' + (g.sending ? ' disabled aria-busy="true"' : (phoneValid(g.phone) ? '' : ' disabled')) + '>' + (g.sending ? '인증번호 보내는 중…' : '인증번호 받기') + '</button>'
        + '</div>';
    } else {
      var digits = String(g.code || '');
      var boxes = '';
      for (var i = 0; i < 6; i += 1) {
        boxes += '<input type="text" inputmode="numeric" maxlength="1" autocomplete="' + (i === 0 ? 'one-time-code' : 'off') + '" enterkeyhint="' + (i === 5 ? 'done' : 'next') + '" spellcheck="false" data-otp="' + i + '" aria-label="인증번호 ' + (i + 1) + '번째 자리" value="' + esc(digits.charAt(i) || '') + '">';
      }
      body = '<div class="op-gate-form">'
        + '<p class="lead" style="margin:0 0 12px">' + esc(OPS.fmtPhone(g.phone)) + ' 번호로 보낸 6자리를 입력해 주세요.</p>'
        + '<div class="op-otp-row" id="opsOtpRow" role="group" aria-label="인증번호 6자리">' + boxes + '</div>'
        + '<div class="resend"><span id="opsGateResend">' + '문자를 받지 못했나요?' + '</span>'
        + '<button type="button" id="opsGateResendBtn">다시 받기</button></div>'
        + '<button class="btn" type="button" id="opsGateVerify"' + (g.verifying ? ' disabled aria-busy="true"' : (digits.length === 6 ? '' : ' disabled')) + '>' + (g.verifying ? '확인 중…' : '확인') + '</button>'
        + '</div>';
    }
    var err = g.error ? '<p class="gate-err" role="alert" id="opsGateErr">' + esc(g.error) + '</p>' : '';
    var note = notice ? '<p class="gate-ok" role="status">' + esc(notice) + '</p>' : '';
    var links = g.step === 'otp'
      ? '<div class="gate-links"><button type="button" id="opsGateBack">번호 다시 입력</button></div>'
      : '<div class="gate-links"><a href="index.html?v=257">환자 앱으로 가기</a><span aria-hidden="true">·</span><a href="#screen=tp-home">선생님 화면 보기</a></div>';

    return '<section class="op-gate" aria-labelledby="opsGateTitle">'
      + brand + head + note + err + body + links
      + '<div class="op-gate-foot">'
      + (demo ? '<p><b>시연용 미리보기</b> · 실제 문자 인증과 서버 전송을 하지 않아요.</p>' : '<p>운영자 번호로만 열려요. 환자·보호자는 똑똑쌤 앱을 이용해 주세요.</p>')
      + '</div></section>';
  };

  /* 게이트 렌더 뒤 DOM 연결 — 입력 중에는 화면을 다시 그리지 않는다 */
  OPS.gateBind = function () {
    var g = gateState();
    var phoneEl = D.getElementById('opsGatePhone');
    var sendEl = D.getElementById('opsGateSend');
    if (phoneEl) {
      phoneEl.addEventListener('input', function () {
        var fmt = OPS.fmtPhoneInput(phoneEl.value);
        if (phoneEl.value !== fmt) phoneEl.value = fmt;
        g.phone = OPS.digits(fmt);
        if (sendEl) sendEl.disabled = !!g.sending || !phoneValid(g.phone);
      });
      phoneEl.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); OPS.gateSend(); }
      });
    }
    if (sendEl) sendEl.addEventListener('click', function () { OPS.gateSend(); });
    var backEl = D.getElementById('opsGateBack');
    if (backEl) backEl.addEventListener('click', function () {
      var gg = gateState();
      if (gg.timer) { clearInterval(gg.timer); gg.timer = null; }
      gg.step = 'phone'; gg.code = ''; gg.error = '';
      OPS.render();
    });
    var row = D.getElementById('opsOtpRow');
    if (row) {
      var inputs = Array.prototype.slice.call(row.querySelectorAll('input'));
      var collect = function () { return inputs.map(function (el) { return OPS.digits(el.value).slice(0, 1); }).join(''); };
      var syncVerify = function () {
        g.code = collect();
        var btn = D.getElementById('opsGateVerify');
        if (btn) btn.disabled = !!g.verifying || g.code.length !== 6;
      };
      inputs.forEach(function (el, idx) {
        el.addEventListener('input', function () {
          var v = OPS.digits(el.value);
          el.value = v ? v.slice(-1) : '';
          if (v && idx < 5) { try { inputs[idx + 1].focus(); } catch (e) {} }
          syncVerify();
        });
        el.addEventListener('keydown', function (e) {
          if (e.key === 'Backspace' && !el.value && idx > 0) { try { inputs[idx - 1].focus(); } catch (e2) {} }
          if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); g.code = collect(); OPS.gateVerify(); }
        });
        el.addEventListener('paste', function (e) {
          var txt = '';
          try { txt = (e.clipboardData || window.clipboardData).getData('text') || ''; } catch (e3) {}
          var d = OPS.digits(txt).slice(0, 6);
          if (!d) return;
          e.preventDefault();
          for (var k = 0; k < 6; k += 1) inputs[k].value = d.charAt(k) || '';
          g.code = collect();
          syncVerify();
          try { inputs[Math.min(5, d.length - 1)].focus(); } catch (e4) {}
        });
      });
      var firstEmpty = inputs.filter(function (el) { return !el.value; })[0];
      try { (firstEmpty || inputs[5]).focus(); } catch (e5) {}
      g.code = collect();
      var verifyEl = D.getElementById('opsGateVerify');
      if (verifyEl) verifyEl.addEventListener('click', function () { g.code = collect(); OPS.gateVerify(); });
      var reEl = D.getElementById('opsGateResendBtn');
      if (reEl) reEl.addEventListener('click', function () { OPS.gateSend(true); });
      /* 다시 받기 카운트다운 */
      if (g.timer) { clearInterval(g.timer); g.timer = null; }
      var tick = function () {
        var txt = D.getElementById('opsGateResend');
        var btn = D.getElementById('opsGateResendBtn');
        if (!txt || !btn) { if (g.timer) { clearInterval(g.timer); g.timer = null; } return; }
        var left = Math.max(0, Math.ceil((g.resendAt - Date.now()) / 1000));
        if (left > 0) { txt.textContent = '다시 받기까지 ' + left + '초'; btn.disabled = true; }
        else { txt.textContent = '문자를 받지 못했나요?'; btn.disabled = !!g.sending; if (g.timer) { clearInterval(g.timer); g.timer = null; } }
      };
      tick();
      if (g.resendAt > Date.now()) g.timer = setInterval(tick, 500);
    }
  };

  OPS.gateSend = function (isResend) {
    var g = gateState();
    if (g.sending) return;
    var phone = OPS.normPhone(g.phone);
    if (!phoneValid(phone)) { g.error = '휴대폰 번호를 다시 확인해 주세요.'; OPS.render(); return; }
    if (OPS.isDemo()) { g.error = '시연 모드예요. 실제 문자 인증을 보내지 않아요.'; OPS.render(); return; }
    g.sending = true; g.error = '';
    OPS.render();
    OPS.apiPost('/api/otp/send', { phone: phone }, { noAuth: true }).then(function (x) {
      g.sending = false;
      if (x.status === 200 && x.body && x.body.ok !== false) {
        g.step = 'otp'; g.code = ''; g.phone = phone; g.error = '';
        g.notice = isResend ? '인증번호를 다시 보냈어요.' : '';
        g.resendAt = Date.now() + 30000;
        OPS.render();
        return;
      }
      var code = (x.body && x.body.error) || ('http_' + x.status);
      var e = { code: code, attemptsLeft: x.body && x.body.attempts_left };
      g.error = otpErrText(e, 'send');
      OPS.render();
    }).catch(function (err) {
      g.sending = false; g.error = otpErrText({ code: (err && err.code) || 'network' }, 'send');
      OPS.render();
    });
  };

  OPS.gateVerify = function () {
    var g = gateState();
    if (g.verifying) return;
    var code = OPS.digits(g.code);
    if (code.length !== 6) { g.error = '인증번호 6자리를 입력해 주세요.'; OPS.render(); return; }
    if (OPS.isDemo()) { g.error = '시연 모드예요. 실제 인증을 하지 않아요.'; OPS.render(); return; }
    var phone = OPS.normPhone(g.phone);
    g.verifying = true; g.error = ''; g.notice = '';
    OPS.render();
    OPS.apiPost('/api/otp/verify', { phone: phone, code: code }, { noAuth: true }).then(function (x) {
      g.verifying = false;
      var d = x.body || {};
      if (x.status === 200 && d.ok !== false && d.verified === true) {
        if (d.admin === true && d.admin_token) {
          try {
            OPS.saveLogin(d, phone);
          } catch (e) {
            g.error = '로그인 세션을 저장하지 못했어요. 다시 시도해 주세요.';
            OPS.render(); return;
          }
          g.code = ''; g.error = ''; g.notice = '';
          OPS.state.sessionExpired = false; OPS.state.gateNotice = '';
          OPS.auditLog('로그인', '운영 콘솔 · ' + OPS.fmtPhone(phone));
          if (g.timer) { clearInterval(g.timer); g.timer = null; }
          OPS.bootConsole();
          return;
        }
        g.code = ''; g.error = '';
        g.notice = '';
        g.step = 'otp';
        g.error = '이 번호는 운영자 권한이 없어요. 대표·운영 스태프 번호로 다시 인증해 주세요.';
        OPS.render();
        return;
      }
      var e = { code: (d.error || ('http_' + x.status)), attemptsLeft: d.attempts_left };
      if (x.status !== 200 && !d.error) e.code = 'server';
      g.error = otpErrText(e, 'verify');
      OPS.render();
    }).catch(function (err) {
      g.verifying = false;
      g.error = otpErrText({ code: (err && err.code) || 'network' }, 'verify');
      OPS.render();
    });
  };

  /* 저장된 관리자 세션 확인 — 서버가 명확히 admin:false 라고 답한 경우에만 해제한다(네트워크 실패로 잠그지 않음) */
  OPS.verifyAdminSession = function () {
    if (OPS.isDemo()) return;
    var tok = OPS.adminToken();
    if (!tok) return;
    OPS.apiPost('/api/admin/session', { token: tok }, { noAuth: true, timeout: 10000 }).then(function (x) {
      if (x.status === 200 && x.body && x.body.ok === true && x.body.admin === false) {
        try { window.localStorage.removeItem(OPS.KEYS.admin); } catch (e) {}
        try {
          var s = JSON.parse(window.localStorage.getItem(OPS.KEYS.auth) || 'null');
          if (s) { s.admin = false; s.admin_token = ''; window.localStorage.setItem(OPS.KEYS.auth, JSON.stringify(s)); }
        } catch (e2) {}
        OPS.gateReset('관리자 세션이 만료됐어요. 다시 인증해 주세요.');
        OPS.render();
      }
    }).catch(function () {});
  };
})();
