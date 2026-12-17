"""Phase 5: routed-mode regression. Re-runs the report, custom-report, share-link and projection flows of test.py (which only
covers the legacy single-page file mode) against the portal routes, plus data-integrity and per-month report-accuracy checks.
Run after build.py (and after test.py, which regenerates site/reports/*.pdf). CHROME env = browser path."""
import ast, hashlib, json, os, re, sys, urllib.request
from pathlib import Path
from urllib.parse import unquote
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent))
from serve import serve

_D = json.loads(Path('site/data.json').read_text())
M = _D['months']
mid = lambda k: '%d-%02d' % (2019 + k // 12, k % 12 + 1)
# Reuse the exact helper functions of test.py (waterfall reconciliation against data.json, series chooser).
src = Path('test.py').read_text(); tree = ast.parse(src); ns = {'_D': _D, 'json': json}
for node in tree.body:
    if isinstance(node, ast.FunctionDef) and node.name in ('choose_series', 'verify_waterfall'):
        exec(compile(ast.Module([node], []), 'test.py', 'exec'), ns)
        pass
exec('from decimal import Decimal', ns)
choose_series, verify_waterfall = ns['choose_series'], ns['verify_waterfall']

opt_disabled = lambda pg, v: pg.evaluate('v=>document.querySelector(`#reportFormat option[value=${v}]`).disabled', v)
srv = serve(0, 'site'); base = 'http://127.0.0.1:%d' % srv.server_address[1]
stats = {}

with sync_playwright() as p:
    exe = os.getenv('CHROME') or ('/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None)
    b = p.chromium.launch(executable_path=exe, args=['--no-sandbox'])
    def new(width=1280, **kw):
        pg = b.new_page(viewport={'width': width, 'height': 850}, **kw); pg.errors = []
        pg.on('pageerror', lambda e: pg.errors.append(str(e)))
        pg.on('response', lambda r: pg.errors.append('%d %s' % (r.status, r.url)) if r.status >= 400 else None)
        return pg

    # ---- 1. Data integrity ------------------------------------------------------------------------------------------
    pg = new(); pg.goto(base + '/?lang=EN'); pg.wait_for_selector('#tabs a')
    assert json.loads(pg.evaluate('JSON.stringify(d)')) == _D, 'inline data differs from site/data.json'
    man = json.loads(Path('site/open-data.json').read_text()); files = [f for g in man['groups'] for f in g['files']]
    assert len(files) >= 150 and man['version'] == _D['audit']['version']
    for f in files:   # bytes served over HTTP == manifest (size + SHA-256)
        body = urllib.request.urlopen(base + '/' + f['path']).read()
        assert len(body) == f['bytes'] and hashlib.sha256(body).hexdigest() == f['sha256'], f['path']
    stats['served_files_verified'] = len(files)
    pg.goto(base + '/open-data/?lang=EN'); pg.wait_for_selector('#release', timeout=8000)   # licence/citation/DOI status come from open-data/catalog.json
    cat = json.loads(Path('site/open-data/catalog.json').read_text())
    assert cat['licence']['id'] in pg.inner_text('#release') and cat['doi_status'] in pg.inner_text('#release') and pg.locator('#release a[href="open-data/catalog.json"]').count() == 1
    assert not pg.errors, pg.errors

    # ---- 2. Report accuracy for every published month (EN): value, YoY, period label, download file -----------------
    rep = new(); first = 12; checked = 0
    for k in range(len(M)):
        period = mid(k)
        rep.goto(base + f'/reports/?lang=EN&report={period}#archive'); rep.wait_for_selector('#reportbox .brief-sheet')
        assert rep.input_value('#reportFormat') == 'executive'
        kpi = rep.locator('#reportbox .report-kpi').first.inner_text()
        digits = ''.join(c for c in kpi.split('\n')[1] if c.isdigit()) if '\n' in kpi else ''
        assert ''.join(c for c in kpi if c.isdigit()).startswith(str(round(M[k]))), (period, kpi, M[k])
        head = rep.inner_text('#reportbox .report-headline')
        if k >= first:
            yoy = (M[k] / M[k - 12] - 1) * 100
            shown = float(re.search(r'([+-]?\d+(?:\.\d+)?)\s*%', rep.locator('#reportbox .report-kpi').nth(1).inner_text().replace('\u2212', '-')).group(1))
            assert abs(shown - yoy) <= 0.06, (period, shown, yoy)
            assert (' rose ' in head or ' grew ' in head or ' increased ' in head) == (yoy > 0) or abs(yoy) < 0.5, (period, head, yoy)
        assert not any(x in rep.inner_text('#reportbox') for x in ('NaN', 'undefined', 'Infinity')), period
        label = ['January','February','March','April','May','June','July','August','September','October','November','December'][k % 12] + ' %d' % (2019 + k // 12)
        assert label in rep.inner_text('#reportbox .report-date'), (period, label)
        dl = rep.locator('#briefDownload')   # only the newest release has a downloadable PDF
        assert dl.count() == (1 if k == len(M) - 1 else 0), period
        if dl.count(): assert Path('site', dl.get_attribute('href')).exists()
        checked += 1
    assert not rep.errors, rep.errors[:3]
    stats['months_checked'] = checked
    rep.close()

    # ---- 3. Formats, languages, PDFs for the latest month ---------------------------------------------------------
    latest = mid(len(M) - 1)
    from pypdf import PdfReader
    for lang in ('UZ', 'CY', 'RU', 'EN'):
        pg = new(width=1200); pg.goto(base + f'/reports/?lang={lang}&report={latest}#archive'); pg.wait_for_selector('#reportbox .brief-sheet')
        assert pg.input_value('#reportFormat') == 'executive' and pg.locator('#tabs a[aria-current=page]').get_attribute('href').split('?')[0].endswith('/reports/')
        for fmt_, count in [('executive', 2), ('analytical', 5), ('forecast', 4)]:
            if opt_disabled(pg, fmt_): assert fmt_ == 'forecast'; continue
            if fmt_ != 'executive': pg.select_option('#reportFormat', fmt_)
            assert pg.locator('#reportbox[open] .brief-sheet').count() == count, (lang, fmt_)
            assert pg.locator('#reportbox .report-chart').count() > 0 and pg.locator('#reportbox .report-method').count() == count
            assert not any(x in pg.inner_text('#reportbox') for x in ('NaN', 'undefined', 'Infinity'))
            assert re.search(r'\d{4}-\d\d-\d\d \d\d:\d\d UTC', pg.inner_text('#reportbox')), (lang, fmt_, 'missing generation timestamp')
            if fmt_ == 'analytical' and lang == 'EN': verify_waterfall(pg, latest)
            suffix = '' if fmt_ == 'executive' else '-' + fmt_
            name = f'remitwatch-{latest}-{lang}{suffix}.pdf'
            assert pg.get_attribute('#briefDownload', 'href') == 'reports/' + name, (pg.get_attribute('#briefDownload', 'href'), name)
            out = Path('review'); out.mkdir(exist_ok=True)
            pg.pdf(path=str(out / ('routed-' + name)), format='A4', print_background=True, prefer_css_page_size=True)
            routed_pdf = PdfReader(out / ('routed-' + name)); shipped_path = Path('site/reports') / name
            assert len(routed_pdf.pages) == count, (name, len(routed_pdf.pages))
            if shipped_path.exists(): assert len(PdfReader(shipped_path).pages) == count, name   # test.py writes the shipped PDFs
            txt = ''.join(x.extract_text() or '' for x in routed_pdf.pages)
            if sum('\ue000' <= c <= '\uf8ff' for c in txt) > 0.02 * len(txt):   # font without a ToUnicode map (local system Chrome): text not extractable
                stats['pdf_text_unreadable'] = stats.get('pdf_text_unreadable', 0) + 1
            else:
                assert _D['audit']['version'][:12] in txt, (name, 'audit version missing from PDF text')
            stats['pdfs'] = stats.get('pdfs', 0) + 1
            assert all((x.extract_text() or '').strip() for x in routed_pdf.pages)
        assert not pg.errors, (lang, pg.errors[:3]); pg.close()

    # ---- 4. Custom-report deep links on /forecasts/ (EN) ------------------------------------------------------------
    pg = new(width=1200); F = base + '/forecasts/'
    for hist in ('2019-01', '2023-12', '2024-06'):
        pg.goto(base + f'/reports/?lang=EN&report={hist}&format=analytical#archive'); pg.wait_for_selector('#reportbox .brief-sheet'); verify_waterfall(pg, hist)
    pg.goto(base + '/reports/?lang=EN&report=2019-01&format=analytical#archive'); pg.wait_for_selector('#reportbox .brief-sheet')
    assert pg.input_value('#reportFormat') == 'analytical' and opt_disabled(pg, 'forecast') and pg.locator('#briefDownload').count() == 0
    pg.goto(F + '?lang=EN&series=monthly&from=2020-04&to=2020-04&report=custom'); pg.wait_for_selector('.selection-report .report-headline')
    t = pg.inner_text('.selection-report'); assert '-41.7%' in t and 'COVID-19 restrictions' in t
    pg.locator('#dismiss').click(); assert pg.input_value('#seriesPick') == 'monthly'
    pg.goto(F + '?lang=EN&series=monthly&from=2020-01&to=2023-12&format=analytical&report=custom'); pg.wait_for_selector('.selection-report .brief-sheet')
    assert pg.locator('.selection-report .brief-sheet').count() == 2
    t = pg.inner_text('.selection-report'); assert all(r in t for r in ['COVID-19 restrictions', 'Russia–Ukraine war', 'Normalization after the 2022 surge', 'Currency valuation'])
    pg.pdf(path='review/routed-custom-analytical.pdf', format='A4', print_background=True, prefer_css_page_size=True)
    assert len(PdfReader('review/routed-custom-analytical.pdf').pages) == 2
    pg.goto(F + '?lang=EN&series=annual&compare=1&countries=KZ,KR,US&metric=share&from=2020&to=2025&report=custom'); pg.wait_for_selector('.selection-report .brief-sheet')
    assert pg.locator('.selection-report .brief-sheet').count() == 1 and 'Countries' in pg.inner_text('.selection-report') and pg.locator('.selection-report .shock-notes').count() == 0
    pg.goto(F + '?lang=EN&series=monthly&from=2025-01&report=custom&format=forecast'); pg.wait_for_selector('.selection-report .brief-sheet')
    t = pg.inner_text('.selection-report')
    assert pg.locator('.selection-report .brief-sheet').count() == 2 and 'Scenario sensitivity' in t and 'Review trigger' in t and 'Combined' in t
    assert pg.locator('.forecast-totals tbody tr').count() == len(_D['forecast']['totals']) and _D['audit']['version'][:12] in t
    assert not any(x in t for x in ('NaN', 'Infinity', 'undefined'))
    pg.goto(base + '/reports/?lang=EN&report=2022-06#archive'); pg.wait_for_selector('#reportbox .brief-sheet'); assert 'Russia–Ukraine war' in pg.inner_text('#reportbox')
    pg.goto(base + '/reports/?lang=EN&report=2026-09#archive'); pg.wait_for_selector('#reportbox .brief-sheet'); assert pg.locator('#reportbox .shock-notes').count() == 0
    assert not pg.errors, pg.errors[:3]; pg.close()

    # ---- 5. Shareable explorer link round trip + projections on /forecasts/ ---------------------------------------------
    for width in (360, 1280):
        tab = new(width=width, accept_downloads=True); tab.goto(F + '?lang=EN'); tab.wait_for_selector('#explorer table', state='attached')
        assert tab.locator('#curve .projection').count() == 1 and tab.locator('#projInfo').is_visible()
        assert tab.locator('#projInfo > summary').inner_text() == 'Forecast details (not an official forecast)'
        tab.locator('#projInfo > summary').click(); assert 'For projection purposes only' in tab.inner_text('#projInfo'); tab.locator('#projInfo > summary').click()
        with tab.expect_download() as dl: tab.locator('#saveRows').click()
        rows = Path(dl.value.path()).read_text().splitlines()
        assert rows[0].startswith('status,') and {'dataset_version', 'generated_utc'} <= set(rows[0].split(',')) and sum('model_projection' in r for r in rows) == len(_D['forecast']['path'])
        tab.locator('#showProj').uncheck(); assert tab.locator('#curve .projection').count() == 0; tab.locator('#showProj').check()
        tab.locator('#compareBtn').click(); choose_series(tab, 'half')
        for code in ('TR', 'US'): tab.locator('[data-remove=' + code + ']').click()
        tab.select_option('#graphMode', 'pp'); tab.locator('#rangeFrom').select_option(label='2020'); tab.locator('#rangeTo').select_option(label='2026')
        tab.locator('#viewTable summary').click(); tab.locator('#explorer th button').nth(3).click()
        tab.evaluate("Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async v=>{window.copiedView=v}}})")
        tab.locator('#copyView').click(); link = tab.evaluate('copiedView')
        assert 'Link copied' in tab.inner_text('#viewStatus') and 'from=2020' in link and 'to=2026' in link
        assert '/forecasts/' in link or '#history' in link, link
        fresh = new(width=width); fresh.goto(link); fresh.wait_for_selector('#seriesPick')
        assert fresh.evaluate('location.pathname').endswith('/forecasts/'), fresh.url
        assert fresh.input_value('#seriesPick') == 'half' and fresh.locator('[data-exp-scope=country]').get_attribute('aria-pressed') == 'true'
        assert fresh.input_value('#graphMode') == 'pp' and fresh.locator('#rangeFrom option:checked').inner_text() == '2020' and fresh.locator('#rangeTo option:checked').inner_text() == '2026'
        assert fresh.locator('#compareTools [data-remove]').evaluate_all('e=>e.map(x=>x.dataset.remove)') == ['KZ', 'KR']
        norm = lambda pg, sel: re.sub(r'\d{4}-\d\d-\d\d[T ]\d\d:\d\d[:\d.]*Z?', 'T', unquote(pg.get_attribute(sel, 'href')))   # exports carry a generation time
        for sel in ('#saveRows', '#saveJson'): assert norm(fresh, sel) == norm(tab, sel), sel
        assert fresh.evaluate('document.documentElement.scrollWidth') <= width
        fresh.goto(F + '?series=half&country=KR&from=2023&to=2026&metric=yoy&sort=value&order=asc&lang=EN'); fresh.wait_for_selector('#placePick')
        assert fresh.input_value('#placePick') == 'KR' and fresh.input_value('#seriesPick') == 'half' and fresh.input_value('#graphMode') == '3'
        assert fresh.locator('#rangeFrom option:checked').inner_text() == '2024'
        fresh.goto(F + '?series=__proto__&compare=1&countries=ZZ&from=bad&to=1900&metric=bad'); fresh.wait_for_selector('#seriesPick')
        assert fresh.input_value('#seriesPick') == 'annual' and fresh.locator('#explorer tbody tr').count() > 0
        if width == 1280:
            proj = new(width=width); proj.goto(F + '?lang=EN'); proj.wait_for_selector('#explorer table', state='attached')
            choose_series(proj, 'annual'); proj.select_option('#placePick', 'US'); proj.locator('#showProj').check()
            export = lambda: json.loads(unquote(proj.get_attribute('#saveJson', 'href').split(',', 1)[1]))
            assert proj.input_value('#horizonPick') == '3' and len([r for r in export() if r.get('status') == 'model_projection']) == 3
            proj.select_option('#horizonPick', '2'); fut = [r for r in export() if r.get('status') == 'model_projection']
            assert len(fut) == 2 and all(r['country'] == 'US' and r['lo80'] <= r['value'] <= r['hi80'] for r in fut)
            assert int(fut[-1]['period']) == int(_D['country_forecasts']['annual']['US']['last_actual']) + 2
            proj.select_option('#rangeTo', '0'); assert proj.locator('#curve .projection').count() == 0 and 'latest published period' in proj.inner_text('#forecastStatus')
            proj.locator('#clearRange').click(); assert proj.locator('#curve .projection').count() == 1
            choose_series(proj, 'half_out'); assert proj.locator('#projToggle').is_hidden() and proj.locator('#forecastStatus').is_visible()
            assert not proj.errors, proj.errors[:3]; proj.close()
        assert not tab.errors and not fresh.errors, (tab.errors[:3], fresh.errors[:3]); tab.close(); fresh.close()

    # ---- 6. Every route, every language, narrow and wide: no errors, one h1, no horizontal overflow ----------------------
    routes = [r for r in json.loads(Path('routes.json').read_text())['routes']]
    for width in (360, 1280):
        pg = new(width=width)
        for lang in ('UZ', 'CY', 'RU', 'EN'):
            for r in routes:
                pg.goto(base + r['path'] + '?lang=' + lang); pg.wait_for_selector('#tabs a'); pg.wait_for_function("!document.querySelector('#app[aria-busy]')")
                pg.wait_for_timeout(120)
                assert pg.locator('#app h1').count() == 1, (r['id'], lang, pg.locator('#app h1').count())
                assert pg.evaluate('document.documentElement.scrollWidth') <= width + 1, (r['id'], lang, width, pg.evaluate('document.documentElement.scrollWidth'))
                assert not any(x in pg.inner_text('#app') for x in ('NaN', 'undefined', 'Infinity', '[object')), (r['id'], lang)
        assert not pg.errors, pg.errors[:5]; pg.close()
    b.close()
print('Routed regression passed:', stats)
