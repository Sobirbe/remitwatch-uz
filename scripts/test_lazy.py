"""Phase 4 tests: route modules load lazily, once, on intent; failures and stale navigations are handled. Run after build.py."""
import os, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent))
from serve import serve

srv = serve(0, 'site'); base = 'http://127.0.0.1:%d' % srv.server_address[1]
mods = {p.name.split('.')[0]: p.name for p in Path('site/js').glob('*.js')}
assert set(mods) == {'explorer', 'fx', 'opendata', 'world'}, mods
timing = {}

with sync_playwright() as p:
    exe = os.getenv('CHROME') or ('/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None)
    b = p.chromium.launch(executable_path=exe, args=['--no-sandbox'])

    def page():
        ctx = b.new_context(viewport={'width': 1280, 'height': 800}); pg = ctx.new_page()
        pg.errors, pg.reqs = [], []
        pg.on('pageerror', lambda e: pg.errors.append(str(e)))
        pg.on('request', lambda r: pg.reqs.append(r.url))
        return pg
    def count(pg, frag): return sum(frag in u for u in pg.reqs)
    def scripts(pg): return pg.evaluate("[...document.scripts].map(s=>s.src).filter(s=>s.includes('/js/')).length")

    # 1. Overview loads none of the route modules; idle prefetch only hints them (no script elements).
    pg = page(); pg.goto(base + '/'); pg.wait_for_selector('#tabs a')
    assert scripts(pg) == 0 and pg.evaluate('typeof explorer')=='undefined' and pg.evaluate('typeof fxModule')=='undefined'
    pg.wait_for_function("document.querySelectorAll('link[rel=prefetch]').length===4", timeout=8000)
    assert scripts(pg) == 0, 'prefetch must not execute modules'
    assert count(pg, '/archive.json') == 0 and count(pg, '/open-data.json') == 0, 'data is fetched on intent only'

    # 2. First visit loads the module (one script), renders it; revisits add no requests.
    pg.click('#tabs a[href*="forecasts"]'); pg.wait_for_selector('#explorer table', state='attached', timeout=8000)
    assert scripts(pg) == 1 and pg.evaluate('typeof explorer')=='function'
    n = len(pg.reqs)
    pg.click('#tabs a[href*="methodology"]'); pg.wait_for_selector('#methodology')
    t0 = time.time(); pg.click('#tabs a[href*="forecasts"]'); pg.wait_for_selector('#explorer table', state='attached'); timing['revisit'] = round((time.time() - t0) * 1000)
    assert not [u for u in pg.reqs[n:] if '/js/' in u], pg.reqs[n:]
    assert timing['revisit'] <= 300, timing
    # corridors needs the map module; it must draw the map paths
    pg.click('#tabs a[href*="corridors"]'); pg.wait_for_selector('#world path[data-iso]', timeout=8000)
    assert pg.locator('#world path[data-iso]').count() > 100 and pg.locator('#world .mapped').count() > 0
    assert not pg.errors, pg.errors

    # 3. Hover intent warms data and dedupes: FX archive requested once, before the click and not again.
    pg = page(); pg.goto(base + '/'); pg.wait_for_selector('#tabs a')
    pg.hover('#tabs a[href*="exchange-rates"]'); pg.wait_for_function("performance.getEntriesByType('resource').some(e=>e.name.includes('archive.json'))", timeout=8000)
    pg.click('#tabs a[href*="exchange-rates"]'); pg.wait_for_selector('#fxpage canvas, #fxpage svg, #fxpage table', timeout=8000)
    assert count(pg, 'archive.json') == 1, count(pg, 'archive.json')
    assert not pg.errors, pg.errors

    # 4. Deep links render their module directly and keep their query.
    pg = page(); pg.goto(base + '/forecasts/?series=received&lang=EN'); pg.wait_for_selector('#explorer table', state='attached', timeout=8000)
    assert 'series=received' in pg.url and not pg.errors, (pg.url, pg.errors)
    pg = page(); pg.goto(base + '/open-data/#auditLink'); pg.wait_for_selector('#opendata .dataset, #opendata table', timeout=8000)
    assert pg.evaluate("document.getElementById('auditLink')!==null") and not pg.errors, pg.errors

    # 5. A failing module shows a retry message, keeps URL and navigation state; reload recovers.
    pg = page(); pg.route('**/js/explorer.*.js', lambda r: r.abort())
    pg.goto(base + '/'); pg.wait_for_selector('#tabs a'); pg.click('#tabs a[href*="forecasts"]')
    pg.wait_for_selector('#app [role=alert]', timeout=8000)
    assert pg.evaluate('location.pathname').endswith('/forecasts/') and pg.get_attribute('#tabs a[aria-current=page]', 'href').find('forecasts') >= 0
    pg.unroute('**/js/explorer.*.js'); pg.click('#app [role=alert] a'); pg.wait_for_selector('#explorer table', state='attached', timeout=8000)

    # 6. Stale navigation: leaving a route before its module arrives never renders the old route.
    pg = page()
    def slow(r): time.sleep(1.2); r.continue_()
    pg.route('**/js/explorer.*.js', slow)
    pg.goto(base + '/'); pg.wait_for_selector('#tabs a')
    pg.click('#tabs a[href*="forecasts"]'); pg.click('#tabs a[href*="methodology"]')
    pg.wait_for_selector('#methodology'); pg.wait_for_timeout(2500)
    assert pg.locator('#explorer').count() == 0 and pg.evaluate('location.pathname').endswith('/methodology/') and not pg.errors, pg.errors
    assert pg.get_attribute('#app', 'aria-busy') is None
    # 7. Continuous animations pause while the tab is hidden and resume; resizing on any route is error-free.
    pg = page(); pg.goto(base + '/'); pg.wait_for_selector('#macroTape')
    state = lambda: pg.evaluate("getComputedStyle(document.getElementById('macroTape')).animationPlayState")
    assert state() == 'running'
    pg.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>true});document.dispatchEvent(new Event('visibilitychange'))")
    assert state() == 'paused' and pg.evaluate("getComputedStyle(document.querySelector('.region-dot')).animationPlayState") == 'paused'
    pg.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>false});document.dispatchEvent(new Event('visibilitychange'))")
    assert state() == 'running'
    for path in ['/', '/corridors/', '/exchange-rates/', '/forecasts/']:
        pg.goto(base + path); pg.wait_for_selector('#tabs a'); pg.set_viewport_size({'width': 700, 'height': 800}); pg.wait_for_timeout(300); pg.set_viewport_size({'width': 1280, 'height': 800}); pg.wait_for_timeout(200)
    assert not pg.errors, pg.errors
    b.close()
print('Lazy-module tests passed; ms:', timing)
