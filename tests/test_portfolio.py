import json
import math
import os
import tempfile
import unittest
from unittest.mock import patch
from gilt.conventions import day,master
from gilt.curves import Curve,years
from gilt.risk import *
from gilt.persistence import atomic,digest,encode,state
from gilt.sources import snapshot
from gilt.study import ROOT

class PortfolioTests(unittest.TestCase):
    # Synthetic rates confined to deterministic tests.
    def setUp(self):
        self.c=Curve(day('2022-09-22'),(.5,2,5,10,20,30,40),(.025,.03,.033,.035,.037,.038,.04))
        self.rows=holdings((ROOT/'data/barbell.csv').read_text())
    def value(self,bp=0,h=1):
        return portfolio(self.rows,self.c,self.c.obs,predefined('parallel',self.c,bp),h)['total']
    def test_scale_weights_and_coverage(self):
        t=self.value();self.assertAlmostEqual(t['dirty_gbp'],t['clean_gbp']+t['accrued_gbp'])
        self.assertEqual(t['pnl_gbp'],0)
        self.rows=[Position(p.portfolio_id,p.isin,p.nominal_gbp*2) for p in self.rows]
        self.assertAlmostEqual(self.value()['dirty_gbp'],2*t['dirty_gbp'])
        c=Curve(self.c.obs,(.5,10),(.03,.04))
        r=portfolio(self.rows,c,c.obs,predefined('parallel',c,10))
        self.assertEqual(r['coverage'],'1/2');self.assertIsNone(r['total'])
    def test_keyrates_and_bumps(self):
        t=self.value(100)
        self.assertLess(t['pnl_gbp'],0)
        self.assertGreater(t['curve_dv01_gbp_per_bp'],0)
        self.assertTrue(math.isclose(sum(t['key_rate_gbp_per_bp'].values()),t['curve_dv01_gbp_per_bp'],rel_tol=2e-6,abs_tol=1e-7))
        self.assertTrue(math.isclose(self.value(h=.1)['curve_dv01_gbp_per_bp'],t['curve_dv01_gbp_per_bp'],rel_tol=1e-6))
        self.assertLess(self.value(1500)['repriced_gbp'],t['repriced_gbp'])
    def test_settlement_pv(self):
        s=day('2022-09-23');p=self.rows[0];sh=predefined('parallel',self.c,100)
        r=position(p,self.c,s,sh)
        listed=inspection(master()[p.isin],s,self.c)
        self.assertAlmostEqual(r['dirty_gbp'],sum(x['pv_per100'] for x in listed)*p.nominal_gbp/100)
        self.assertAlmostEqual(r['valuation_pv_gbp'],r['dirty_gbp']*self.c.df(years(self.c.obs,s)))
        c2=Curve(self.c.obs,self.c.xs,tuple(y+.01 for y in self.c.rates))
        self.assertAlmostEqual(r['repriced_gbp'],position(p,c2,s,sh)['dirty_gbp'])
    def test_bad_inputs(self):
        src=export(self.rows);line=src.splitlines()[1]
        for bad in [src+line,src.replace('467147.77','nan'),src.replace('467147.77','-1'),src.replace('GB00BK5CVX03','INDEX-LINKED'),src+'bad',src.replace('nominal_gbp','bonds')]:
            with self.assertRaises((ValueError,csv.Error)):holdings(bad)
        for nodes,bp in [((2,1),(0,1)),((1,1),(1,2)),((1,2),(1,3000))]:
            with self.assertRaises(ValueError):Shock(nodes,bp)
        with self.assertRaises(ValueError):check_shock(Shock((2,10),(1,2)),self.c)
    def test_curve_time_and_boundary(self):
        self.assertEqual(self.c.df(0),1);self.assertEqual(self.c.zero(.1),self.c.rates[0])
        self.assertEqual(years(day('2024-01-01'),day('2025-01-01')),1)
        with self.assertRaises(ValueError):self.c.df(40.1)
        with self.assertRaises(ValueError):self.c.df(-.1)
    def test_snapshot_versions(self):
        with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,GILT_STATE=tmp):
            obs='2022-09-22'
            with self.assertRaises(ValueError):snapshot(obs)
            for ver in [1,2]:
                obj={'observation':obs,'revision':ver};blob=encode(obj);key=digest(blob)
                atomic(state()/'snapshots'/(key+'.json'),blob);atomic(state()/'index.json',encode({obs:key}))
                if ver==1:old=key
            self.assertEqual(snapshot(obs)[1]['revision'],2);self.assertEqual(snapshot(obs,old)[1]['revision'],1)
            atomic(state()/'snapshots'/(key+'.json'),b'bad')
            with self.assertRaises(ValueError):snapshot(obs)
    def test_valuation_precedes_issue(self):
        b=master()['GB00BM8Z2T38']
        old=Curve(day('2020-01-02'),self.c.xs,self.c.rates)
        with self.assertRaises(ValueError):inspection(b,b.issue,old)
        with self.assertRaises(ValueError):position(Position('future',b.isin,100),old,b.issue,predefined('parallel',old,0))

    def test_historical_repricing_and_holding_sum(self):
        c=self.c
        later=Curve(day('2022-09-27'),c.xs,tuple(v+.001*t for t,v in zip(c.xs,c.rates)))
        sh=historical(c,later)
        frozen=Curve(c.obs,later.xs,later.rates)
        base=portfolio(self.rows,c,c.obs,sh)
        control=portfolio(self.rows,frozen,c.obs,predefined('parallel',frozen,0))
        self.assertAlmostEqual(base['total']['repriced_gbp'],control['total']['dirty_gbp'])
        self.assertAlmostEqual(sum(h['pnl_gbp'] for h in base['holdings']),base['total']['pnl_gbp'])
