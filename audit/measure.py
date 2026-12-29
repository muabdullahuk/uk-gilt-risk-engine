import json
import platform
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from gilt.conventions import master
from gilt.study import ROOT
from gilt.cli import model
from gilt.risk import Position,portfolio,predefined

def main():
    c=model('2022-09-22')
    positions=[Position('CPU audit',i,100000) for i in master()]
    shocks=[predefined('parallel',c,i) for i in range(-100,101)]
    portfolio(positions,c,c.obs,shocks[0])
    t=time.perf_counter()
    for sh in shocks:
        assert portfolio(positions,c,c.obs,sh)['status']=='complete'
    duration=time.perf_counter()-t
    cpu=next(l.split(':',1)[1].strip() for l in Path('/proc/cpuinfo').read_text().splitlines() if l.startswith('model name'))
    result=dict(cpu=cpu,architecture=platform.machine(),python=platform.python_version(),positions=3,scenarios=len(shocks),
                holding_scenario_pairs=len(positions)*len(shocks),wall_seconds=duration,cache='warm parsed curve and schedules, single process',
                scope='Full portfolio, seven key rates, yield solve and valuations per scenario; disk/network excluded')
    (ROOT/'reports/performance.json').write_text(json.dumps(result,indent=2))
    print(result)
if __name__=='__main__':main()
