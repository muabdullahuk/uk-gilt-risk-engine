import json,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def run(*args,code=0):
    p=subprocess.run([sys.executable,'gilt-risk',*args],cwd=root,capture_output=True,text=True)
    assert p.returncode==code,(args,p.stderr)
    return json.loads(p.stdout) if code==0 else p.stderr
args=['instruments','inspect','GB00BM8Z2T38','--settle','2025-01-22']
r=run(*args,'--yield-pct','3.25')
s=run(*args,'--clean',str(r['yield_clean_per100']))
assert abs(s['yield_decimal']-.0325)<1e-10
run('portfolio','validate','data/barbell.csv')
run('portfolio','value','data/barbell.csv','--curve-date','2022-09-22')
run('portfolio','stress','data/barbell.csv','--trade-date','2022-09-22','--scenario','parallel','--bp','100')
run('portfolio','stress','data/barbell.csv','--scenario','custom','--pairs','[[0.5,-50],[10,0],[40,50]]')
run('portfolio','stress','data/barbell.csv','--scenario','historical','--later','2022-09-27')
run('portfolio','stress','data/barbell.csv','--scenario','steepener')
run('portfolio','stress','data/barbell.csv','--scenario','butterfly')
run('portfolio','stress','data/barbell.csv','--scenario','flattener')
run('portfolio','value','data/barbell.csv','--trade-date','2022-09-22','--settle','2022-09-27',code=2)
run('case-study','reproduce','--manifest','reports/run.json')
print('Passed CLI validate/value, six scenario shapes, clean/yield inversion, trade/settlement conflict and pinned reproduction.')
