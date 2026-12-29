"""Regression checks for findings from the v1.0.0 release audit."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from gilt import ROOT
from gilt.conventions import master,day
from gilt.risk import holdings,inspection,custom_shock
from gilt.sources import refresh
from gilt.study import reproduce
from gilt.ui import calculate

class ReleaseChecks(unittest.TestCase):
    def test_no_curve_future_pv_is_missing(self):
        rows=inspection(master()['GB00BM8Z2T38'],day('2025-01-22'))
        for row in rows:
            if row['entitled']:self.assertIsNone(row['pv_per100'])
            else:self.assertEqual(row['pv_per100'],0)
    def test_bom_and_tiny_nominal(self):
        text=(ROOT/'data/intermediate.csv').read_text()
        self.assertEqual(holdings(text),holdings('\ufeff'+text))
        with self.assertRaisesRegex(ValueError,'too small'):holdings(text.replace('1000000.0','1e-323'))
    def test_custom_pair_shape(self):
        for pairs in [None,[],[12],[[1,2,3]],[[True,0]],[[2,'3']],[[1,10**400]]]:
            with self.assertRaises(ValueError):custom_shock(pairs)
    def test_corrupt_archive_preserves_index(self):
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,GILT_STATE=tmp):
            idx=Path(tmp)/'index.json';idx.write_text('{}')
            f=Path(tmp)/'invalid.zip';f.write_text('invalid')
            with self.assertRaisesRegex(ValueError,'Unreadable archive'):refresh(['2022-09-22'],f)
            self.assertEqual(idx.read_text(),'{}')
    def test_incomplete_manifest_rejected(self):
        manifest=json.loads((ROOT/'reports/run.json').read_bytes())
        for field,value,reason in [('files',{},'fingerprint every'),('pins',{},'curve fingerprints'),('engine_commit','missing','engine commit'),('design','unrecognised','design reference')]:
            with self.subTest(field=field),tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp)/'run.json';p.write_text(json.dumps(dict(manifest,**{field:value})))
                with self.assertRaisesRegex(ValueError,reason):reproduce(p)
    def test_snapshot_used_once_for_metadata_and_value(self):
        record={'observation':'2022-09-22','nodes':[(.5,3),(40,4)]}
        q=dict(date='2022-09-22',scenario='parallel',csv=(ROOT/'data/intermediate.csv').read_text())
        with patch('gilt.ui.snapshot',return_value=('test-key',record)) as snap:
            r=calculate(q);snap.assert_called_once_with(q['date'])
        self.assertEqual(r['curve']['snapshot'],r['curve_snapshots'][q['date']])
