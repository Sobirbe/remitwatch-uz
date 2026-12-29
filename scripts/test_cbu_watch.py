"""Offline tests for the CBU watcher. Numbers for the new month are synthetic."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from cbu_watch import numbers, anchored, ytd_claims, decide

series = json.loads((Path(__file__).resolve().parent.parent / 'data/remittances_series.json').read_text())
upto = [r for r in series if r['period'] <= '2026-09']
jan_sep = [r['usd_million'] for r in upto[-9:]]
assert sum(jan_sep) == 15170

# Number parsing as printed in CBU PDFs
assert numbers('1 228 1 226 1 337') == [1228, 1226, 1337]
assert numbers('1 924,0 mln') == [1924]
assert numbers('2026-yil 15,2 mlrd') == [2026, 15]

# One-year chart: labels Jan..Sep then the new month
chart = 'Pul o‘tkazmalari, mln dollar ' + ' '.join(f'{v:,}'.replace(',', ' ') for v in jan_sep) + ' 1 900'
assert [h[0] for h in anchored(numbers(chart), jan_sep)] == [1900]

# Two-year chart, values interleaved (2025, 2026 per month)
prev_year = [r['usd_million'] for r in series if '2025-01' <= r['period'] <= '2025-10']
inter = ' '.join(f'{a} {b}' for a, b in zip(prev_year, jan_sep + [1900]))
assert 1900 in [h[0] for h in anchored(numbers(inter), jan_sep)]

# Unrelated numbers do not produce a value
assert anchored(numbers('2026 yil 9 oy 15 170 13 210 8,9 foiz'), jan_sep) == []

# Year-to-date statements
assert ytd_claims('2026-yilning yanvar–oktabr oylarida 17,1 mlrd dollar kelib tushdi', 9) == [17100.0]
assert ytd_claims('За январь-октябрь 2026 года поступило $17,07 млрд', 9) == [17070.0]
assert ytd_claims('10 oyda pul o‘tkazmalari 17,1 mlrd dollar', 9) == [17100.0]
assert ytd_claims('yanvar–sentabr oylarida 15,2 mlrd', 9) == []

# Decision: chart plus agreeing YTD text -> accepted
doc = ('https://cbu.uz/x.pdf', '2026-11-30', chart + '. Yanvar–oktabr oylarida xalqaro pul o‘tkazmalari 17,1 mlrd dollarni tashkil etdi.')
target, ok, rep = decide(upto, [doc])
assert target == '2026-10' and ok and ok[0] == 1900, rep

# Chart alone, single document -> not accepted, but reported for review
target, ok, rep = decide(upto, [('https://cbu.uz/y.pdf', '2026-11-30', chart)])
assert ok is None and 1900 in rep['candidates']

# YTD that disagrees -> not accepted
bad = ('https://cbu.uz/z.pdf', '2026-11-30', chart + ' yanvar–oktabr oylarida pul o‘tkazmalari 18,4 mlrd dollar')
assert decide(upto, [bad])[1] is None

# Same value in two documents -> accepted without YTD
two = [('https://cbu.uz/a.pdf', '2026-11-30', chart), ('https://cbu.uz/b.pdf', '2026-12-01', chart)]
assert decide(upto, two)[1][0] == 1900

# Implausible jump -> rejected even with two documents
wild = chart.replace(' 1 900', ' 4 900')
assert decide(upto, [('https://cbu.uz/a.pdf', 'd', wild), ('https://cbu.uz/b.pdf', 'd', wild)])[1] is None

# --pretend-last reproduces a past month (used for live dry runs)
past = ' '.join(str(v) for v in jan_sep)
assert decide(series, [('u', 'd', past), ('v', 'd', past)], pretend_last='2026-08')[1][0] == 1924
# Variant Latin spelling used on cbu.uz press pages
rel = '2026-yilning 9 oyida içki valyuta bozorida barqaror tendensiyalar saqlanib qoldi. ' + 'x ' * 60 + 'Xalqaro pul ötkazmalari orqali mamlakatga 15,2 mlrd dollar kelib tuşib, ötgan yilning mos davriga nisbatan 8,9 foizga oşdi.'
assert ytd_claims(rel, 8) == [15200.0]
pdf = ' '.join(str(v) for v in jan_sep)
assert decide(series, [('pdf', 'd', pdf), ('rel', 'd', rel)], pretend_last='2026-08')[1][0] == 1924
# A fraud-statistics release that says "переводы денег ... октября" is not a remittance publication
fraud = 'По итогам анализа случаев с 1 января по 1 октября 2026 года. Переводы денег с обещанием их приумножить. Ущерб 14,0 млрд сумов.'
assert decide(upto, [('f', 'd', fraud)])[2]['mentions'] == []
print('cbu_watch tests passed')

# A failed retrieval must not be reported as "no new release".
from unittest.mock import patch
import cbu_watch as watcher
health=watcher.source_health()
with patch.object(watcher,'fetch',side_effect=OSError('simulated outage')):
    docs=watcher.candidates(health=health)
assert docs==[] and len(health['failures'])==len(watcher.FEEDS)+len(watcher.LISTS)
target,accepted,report=watcher.decide(upto,docs)
assert watcher.discovery_status(health,docs,accepted,report)=='source_unavailable'
healthy=watcher.source_health()
healthy['documents_retrieved']=['https://cbu.uz/checked']
assert watcher.discovery_status(healthy,[],None,{'mentions':[], 'candidates':{}})=='checked_no_new_release'
assert watcher.discovery_status(healthy,[],None,{'mentions':[], 'candidates':{1900:{}}})=='review_needed'
assert watcher.discovery_status(health,[doc],(1900,[]),{})=='updated_with_source_errors'
# A 200 response with an unexpected body is not successful discovery.
with patch.object(watcher,'fetch',return_value=b'<html>maintenance</html>'):
    health=watcher.source_health()
    assert watcher.candidates(health=health)==[]
    assert health['failures'] and not health['discovery_ok']
print('CBU retrieval failure regression tests passed')

# Conflicting independently corroborated values cannot auto-publish.
other=chart.replace(' 1 900',' 1 950')
_,accepted,report=decide(upto,two+[('https://cbu.uz/c.pdf','2026-12-01',other),('https://cbu.uz/d.pdf','2026-12-01',other)])
assert accepted is None and set(report['conflicting_candidates'])=={1900,1950}

# A complete RSS document with no items is an empty feed, not a retrieval failure; error pages are failures.
from cbu_watch import feed_is_valid_empty
empty='<?xml version="1.0"?><rss version="2.0"><channel><title>x</title></channel></rss>'
assert feed_is_valid_empty(empty)
assert not feed_is_valid_empty('<html>502 Bad Gateway</html>') and not feed_is_valid_empty(empty[:-6])

# A transient timeout that succeeds on the second pass is not a failure:
# cbu.uz refusals are intermittent, and run #19 (26 Dec 2026) failed on four
# timeouts while 15/17 listings and 9 documents loaded.
calls={}
def flaky(url, **kw):
    calls[url]=calls.get(url,0)+1
    if calls[url]==1:
        raise OSError('timed out')
    if url in watcher.FEEDS:
        return b'<rss><channel></channel></rss>'
    return b'<a href="/uz/press_center/releases/1/">pul otkazmalari</a>'
health=watcher.source_health()
with patch.object(watcher,'fetch',side_effect=flaky):
    pages=watcher.discover_pages(health)
assert health['failures']==[] and len(health['discovery_ok'])==len(watcher.FEEDS)+len(watcher.LISTS), health
print('second-pass retry tests passed')

# Partial retrieval (run #20, 27 Dec 2026): a couple of timeouts while the scan
# retrieved documents stays source_unavailable but must not fail the job.
partial=watcher.source_health()
partial['discovery_ok']=['https://cbu.uz/uz/press_center/releases/']*15
partial['documents_retrieved']=['https://cbu.uz/doc']*9
partial['failures']=[dict(kind='pdf',url='https://cbu.uz/x.pdf',error='timed out'),
                     dict(kind='listing',url='https://cbu.uz/en/press_center/reviews/',error='timed out')]
assert watcher.discovery_status(partial,[],None,{'mentions':[],'candidates':{}})== 'source_unavailable'
assert watcher.partial_retrieval(partial) and watcher.incomplete_exit(partial)==20
assert watcher.incomplete_exit(partial,dry_run=True)==0
# Total outage / budget exhaustion with nothing retrieved still fails loudly.
outage=watcher.source_health()
outage['failures']=[dict(kind='listing',url='u',error='source discovery time budget exhausted')]
assert not watcher.partial_retrieval(outage) and watcher.incomplete_exit(outage)==30
# Discovery worked but every document failed: not partial.
nodocs=watcher.source_health(); nodocs['discovery_ok']=['a','b']
nodocs['failures']=[dict(kind='page',url='u',error='timed out')]
assert watcher.incomplete_exit(nodocs)==30
# Half-down cbu.uz (runs #21-#23, 28-29 Dec 2026): failures outnumbering
# successes with at least one document retrieved is still partial -- recorded
# source_unavailable, exit 20, job passes. Only zero documents fails (above).
mostly_down=watcher.source_health()
mostly_down['documents_retrieved']=['https://cbu.uz/only']
mostly_down['failures']=[dict(kind='page',url=f'u{i}',error='timed out') for i in range(5)]
assert watcher.partial_retrieval(mostly_down) and watcher.incomplete_exit(mostly_down)==20
assert watcher.discovery_status(mostly_down,[],None,{'mentions':[],'candidates':{}})== 'source_unavailable'
# Same via extra_failures (quarterly path): many errors, one document -> 20.
assert watcher.incomplete_exit(mostly_down,extra_failures=9)==20
# Zero documents with extra failures still fails loudly.
assert watcher.incomplete_exit(nodocs,extra_failures=9)==30
print('partial retrieval tests passed')
