"""Independent QuantLib schedule, accrual, yield-price and zero-discount checks."""
import csv
import math
from datetime import date
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import QuantLib as q
from gilt.conventions import master,day
from gilt.pricing import dirty
from gilt.schedules import accrued,yield_flows
from gilt.curves import Curve
from gilt.sources import snapshot
from gilt.risk import position,Position,predefined
from gilt import ROOT

def qd(d):return q.Date(d.day,d.month,d.year)
def py(d):return date(d.year(),d.month(),d.dayOfMonth())

def main():
    assert q.__version__=='1.40'
    calendar=q.UnitedKingdom(q.UnitedKingdom.Settlement)
    dc=q.ActualActual(q.ActualActual.ISMA)
    days=q.Period(6,q.Days)
    output=[]
    c=Curve.read(snapshot('2022-09-22')[1])
    for b in master().values():
        schedule=q.Schedule(qd(b.issue),qd(b.maturity),q.Period(q.Semiannual),calendar,q.Unadjusted,q.Unadjusted,q.DateGeneration.Backward,False)
        # Unadjusted contractual cash flows for DMO yield; QL excludes its own ex-date.
        bond=q.FixedRateBond(0,100,schedule,[b.coupon/100],dc,q.Unadjusted,100,qd(b.issue),calendar,days,calendar,q.Unadjusted)
        for settle in ['2022-09-22','2022-09-27','2025-01-21','2025-01-22','2025-01-23','2025-01-31']:
            s=day(settle);qs=qd(s);q.Settings.instance().evaluationDate=qs
            for y in [-.01,.0325]:
                price=bond.dirtyPrice(y,dc,q.Compounded,q.Semiannual,qs)
                own=dirty(yield_flows(b,s),y)
                output.append((b.isin,settle,'dirty at '+str(y),price,own,own-price,1e-8))
            ai=bond.accruedAmount(qs);own=accrued(b,s)
            output.append((b.isin,settle,'accrued',ai,own,own-ai,1e-8))
        # QL interpolation, actual/actual ISDA and discount-factor implementation.
        axis=q.ActualActual(q.ActualActual.ISDA);interp=q.LinearInterpolation(c.xs,c.rates)
        pv=0.
        for f in bond.cashflows():
            contract=f.date();pay=calendar.adjust(contract,q.Following)
            if qd(c.obs)>calendar.advance(pay,-7,q.Days):continue
            t=axis.yearFraction(qd(c.obs),pay)
            rate=interp(max(c.xs[0],t))
            pv+=f.amount()*q.InterestRate(rate,axis,q.Continuous,q.Annual).discountFactor(t)
        own=position(Position('benchmark',b.isin,100),c,c.obs,predefined('parallel',c,0))['dirty_per100']
        output.append((b.isin,str(c.obs),'spot curve PV',pv,own,own-pv,1e-8))
    with (ROOT/'reports/quantlib.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['isin','settlement','quantity_per100','quantlib','engine','difference','absolute_tolerance']);w.writerows(output)
    failed=[r for r in output if abs(r[-2])>r[-1]]
    print(len(output),'comparisons;',len(failed),'failures; max abs',max(abs(r[-2]) for r in output));print(failed[:5])
    return bool(failed)
if __name__=='__main__':raise SystemExit(main())
