"""Metadata-only feasibility of a future genus-rank contrast; no images or labels promoted."""
import argparse
from collections import Counter, defaultdict
from datetime import date
import json
import re
import sys
import time
import urllib.parse
import urllib.request

from finder_audit import api_photo_intake as a
from finder_audit import source_photo_registry as r

API="https://api.inaturalist.org/v1/observations"
# Brazil is the approved pilot. Hawaii is a separate same-habitat stress
# stratum for other surgeonfish genera, never a substitute Brazilian test.
CELLS=(("BR","Acanthurus",55382,6878),("BR","Abudefduf",48312,6878),
       ("BR","Stegastes",49306,6878),("BR","Chaetodon",47317,6878),
       ("BR","Pomacanthus",49258,6878),("HI","Acanthurus",55382,11),
       ("HI","Naso",52453,11),("HI","Zebrasoma",49642,11))
GBR_CELLS=(("GBR","Acanthurus",55382,131021),("GBR","Naso",52453,131021),
           ("GBR","Zebrasoma",49642,131021))
START="2024-01-01"
AS_OF="2026-12-31"
MAX_ROWS=600
MAX_PAGE_BYTES=16*1024*1024
BR_TARGET={"Acanthurus bahianus","Acanthurus chirurgus","Acanthurus coeruleus"}


def fetch(cell,page,page_size,order):
    region,genus,taxon,place=cell
    query={"taxon_id":taxon,"place_id":place,"quality_grade":"research","captive":"false",
           "photo_license":"cc-by,cc0","d1":START,"d2":AS_OF,
           "order_by":"id","order":order,"page":page,"per_page":page_size}
    req=urllib.request.Request(API+"?"+urllib.parse.urlencode(query),
                               headers={"User-Agent":"Finder public biodiversity rank metadata preflight"})
    with urllib.request.urlopen(req,timeout=35) as response:
        raw=response.read(MAX_PAGE_BYTES+1)
    if len(raw)>MAX_PAGE_BYTES:
        raise ValueError("API metadata page exceeded fixed bound")
    return json.loads(raw)


def positive(x):
    return type(x) is int and x>0


def permitted(photo):
    dims=photo.get("original_dimensions")
    pid=photo.get("id")
    parts=a.photo_parts(photo.get("url"))
    return (positive(pid) and parts is not None and parts[0]==pid
            and photo.get("license_code") in ("cc-by","cc0") and r.text(photo.get("attribution"))
            and photo.get("hidden") is False and photo.get("flags")==[]
            and isinstance(dims,dict) and positive(dims.get("width")) and positive(dims.get("height"))
            and min(dims["width"],dims["height"])>=400
            and dims["width"]*dims["height"]<=r.h.MAX_IMAGE_PIXELS)


def project(cell,row):
    region,genus,tid,place=cell
    oid=row.get("id")
    if not positive(oid):
        raise ValueError("Invalid observation identity")
    tax=row.get("taxon") or {};name=tax.get("name");uid=(row.get("user") or {}).get("id")
    photos=row.get("photos") or []
    if not isinstance(photos,list) or not all(isinstance(ph,dict) for ph in photos):
        raise ValueError("Missing bounded photo metadata")
    all_photo=tuple(sorted(ph["id"] for ph in photos if positive(ph.get("id"))))
    if len(set(all_photo))!=len(all_photo):
        raise ValueError("Duplicate photo within an observation")
    day=row.get("observed_on")
    photo_ids=tuple(sorted(ph["id"] for ph in photos if permitted(ph)))
    # Store only transient identities and exact diagnostic metadata needed for
    # equality checks and grouping. No author names, coordinates, pixels or URLs.
    accepted=(isinstance(name,str) and re.fullmatch(r"[A-Z][a-z]+ [a-z][a-z-]+",name) is not None
              and name.split()[0]==genus and tax.get("rank")=="species" and tax.get("is_active") is True
              and tid in (tax.get("ancestor_ids") or []) and positive(tax.get("id"))
              and row.get("community_taxon_id")==tax.get("id")
              and row.get("quality_grade")=="research" and row.get("captive") is False
              and (row.get("wild") is None or row.get("wild") is True)
              and type(row.get("num_identification_disagreements")) is int
              and row["num_identification_disagreements"]==0
              and place in (row.get("place_ids") or []) and positive(uid)
              and isinstance(day,str) and a.calendar_day(day)==day and START<=day<=AS_OF
              and (cell[:2]!=("BR","Acanthurus") or name in BR_TARGET))
    # Same taxon ID by at least one current user other than observer is a
    # community corroboration proxy, not expertise/identity verification.
    corroborating_users=set()
    for ident in row.get("identifications") or []:
        aid=(ident.get("user") or {}).get("id")
        if ident.get("current") is True and positive(aid) and aid!=uid and (ident.get("taxon") or {}).get("id")==tax.get("id"):
            corroborating_users.add(aid)
    return (oid, name, uid if positive(uid) else None, day, bool(accepted), all_photo, photo_ids, len(corroborating_users))


