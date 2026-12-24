"""Metadata-only audit of explicit, unique microscopy wells.

No images, channels, masks or biological labels are inferred. The well
is the record unit; the plate identifier must be globally meaningful
within the supplied corpus.
"""
from collections import Counter, defaultdict
import csv
import hashlib
from io import StringIO
from pathlib import Path

FIELDS=("plate_id","well_id","batch_id","batch_status","cell_line","modality",
        "perturbation_id","target_id","timepoint","split")
SPLITS=("train","validation","test")
BATCH_STATUSES=("known","unknown","ambiguous")
MAX_BYTES=64*1024**2
MAX_ROWS=500_000
MAX_FIELD=256


def audit_microscopy_wells(path):
    with Path(path).open("rb") as f:
        raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:
        raise ValueError("Microscopy metadata exceeds 64 MiB")
    reader=csv.DictReader(StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    if reader.fieldnames!=list(FIELDS):
        raise ValueError("Microscopy CSV requires the exact documented columns")
    seen=set()
    plate_batches={}
    split_counts=Counter()
    status_counts=defaultdict(Counter)
    missing_targets=Counter()
    # Each identity namespace stays separate; perturbations are scoped by modality.
    units={kind:defaultdict(Counter) for kind in
           ("plates","known_batches","cell_lines","modalities","perturbations","declared_targets","contexts")}
    for line,row in enumerate(reader,2):
        if len(seen)>=MAX_ROWS:
            raise ValueError("Microscopy metadata exceeds 500,000 wells")
        if None in row or any(not isinstance(v,str) or len(v)>MAX_FIELD or v.strip()!=v
                              or any(ord(c)<32 or ord(c)==127 for c in v) for v in row.values()):
            raise ValueError(f"Malformed microscopy row {line}")
        if any(not row[field] for field in FIELDS if field not in ("batch_id","target_id")):
            raise ValueError(f"Missing required microscopy identity at row {line}")
        plate,well,batch,status,cell,modality,perturbation,target,timepoint,split=(
            row[k] for k in FIELDS)
        if split not in SPLITS or status not in BATCH_STATUSES or bool(batch)!=(status=="known"):
            raise ValueError(f"Invalid split or batch status at row {line}")
        key=(plate,well)
        if key in seen:
            raise ValueError(f"Repeated plate/well identity at row {line}")
        seen.add(key)
        if plate_batches.setdefault(plate,(status,batch))!=(status,batch):
            raise ValueError(f"Inconsistent batch binding within plate at row {line}")
        split_counts[split]+=1
        status_counts[split][status]+=1
        missing_targets[split]+=not target
        identities={"plates":plate,"known_batches":batch,"cell_lines":cell,"modalities":modality,
                    "perturbations":(modality,perturbation),"declared_targets":target,
                    "contexts":(cell,modality,perturbation,timepoint)}
        for kind,identity in identities.items():
            if identity:
                units[kind][identity][split]+=1
    if not seen:
        raise ValueError("Empty microscopy metadata")

    def summary(split):
        return {kind:sum(split in counts for counts in members.values())
                for kind,members in units.items()}

    def absent_train(kind,split):
        return sum(split in counts and "train" not in counts for counts in units[kind].values())

    overlaps={}
    for kind,members in units.items():
        crossing=[v for v in members.values() if len(v)>1]
        overlaps[kind]={"shared_units":len(crossing),
                        "well_records_in_shared_units":sum(sum(v.values()) for v in crossing),
                        "train_validation":sum("train" in v and "validation" in v for v in members.values()),
                        "train_test":sum("train" in v and "test" in v for v in members.values()),
                        "validation_test":sum("validation" in v and "test" in v for v in members.values())}
    return {"schema_version":1,"dataset_format":"Microscopy wells","scope":"well_metadata_only",
            "source_sha256":{"metadata":hashlib.sha256(raw).hexdigest()},
            "counts":{"well_records":len(seen),**{k:len(v) for k,v in units.items()},
                      "wells_with_unknown_batch":sum(v["unknown"] for v in status_counts.values()),
                      "wells_with_ambiguous_batch":sum(v["ambiguous"] for v in status_counts.values()),
                      "plates_with_unknown_batch":sum(s=="unknown" for s,b in plate_batches.values()),
                      "plates_with_ambiguous_batch":sum(s=="ambiguous" for s,b in plate_batches.values()),
                      "wells_without_declared_target":sum(missing_targets.values())},
            "split_plan":{"assignment_scope":"unique_well_records",
                          "split_summary":{s:{"well_records":split_counts[s],**summary(s),
                            "wells_with_unknown_batch":status_counts[s]["unknown"],
                            "wells_with_ambiguous_batch":status_counts[s]["ambiguous"],
                            "wells_without_declared_target":missing_targets[s],
                            "perturbations_absent_from_train":absent_train("perturbations",s),
                            "declared_targets_absent_from_train":absent_train("declared_targets",s)}
                            for s in SPLITS},
                          "missing_splits":[s for s in SPLITS if not split_counts[s]],
                          "overlap_by_unit":overlaps},
            "limitations":["Counts describe supplied well records, not fields of view, cell objects, images or independent replicates.",
                           "Unknown and ambiguous batch bindings are excluded from known-batch overlap, never treated as common identities.",
                           "Shared perturbation or target can be intentional; targets are declared strings, not validated categories.",
                           "No image bytes, masks, channels, model outputs, medical interpretation or source identifiers are exported.",
                           "This audit neither establishes true batch independence nor changes assignments."]}
