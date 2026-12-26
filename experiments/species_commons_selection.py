"""Lock a metadata-only, author/source-grouped Commons comparison."""
import argparse
from collections import Counter
import hashlib
import html
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlsplit

CATEGORIES = ("Leopardus pardalis","Eira barbara","Procyon cancrivorus",
              "Cuniculus paca","Nasua nasua","Leopardus wiedii",
              "Dasyprocta punctata","Procyon lotor")
SEED = "finder-commons-ranking-v1"
LICENSES = {f"CC {kind} {version}.0": f"/licenses/{kind.lower()}/{version}.0"
            for kind in ("BY","BY-SA") for version in (2,3,4)}
LICENSES["CC0"] = "/publicdomain/zero/1.0"
LICENSES["Public domain"] = "/publicdomain/mark/1.0"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path,data):
    path.write_text(json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n")


def value(e,k):
    return e.get(k,{}).get("value","")


def plain(s):
    return " ".join(html.unescape(re.sub(r"<[^>]+>"," ",s)).split())


def eligible(r, label):
    info=r["imageinfo"][0]; e=info.get("extmetadata",{})
    license=value(e,"LicenseShortName"); url=value(e,"LicenseUrl")
    u=urlsplit(url)
    if (type(r.get("pageid")) is not int or not r.get("title","").startswith("File:")
        or info.get("mime") not in ("image/jpeg","image/png")
        or not all(type(info.get(k)) is int and info[k]>0 for k in ("size","width","height"))
        or info["size"]>20*1024**2 or info["width"]*info["height"]>40_000_000
        or license not in LICENSES or u.scheme not in ("http","https")
        or u.netloc not in ("creativecommons.org","www.creativecommons.org")
        or u.path.rstrip("/")!=LICENSES[license] or u.query or u.fragment
        or not plain(value(e,"Artist")) or not plain(value(e,"Credit"))
        or plain(value(e,"Restrictions")) or "inaturalist" in json.dumps(e).lower()):
        return None
    # High-volume northern-raccoon category: pre-image metadata refinement.
    if label=="Procyon lotor" and not (plain(value(e,"Credit"))=="Own work"
            and "procyon lotor" in plain(value(e,"ImageDescription")).lower()):
        return None
    return {"pageid":r["pageid"],"title":r["title"],"label":label.lower(),
            "artist":plain(value(e,"Artist")),"credit":value(e,"Credit"),
            "license":license,"license_url":url,"description":value(e,"ImageDescription"),
            "width":info["width"],"height":info["height"],"size":info["size"],"mime":info["mime"]}


def canonical(s):
    return unicodedata.normalize("NFKC",s).casefold().strip()


def choose(candidates,review):
    """Explicit allow-list reviewed on metadata, group by creator AND project."""
    parent={}
    def find(x):
        if x not in parent:parent[x]=x
        while parent[x]!=x:
            parent[x]=parent[parent[x]];x=parent[x]
        return x
    def union(a,b):
        a,b=find(a),find(b)
        if a!=b:parent[max(a,b)]=min(a,b)
    byid={str(r["pageid"]):r for r in candidates}
    if len(byid)!=len(candidates):
        raise ValueError("Duplicate eligible file ID across categories")
    if not isinstance(review,dict) or not set(review)<=set(byid):
        raise ValueError("Review references ineligible file")
    for k,groups in review.items():
        if not isinstance(groups,list) or not groups or any(not isinstance(g,str) or not g.strip() for g in groups):
            raise ValueError("Reviewed source groups required")
        r=byid[k]
        a="creator:"+canonical(r["artist"])
        for g in groups:union(a,"review:"+canonical(g))
    rows=[]; seen=set()
    for label in CATEGORIES:
        selected=0
        pool=[byid[k] for k in review if byid[k]["label"]==label.lower()]
        for r in sorted(pool,key=lambda r:hashlib.sha256(f"{SEED}:{label}:{r['pageid']}".encode()).hexdigest()):
            g=find("creator:"+canonical(r["artist"]))
            if g in seen:continue
            seen.add(g);rows.append({**r,"group":g});selected+=1
            if selected==6:break
    return rows


def select(metadata,review_file,out):
    candidates=[];counts={};snapshot={}
    for label in CATEGORIES:
        p=metadata/(label.replace(" ","_")+".json")
        rows=json.loads(p.read_text());snapshot[label]=digest(p)
        valid=[e for r in rows if (e:=eligible(r,label)) is not None]
        candidates.extend(valid);counts[label]={"raw":len(rows),"machine_eligible":len(valid)}
    review=json.loads(review_file.read_text())
    rows=choose(candidates,review)
    for r in candidates:
        k=r["label"]
        counts[next(c for c in CATEGORIES if c.lower()==k)].setdefault("metadata_reviewed_eligible",0)
        if str(r["pageid"]) in review:
            counts[next(c for c in CATEGORIES if c.lower()==k)]["metadata_reviewed_eligible"]+=1
    out.mkdir()
    f=out/"selection.json";write(f,rows)
    summary={"snapshot_sha256":snapshot,"review_sha256":digest(review_file),"selection_sha256":digest(f),
             "counts":counts,"selected":dict(Counter(r["label"] for r in rows)),
             "distinct_groups":len({r["group"] for r in rows})}
    write(out/"summary.json",summary)
    print(json.dumps(summary,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("metadata","review","output"):p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args();select(a.metadata,a.review,a.output)
