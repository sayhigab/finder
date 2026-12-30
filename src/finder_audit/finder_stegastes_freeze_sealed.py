#!/usr/bin/env python3
"""OFFLINE ONLY v2 sealed. Freeze separate development and custodian metadata.
No acquisition, no real datasets embedded, no network calls. Not the lost v1."""
import argparse
import collections as C
import datetime as DT
import hashlib
import hmac
import json
import math
import os
from pathlib import Path
import re
import sys
import urllib.parse
from finder_audit.naso_field_views import _root_fd, _private_read
from finder_audit.naso_field_head import NasoFieldError

VERSION = "finder-stegastes-freeze-v2-sealed"
MAX = 32 * 1024 * 1024
JOBS = {
    "recent_target": (49306, None, True),
    "recent_negative": (48313, 49306, True),
    "historical_target": (49306, None, False),
    "historical_negative": (48313, 49306, False),
}
BASE_QUERY = {"quality_grade":"research","photo_license":"cc0,cc-by","captive":"false",
              "per_page":200,"order_by":"id","order":"asc","page":1}
HOST = "inaturalist-open-data.s3.amazonaws.com"

def canonical(x):
    return (json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                       allow_nan=False) + "\n").encode()

def digest(b):
    return hashlib.sha256(b).hexdigest()

def token(key, domain, value):
    return hmac.new(key, canonical([VERSION, domain, value]), hashlib.sha256).hexdigest()

def positive(x):
    return type(x) is int and x > 0

def no_duplicates(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError("duplicate JSON key")
        obj[k] = v
    return obj

def reject_constant(x):
    raise ValueError("invalid numeric constant")

def parse(b):
    return json.loads(b, object_pairs_hook=no_duplicates, parse_constant=reject_constant)

def read_private(fd, name, limit=MAX):
    return _private_read(fd, name, limit, "freeze metadata")

def write_once(fd, name, b):
    raw=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=fd)
    with os.fdopen(raw,"wb") as f:
        f.write(b); f.flush(); os.fsync(f.fileno())
    os.fsync(fd)
    if read_private(fd,name)!=b: raise ValueError("read-back mismatch")

def query_for(job):
    tid, exclude, recent=JOBS[job]
    q={**BASE_QUERY, "taxon_id":tid}
    if exclude is not None:q["without_taxon_id"]=exclude
    if recent:q.update(place_id=6878,d1="2024-01-01")
    else:q["d2"]="2023-12-31"
    return q

def load_inputs(root, key_basename, spec_basename):
    key=read_private(root,key_basename,32)
    if len(key)!=32:raise ValueError("32-byte supplied private key required")
    spec=parse(read_private(root,spec_basename))
    if not isinstance(spec,dict) or set(spec)!={"schema","snapshot_sha256","country_place_ids"} or spec["schema"]!=VERSION:
        raise ValueError("invalid freeze specification")
    pins=spec["snapshot_sha256"]
    if not isinstance(pins,dict) or set(pins)!=set(JOBS) or any(not isinstance(x,str) or not re.fullmatch("[0-9a-f]{64}",x) for x in pins.values()):
        raise ValueError("invalid snapshot pins")
    # Country map must come from an independently vetted public iNat place map;
    # input contains only country names/codes and country-level place IDs.
    countries=spec["country_place_ids"]
    if not isinstance(countries,dict) or countries.get("6878")!="BR" or any(not re.fullmatch("[1-9][0-9]*",k) or not isinstance(v,str) or not re.fullmatch("[A-Z]{2}",v) for k,v in countries.items()):
        raise ValueError("invalid verified country place map")
    snapshots={}
    for job in JOBS:
        b=read_private(root,job+".json")
        if digest(b)!=pins[job]:raise ValueError("snapshot pin mismatch")
        # Envelope is prepared by snapshot custodian, not inferred from response.
        p=parse(b)
        if not isinstance(p,dict) or set(p)!={"query","response"} or p["query"]!=query_for(job):
            raise ValueError("snapshot query mismatch")
        r=p["response"];rows=r["results"];total=r["total_results"]
        if (type(total) is not int or total<0 or r["page"]!=1 or r["per_page"]!=200
            or not isinstance(rows,list) or len(rows)!=min(200,total)
            or (JOBS[job][2] and len(rows)!=total)):
            raise ValueError("incomplete or malformed snapshot")
        ids=[x["id"] for x in rows]
        if any(not positive(x) for x in ids) or any(a>=b for a,b in zip(ids,ids[1:])):
            raise ValueError("bad snapshot identities")
        snapshots[job]=rows
    return key,spec,snapshots

