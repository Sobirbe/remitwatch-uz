"""Offline tests for the quarterly CBU watcher. Figures for future periods are synthetic."""
import copy, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from cbu_quarterly import extract, period_of, plan, apply

ROOT = Path(__file__).resolve().parent.parent
coverage = json.loads((ROOT / 'data/coverage.json').read_text())
research = json.loads((ROOT / 'research.json').read_text())
series = json.loads((ROOT / 'data/remittances_series.json').read_text())
upto = [r for r in series if r['period'] <= '2026-09']

# Periods
assert period_of('2026-yilning yanvar–iyun oylarida') == ('H1', 2026)
assert period_of('За январь-сентябрь 2026 года') == ('9M', 2026)
assert period_of('2026-yil I chorak yakuni bo‘yicha') == ('Q1', 2026)
assert period_of('2025-yil yakunlari bo‘yicha') == ('FY', 2025)
assert period_of('без года январь-июнь') is None

# Stored values are recognised and not duplicated (real H1 2026 wording from the CBU release)
h1 = ('2026-yilning yanvar-iyun oylarida chet eldan O‘zbekistonga kelib tushgan pul o‘tkazmalari o‘tgan yilning mos davriga nisbatan 13 foizga (1,1 mlrd dollarga) ko‘payib, 9,3 mlrd dollarni tashkil etdi. '
      'Jismoniy shaxslarning bank kartalariga P2P o‘tkazmalari orqali 51,7 foizi (4,8 mlrd dollar), an’anaviy xalqaro pul o‘tkazma tizimlari orqali 46,7 foizi (4,3 mlrd dollar), SWIFT bank o‘tkazmalari orqali 1,6 foizi (142 mln dollar) kelib tushdi. '
      'Hisobot davrida O‘zbekistondan chet elga yuborilgan pul o‘tkazmalari hajmi 1,3 mlrd dollarni tashkil etdi.')
kinds = {(k, s, y) for k, s, y, *_ in extract(h1)}
assert ('channels', 'H1', 2026) in kinds and ('out', 'H1', 2026) in kinds and ('in', 'H1', 2026) in kinds, kinds
acc, rev = plan([('u', 'd', 3, h1)], coverage, research, upto)
assert acc == [] and rev == [], (acc, rev)

# A new 9M channel split and outflow (synthetic 2026 9M channels; outflow already stored at 2000)
nine = ('2026-yilning yanvar-sentabr oylarida O‘zbekistonga kelib tushgan pul o‘tkazmalari 15,2 mlrd dollarni tashkil etdi. '
        'Shundan P2P o‘tkazmalari orqali 52,4 foizi, an’anaviy pul o‘tkazma tizimlari orqali 46,1 foizi, SWIFT orqali 1,5 foizi kelib tushdi.')
acc, rev = plan([('u9', 'd', 2, nine)], coverage, research, upto)
assert [a['type'] for a in acc] == ['channels'] and acc[0]['period'] == '2026-9M' and acc[0]['value'] == [52.4, 46.1, 1.5], (acc, rev)

# Full-year outflow for a new year, Russian wording, checked against the prior year (2025: 2,700)
fy = 'По итогам 2026 года из Узбекистана за рубеж отправили переводов на 2,9 млрд долларов.'
cov = copy.deepcopy(coverage)
acc, rev = plan([('ru', 'd', 1, fy)], cov, research, series)
assert [(a['type'], a['period'], a['value']) for a in acc] == [('coverage', '2026-FY', 2900)], (acc, rev)
# Implausible outflow goes to review
acc, rev = plan([('ru', 'd', 1, fy.replace('2,9', '4,9'))], cov, research, series)
assert acc == [] and rev and rev[0]['reason'] == 'failed checks'
# A wildly wrong value is a misread: ignored, not sent for review
acc, rev = plan([('ru', 'd', 1, fy.replace('2,9', '9,9'))], cov, research, series)
assert acc == [] and rev == [] and plan.ignored

