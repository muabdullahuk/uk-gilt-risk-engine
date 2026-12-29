"""Compare every eligible settlement on the three documented gilt schedules."""
from datetime import timedelta
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from audit.quantlib_check import q,qd
from gilt.conventions import master,business
from gilt.schedules import accrued,yield_flows,schedule
from gilt.pricing import dirty
from gilt import ROOT

def main():
    cal=q.UnitedKingdom(q.UnitedKingdom.Settlement)
    dc=q.ActualActual(q.ActualActual.ISMA)
    result=[]
    for b in master().values():
        sc=q.Schedule(qd(b.issue),qd(b.maturity),q.Period(q.Semiannual),cal,q.Unadjusted,q.Unadjusted,q.DateGeneration.Backward,False)
        bond=q.FixedRateBond(0,100,sc,[b.coupon/100],dc,q.Unadjusted,100,qd(b.issue),cal,q.Period(6,q.Days),cal,q.Unadjusted)
        d=b.issue
        record={'isin':b.isin,'settlements':0,'price_checks':0,'max_price_diff_regular':0.,'max_price_diff_stub':0.,'max_accrued_diff':0.,'failed':0,'examples':[]}
        while d<=schedule(b)[-1].last_entitled:
            if business(d):
                qs=qd(d)
                q.Settings.instance().evaluationDate=qs
                record['settlements']+=1
                error=abs(bond.accruedAmount(qs)-accrued(b,d))
                record['max_accrued_diff']=max(record['max_accrued_diff'],error)
                record['failed']+=int(error>1e-8)
                for y in (-.01,0,.0325,.12):
                    actual=dirty(yield_flows(b,d),y)
                    expected=bond.dirtyPrice(y,dc,q.Compounded,q.Semiannual,qs)
                    diff=abs(actual-expected)
                    stub=d<b.first
                    key='max_price_diff_stub' if stub else 'max_price_diff_regular'
                    record[key]=max(record[key],diff)
                    # Published first cash rounded to 6 decimals, QL uses unrounded nominal coupon.
                    if diff>(5.1e-7 if stub else 1e-8):
                        record['failed']+=1
                        if len(record['examples'])<4:record['examples'].append([str(d),y,actual,expected])
                    record['price_checks']+=1
            d+=timedelta(days=1)
        result.append(record)
    print(json.dumps(result,indent=2))
    return any(row['failed'] for row in result)
if __name__=='__main__':raise SystemExit(main())
