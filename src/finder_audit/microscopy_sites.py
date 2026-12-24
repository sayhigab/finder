"""Audit a declared microscopy file inventory without reading any image.

An acquisition identifier distinguishes repeat imaging of the same plate.
Site identity is scoped to acquisition, plate and well.
"""
from collections import Counter, defaultdict
import csv
import hashlib
from io import StringIO
from pathlib import Path

FIELDS = ("acquisition_id", "plate_id", "well_id", "site_id", "channel_id", "file_reference")
WELL_FIELDS = ("plate_id", "well_id", "split")
SPLITS = ("train", "validation", "test")
MAX_BYTES = 64 * 1024**2
MAX_ROWS = 500_000


def _rows(path, fields):
    with Path(path).open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("Microscopy inventory input exceeds 64 MiB")
    reader = csv.DictReader(StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
    if reader.fieldnames != list(fields):
        raise ValueError("Microscopy inventory requires exact documented columns")
    def validated():
        for index, row in enumerate(reader, 1):
            if index > MAX_ROWS:
                raise ValueError("Microscopy inventory input exceeds 500,000 rows")
            if None in row or any(not isinstance(v, str) or not v or v.strip() != v
                                  or len(v) > (2048 if k == "file_reference" else 256)
                                  or any(ord(c) < 32 or ord(c) == 127 for c in v)
                                  for k, v in row.items()):
                raise ValueError(f"Malformed microscopy inventory row {index+1}")
            yield tuple(row[k] for k in fields)
    return hashlib.sha256(raw).hexdigest(), validated()


def audit_microscopy_sites(wells_path, inventory_path, channels_path):
    wells_hash, well_rows = _rows(wells_path, WELL_FIELDS)
    inventory_hash, file_rows = _rows(inventory_path, FIELDS)
    channel_hash, channel_rows = _rows(channels_path, ("channel_id",))
    wells = {}
    for plate, well, split in well_rows:
        if split not in SPLITS or (plate, well) in wells:
            raise ValueError("Invalid split or repeated declared plate/well")
        wells[plate, well] = split
    if not wells:
        raise ValueError("No declared wells")
    expected = set()
    for (channel,) in channel_rows:
        if channel in expected or len(expected) >= 64:
            raise ValueError("Duplicate or more than 64 expected channels")
        expected.add(channel)
    if not expected:
        raise ValueError("No expected channels")

    sites = defaultdict(Counter)
    references = defaultdict(Counter)
    well_acquisitions = defaultdict(set)
    rows_by_split = Counter()
    unknown = Counter()
    total = 0
    for acquisition, plate, well, site, channel, reference in file_rows:
        total += 1
        key = (acquisition, plate, well, site)
        split = wells.get((plate, well))
        references[reference][(key, split)] += 1
        if split is None:
            unknown["inventory_rows"] += 1
            unknown["unexpected_channel_rows"] += channel not in expected
            continue
        sites[key][channel] += 1
        well_acquisitions[plate, well].add(acquisition)
        rows_by_split[split] += 1

    repeated = [r for r in references.values() if sum(r.values()) > 1]
    conflicting_sites = {key for r in repeated for key, split in r if split is not None}
    crossing = sum(len({split for key, split in r if split is not None}) > 1 for r in repeated)
    stats = defaultdict(Counter)
    for (acquisition, plate, well, site), counts in sites.items():
        key = (acquisition, plate, well, site)
        s = stats[wells[plate, well]]
        s["observed_sites"] += 1
        missing = expected - counts.keys()
        unexpected = counts.keys() - expected
        duplicate = sum(max(0, count-1) for count in counts.values())
        s["missing_expected_channel_slots"] += len(missing)
        s["sites_missing_expected_channels"] += bool(missing)
        s["unexpected_channel_rows"] += sum(counts[ch] for ch in unexpected)
        s["sites_with_unexpected_channels"] += bool(unexpected)
        s["duplicate_channel_slot_rows"] += duplicate
        s["sites_with_duplicate_channel_slots"] += bool(duplicate)
        s["sites_with_reused_references"] += key in conflicting_sites
        s["complete_observed_sites"] += not (missing or unexpected or duplicate or key in conflicting_sites)
    fields = ("observed_sites", "missing_expected_channel_slots", "sites_missing_expected_channels",
              "unexpected_channel_rows", "sites_with_unexpected_channels", "duplicate_channel_slot_rows",
              "sites_with_duplicate_channel_slots", "sites_with_reused_references", "complete_observed_sites")
    summary = {}
    for split in SPLITS:
        declared = [w for w in wells if wells[w] == split]
        covered = [w for w in declared if w in well_acquisitions]
        summary[split] = {"well_records":len(declared), "inventory_rows":rows_by_split[split],
                          "wells_with_inventory":len(covered), "wells_without_inventory":len(declared)-len(covered),
                          "wells_with_multiple_acquisitions":sum(len(well_acquisitions[w])>1 for w in covered),
                          **{f:stats[split][f] for f in fields}}
    totals = {k:sum(s[k] for s in summary.values()) for k in summary["train"]}
    site_counts = Counter((a,p,w) for a,p,w,s in sites)
    histogram = Counter(site_counts.values())
    return {"schema_version":1, "dataset_format":"Microscopy sites", "scope":"declared_file_inventory_only",
            "source_sha256":{"metadata":wells_hash, "inventory":inventory_hash, "channels":channel_hash},
            "counts":{**totals,"total_inventory_rows":total,"expected_channel_count":len(expected),
                      "unbound_inventory_rows":unknown["inventory_rows"],
                      "unbound_unexpected_channel_rows":unknown["unexpected_channel_rows"],
                      "reused_file_references":len(repeated), "cross_split_file_references":crossing,
                      "declared_acquisition_plate_pairs":len({(a,p) for a,p,w,s in sites}),
                      "observed_acquisition_well_pairs":len(site_counts),
                      "min_sites_per_observed_acquisition_well":min(site_counts.values(), default=None),
                      "max_sites_per_observed_acquisition_well":max(site_counts.values(), default=None)},
            "observed_sites_per_acquisition_well_histogram":[
                {"observed_sites":k,"acquisition_well_pairs":histogram[k]} for k in sorted(histogram)],
            "split_plan":{"assignment_scope":"declared_wells","split_summary":summary},
            "limitations":["Only listed files are counted; no file is accessed or decoded.",
                           "Completeness applies to expected channels of observed sites, not unobserved sites or intended acquisition counts.",
                           "Unbound rows do not contribute to declared-well coverage. References are compared as exact strings.",
                           "Repeated acquisitions and channels are not independent biological samples. No independence, image availability or model performance is established."]}