def obs(r):
    u=(r.get("user") or {}).get("id")
    return u if positive(u) else None

def cell(r, strict):
    g=r.get("geojson") or {};xy=g.get("coordinates")
    a=r.get("public_positional_accuracy")
    if a is None:a=r.get("positional_accuracy")
    if (g.get("type")!="Point" or not isinstance(xy,list) or len(xy)!=2
        or any(type(x) not in (int,float) or not math.isfinite(x) for x in xy)
        or not -180<=xy[0]<=180 or not -90<=xy[1]<=90):return None
    if strict and (r.get("obscured") is not False or r.get("geoprivacy") not in (None,"open")
        or r.get("taxon_geoprivacy") not in (None,"open")
        or type(a) not in (int,float) or not 0<=a<=5000):return None
    return (math.floor((xy[0]+180)/.25),math.floor((xy[1]+90)/.25))

def credit(p):
    s=p.get("attribution")
    return " ".join(s.split()).casefold() if isinstance(s,str) and s.strip() else None

def photo_ok(p):
    pid=p.get("id"); u=p.get("url")
    if (not positive(pid) or not isinstance(u,str) or not credit(p)
        or p.get("license_code") not in ("cc-by","cc0") or p.get("hidden") not in (False,None)):return False
    v=urllib.parse.urlsplit(u)
    return (v.scheme=="https" and v.netloc==HOST and not v.query and not v.fragment
            and re.fullmatch(r"/photos/"+str(pid)+r"/(?:square|thumb|small|medium|large|original)\.(?i:jpg|jpeg|png)",v.path) is not None)

def country(r, country_map):
    # Do not guess from lat/lon, observer, prose place_guess, or IP.
    p=r.get("place_ids")
    if not isinstance(p,list):return None
    c={country_map[str(x)] for x in p if str(x) in country_map}
    return next(iter(c)) if len(c)==1 else None

def strict(job,r,collisions,country_map):
    tid,exclude,recent=JOBS[job];t=r.get("taxon") or {};an=t.get("ancestor_ids") or []
    if (t.get("is_active") is not True or not positive(t.get("id"))
        or (tid!=t["id"] and tid not in an)
        or (exclude is not None and (exclude==t["id"] or exclude in an))
        or r.get("community_taxon_id")!=t["id"]
        or t.get("rank") not in ("genus","species","subspecies")
        or not isinstance(t.get("name"),str) or not t["name"].strip()):return None
    if (r.get("quality_grade")!="research" or r.get("captive") is not False
        or type(r.get("num_identification_disagreements")) is not int or r["num_identification_disagreements"]!=0
        or r.get("identification_disagreements_count") not in (None,0)):return None
    u=obs(r);day=r.get("observed_on")
    try:d=DT.date.fromisoformat(day)
    except (TypeError,ValueError):return None
    c=cell(r,True);co=country(r,country_map)
    if not u or c is None or co is None or d.isoformat()!=day:return None
    if recent and (day<"2024-01-01" or co!="BR"):return None
    if not recent and day>"2023-12-31":return None
    photos=r.get("photos") or []
    if any(p.get("id") in collisions for p in photos):return None
    ps=[p for p in photos if photo_ok(p)]
    if not ps:return None
    return (u,day,c),r,ps,co

class SupportBlocked(ValueError):
    def __init__(self, external_support):
        self.external_support=external_support
        super().__init__("external proxy support below floor")

