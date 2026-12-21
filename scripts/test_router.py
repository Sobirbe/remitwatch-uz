"""Router / shared-shell tests (Phase 2). Run after build.py. CHROME env = browser path (default system Chrome)."""
import json, os, re, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent))
from serve import serve

ROUTES = json.loads(Path('routes.json').read_text())
R = {r['id']: r for r in ROUTES['routes']}
nav_ms = {}

# Drift guards: nginx.conf knows every shell route; every #app child is owned by some route.
nginx = Path('nginx.conf').read_text()
# The Open data section no longer exists: nginx must not serve or route /open-data/.
assert 'open-data' not in nginx
for r in ROUTES['routes']:
    slug = r['path'].strip('/')
    if slug and not r.get('standalone'):
        assert slug in nginx, ('nginx.conf missing route', slug)

srv = serve(0, 'site'); base = 'http://127.0.0.1:%d' % srv.server_address[1]
with sync_playwright() as p:
    exe = os.getenv('CHROME') or ('/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None)
    b = p.chromium.launch(executable_path=exe, args=['--no-sandbox'])
    pg = b.new_page(viewport={'width': 1280, 'height': 800})
    errors = []
    if os.getenv('SLOW_JS'):   # emulate slow module delivery (ms) to flush out timing races in the tests
        def _slow(route): time.sleep(int(os.environ['SLOW_JS']) / 1000); route.continue_()
        pg.route('**/js/*.js', _slow)
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
    pg.on('response', lambda r: errors.append('%d %s' % (r.status, r.url)) if r.status >= 400 else None)

    def visible_sections(): return pg.evaluate("[...document.querySelectorAll('#app>*')].filter(e=>!e.hidden).map(e=>e.id||e.className)")
    def nav_hrefs(): return pg.eval_on_selector_all('#tabs a', 'a=>a.map(x=>x.getAttribute("href"))')
    def path(): return pg.evaluate('location.pathname')

    # 1. Overview shell: header/nav/ticker/lang persistent, 6 nav links, only this route's sections rendered.
    pg.goto(base + '/?lang=EN'); pg.wait_for_selector('#tabs a')
    assert len(nav_hrefs()) == len([r for r in R.values() if not r.get('parent') and not r.get('footer')]) == 6, nav_hrefs()
    assert pg.is_visible('#macroBar') and pg.is_visible('#langPicker') and pg.is_visible('.brand')
    assert pg.locator('#trend,#countries,#history,#methodology,#opendata,#fxpage').count() == 0 and pg.locator('.hero').count() == 1

    def owned_ok(rid):
        """Every #app child on the route matches a declared selector; every non-optional selector is present."""
        sel = R[rid]['sections']
        orphans = pg.evaluate("sel=>[...document.querySelectorAll('#app>*')].filter(e=>!sel.some(s=>e.matches(s))).map(e=>e.outerHTML.slice(0,70))", sel)
        assert not orphans, (rid, orphans)
        missing = [s for s in sel if s not in ('#inflowAlerts', '#earlyWarning', '#macroContext') and pg.locator('#app > ' + s).count() == 0]
        assert not missing, (rid, missing)

    owned_ok('overview')
    assert pg.locator('#earlyWarning,#macroContext').count()==0
    assert pg.locator('.hero .stats article').count()==3
    assert pg.locator('.rwOrigins span').count() == 3

    # 2. Client-side navigation: no document reload, persistent header node, pushState URL, only the target route is rendered.
    pg.evaluate("window.__marker=1;document.querySelector('header').__m=1")
    for rid in ('remittances', 'corridors', 'regions', 'exchange-rates', 'forecasts', 'reports', 'methodology'):
        t0 = time.time()
        if rid == 'forecasts':
            pg.click('#tabs a[href^="/remittances/"]')
        parent = {'forecasts': '.periodBar', 'methodology': '#siteFoot'}.get(rid, '#tabs')
        pg.click(parent+' a[href^="%s"]' % R[rid]['path'])
        pg.wait_for_function("!document.querySelector('#app[aria-busy]')")   # first visit may wait for the route's module
        pg.wait_for_selector('#app > ' + R[rid]['sections'][0])
        nav_ms[rid] = round((time.time() - t0) * 1000)
        assert path() == R[rid]['path'], (rid, path())
        assert pg.evaluate("window.__marker===1&&document.querySelector('header').__m===1"), rid + ': full reload happened'
        if rid != 'methodology':
            assert pg.get_attribute('#tabs a[aria-current="page"]', 'href').startswith(R[R[rid].get('parent',rid)]['path'])
        assert 'lang=EN' in pg.evaluate('location.search')
        assert pg.evaluate("document.querySelector('link[rel=canonical]').href").endswith(R[rid]['path'])
        assert pg.locator('.hero').count() == 0, rid
        owned_ok(rid)
        if rid == 'remittances':
            assert pg.locator('.analysisBlock:visible').count() == 1
            assert pg.locator('#rwSeason article').count() == 1
            assert pg.evaluate("document.querySelector('#trend').offsetTop < document.querySelector('#analysis').offsetTop")
        if rid == 'regions':
            assert not pg.is_visible('#receiptResult')
            assert pg.locator('#shareMap path').count() == 14
            pg.click('#receiptArchive summary')
            assert '745.6 million USD' in pg.inner_text('#receiptResult')
            pg.select_option('#receiptRegion', 'FA')
            result = pg.inner_text('#receiptResult')
            assert '745.6' not in result and 'No verified amount' in result
            pg.select_option('#regionalIncome select',index=1)
            assert '32.5%' in pg.inner_text('#shareMap figcaption')
            assert pg.locator('#regionalIncome').count() == 1
            pg.locator('#shareMap [data-code="NG"]').press('Enter')
            assert pg.input_value('#receiptRegion')=='NG' and '755.6' in pg.inner_text('#receiptResult')
        # shared period bar only where the reporting month matters
        assert (pg.locator('.periodBar #period').count() == 1) == ('.periodBar' in R[rid]['sections']), rid
    assert pg.evaluate("document.getElementById('dataGuide').open"), 'methodology guide closed'

    # 3. Back / forward.
    pg.go_back(); assert path() == '/reports/' and pg.locator('#warnings').count() == 1
    pg.go_forward(); assert path() == '/methodology/'
    assert pg.evaluate('window.__marker===1'), 'history navigation reloaded the document'

    # 4. Direct deep links to routes (nginx-style fallback); old standalone FX URL redirects.
    pg.goto(base + '/corridors/?lang=RU'); pg.wait_for_selector('#countries')
    assert pg.evaluate("[...document.querySelectorAll('#app>*')].map(e=>e.id||e.className).join()") == 'countries' and pg.evaluate('document.documentElement.lang') == 'ru'
    assert pg.evaluate("document.title").startswith('Страны')
    pg.goto(base + '/exchange-rates/index.html?lang=EN&cur=EUR'); pg.wait_for_selector('#fx-plot path')
    assert path() == '/exchange-rates/' and pg.get_attribute('#tabEUR', 'aria-selected') == 'true'
    assert 'EUR/UZS' in pg.inner_text('#fx-subtitle')

    # 5. Legacy hash URLs land on the owning route.
    for h, rid in (('trend', 'remittances'), ('countries', 'corridors'), ('archive', 'reports'), ('history', 'forecasts'), ('sources', 'methodology'), ('dataGuide', 'methodology'), ('inflowAlerts', 'methodology')):
        pg.goto(base + '/?lang=EN#' + h); pg.wait_for_selector('#tabs a')
        assert path() == R[rid]['path'] and pg.evaluate('location.hash') == '#' + h, (h, path())
        assert pg.evaluate("h=>{const e=document.getElementById(h);return !!e&&e.offsetParent!==null}", h) or h == 'inflowAlerts', h

    # 6. Language persists across routes, links carry it.
    pg.goto(base + '/?lang=EN'); pg.wait_for_selector('#tabs a')
    pg.click('#langPicker button'); pg.click('#langPicker li[data-lang="RU"]')
    pg.wait_for_function("document.documentElement.lang==='ru'")
    assert all('lang=RU' in h for h in nav_hrefs()) and 'lang=RU' in pg.evaluate('location.search')
    pg.click('#tabs a[href^="/remittances/"]'); pg.wait_for_selector('#trend')
    assert 'lang=RU' in pg.evaluate('location.search') and pg.evaluate('document.documentElement.lang') == 'ru'

    # 7. Selected period persists across routes and reload.
    pg.goto(base + '/?lang=EN'); pg.wait_for_selector('#period')
    first = pg.evaluate("document.querySelectorAll('#period option')[3].value")
    pg.select_option('#period', first); pg.wait_for_function("location.search.includes('period=')")
    want = pg.evaluate("new URLSearchParams(location.search).get('period')")
    pg.click('#tabs a[href^="/corridors/"]'); pg.wait_for_selector('#countries')
    assert pg.evaluate("new URLSearchParams(location.search).get('period')") == want
    pg.reload(); pg.click('#tabs a[href^="/"]:first-child'); pg.wait_for_selector('#period')
    assert pg.evaluate("document.querySelector('#period').value") == first

    # 8. Per-route filters persist: explorer query survives leaving and returning via the nav.
    pg.goto(base + '/forecasts/?lang=EN&series=monthly&from=2020-01&to=2023-12'); pg.wait_for_selector('#explorer')
    q = pg.evaluate('location.search'); assert 'from=2020-01' in q
    pg.click('#tabs a[href^="/corridors/"]'); pg.wait_for_selector('#countries')
    assert 'from=2020-01' not in pg.evaluate('location.search')
    pg.click('#tabs a[href^="/remittances/"]'); pg.click('.periodBar a[href^="/forecasts/"]'); pg.wait_for_selector('#explorer')
    assert 'from=2020-01' in pg.evaluate('location.search') and 'to=2023-12' in pg.evaluate('location.search')

    # 9. Exchange rates: archive loads lazily (not in the shell HTML), currency/frequency/range persist in the URL.
    pg.goto(base + '/exchange-rates/?lang=EN'); pg.wait_for_selector('#fx-plot path')
    assert pg.evaluate("performance.getEntriesByType('resource').some(r=>r.name.endsWith('exchange-rates/archive.json'))")
    pg.wait_for_selector("#pwAmt")
    pg.fill("#pwAmt","0")
    assert "Check amount" in pg.inner_text("#pwOut")
    pg.fill("#pwAmt","1000")
    assert "UZS" in pg.inner_text("#pwOut")
    pg.select_option("#pwA","2023-01")
    pg.select_option("#pwB","2024-01")
    assert "starting-month" not in pg.inner_text("#pwOut")
    pg.fill("#pwCpi","8")
    assert "starting-month" in pg.inner_text("#pwOut")
    pg.click('#tabEUR'); pg.select_option('#fx-interval', 'daily'); pg.wait_for_function("location.search.includes('fxint=daily')")
    pg.fill('#fx-fromDate', '2024-01-01'); pg.dispatch_event('#fx-fromDate', 'change')
    q = pg.evaluate('location.search'); assert 'cur=EUR' in q and 'fxfrom=2024-01-01' in q, q
    pg.click('#tabs a[href^="/corridors/"]'); pg.wait_for_selector('#countries')
    pg.click('#tabs a[href^="/exchange-rates/"]'); pg.wait_for_selector('#fx-plot path')
    assert 'cur=EUR' in pg.evaluate('location.search') and pg.input_value('#fx-interval') == 'daily' and pg.input_value('#fx-fromDate') == '2024-01-01'

    # 11. Reports follow the selected period: the current-period brief and the archive both open that month.
    pg.goto(base + '/?lang=EN'); pg.wait_for_selector('#period')
    opt = pg.evaluate("(()=>{const o=document.querySelectorAll('#period option')[5];return [o.value,o.textContent]})()")
    pg.select_option('#period', opt[0]); pg.wait_for_function("location.search.includes('period=')")
    pg.click('#tabs a[href^="/remittances/"]'); pg.wait_for_selector('#analysisReport')
    pg.click('#analysisReport'); pg.wait_for_function("document.getElementById('reportbox').open")
    assert opt[1] in pg.inner_text('#reportbox'), ('brief does not name', opt[1])
    pg.keyboard.press('Escape'); pg.wait_for_function("!document.getElementById('reportbox').open")
    pg.click('#tabs a[href^="/reports/"]'); pg.wait_for_selector('#archive', state='attached')
    pg.evaluate("document.getElementById('archive').open=true"); pg.wait_for_selector('#archiveMonths button')
    assert pg.input_value('#yearPick') == opt[1].split()[-1]
    pg.click('#archiveMonths button[data-report="%s"]' % opt[0]); pg.wait_for_function("document.getElementById('reportbox').open")
    assert opt[1] in pg.inner_text('#reportbox'), ('archive brief does not name', opt[1])
    pg.keyboard.press('Escape')

    # 11. Legacy file: mode shows every section (used by test.py).
    pg2 = b.new_page(); pg2.goto((Path('site/index.html').resolve()).as_uri()); pg2.wait_for_selector('#trend')
    for sel in ('#trend', '#countries', '#channels', '#warnings', '#history', '#sources', '#dataGuide', '#analysis'):
        assert pg2.locator(sel).count() == 1, sel
    assert pg2.evaluate("[...document.querySelectorAll('#tabs a')].map(a=>a.getAttribute('href')).join()").startswith('#overview')

    assert not errors, errors[:5]
    b.close()
srv.shutdown()
print('Router tests passed; click->section-visible ms (dev server, unthrottled):', nav_ms)
