"""Snapshot fixed direct Commons categories; no image access."""
import argparse
import json
from pathlib import Path
import time
from urllib.parse import urlencode

from species_commons_selection import CATEGORIES,write
from species_commons_media import get


def snapshot(out):
    out.mkdir()
    for label in CATEGORIES:
        p={"action":"query","generator":"categorymembers","gcmtitle":"Category:"+label,
           "gcmtype":"file","gcmlimit":"50","prop":"imageinfo","iiprop":"mime|extmetadata|size",
           "iiextmetadatafilter":"LicenseShortName|Artist|Credit|ImageDescription|LicenseUrl|AttributionRequired|Restrictions|ObjectName",
           "format":"json","formatversion":"2","maxlag":"5"}
        rows=[];tokens=set()
        for _ in range(50):
            d=json.loads(get("https://commons.wikimedia.org/w/api.php?"+urlencode(p),"commons.wikimedia.org",10*1024**2))
            if "error" in d:raise ValueError("Commons API error")
            rows.extend(d.get("query",{}).get("pages",[]))
            if "continue" not in d:break
            token=d["continue"]
            if set(token)-{"continue","gcmcontinue","iicontinue"}:raise ValueError("Unexpected continuation key")
            marker=json.dumps(token,sort_keys=True)
            if marker in tokens:raise ValueError("Repeated continuation")
            tokens.add(marker);p.update(token);time.sleep(.5)
        else:raise ValueError("Category exceeds snapshot limit")
        if len({r["pageid"] for r in rows})!=len(rows):raise ValueError("Duplicate file IDs")
        write(out/(label.replace(" ","_")+".json"),rows)
        print(label,len(rows),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",required=True,type=Path)
    snapshot(p.parse_args().output)