# A 9M inflow total that disagrees with the monthly series is not accepted (would also fail the build)
bad = '2026-yilning yanvar-sentabr oylarida O‘zbekistonga kelib tushgan pul o‘tkazmalari 15,9 mlrd dollarni tashkil etdi.'
cov2 = [r for r in coverage if r['period'] != '2026-9M']
acc, rev = plan([('b', 'd', 1, bad)], cov2, research, upto)
assert acc == [] and rev and rev[0].get('reason') == 'failed checks', (acc, rev)
acc, rev = plan([('b', 'd', 1, bad.replace('15,9', '15,2'))], cov2, research, upto)
assert [(a['period'], a['direction'], a['value']) for a in acc] == [('2026-9M', 'in', 15200)], acc

# Countries for a new H1 (synthetic 2027 figures against stored 2026)
res = copy.deepcopy(research)
res['half'].pop('2027', None)
c27 = ('2027-yilning yanvar-iyun oylarida pul o‘tkazmalari Qozog‘istondan (512 mln dollar), AQShdan (401 mln dollar), '
       'Janubiy Koreyadan (350 mln dollar), Turkiyadan (320 mln dollar) va Buyuk Britaniyadan (160 mln dollar) kelib tushdi.')
acc, rev = plan([('c', 'd', 2, c27)], coverage, res, upto)
assert acc and acc[0]['type'] == 'countries' and acc[0]['value'] == {'KZ': 512, 'US': 401, 'KR': 350, 'TR': 320, 'GB': 160}, (acc, rev)
# A wildly different country value fails
acc, rev = plan([('c', 'd', 2, c27.replace('512', '1 200'))], coverage, res, upto)
assert not acc and rev

# Russian Q1 shares
q1 = 'В I квартале 2027 года на Россию пришлось 70,1% переводов, Казахстан — 4,5%, Южная Корея — 4,4%, страны Европы — 3,6%.'
res2 = copy.deepcopy(research)
acc, rev = plan([('q', 'd', 1, q1)], coverage, res2, upto)
assert acc and acc[0]['key'] == 'q1_pct' and acc[0]['value']['RU'] == 70.1 and acc[0]['value']['Other'] == 17.4, (acc, rev)

# Revision of a past month confirmed by the stated total (Jan-Sep 2026 with March revised 1337 -> 1345)
months = [r['usd_million'] for r in upto[-9:]]
revised = months.copy(); revised[2] = 1345
doc = ' '.join(str(v) for v in revised) + ' Yanvar–sentabr oylarida pul o‘tkazmalari 15,18 mlrd dollar.'
acc, rev = plan([('r', 'd', 8, doc)], coverage, research, upto)
assert [(a['type'], a['period'], a['old'], a['value']) for a in acc] == [('revision', '2026-03', 1337, 1345)], (acc, rev)
# Without a confirming total it is only reported
acc, rev = plan([('r', 'd', 8, ' '.join(str(v) for v in revised))], coverage, research, upto)
assert not acc and rev[0]['type'] == 'revision'

# apply() writes sources and records
cov3, res3, ser3 = copy.deepcopy(coverage), copy.deepcopy(research), copy.deepcopy(upto)
acc, _ = plan([('https://cbu.uz/x.pdf', '2026-12-20', 2, nine)], cov3, res3, ser3)
done = apply(acc, cov3, res3, ser3)
rec = next(r for r in cov3 if r['period'] == '2026-9M' and r['direction'] == 'in')
assert rec['channel_value_pct'] == [52.4, 46.1, 1.5] and done
assert any(v.endswith('x.pdf#page=2') for v in res3['sources'].values())
# Real-PDF style misreads: change amounts and jumbled chart percentages produce no review
noise = ('2026-yilning yanvar-iyun oylarida O‘zbekistonga kelib tushgan pul o‘tkazmalari 1,1 mlrd AQSH dollariga oshdi. '
         '2025-yil yanvar-iyun P2P 32 foiz an’anaviy 0,3 foiz SWIFT 43 foiz')
acc, rev = plan([('n', 'd', 2, noise)], coverage, research, upto)
assert acc == [] and rev == [], (acc, rev)
print('cbu_quarterly tests passed')

from unittest.mock import patch
import cbu_quarterly as q
from cbu_watch import source_health
health=source_health()
with patch.object(q,'pages_of',side_effect=OSError('simulated outage')):
    assert q.gather(['https://cbu.uz/test'],health)==[]
assert health['failures'] and not health['documents_retrieved']
print('Quarterly retrieval failure regression test passed')
