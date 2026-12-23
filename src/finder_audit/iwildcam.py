"""Metadata-only split audit for the official WILDS iWildCam schema.

No bounding boxes are present in this source. The adapter does not create a
Finder image manifest, infer labels, access images, or collapse ID/OOD splits.
"""
import csv
from collections import Counter,defaultdict
from pathlib import PurePosixPath,PureWindowsPath,Path

SPLITS=("train","val","test","id_val","id_test")
REQUIRED={"split","filename","y","location_remapped","sequence_remapped"}

def audit_iwildcam_metadata(path):
    files=defaultdict(Counter)
    cameras=defaultdict(set)
    sequences=defaultdict(set)
    image_counts=Counter()
    class_counts=defaultdict(Counter)
    camera_counts=defaultdict(Counter)
    sequence_groups=defaultdict(set)
    with Path(path).open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if not REQUIRED.issubset(reader.fieldnames or []):
            raise ValueError("iWildCam metadata is missing required columns")
        for line,row in enumerate(reader,2):
            try:
                split=row["split"].strip()
                if split not in SPLITS: raise ValueError("Unknown official split")
                filename=row["filename"].strip()
                posix=PurePosixPath(filename)
                windows=PureWindowsPath(filename)
                if not filename or posix.is_absolute() or windows.is_absolute() or windows.drive or ".." in posix.parts or "\\" in filename:
                    raise ValueError("Invalid relative filename")
                label,group,sequence=(int(row[k]) for k in ("y","location_remapped","sequence_remapped"))
                if min(label,group,sequence)<0: raise ValueError("Negative metadata ID")
            except (ValueError,AttributeError,TypeError) as e:
                raise ValueError(f"Invalid iWildCam metadata row {line}: {e}") from e
            files[filename][split]+=1
            cameras[split].add(group)
            sequences[sequence].add(split)
            sequence_groups[sequence].add(group)
            image_counts[split]+=1
            class_counts[split][label]+=1
            camera_counts[split][group]+=1
    if not image_counts: raise ValueError("Empty iWildCam metadata")
    split_summary={}
    for s in SPLITS:
        counts=camera_counts[s]
        split_summary[s]={"images":image_counts[s],"cameras":len(cameras[s]),
            "classes":len(class_counts[s]),"min_images_per_camera":min(counts.values()) if counts else None,
            "max_images_per_camera":max(counts.values()) if counts else None,
            "classes_absent_from_train":len(set(class_counts[s])-set(class_counts["train"]))}
    return {"schema_version":1,"dataset":"WILDS iWildCam","scope":"metadata_only",
        "split_summary":split_summary,
        "missing_official_splits":[s for s in SPLITS if not image_counts[s]],
        "camera_overlap_train_ood_val":len(cameras["train"]&cameras["val"]),
        "camera_overlap_train_ood_test":len(cameras["train"]&cameras["test"]),
        "camera_overlap_train_id_val":len(cameras["train"]&cameras["id_val"]),
        "camera_overlap_train_id_test":len(cameras["train"]&cameras["id_test"]),
        "camera_overlap_ood_val_test":len(cameras["val"]&cameras["test"]),
        "cross_split_filename_count":sum(len(split_counts)>1 for split_counts in files.values()),
        "repeated_filename_count":sum(sum(split_counts.values())>1 for split_counts in files.values()),
        "cross_split_sequence_count":sum(len(s)>1 for s in sequences.values()),
        "sequence_ids_spanning_multiple_cameras":sum(len(g)>1 for g in sequence_groups.values()),
        "limitations":["No image bytes checked; no duplicate pixel or model performance conclusions.",
         "ID camera overlap can be intentional; OOD overlap is a review flag.",
         "Bounding boxes are not in the official metadata. No masks or ground truth boxes synthesized.",
         "Metadata may be a subset; this is not an official WILDS evaluation or pretraining exclusion claim."]}
