from dataclasses import dataclass
from datetime import date
from functools import cache
from .conventions import business, following, advance, halfyear, RULES

@dataclass(frozen=True)
class Payment:
    start: date
    quasi_start: date
    contractual: date
    payment: date
    last_entitled: date
    coupon: float
    principal: float

@cache
def schedule(b):
    rows = []
    due = b.first
    while due <= b.maturity:
        prev = halfyear(due,-1)
        pay = following(due)
        rows.append(Payment(max(prev,b.issue),prev,due,pay,advance(pay,-RULES['record_days']),
                            b.first_amount if due==b.first else b.coupon/2,
                            100. if due==b.maturity else 0.))
        due = halfyear(due,1)
    if rows[-1].contractual != b.maturity:
        raise ValueError('Maturity outside coupon cycle')
    return tuple(rows)

def eligible(b,s):
    rows = schedule(b)
    if not business(s) or not b.issue <= s <= rows[-1].last_entitled:
        raise ValueError(f'{b.isin}: settlement outside eligible business days, including final ex period')
    return rows

def accrued(b,s):
    rows = eligible(b,s)
    r = next(row for row in rows if row.contractual>s)
    elapsed = (s-r.start).days if s<=r.last_entitled else (s-r.contractual).days
    return b.coupon/2*elapsed/(r.contractual-r.quasi_start).days

def yield_flows(b,s):
    rows = [r for r in eligible(b,s) if r.contractual>s]
    first = rows[0]
    fraction = (first.contractual-s).days/(first.contractual-first.quasi_start).days
    return [(fraction+i,r.coupon+r.principal) for i,r in enumerate(rows) if s<=r.last_entitled]
