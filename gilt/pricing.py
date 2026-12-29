"""Yield is a decimal nominal annual rate convertible semiannually."""
import math
from .units import DecimalRate,PricePer100
from .schedules import accrued,yield_flows

def dirty(flows,y:DecimalRate) -> PricePer100:
    if not math.isfinite(y) or y <= -2:
        raise ValueError("Yield must be finite and above -200%")
    try:
        return math.fsum(c*math.exp(-k*math.log1p(y/2)) for k,c in flows)
    except OverflowError:
        return math.inf

def solve(flows,target:PricePer100) -> DecimalRate:
    if not flows or not math.isfinite(target) or target<=0:
        raise ValueError("Positive finite dirty price and future payments required")
    lo,hi = -1.,1.
    while dirty(flows,lo)<target and lo>math.nextafter(-2.,0.):
        lo=max(math.nextafter(-2.,0.),(lo-2)/2)
    while dirty(flows,hi)>target and hi<1e12:
        hi*=2
    if not dirty(flows,lo)>=target>=dirty(flows,hi):
        raise ValueError('Yield outside representable solver bracket')
    for _ in range(220):
        mid=(lo+hi)/2
        p=dirty(flows,mid)
        if abs(p-target)<=max(1e-12,1e-13*target):
            return mid
        if p>target: lo=mid
        else: hi=mid
    raise ValueError('Yield solver failed price tolerance')

def from_clean(b,s,clean):
    if not math.isfinite(clean) or clean<=0:
        raise ValueError('Positive finite clean price required')
    return solve(yield_flows(b,s),clean+accrued(b,s))

def yield_metrics(flows,target,bp=100):
    y=solve(flows,target)
    pv=[(k,c*math.exp(-k*math.log1p(y/2))) for k,c in flows]
    mac=sum(k*p/2 for k,p in pv)/target
    mod=mac/(1+y/2)
    conv=sum(k*(k+1)*p for k,p in pv)/(target*(2+y)**2)
    dy=bp/10000
    return dict(model_yield_decimal=y,macaulay_years=mac,modified_years=mod,convexity_years2=conv,
                yield_dv01_per100=(dirty(flows,y-.0001)-dirty(flows,y+.0001))/2,
                yield_shock_bp=bp,exact_per100=dirty(flows,y+dy)-target,
                duration_per100=-mod*dy*target,duration_convexity_per100=target*(-mod*dy+.5*conv*dy**2))
