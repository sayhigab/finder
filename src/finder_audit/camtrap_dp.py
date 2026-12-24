"""Limited local metadata preflight for pinned TDWG and GBIF Camtrap DP profiles.

No external filePath or schema URL is dereferenced. No coordinates, names,
raw identifiers, timestamps or media paths are returned in the report.
This is not a full Frictionless data-package validator or image importer.
"""
import csv
from collections import Counter, defaultdict
from datetime import datetime
import hashlib
from io import StringIO
import json
from pathlib import Path, PurePosixPath, PureWindowsPath

from .split_components import summarize_components
from .normalized_box import BOX, STATES, normalized_box

VERSION = "1.0.2"
PROFILE_ROOT = f"https://raw.githubusercontent.com/tdwg/camtrap-dp/{VERSION}/"
GBIF_PROFILE = "https://rs.gbif.org/data-packages/camtrap-dp/1.0/profile/camtrap-dp-profile.json"
GBIF_SCHEMA_ROOT = "rs.gbif.org/data-packages/camtrap-dp/1.0/table-schemas/"
MAX_BYTES = 64 * 1024 * 1024
MAX_ROWS = 500_000
SPLITS = ("train", "validation", "test")
TABLES = ("deployments", "media", "observations")
REQUIRED = {
    "deployments": {"deploymentID", "deploymentStart", "deploymentEnd"},
    "media": {"mediaID", "deploymentID", "timestamp", "filePath", "filePublic", "fileMediatype"},
    "observations": {"observationID", "deploymentID", "eventStart", "eventEnd",
                     "observationLevel", "observationType"},
    "splits": {"deploymentID", "split"},
}
OPTIONAL = {"deployments": {"locationID", "cameraID"},
            "media": set(),
            "observations": {"mediaID", "eventID", "scientificName", *BOX},
            "splits": set()}


