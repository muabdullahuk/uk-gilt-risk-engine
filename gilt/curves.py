from bisect import bisect_left
from calendar import isleap
from dataclasses import dataclass
from datetime import date
from math import exp,isfinite
from .conventions import day

def years(a,b):
    """Actual/Actual ISDA year splits, our explicit calendar-to-tenor convention."""
    if b<a:raise ValueError('Negative discount time')
    total=0.
    while a<b:
        end=min(b,date(a.year+1,1,1))
        total+=(end-a).days/(365+isleap(a.year))
        a=end
    return total

def linear(xs,ys,t):
    if t<=xs[0]:return ys[0]
    if t>=xs[-1]:return ys[-1]
    i=bisect_left(xs,t)
    w=(t-xs[i-1])/(xs[i]-xs[i-1])
    return ys[i-1]*(1-w)+ys[i]*w

@dataclass(frozen=True)
class Curve:
    obs: date
    xs: tuple
    rates: tuple
    method: str='linear zero'
    @classmethod
    def read(cls,r,method='linear zero'):
        return cls(day(r['observation']),tuple(t for t,v in r['nodes']),tuple(v/100 for t,v in r['nodes']),method)
    def zero(self,t):
        if not isfinite(t) or t<0 or t>self.xs[-1]:raise ValueError('Outside curve maturity coverage')
        if t<=self.xs[0] or self.method=='linear zero':return linear(self.xs,self.rates,t)
        if self.method!='linear log DF':raise ValueError('Unknown interpolation')
        return linear(self.xs,[x*r for x,r in zip(self.xs,self.rates)],t)/t
    def df(self,t):
        return exp(-t*self.zero(t))
