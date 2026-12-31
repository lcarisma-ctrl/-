/* ==========================================================================
   똑똑쌤 v252 — 운영 콘솔 '정산' 탭
   · GET  /api/pay/orders?limit=100 (X-Admin-Token) — 토스 실결제 주문(최신순)
   · POST /api/pay/cancel {orderId, cancelReason} (X-Admin-Token) — 전액 취소(확인 시트 + 사유 필수)
   · 상태 세그먼트: 전체 · 완료 · 취소 / 정산 기준·포인트·인센티브 안내(고정 정책)
   ========================================================================== */
(function () {
  'use strict';
  var OPS = window.OPS;
  if (!OPS) return;
  var esc = OPS.esc, icon = OPS.icon;

  var O_META = {
    done: { label: '결제완료', cls: 'is-done' },
    canceled: { label: '취소됨', cls: 'is-off' },
    partial_canceled: { label: '부분 취소', cls: 'is-off' },
    pending: { label: '결제 대기', cls: 'is-wait' },
    confirming: { label: '확인 중', cls: 'is-wait' }
  };
  OPS.orderStatusMeta = function (st) { return O_META[String(st || '')] || { label: String(st || '대기'), cls: '' }; };

  function payMatch(o, f) {
    var st = String((o && o.status) || '');
    if (!f || f === 'all') return true;
    if (f === 'done') return st === 'done';
    if (f === 'canceled') return st === 'canceled' || st === 'partial_canceled';
    if (f === 'pending') return st === 'pending' || st === 'confirming';
    return true;
  }
  OPS.payMatch = payMatch;

  function orderRowHtml(o) {
    var sm = OPS.orderStatusMeta(o.status);
    var methodTxt = [o.method, o.easyPay].filter(Boolean).join(' · ');
    var whoTxt = [o.customerName, o.phoneMasked].filter(Boolean).join(' ');
    var atTxt = o.approvedAt ? OPS.fmtAtShort(o.approvedAt) : (o.createdAt ? OPS.fmtAtShort(o.createdAt) : '');
    var m1 = [o.passName || '—', atTxt, methodTxt, whoTxt].filter(Boolean).join(' · ');
    var m2 = o.orderId + (o.bookingId ? ' · 예약 ' + o.bookingId : '');
    var cancels = Array.isArray(o.cancels) ? o.cancels : [];
    var html = '<button class="op-order' + (o.status === 'canceled' ? ' is-off' : '') + '" type="button" data-open-order="' + esc(o.orderId || '') + '" aria-label="주문 ' + esc(o.orderId || '') + ' ' + esc(sm.label) + ' ' + esc(OPS.won(o.amount)) + ' 상세 보기">'
      + '<span class="o-top"><span class="o-amt">' + esc(OPS.won(o.amount)) + '</span><span class="op-status ' + sm.cls + '">' + esc(sm.label) + '</span></span>'
      + '<span class="o-m1">' + esc(m1) + '</span>'
      + '<span class="o-m2">' + esc(m2) + '</span>';
    if (cancels.length) {
      html += '<span class="o-cancel">취소 ' + esc(OPS.fmtAtShort(cancels[cancels.length - 1].canceledAt)) + ' · -' + esc(OPS.won(cancels[cancels.length - 1].cancelAmount != null ? cancels[cancels.length - 1].cancelAmount : o.amount)) + ' · ' + esc(cancels[cancels.length - 1].cancelReason || '—') + '</span>';
    }
    html += '</button>';
    return html;
  }

  OPS.payHtml = function () {
    var st = OPS.state;
    var orders = st.orders.items || [];
    var seg = st.segPay;
    if (['all', 'done', 'canceled'].indexOf(seg) === -1) seg = 'all';
    var loading = st.orders.loading && !orders.length;
    var err = st.orders.error && !orders.length ? st.orders.error : '';
    var cnt = { all: orders.length, done: 0, canceled: 0, pending: 0 };
    var sum = { done: 0, canceled: 0 };
    orders.forEach(function (o) {
      var s = String(o.status || '');
      if (s === 'done') { cnt.done += 1; sum.done += Number(o.amount) || 0; }
      else if (s === 'canceled' || s === 'partial_canceled') { cnt.canceled += 1; sum.canceled += Number(o.amount) || 0; }
      else if (s === 'pending' || s === 'confirming') cnt.pending += 1;
    });
    var sub = loading ? '불러오는 중' : (orders.length ? ('결제완료 ' + cnt.done + '건 · ' + OPS.won(sum.done)) : '토스 카드 결제 내역 · 정산 기준');
    var html = OPS.headHtml('정산', sub, { refresh: true, loading: st.orders.loading });
    html += OPS.demoNoteHtml();
    html += OPS.bannerHtml();

    if (loading) { html += OPS.intakeLoadingHtml(); return html; }
    if (err) { html += OPS.intakeErrorHtml(err); return html; }

    /* ---- 결제 요약 ---- */
    var pill = OPS.isDemo() ? '<span class="op-pill is-blue">시연 예시</span>' : (st.orders.loading ? '<span class="op-pill is-gray">불러오는 중</span>' : (err ? '<span class="op-pill is-warn">미연결</span>' : '<span class="op-pill is-blue">실결제</span>'));
    html += '<section class="op-sec" aria-label="결제 요약">'
      + '<div class="op-sum-card"><div class="s-top"><b>카드 결제 요약</b>' + pill + '</div>'
      + '<div class="op-sum-grid">'
      + '<div class="c"><span>완료 ' + cnt.done + '건</span><b class="' + (cnt.done ? 'is-done' : 'is-zero') + '">' + esc(OPS.won(sum.done)) + '</b></div>'
      + '<div class="c"><span>취소 ' + cnt.canceled + '건</span><b class="' + (cnt.canceled ? '' : 'is-zero') + '">' + esc(OPS.won(sum.canceled)) + '</b></div>'
      + '<div class="c"><span>정산 대기</span><b class="' + (cnt.pending ? '' : 'is-zero') + '">' + (cnt.pending ? cnt.pending + '건' : '0건') + '</b></div>'
      + '</div></div></section>';

    /* ---- 상태 세그먼트 ---- */
    html += '<div class="op-seg" role="tablist" aria-label="결제 상태">'
      + segBtn('all', '전체', cnt.all, seg) + segBtn('done', '완료', cnt.done, seg) + segBtn('canceled', '취소', cnt.canceled, seg)
      + '</div>';

    if (st.orders.error && orders.length) {
      html += '<div class="op-banner" role="alert">' + icon('alert', { size: 18 }) + '<span>새로고침하지 못했어요. ' + esc(OPS.errText(st.orders.error)) + '</span><button type="button" data-act="refresh">다시 시도</button></div>';
    }

    var list = orders.filter(function (o) { return payMatch(o, seg); });
    if (!list.length) {
      var et = seg === 'all' ? '카드 결제 내역이 없어요' : (seg === 'done' ? '결제완료 주문이 없어요' : '취소된 주문이 없어요');
      var es = seg === 'all' ? '고객이 토스페이먼츠로 결제하면 여기에 표시돼요.' : '다른 상태를 눌러 보세요.';
      html += '<section class="op-sec"><div class="op-empty" style="margin-top:12px"><div class="e-ic">' + icon('card', { size: 24 }) + '</div><b>' + et + '</b><p>' + es + '</p></div></section>';
    } else {
      html += '<section class="op-sec" aria-label="결제 내역">'
        + '<div class="op-sec-label"><span>결제 내역</span><span class="cnt">' + list.length + '건</span></div>'
        + '<div class="op-list">' + list.map(orderRowHtml).join('') + '</div></section>';
    }

    /* ---- 정산 대장 · 포인트 원장 진입 ---- */
    html += '<section class="op-sec" aria-label="정산 대장">'
      + '<div class="op-menu-card">'
      + menuRow('ledger', 'bank', '정산 대장 · 포인트 원장', 'D+3 확정 · 15일·말일 지급 기준 · 포인트 내역', '', '')
      + '</div></section>';

    /* ---- 정산 기준(고정 정책) ---- */
    html += OPS.policyCardHtml();
    return html;
  };

  function segBtn(key, label, n, cur) {
    return '<button type="button" role="tab" data-seg-pay="' + key + '" aria-selected="' + (cur === key ? 'true' : 'false') + '">' + esc(label) + '<small>' + n + '</small></button>';
  }

  function menuRow(sub, ic, title, subTxt, val, valCls) {
    return '<button class="op-menu-row" type="button" data-sub="' + sub + '">'
      + '<span class="mic" aria-hidden="true">' + icon(ic, { size: 19 }) + '</span>'
      + '<span class="m-txt"><b>' + esc(title) + '</b><span>' + esc(subTxt || '') + '</span></span>'
      + (val ? '<span class="val' + (valCls ? ' ' + valCls : '') + '">' + esc(val) + '</span>' : '')
      + '<span class="chev" aria-hidden="true">' + icon('chev-right', { size: 18 }) + '</span></button>';
  }
  OPS.menuRow = menuRow;

  OPS.policyCardHtml = function () {
    return '<section class="op-sec" aria-label="정산 기준">'
      + '<div class="op-policy"><h3>정산 · 포인트 · 등급 기준</h3><dl>'
      + '<div class="prow"><dt>정산 확정</dt><dd>회차 완료 <b>D+3</b> 정산 확정<small>방문 완료 후 3일 뒤 확정돼요.</small></dd></div>'
      + '<div class="prow"><dt>지급일</dt><dd>월 2회 <b>15일 · 말일</b> 지급<small>확정된 회차가 다음 지급일에 지급돼요.</small></dd></div>'
      + '<div class="prow"><dt>회당 단가</dt><dd>90,000원 정찰제 = 선생님 수당 <b>70,000원</b> + 수수료 <b>20,000원</b>(운영·결제 5,000원 포함)<small>등급과 무관하게 회당 수당은 70,000원으로 같아요.</small></dd></div>'
      + '<div class="prow"><dt>포인트</dt><dd>4회권 3% · 8회권 5% · 10회권 5% · 12회권 8% 적립<small>방문 7일 뒤 적립 · 결제 시 30%까지 사용 · 12개월 만료</small></dd></div>'
      + '<div class="prow"><dt>등급</dt><dd>일반 · 인증 · 마스터 배지<small>배지는 상위 노출·신뢰 우대에 쓰고, 마스터 우수 인센티브는 월 50,000원 정액이에요.</small></dd></div>'
      + '</dl><p class="op-pnote" style="margin-top:10px">요금 파라미터·등급 기준 변경은 서버 설정 연동 준비 중이에요. 지금은 확정된 기준만 보여요.</p></div></section>';
  };

  /* ---------- 주문 상세 시트 ---------- */
  function orow(k, vHtml) { return '<div class="op-irow"><span class="k">' + esc(k) + '</span><span class="v">' + vHtml + '</span></div>'; }

  OPS.orderSheetModel = function (orderId) {
    var o = OPS.findOrder(orderId);
    if (!o) return { title: '주문 상세', html: '<div class="op-empty" style="margin:0"><b>주문을 찾지 못했어요</b><p>목록을 새로고침해 주세요.</p></div>', foot: '' };
    var sm = OPS.orderStatusMeta(o.status);
    var methodTxt = [o.method, o.easyPay].filter(Boolean).join(' · ') || '—';
    var rUrl = OPS.safeUrl(o.receiptUrl);
    var cancels = Array.isArray(o.cancels) ? o.cancels : [];
    var html = '<div class="op-detail">'
      + '<div class="d-chips"><span class="op-status ' + sm.cls + '">' + esc(sm.label) + '</span>'
      + (o.passName ? '<span class="op-chip is-gray">' + esc(o.passName) + '</span>' : '') + '</div>'
      + '<p class="d-sub">' + esc(OPS.fmtAtFull(o.createdAt || o.approvedAt)) + ' 주문 · ' + esc(o.orderId || '') + '</p>'
      + '<div class="op-osum"><div class="row big"><span>결제 금액</span><b>' + esc(OPS.won(o.amount)) + '</b></div>'
      + (o.balanceAmount != null && String(o.status) === 'done' ? '<div class="row"><span>취소 가능 잔액</span><b>' + esc(OPS.won(o.balanceAmount)) + '</b></div>' : '')
      + '</div>'
      + '<div class="op-info">'
      + orow('이용권', esc(o.passName || '—') + (o.passId ? '<span class="sub">' + esc(o.passId) + (o.kind ? ' · ' + esc(o.kind) : '') + '</span>' : ''))
      + orow('결제 수단', esc(methodTxt))
      + orow('승인 일시', esc(o.approvedAt ? OPS.fmtAtFull(o.approvedAt) : '미승인'))
      + orow('주문자', esc([o.customerName, o.phoneMasked].filter(Boolean).join(' ') || '—'))
      + (o.bookingId ? orow('예약 번호', esc(o.bookingId)) : '')
      + (o.localNo ? orow('앱 주문번호', esc(o.localNo)) : '')
      + orow('영수증', rUrl ? '<a href="' + esc(rUrl) + '" target="_blank" rel="noopener noreferrer">영수증 보기 (새 창)</a>' : '영수증 없음')
      + '</div>';
    if (cancels.length) {
      html += '<div class="op-hist"><h4>취소 내역</h4><ul>' + cancels.map(function (c) {
        return '<li><time>' + esc(OPS.fmtAtShort(c.canceledAt)) + '</time><span>-' + esc(OPS.won(c.cancelAmount)) + ' · ' + esc(c.cancelReason || '사유 없음') + '</span></li>';
      }).join('') + '</ul></div>';
    }
    if (o.lastError) html += '<p class="op-st-err" role="alert">최근 오류: ' + esc(o.lastError) + '</p>';
    html += '</div>';
    var foot = '';
    if (String(o.status) === 'done') {
      foot = '<p class="foot-hint">결제완료 주문만 전액 취소·환불할 수 있어요</p>'
        + '<button class="btn danger" type="button" data-open-cancel="' + esc(o.orderId) + '">' + icon('alert', { size: 18 }) + '전액 취소·환불</button>';
    }
    return { title: '주문 상세', html: html, foot: foot };
  };

  /* ---------- 취소 확인 시트 ---------- */
  OPS.cancelSheetModel = function (orderId) {
    var o = OPS.findOrder(orderId);
    if (!o) return { title: '전액 취소·환불', html: '<div class="op-empty" style="margin:0"><b>주문을 찾지 못했어요</b><p>목록을 새로고침해 주세요.</p></div>', foot: '' };
    var html = '<div class="op-detail">'
      + '<div class="op-warnbox"><b>' + icon('alert', { size: 18 }) + '실카드 환불 진행, 되돌릴 수 없음</b>'
      + '<p>확인을 누르면 토스페이먼츠로 전액 취소를 요청해요. 카드사 사정에 따라 환불 반영까지 3~5영업일 걸릴 수 있어요.</p></div>'
      + '<div class="op-osum">'
      + '<div class="row"><span>주문번호</span><b>' + esc(o.orderId) + '</b></div>'
      + '<div class="row"><span>이용권</span><b>' + esc(o.passName || '—') + '</b></div>'
      + '<div class="row"><span>결제일시</span><b>' + esc(o.approvedAt ? OPS.fmtAtFull(o.approvedAt) : '—') + '</b></div>'
      + '<div class="row big"><span>취소 금액</span><b>' + esc(OPS.won(o.amount)) + '</b></div>'
      + '</div>'
      + '<div class="op-field"><label for="opsCancelReason">취소 사유 (필수)</label>'
      + '<textarea id="opsCancelReason" maxlength="200" placeholder="예: 고객 환불 요청 · 일정 취소" aria-label="취소 사유"></textarea>'
      + '<div class="op-quick" role="group" aria-label="자주 쓰는 사유">'
      + '<button type="button" data-cancel-reason="고객 환불 요청">고객 환불 요청</button>'
      + '<button type="button" data-cancel-reason="일정 취소">일정 취소</button>'
      + '<button type="button" data-cancel-reason="중복 결제">중복 결제</button>'
      + '<button type="button" data-cancel-reason="결제 오류">결제 오류</button>'
      + '</div></div>'
      + '<p class="op-st-err" id="opsSheetErr" role="alert" hidden></p>'
      + '</div>';
    var foot = '<button class="btn danger" type="button" id="opsCancelConfirm" data-act="cancel-confirm" data-order="' + esc(o.orderId) + '" disabled>전액 취소·환불 진행</button>';
    return { title: '전액 취소·환불', html: html, foot: foot };
  };

  OPS.cancelBusy = false;
  OPS.syncCancelBtn = function () {
    var inp = document.getElementById('opsCancelReason');
    var btn = document.getElementById('opsCancelConfirm');
    if (!btn) return;
    var ok = !!(inp && String(inp.value || '').trim());
    btn.disabled = OPS.cancelBusy || !ok;
    btn.textContent = OPS.cancelBusy ? '처리 중…' : '전액 취소·환불 진행';
    btn.setAttribute('aria-busy', OPS.cancelBusy ? 'true' : 'false');
  };

  OPS.confirmCancel = function (orderId) {
    if (OPS.cancelBusy) return;
    var o = OPS.findOrder(orderId);
    if (!o) { OPS.setSheetError(OPS.errText('order_not_found')); return; }
    var inp = document.getElementById('opsCancelReason');
    var reason = String((inp && inp.value) || '').trim();
    if (!reason) { OPS.setSheetError(OPS.errText('cancel_reason_required')); try { if (inp) inp.focus(); } catch (e) {} return; }
    if (OPS.isDemo()) { OPS.toast('시연 모드예요. 실제 카드 취소·환불은 진행되지 않아요.'); return; }
    OPS.setSheetError('');
    OPS.cancelBusy = true;
    OPS.syncCancelBtn();
    OPS.apiPost('/api/pay/cancel', { orderId: orderId, cancelReason: reason }).then(function (x) {
      if (x.status === 200 && x.body && x.body.ok === true) {
        var res = x.body;
        var amt = Number(res.canceledAmount != null ? res.canceledAmount : o.amount) || 0;
        var cancels = Array.isArray(o.cancels) ? o.cancels.slice() : [];
        cancels.push({ cancelAmount: amt, cancelReason: reason, canceledAt: String(res.canceledAt || new Date().toISOString()), cancelStatus: 'DONE', by: 'admin' });
        o.cancels = cancels;
        o.status = String(res.status || '') === 'PARTIAL_CANCELED' ? 'partial_canceled' : 'canceled';
        o.tossStatus = String(res.status || o.tossStatus || '');
        o.balanceAmount = Number(res.balanceAmount != null ? res.balanceAmount : (Number(o.amount) || 0) - amt) || 0;
        OPS.cancelBusy = false;
        OPS.auditLog('전액 취소·환불', o.orderId + ' · ' + OPS.won(amt) + ' · ' + reason);
        OPS.closeSheet();
        OPS.toast('전액 취소·환불 완료 · ' + o.orderId + ' · ' + OPS.won(amt));
        OPS.render();
        OPS.loadOrders(true);
        return;
      }
      OPS.cancelBusy = false;
      OPS.syncCancelBtn();
      var code = (x.body && x.body.error) || ('http_' + x.status);
      if (code === 'admin_required') { OPS.state.sessionExpired = true; OPS.render(); }
      OPS.setSheetError(OPS.errText(code));
    }).catch(function (err) {
      OPS.cancelBusy = false;
      OPS.syncCancelBtn();
      OPS.setSheetError(OPS.errText((err && err.code) || 'network'));
    });
  };
})();