def freeze(key,spec,snapshots):
    owners=C.defaultdict(set); observations=C.defaultdict(set); descriptors=C.defaultdict(set)
    for job,rows in snapshots.items():
        for r in rows:
            observations[r["id"]].add(job)
            for p in r.get("photos") or []:
                if positive(p.get("id")):
                    owners[p["id"]].add(r["id"])
                    descriptors[p["id"]].add(canonical(p))
    collisions={k for k,v in owners.items() if len(v)>1 or len(descriptors[k])>1}
    duplicate_obs={k for k,v in observations.items() if len(v)>1}
    # Reserve *all* recent rows, even those later rejected; incomplete recent
    # snapshot, unknown observer or missing usable coarse cell blocks v2.
    ext=[r for j,rs in snapshots.items() if JOBS[j][2] for r in rs]
    if any(obs(r) is None or cell(r,False) is None for r in ext):
        raise ValueError("unable to reserve complete external proxies")
    ru={obs(r) for r in ext}; rc={cell(r,False) for r in ext}
    rp={x for r in ext for p in r.get("photos") or [] if (x:=credit(p))}
    G={}
    for job,rows in snapshots.items():
        groups=C.defaultdict(list)
        for r in rows:
            v=strict(job,r,collisions,spec["country_place_ids"])
            if v is None or r["id"] in duplicate_obs:continue
            g,_,ps,co=v
            if not JOBS[job][2] and (g[0] in ru or g[2] in rc or any(credit(p) in rp for p in r.get("photos") or [])):continue
            groups[g].append(v)
        G[job]=groups
    # Transitive external components include ALL raw recent rows, even
    # ones excluded from strict support. A mixed component is shared, never
    # two independent samples. Count strict group support per category.
    ep={}
    def ef(x):
        ep.setdefault(x,x)
        while ep[x]!=x:
            ep[x]=ep[ep[x]];x=ep[x]
        return x
    def ej(a,b):
        a,b=ef(a),ef(b)
        if a!=b:ep[a]=b
    for row in ext:
        u=("observer",obs(row));ej(u,("cell",cell(row,False)))
        for p in row.get("photos") or []:
            if credit(p):ej(u,("credit",credit(p)))
    external_roots={}
    for row in ext:
        root=ef(("observer",obs(row)))
        external_roots.setdefault(root,[]).append(row["id"])
    external_component={v:token(key,"external_component",sorted(ids)) for v,ids in external_roots.items()}
    external_group_component={g:external_component[ef(("observer",g[0]))] for j in ("recent_target","recent_negative") for g in G[j]}
    es={};ec={}
    for j in ("recent_target","recent_negative"):
        g=G[j];ec[j]={ef(("observer",x[0])) for x in g}
        es[j]={"event_proxies":len(g),"observer_proxies":len({x[0] for x in g}),
               "site_proxies":len({x[2] for x in g}),"components":len(ec[j])}
    external_support={"by_category":es,"shared_event_proxies":len(set(G["recent_target"])&set(G["recent_negative"])),
       "unique_event_proxies_across_categories":len(set(G["recent_target"])|set(G["recent_negative"])),
       "shared_components":len(ec["recent_target"]&ec["recent_negative"]),
       "components_union":len(ec["recent_target"]|ec["recent_negative"])}
    if any(v["event_proxies"]<20 or v["observer_proxies"]<5 or v["site_proxies"]<2 or v["components"]<5 for v in es.values()):
        raise SupportBlocked(external_support)
    parent={}
    def find(x):
        parent.setdefault(x,x)
        while parent[x]!=x:
            parent[x]=parent[parent[x]];x=parent[x]
        return x
    def join(a,b):
        a,b=find(a),find(b)
        if a!=b:parent[a]=b
    cats=("target","negative")
    for cat in cats:
        for g,rs in G["historical_"+cat].items():
            u=("observer",g[0]);join(u,("cell",g[2]))
            for _,r,ps,co in rs:
                for p in r.get("photos") or []:
                    if credit(p):join(u,("credit",credit(p)))
    comps=C.defaultdict(lambda:[set(),set()])
    for i,cat in enumerate(cats):
        for g in G["historical_"+cat]:comps[find(("observer",g[0]))][i].add(g)
    groups=sorted(comps.values(),key=lambda a:token(key,"component",[sorted(v) for v in a]))
    totals=[len(G["historical_"+c]) for c in cats]
    # Whole-component DP; exactly maximize development aggregate support subject
    # to >=10 calibration and >=20 development each category. No split by label.
    dp={(0,0):()}
    for i,(a,b) in enumerate(groups):
        for (x,y),v in list(dp.items()):
            n=(x+len(a),y+len(b))
            if n[0]<=totals[0]-20 and n[1]<=totals[1]-20:
                w=v+(i,)
                if n not in dp or w<dp[n]:dp[n]=w
    feasible=[(x+y,x,y,v) for (x,y),v in dp.items() if x>=10 and y>=10]
    if not feasible:raise ValueError("historical proxy support below floor")
    _,cx,cy,which=min(feasible);cal=set(which)
    banks=[set(),set()];components={}
    for i,c in enumerate(groups):
        for k in range(2):
            if i not in cal:banks[k].update(c[k])
            for g in c[k]:components[g]=token(key,"component",i)
    # Explicit recomputation of phase overlap, independent of DP counts.
    calbanks=[set(),set()]
    for i,c in enumerate(groups):
        if i in cal:
            for k in range(2):calbanks[k].update(c[k])
    def phase_proxies(bank):
        u={x[0] for v in bank for x in v}; sites={x[2] for v in bank for x in v}
        ev={x for v in bank for x in v}
        cr={credit(p) for k,cat in enumerate(cats) for g in bank[k]
                    for _,r,ps,co in G["historical_"+cat][g] for p in r.get("photos") or [] if credit(p)}
        return u,sites,cr,ev
    bp,cp=phase_proxies(banks),phase_proxies(calbanks)
    ep=(ru,rc,rp,set(G["recent_target"])|set(G["recent_negative"]))
    if any(a&b or a&c or b&c for a,b,c in zip(bp,cp,ep)):
        raise ValueError("phase proxy overlap")
    used=set();selected=[[],[]]
    for k,cat in enumerate(cats):
        for g in sorted(banks[k],key=lambda g:token(key,"selection",[cat,g])):
            if g in used:continue
            if k==0 and len(banks[1]-(used|{g}))<20:continue
            used.add(g);selected[k].append(g)
            if len(selected[k])==20:break
    if any(len(x)!=20 for x in selected):raise ValueError("distinct development group floor")
    def candidate(partition,cat,g,r,p,co,component,job,order):
        return {"partition":partition,"prior_exposure":"unknown_development_only" if partition=="development_only" else "not_attested",
              "label_rank":"genus","label":"stegastes" if cat=="target" else "other_pomacentridae",
              "nominal_source_taxon":r["taxon"]["name"],
              "photo_url":p["url"],"photo_license_code":p["license_code"],
              "attribution":p["attribution"],"source_link":"https://www.inaturalist.org/observations/"+str(r["id"]),
              "observation_hmac":token(key,"observation",r["id"]),
              "photo_hmac":token(key,"photo_id",p["id"]),
              "group_hmac":token(key,"group",g),"observer_proxy_hmac":token(key,"observer",g[0]),
              "site_proxy_hmac":token(key,"site",g[2]),
              "credit_proxy_hmac":token(key,"credit",credit(p)),
              "cohort_proxy_hmac":token(key,"cohort_proxy",[g[0],g[2],g[1][:7]]),
              "component_hmac":component,"observed_on_metadata":g[1],
              "country_metadata":co,"snapshot_sha256":spec["snapshot_sha256"][job],
              "candidate_order":order,"source_identity_verified":False,"rights_review_pending":True,"model_eligible":False}
    out=[]
    for k,cat in enumerate(cats):
        for g in selected[k]:
            rows=[(r,p,co) for _,r,ps,co in G["historical_"+cat][g] for p in ps]
            r,p,co=min(rows,key=lambda x:token(key,"photo",[x[0]["id"],x[1]["id"]]))
            out.append(candidate("development_only",cat,g,r,p,co,components[g],"historical_"+cat,1))
    if len({x["photo_hmac"] for x in out})!=40 or len({x["group_hmac"] for x in out})!=40:raise ValueError("duplicate selected identity")
    # Seal every strict candidate and frozen alternate for each event/label.
    # Never export these records to the development root.
    sealed_rows=[]
    for k,cat in enumerate(cats):
        for phase,job,bank,compmap in (("calibration_reserved","historical_"+cat,calbanks[k],components),
                                       ("external_reserved","recent_"+cat,G["recent_"+cat],external_group_component)):
            for g in sorted(bank,key=lambda g:token(key,"sealed_event_order",[phase,cat,g])):
                rows=[(r,p,co) for _,r,ps,co in G[job][g] for p in ps]
                seen=set()
                for r,p,co in sorted(rows,key=lambda x:token(key,"photo",[x[0]["id"],x[1]["id"]])):
                    if p["id"] in seen:continue
                    seen.add(p["id"])
                    sealed_rows.append(candidate(phase,cat,g,r,p,co,compmap[g],job,len(seen)))
    if {r["photo_hmac"] for r in out}&{r["photo_hmac"] for r in sealed_rows}:raise ValueError("sealed photo leakage")
    # Relation of all reserved/assigned groups is recorded only as HMACs,
    # no URL, attribution, location or raw photographer ID for heldout.
    reservation={"external_observer_hmacs":sorted(token(key,"observer",v) for v in ru),
                 "external_site_hmacs":sorted(token(key,"site",v) for v in rc),
                 "external_credit_hmacs":sorted(token(key,"credit",v) for v in rp),
                 "external_raw_observation_hmacs":sorted({token(key,"observation",r["id"]) for r in ext}),
                 "external_raw_photo_hmacs":sorted({token(key,"photo_id",p["id"]) for r in ext for p in r.get("photos") or [] if positive(p.get("id"))}),
                 "external_raw_dated_group_hmacs":sorted({token(key,"group",(obs(r),r["observed_on"],cell(r,False))) for r in ext if isinstance(r.get("observed_on"),str)}),
                 "external_candidate_group_hmacs":sorted({token(key,"group",g) for cat in cats for g in G["recent_"+cat]}),
                 "historical_components":[{"component_hmac":token(key,"component",i),"partition":"calibration_reserved" if i in cal else "development_only",
                    "group_hmacs":sorted({token(key,"group",g) for rs in c for g in rs})} for i,c in enumerate(groups)]}
    payload={"schema":VERSION,"status":"prospective_metadata_only","usage":"development_only",
      "prior_universe_exposure":"unknown_all_development_only_no_future_test_without_exact_identity",
      "snapshot_sha256":spec["snapshot_sha256"],"spec_sha256":digest(canonical(spec)),
      "key_sha256":digest(key),"counts":{"external":[len(G["recent_"+c]) for c in cats],
          "retained_historical":totals,"development":[len(x) for x in banks],"calibration":[cx,cy],"selected":[20,20]},
      "external_support":external_support,"selection":out,"selection_sha256":digest(canonical(out)),
      "pixels_acquired":False,"model_eligible":False,"true_independence_certified":False,"cross_partition_observer_site_credit_group_proxy_overlap":0,
      "cohort_proxy_definition":"observer/coarse-cell/month; not a verified biological event or campaign"}
    sealed={"schema":VERSION,"usage":"sealed_custodian_only","status":"prospective_metadata_only",
            "snapshot_sha256":spec["snapshot_sha256"],"spec_sha256":payload["spec_sha256"],"key_sha256":payload["key_sha256"],
            "reservation":reservation,"selection":sealed_rows,"selection_sha256":digest(canonical(sealed_rows)),
            "development_selection_sha256":payload["selection_sha256"],"model_eligible":False,"pixels_acquired":False,
            "true_independence_certified":False,"prior_exposure_certified":False,
            "cohort_proxy_definition":payload["cohort_proxy_definition"],"counts":payload["counts"],"external_support":external_support}
    payload["sealed_sha256"]=digest(canonical(sealed))
    return payload,sealed

