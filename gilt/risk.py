"""All stress results are frozen-valuation-date, hypothetical model changes."""
import csv
import io
import math
import sys
from dataclasses import dataclass
from .units import NominalGBP,BasisPoints
from .conventions import master,exclusion_reasons,RULES
from .curves import linear,years
from .schedules import eligible,accrued,yield_flows
from .pricing import yield_metrics

KEYS=tuple(map(float,RULES['risk_nodes_years']))
@dataclass(frozen=True)
class Position:
    portfolio_id:str
    isin:str
    nominal_gbp:NominalGBP

def holdings(text):
    if len(text.encode())>128000:raise ValueError('CSV exceeds 128 KB')
    reader=csv.DictReader(io.StringIO(text.removeprefix('\ufeff')),strict=True)
    if reader.fieldnames!=['portfolio_id','isin','nominal_gbp']:raise ValueError('Expected portfolio_id,isin,nominal_gbp')
    out=[];seen=set()
    for r in reader:
        if None in r or any(v is None for v in r.values()):raise ValueError('Malformed CSV row')
        p=Position(r['portfolio_id'].strip(),r['isin'].strip(),float(r['nominal_gbp']))
        if not p.portfolio_id:raise ValueError('Portfolio ID required')
        if p.isin not in master():raise ValueError(p.isin+': '+exclusion_reasons().get(p.isin,'Unknown or unsupported ISIN'))
        if not math.isfinite(p.nominal_gbp) or not 0<p.nominal_gbp<=1e14:raise ValueError('Nominal must be positive, finite and ≤ £100 trillion')
        if p.nominal_gbp/100 < sys.float_info.min:raise ValueError('Nominal is too small for reliable per-£100 valuation')
        if p.isin in seen or (out and out[0].portfolio_id!=p.portfolio_id):raise ValueError('One portfolio per file, one row per ISIN')
        seen.add(p.isin);out.append(p)
    if not out:raise ValueError('Empty portfolio')
    return out

def export(rows):
    f=io.StringIO();w=csv.writer(f,lineterminator='\n');w.writerow(['portfolio_id','isin','nominal_gbp'])
    for p in rows:w.writerow([p.portfolio_id,p.isin,p.nominal_gbp])
    return f.getvalue()

@dataclass(frozen=True)
class Shock:
    nodes:tuple
    bp:tuple[BasisPoints,...]
    def __post_init__(self):
        if len(self.nodes)!=len(self.bp) or not self.nodes:raise ValueError('Supply tenor/bp pairs')
        if any(not math.isfinite(t) or t<=0 for t in self.nodes) or any(a>=b for a,b in zip(self.nodes,self.nodes[1:])):
            raise ValueError('Tenors must be positive, unique and increasing')
        if any(not math.isfinite(b) or abs(b)>2000 for b in self.bp):raise ValueError('Shocks must be within ±2000 bp')
    def move(self,t):return linear(self.nodes,self.bp,t)

def custom_shock(pairs):
    if not isinstance(pairs,list) or not pairs:
        raise ValueError('Custom shock requires a list of [tenor, bp] pairs')
    if any(not isinstance(pair,list) or len(pair)!=2 or
           any(type(value) not in (float,int) for value in pair) for pair in pairs):
        raise ValueError('Each shock pair must contain two numbers')
    try:
        return Shock(tuple(float(t) for t,v in pairs),tuple(float(v) for t,v in pairs))
    except OverflowError as e:
        raise ValueError('Shock magnitude exceeds numerical limits') from e

def scenarios(curve):
    keys=tuple(x for x in KEYS if curve.xs[0]<=x<=curve.xs[-1])
    return tuple(sorted(set((curve.xs[0],*keys,curve.xs[-1]))))

def predefined(name,curve,bp=100):
    nodes=scenarios(curve)
    if name=='parallel':return Shock(nodes,(bp,)*len(nodes))
    shape={'steepener':[-50,0,50],'flattener':[50,0,-50],'butterfly':[35,-50,35]}[name]
    return Shock(nodes,tuple(linear((2,10,20),shape,t) for t in nodes))

def historical(a,b):
    common=tuple(sorted(set(a.xs)&set(b.xs)))
    if len(common)<2 or common[0]!=a.xs[0] or common[-1]!=a.xs[-1]:raise ValueError('Historical grid does not cover base curve')
    return Shock(common,tuple((b.zero(t)-a.zero(t))*10000 for t in common))

def check_shock(shock,curve):
    if shock.nodes[0]!=curve.xs[0] or shock.nodes[-1]!=curve.xs[-1]:
        raise ValueError('Shock must include both published curve endpoints')

