"""Validate a human-edited candidate queue without modifying source images."""
import csv
import json
from collections import Counter
from pathlib import Path

DECISIONS={"duplicate","distinct","uncertain","unreviewed"}

def summarize_review(scan_path,review_path):
    scan=json.loads(Path(scan_path).read_text(encoding="utf-8"))
    near=scan["near_duplicates"]
    fields=("first_sample","second_sample","first_split","second_split",
            "hamming_distance","secondary_hamming_distance")
    def identity(row):
        # Canonical CSV representation; missing secondary distance means empty field.
        return tuple(str(row.get(k,"")) for k in fields)
    expected={identity(row) for row in near["candidates"]}
    if len(expected)!=len(near["candidates"]): raise ValueError("Duplicate candidate in scan source")
    seen=set()
    counts=Counter()
    with Path(review_path).open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if not set(fields+("decision",)).issubset(reader.fieldnames or []):
            raise ValueError("Review CSV is missing required columns")
        for line,row in enumerate(reader,2):
            key=identity(row)
            if key not in expected or key in seen:
                raise ValueError(f"Changed, unknown or repeated candidate at review line {line}")
            seen.add(key)
            decision=(row.get("decision") or "").strip().lower() or "unreviewed"
            if decision not in DECISIONS:
                raise ValueError(f"Unknown decision at review line {line}")
            counts[decision]+=1
    if seen!=expected:
        raise ValueError("Review is missing candidates; retain all rows")
    return {"schema_version":1,"candidate_count":len(expected),
            "search_complete":near["search_complete"],
            "decision_counts":{k:counts[k] for k in sorted(DECISIONS)},
            "reviewed_count":len(expected)-counts["unreviewed"],
            "limitations":"Decisions are human-entered annotations, not verified ground truth. "
                          "No images modified or deleted; no transitive inference."}
