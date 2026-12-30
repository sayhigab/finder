"""Historical Naso 15-bank metadata witness. No images or model eligibility."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
import hashlib
import hmac
import json
import math
import os
from pathlib import Path
import random
import secrets
import stat
import time
import urllib.request

from .naso_manifest import NASO
from .provenance import stable_digest

WORMS_URL = "https://www.marinespecies.org/rest/AphiaChildrenByAphiaID/205230?marine_only=true&offset=1"
INAT_URL = ("https://api.inaturalist.org/v1/observations?taxon_id=52453"
            "&quality_grade=research&photo_license=cc-by,cc0&captive=false&per_page=200&order_by=id&order=asc&page=")
LABELS = ("Naso brevirostris","Naso lituratus","Naso unicornis","Naso vlamingii","Naso elegans","other Naso")
SPLITS = ("train","validation","test")
THRESHOLDS = (30,15,20)
SEED, ITERATIONS, RESTARTS = 20261230,100000,3
CUTOFF = date(2024,1,1)
EXPECTED_SNAPSHOT = {
    "observations":1814,"geographic_observations":1490,"capture_proxies":1192,"vertices":493,
    "observer_vertices":259,"cell_vertices":234,"weighted_edges":781,"initial_components":43,
    "initial_largest_component_proxies":994,"accepted_worms_names":21,"conflicting_photo_ids":1,
    "category_proxies":dict(zip(LABELS,(119,315,371,104,129,154))),
}
EXPECTED_WITNESS = {"scope":6,"best_penalty":0,"retained":1085,"cut":107,
    "category_split_support":dict(zip(LABELS,(
        ((42,22,23,10),(30,19,15,12),(39,19,25,8)),
        ((72,36,25,10),(91,44,25,10),(116,57,43,10)),
        ((168,37,28,13),(69,38,25,17),(107,51,41,14)),
        ((39,21,21,10),(25,13,16,10),(32,9,16,6)),
        ((53,21,22,7),(20,15,15,13),(42,21,16,7)),
        ((50,20,23,7),(29,10,12,6),(61,21,39,8)),
    )))}
EXPECTED_RESTARTS=[{"scope":6,"restart":0,"best_penalty":0,"best_retention":1081},
                   {"scope":6,"restart":1,"best_penalty":0,"best_retention":1085}]


def _positive(value):
    return type(value) is int and value>0


def _reported_count(value):
    """A literal nonnegative API integer, not truth or an inferred count."""
    return value if type(value) is int and value >= 0 else None


def _mapping(x):
    return x if isinstance(x,dict) else {}


def _photos(row):
    values=row.get("photos")
    return [p for p in values if isinstance(p,dict)] if isinstance(values,list) else []


def _number(x):
    return type(x) is int or (type(x) is float and math.isfinite(x))


def _unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:
            raise ValueError("Duplicate metadata JSON key")
        result[k]=v
    return result


def _constant(_):
    raise ValueError("Invalid metadata JSON constant")


def load_local_snapshot(path):
    try:
        with Path(path).open(encoding="utf-8") as f:
            return json.load(f,object_pairs_hook=_unique,parse_constant=_constant)
    except (ValueError,UnicodeError,RecursionError):
        raise ValueError("Invalid private metadata snapshot JSON") from None


def _get_public_json(url):
    request=urllib.request.Request(url,headers={"User-Agent":"Finder research metadata audit (public observations; no image downloads)"})
    try:
        with urllib.request.urlopen(request,timeout=40) as response:
            return json.load(response,object_pairs_hook=_unique,parse_constant=_constant)
    except (OSError,ValueError,UnicodeError):
        raise ValueError("Public metadata endpoint unavailable or invalid; no retry performed") from None


def fetch_public_snapshot():
    """Explicit opt-in, bounded queries to official metadata endpoints only."""
    worms=_get_public_json(WORMS_URL)
    pages=[]
    for p in range(1,11):
        a=_get_public_json(INAT_URL+str(p))
        if not isinstance(a,dict) or not isinstance(a.get("results"),list):
            raise ValueError("Unexpected public metadata page structure")
        pages.append(a)
        if len(a["results"])<200:
            break
        if p<10:
            time.sleep(1.25)
    return {"schema_version":1,"worms":worms,"pages":pages}


def _snapshot_records(snapshot):
    if (not isinstance(snapshot,dict) or type(snapshot.get("schema_version")) is not int
            or snapshot["schema_version"]!=1 or not isinstance(snapshot.get("worms"),list)
            or not isinstance(snapshot.get("pages"),list) or not snapshot["pages"]):
        raise ValueError("Expected schema v1 metadata snapshot with worms and pages lists")
    accepted={};issues=Counter()
    for row in snapshot["worms"]:
        if not isinstance(row,dict):
            issues["invalid_worms_record"]+=1;continue
        if row.get("status")!="accepted":continue
        name,aphia=row.get("scientificname"),row.get("AphiaID")
        if not isinstance(name,str) or not name or not _positive(aphia):
            issues["invalid_accepted_worms_record"]+=1;continue
        if name in accepted:issues["duplicate_accepted_worms_name"]+=1
        accepted[name]=aphia
    raw=[];totals=[];lengths=[]
    for page in snapshot["pages"]:
        if not isinstance(page,dict) or not isinstance(page.get("results"),list):
            issues["invalid_page"]+=1;continue
        total=page.get("total_results")
        if type(total) is not int or total<0:issues["invalid_page_total"]+=1
        else:totals.append(total)
        lengths.append(len(page["results"]))
        for row in page["results"]:
            if not isinstance(row,dict):issues["invalid_observation"]+=1
            else:raw.append(row)
    if len(snapshot["pages"])>10:issues["too_many_pages"]+=1
    if any(n!=200 for n in lengths[:-1]) or (lengths and lengths[-1]>200):
        issues["incomplete_or_overfull_page"]+=1
    if not totals or len(set(totals))!=1 or totals[0]!=sum(lengths):
        issues["inconsistent_or_incomplete_total"]+=1
    ids=[r.get("id") for r in raw]
    if any(not _positive(i) for i in ids):issues["invalid_observation_id"]+=1
    elif any(a>=b for a,b in zip(ids,ids[1:])):issues["observation_ids_not_strictly_increasing"]+=1
    expected={name:aphia for aphia,name in NASO.items()}
    return accepted,raw,dict(sorted(issues.items())),{
        "page_lengths":lengths,"page_count":len(snapshot["pages"]),
        "reported_total":totals[0] if totals and len(set(totals))==1 else None,
        "accepted_taxonomy_matches_snapshot":accepted==expected,
        "accepted_names_missing_from_expected":sum(name not in accepted for name in expected),
        "accepted_names_unexpected":sum(name not in expected for name in accepted),
        "accepted_name_id_mismatches":sum(name in accepted and accepted[name]!=i for name,i in expected.items()),
    }


def _category(sp):
    return LABELS.index(sp) if sp in LABELS else 5


@dataclass
class ProxyGraph:
    # Private memory only.
    proxies:list
    representatives:dict
    nodes:list
    node_index:dict
    edges:list
    weights:list
    accepted:dict
    observed:dict
    integrity_errors:dict
    pagination:dict
    filtering_counts:dict


def _roots(n,edges):
    parent=list(range(n))
    def find(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]];i=parent[i]
        return i
    for u,c,_ in edges:
        r,t=find(u),find(c)
        if r!=t:parent[t]=r
    return [find(i) for i in range(n)]


def build_proxy_graph(snapshot):
    accepted,raw,issues,pagination=_snapshot_records(snapshot)
    photo_labels=defaultdict(set)
    for row in raw:
        sp=_mapping(row.get("taxon")).get("name")
        label=sp if isinstance(sp,str) and sp else "unknown"
        for p in _photos(row):
            if _positive(p.get("id")):photo_labels[p["id"]].add(label)
    collisions={k for k,v in photo_labels.items() if len(v)>1}
    rows=[];used=set();representatives={};filtering=Counter()
    for x in raw:
        t=_mapping(x.get("taxon"));sp=t.get("name")
        if (not isinstance(sp,str) or sp not in accepted or t.get("rank")!="species"
                or not _positive(t.get("id")) or t["id"]!=x.get("community_taxon_id")):
            filtering["taxonomy_or_consensus"]+=1;continue
        if x.get("quality_grade")!="research" or x.get("captive") is not False:
            filtering["research_grade_or_captive"]+=1;continue
        if x.get("num_identification_disagreements")!=0 or x.get("identification_disagreements_count") not in (None,0):
            filtering["identification_disagreement"]+=1;continue
        ps=_photos(x)
        if any(_positive(p.get("id")) and p["id"] in collisions for p in ps):
            filtering["cross_label_photo_collision"]+=1;continue
        eligible=[p for p in ps if p.get("license_code") in ("cc-by","cc0") and _positive(p.get("id"))
                  and isinstance(p.get("attribution"),str) and bool(p["attribution"].strip()) and not p.get("hidden")]
        ph={p["id"] for p in eligible}
        if not ph:filtering["no_individually_permissive_photo_metadata"]+=1;continue
        user,day=_mapping(x.get("user")).get("id"),x.get("observed_on")
        if not _positive(user) or not isinstance(day,str):
            filtering["observer_or_date_missing"]+=1;continue
        try:date.fromisoformat(day)
        except ValueError:filtering["invalid_observation_date"]+=1;continue
        if not _positive(x.get("id")):filtering["invalid_observation_id"]+=1;continue
        if ph&used:filtering["same_photo_reused"]+=1;continue
        used.update(ph) # preserve historic ordering before geography
        geo=_mapping(x.get("geojson"));loc=geo.get("coordinates")
        public=(not x.get("obscured") and x.get("geoprivacy") in (None,"open")
                and x.get("taxon_geoprivacy") in (None,"open") and geo.get("type")=="Point"
                and isinstance(loc,list) and len(loc)==2)
        acc=x.get("public_positional_accuracy")
        if acc is None:acc=x.get("positional_accuracy")
        if not public or not _number(acc) or not 0<=acc<=5000:
            filtering["nonpublic_or_missing_or_low_location_accuracy"]+=1;continue
        lon,lat=loc
        if not (_number(lon) and _number(lat) and -180<=lon<=180 and -90<=lat<=90):
            filtering["invalid_public_location"]+=1;continue
        cell=(math.floor((lon+180)/0.25),math.floor((lat+90)/0.25))
        proxy=(sp,user,day,cell);rows.append(proxy)
        if proxy not in representatives:
            p=min(eligible,key=lambda p:p["id"])
            representatives[proxy]={"observation_id":x["id"],"photo_id":p["id"],
                "photo_url":p.get("url") if isinstance(p.get("url"),str) else None,
                "photo_license_code":p["license_code"],"photo_attribution":p["attribution"],
                "community_taxon_matches":t["id"]==x.get("community_taxon_id"),
                "identification_disagreements":_reported_count(x.get("num_identification_disagreements")),
                "num_identification_agreements":_reported_count(x.get("num_identification_agreements"))}
    C=sorted(set(rows))
    nodes=sorted({("u",x[1]) for x in C})+sorted({("c",x[3]) for x in C})
    ni={x:i for i,x in enumerate(nodes)}
    edge=Counter((ni[("u",u)],ni[("c",c)],_category(sp)) for sp,u,d,c in C)
    E=sorted(edge);weights=[edge[e] for e in E]
    roots=_roots(len(nodes),E);comp=Counter()
    for (u,c,j),v in zip(E,weights):comp[roots[u]]+=v
    counts=Counter(_category(sp) for sp,u,d,c in C)
    observed={"observations":len(raw),"geographic_observations":len(rows),"capture_proxies":len(C),
        "vertices":len(nodes),"observer_vertices":sum(x[0]=="u" for x in nodes),
        "cell_vertices":sum(x[0]=="c" for x in nodes),"weighted_edges":len(E),
        "initial_components":len(comp),"initial_largest_component_proxies":max(comp.values(),default=0),
        "accepted_worms_names":len(accepted),"conflicting_photo_ids":len(collisions),
        "category_proxies":{label:counts[j] for j,label in enumerate(LABELS)}}
    filtering["proxy_repeat_removed"]=len(rows)-len(C)
    return ProxyGraph(C,representatives,nodes,ni,E,weights,accepted,observed,issues,pagination,dict(sorted(filtering.items())))


def evaluate_assignment(g,a,*,exclude_train_controls=False):
    if len(a)!=len(g.nodes) or any(type(x) is not int or not 0<=x<15 for x in a):
        raise ValueError("Invalid 15-bank assignment")
    selections=[];cut=0;heldout=0
    for e,v in zip(g.edges,g.weights):
        u,c,j=e
        if a[u]!=a[c]:cut+=v
        elif exclude_train_controls and a[u]//5==0 and j>=4:heldout+=v
        else:selections.append((e,v))
    roots=_roots(len(g.nodes),[e for e,v in selections])
    cells=defaultdict(lambda:[0,set(),set(),set()])
    us,cs,rs=defaultdict(set),defaultdict(set),defaultdict(set)
    test_sites=defaultdict(set)
    for (u,c,j),v in selections:
        s=a[u]//5;r=cells[j,s];r[0]+=v;r[1].add(u);r[2].add(c);r[3].add(roots[u])
        us[u].add(s);cs[c].add(s);rs[roots[u]].add(s)
        if s==2:test_sites[j].add(c)
    support={};all_pass=True
    for j,label in enumerate(LABELS):
        support[label]=[]
        for s in range(3):
            r=cells[j,s];v=[r[0],len(r[1]),len(r[2]),len(r[3])];support[label].append(v)
            if exclude_train_controls and j>=4:
                passes=v[0]==0 if s==0 else v[0]>=10 and min(v[1],v[3])>=5 and v[2]>=2
            else:passes=v[0]>=THRESHOLDS[s] and min(v[1],v[3])>=5 and v[2]>=2
            all_pass=all_pass and passes
    overlaps={"observers":sum(len(x)>1 for x in us.values()),"site_cells":sum(len(x)>1 for x in cs.values()),
              "components":sum(len(x)>1 for x in rs.values())}
    shared=test_sites[1]&test_sites[4]
    challenge={LABELS[j]:sum(v for (u,c,k),v in selections if k==j and a[u]//5==2 and c in shared) for j in (1,4)}
    # Separate post-backbone-release support; original witness assignment untouched.
    recent=[(sp,g.node_index[("u",u)],g.node_index[("c",c)]) for sp,u,d,c in g.proxies
            if date.fromisoformat(d)>=CUTOFF and a[g.node_index[("u",u)]]==a[g.node_index[("c",c)]]
            and a[g.node_index[("u",u)]]//5==2]
    recent_roots=_roots(len(g.nodes),[(u,c,_category(sp)) for sp,u,c in recent])
    post={}
    for label in LABELS:
        rows=[(u,c) for sp,u,c in recent if LABELS[_category(sp)]==label]
        post[label]={"capture_proxies":len(rows),"observers":len({u for u,c in rows}),
                     "site_cells":len({c for u,c in rows}),"components":len({recent_roots[u] for u,c in rows})}
    return {"retained":sum(v for e,v in selections),"cut":cut,"control_assigned_train_excluded":heldout,
            "support_order":["capture_proxies","observers","site_cells","components"],"split_order":list(SPLITS),
            "category_split_support":support,"cross_split_overlap_counts":overlaps,
            "retained_components":len(rs),"all_proxy_support_checks_pass":all_pass and not any(overlaps.values()),
            "lituratus_elegans_test_shared_site_cells":len(shared),"lituratus_elegans_capture_proxies_in_shared_cells":challenge,
            "test_post_backbone_cutoff_support":{"cutoff":"2024-01-01","basis":"observed_on metadata only; not upload date; not independently verified",
                                                 "per_category":post},
            "actual_identity_or_site_independence_verified":False}


def search_banks(g,*,iterations=ITERATIONS,restarts=RESTARTS,seed=SEED,scopes=(6,5,4)):
    rng=random.Random(seed);nodes=g.nodes;n=len(nodes);E=g.edges;weights=g.weights
    if not n or not E:return None,None,[]
    inc=[[] for _ in nodes]
    for (u,c,j),v in zip(E,weights):
        inc[u].append((c,j,int(v)));inc[c].append((u,j,int(v)))
    attempts=[];result=None;assignment=None
    for scope in scopes:
        best=None;bestscore=-1;bestviolation=1e99
        for restart in range(restarts):
            a=[rng.randrange(15) for _ in nodes]
            counts=[[0]*6 for z in range(15)];sums=[[0]*6 for z in range(3)]
            for (u,c,j),v in zip(E,weights):
                if a[u]==a[c]:counts[a[u]][j]+=int(v);sums[a[u]//5][j]+=int(v)
            def pen_bank(k,j,v):return (100 if v==0 else 0) if j<scope else 0
            def pen_split(s,j,v):return 18*max(0,THRESHOLDS[s]-v) if j<scope else 0
            def cost():return sum(pen_bank(k,j,v) for k,row in enumerate(counts) for j,v in enumerate(row))+sum(pen_split(s,j,v) for s,row in enumerate(sums) for j,v in enumerate(row))
            retained=sum(map(sum,counts));pen=cost()
            for it in range(iterations):
                i=rng.randrange(n);old=a[i]
                new=(a[rng.choice(inc[i])[0]] if inc[i] and rng.random()<0.6 else rng.randrange(15))
                if old==new:continue
                losses=[0]*6;gains=[0]*6
                for other,j,v in inc[i]:
                    if a[other]==old:losses[j]+=v
                    elif a[other]==new:gains[j]+=v
                os_,ns=old//5,new//5
                dp=0
                for j in range(6):
                    l,h=losses[j],gains[j]
                    if l:dp+=pen_bank(old,j,counts[old][j]-l)-pen_bank(old,j,counts[old][j])
                    if h:dp+=pen_bank(new,j,counts[new][j]+h)-pen_bank(new,j,counts[new][j])
                    if os_==ns:dp+=pen_split(os_,j,sums[os_][j]-l+h)-pen_split(os_,j,sums[os_][j])
                    else:
                        if l:dp+=pen_split(os_,j,sums[os_][j]-l)-pen_split(os_,j,sums[os_][j])
                        if h:dp+=pen_split(ns,j,sums[ns][j]+h)-pen_split(ns,j,sums[ns][j])
                dr=sum(gains)-sum(losses);delta=dr-dp;temp=12*(1-it/iterations)+0.10
                if delta>=0 or rng.random()<math.exp(delta/temp):
                    a[i]=new;retained+=dr;pen+=dp
                    for j in range(6):
                        counts[old][j]-=losses[j];counts[new][j]+=gains[j];sums[os_][j]-=losses[j];sums[ns][j]+=gains[j]
                    if pen<bestviolation or (pen==bestviolation and retained>bestscore):
                        bestviolation=pen;bestscore=retained;best=a.copy()
            attempts.append({"scope":scope,"restart":restart,"best_penalty":bestviolation if best is not None else None,
                             "best_retention":bestscore if best is not None else None})
            if bestviolation==0 and restart>=1:break
        if best is not None:
            result={"scope":scope,"best_penalty":bestviolation,"best_retention":bestscore};assignment=best
        if bestviolation==0:break
    return result,assignment,attempts


def _verify_search_objective(g,a,result,witness):
    banks=[[0]*6 for _ in range(15)];splits=[[0]*6 for _ in range(3)]
    for (u,c,j),v in zip(g.edges,g.weights):
        if a[u]==a[c]:banks[a[u]][j]+=v;splits[a[u]//5][j]+=v
    scope=result["scope"]
    penalty=sum(100 for bank in banks for j in range(scope) if bank[j]==0)+sum(
        18*max(0,THRESHOLDS[s]-splits[s][j]) for s in range(3) for j in range(scope))
    retained=sum(map(sum,banks))
    return {"recomputed_penalty":penalty,"recomputed_retention":retained,
            "search_objective_matches":penalty==result["best_penalty"] and retained==result["best_retention"]==witness["retained"],
            "category_presence_in_all_15_banks":{label:all(bank[j]>0 for bank in banks) for j,label in enumerate(LABELS)}}


def _compare_witness(result,witness,attempts):
    if not result or not witness:return False
    return (result["scope"]==6 and result["best_penalty"]==0 and witness["retained"]==1085 and witness["cut"]==107
            and all(tuple(tuple(r) for r in witness["category_split_support"][label])==rows
                    for label,rows in EXPECTED_WITNESS["category_split_support"].items()) and attempts==EXPECTED_RESTARTS)


def audit_witness(snapshot,*,allow_snapshot_drift=False):
    g=build_proxy_graph(snapshot)
    differences={k:{"expected":v,"observed":g.observed[k]} for k,v in EXPECTED_SNAPSHOT.items() if g.observed[k]!=v}
    integrity=not g.integrity_errors and g.pagination["accepted_taxonomy_matches_snapshot"]
    matches=integrity and not differences
    result,a,attempts=None,None,[];witness,candidates,objective=None,None,None
    if integrity and (matches or allow_snapshot_drift):
        result,a,attempts=search_banks(g)
        if a is not None:
            witness=evaluate_assignment(g,a);candidates=evaluate_assignment(g,a,exclude_train_controls=True)
            objective=_verify_search_objective(g,a,result,witness)
    objective_ok=bool(objective and objective["search_objective_matches"])
    historical_match=matches and objective_ok and _compare_witness(result,witness,attempts)
    candidate_ok=bool(objective_ok and candidates and candidates["all_proxy_support_checks_pass"])
    return {
        "schema_version":1,"snapshot_sha256":stable_digest(snapshot),"snapshot_integrity_ok":integrity,
        "snapshot_integrity_errors":g.integrity_errors,"pagination":g.pagination,"filtering_counts":g.filtering_counts,
        "expected_historical_aggregate_invariants":EXPECTED_SNAPSHOT,"observed_aggregate_invariants":g.observed,
        "aggregate_differences":differences,"matches_known_snapshot_invariants":matches,
        "original_raw_snapshot_identity_verified":False,"allow_snapshot_drift":allow_snapshot_drift,
        "search_parameters":{"seed":SEED,"iterations_per_restart":ITERATIONS,"max_restarts_per_scope":RESTARTS,
                             "scopes":[6,5,4],"banks":15,"banks_per_split":5},
        "search_performed":bool(attempts),"search_result":result,"restart_summaries":attempts,
        "expected_historical_witness_aggregates":EXPECTED_WITNESS,"expected_historical_restart_summaries":EXPECTED_RESTARTS,
        "historical_witness":witness,"search_objective_verification":objective,
        "candidate_proxy_support_after_control_train_exclusion":candidates,
        "matches_historical_witness_aggregates":historical_match,
        "private_candidate_export_eligible":candidate_ok and (historical_match or allow_snapshot_drift),
        "private_manifest_written":False,"training_authorized":False,"final_plan_locked":False,"scientific_accuracy_measured":False,
        "limitations":[
            "Historic counts and restart/support match are not a byte-identical snapshot; no original digest exists.",
            "Bounded metadata heuristic, not optimal solution, final split or class lock.",
            "Historic witness allowed controls in train only to reproduce original; candidate rows exclude them.",
            "Capture proxies, observers and coarse public cells are not verified individuals, photographers, sites or coortes.",
            "No pixel, modality, actual source/cohort, identity, rights, duplicates, masks or model evidence validated.",
            "Edge cuts are nonrandom; re-audit after visual/source review and before training.",
            "Observed-on cutoff is only prospective pretraining-overlap screening, not confirmed image capture or absence from pretraining.",
        ],
    },g,a


def _outside_private_path(value,output):
    if os.name!="posix":raise ValueError("Private export requires a POSIX owner-only filesystem")
    path=Path(value)
    if not path.is_absolute() or path.is_symlink():raise ValueError("Private export requires an explicit absolute non-symlink path")
    resolved=path.resolve()
    if any((p/".git").exists() for p in resolved.parents):raise ValueError("Private export must be outside repositories")
    if resolved.is_relative_to(Path(output).resolve()):raise ValueError("Private export cannot be inside aggregate output")
    if not resolved.parent.is_dir():raise ValueError("Private export parent must exist")
    info=resolved.parent.stat()
    if info.st_uid!=os.getuid() or stat.S_IMODE(info.st_mode)&0o077:raise ValueError("Private export parent must be owner-only")
    return resolved


def validate_private_paths(manifest,key,output):
    p,k=_outside_private_path(manifest,output),_outside_private_path(key,output)
    if p==k or p.exists():raise ValueError("Private manifest must be new and distinct from the key")
    if k.exists():
        info=k.stat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or stat.S_IMODE(info.st_mode)&0o077 or info.st_size!=32:
            raise ValueError("Existing HMAC key must be a 32-byte owner-only local file")
    return p,k


def _private_open(path):
    return os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)


def _private_key(path):
    if path.exists():
        with os.fdopen(os.open(path,os.O_RDONLY|os.O_NOFOLLOW),"rb") as stream:
            info=os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid() or stat.S_IMODE(info.st_mode)&0o077:
                raise ValueError("Existing HMAC key is not owner-only")
            data=stream.read(33)
            if len(data)!=32:raise ValueError("Existing HMAC key must be exactly 32 bytes")
            return data
    data=secrets.token_bytes(32)
    with os.fdopen(_private_open(path),"wb") as stream:stream.write(data)
    return data


def _token(key,namespace,value):
    return hmac.new(key,json.dumps([namespace,value],separators=(",",":"),ensure_ascii=False).encode(),hashlib.sha256).hexdigest()


def private_candidate_rows(g,a,key):
    for proxy in g.proxies:
        sp,user,d,cell=proxy;photo=g.representatives[proxy]
        ob=a[g.node_index[("u",user)]];cb=a[g.node_index[("c",cell)]];kind=_category(sp)
        split=SPLITS[ob//5] if ob==cb else ""
        reason="group_bridge_conflict" if ob!=cb else "control_assigned_train" if kind>=4 and split=="train" else ""
        agreements=photo["num_identification_agreements"]
        flag="unknown" if agreements is None else "below_two" if agreements<2 else "at_least_two_reported"
        yield {"schema":"naso_field_witness_private_candidate_v1","asset_id":_token(key,"photo",photo["photo_id"]),
            "observation_token":_token(key,"observation",photo["observation_id"]),
            "source_observation_url":"https://www.inaturalist.org/observations/"+str(photo["observation_id"]),
            "community_taxon_matches":photo["community_taxon_matches"],
            "identification_disagreements":photo["identification_disagreements"],
            "num_identification_agreements":agreements,
            "community_agreement_review_flag":flag,
            "community_agreement_below_two_or_unknown":agreements is None or agreements<2,
            "label_provenance":"community_consensus_metadata_not_specialist",
            "observer_proxy_group":_token(key,"observer_proxy",user),"site_cell_proxy_group":_token(key,"site_cell_proxy",cell),
            "event_proxy_group":_token(key,"event_proxy",(user,d,cell)),"capture_proxy_group":_token(key,"capture_proxy",proxy),
            "observer_bank":ob,"cell_bank":cb,"witness_split":split,"proposed_split":split if not reason else "",
            "disposition":"excluded" if reason else "pending_private_review","exclusion_reason":reason,
            "metadata_species_label":sp,"metadata_aphia_id":g.accepted[sp],
            "provisional_role":"target_candidate" if kind<4 else "unseen_elegans" if kind==4 else "other_unseen_naso",
            "observed_on_metadata_post_cutoff":date.fromisoformat(d)>=CUTOFF,
            "photo_id":photo["photo_id"],"photo_url":photo["photo_url"],
            "photo_public_page_candidate":"https://www.inaturalist.org/photos/"+str(photo["photo_id"]),
            "photo_license_code":photo["photo_license_code"],"photo_attribution":photo["photo_attribution"],
            "source_cohort_review":"pending","photographer_review":"pending","modality_review":"pending",
            "label_review":"pending","rights_review":"pending","capture_identity_review":"pending",
            "pixel_duplicate_review":"pending","model_eligible":False}


def write_private_candidate_manifest(g,a,manifest,key,output):
    p,k=validate_private_paths(manifest,key,output);secret=_private_key(k);fd=_private_open(p)
    try:
        with os.fdopen(fd,"w",encoding="utf-8",newline="\n") as stream:
            for row in private_candidate_rows(g,a,secret):stream.write(json.dumps(row,ensure_ascii=False)+"\n")
    except BaseException:
        p.unlink(missing_ok=True)
        raise
