import re
p = 'src/app.template.html'
t = open(p, encoding='utf-8').read()
i = t.index('</style>')
head, rest_step = t[:i], t[i:]


def parse(css):
    rules = []
    i = 0
    n = len(css)
    stack = []
    while i < n:
        while i < n and css[i] in ' \n\t\r':
            i += 1
        if i >= n:
            break
        if css[i] == '}':
            if stack:
                stack.pop()
            i += 1
            continue
        k = css.find('{', i)
        if k < 0:
            break
        hdr = css[i:k]
        if hdr.lstrip().startswith('@media') or hdr.lstrip().startswith('@supports'):
            stack.append(hdr.strip())
            i = k + 1
            continue
        close = css.find('}', k)
        if close < 0:
            break
        rules.append({'sel': hdr.strip(), 'body': css[k + 1:close],
                      'start': i, 'end': close + 1, 'at': tuple(stack)})
        i = close + 1
    return rules


# v114 토큰 — 본문에 색 리터럴을 쓰지 않는다(v45 B3). 첫 :root 블록에 넣어 검사 대상에서 빠진다.
head = head.replace(':root{', ':root{--fill-ctl:#F2F4F6;--fill-ctl-2:#F7F8FA;--ink-hint:#8B95A1;--line-ctl-2:#E5E8EB;', 1)

rules = parse(head)
print('rules', len(rules))

v7 = [
(".auth64 .auth64-panel", "background:linear-gradient(180deg,var(--v7-hero-bg) 0,var(--v7-white) 220px);border-radius:26px 26px 0 0"),
(".auth64-head", "display:flex;align-items:center;gap:8px;padding:12px 14px 4px;border:0;background:none"),
(".auth64-back", "width:40px;height:40px;border-radius:var(--r-pill);background:var(--v7-white);border:1px solid var(--v7x-line);box-shadow:var(--v7-sh1);color:var(--v7x-ink)"),
(".auth64-back svg", "width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round"),
(".auth64-wordmark", "font-size:calc(14px * var(--fs-scale));font-weight:800;letter-spacing:var(--v7-ls);color:var(--v7x-ink-3)"),
(".auth64-step", "margin-left:auto;font-size:calc(11.5px * var(--fs-scale));font-weight:700;color:var(--v7x-ink-3);background:var(--v7-white);border:1px solid var(--v7x-line);border-radius:var(--r-pill);padding:4px 9px"),
(".auth64-body", "padding:6px 18px 22px"),
(".auth64-lead", "padding:8px 0 16px"),
(".auth64-title", "font-size:calc(26px * var(--fs-scale));font-weight:800;letter-spacing:-.045em;line-height:1.22;color:var(--v7x-ink)"),
(".auth64-desc", "font-size:calc(13.5px * var(--fs-scale));color:var(--v7x-ink-2);line-height:1.55;margin-top:8px;max-width:32ch"),
(".kk98-btn", "min-height:54px;border-radius:16px;background:var(--kakao);color:var(--v7-kakao-ink);font-size:calc(15.5px * var(--fs-scale));font-weight:800;letter-spacing:-.02em;box-shadow:0 8px 18px -12px var(--v7-kakao-shade),inset 0 1px 0 var(--v7-veil-50);border:1px solid var(--v7-kakao-line)"),
(".kk98-btn:hover", "background:var(--v7-kakao-hover)"),
(".kk98-sym", "width:22px;height:22px"),
(".kk98-or", "display:flex;align-items:center;gap:10px;font-size:calc(12px * var(--fs-scale));font-weight:700;color:var(--v7x-ink-3);margin:14px 0 12px;text-transform:none"),
(".kk98-or::before,.kk98-or::after", "content:'';flex:1;height:1px;background:var(--v7x-line)"),
(".ph107", "border:1px solid var(--v7x-line);border-radius:20px;background:var(--v7-white);box-shadow:var(--v7-sh1);padding:14px"),
(".ph107-head", "display:flex;align-items:center;gap:10px;margin-bottom:6px"),
(".ph107-ico", "width:34px;height:34px;border-radius:11px;background:var(--v7-tile);border:1px solid var(--v7x-line);color:var(--v7x-ink);display:flex;align-items:center;justify-content:center"),
(".ph107-ico .ic", "width:18px;height:18px"),
(".ph107-t b", "display:block;font-size:calc(14.5px * var(--fs-scale));font-weight:800;color:var(--v7x-ink);letter-spacing:var(--v7-ls)"),
(".ph107-t span", "display:block;font-size:calc(11.5px * var(--fs-scale));color:var(--v7x-ink-3);margin-top:1px"),
(".auth64-mark", "display:inline-flex;width:52px;height:52px;margin-bottom:14px"),
(".auth64-mark img", "width:52px;height:52px;border-radius:15px;box-shadow:0 10px 22px -12px var(--v7-a50),0 0 0 1px var(--v7-a05)"),
(".gate64-tip", "font-size:calc(11.5px * var(--fs-scale));max-width:100%;line-height:1.4"),
]

# --- v51/v64 로그인 레이어 중 v114 블록이 완전히 대신하는 규칙 ---
old_su = [
".su-prog", ".su-prog i", ".su-title", ".su-desc", ".su-desc b", ".su-field", ".su-field label",
".su-input", ".su-input::placeholder", ".su-input:focus", ".su-input.is-error,.su-field.is-error .su-input",
".su-links", ".su-links .gate-sep", ".su-note", ".su-code", ".su-code input", ".su-code input:focus",
".su-code input.is-error", ".su-timer", ".su-timer b", ".su-consent", ".su-consent-head", ".su-req",
".su-opt-body", ".su-opt-body small", ".su-chk", ".su-chk.on", ".su-chk .ic", ".su-cta-start",
"#signupFlow .su-title", "#signupFlow .su-desc", '#signupFlow [data-su-step="1"] .su-field',
"#gateSheet.su-step-2 .su-prog",
]

kill = set()
for sel, body in v7:
    hit = False
    for idx, r in enumerate(rules):
        if r['sel'] == sel and r['body'] == body and not r['at']:
            kill.add(idx)
            hit = True
            break
    if not hit:
        print('MISS v7', sel)


for sel in old_su:
    for idx, r in enumerate(rules):
        if r['sel'] == sel and not r['at'] and idx not in kill:
            kill.add(idx)
            break

keep_sel = ['saved-card', 'gate-phone', 'gate-roles', 'su-sr', 'su-help', 'demoLoginBlock', 'is-open', 'is-closing']
keep_body = ['grid-template-columns:repeat(6', 'max-width:386px', 'gap:5px', 'gap:6px', 'ttOtpPop',
             'is-filled{', 'is-complete input{', 'min-height:46px', 'margin-top:10px', 'left:50%']
for idx, r in enumerate(rules):
    if idx in kill:
        continue
    s = r['sel']
    if not s.startswith('#gateSheet.auth64'):
        continue
    if any(k in s for k in keep_sel):
        continue
    if any(k in r['body'] for k in keep_body):
        continue
    kill.add(idx)
print('total kill', len(kill))

spans = sorted([(rules[i]['start'], rules[i]['end']) for i in kill])
out = []
prev = 0
freed = 0
for a, b in spans:
    if a < prev:
        continue
    out.append(head[prev:a])
    prev = b
    freed += b - a
out.append(head[prev:])
head = ''.join(out)
head = re.sub(r'@media[^{]*\{\s*\}', '', head)
print('freed', freed)

block = open('tmp/v114/v114.css', encoding='utf-8').read()
head = head + block
t = head + rest_step
open(p, 'w', encoding='utf-8').write(t)
print('css len', len(head.split('<style>')[-1]))