def verify_bundle(b, expected):
    if digest(b)!=expected:raise ValueError("bundle pin mismatch")
    x=parse(b)
    if x.get("schema")!=VERSION or x.get("usage")!="development_only" or x.get("model_eligible") is not False or x.get("pixels_acquired") is not False or x.get("selection_sha256")!=digest(canonical(x["selection"])) or len(x["selection"])!=40 or any(r.get("partition")!="development_only" or r.get("model_eligible") is not False for r in x["selection"]):
        raise ValueError("invalid bundle")
    return x

def verify_sealed(b, expected, development_selection_sha256):
    if digest(b)!=expected:raise ValueError("sealed pin mismatch")
    x=parse(b)
    if (x.get("schema")!=VERSION or x.get("usage")!="sealed_custodian_only"
        or x.get("development_selection_sha256")!=development_selection_sha256
        or x.get("model_eligible") is not False or x.get("pixels_acquired") is not False
        or x.get("selection_sha256")!=digest(canonical(x["selection"]))
        or any(r.get("partition") not in ("calibration_reserved","external_reserved") or r.get("model_eligible") is not False for r in x["selection"])):
        raise ValueError("invalid sealed bundle")
    return x

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    f=sub.add_parser("freeze");f.add_argument("--private-input",required=True);f.add_argument("--private-output",required=True)
    f.add_argument("--sealed-output",required=True)
    f.add_argument("--key",default="key.bin");f.add_argument("--spec",default="spec.json")
    c=sub.add_parser("verify-copy");c.add_argument("--private-copy",required=True);c.add_argument("--sha256",required=True)
    c=sub.add_parser("verify-sealed-copy");c.add_argument("--sealed-copy",required=True);c.add_argument("--sha256",required=True);c.add_argument("--development-selection-sha256",required=True)
    a=p.parse_args(argv)
    try:
        if a.cmd=="freeze":
            roots=[Path(p) for p in (a.private_input,a.private_output,a.sealed_output)]
            if any(x==y or x in y.parents or y in x.parents for i,x in enumerate(roots) for y in roots[i+1:]):
                raise ValueError("non-nested distinct private roots required")
            with _root_fd(a.private_input) as inp, _root_fd(a.private_output) as out, _root_fd(a.sealed_output) as seal:
                dirs={(os.fstat(fd).st_dev,os.fstat(fd).st_ino) for fd in (inp,out,seal)}
                if len(dirs)!=3:raise ValueError("distinct private roots required")
                key,spec,snapshots=load_inputs(inp,a.key,a.spec)
                payload,sealed=freeze(key,spec,snapshots);b=canonical(payload);sb=canonical(sealed)
                write_once(seal,"sealed-freeze.json",sb)
                verify_sealed(read_private(seal,"sealed-freeze.json"),digest(sb),payload["selection_sha256"])
                write_once(out,"development-freeze.json",b)
                verify_bundle(read_private(out,"development-freeze.json"),digest(b))
                result={"status":"local_readback_only_not_durable_backup","bundle_sha256":digest(b),"sealed_sha256":digest(sb),"selection_sha256":payload["selection_sha256"],"counts":payload["counts"],"external_support":payload["external_support"],"model_eligible":False}
        elif a.cmd=="verify-copy":
            with _root_fd(a.private_copy) as fd:
                x=verify_bundle(read_private(fd,"development-freeze.json"),a.sha256)
            result={"status":"copy_bytes_verified_not_durability_or_permission","bundle_sha256":a.sha256,"sealed_sha256":x["sealed_sha256"],"selection_sha256":x["selection_sha256"],"counts":x["counts"],"external_support":x["external_support"],"model_eligible":False}
        else:
            with _root_fd(a.sealed_copy) as fd:
                x=verify_sealed(read_private(fd,"sealed-freeze.json"),a.sha256,a.development_selection_sha256)
            result={"status":"sealed_copy_bytes_verified_not_durability_or_permission","sealed_sha256":a.sha256,"model_eligible":False}
        print(canonical(result).decode(),end="")
        return 0
    except SupportBlocked as e:
        print(canonical({"status":"blocked_external_support","external_support":e.external_support,"model_eligible":False}).decode(),end="")
        return 2
    except (ValueError,TypeError,KeyError,OSError,NasoFieldError):
        print("Private metadata freeze blocked; no acquisition authorized.",file=sys.stderr)
        return 2

if __name__=="__main__":sys.exit(main())
