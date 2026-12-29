import unittest
from gilt.conventions import master,day,business,valid_isin
from gilt.schedules import accrued,eligible,schedule,yield_flows
from gilt.pricing import dirty,solve,from_clean

class Conventions(unittest.TestCase):
    def setUp(self):
        self.b=master()['GB00BM8Z2T38']
    def test_dmo_reopening(self):
        self.assertAlmostEqual(accrued(self.b,day('2022-10-20')),0.220108695652,12)
    def test_record_date(self):
        r=next(x for x in schedule(self.b) if str(x.contractual)=='2025-01-31')
        self.assertEqual(str(r.last_entitled),'2025-01-22')
        for s,n,entitled in [('2025-01-21',174,True),('2025-01-22',175,True),('2025-01-23',-8,False)]:
            self.assertEqual(day(s)<=r.last_entitled,entitled)
            self.assertAlmostEqual(accrued(self.b,day(s)),.5*n/184)
        self.assertEqual(accrued(self.b,day('2025-01-31')),0)
    def test_calendar_final(self):
        b=master()['GB00BK5CVX03']
        r=schedule(b)[-1]
        self.assertEqual(str(r.payment),'2025-06-09')
        self.assertEqual(str(r.last_entitled),'2025-05-29')
        for s in ['2025-05-30','2025-06-10','2019-06-28','2022-09-19','2022-09-24']:
            with self.assertRaises(ValueError):eligible(b,day(s))
        self.assertEqual(yield_flows(b,r.last_entitled)[0][1],100.3125)
    def test_first_coupon_and_leap(self):
        for b in master().values():
            self.assertEqual(accrued(b,b.issue),0)
            self.assertEqual(schedule(b)[0].coupon,b.first_amount)
        self.assertAlmostEqual(accrued(self.b,day('2024-02-29')),29*.5/182)
    def test_dmo_examples(self):
        # 1998 examples page 1. V4 section 1 uses the same ex/actual quasi-period inputs.
        for n,frac,skip,expected in [(33,14/182,0,145.012268),(33,12/182,0,145.047301),(33,11/182,1,141.070132),(32,1,0,141.257676)]:
            flows=[(frac+i,4+100*(i==n)) for i in range(skip,n+1)]
            self.assertAlmostEqual(dirty(flows,.04445),expected,delta=.0000005)
    def test_roundtrip(self):
        b=self.b;s=day('2022-09-22'); flows=yield_flows(b,s)
        for y in [-.02,0,.01,.15]:
            p=dirty(flows,y)
            self.assertAlmostEqual(from_clean(b,s,p-accrued(b,s)),y,11)
            self.assertLess(dirty(flows,y+.0001),p)
        for p in [float('nan'),0,-1]:
            with self.assertRaises(ValueError):solve(flows,p)
        self.assertFalse(valid_isin('GB00BM8Z2T39'))
    def test_dmo_second_bond_and_inverse_matrix(self):
        for coupon,n,frac,skip,y,expected,target,inverse in [
            (4,33,14/182,0,.04445,145.012268,135,.051620635),
            (4,33,12/182,0,.04445,145.047301,135,.051649111),
            (4,33,11/182,1,.04445,141.070132,135,.04871425),
            (4,32,1,0,.04445,141.257676,135,.048856785),
            (3.375,11,16/181,0,.04634,113.315543,108,.057009527),
            (3.375,11,9/181,0,.04634,113.415969,108,.057253361),
            (3.375,11,8/181,1,.04634,110.058738,108,.050413308),
            (3.375,10,1,0,.04634,110.170218,108,.050652248)]:
            flows=[(frac+i,coupon+100*(i==n)) for i in range(skip,n+1)]
            self.assertAlmostEqual(dirty(flows,y),expected,delta=5e-7)
            self.assertAlmostEqual(solve(flows,target),inverse,delta=5e-10)
