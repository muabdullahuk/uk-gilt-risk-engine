import csv
import io
import json
import math
import re
import subprocess
import platform
from . import ROOT
from .conventions import master
from .curves import Curve,linear
from .risk import Position,portfolio,predefined,historical,position,inspection,export,Shock,scenarios
from .sources import snapshot
from .persistence import encode,digest

def filehash(path):return digest(path.read_bytes())

def run(design,pins=None):
    d=design
    ka,ra=snapshot(d['base'],(pins or {}).get(d['base']))
    kb,rb=snapshot(d['later'],(pins or {}).get(d['later']))
    a,b=Curve.read(ra),Curve.read(rb)
    base=predefined('parallel',a,0)
    ids=('GB00BK5CVX03','GB00BM8Z2T38','GB00BJQWYH73')
    short,medium,long=[position(Position('unit',i,100),a,a.obs,base) for i in ids]
    v,k='dirty_gbp','curve_dv01_gbp_per_bp'
    target=d['intermediate_nominal']/100
    det=short[v]*long[k]-long[v]*short[k]
    weights=[target*(medium[v]*long[k]-long[v]*medium[k])/det,target*(short[v]*medium[k]-short[k]*medium[v])/det]
    if min(weights)<=0:raise ValueError('Positive match infeasible')
    bullet=[Position('Intermediate',ids[1],target*100)]
    barbell=[Position('Barbell',i,round(w*100,2)) for i,w in zip(ids[::2],weights)]
    per=[portfolio(rows,a,a.obs,base)['total'] for rows in (bullet,barbell)]
    residuals={key:per[1][key]-per[0][key] for key in (v,k)}
    if abs(residuals[v])>d['value_tolerance_gbp'] or abs(residuals[k])>d['dv01_tolerance_gbp_per_bp']:
        raise ValueError('Predeclared matching tolerance failed')
    shocks={name:predefined(name,a) for name in ('parallel','steepener','flattener','butterfly')}
    shocks['parallel_1bp']=predefined('parallel',a,1)
    keys=scenarios(a)
    shocks[d['scenario']]=Shock(keys,tuple(linear(d['tenors_years'],d['moves_bp'],t) for t in keys))
    shocks['historical']=historical(a,b)
    results={name:[portfolio(rows,a,a.obs,sh) for rows in (bullet,barbell)] for name,sh in shocks.items()}
    cash=[]
    for rows in (bullet,barbell):
        for p in rows:
            for row in inspection(master()[p.isin],a.obs,a):
                if row['entitled']:
                    cash.append(dict(portfolio=p.portfolio_id,isin=p.isin,**row,
                                     coupon_gbp=row['coupon']*p.nominal_gbp/100,principal_gbp=row['principal']*p.nominal_gbp/100,
                                     pv_gbp=row['pv_per100']*p.nominal_gbp/100))
    alt=Curve.read(ra,'linear log DF')
    interp={p.isin:position(p,alt,a.obs,base)[v]-position(p,a,a.obs,base)[v] for p in bullet+barbell}
    stability={str(h):[portfolio(rows,a,a.obs,base,h)['total'][k] for rows in (bullet,barbell)] for h in (.1,.5,1.,2.)}
    return dict(curve_ids={d['base']:ka,d['later']:kb},holdings=[export(r) for r in (bullet,barbell)],residuals=residuals,
                cases=results,cashflows=cash,alternative_minus_base_gbp=interp,dv01_by_bump=stability)

def persist(result):
    folder=ROOT/'reports'
    (folder/'study.json').write_bytes(encode(result))
    names=['intermediate.csv','barbell.csv']
    for n,h in zip(names,result['holdings']):(ROOT/'data'/n).write_text(h)
    with (folder/'cashflows.csv').open('w') as f:
        w=csv.DictWriter(f,fieldnames=result['cashflows'][0]);w.writeheader();w.writerows(result['cashflows'])
    inputs=[*sorted((ROOT/'gilt').glob('*.py')),*sorted((ROOT/'data').glob('*')),ROOT/'requirements.txt']
    manifest=dict(engine_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
                  python_version=platform.python_version(),files={str(p.relative_to(ROOT)):filehash(p) for p in inputs},pins=result['curve_ids'],
                  output_sha256=digest(encode(result)),design='data/design.json')
    (folder/'run.json').write_bytes(encode(manifest))

def reproduce(path):
    m=json.loads(path.read_bytes())
    if not isinstance(m,dict) or m.get('design')!='data/design.json':
        raise ValueError('Invalid study design reference')
    files=m.get('files')
    required={str(p.relative_to(ROOT)) for folder,pattern in [('gilt','*.py'),('data','*')]
              for p in (ROOT/folder).glob(pattern) if p.is_file()}
    required.add('requirements.txt')
    if not isinstance(files,dict) or set(files)!=required:
        raise ValueError('Manifest must fingerprint every engine module and study input')
    for name,expected in files.items():
        if filehash(ROOT/name)!=expected:raise ValueError(f'Pinned file mismatch: {name}')
    design=json.loads((ROOT/m['design']).read_bytes())
    pins=m.get('pins')
    if (not isinstance(pins,dict) or set(pins)!={design['base'],design['later']} or
        any(not isinstance(v,str) or not re.fullmatch('[0-9a-f]{64}',v) for v in pins.values())):
        raise ValueError('Both dated curve fingerprints are required')
    commit=m.get('engine_commit')
    if not isinstance(commit,str) or not re.fullmatch('[0-9a-f]{40}',commit):
        raise ValueError('Missing or invalid engine commit')
    if (ROOT/'.git').exists():
        tree=subprocess.run(['git','ls-tree','-r','--name-only',commit,'--',*sorted(files)],
                            cwd=ROOT,capture_output=True,text=True)
        if tree.returncode or set(tree.stdout.splitlines())!=required:
            raise ValueError('Pinned Git revision or required tracked inputs unavailable')
        diff=subprocess.run(['git','diff','--quiet',commit,'--',*sorted(files)],cwd=ROOT)
        if diff.returncode:raise ValueError('Working inputs differ from the pinned Git revision')
    result=run(design,pins)
    if digest(encode(result))!=m.get('output_sha256'):raise ValueError('Run output checksum changed; compare environment and inputs')
    if path.resolve()==(ROOT/'reports/run.json').resolve() and filehash(ROOT/'reports/study.json')!=m['output_sha256']:
        raise ValueError('Packaged study output differs from manifest')
    return result
