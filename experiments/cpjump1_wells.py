"""Pinned CPJUMP1 well-level metadata interoperability check.

No images, experimental sequences, doses or identifiers are published.
The source example assignments are retained, not redefined.
"""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import sqlite3

PINNED = {
    "cpjump1_metadata.csv": "69bfe6d5c29bd9a10d49f81b2dc117900da2b7999df5640c379332c0545b251e",
    "experiment-metadata.tsv": "86d845dc152cbc3569072160e5881d550364dd9caf0336e5daa6adc5b63b1852",
    "representation_learning_split_example_1.csv": "9c1903ec80c3274848ac4ddac7d16e009dd8829f5a332aedd9037e1e7751dc80",
}
SOURCE_COMMIT="56845c7d4dc322652952783d91dae0ffef47829f"
KEY=("Metadata_broad_sample","Metadata_cell_line","Metadata_timepoint","Metadata_experiment_type")
OUTPUT_FIELDS=("plate_id","well_id","batch_id","batch_status","cell_line","modality",
               "perturbation_id","target_id","timepoint","split")
SPLIT={"train":"train","validate":"validation","test":"test"}


def read(source):
    data={}
    for name,digest in PINNED.items():
        path=source/name
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Pinned CPJUMP1 source differs")
        with path.open(encoding="utf-8-sig",newline="") as f:
            data[name]=list(csv.DictReader(f,delimiter="\t" if path.suffix==".tsv" else ","))
    return data


def prepare(source, output):
    data=read(source)
    wells=data["cpjump1_metadata.csv"]
    assignment=data["representation_learning_split_example_1.csv"]
    plates=data["experiment-metadata.tsv"]
    if (len(wells),len(assignment),len(plates))!=(15275,3276,117):
        raise ValueError("Unexpected pinned source counts")
    splits={tuple(r[k] for k in KEY):r for r in assignment}
    if len(splits)!=len(assignment):
        raise ValueError("Ambiguous example split key")
    batches=defaultdict(set)
    for r in plates:
        if r["Batch"]:
            batches[r["Assay_Plate_Barcode"]].add(r["Batch"])
    used=set()
    seen=set()
    counts=Counter()
    result=[]
    for r in wells:
        key=tuple(r[k] for k in KEY)
        a=splits[key]
        if (r["Metadata_target"]!=a["Metadata_target"] or
                r["Metadata_timepoint_code"]!=a["Metadata_timepoint_code"]
                or r["Metadata_Plate"]!=r["Metadata_Assay_Plate_Barcode"]):
            raise ValueError("Split context or plate identity differs")
        used.add(key)
        plate=r["Metadata_Plate"]
        well=r["Metadata_Well"]
        if (plate,well) in seen:
            raise ValueError("Duplicate well identity")
        seen.add((plate,well))
        values=batches[plate]
        status="known" if len(values)==1 else ("ambiguous" if values else "unknown")
        counts[status]+=1
        batch=next(iter(values)) if status=="known" else ""
        target=r["Metadata_target"]
        if target in ("","NA","NaN","nan"):
            target=""
        result.append((plate,well,batch,status,r["Metadata_cell_line"],r["Metadata_experiment_type"],
                       r["Metadata_broad_sample"],target,r["Metadata_timepoint"],SPLIT[a["Metadata_split"]]))
    if used!=set(splits):
        raise ValueError("Unused split context")
    with output.open("x",encoding="utf-8",newline="") as f:
        writer=csv.writer(f);writer.writerow(OUTPUT_FIELDS);writer.writerows(result)
    print(json.dumps({"well_rows":len(result),"matched_split_contexts":len(used),
                      "batch_status":dict(counts),"private_normalized_sha256":hashlib.sha256(output.read_bytes()).hexdigest()}))


