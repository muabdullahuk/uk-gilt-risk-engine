import csv
import json
from datetime import date
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit
from . import ROOT
from .cli import model,inspect
from .conventions import master,day
from .risk import holdings,portfolio,custom_shock,predefined,historical,inspection
from .curves import Curve
from .sources import snapshot
from .persistence import state

def calculate(q):
    obs=q['date'];key,obj=snapshot(obs);c=Curve.read(obj);s=day(q.get('settle') or obs)
    name=q['scenario'];rows=holdings(q['csv']);curve_ids={obs:key}
    if name=='custom':
        sh=custom_shock(q['pairs'])
    elif name=='historical':
        later_key,later=snapshot(q['later'])
        curve_ids[q['later']]=later_key
        sh=historical(c,Curve.read(later))
    else:sh=predefined(name,c,float(q.get('bp',100)))
    out=portfolio(rows,c,s,sh)
    out['shocks']=list(zip(sh.nodes,sh.bp))
    out['curve_snapshots']=curve_ids
    out['inspections']={p.isin:inspect(p.isin,s,c) for p in rows if p.isin not in {e['isin'] for e in out['errors']}}
    out['curve']=dict(**obj,snapshot=key,age_calendar_days=(date.today()-c.obs).days)
    out['interpolated']=[[t/4,100*c.zero(t/4)] for t in range(round(4*c.xs[0]),round(4*c.xs[-1])+1)]
    return out

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def send_data(self,data,kind,status=200):
        self.send_response(status);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(data)
    def json(self,x,status=200):self.send_data(json.dumps(x,default=str,allow_nan=False).encode(),'application/json',status)
    def do_GET(self):
        path=urlsplit(self.path).path
        assets={'/':('web/index.html','text/html; charset=utf-8'),'/app.js':('web/app.js','text/javascript'),'/app.css':('web/app.css','text/css'),
                '/study':('reports/study.json','application/json'),'/validation':('reports/validation.json','application/json'),
                '/support':('data/support.csv','text/csv'),'/sources':('docs/sources.csv','text/csv'),'/sample':('data/barbell.csv','text/plain'),'/manifest':('reports/run.json','application/json')}
        if path not in assets:self.send_error(404);return
        f,mime=assets[path]
        try:self.send_data((ROOT/f).read_bytes(),mime)
        except FileNotFoundError:self.send_error(404)
    def do_POST(self):
        if self.path!='/calculate':self.send_error(404);return
        origin=self.headers.get('Origin')
        if origin and origin not in (f'http://127.0.0.1:{self.server.server_port}',f'http://localhost:{self.server.server_port}'):
            self.send_error(403);return
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=150000:raise ValueError('Request outside size limit')
            if self.headers.get_content_type()!='application/json':raise ValueError('Expected JSON')
            self.json(calculate(json.loads(self.rfile.read(n))))
        except (ValueError,TypeError,KeyError,OSError,csv.Error) as e:self.json({'error':str(e)},400)

def serve(port):
    server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    print(f'Local workstation http://127.0.0.1:{port}',flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
