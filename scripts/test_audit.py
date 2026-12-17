"""Audit contract tests without live network calls or changes to real data."""
import tempfile
import unittest
import csv
from datetime import date
from pathlib import Path
import shutil
import json
import hashlib
import zipfile
from audit import ROOT,STATE,HEALTH,observations,coverage,capture,differences,record_health,manifest,publish,alerts,write,end_date,read

class AuditTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        for path in ['cbu.json','research.json','received.json','paid.json','fingerprints.json','audit.html','data/remittances_series.json','data/coverage.json','data/archive_2018.json','data/fx_rates_latest.json','data/macro_ticker.json','data/metadata.json']:
            dst=self.root/path
            dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy(ROOT/path,dst)
    def tearDown(self):self.tmp.cleanup()

    def test_monthly_provenance(self):
        rows=observations(self.root)
        r=rows['monthly_inflows|2019-01|UZB']
        self.assertIsNone(r['release_date'])
        self.assertTrue(r['source_url'].startswith('https://cbu.uz/'))
        groups=coverage(rows,self.root)
        m=groups[0]
        self.assertEqual(m['first_period'],'2019-01')
        self.assertEqual(m['latest_period'],read('data/remittances_series.json',self.root)[-1]['period'])
        self.assertEqual(m['observations'],len(read('data/remittances_series.json',self.root)))
        self.assertEqual(end_date('2024-H1'),date(2024,6,30))
        self.assertEqual(end_date('2024-02'),date(2024,2,29))
        self.assertEqual(end_date('2026-12-16'),date(2026,12,16))

    def test_revision_idempotence(self):
        at='2026-12-17T09:00:00+00:00'
        initial=capture(self.root,at=at)
        self.assertFalse(initial['events'])
        series=read('data/remittances_series.json',self.root)
        orig=series[0]['usd_million']
        series[0]['usd_million']+=1
        write(self.root/'data/remittances_series.json',series)
        state=capture(self.root,at=at,run='test')
        self.assertEqual(len(state['events']),1)
        e=state['events'][0]
        self.assertEqual(e['kind'],'revised')
        self.assertEqual(e['before']['value'],orig)
        self.assertEqual(e['after']['value'],orig+1)
        self.assertEqual(len(capture(self.root,at=at)['events']),1)

    def test_source_attempts_and_skips(self):
        inbox=self.root/'inbox'
        at='2026-12-17T09:00:00+00:00'
        write(inbox/'cbu-watch/cbu_watch.json',{'status':'checked_no_new_release','source_health':{'documents_retrieved':['https://cbu.uz/example']}})
        h=record_health(self.root,inbox,{'monthly':'success'},at=at)
        self.assertEqual(h['checks']['monthly']['last_complete_check'],at)
        write(inbox/'cbu-watch/cbu_watch.json',{'status':'source_unavailable','source_health':{'failures':[{'url':'https://cbu.uz/example','error':'timeout'}]}})
        h=record_health(self.root,inbox,{'monthly':'failure','quarterly':'failure'},at='2026-12-18T09:00:00+00:00')
        self.assertEqual(h['checks']['monthly']['status'],'source_unavailable')
        self.assertEqual(h['checks']['monthly']['last_complete_check'],at)
        self.assertEqual(h['checks']['quarterly']['status'],'pipeline_failed')
        before=h
        self.assertEqual(record_health(self.root,inbox,{'monthly':'skipped'}),before)
        write(inbox/'cbu-watch/cbu_watch.json',{'status':'updated','source_health':{}})
        h=record_health(self.root,inbox,{'monthly':'failure'},at=at)
        self.assertEqual(h['checks']['monthly']['status'],'pipeline_failed')
        write(inbox/'fx-audit/ticker_status.json',{'FX':'checked','policy':'unavailable'})
        write(inbox/'fx-audit/history_status.json',{'received':'checked','paid':'checked'})
        h=record_health(self.root,inbox,{'fx':'success'},at=at)
        self.assertEqual(h['checks']['fx']['status'],'checked_with_warning')
        self.assertTrue(alerts(coverage(observations(self.root),self.root),h,today=date(2026,12,17)))

    def test_version_snapshot_and_exports(self):
        v=manifest(self.root)['version']
        capture(self.root)
        record_health(self.root,self.root/'absent',{'monthly':'failure'})
        self.assertEqual(manifest(self.root)['version'],v)
        out=self.root/'site'
        result=publish(out,self.root)
        self.assertEqual(result['version'],v)
        m=json.loads((out/'audit/manifest.json').read_text())
        with zipfile.ZipFile(out/'audit/snapshot.zip') as z:
            for filename,value in m['files'].items():
                self.assertEqual(hashlib.sha256(z.read(filename)).hexdigest(),value)
            self.assertEqual(json.loads(z.read('manifest.json')),m)
        with (out/'audit/observations.csv').open(newline='') as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len(rows),len(observations(self.root)))
        self.assertNotIn('__AUDIT__',(out/'audit/index.html').read_text())
        series=read('data/remittances_series.json',self.root)
        series[0]['usd_million']+=1
        write(self.root/'data/remittances_series.json',series)
        self.assertNotEqual(manifest(self.root)['version'],v)

    def test_inventory_classifies_gaps_without_inventing_failures(self):
        import inventory
        from datetime import date
        inv=inventory.build(self.root,today=date(2026,12,17))
        by={i['indicator']:i for i in inv['items']}
        self.assertEqual(by['CBU monthly inflows']['missing_observations'],0)
        self.assertEqual(by['CBU monthly inflows']['gap_class'],'undetermined_offline')
        self.assertNotIn('retrieval_failure',{i['gap_class'] for i in inv['items']})
        real={i['indicator']:i for i in inventory.build(ROOT,today=date(2026,12,17))['items']}
        self.assertEqual(real['FX archive: USD']['missing_observations'],0)
        self.assertIsNone(real['FX archive: USD']['gap_class'])
        self.assertTrue(all(i['gap_class'] in inv['classes'] for i in inv['items'] if i['gap_class']))
        out=self.root/'out';out.mkdir()
        inventory.write(out,self.root,date(2026,12,17))
        self.assertEqual(len(list(csv.DictReader((out/'inventory.csv').open()))),len(inv['items']))


if __name__=='__main__':unittest.main()
