import hashlib
import json
import os
import tempfile
from pathlib import Path

def digest(data):
    return hashlib.sha256(data).hexdigest()

def encode(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()

def state():
    return Path(os.environ.get('GILT_STATE','state')).resolve()

def atomic(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp=Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            tmp.unlink(missing_ok=True)
            raise
    os.replace(tmp,path)
