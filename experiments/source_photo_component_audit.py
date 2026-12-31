"""Compare direct exclusions and conservative transitive source components.

Read only the pinned previously verified registry, boxes and hold metadata;
never open photo pixels, create splits or claim statistical independence.
"""
import argparse
import json
from pathlib import Path
import sys

from finder_audit import naso_field_views as v
from finder_audit import naso_field_head as h
from finder_audit import source_photo_registry as r
from finder_audit import source_photo_retrieval as s
from finder_audit import source_photo_query as q
from finder_audit import source_photo_components as c
from finder_audit import source_photo_rights_hold as rights


def old_filter(rows,gallery,query_pin):
    known=q.known_related(rows,query_pin)
    if known and any(x["source_event"] is None or x["photo_credit"] is None for x in known):
        return []
    ids={x["record_id"] for x in known}
    events={x["source_event"] for x in known}
    credits={s.norm(x["photo_credit"]) for x in known}
    return [x for x in gallery if x["sha256"]!=query_pin
            and x["record_id"] not in ids and x["source_event"] is not None
            and x["photo_credit"] is not None and x["source_event"] not in events
            and s.norm(x["photo_credit"]) not in credits]


def old_support(rows):
    targets=set()
    for label in s.TARGETS:
        group=[x for x in rows if x["taxon"]["name"]==label]
        if any(s.allowed(a,b) for i,a in enumerate(group) for b in group[i+1:]):
            targets.add(label)
    selected=[x for x in rows if x["taxon"]["name"] in targets]
    controls=[x for x in rows if x["taxon"]["name"]==s.CONTROL and
              any(s.allowed(x,y) for y in selected)]
    return selected+controls,len(targets),len(controls)


def compare(rows,gallery,held):
    mappings={name:c.components(rows,name) for name in c.POLICIES}
    all_ids={x["record_id"] for x in rows}
    gallery_ids={x["record_id"] for x in gallery}
    active=all_ids-set(held)
    if not gallery_ids<=active:
        r.fail("Held record present in gallery")
    groups={name:{"nonheld_registry":c.summarize(rows,mapping,active),
                  "gallery":c.summarize(rows,mapping,gallery_ids)}
            for name,mapping in mappings.items()}
    changed=changed_support=added_exclusions=0
    for row in rows:
        # Query by known digest for metadata comparison only; no image I/O.
        before=old_filter(rows,gallery,row["sha256"])
        after,_=q.filter_gallery(rows,gallery,row["sha256"])
        b,a=({x["record_id"] for x in selected} for selected in (before,after))
        if not a<=b:
            r.fail("New exclusion unexpectedly admitted an old exclusion")
        changed+=a!=b
        added_exclusions+=len(b-a)
        old=old_support(before)
        new=q.supported_gallery(after,rows)
        changed_support+=old!=new
    return {"schema":"finder-source-photo-components-audit-v1",
            "usage":r.USAGE,"registry_rows":len(rows),"explicit_holds":len(held),
            "gallery_rows":len(gallery),"group_policies":groups,
            "metadata_query_rows_compared":len(rows),
            "queries_with_additional_exclusions":changed,
            "additional_gallery_query_pair_exclusions":added_exclusions,
            "queries_with_changed_supported_gallery":changed_support,
            "no_pixels_opened":True,"training_performed":False,
            "model_eligible":False,"scientific_validation":False,
            "independence_certified":False}


def run(root,registry,registry_pin,boxes,boxes_pin,holds,holds_pin):
    with v._root_fd(root) as fd:
        obj=r.read_input(fd,registry,registry_pin,r.REGISTRY)
        rows=obj["rows"]
        raw=v._private_read(fd,holds,rights.MAX_JSON,"rights hold")
        v._pin(raw,holds_pin,"rights hold")
        held=rights.read_holds(raw,registry_pin,rows)
        # The snapshot pin binds the saved registry audit, previously verified
        # by archive restore. This is specifically not a new original audit.
        audit=obj["audit"]
        if not isinstance(audit,dict) or set(audit)!={x["record_id"] for x in rows}:
            r.fail("Invalid saved audit coverage")
        eligible={x["record_id"]:x for x in rows
                  if x["modality"] in s.MODALITIES and x["taxon"]["name"] in s.LABELS
                  and audit[x["record_id"]]["state"] in s.STATES}
        raw=v._private_read(fd,boxes,r.MAX_JSON,"box manifest")
        v._pin(raw,boxes_pin,"box manifest")
        box_map=s.boxes_manifest(raw,registry_pin,eligible)
        rights.require_all_linked_gallery_held(rows,held,set(box_map))
        gallery=[eligible[k] for k in sorted(box_map)]
        return compare(rows,gallery,held)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root",type=Path,required=True)
    for name in ("registry","registry-sha256","boxes","boxes-sha256","holds","holds-sha256"):
        p.add_argument("--"+name,required=True)
    p.add_argument("--usage",choices=[r.USAGE],required=True)
    a=p.parse_args(argv)
    try:
        data=run(a.private_root,a.registry,a.registry_sha256,a.boxes,a.boxes_sha256,
                 a.holds,a.holds_sha256)
    except (h.NasoFieldError,ValueError,TypeError,KeyError,OSError,RuntimeError):
        print("Metadata component audit blocked: invalid pinned source declarations.",file=sys.stderr)
        return 2
    print(json.dumps(data,indent=2,sort_keys=True,allow_nan=False))
    return 0


if __name__=="__main__":
    sys.exit(main())
