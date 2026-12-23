"""Reproduce aggregate metadata checks on the original publisher archive."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import zipfile

from finder_audit.camtrap_dp import audit_camtrap_dp, REQUIRED, OPTIONAL
from finder_audit.provenance import file_sha256

ARCHIVE_SHA="699b9739b91a3639938d101d988303f3ab93de79b38c98018cdbe8b6f633c781"
NAMES=("datapackage.json","deployments.csv","media.csv","observations.csv")
SCHEMA_SHA={
    "gbif-deployments.json":"359d9525bbbcd6c2f088cfead6bbbd4f61228a6f4dfa3750550f1bc99a66f5cd",
    "gbif-media.json":"ef0368244ece7363051ce3ed940112704d660a46371cf62186d7c17d8085caea",
    "gbif-observations.json":"4321eaaf5e9a6629b51d293a35015527efd09eb06d11aa6d4147a40472b426f4",
    "gbif-profile.json":"016fbc0a143434121340b9a2742cd82a2e4b489e316b73457b14a1ac9977a7c7",
    "tdwg-deployments.json":"2893074dbc0a2331f038bca22626cfdc65614c7d2009df908adbb403281f4dfa",
    "tdwg-media.json":"79b3acb6e4431dd748829364b6df17c120774127a0091b9eaa7a012d9fae3867",
    "tdwg-observations.json":"b008021a15c575f38468f511d8a3fd6468d2a670c952f3914481fb3379e6232a",
    "tdwg-profile.json":"daea4da7d64531e17986daad30bd3852701c7326a79b1b5e49a213c5489a8652",
}


def compare_schemas(root):
    source={name:file_sha256(root/name) for name in SCHEMA_SHA}
    if source!=SCHEMA_SHA:
        raise ValueError("Schema snapshot differs from reviewed bytes")
    result={}
    for table in ("deployments","media","observations"):
        gbif,tdwg=[json.loads((root/f"{family}-{table}.json").read_bytes()) for family in ("gbif","tdwg")]
        def fields(d):
            return {r["name"]:{k:v for k,v in r.items() if k not in ("title","description","example","examples")}
                    for r in d["fields"]}
        g,t=fields(gbif),fields(tdwg)
        consumed=REQUIRED[table]|OPTIONAL[table]
        result[table]={
            "consumed_field_count":len(consumed),
            "matching_consumed_field_definitions":sum(k in g and k in t and g[k]==t[k] for k in consumed),
            "primary_key_equal":gbif.get("primaryKey")==tdwg.get("primaryKey"),
            "foreign_keys_equal":gbif.get("foreignKeys")==tdwg.get("foreignKeys"),
            "missing_values_gbif":gbif.get("missingValues"),
            "missing_values_tdwg":tdwg.get("missingValues"),
        }
    return {"schema_sha256":source,"comparison":result}


def materialize(archive,output):
    if file_sha256(archive)!=ARCHIVE_SHA:
        raise ValueError("Publisher archive checksum mismatch")
    output.mkdir(parents=True,exist_ok=False)
    with zipfile.ZipFile(archive) as z:
        if len(z.namelist())!=len(NAMES) or set(z.namelist())!=set(NAMES):
            raise ValueError("Unexpected archive members")
        for name in NAMES:
            if z.getinfo(name).file_size>64*1024**2:
                raise ValueError("Oversized metadata member")
            (output/name).write_bytes(z.read(name))
    return output/"datapackage.json"


def assignment(rows,kind,path):
    field={"deployment":"deploymentID","location":"locationID"}[kind]
    keys={r[field] for r in rows}
    if "" in keys:
        raise ValueError("Missing assignment identity")
    ordered=sorted(keys,key=lambda k:(hashlib.sha256(f"42:{kind}:{k}".encode()).hexdigest(),k))
    n=len(ordered); train=n*3//5; val=n//5
    plan={k:("train" if i<train else "validation" if i<train+val else "test") for i,k in enumerate(ordered)}
    with path.open("x",encoding="utf-8",newline="") as f:
        w=csv.writer(f);w.writerow(("deploymentID","split"))
        for row in rows:w.writerow((row["deploymentID"],plan[row[field]]))
    return dict(Counter(plan.values()))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--archive",required=True,type=Path)
    p.add_argument("--work",required=True,type=Path)
    p.add_argument("--schemas",type=Path,help="Optional reviewed local schema snapshot")
    p.add_argument("--output",required=True,type=Path)
    args=p.parse_args()
    package=materialize(args.archive,args.work)
    result={"archive_sha256":ARCHIVE_SHA,"scope":"independent_publisher_metadata_only",
            "preflight":audit_camtrap_dp(package)}
    with (args.work/"deployments.csv").open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    for kind in ("deployment","location"):
        path=args.work/f"{kind}-split-private.csv"
        support=assignment(rows,kind,path)
        report=audit_camtrap_dp(package,path)
        result[kind+"_assignment"]={"key_support":support,
                                   "plan_sha256":report["source_sha256"]["splits"],
                                   "split_plan":report["split_plan"]}
    if args.schemas:
        result["schema_review"]=compare_schemas(args.schemas)
    with args.output.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2);f.write("\n")


if __name__=="__main__":
    main()
