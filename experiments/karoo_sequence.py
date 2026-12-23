"""Reproduce fixed Snapshot Karoo sequence-annotation support checks."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import zipfile

from finder_audit.coco_camtrap import audit_coco_camtrap, MAX_BYTES
from finder_audit.provenance import file_sha256

ARCHIVE_SHA = "92d684be665d883182d3781bb8b3fee36165500acb988b9197dddd8f1fca1858"
METADATA_SHA = "7984674fa8d66e09ce4309968f2a79065b330a46de1f3974add9963cd49dbc17"
MEMBER = "SnapshotKaroo_S1_v1.0.json"


def direct_pairs(data, assignments, support):
    """Independent distinct-pair aggregation; no per-category export."""
    images = {r["id"]: r for r in data["images"]}
    for scope, observed in support.items():
        annotations = (
            row for row in data["annotations"]
            if row["image_id"] in assignments
            and (scope == "all_declared" or scope == {
                True: "sequence", False: "image", None: "unspecified"
            }[row.get("sequence_level_annotation")])
        )
        image_pairs = {(r["image_id"],r["category_id"]) for r in annotations}
        sequence_pairs = {(images[i]["seq_id"],c) for i,c in image_pairs if images[i].get("seq_id")}
        location_pairs = {(images[i]["location"],c) for i,c in image_pairs if images[i].get("location")}
        if (len(image_pairs),len(sequence_pairs),len(location_pairs)) != tuple(
            observed[field]["category_unit_pairs"] for field in (
                "image_record_support","declared_sequence_support","declared_location_support")):
            raise ValueError("Distinct pair counts disagree with independent calculation")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--archive",required=True,type=Path)
    p.add_argument("--work",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    if file_sha256(args.archive)!=ARCHIVE_SHA:
        raise ValueError("Unexpected source archive")
    args.work.mkdir(parents=True,exist_ok=False)
    path=args.work/MEMBER
    with zipfile.ZipFile(args.archive) as z:
        if z.namelist()!=[MEMBER] or z.getinfo(MEMBER).file_size>MAX_BYTES:
            raise ValueError("Unexpected source archive members")
        raw=z.read(MEMBER)
        if hashlib.sha256(raw).hexdigest()!=METADATA_SHA:
            raise ValueError("Unexpected source metadata")
        path.write_bytes(raw)
    data=json.loads(raw)
    preflight=audit_coco_camtrap(path)
    direct_pairs(data,{r["id"] for r in data["images"]},
                 preflight["annotation_support"]["support_by_annotation_scope"])
    result={"archive_sha256":ARCHIVE_SHA,"preflight":preflight,"assignments":{},
            "independent_distinct_pair_counts_agree":True}
    for mode,field in (("sequence","seq_id"),("location","location")):
        keys={r.get(field) for r in data["images"]}
        if keys & {None,""}:
            raise ValueError("Missing grouping key; no inferred split")
        ordered=sorted(keys,key=lambda k:(hashlib.sha256(f"42:{mode}:{k}".encode()).hexdigest(),k))
        n=len(ordered); train=3*n//5; val=n//5
        plan={key:"train" if i<train else "validation" if i<train+val else "test"
              for i,key in enumerate(ordered)}
        image_plan={r["id"]:plan[r[field]] for r in data["images"]}
        f=args.work/f"{mode}-split-private.csv"
        with f.open("x",encoding="utf-8",newline="") as out:
            w=csv.writer(out);w.writerow(("image_id","split"));w.writerows(image_plan.items())
        report=audit_coco_camtrap(path,f)
        coverage=report["annotation_support"]["split_coverage"]
        for split in ("train","validation","test"):
            direct_pairs(data,{k for k,v in image_plan.items() if v==split},
                         {scope:by_split[split] for scope,by_split in coverage.items()})
        result["assignments"][mode]={"key_counts":dict(Counter(plan.values())),
            "source_sha256":report["source_sha256"],"split_plan":report["split_plan"],
            "coverage":coverage,"independent_distinct_pair_counts_agree":True}
    with args.output.open("x",encoding="utf-8") as out:
        json.dump(result,out,indent=2);out.write("\n")


if __name__=="__main__":
    main()