def inspection(b,settle,curve=None):
    if curve and (curve.obs<b.issue or settle<curve.obs):raise ValueError('Valuation before issue or settlement before valuation')
    result=[]
    for row in eligible(b,settle):
        entitled=settle<=row.last_entitled
        record={k:(v.isoformat() if hasattr(v,'isoformat') else v) for k,v in vars(row).items()}
        record.update(entitled=entitled,rule='settlement ≤ last_entitled',settlement_df_ratio=None,pv_per100=None if entitled else 0.)
        if curve and entitled:
            ratio=curve.df(years(curve.obs,row.payment))/curve.df(years(curve.obs,settle))
            record.update(settlement_df_ratio=ratio,pv_per100=(row.coupon+row.principal)*ratio)
        result.append(record)
    return result

def position(p,curve,s,shock,bump=1.):
    check_shock(shock,curve)
    if not 0<bump<=10:raise ValueError('DV01 bump must be in (0,10] bp')
    b=master()[p.isin]
    if curve.obs<b.issue:raise ValueError('Valuation precedes original issue date')
    rows=eligible(b,s)
    ts=years(curve.obs,s)
    df_s=curve.df(ts)
    scale=p.nominal_gbp/100
    payments=[]
    for r in rows:
        if s<=r.last_entitled:
            t=years(curve.obs,r.payment)
            payments.append((t,(r.coupon+r.principal)*scale*curve.df(t)/df_s))
    base=math.fsum(v for t,v in payments)
    def pnl(move):
        # expm1 avoids subtracting two nearly equal position values.
        at_settle=ts*move(ts)
        return math.fsum(v*math.expm1((at_settle-t*move(t))/10000) for t,v in payments)
    def dv01(shape):
        return (pnl(lambda t:-bump*shape(t))-pnl(lambda t:bump*shape(t)))/(2*bump)
    keys=scenarios(curve)
    kr={}
    for i,x in enumerate(keys):
        hat=tuple(float(i==j) for j in range(len(keys)))
        kr[x]=dv01(lambda t:linear(keys,hat,t))
    parallel=dv01(lambda t:1)
    exact=pnl(shock.move)
    approx=-sum(v*shock.move(t) for t,v in kr.items())
    ai=accrued(b,s)*scale
    ym=yield_metrics(yield_flows(b,s),base/scale,shock.bp[0] if len(set(shock.bp))==1 else 100)
    maturity=years(s,b.maturity)
    return dict(isin=p.isin,nominal_gbp=p.nominal_gbp,dirty_gbp=base,valuation_pv_gbp=base*df_s,
                clean_gbp=base-ai,accrued_gbp=ai,dirty_per100=base/scale,observed_price=None,
                maturity_years=maturity,bucket='≤5 years' if maturity<=5 else '5–15 years' if maturity<=15 else '>15 years',
                curve_dv01_gbp_per_bp=parallel,key_rate_gbp_per_bp=kr,key_sum_residual=sum(kr.values())-parallel,
                repriced_gbp=base+exact,pnl_gbp=exact,pnl_pct=100*exact/base,approx_gbp=approx,
                residual_gbp=exact-approx,yield_dv01_gbp_per_bp=ym['yield_dv01_per100']*scale,yield_metrics=ym)

def portfolio(rows,c,s,shock,bump=1):
    good=[];errors=[]
    for p in rows:
        try:good.append(position(p,c,s,shock,bump))
        except ValueError as e:errors.append(dict(isin=p.isin,reason=str(e)))
    out=dict(portfolio=rows[0].portfolio_id,as_of=str(c.obs),settlement=str(s),position_model='hypothetical new buyer',
             status='partial' if errors else 'complete',coverage=f'{len(good)}/{len(rows)}',errors=errors,holdings=good,total=None)
    if errors:return out
    total={k:math.fsum(r[k] for r in good) for k in ('dirty_gbp','clean_gbp','accrued_gbp','nominal_gbp','valuation_pv_gbp','yield_dv01_gbp_per_bp','curve_dv01_gbp_per_bp','repriced_gbp','pnl_gbp','approx_gbp','residual_gbp')}
    total['key_rate_gbp_per_bp']={x:sum(r['key_rate_gbp_per_bp'][x] for r in good) for x in scenarios(c)}
    total['pnl_pct']=100*total['pnl_gbp']/total['dirty_gbp']
    for r in good:r['value_weight_pct']=100*r['dirty_gbp']/total['dirty_gbp']
    for field in ('macaulay_years','modified_years','convexity_years2'):
        total['value_weighted_'+field]=sum(r['value_weight_pct']/100*r['yield_metrics'][field] for r in good)
    for field in ('exact_per100','duration_per100','duration_convexity_per100'):
        total['scalar_yield_'+field.replace('per100','gbp')]=sum(r['nominal_gbp']/100*r['yield_metrics'][field] for r in good)
    total['bucket_dv01']={k:sum(r['curve_dv01_gbp_per_bp'] for r in good if r['bucket']==k) for k in dict.fromkeys(r['bucket'] for r in good)}
    out['total']=total
    return out
