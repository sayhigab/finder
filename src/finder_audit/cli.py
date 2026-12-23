import argparse
import importlib
from pathlib import Path
from .core import audit,load_manifest
from .report import write_report
from .provenance import record_run,stable_digest,file_sha256
import inspect
import json

def main(argv=None):
    p=argparse.ArgumentParser(prog="finder-audit")
    subs=p.add_subparsers(dest="command",required=True)
    demo=subs.add_parser("demo",help="Train two classifiers on synthetic images")
    run=subs.add_parser("audit",help="Evaluate a manifest using a trusted Python predictor")
    run.add_argument("--manifest",required=True,type=Path)
    run.add_argument("--predictor",required=True,help="Trusted importable module:function")
    run.add_argument("--model-artifact",type=Path,help="Optional local model file to hash for run provenance")
    run.add_argument("--near-duplicates",action="store_true",help="Find bounded perceptual cross-split candidates")
    scan=subs.add_parser("scan",help="Audit split integrity without a model and export a review queue")
    scan.add_argument("--manifest",required=True,type=Path)
    wilds=subs.add_parser("iwildcam",help="Audit official WILDS iWildCam metadata (no photos needed)")
    wilds.add_argument("--metadata",required=True,type=Path)
    review=subs.add_parser("review",help="Validate human decisions against the original scan")
    review.add_argument("--scan",required=True,type=Path)
    review.add_argument("--review",required=True,type=Path)
    for sub in (run,scan):
        sub.add_argument("--near-threshold",type=int,choices=range(9),default=6,
                         help="Maximum Hamming distance (0–8, default 6)")
        sub.add_argument("--near-max-comparisons",type=int,default=2_000_000)
        sub.add_argument("--near-max-matches",type=int,default=1000)
        sub.add_argument("--near-method",choices=("dhash","phash"),default="dhash")
        sub.add_argument("--near-rank-secondary",action="store_true",
                         help="Rank candidates with a second hash (does not filter primary matches)")
    for sub in (demo,run,scan,wilds,review):
        sub.add_argument("--output",required=True,type=Path)
        sub.add_argument("--seed",default=42,type=int)
    args=p.parse_args(argv)
    if args.output.exists(): p.error("Output already exists; choose a new directory")
    if args.command in ("audit","scan") and (args.near_max_comparisons<1 or args.near_max_matches<1):
        p.error("Near-duplicate budgets must be positive")
    config={"command":args.command,"seed":args.seed}
    if args.command in ("audit","scan"):
        config.update({"near_threshold":args.near_threshold,
            "near_method":args.near_method,"near_rank_secondary":args.near_rank_secondary,
            "near_max_comparisons":args.near_max_comparisons,"near_max_matches":args.near_max_matches})
    if args.command=="audit":
        module,sep,function=args.predictor.partition(":")
        if not sep or not module or not function: p.error("Predictor must be module:function")
        config.update({"near_duplicates":args.near_duplicates,
                       "predictor_identifier_sha256":stable_digest(args.predictor)})
    if args.command=="review": config["review_sha256"]=file_sha256(args.review)
    with record_run(args.output,config,manifest=getattr(args,"manifest",getattr(args,"metadata",getattr(args,"scan",None))),
                    model_artifact=getattr(args,"model_artifact",None)) as record:
        if args.command=="demo":
            from .demo import benchmark
            results=benchmark(args.output/"synthetic",args.seed)
        elif args.command=="review":
            from .review import summarize_review
            result=summarize_review(args.scan,args.review)
            (args.output/"review_summary.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            print(f"Review summary: {args.output/'review_summary.json'}")
            return
        elif args.command=="iwildcam":
            from .iwildcam import audit_iwildcam_metadata
            result=audit_iwildcam_metadata(args.metadata)
            (args.output/"iwildcam.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            print(f"Metadata audit: {args.output/'iwildcam.json'}")
            return
        elif args.command=="scan":
            from .dataset_scan import scan_dataset,write_scan
            result=scan_dataset(load_manifest(args.manifest),method=args.near_method,
                threshold=args.near_threshold,rank_secondary=args.near_rank_secondary,
                max_comparisons=args.near_max_comparisons,max_matches=args.near_max_matches)
            print(f"Dataset scan: {write_scan(result,args.output)}")
            print(f"Manual review: {args.output/'review.csv'}")
            return
        else:
            predict=getattr(importlib.import_module(module),function)
            try: source_file=inspect.getsourcefile(predict)
            except TypeError: source_file=None
            if source_file and Path(source_file).is_file():
                record["predictor_source_sha256"]=file_sha256(source_file)
            results={"custom_model":audit(load_manifest(args.manifest),predict,args.seed,
                near_duplicates=args.near_duplicates,near_threshold=args.near_threshold,
                near_max_comparisons=args.near_max_comparisons,near_max_matches=args.near_max_matches,
                near_method=args.near_method,near_rank_secondary=args.near_rank_secondary)}
        write_report(results,args.output)
        print(f"Report: {args.output/'report.html'}")

if __name__=="__main__": main()
