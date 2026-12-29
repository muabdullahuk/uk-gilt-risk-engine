from datetime import timedelta
from pathlib import Path
import sys
import QuantLib as q
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from gilt.conventions import day,business
cal=q.UnitedKingdom(q.UnitedKingdom.Settlement)
start=day('2019-01-01');end=day('2042-01-01');d=start
while d<end:
    assert business(d)==cal.isBusinessDay(q.Date(d.day,d.month,d.year)),d
    d+=timedelta(days=1)
print(f'{(end-start).days} dates compared with QuantLib 1.40 UK Settlement, 2019–2041 inclusive, zero discrepancies. Future dates remain projections.')
