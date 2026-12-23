"""Run the independent geometry mode as a fixed Copydays regression."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from evaluate_copydays import ARCHIVES, read_archive, labelled_pairs, measure
from finder_audit.geometric_duplicates import geometric_candidates
from finder_audit.provenance import file_sha256


def experiment(original,strong):
    paths={"original":Path(original),"strong":Path(strong)}
    sources={}
    for name,path in paths.items():
        count,size,digest=ARCHIVES[name]
        if path.stat().st_size!=size or file_sha256(path)!=digest:
            raise ValueError("Archive does not match fixed input size and SHA-256")
        sources[name]={"sha256":digest,"size_bytes":size,"images":count}
    with TemporaryDirectory(prefix="finder-copydays-geometry-") as root:
        root=Path(root)
        refs=read_archive(paths["original"],root/"original",ARCHIVES["original"][0],"train")
        queries=read_archive(paths["strong"],root/"strong",ARCHIVES["strong"][0],"test")
        positives=labelled_pairs(refs,queries)
        pair_count=len(refs)*len(queries)
        result=geometric_candidates(refs+queries,max_pairs=100_000,max_matches=100_000)
        if not result["search_complete"] or result["processed_pairs"]!=pair_count:
            raise ValueError("Geometry regression incomplete")
        edges={(r["first_sample"],r["second_sample"]) for r in result.pop("candidates")}
        if len(edges)!=result["candidate_count"] or any(not (1<=a<=len(refs)<b<=len(refs)+len(queries)) for a,b in edges):
            raise ValueError("Invalid candidate support")
    return {"scope":"copydays_regression_not_independent","archives":sources,
            "geometry":result,"metrics":measure(edges,positives,pair_count)}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--original",type=Path,required=True)
    p.add_argument("--strong",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    result=experiment(args.original,args.strong)
    with args.output.open("x",encoding="utf-8") as f:
        json.dump(result,f,indent=2)
        f.write("\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
