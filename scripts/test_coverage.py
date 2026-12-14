import unittest
from coverage_checks import validate

class Checks(unittest.TestCase):
    def setUp(self):
        self.row=dict(period='2025-H1',direction='in',source='X',page=1,
                      rounded_usd_million=600,transactions=1000000,unique_people=800000,
                      female_people=400000,channel_value_pct=[50,45,5])
        self.series=[dict(period=f'2025-{k:02d}',usd_million=100) for k in range(1,7)]
    def run_check(self,**changes):
        return validate([self.row|changes], self.series,{'X':'https://cbu.uz/example'})[0]
    def test_metrics(self):
        r=self.run_check()
        self.assertEqual(r['approx_usd_per_transaction'],600)
        self.assertEqual(r['female_share_pct'],50)
        self.assertIsNone(self.run_check(female_people=None)['female_share_pct'])
    def test_reject(self):
        for bad in [dict(transactions=0),dict(unique_people=1100000),dict(female_people=900000),
                    dict(rounded_usd_million=800),dict(channel_value_pct=[40,40,2]),
                    dict(person_id='private'),dict(source='unknown')]:
            with self.assertRaises(ValueError):
                self.run_check(**bad)
        self.series.pop()
        with self.assertRaises(ValueError):
            self.run_check()

if __name__=='__main__':
    unittest.main()
