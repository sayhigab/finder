"""Inspect split integrity and export an opt-in, local manual-review queue."""
import csv
import json
from pathlib import Path
from .core import leakage
from .near_duplicates import perceptual_candidates

def scan_dataset(samples, *, method="dhash",threshold=6,rank_secondary=False,
                 max_comparisons=2_000_000,max_matches=1000):
    return {"schema_version":1,"sample_count":len(samples),"split_leakage":leakage(samples),
            "near_duplicates":perceptual_candidates(samples,threshold=threshold,
            method=method,rank_secondary=rank_secondary,
            max_comparisons=max_comparisons,max_matches=max_matches)}

def scan_geometry(samples, *, max_pairs=10_000, max_matches=1000, exclude_regions=()):
    from .geometric_duplicates import geometric_candidates
    candidates=geometric_candidates(samples,max_pairs=max_pairs,max_matches=max_matches,exclude_regions=exclude_regions)
    return {"schema_version":1,"sample_count":len(samples),"split_leakage":leakage(samples),
            "near_duplicates":candidates}


def candidate_fields(algorithm):
    identity=["first_sample","second_sample","first_split","second_split"]
    if algorithm=="sift_homography_v1":
        from .geometric_duplicates import GEOMETRY_FIELDS
        return identity+list(GEOMETRY_FIELDS)
    return identity+["hamming_distance","secondary_hamming_distance"]


def write_scan(result,output):
    """Do not copy images or source paths into the queue or report."""
    output=Path(output)
    output.mkdir(parents=True,exist_ok=True)
    if any((output/name).exists() for name in ('scan.json','review.csv')):
        raise FileExistsError('Scan output already exists')
    (output/"scan.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    columns=candidate_fields(result["near_duplicates"].get("algorithm"))+["decision","notes"]
    with (output/"review.csv").open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=columns)
        writer.writeheader()
        for pair in result["near_duplicates"]["candidates"]:
            writer.writerow(pair)
    return output/"scan.json"
