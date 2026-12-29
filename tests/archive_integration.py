"""Slow genuine-input integration tests; explicit private archive required."""
import json
import os
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from gilt.sources import refresh,snapshot,parse
from gilt.persistence import state,encode,digest
from gilt.study import ROOT,run
from gilt.curves import Curve
from gilt.risk import Position,position,predefined

def main(archive):
    ds=['2022-09-22','2022-09-27']
    with tempfile.TemporaryDirectory() as tmp,patch.dict(os.environ,GILT_STATE=tmp):
        one=refresh(ds,archive)
        assert one==refresh(ds,archive)
        idx=(state()/'index.json').read_bytes()
        try:refresh(ds+['2022-09-24'],archive)
        except ValueError:pass
        else:raise AssertionError('Missing date accepted')
        assert (state()/'index.json').read_bytes()==idx
        # Mutate parsed input only inside the test. A revision gets a distinct identity.
        raw_parse=parse
        def revision(raw,dates):
            rec=raw_parse(raw,dates)
            t,y=rec[ds[0]]['nodes'][0];rec[ds[0]]['nodes'][0]=(t,y+.001)
            return rec
        with patch('gilt.sources.parse',revision):two=refresh(ds,archive)
        assert two[ds[0]]!=one[ds[0]] and snapshot(ds[0],one[ds[0]])[0]==one[ds[0]]
        assert two[ds[1]]==one[ds[1]]
        print('Passed genuine archive idempotence, failed multi-date import atomicity, revision identity and pinned old snapshot recovery.')
if __name__=='__main__':main(sys.argv[1])