def verify(source, report_path):
    """Independent relational join and SQL aggregates on source tables."""
    data=read(source)
    report=json.loads(report_path.read_text())
    db=sqlite3.connect(":memory:")
    db.executescript("""
    CREATE TABLE wells(plate TEXT, well TEXT, cell TEXT, modality TEXT, perturbation TEXT,
                       target TEXT, timepoint TEXT, timecode TEXT, barcode TEXT);
    CREATE TABLE assignments(perturbation TEXT, cell TEXT, timepoint TEXT, modality TEXT,
                             target TEXT, timecode TEXT, split TEXT);
    CREATE TABLE plate_batches(plate TEXT,batch TEXT);
    """)
    db.executemany("INSERT INTO wells VALUES(?,?,?,?,?,?,?,?,?)",(
        tuple(r[k] for k in ("Metadata_Plate","Metadata_Well","Metadata_cell_line","Metadata_experiment_type",
            "Metadata_broad_sample","Metadata_target","Metadata_timepoint","Metadata_timepoint_code","Metadata_Assay_Plate_Barcode"))
        for r in data["cpjump1_metadata.csv"]))
    db.executemany("INSERT INTO assignments VALUES(?,?,?,?,?,?,?)",(
        tuple(r[k] for k in KEY+("Metadata_target","Metadata_timepoint_code","Metadata_split"))
        for r in data["representation_learning_split_example_1.csv"]))
    db.executemany("INSERT INTO plate_batches VALUES(?,?)",(
        (r["Assay_Plate_Barcode"],r["Batch"]) for r in data["experiment-metadata.tsv"]))
    db.executescript("""
    CREATE VIEW source_join AS
    SELECT w.plate,w.well,w.cell,w.modality,w.perturbation,w.timepoint,
      CASE WHEN w.target IN ('','NA','NaN','nan') THEN NULL ELSE w.target END target,
      CASE WHEN a.split='validate' THEN 'validation' ELSE a.split END split,
      CASE WHEN b.n=1 THEN b.batch ELSE NULL END batch,
      CASE WHEN b.n=1 THEN 'known' WHEN b.n>1 THEN 'ambiguous' ELSE 'unknown' END status
    FROM wells w JOIN assignments a
      ON w.cell=a.cell AND w.modality=a.modality AND w.perturbation=a.perturbation
      AND w.timepoint=a.timepoint AND w.target=a.target AND w.timecode=a.timecode
    LEFT JOIN (SELECT plate, COUNT(DISTINCT NULLIF(batch,'')) n, MIN(NULLIF(batch,'')) batch
               FROM plate_batches GROUP BY plate) b ON w.plate=b.plate
    WHERE w.plate=w.barcode;
    """)
    def scalar(q):
        return db.execute(q).fetchone()[0]
    joined=scalar("SELECT COUNT(*) FROM source_join")
    assert joined==15275==report["counts"]["well_records"]
    assert scalar("SELECT COUNT(*) FROM (SELECT DISTINCT plate,well FROM source_join)")==joined
    expressions={"plates":"plate","known_batches":"batch","cell_lines":"cell","modalities":"modality",
                 "perturbations":"modality,perturbation","declared_targets":"target",
                 "contexts":"cell,modality,perturbation,timepoint"}
    for kind,expr in expressions.items():
        condition=(" WHERE batch IS NOT NULL" if kind=="known_batches" else
                   " WHERE target IS NOT NULL" if kind=="declared_targets" else "")
        base=" FROM source_join"+condition
        assert scalar(f"SELECT COUNT(*) FROM (SELECT DISTINCT {expr}{base})")==report["counts"][kind]
        aggregate=f"SELECT {expr}, COUNT(DISTINCT split) partitions,COUNT(*) n{base} GROUP BY {expr} HAVING partitions>1"
        overlap=report["split_plan"]["overlap_by_unit"][kind]
        assert scalar(f"SELECT COUNT(*) FROM ({aggregate})")==overlap["shared_units"]
        assert scalar(f"SELECT COALESCE(SUM(n),0) FROM ({aggregate})")==overlap["well_records_in_shared_units"]
        for a,b in (("train","validation"),("train","test"),("validation","test")):
            both=base+(" AND " if condition else " WHERE ")+f"split IN ('{a}','{b}')"
            assert scalar(f"SELECT COUNT(*) FROM (SELECT {expr}{both} GROUP BY {expr} HAVING COUNT(DISTINCT split)=2)")==overlap[f"{a}_{b}"]
    for status in ("known","unknown","ambiguous"):
        if status!="known":
            assert scalar(f"SELECT COUNT(*) FROM source_join WHERE status='{status}'")==report["counts"][f"wells_with_{status}_batch"]
            assert scalar(f"SELECT COUNT(DISTINCT plate) FROM source_join WHERE status='{status}'")==report["counts"][f"plates_with_{status}_batch"]
    for split in ("train","validation","test"):
        assert scalar(f"SELECT COUNT(*) FROM source_join WHERE split='{split}'")==report["split_plan"]["split_summary"][split]["well_records"]
    print(json.dumps({"verified_well_records":joined,"verified_identity_namespaces":len(expressions)}))
    db.close()


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",choices=("prepare","verify"))
    p.add_argument("--source",required=True,type=Path)
    p.add_argument("--output",type=Path)
    p.add_argument("--report",type=Path)
    a=p.parse_args()
    if a.stage=="prepare": prepare(a.source,a.output)
    else: verify(a.source,a.report)
