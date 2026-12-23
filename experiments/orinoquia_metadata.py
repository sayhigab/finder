"""Reproduce the fixed Orinoquía metadata-only diagnostic."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import zipfile

from finder_audit.coco_camtrap import audit_coco_camtrap, MAX_BYTES
from finder_audit.provenance import file_sha256

ARCHIVE_SHA = "86ed898eb373e01336ad9df989bf486f28ae89f034ef1db410aed9d701612238"
METADATA_SHA = "afcb58ad52a86474901029bbd1ccb974340596f46db6ef488fd1a24b855dc765"
MEMBER = "orinoquia_camera_traps.json"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--archive", required=True, type=Path)
    p.add_argument("--work", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    if file_sha256(args.archive) != ARCHIVE_SHA:
        raise ValueError("Unexpected publisher archive bytes")
    args.work.mkdir(parents=True, exist_ok=False)
    path = args.work/MEMBER
    with zipfile.ZipFile(args.archive) as z:
        if z.namelist() != [MEMBER] or z.getinfo(MEMBER).file_size > MAX_BYTES:
            raise ValueError("Unexpected archive members")
        raw = z.read(MEMBER)
        if hashlib.sha256(raw).hexdigest() != METADATA_SHA:
            raise ValueError("Unexpected metadata bytes")
        path.write_bytes(raw)
    preflight = audit_coco_camtrap(path)
    result = {"archive_sha256": ARCHIVE_SHA, "preflight": preflight, "assignments": {}}
    images = json.loads(raw)["images"]
    for kind, field in (("image", "id"), ("sequence", "seq_id"), ("location", "location")):
        keys = {row.get(field) for row in images}
        if None in keys or "" in keys:
            result["assignments"][kind] = {"available": False}
            continue
        ordered = sorted(keys,key=lambda k:(hashlib.sha256(f"42:{kind}:{k}".encode()).hexdigest(),k))
        n = len(ordered)
        train, val = 3*n//5, n//5
        plan = {k: "train" if i < train else "validation" if i < train+val else "test" for i,k in enumerate(ordered)}
        split_file = args.work/f"{kind}-split-private.csv"
        with split_file.open("x",encoding="utf-8",newline="") as out:
            writer = csv.writer(out)
            writer.writerow(("image_id","split"))
            writer.writerows((r["id"],plan[r[field]]) for r in images)
        report = audit_coco_camtrap(path,split_file)
        # Independent calculation: count unique sequence/split pairs,
        # then sum original sequence sizes where more than one pair exists.
        pairs = {(r["seq_id"],plan[r[field]]) for r in images if r.get("seq_id")}
        sequence_part_count = Counter(seq for seq, _ in pairs)
        support = Counter(r["seq_id"] for r in images if r.get("seq_id"))
        crossing = {seq for seq, count in sequence_part_count.items() if count > 1}
        observed = report["split_plan"]
        if (len(crossing) != observed["cross_split_sequence_ids"]
                or sum(support[k] for k in crossing) != observed["image_records_in_cross_split_sequences"]):
            raise ValueError("Independent sequence overlap check disagrees")
        result["assignments"][kind] = {"available": True,"key_counts":dict(Counter(plan.values())),
            "plan_sha256":report["source_sha256"]["splits"],"split_plan":observed,
            "independent_sequence_check_agrees":True}
    with args.output.open("x",encoding="utf-8") as out:
        json.dump(result,out,indent=2)
        out.write("\n")


if __name__ == "__main__":
    main()
