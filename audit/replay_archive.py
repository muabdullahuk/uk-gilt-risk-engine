"""Rebuild the pinned case from a private verification ZIP, in temporary state."""
import argparse
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from gilt.persistence import digest
from gilt.sources import refresh
from gilt.study import reproduce


def checked(bundle, member, limit):
    if bundle.getinfo(member).file_size > limit:
        raise ValueError("Archive member exceeds its expected size limit")
    return bundle.read(member)


def verify(path, state):
    manifest = ROOT / "reports/run.json"
    pins = json.loads(manifest.read_bytes())["pins"]
    sha = json.loads((ROOT / "reports/download-receipt.json").read_bytes())["archive_sha256"]
    with ZipFile(path) as bundle:
        if len(set(bundle.namelist())) != len(bundle.namelist()):
            raise ValueError("Duplicate member name")
        index = json.loads(checked(bundle, "state/index.json", 1000000))
        raw = checked(bundle, f"state/raw/{sha}.zip", 100000000)
        if digest(raw) != sha:
            raise ValueError("Provider archive differs from the reference release")
        for date, key in pins.items():
            snapshot = checked(bundle, f"state/snapshots/{key}.json", 1000000)
            if index.get(date) != key or digest(snapshot) != key:
                raise ValueError(f"Verification snapshot mismatch for {date}")
    source = state / "source.zip"
    source.write_bytes(raw)
    if refresh(pins, source) != pins:
        raise ValueError("Rebuilt curves differ from saved snapshots")
    result = reproduce(manifest)
    first, second = result["cases"]["steepener"]
    difference = first["total"]["pnl_gbp"] - second["total"]["pnl_gbp"]
    print(json.dumps(dict(verified=True, dates=sorted(pins),
                          steepener_difference_gbp=round(difference, 2)), indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        os.environ["GILT_STATE"] = folder
        verify(args.archive, Path(folder))
