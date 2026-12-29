import csv
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from gilt import ROOT
from gilt.conventions import day,master
from gilt.curves import Curve,years
from gilt.risk import inspection,holdings,predefined,position
from gilt.pricing import dirty
from gilt.schedules import accrued,yield_flows
from gilt.sources import snapshot

def write(name,rows):
    with (ROOT/'reports'/name).open('w') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def main():
    r=json.loads((ROOT/'reports/study.json').read_bytes())
    a=Curve.read(snapshot('2022-09-22')[1])
    b=master()['GB00BM8Z2T38'];work=[]
    for ds in ['2025-01-21','2025-01-22','2025-01-23']:
        s=day(ds);row=next(x for x in inspection(b,s) if x['contractual']=='2025-01-31')
        ai=accrued(b,s);p=dirty(yield_flows(b,s),.0325)
        work.append(dict(settlement=ds,last_entitled=row['last_entitled'],entitled=row['entitled'],
            upcoming_coupon_gbp_per100=.5*row['entitled'],ai_per100=ai,hypothetical_yield_pct=3.25,dirty_per100=p,clean_per100=p-ai))
    write('entitlement.csv',work);write('one-bond-schedule.csv',inspection(b,day('2025-01-22')))
    summary=[]
    for scenario,portfolios in r['cases'].items():
        for p in portfolios:
            for h in p['holdings']+[dict(isin='PORTFOLIO',**p['total'])]:
                summary.append(dict(curve_observation=p['as_of'],settlement=p['settlement'],portfolio=p['portfolio'],scenario=scenario,
                    **{k:h[k] for k in ['isin','dirty_gbp','curve_dv01_gbp_per_bp','repriced_gbp','pnl_gbp','pnl_pct','approx_gbp','residual_gbp']},
                    sign_convention='DV01 positive loss for +1bp; P&L shocked minus base'))
    write('risk-attribution.csv',summary)
    class Slope(Curve):
        def zero(self,t):
            if 0<=t<self.xs[0]:
                return self.rates[0]+(t-self.xs[0])*(self.rates[1]-self.rates[0])/(self.xs[1]-self.xs[0])
            return super().zero(t)
    alt=Slope(a.obs,a.xs,a.rates)
    diffs=[]
    for text in r['holdings']:
        for p in holdings(text):
            sh=predefined('parallel',a,0)
            diff=position(p,alt,a.obs,sh)['dirty_gbp']-position(p,a,a.obs,sh)['dirty_gbp']
            diffs.append(dict(isin=p.isin,nominal_gbp=p.nominal_gbp,short_slope_minus_flat_gbp=diff,
                              log_df_minus_linear_zero_gbp=r['alternative_minus_base_gbp'][p.isin]))
    write('model-choices.csv',diffs)
    print(diffs)
if __name__=='__main__':main()
