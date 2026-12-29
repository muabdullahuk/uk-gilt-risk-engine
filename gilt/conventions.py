import calendar
import csv
import json
import re
from dataclasses import dataclass
from datetime import date, timedelta
from functools import cache
from math import isclose
from . import ROOT

RULES=json.loads((ROOT/'data/conventions.json').read_bytes())
day = date.fromisoformat
HOLIDAYS = frozenset(map(day, (ROOT/'data/holidays.txt').read_text().splitlines()))

def business(d):
    if not 1998 <= d.year <= 2042:
        raise ValueError("Outside reviewed calendar horizon 1998–2042")
    return d.weekday() < 5 and d not in HOLIDAYS

def advance(d, steps):
    direction = 1 if steps >= 0 else -1
    for _ in range(abs(steps)):
        d += timedelta(days=direction)
        while not business(d):
            d += timedelta(days=direction)
    return d

def following(d):
    return d if business(d) else advance(d, 1)

def halfyear(d, direction):
    month = d.year*12 + d.month-1 + 6*direction
    year, m = divmod(month, 12)
    return date(year, m+1, min(d.day, calendar.monthrange(year,m+1)[1]))

def valid_isin(code):
    if not re.fullmatch(r'[A-Z]{2}[A-Z0-9]{9}[0-9]', code):
        return False
    digits = ''.join(str(int(c,36)) for c in code)
    return sum(sum(divmod(int(c)*(2 if i%2 else 1),10)) for i,c in enumerate(reversed(digits)))%10 == 0

@dataclass(frozen=True)
class Bond:
    isin: str
    name: str
    coupon: float  # GBP annual coupon per GBP 100
    issue: date
    first: date
    first_amount: float
    maturity: date
    source: str

@cache
def master():
    out = {}
    with (ROOT/'data/instruments.csv').open() as f:
        for r in csv.DictReader(f):
            if (r['type'],r['currency'],r['frequency'],r['redemption']) != ('conventional','GBP','2','100'):
                raise ValueError('Unsupported instrument type or terms')
            b = Bond(r['isin'],r['name'],float(r['coupon_pct']),day(r['issue']),day(r['first']),float(r['first_amount']),day(r['maturity']),r['source'])
            quasi = halfyear(b.first,-1)
            if not valid_isin(b.isin) or b.isin in out or not quasi <= b.issue < b.first <= b.maturity:
                raise ValueError('Conflicting identity or unverified first period')
            expected = b.coupon/2*(b.first-b.issue).days/(b.first-quasi).days
            if not isclose(expected,b.first_amount,abs_tol=0.0000005):
                raise ValueError('First coupon conflicts with prospectus')
            out[b.isin] = b
    return out


@cache
def exclusion_reasons():
    with (ROOT/'data/support.csv').open() as f:
        return {r['isin']:r['reason'] for r in csv.DictReader(f) if r['status']=='excluded'}
