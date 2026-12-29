"""Personal-use local import of Bank of England daily government nominal spot estimates."""
import io
import json
import math
import re
import subprocess
import tempfile
import zipfile
from datetime import datetime,timezone
from pathlib import Path
from .persistence import state,digest,encode,atomic
from .conventions import day

URL='https://www.bankofengland.co.uk/-/media/boe/files/statistics/yield-curves/glcnominalddata.zip'
PARSER='boe-halfyear-spot/1'

def parse(raw, dates):
    result={}
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        import openpyxl
        for name in archive.namelist():
            match=re.fullmatch(r'GLC Nominal daily data_(\d{4}) to (\d{4}|present)\.xlsx',name)
            if not match: raise ValueError('Unknown archive member: '+name)
            requested={s for s in dates if int(match[1])<=day(s).year<=int(match[2] if match[2]!='present' else '9999')}
            if not requested: continue
            member=archive.read(name)
            book=openpyxl.load_workbook(io.BytesIO(member),read_only=True,data_only=True)
            sheet='4. spot curve'
            rows=iter(book[sheet].values)
            if next(rows)[1]!='UK nominal spot curve':raise ValueError('Wrong curve family')
            next(rows);next(rows)
            header=next(rows)
            if header[0]!='years:':raise ValueError('Unverified tenor units')
            all_tenors=list(header[1:])
            if all_tenors!=[.5*(i+1) for i in range(len(all_tenors))]:raise ValueError('Grid changed')
            for row in rows:
                if not isinstance(row[0],datetime):continue
                obs=row[0].date().isoformat()
                if obs not in requested:continue
                if obs in result:raise ValueError('Duplicate observation')
                pairs=[(t,v) for t,v in zip(all_tenors,row[1:],strict=True) if v is not None]
                if len(pairs)<2 or any(not isinstance(v,(int,float)) or not math.isfinite(v) or abs(v)>50 for t,v in pairs):
                    raise ValueError('Insufficient or implausible percent nodes')
                if any(b[0]-a[0]!=.5 for a,b in zip(pairs,pairs[1:])):raise ValueError('Internal missing tenor')
                result[obs]=dict(observation=obs,source=URL,member=name,member_sha256=digest(member),sheet=sheet,
                                 parser=PARSER,units='annual continuous percent',nodes=pairs,
                                 missing_tenors=[t for t,v in zip(all_tenors,row[1:]) if v is None])
            book.close()
    if dates-set(result):raise ValueError('Missing observation(s): '+str(sorted(dates-set(result))))
    return result

def refresh(dates,local=None):
    dates=set(dates)
    if not dates:raise ValueError('Specify observation dates')
    for d in dates:day(d)
    if local:raw=Path(local).read_bytes()
    else:
        with tempfile.TemporaryDirectory() as tmp:
            dst=Path(tmp)/'nominal.zip'
            subprocess.run(['curl','--fail','--location','--silent','--show-error','--connect-timeout','12',
                '--max-time','90','--retry','2','--retry-max-time','120','--max-filesize','100000000',URL,'-o',str(dst)],check=True,timeout=220)
            raw=dst.read_bytes()
    try:
        rows=parse(raw,dates)
    except (zipfile.BadZipFile,KeyError,StopIteration,IndexError) as e:
        raise ValueError('Unreadable archive or missing expected worksheet/header') from e
    from fcntl import flock,LOCK_EX
    root=state();root.mkdir(parents=True,exist_ok=True)
    with (root/'import.lock').open('a') as lock:
        flock(lock,LOCK_EX)
        idx=root/'index.json'
        index=json.loads(idx.read_bytes()) if idx.exists() else {}
        sha=digest(raw)
        archive=root/'raw'/f'{sha}.zip'
        if not archive.exists():atomic(archive,raw)
        receipt=dict(archive_sha256=sha,utc=datetime.now(timezone.utc).isoformat(),retrieval='local file' if local else 'HTTPS curl',source=URL)
        ids={}
        for obs,r in rows.items():
            blob=encode(r);key=digest(blob);ids[obs]=key
            atomic(root/'snapshots'/f'{key}.json',blob)
            index[obs]=key
        receipt['snapshots']=ids
        atomic(root/'receipts'/(digest(encode(receipt))+'.json'),encode(receipt))
        atomic(idx,encode(index))
    return ids

def snapshot(obs,key=None):
    try:
        key=key or json.loads((state()/'index.json').read_bytes())[obs]
        if not re.fullmatch('[a-f0-9]{64}',key):raise ValueError('Invalid snapshot identifier')
        blob=(state()/'snapshots'/(key+'.json')).read_bytes()
    except (FileNotFoundError,KeyError) as exc:
        raise ValueError(f'Curve {obs} unavailable. Run data refresh for this date.') from exc
    if digest(blob)!=key:raise ValueError('Snapshot checksum mismatch')
    obj=json.loads(blob)
    if obj['observation']!=obs:raise ValueError('Snapshot date mismatch')
    return key,obj
