#!/usr/bin/env python3
"""국내 서버 v159 미리보기 확인 — https://49-247-132-133.sslip.io/ttokttok-next-v2/ (390×844 @2x)."""
import asyncio, json, os, sys

syslibs = '/workspace/work/ttokttok-next/qa/syslibs/usr/lib/x86_64-linux-gnu'
if os.path.isdir(syslibs):
    os.environ['LD_LIBRARY_PATH'] = syslibs + ':' + os.environ.get('LD_LIBRARY_PATH', '')

from playwright.async_api import async_playwright  # noqa: E402

BASE = os.environ.get('PREVIEW_BASE', 'https://49-247-132-133.sslip.io/ttoktok-next-v2/'.replace('ttoktok-next', 'ttokttok-next'))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_v3_preview_report.json')


async def main():
    rep = {'url': BASE, 'console_errors': [], 'page_errors': [], 'failed_requests': [], 'http_errors': [], 'routes': {}}
    async with async_playwright() as pw:
        b = await pw.chromium.launch(args=['--no-sandbox'])
        ctx = await b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, locale='ko-KR')
        page = await ctx.new_page()
        page.on('console', lambda m: rep['console_errors'].append(m.text) if m.type == 'error' else None)
        page.on('pageerror', lambda e: rep['page_errors'].append(str(e)))
        page.on('requestfailed', lambda r: rep['failed_requests'].append({'url': r.url, 'err': r.failure}))
        page.on('response', lambda r: rep['http_errors'].append({'url': r.url, 'status': r.status}) if r.status >= 400 else None)
        resp = await page.goto(BASE, wait_until='networkidle', timeout=60000)
        rep['status'] = resp.status if resp else None
        rep['content_type'] = resp.headers.get('content-type') if resp else None
        await page.wait_for_timeout(700)
        rep['title'] = await page.title()
        rep['version'] = await page.evaluate("document.querySelector('meta[name=app-version]') ? document.querySelector('meta[name=app-version]').content : ''")
        rep['tabbar'] = await page.evaluate("() => [...document.querySelectorAll('#tabbar .tab span')].map(e => e.textContent)")
        await page.screenshot(path=os.path.join(os.path.dirname(OUT), '_hosted_v159_home.png'))
        for r in ['find', 'detail/A', 'booking', 'consult', 'records', 'my']:
            await page.evaluate("r => { location.hash = '#/' + r; }", r)
            await page.wait_for_timeout(420)
            rep['routes'][r] = await page.evaluate("() => ({doc: document.documentElement.scrollWidth, iw: innerWidth})")
        r2 = await ctx.request.get(BASE + 'ops.html')
        rep['ops_status'] = r2.status
        rep['ops_has_partner'] = 'partnerInsure158' in (await r2.text())
        await b.close()
    ok = (rep.get('status') == 200 and rep.get('version') == 'v159' and rep['tabbar'] == ['홈', '찾기', '기록', '상담', '마이']
          and not rep['console_errors'] and not rep['page_errors'] and not rep['failed_requests'] and not rep['http_errors']
          and rep.get('ops_status') == 200 and rep.get('ops_has_partner') and all(v['doc'] <= v['iw'] for v in rep['routes'].values()))
    rep['ok'] = bool(ok)
    json.dump(rep, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False)[:1500])
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
