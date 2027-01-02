"""Metadata-only comparison of Brazilian iNat place and EEZ geographic lead."""
import argparse
from collections import Counter
from datetime import date
import hashlib
import json
import math
from pathlib import Path
import urllib.parse
import urllib.request

PLAN = "c90b94cc42516719e745efda5bbdf97da3a842f165de16339280a0121b8aad26"
EEZ = "a2317e6432e05d1bdacbb6eb70af0122f6f1ff734724c0766e8d8da8a6b798c8"
TAXA = {"Acanthurus bahianus":1032318,"Acanthurus chirurgus":121195,"Acanthurus coeruleus":121196}
API = "https://api.inaturalist.org/v1/observations"
BBOX = {"swlng":-55,"swlat":-36,"nelng":-25,"nelat":8}
AS_OF = "2027-01-02"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def positive(x):
    return type(x) is int and x>0


def fetch(tid, filters, order="asc"):
    q = {"taxon_id":tid,"quality_grade":"research","captive":"false",
         "photo_license":"cc-by,cc0","per_page":100,"order_by":"id","order":order,**filters}
    out = {}
    expected = None
    last = None
    for page in range(1, 12):
        req=urllib.request.Request(API+"?"+urllib.parse.urlencode({**q,"page":page}),
                                   headers={"User-Agent":"Finder metadata audit"})
        with urllib.request.urlopen(req,timeout=30) as resp:
            raw=resp.read(20_000_001)
        if len(raw)>20_000_000:
            raise ValueError("Metadata page byte limit")
        data=json.loads(raw)
        n=data.get("total_results")
        rows=data.get("results")
        if (type(n) is not int or not 0<=n<=1000 or not isinstance(rows,list)
            or len(rows)>100 or (expected is not None and expected!=n)):
            raise ValueError("Source count unstable or out of budget")
        expected=n
        for row in rows:
            oid=row.get("id")
            if not positive(oid) or oid in out or (last is not None and ((order=="asc" and oid<=last) or (order=="desc" and oid>=last))):
                raise ValueError("Repeated, missing or unordered observation")
            out[oid]=row
            last=oid
        if len(out)==n:
            return out
        if len(out)>n or len(rows)!=100:
            raise ValueError("Incomplete metadata pages")
    raise ValueError("Source page limit")


def photo_ids(row):
    return {p["id"] for p in row.get("photos",[]) if
            positive(p.get("id")) and p.get("license_code") in ("cc-by","cc0")
            and isinstance(p.get("attribution"),str) and p["attribution"].strip()
            and p.get("hidden") is not True and not p.get("flags")}


def projection(row,name,tid):
    tax=row.get("taxon") or {}
    uid=(row.get("user") or {}).get("id")
    day=row.get("observed_on")
    try:
        calendar = date.fromisoformat(day).isoformat()==day and day<=AS_OF
    except (TypeError,ValueError):
        calendar=False
    ids=photo_ids(row)
    return (tax.get("name")==name and tax.get("id")==tid and tax.get("rank")=="species"
            and tax.get("is_active") is True and row.get("community_taxon_id")==tid
            and row.get("quality_grade")=="research" and row.get("captive") is False
            and type(row.get("num_identification_disagreements")) is int
            and row["num_identification_disagreements"]==0
            and positive(uid) and calendar and bool(ids)),uid,day,ids


def geography(row, polygon):
    from shapely.geometry import Point,box
    # No private_location, private_geojson or location hidden by the observer.
    if (row.get("obscured") is not False or row.get("geoprivacy") not in (None,"open")
        or row.get("taxon_geoprivacy") not in (None,"open")):
        return "privacy_or_unknown"
    geo=row.get("geojson") or {}
    coords=geo.get("coordinates")
    if (geo.get("type")!="Point" or not isinstance(coords,list) or len(coords)!=2
        or not all(type(v) in (int,float) and math.isfinite(v) for v in coords)):
        return "privacy_or_unknown"
    lon,lat=coords
    if not -180<=lon<=180 or not -90<=lat<=90:
        return "privacy_or_unknown"
    if not polygon.covers(Point(lon,lat)):
        return "outside_eez"
    accuracy=row.get("positional_accuracy")
    if type(accuracy) not in (int,float) or not math.isfinite(accuracy) or not 0<accuracy<=100_000:
        return "point_only_or_accuracy_unknown"
    # Deliberately larger than local WGS84 meters per latitude degree
    # and longitudinal scale, bounding the uncertainty footprint.
    dy=1.05*accuracy/110_000
    extreme=abs(lat)+dy
    if extreme>=89:
        return "point_only_or_accuracy_unknown"
    dx=dy/math.cos(math.radians(extreme))
    if not polygon.covers(box(lon-dx,lat-dy,lon+dx,lat+dy)):
        return "uncertainty_crosses_eez"
    return "bounded_inside_eez"


