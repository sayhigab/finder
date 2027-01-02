"""Acquisition and private batch checkpoint for the separately frozen v2 pool."""
import argparse
import hashlib
import json
from pathlib import Path

import noaa_presence_acquire as acq
import noaa_presence_checkpoint as checkpoint
import noaa_presence_v2_select as selection

EXPECTED_SELECTION="30887a0aa0315c4c891f108870bdecf2333a2d9b1fa1d4b69fd985951b3ae638"

def rows(root,plan,old_plan):
    raw,_=selection.select(root,plan,old_plan)
    if hashlib.sha256(raw).hexdigest()!=EXPECTED_SELECTION:
        raise ValueError("V2 frozen candidate pool changed")
    return json.loads(raw)["rows"]

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    for command in ("acquire","pack","restore"):
        sp=sub.add_parser(command)
        for name in ("root","plan","old_plan","batch"):sp.add_argument(name,type=Path)
        sp.add_argument("--start",type=int,required=True);sp.add_argument("--stop",type=int,required=True)
        if command=="acquire":
            sp.add_argument("--transport",choices=("urllib","session"),default="urllib");sp.add_argument("--resume",action="store_true")
        else:
            sp.add_argument("archive",type=Path)
            if command=="restore":sp.add_argument("--archive-sha256",required=True)
    a=p.parse_args()
    if not 0<=a.start<a.stop<=358 or a.stop-a.start>64:raise ValueError("Invalid segment")
    selected=rows(a.root,a.plan,a.old_plan)
    if a.command=="acquire":
        result=acq.acquire_rows(a.root,selected,EXPECTED_SELECTION,a.batch,a.start,a.stop,a.resume,a.transport)
    elif a.command=="pack":
        result=checkpoint.pack_rows(a.root,selected,EXPECTED_SELECTION,a.batch,a.start,a.stop,a.archive)
    else:
        result=checkpoint.restore_rows(a.root,selected,EXPECTED_SELECTION,a.archive,a.archive_sha256,a.batch,a.start,a.stop)
    print(json.dumps(result,sort_keys=True))
