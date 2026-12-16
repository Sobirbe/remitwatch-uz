"""Deterministic parser, catch-up, and interruption tests, independent of network."""
import unittest
from datetime import date,timedelta
from fx_history_sync import CURRENCIES, parse, extend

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

if __name__=='__main__': unittest.main()
