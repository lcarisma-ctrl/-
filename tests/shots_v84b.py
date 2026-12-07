import os, pathlib, mimetypes, json
_LDLP = "/workspace/.aptwork/rootfs"
if os.path.isdir(_LDLP + "/usr/lib/x86_64-linux-gnu"):
    os.environ["LD_LIBRARY_PATH"] = _LDLP + "/usr/lib/x86_64-linux-gnu:" + _LDLP + "/lib/x86_64-linux-gnu"
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path('/workspace/work/ttokttok-v80')
OUT = pathlib.Path('/workspace/downloads/ttokttok-v84')
OUT.mkdir(parents=True, exist_ok=True)
ORIGIN = 'https://ttokttok.test'
HTML = (ROOT / 'index.html').read_text(encoding='utf-8')

SCHED = {"park": {"schema": "ttoktok.schedule.v84", "teacherId": "park",
                  "rules": [{"id": "r1", "weekdays": ["월", "수", "금"],
                             "blocks": [{"start": "09:00", "end": "12:00"}, {"start": "13:00", "end": "15:00"}],
                             "slotMin": 60, "maxPerDay": 4, "from": "", "to": "", "exceptions": [], "enabled": True}],
                  "updatedAt": "2026-12-08T00:00:00.000Z", "history": []}}


def serve(route):
    url = route.request.url
    rel = url.split('ttokttok.test/', 1)[1].split('?')[0].split('#')[0]
    if rel in ('', 'index.html'):
        return route.fulfill(status=200, content_type='text/html; charset=utf-8', body=HTML)
    f = ROOT / rel
    if f.is_file():
        return route.fulfill(status=200, content_type=mimetypes.guess_type(str(f))[0] or 'application/octet-stream', body=f.read_bytes())
    return route.fulfill(status=404, body='nf')


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, locale='ko-KR', timezone_id='Asia/Seoul')
    page = ctx.new_page()
    page.route(ORIGIN + '/**', serve)
    page.add_init_script("try{localStorage.setItem('ttokttok_teacher_schedules_v1', %s)}catch(e){}" % json.dumps(json.dumps(SCHED, ensure_ascii=False)))
    page.goto(ORIGIN + '/?auth=demo&intro=0&skipTutorial=1', wait_until='load')
    page.wait_for_timeout(1400)
    page.evaluate("document.querySelector('[data-login=\\\"customer\\\"]').click()")
    page.wait_for_timeout(1500)
    page.evaluate("document.querySelector('.tabbtn[data-tab=\\\"booking\\\"]').click()")
    page.wait_for_timeout(900)
    page.select_option('#bookProvince', '경기')
    page.wait_for_timeout(200)
    page.select_option('#bookDistrict', '고양시 일산동구')
    page.fill('#bookAddress', '일산동구 백석동 1234')
    page.click('#bookSyms [data-val="허리·디스크"]')
    try:
        page.select_option('#bookTeacher', 'park')
    except Exception as e:
        print('teacher select err', e)
    page.wait_for_timeout(300)
    page.click('[data-next="1"]')
    page.wait_for_timeout(600)
    # 수요일(규칙 있는 날) 고르기
    iso = page.evaluate("""() => {
      const chips = Array.from(document.querySelectorAll('#bookDates [data-date]'));
      const wd = (s) => { const p = s.split('-'); return new Date(+p[0], +p[1]-1, +p[2]).getDay(); };
      const hit = chips.find(c => wd(c.getAttribute('data-date')) === 3);
      return hit ? hit.getAttribute('data-date') : null;
    }""")
    print('wed iso', iso)
    if iso:
        page.click('#bookDates [data-date="%s"]' % iso)
        page.wait_for_timeout(500)
        page.screenshot(path=str(OUT / 'v84-390-booking-schedule.png'))
        print('slots', page.evaluate("Array.from(document.querySelectorAll('#bookSlots .slot')).map(b=>b.textContent.trim()+(b.disabled?'*':''))"))
    # 규칙 없는 날(목)
    iso2 = page.evaluate("""() => {
      const chips = Array.from(document.querySelectorAll('#bookDates [data-date]'));
      const wd = (s) => { const p = s.split('-'); return new Date(+p[0], +p[1]-1, +p[2]).getDay(); };
      const hit = chips.find(c => wd(c.getAttribute('data-date')) === 4);
      return hit ? hit.getAttribute('data-date') : null;
    }""")
    if iso2:
        page.click('#bookDates [data-date="%s"]' % iso2)
        page.wait_for_timeout(400)
        page.screenshot(path=str(OUT / 'v84-390-booking-closed.png'))
        print('closed text', page.eval_on_selector('#bookSlots', 'e=>e.textContent.trim()'))
    b.close()
print('done')