def _read(path):
    with Path(path).open("rb") as handle:
        raw = handle.read(MAX_BYTES+1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Camtrap DP metadata resource exceeds 64 MiB limit")
    return raw


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _resource_path(root, value):
    if not isinstance(value, str) or not value or "\\" in value or ":" in value:
        raise ValueError("Camtrap DP resources must be local relative CSV paths")
    posix, windows = PurePosixPath(value), PureWindowsPath(value)
    if posix.is_absolute() or windows.is_absolute() or windows.drive or ".." in posix.parts:
        raise ValueError("Camtrap DP resource path must remain inside package")
    path = (root / value).resolve()
    if not path.is_relative_to(root) or path.suffix.lower() != ".csv" or not path.is_file():
        raise ValueError("Camtrap DP resource must be an existing local CSV inside package")
    return path


def _rows(raw, table, missing_values=("",)):
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    fields = reader.fieldnames or []
    if len(fields) != len(set(fields)) or not REQUIRED[table].issubset(fields):
        raise ValueError(f"{table}: missing required or duplicate columns")
    keys = REQUIRED[table] | OPTIONAL[table]
    for index, row in enumerate(reader, 1):
        if index > MAX_ROWS:
            raise ValueError(f"{table}: more than {MAX_ROWS} rows")
        if None in row or any(v is None for v in row.values()):
            raise ValueError(f"{table}: malformed CSV row {index}")
        values = {k: row.get(k, "").strip() for k in keys}
        # Respect the pinned profile's missing tokens; do not treat identifiers
        # such as "NA" as a shared camera in TDWG (GBIF only declares blank).
        yield {k: ("" if v in missing_values else v) for k, v in values.items()}


def _unique(rows, key, name):
    result = {}
    for row in rows:
        value = row[key]
        if not value or value in result:
            raise ValueError(f"{name}: missing or duplicate primary key")
        result[value] = row
    return result


def _date(value, table):
    try:
        d = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if d.utcoffset() is None or "T" not in value:
            raise ValueError
        return d
    except (ValueError, OverflowError):
        raise ValueError(f"{table}: invalid timestamp or missing timezone") from None


def _box(row):
    state,_=normalized_box(row)
    return state if state in ("missing","partial","valid") else "invalid"


def _split_plan(raw, deployments, media, observations):
    plan = _unique(_rows(raw, "splits"), "deploymentID", "splits")
    if set(plan) != set(deployments) or any(r["split"] not in SPLITS for r in plan.values()):
        raise ValueError("Split plan must assign every deployment exactly once to train, validation or test")
    location, camera, paths, events = (defaultdict(set) for _ in range(4))
    counts = {s: {"deployments": 0, "media": 0, "images": 0,
                   "deployments_without_location_id": 0, "deployments_without_camera_id": 0}
              for s in SPLITS}
    for key, d in deployments.items():
        split = plan[key]["split"]
        counts[split]["deployments"] += 1
        for field, index, missing in (
                ("locationID", location, "deployments_without_location_id"),
                ("cameraID", camera, "deployments_without_camera_id")):
            if d[field]:
                index[d[field]].add(split)
            else:
                counts[split][missing] += 1
    for m in media.values():
        split = plan[m["deploymentID"]]["split"]
        counts[split]["media"] += 1
        counts[split]["images"] += m["fileMediatype"].startswith("image/")
        paths[m["filePath"]].add(split)
    for o in observations.values():
        if o["eventID"]:
            events[o["eventID"]].add(plan[o["deploymentID"]]["split"])
    return {"assignment_scope": "whole_deployments", "split_summary": counts,
            "missing_splits": [s for s in SPLITS if counts[s]["deployments"] == 0],
            "cross_split_location_ids": sum(len(s)>1 for s in location.values()),
            "cross_split_camera_device_ids": sum(len(s)>1 for s in camera.values()),
            "cross_split_exact_media_references": sum(len(s)>1 for s in paths.values()),
            "cross_split_reused_event_ids": sum(len(s)>1 for s in events.values())}, plan


def _candidate_support(candidates, deployments, media, assignments):
    """Aggregate support only within the conservative candidate subset."""
    def summarize(keys):
        events=Counter()
        locs,devices,deps,taxa=set(),set(),set(),set()
        taxon_events,taxon_locations=defaultdict(set),defaultdict(set)
        missing_location=missing_device=0
        for key in keys:
            o=candidates[key]
            dep=media[key]["deploymentID"]
            d=deployments[dep]
            taxon=o["scientificName"]
            event=o["eventID"]
            deps.add(dep);taxa.add(taxon);events[event]+=1
            taxon_events[taxon].add(event)
            if d["locationID"]:
                locs.add(d["locationID"])
                taxon_locations[taxon].add(d["locationID"])
            else:
                missing_location+=1
            if d["cameraID"]:
                devices.add(d["cameraID"])
            else:
                missing_device+=1
        result={"candidate_images":len(keys),"deployments":len(deps),
                "location_ids":len(locs),"camera_device_ids":len(devices),
                "event_ids":len(events),"categories":len(taxa),
                "images_without_location":missing_location,
                "images_without_device":missing_device,
                "largest_event_images":max(events.values(),default=0),
                "categories_with_one_event":sum(len(taxon_events[t])==1 for t in taxa),
                "categories_with_zero_known_locations":sum(not taxon_locations[t] for t in taxa),
                "categories_with_one_known_location":sum(len(taxon_locations[t])==1 for t in taxa)}
        return result,taxa
    totals,_=summarize(list(candidates))
    totals["by_split"]=None
    if assignments is not None:
        partitioned={s:[] for s in SPLITS}
        for key in candidates:
            partitioned[assignments[media[key]["deploymentID"]]["split"]].append(key)
        stats={s:summarize(partitioned[s]) for s in SPLITS}
        train=stats["train"][1]
        totals["by_split"]={s:{**counts,"categories_absent_from_train":len(taxa-train)}
                            for s,(counts,taxa) in stats.items()}
    return totals


def _inspect_camtrap_dp(package, splits=None):
    package = Path(package).resolve()
    package_raw = _read(package)
    data = json.loads(package_raw)
    profile = data.get("profile") if isinstance(data, dict) else None
    if profile == PROFILE_ROOT+"camtrap-dp-profile.json":
        family, version = "tdwg", VERSION
    elif profile == GBIF_PROFILE:
        # The GBIF 1.0 resource schemas use the same fields/types/constraints
        # and primary/foreign keys consumed by this limited reader. This is
        # an explicit identifier mapping; never dereference a supplied URL.
        family, version = "gbif", "1.0"
    else:
        raise ValueError("Only the pinned TDWG 1.0.2 and GBIF 1.0 Camtrap DP profiles are supported")
    resources = data.get("resources")
    if not isinstance(resources, list) or any(not isinstance(r,dict) for r in resources):
        raise ValueError("Camtrap DP package requires a resources list")
    sources = {"datapackage": _digest(package_raw)}
    tables = {}
    used_paths = set()
    for table in TABLES:
        resource = [r for r in resources if r.get("name") == table]
        if len(resource) != 1:
            raise ValueError(f"Expected exactly one {table} resource")
        r = resource[0]
        supported = (PROFILE_ROOT+table+"-table-schema.json",) if family=="tdwg" else (
            "http://"+GBIF_SCHEMA_ROOT+table+".json", "https://"+GBIF_SCHEMA_ROOT+table+".json")
        if r.get("schema") not in supported:
            raise ValueError(f"{table}: unsupported schema reference for declared profile")
        if str(r.get("encoding", "utf-8")).lower() not in {"utf-8", "utf8"} or str(r.get("format","csv")).lower() != "csv":
            raise ValueError(f"{table}: only UTF-8 CSV is supported")
        path = _resource_path(package.parent,r.get("path"))
        if path in used_paths:
            raise ValueError("Camtrap DP resource uses a repeated CSV path")
        used_paths.add(path)
        raw=_read(path)
        sources[table]=_digest(raw)
        missing_values = ("", "NA", "NaN", "nan") if family == "tdwg" else ("",)
        tables[table]=_unique(_rows(raw,table,missing_values), {"deployments":"deploymentID",
                                               "media":"mediaID","observations":"observationID"}[table],table)
    deployments, media, observations = (tables[t] for t in TABLES)
    periods={}
    for key,d in deployments.items():
        start,end = (_date(d[k],"deployments") for k in ("deploymentStart","deploymentEnd"))
        if end<start:
            raise ValueError("deployments: end precedes start")
        periods[key]=(start,end)
    times={}
    outside=0
    media_types=Counter()
    references=Counter()
    for key,m in media.items():
        if m["deploymentID"] not in deployments:
            raise ValueError("media: missing deployment reference")
        if (not m["filePath"] or m["filePublic"] not in {"true","false"}
                or not m["fileMediatype"].startswith(("image/","video/","audio/"))
                or not m["fileMediatype"].partition("/")[2]):
            raise ValueError("media: invalid required file metadata")
        timestamp=_date(m["timestamp"],"media")
        times[key]=timestamp
        start,end=periods[m["deploymentID"]]
        outside += not start<=timestamp<=end
        media_types[m["fileMediatype"].split("/",1)[0]]+=1
        references[m["filePath"]]+=1
    linked=defaultdict(list)
    event_deployments=defaultdict(set)
    event_types=defaultdict(set)
    level_counts=Counter()
    observation_types=Counter()
    boxes=Counter()
    box_states=Counter()
    valid_box_ids=set()
    outside_event=0
    for o in observations.values():
        deployment=o["deploymentID"]
        level, kind=o["observationLevel"],o["observationType"]
        if deployment not in deployments:
            raise ValueError("observations: missing deployment reference")
        if level not in {"media","event"} or kind not in {"animal","human","vehicle","blank","unknown","unclassified"}:
            raise ValueError("observations: unsupported level or type")
        start,end=(_date(o[k],"observations") for k in ("eventStart","eventEnd"))
        if end<start:
            raise ValueError("observations: event end precedes start")
        if level=="media":
            m=media.get(o["mediaID"])
            if m is None or m["deploymentID"]!=deployment:
                raise ValueError("observations: missing or mismatched media reference")
            linked[o["mediaID"]].append(o)
            outside_event += not start<=times[o["mediaID"]]<=end
        elif o["mediaID"]:
            raise ValueError("observations: event-level row must not reference mediaID")
        if o["eventID"]:
            event_deployments[o["eventID"]].add(deployment)
            event_types[deployment,o["eventID"]].add(kind)
        level_counts[level]+=1
        observation_types[kind]+=1
        state,_=normalized_box(o)
        box_states[state]+=1
        boxes[state if state in ("missing","partial","valid") else "invalid"]+=1
        if state=="valid":
            valid_box_ids.add(o["observationID"])
    images=[(key,m) for key,m in media.items() if m["fileMediatype"].startswith("image/")]
    candidates={}
    uncovered=0
    ambiguous_events=0
    for key,m in images:
        rows=linked[key]
        uncovered += not rows
        event_ids={o["eventID"] for o in rows if o["eventID"]}
        ambiguous_events += len(event_ids)>1
        if m["filePublic"]!="true" or len(rows)!=1:
            continue
        o=rows[0]
        if (o["observationType"]=="animal" and o["scientificName"] and o["eventID"]
                and o["observationID"] in valid_box_ids and len(event_deployments[o["eventID"]])==1
                and not event_types[m["deploymentID"],o["eventID"]] & {"human","vehicle"}
                and periods[m["deploymentID"]][0]<=times[key]<=periods[m["deploymentID"]][1]
                and _date(o["eventStart"],"observations")<=times[key]<=_date(o["eventEnd"],"observations")):
            candidates[key]=o
    plan=None
    assignments=None
    if splits is not None:
        raw=_read(splits)
        sources["splits"]=_digest(raw)
        plan,assignments=_split_plan(raw,deployments,media,observations)
    report={"schema_version":1,"dataset_format":"Camtrap DP","profile_version":version,"profile_family":family,
            "scope":"local_metadata_preflight_only","source_sha256":sources,
            "counts":{"deployments":len(deployments),"media":len(media),"observations":len(observations),
                      "location_ids":len({d["locationID"] for d in deployments.values() if d["locationID"]}),
                      "camera_device_ids":len({d["cameraID"] for d in deployments.values() if d["cameraID"]}),
                      "deployments_without_location_id":sum(not d["locationID"] for d in deployments.values()),
                      "deployments_without_camera_id":sum(not d["cameraID"] for d in deployments.values()),
                      "event_ids":len(event_deployments),"event_ids_reused_across_deployments":sum(len(v)>1 for v in event_deployments.values()),
                      "observations_without_event_id":sum(not o["eventID"] for o in observations.values()),
                      "repeated_media_references":sum(v>1 for v in references.values()),
                      "media_outside_deployment":outside,"media_observations_outside_event":outside_event},
            "media_types":dict(media_types),"observation_levels":dict(level_counts),
            "observation_types":dict(observation_types),"box_rows":dict(boxes),
            "box_validation_details":{state:box_states[state] for state in STATES},
            "image_readiness":{"image_count":len(images),
                               "declared_public":sum(m["filePublic"]=="true" for _,m in images),
                               "declared_nonpublic":sum(m["filePublic"]=="false" for _,m in images),
                               "without_media_observations":uncovered,
                               "multiple_media_observations":sum(len(linked[k])>1 for k,_ in images),
                               "multiple_linked_event_ids":ambiguous_events,
                               "public_single_animal_box_event_candidates":len(candidates)},
            "candidate_support":_candidate_support(candidates,deployments,media,assignments),
            "split_plan":plan,
            "location_device_components":summarize_components(deployments, media, assignments),
            "limitations":["Limited Camtrap DP preflight, not full schema or Frictionless validation.",
                "No photos, media URLs or remote schemas accessed; no dimensions, exact pixels, inference or licenses verified.",
                "Event-level observations are not propagated to frames or converted to boxes.",
                "Public flags and box coordinates alone do not authorize use or establish image quality.",
                "Candidate support counts describe declared units, not independent samples, verified labels, or classifier readiness.",
                "Location and camera device IDs are separate; repeated IDs are review signals, not proof of leakage.",
                "Connected groups use declared location/device IDs only; missing IDs, extra event/media links and identity errors can hide dependencies.",
                "No split plan is inferred when none is provided."]}

    return report, deployments, media, candidates, assignments


def audit_camtrap_dp(package, splits=None):
    """Return only aggregate metadata; never expose internal row mappings."""
    return _inspect_camtrap_dp(package, splits)[0]
