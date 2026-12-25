"""Compare fixed top and bottom raster exclusions without clearing candidates."""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace
from finder_audit.geometric_duplicates import geometric_candidates
from species_pilot_media import load_selection, inspect_image
from species_pilot_selection import digest

REGIONS = ((0, 0, 1, .12), (0, .88, 1, 1))


def pair_set(result):
    if result["search_complete"] is not True:
        raise ValueError("Incomplete geometry search")
    pairs = {(p["first_sample"], p["second_sample"]) for p in result["candidates"]}
    if len(pairs) != result["candidate_count"]:
        raise ValueError("Repeated candidate or count mismatch")
    return pairs


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("selection", "media", "output"):
        p.add_argument("--"+key, required=True, type=Path)
    a = p.parse_args()
    if a.output.exists():
        p.error("Choose a new output file")
    rows = load_selection(a.selection)
    private = a.media / "private-preflight.json"
    summary = json.loads((a.media/"summary.json").read_text())
    details = json.loads(private.read_text())
    if summary["private_preflight_sha256"] != digest(private):
        raise ValueError("Preflight hash mismatch")
    original = pair_set(details["geometry"])
    paths = [a.media/"photos"/f"{i:04d}.jpg" for i in range(1,len(rows)+1)]
    if len(details["hashes"]) != len(paths):
        raise ValueError("Photo hash support mismatch")
    for path,row,expected in zip(paths,rows,details["hashes"]):
        if inspect_image(path,row) != expected:
            raise ValueError("Media changed")
    samples = [SimpleNamespace(path=path,split=row["split"]) for path,row in zip(paths,rows)]
    bound = details["geometry"]["total_cross_split_pairs"]
    masked = geometric_candidates(samples,max_pairs=bound,max_matches=bound,exclude_regions=REGIONS)
    new = pair_set(masked)
    boxes = [row for row in rows if row["bbox"] is not None]
    overlap = sum(row["bbox"][1]/row["height"] < .12 or
                  (row["bbox"][1]+row["bbox"][3])/row["height"] > .88 for row in boxes)
    result = {"photos":len(rows),"cross_split_pairs":bound,"original_candidates":len(original),
              "masked_candidates":len(new),"shared":len(original&new),
              "lost":len(original-new),"new":len(new-original),"annotated_boxes":len(boxes),
              "boxes_intersecting_exclusions":overlap,
              "regions":REGIONS,"opencv_version":masked["opencv_version"],
              "search_complete":True,"preflight_sha256":digest(private),
              "candidate_decisions_changed":False,"fit_performed_by_diagnostic":False}
    a.output.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    # Keep candidate ordinals private for follow-up review.
    (a.media/"overlay-private.json").write_text(json.dumps(masked,indent=2,sort_keys=True)+"\n")
    print(json.dumps(result,indent=2))


if __name__ == "__main__":
    main()
