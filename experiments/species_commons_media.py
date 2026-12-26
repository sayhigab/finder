"""Fetch only the frozen licensed Commons originals; no image substitutions."""
import argparse
import hashlib
import json
from pathlib import Path
import time
import urllib.error
import urllib.parse
import urllib.request

from species_commons_selection import CATEGORIES,digest,write,eligible
from species_pilot_media import inspect_image

PIN="f9146d0cf3576188f5651df60c12adc1ea8e0362826f0ed72161ffc7ac37e9b2"
UA="Finder-research/0.1 (+https://github.com/sayhigab/finder)"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):
        return None


def get(url,host,limit):
    u=urllib.parse.urlsplit(url)
    if u.scheme!="https" or u.netloc!=host or u.fragment or (host=="upload.wikimedia.org" and not u.path.startswith("/wikipedia/commons/")):
        raise ValueError("Unexpected media host or path")
    op=urllib.request.build_opener(NoRedirect())
    with op.open(urllib.request.Request(url,headers={"User-Agent":UA}),timeout=40) as r:
        raw=r.read(limit+1)
        if len(raw)>limit:raise ValueError("Response too large")
        return raw


def load_selection(path):
    if digest(path)!=PIN:raise ValueError("Selection differs from pre-image lock")
    return json.loads(path.read_text())


def current(rows):
    params={"action":"query","pageids":"|".join(str(r["pageid"]) for r in rows),
        "prop":"imageinfo","iiprop":"url|sha1|size|mime|extmetadata",
        "iiextmetadatafilter":"LicenseShortName|Artist|Credit|ImageDescription|LicenseUrl|AttributionRequired|Restrictions|ObjectName",
        "format":"json","formatversion":"2","maxlag":"5"}
    d=json.loads(get("https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(params),"commons.wikimedia.org",10*1024**2))
    if "error" in d:raise ValueError("Commons metadata error")
    return {r["pageid"]:r for r in d["query"]["pages"]}


def materialize(selection,output):
    rows=load_selection(selection); pages=current(rows)
    output.mkdir();(output/"photos").mkdir()
    records=[]
    for i,row in enumerate(rows,1):
        try:
            page=pages[row["pageid"]]
            q=eligible(page,next(x for x in CATEGORIES if x.lower()==row["label"]))
            if q!={k:v for k,v in row.items() if k!="group"}:
                raise ValueError("Source metadata changed")
            info=page["imageinfo"][0];raw=get(info["url"],"upload.wikimedia.org",min(row["size"],20*1024**2))
            if len(raw)!=row["size"] or hashlib.sha1(raw).hexdigest()!=info["sha1"].lower():
                raise ValueError("Original bytes differ from source")
            path=output/"photos"/f"{i:04d}.jpg";path.write_bytes(raw)
            h=inspect_image(path,row)
            records.append({"hash":h,"source_sha1":info["sha1"]})
            print(i,"verified",flush=True)
        except (urllib.error.HTTPError,urllib.error.URLError,KeyError,ValueError,OSError) as e:
            status=e.code if isinstance(e,urllib.error.HTTPError) else type(e).__name__
            records.append({"hash":None,"failure":str(status)})
            print(i,"unavailable",status,flush=True)
            if status in (429,503):
                records.extend({"hash":None,"failure":"source_rate_limit_or_unavailable"} for _ in rows[i:])
                break
        time.sleep(.5)
    write(output/"hashes.json",{"selection_sha256":PIN,"records":records})


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("selection","output"):p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args();materialize(a.selection,a.output)
