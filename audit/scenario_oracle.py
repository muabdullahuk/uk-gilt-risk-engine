"""Full repricing independent of gilt.risk, using QuantLib dates and NumPy interpolation."""
import json
import sys
from pathlib import Path
import numpy as np
import QuantLib as q
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from gilt import ROOT
from gilt.conventions import master
from gilt.curves import Curve
from gilt.risk import Position,position,Shock,predefined,historical
from gilt.sources import snapshot

DATES=['2021-12-02','2022-09-22','2022-09-27','2024-02-29','2025-01-22','2025-01-23']
def qdate(d):return q.Date(d.day,d.month,d.year)
def main():
    cal=q.UnitedKingdom(q.UnitedKingdom.Settlement)
    clock=q.ActualActual(q.ActualActual.ISDA)
    curves={d:Curve.read(snapshot(d)[1]) for d in DATES}
    n=0; worst=0.; worst_base=0.
    for key,c in curves.items():
        ref=qdate(c.obs)
        for b in master().values():
            dates=q.Schedule(qdate(b.issue),qdate(b.maturity),q.Period(q.Semiannual),cal,q.Unadjusted,q.Unadjusted,q.DateGeneration.Backward,False)
            for lag in [0,1,5]:
                settle=cal.advance(ref,lag,q.Days)
                s=c.obs.fromisoformat(settle.ISO())
                eligible=[]
                for i,d in enumerate(list(dates)[1:]):
                    pay=cal.adjust(d,q.Following)
                    if settle<=cal.advance(pay,-7,q.Days):
                        cash=(b.first_amount if i==0 else b.coupon/2)+(100 if d==dates[-1] else 0)
                        eligible.append((clock.yearFraction(ref,pay),cash))
                x,cf=np.array(eligible).T
                ts=clock.yearFraction(ref,settle)
                def value(nodes,moves):
                    def df(t):
                        z=np.interp(t,c.xs,c.rates)+np.interp(t,nodes,moves)/10000
                        return np.exp(-t*z)
                    return float(np.sum(cf*df(x))/df(ts))*1000
                base=value([c.xs[0],c.xs[-1]],[0,0])
                shocks=[predefined('parallel',c,bp) for bp in [-150,-1,0,1,100,1500]]
                shocks.extend(predefined(name,c) for name in ['steepener','flattener','butterfly'])
                shocks.append(Shock((c.xs[0],3.25,11.75,c.xs[-1]),(-13,25,-62,125)))
                if key=='2022-09-22':shocks.append(historical(c,curves['2022-09-27']))
                for sh in shocks:
                    exact=value(sh.nodes,sh.bp)
                    result=position(Position('Independent audit',b.isin,100000),c,s,sh)
                    worst_base=max(worst_base,abs(base-result['dirty_gbp']))
                    worst=max(worst,abs(exact-base-result['pnl_gbp']))
                    assert abs(base-result['dirty_gbp'])<1e-7 and abs(exact-base-result['pnl_gbp'])<1e-7
                    n+=1
    print(json.dumps(dict(holding_scenario_cases=n,max_base_difference_gbp=worst_base,max_pnl_difference_gbp=worst,
                          abs_tolerance_gbp=1e-7,nominal_gbp=100000,source_dates=DATES,settlement_lags_business_days=[0,1,5]),indent=2))
if __name__=='__main__':main()
