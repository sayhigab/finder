"""Prepare a fixed local-only subset of the TDWG 1.0.2 example.

Never marks a photo reviewed, accesses remote package media URLs,
or distributes source IDs or images.
"""
import argparse
from collections import Counter
import csv
from decimal import Decimal
from fractions import Fraction
import hashlib
from io import BytesIO
import json
import math
from pathlib import Path, PurePosixPath
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.error import HTTPError, URLError

from PIL import Image, ImageDraw
from finder_audit.camtrap_dp import _inspect_camtrap_dp, BOX

PINNED = {
    "datapackage.json": "f619c8311796a0a26b6d46f911c9a4a8a17bf30e4f97485f6bc4fe91296139ab",
    "deployments.csv": "96084baa2eaac9221780ebd0fc096c23a1317b354931b71be0335280e4bcec7b",
    "media.csv": "910596bb60af429fc955f17401ce98b915e9c8e72e491c1e715f3b51cfc6bbce",
    "observations.csv": "845cfb09da01f3e60139b1c5b31088318ff17b7f4bafcc913bd7cd63f01289ca",
}
BASE = "https://raw.githubusercontent.com/tdwg/camtrap-dp/1.0.2/example/"
MAX_BYTES = 64 * 1024**2
MAX_PIXELS = 40_000_000


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def selection(out):
    package = out / "package"
    for name, digest in PINNED.items():
        if sha((package / name).read_bytes()) != digest:
            raise ValueError("Metadata digest mismatch")
    _, deployments, media, candidates, _ = _inspect_camtrap_dp(package / "datapackage.json")
    local = []
    for key, obs in sorted(candidates.items()):
        m = media[key]
        u = urlsplit(m["filePath"])
        if u.scheme or u.netloc:
            continue
        path = PurePosixPath(m["filePath"])
        if (u.query or u.fragment or len(path.parts) != 2 or path.parts[0] != "media"
                or path.suffix.lower() != ".jpg" or "\\" in m["filePath"]
                or m["filePublic"] != "true" or m["fileMediatype"] != "image/jpeg"):
            raise ValueError("Unexpected local media reference")
        local.append((key, m, obs))
    dep = {m["deploymentID"] for k, m, o in local}
    if (len(candidates) != 20 or len(local) != 10 or len(dep) != 1
            or len({o["eventID"] for k, m, o in local}) != 1):
        raise ValueError("Unexpected fixed candidate support")
    test_dep = next(iter(dep))
    others = sorted(set(deployments) - {test_dep})
    if len(others) != 3:
        raise ValueError("Unexpected deployments")
    splits = {test_dep: "test", **dict(zip(others, ("train", "train", "validation")))}
    return [local[i] for i in (0, 4, 9)], deployments, splits


def box_pixels(obs, size):
    x,y,w,h = (Fraction(Decimal(obs[k])) for k in BOX)
    width,height = size
    if min(x,y) < 0 or min(w,h) <= 0 or x+w > 1 or y+h > 1:
        raise ValueError("Exact normalized box outside bounds")
    return math.floor(x*width),math.floor(y*height),math.ceil((x+w)*width),math.ceil((y+h)*height)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def prepare(out):
    rows, _, splits = selection(out)
    with (out/"splits.csv").open("w",newline="") as f:
        writer=csv.writer(f);writer.writerow(("deploymentID","split"));writer.writerows(sorted(splits.items()))
    root=out/"local";root.mkdir(exist_ok=False)
    outcomes=[]
    for i, (key,m,obs) in enumerate(rows,1):
        name=f"sample-{i}.jpg"
        try:
            url=BASE+quote(m["filePath"],safe="/")
            with build_opener(NoRedirect).open(Request(url,headers={"User-Agent":"Finder research interoperability check"}),timeout=30) as response:
                if response.geturl()!=url:
                    raise ValueError("Unexpected final URL")
                raw=response.read(MAX_BYTES+1)
            if len(raw)>MAX_BYTES:
                raise ValueError("Over byte limit")
            with Image.open(BytesIO(raw)) as im:
                if (im.format!="JPEG" or getattr(im,"n_frames",1)!=1
                        or im.width*im.height>MAX_PIXELS or im.getexif().get(274,1)!=1):
                    raise ValueError("Unsupported image")
                im.load()
                box=box_pixels(obs,im.size)
                thumb=im.convert("RGB");thumb.thumbnail((640,480))
                sx,sy=thumb.width/im.width,thumb.height/im.height
                ImageDraw.Draw(thumb).rectangle((box[0]*sx,box[1]*sy,box[2]*sx,box[3]*sy),outline="yellow",width=3)
                thumb.save(out/f"review-{i}.png")
                crop=im.crop(box);crop.thumbnail((640,480));crop.save(out/f"crop-{i}.png")
            (root/name).write_bytes(raw)
            outcomes.append({"index":i,"state":"review_pending","mediaID":key,"image":name,"sha256":sha(raw)})
        except HTTPError as exc:
            outcomes.append({"index":i,"state":f"http_{exc.code}"})
        except (ValueError, OSError, URLError):
            outcomes.append({"index":i,"state":"decode_or_access_failure"})
    (out/"selection-private.json").write_text(json.dumps(outcomes,indent=2))
    print(json.dumps(dict(Counter(r["state"] for r in outcomes))))


def verify(out, review, run):
    rows, deployments, splits=selection(out)
    by_id={k:(m,o) for k,m,o in rows}
    downloaded={r["mediaID"]:r for r in json.loads((out/"selection-private.json").read_text()) if r["state"]=="review_pending"}
    with review.open(newline="") as f:
        bindings=sorted(csv.DictReader(f),key=lambda r:r["mediaID"])
    with (run/"dataset/manifest.csv").open(newline="") as f:
        actual=list(csv.DictReader(f))
    if not bindings or len(bindings)!=len(actual):
        raise ValueError("Manifest count differs")
    groups,events={},{}
    for binding,record in zip(bindings,actual):
        key=binding["mediaID"];m,obs=by_id[key];source=downloaded[key]
        if binding["image"]!=source["image"]:
            raise ValueError("Unexpected binding")
        raw=(out/"local"/binding["image"]).read_bytes()
        copied=run/"dataset"/record["image"]
        assert sha(raw)==source["sha256"] and copied.read_bytes()==raw
        with Image.open(BytesIO(raw)) as a, Image.open(copied) as b:
            assert a.size==b.size and sha(a.convert("RGB").tobytes())==sha(b.convert("RGB").tobytes())
            assert tuple(int(record[k]) for k in ("x0","y0","x1","y1"))==box_pixels(obs,a.size)
        assert record["label"]==obs["scientificName"] and record["split"]==splits[m["deploymentID"]]
        loc=deployments[m["deploymentID"]]["locationID"]
        assert groups.setdefault(loc,record["group"])==record["group"]
        assert events.setdefault(obs["eventID"],record["sequence"])==record["sequence"]
    assert len(set(groups.values()))==len(groups) and len(set(events.values()))==len(events)
    print(json.dumps({"verified_rows":len(actual),"locations":len(groups),"events":len(events),
                      "splits":dict(Counter(r["split"] for r in actual))}))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",choices=("prepare","verify"))
    p.add_argument("--output",required=True,type=Path)
    p.add_argument("--review",type=Path)
    p.add_argument("--run",type=Path)
    a=p.parse_args()
    if a.stage=="prepare": prepare(a.output)
    else: verify(a.output,a.review,a.run)
