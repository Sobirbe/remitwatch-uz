"""Deterministic parser, catch-up, and interruption tests, independent of network."""
import unittest
from datetime import date,timedelta
from fx_history_sync import CURRENCIES, parse, extend, repair_gaps
from fx_archive import rub_monthly, publish_month

def payload(day, nominal=1):
    return [dict(Ccy=c,Date=day.strftime('%d.%m.%Y'),Nominal=str(nominal),Rate='100.00') for c in CURRENCIES]

class HistoryTest(unittest.TestCase):
    def test_parse_all(self):
        d=date(2026,11,30)
        rs=parse(payload(d,10),d)
        self.assertEqual(set(rs),set(CURRENCIES))
        self.assertEqual(rs['JPY']['adjusted_rate'],10)
        self.assertEqual(rs['JPY']['effective_date'],d.isoformat())
        with self.assertRaises(ValueError): parse(payload(d)[:-1],d)
        with self.assertRaises(ValueError): parse(payload(d+timedelta(days=1)),d)
        with self.assertRaises(ValueError): parse(payload(d)+payload(d),d)

    def test_month_end_with_incomplete_daily_history(self):
        days=[['2005-05-01','2005-04-26',1400.0],['2005-05-31','2005-05-31',1382.54]]
        record=rub_monthly(days)[0]
        row=publish_month(record,'EUR',{},'2005-06-03')
        self.assertFalse(row['complete'])
        self.assertIsNone(row['average'])
        self.assertEqual(row['month_end'],1382.54)
        self.assertEqual(row['month_end_effective'],'2005-05-31')
        missing_end=rub_monthly(days[:1])[0]
        row=publish_month(missing_end,'EUR',{},'2005-06-03')
        self.assertIsNone(row['month_end'])
        self.assertIsNone(row['average'])
        current=publish_month(missing_end,'EUR',{},'2005-05-01')
        self.assertEqual(current['month_end'],1400.0)
        usd=publish_month(missing_end,'USD',{'2005-05':{'uzs_per_usd':'1000','effective_date':'2005-05-31'}},'2005-06-03')
        self.assertEqual(usd['month_end'],1000.0)

    def test_catchup_and_retry(self):
        d=date(2026,11,30); end=d+timedelta(days=3)
        archives={c:[r] for c,r in parse(payload(d),d).items()}
        def intermittent(day):
            if day==d+timedelta(days=2): raise OSError('temporary outage')
            return payload(day)
        partial=extend(archives,end,get=intermittent,pause=0)
        self.assertTrue(all(len(rs)==1 for rs in partial.values()))
        resumed=extend({c:archives[c]+partial[c] for c in CURRENCIES},end,get=payload,pause=0)
        self.assertTrue(all(len(rs)==2 for rs in resumed.values()))
        self.assertTrue(all(rs[-1]['date']==end.isoformat() for rs in resumed.values()))

    def test_repair_only_interior_official_gaps(self):
        d=date(2005,5,1); end=d+timedelta(days=2)
        code='EUR'
        archives={code:[parse(payload(day),day)[code] for day in (d,end)]}
        observed=[]
        def official(day):
            observed.append(day)
            return [r for r in payload(day) if r['Ccy']==code]
        repaired=repair_gaps(archives,get=official,pause=0)
        self.assertEqual(observed,[d+timedelta(days=1)])
        self.assertEqual(repaired[code][0]['date'],'2005-05-02')
        self.assertEqual(len(archives[code]),2)
        self.assertEqual(repair_gaps(archives,get=lambda day: [],pause=0)[code],[])
        fallback=repair_gaps(archives,get=lambda day: [],get_one=lambda c,day: official(day),pause=0)
        self.assertEqual(fallback[code][0]['date'],'2005-05-02')
        self.assertEqual(repair_gaps(archives,get=lambda day: payload(end),pause=0)[code],[])

    def test_lira_redenomination_continuity(self):
        from fx_history_sync import read, scale
        from datetime import date as D
        self.assertEqual(scale('TRY',D(2004,12,28)),1e6)
        self.assertEqual(scale('TRY',D(2005,1,4)),1.0)
        self.assertEqual(scale('USD',D(2004,12,28)),1.0)
        rows=read('TRY')
        before=[r for r in rows if r['date']=='2005-01-03'][0]
        after=[r for r in rows if r['date']=='2005-01-04'][0]
        self.assertEqual(before['effective_date'],'2004-12-28')
        # per-new-lira values must be continuous across the 1 January 2005 redenomination
        self.assertLess(abs(float(after['adjusted_rate'])/float(before['adjusted_rate'])-1),0.05)
        self.assertEqual(rows[0]['date'],'2003-01-07')


if __name__=='__main__': unittest.main()