def summary(records, name, tid, polygon, baseline_photos):
    counts=Counter()
    photos=set()
    events=set()
    observers=set()
    recent=set()
    recent_events=set()
    for oid,row in records.items():
        status=geography(row,polygon)
        counts[status]+=1
        accepted,uid,day,ids=projection(row,name,tid)
        if not accepted:
            counts["failed_taxon_or_photo_metadata"]+=1
            continue
        if status!="bounded_inside_eez":
            continue
        delta=ids-baseline_photos
        if not delta:
            counts["all_permissive_photos_already_in_place"]+=1
            continue
        counts["strict_novel_observations"]+=1
        photos.update(delta)
        events.add((uid,day))
        observers.add(uid)
        if day>="2024-01-01":
            counts["strict_novel_observations_recent"]+=1
            recent.update(delta)
            recent_events.add((uid,day))
    return {"geography_counts":dict(counts),"new_permissive_photo_ids":len(photos),
            "new_observer_day_proxies":len(events),"new_observers":len(observers),
            "recent_photo_ids":len(recent),"recent_observer_day_proxies":len(recent_events)}


def run(plan,geo,order="asc"):
    from shapely.geometry import shape
    from shapely.ops import unary_union
    if sha(plan.read_bytes())!=PLAN or sha(geo.read_bytes())!=EEZ:
        raise ValueError("Frozen input changed")
    features=json.loads(geo.read_bytes())["features"]
    if len(features)!=2 or {f["properties"]["mrgid"] for f in features}!={8464,8381}:
        raise ValueError("Unexpected EEZ features")
    polygon=unary_union([shape(f["geometry"]) for f in features])
    if not polygon.is_valid:
        raise ValueError("Invalid EEZ")
    pools={name:(fetch(tid,{"place_id":6878},order),fetch(tid,BBOX,order)) for name,tid in TAXA.items()}
    # Compare against all species' photo IDs in place subset to avoid aliases.
    base_photos={p["id"] for base,_ in pools.values() for row in base.values() for p in row.get("photos",[]) if positive(p.get("id"))}
    result={}
    owners={}
    event_owners={}
    for name,tid in TAXA.items():
        base,boxpool=pools[name]
        more={k:r for k,r in boxpool.items() if k not in base}
        for oid,row in more.items():
            accepted,uid,day,ids=projection(row,name,tid)
            if accepted and geography(row,polygon)=="bounded_inside_eez" and ids-base_photos:
                for pid in ids-base_photos:
                    owners.setdefault(pid,set()).add((name,oid))
                event_owners.setdefault((uid,day),set()).add(name)
        result[name]={"place_observations":len(base),"bbox_observations":len(boxpool),
                      "overlap":len(set(base)&set(boxpool)),"bbox_only":len(more),
                      "place_only":len(set(base)-set(boxpool)),
                      **summary(more,name,tid,polygon,base_photos)}
    return {"schema":"finder-acanthurus-br-eez-metadata-v1","plan_sha256":PLAN,
            "eez_geojson_sha256":EEZ,"source_doi":"10.14284/632",
            "eez_feature_ids":[8464,8381],"species":result,
            "global_novel_photo_ids":len(owners),
            "novel_photo_ids_shared_between_observations":sum(len(x)>1 for x in owners.values()),
            "novel_photo_ids_shared_between_species":sum(len({name for name,_ in x})>1 for x in owners.values()),
            "novel_observer_day_proxies":len(event_owners),
            "novel_observer_day_proxies_shared_species":sum(len(x)>1 for x in event_owners.values()),
            "photo_pixels_accessed":False,"model_eligible":False,
            "independence_certified":False,"scientific_validation":False}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("eez",type=Path)
    p.add_argument("--order",choices=("asc","desc"),default="asc")
    a=p.parse_args()
    print(json.dumps(run(a.plan,a.eez,a.order),sort_keys=True,indent=2,allow_nan=False))
