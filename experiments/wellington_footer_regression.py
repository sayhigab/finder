"""Paired explicit footer-mask regression on the previous Wellington cohort."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
from PIL import Image
from finder_audit.core import Sample
from finder_audit.geometric_duplicates import geometric_candidates
from finder_audit.provenance import stable_digest
from wellington_geometry import metadata, select, fetch_one, transformed, exact_pixel_overlap

COHORT="839399cade9084ed922ba330d16f9bf12e119b09638e65ac1d1f38f6f996676c"
SOURCE="dd344c16054ece2848061963248600256e72f1f1a811cf0c82d6e505994dad49"
REGION=(0,.9,1,1)


def experiment(metadata_path,work):
    rows=select(metadata(metadata_path))
    if stable_digest(rows)!=COHORT:
        raise ValueError("Cohort differs from published Wellington selection")
    work.mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(max_workers=8) as pool:
        files=list(pool.map(fetch_one,((i,r,work) for i,r in enumerate(rows,1))))
    if stable_digest([f[1] for f in files])!=SOURCE or len({f[2] for f in files})!=48:
        raise ValueError("Source images differ from published byte inventory")
    refs,queries=[],[]
    for i,(row,(path,_,_)) in enumerate(zip(rows,files),1):
        group=f"location-{(i-1)//4+1:02d}"
        event=f"event-{i:03d}"
        refs.append(Sample(path,"source","train",group,event,(0,0,row["width"],row["height"])))
        qpath=work/f"query-{i:03d}.jpg"
        with Image.open(path) as im:
            query,options=transformed(im.convert("RGB"),"half_jpeg25")
            query.save(qpath,**options)
            queries.append(Sample(qpath,"source","test",group,event,(0,0,*query.size)))
    positive={(i,48+i) for i in range(1,49)}
    within={(i,48+j) for i,a in enumerate(refs,1) for j,b in enumerate(queries,1)
            if a.group==b.group and i!=j}
    across={(i,48+j) for i,a in enumerate(refs,1) for j,b in enumerate(queries,1)
            if a.group!=b.group}
    support={"known_copy":positive,"other_source_within_location":within,"other_source_across_location":across}
    edges={}
    results={}
    for mode,regions in (("full_image",()),("exclude_bottom_decile",(REGION,))):
        run=geometric_candidates(refs+queries,max_pairs=100_000,max_matches=100_000,exclude_regions=regions)
        if not run["search_complete"] or run["processed_pairs"]!=2304:
            raise ValueError("Incomplete regression scan")
        found={(r["first_sample"],r["second_sample"]) for r in run.pop("candidates")}
        if len(found)!=run["candidate_count"] or not found<=positive|within|across:
            raise ValueError("Invalid pair set")
        edges[mode]=found
        results[mode]={"search":run,**{k:{"pairs":len(v),"returned":len(v&found)} for k,v in support.items()}}
    a,b=edges["full_image"],edges["exclude_bottom_decile"]
    changes={k:{"retained":len(v&a&b),"added":len(v&(b-a)),"removed":len(v&(a-b))}
             for k,v in support.items()}
    return {"scope":"wellington_footer_regression_not_independent","cohort_sha256":COHORT,
            "ordered_source_sha256_digest":SOURCE,"transform":"half_jpeg25",
            "exact_pixel_overlap":exact_pixel_overlap(refs,queries),
            "results":results,"paired_changes":changes}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--metadata",type=Path,required=True)
    p.add_argument("--work",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    result=experiment(args.metadata,args.work)
    with args.output.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2);f.write("\n")
    print(json.dumps(result,indent=2))