def scan(cell, get, page_size, order):
    expected=None; out={}; previous=None
    for page in range(1, MAX_ROWS//page_size+2):
        obj=get(cell,page,page_size,order)
        total,rows=obj.get("total_results"),obj.get("results")
        if (type(total) is not int or total<0 or total>MAX_ROWS or not isinstance(rows,list)
                or len(rows)>page_size or (expected is not None and total!=expected)):
            raise ValueError("Rank metadata population beyond bound or unstable")
        expected=total
        for row in rows:
            item=project(cell,row);oid=item[0]
            if oid in out or previous is not None and ((order=="asc" and oid<=previous) or (order=="desc" and oid>=previous)):
                raise ValueError("Repeated or unordered observation")
            out[oid]=item;previous=oid
        if len(out)==expected:
            return out
        if len(rows)!=page_size or len(out)>expected:
            raise ValueError("Incomplete observed metadata pages")
    raise ValueError("Page budget exceeded")


def match_capacity(groups, quota):
    # One observer may fill at most one slot globally, including between
    # strata. This is a conservative policy, not a proof of biological
    # independence, not a chosen split, and not an assignment publication.
    roster={}
    def augment(slot,seen):
        for observer in sorted(groups[slot[0]]):
            if observer in seen:continue
            seen.add(observer)
            prior=roster.get(observer)
            if prior is None or augment(prior,seen):
                roster[observer]=slot
                return True
        return False
    for label in sorted(groups):
        for k in range(quota):
            augment((label,k),set())
    return len(roster)


def summarize(cells, snapshots):
    # Same photo ID in multiple observation IDs cannot add independent views.
    owners=defaultdict(set);obs_cells=defaultdict(set)
    for label, rows in snapshots.items():
        for oid,name,uid,day,ok,all_photos,photos,corrob in rows.values():
            obs_cells[oid].add(label)
            for pid in all_photos:owners[pid].add(oid)
    repeated={pid for pid,ids in owners.items() if len(ids)>1}
    ambiguous_obs={oid for oid,labels in obs_cells.items() if len(labels)>1}
    groups={}; results={}
    for cell in cells:
        label="/".join(cell[:2]); rows=snapshots[label]
        eligible=[]
        for row in rows.values():
            oid,name,uid,day,ok,all_photos,photos,corrob=row
            if ok and oid not in ambiguous_obs and not set(all_photos)&repeated and photos:
                eligible.append(row)
        observers={x[2] for x in eligible};groups[label]=observers
        results[label]={"nominal_observations":len(rows),
                        "exact_active_species_research_wild_agreed":sum(x[4] for x in rows.values()),
                        "strict_photo_metadata_observations":len(eligible),
                        "strict_photo_metadata_assets":sum(len(x[6]) for x in eligible),
                        "distinct_observers":len(observers),
                        "observer_day_proxies":len({(x[2],x[3]) for x in eligible}),
                        "at_least_one_other_current_matching_identifier":sum(x[7]>0 for x in eligible),
                        "at_least_two_other_current_matching_identifiers":sum(x[7]>=2 for x in eligible),
                        "nominal_species_counts":dict(sorted(Counter(x[1] for x in eligible).items()))}
    strata={}
    for region in sorted({cell[0] for cell in cells}):
        local={label:ids for label,ids in groups.items() if label.startswith(region+"/")}
        strata[region]={"distinct_observers":len(set().union(*local.values())),
                         "cell_count":len(local),
                         "matched_20_of":20*len(local),"matched_20_slots":match_capacity(local,20),
                         "matched_30_of":30*len(local),"matched_30_slots":match_capacity(local,30)}
    return {"schema":"finder-rank-group-metadata-preflight-v1","usage":r.USAGE,
            "query_start":START,"query_end":AS_OF,"cells":results,"strata_separately":strata,
            "repeated_photo_ids_across_observations":len(repeated),
            "observation_ids_in_multiple_cells":len(ambiguous_obs),
            "distinct_observers_across_cells":len(set().union(*groups.values())),
            "cell_quota_20_test_slots":20*len(groups),
            "matched_slots_20_distinct_observer_policy":match_capacity(groups,20),
            "cell_quota_30_calibration_plus_test_slots":30*len(groups),
            "matched_slots_30_distinct_observer_policy":match_capacity(groups,30),
            "metadata_only":True,"photo_pixels_accessed":False,"source_rights_verified":False,
            "taxonomic_expertise_verified":False,"prior_exposure_exclusion_completed":False,
            "event_site_independence_verified":False,"scientific_validation":False,
            "model_eligible":False,"training_performed":False}


def run(verbose=False, cells=CELLS):
    snapshots={}
    def paced(cell,page,size,order):
        # Conservative serial pace; failures remain failures, never zero.
        result=fetch(cell,page,size,order)
        time.sleep(1.1)
        return result
    for cell in cells:
        label="/".join(cell[:2])
        if verbose:
            print("Metadata only:",label,file=sys.stderr,flush=True)
        first=scan(cell,paced,100,"asc")
        second=scan(cell,paced,50,"desc")
        if first!=second:
            raise ValueError("Independent metadata query disagreement")
        snapshots[label]=first
        if verbose:
            print("Reconciled observation count:",len(first),file=sys.stderr,flush=True)
    return summarize(cells,snapshots)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verbose",action="store_true",help="Print only aggregate cell progress to stderr")
    parser.add_argument("--region-set",choices=("initial","gbr"),default="initial",
                        help="Fixed initial BR/HI screen or separate GBR contrast; not a geographic model rule")
    args=parser.parse_args()
    try:
        result=run(args.verbose,CELLS if args.region_set=="initial" else GBR_CELLS)
    except (ValueError,TypeError,KeyError,OSError,urllib.error.URLError,RuntimeError):
        print("Rank metadata feasibility blocked: unstable or invalid public response; no partial counts.",file=sys.stderr)
        sys.exit(2)
    print(json.dumps(result,sort_keys=True,indent=2))
