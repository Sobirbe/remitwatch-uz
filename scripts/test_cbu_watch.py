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
