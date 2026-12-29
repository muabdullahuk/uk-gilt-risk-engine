import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path
from . import ROOT
from .conventions import master,day,business,advance,RULES
from .schedules import accrued,yield_flows
from .pricing import dirty,from_clean
from .curves import Curve
from .sources import refresh,snapshot
from .risk import holdings,portfolio,custom_shock,predefined,inspection,historical
from .study import reproduce

def model(obs):
    return Curve.read(snapshot(obs)[1])

def stress(args,c,other=None):
    if args.scenario=='historical':return historical(c,other)
    if args.scenario=='custom':
        pairs=json.loads(args.pairs)
        return custom_shock(pairs)
    return predefined(args.scenario,c,args.bp)

def inspect(isin,s,c=None,y=None,clean=None):
    if isin not in master():raise ValueError('Unknown or unsupported ISIN')
    b=master()[isin];ai=accrued(b,s)
    out=dict(isin=isin,terms=vars(b),settlement=s,accrued_per100=ai,schedule=inspection(b,s,c))
    if clean is not None:
        y=from_clean(b,s,clean);out['yield_origin']='user-entered clean price'
    if y is not None:
        p=dirty(yield_flows(b,s),y)
        out.update(yield_decimal=y,yield_dirty_per100=p,yield_clean_per100=p-ai)
    return out

def child(p,*names):
    return p.add_subparsers(dest='action',required=True)

def main(argv=None):
    p=argparse.ArgumentParser(prog='gilt-risk')
    groups=p.add_subparsers(dest='group',required=True)
    data=child(groups.add_parser('data')).add_parser('refresh')
    data.add_argument('--dates',nargs='+',default=['2022-09-22','2022-09-27']);data.add_argument('--archive')
    ins=child(groups.add_parser('instruments')).add_parser('inspect')
    ins.add_argument('isin');ins.add_argument('--settle',required=True);ins.add_argument('--curve-date')
    ys=ins.add_mutually_exclusive_group();ys.add_argument('--yield-pct',type=float);ys.add_argument('--clean',type=float)
    port=child(groups.add_parser('portfolio'))
    for name in ['validate','value','stress']:
        a=port.add_parser(name);a.add_argument('file',type=Path)
        if name=='validate':continue
        a.add_argument('--curve-date',default='2022-09-22');a.add_argument('--settle');a.add_argument('--trade-date')
        a.add_argument('--scenario',choices=['parallel','steepener','flattener','butterfly','historical','custom'],default='parallel')
        a.add_argument('--bp',type=float,default=100 if name=='stress' else 0)
        a.add_argument('--later',default='2022-09-27');a.add_argument('--pairs',default='[]')
    study=child(groups.add_parser('case-study')).add_parser('reproduce')
    study.add_argument('--manifest',type=Path,default=ROOT/'reports/run.json')
    groups.add_parser('verify')
    web=groups.add_parser('serve');web.add_argument('--port',type=int,default=8765)
    args=p.parse_args(argv)
    try:
        if args.group=='data':result=refresh(args.dates,args.archive)
        elif args.group=='instruments':
            result=inspect(args.isin,day(args.settle),model(args.curve_date) if args.curve_date else None,
                           args.yield_pct/100 if args.yield_pct is not None else None,args.clean)
        elif args.group=='portfolio':
            if args.file.stat().st_size>128000:raise ValueError('Holdings file too large')
            rows=holdings(args.file.read_text())
            if args.action=='validate':result={'structural_validation':'passed','positions':len(rows)}
            else:
                base_key,record=snapshot(args.curve_date)
                c=Curve.read(record)
                settle=day(args.settle) if args.settle else c.obs
                if args.trade_date:
                    trade=day(args.trade_date)
                    if not business(trade):raise ValueError('Invalid trade date')
                    regular=advance(trade,RULES['regular_settlement_days'])
                    if args.settle and settle!=regular:raise ValueError('Settlement conflicts with regular T+1 trade')
                    settle=regular
                curve_ids={args.curve_date:base_key}
                other=None
                if args.scenario=='historical':
                    other_key,other_record=snapshot(args.later)
                    curve_ids[args.later]=other_key
                    other=Curve.read(other_record)
                shock=stress(args,c,other)
                result=portfolio(rows,c,settle,shock)
                result['curve_snapshots']=curve_ids
                result['scenario']={'name':args.scenario,'tenor_years_and_bp':list(zip(shock.nodes,shock.bp))}
                result['trade_date']=args.trade_date
        elif args.group=='case-study':
            result=reproduce(args.manifest);result={'verified':True,'pins':result['curve_ids'],'match_residuals':result['residuals']}
        elif args.group=='verify':
            return subprocess.call([sys.executable,'-m','unittest','discover','-s','tests','-v'],cwd=ROOT)
        else:
            from .ui import serve
            serve(args.port);return 0
        print(json.dumps(result,default=str,indent=2,allow_nan=False))
        return 2 if isinstance(result,dict) and result.get('status')=='partial' else 0
    except (ValueError,OSError,KeyError,csv.Error,subprocess.SubprocessError) as e:
        print(f'gilt-risk: {e}',file=sys.stderr);return 2
