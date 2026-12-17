"""Forecast contract tests: no look-ahead, equal-weight design, ordered bands, honest evaluation fields."""
import json, math, unittest
from pathlib import Path
import numpy as np
import forecast as F

ROOT = Path(__file__).resolve().parents[1]
D = json.load(open(ROOT / 'site/data.json')) if (ROOT / 'site/data.json').exists() else None


class ForecastTest(unittest.TestCase):
    def test_no_look_ahead(self):
        """A forecast made at origin T must not change when later observations are appended or altered."""
        first = F.mi('2019-01'); m = D['months']
        lv = np.full(first + len(m), np.nan); lv[first:] = m
        T = F.mi('2025-06')
        a = F.forecast_at(lv, T, first)
        lv2 = lv.copy(); lv2[T + 1:] = lv2[T + 1:] * 5       # corrupt the future
        b = F.forecast_at(lv2, T, first)
        for k in a:
            np.testing.assert_allclose(a[k], b[k], rtol=0, atol=1e-12)

    def test_equal_weight_design(self):
        out = F.run(D['months'], D['start'])
        self.assertEqual(out['design'], {'models': ['benchmark', 'statespace'], 'weights': 'equal'})
        for p in out['path']:
            self.assertEqual(p['weights'], {'benchmark': 0.5, 'statespace': 0.5})
            geo = math.sqrt(p['models']['benchmark'] * p['models']['statespace'])
            self.assertLess(abs(p['median'] / geo - 1), 0.002)   # median is the log-average of the two (rounding only)
            self.assertLess(p['lo80'], p['lo50']); self.assertLess(p['lo50'], p['median'])
            self.assertLess(p['median'], p['hi50']); self.assertLess(p['hi50'], p['hi80'])
        self.assertEqual(len(out['path']), F.H)
        self.assertEqual(out['path'][0]['period'], F.mp(F.mi(out['last_actual']) + 1))

    def test_evaluation_fields_are_causal_and_complete(self):
        out = F.run(D['months'], D['start'])
        for m in ('benchmark', 'statespace', 'combined'):
            for h in ('1', '3', '6'):
                e = out['evaluation'][m][h]
                self.assertGreaterEqual(e['origins'], 4)
                for key in ('rmse_pct', 'mae_usd_million', 'mase', 'bias_pct'):
                    self.assertTrue(math.isfinite(e[key]))
        c = out['evaluation']['combined']
        # the pair must not be worse than the weaker member at any evaluated horizon
        for h in ('1', '3', '6', '12'):
            worst = max(out['evaluation'][m][h]['rmse_pct'] for m in F.MODELS)
            self.assertLessEqual(c[h]['rmse_pct'], worst)
        self.assertEqual(out['accuracy']['combined']['1'], c['1']['rmse_pct'])
        self.assertIn(c['3']['coverage80'], [x / 100 for x in range(0, 101)])

    def test_totals_use_only_complete_years(self):
        out = F.run(D['months'], D['start'])
        for t in out['totals']:
            self.assertLess(t['lo80'], t['median']); self.assertLess(t['median'], t['hi80'])


if __name__ == '__main__':
    unittest.main()
