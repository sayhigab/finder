import argparse
import importlib
from pathlib import Path
from .core import audit,load_manifest
from .report import write_report

def main(argv=None):
    p=argparse.ArgumentParser(prog="finder-audit")
    subs=p.add_subparsers(dest="command",required=True)
    demo=subs.add_parser("demo",help="Train two classifiers on synthetic images")
    run=subs.add_parser("audit",help="Evaluate a manifest using a trusted Python predictor")
    run.add_argument("--manifest",required=True,type=Path)
    run.add_argument("--predictor",required=True,help="Trusted importable module:function")
    run.add_argument("--near-duplicates",action="store_true",help="Find bounded perceptual cross-split candidates")
    run.add_argument("--near-threshold",type=int,choices=range(9),default=6,
                     help="Maximum Hamming distance (0–8, default 6)")
    run.add_argument("--near-max-comparisons",type=int,default=2_000_000)
    run.add_argument("--near-max-matches",type=int,default=1000)
    for sub in (demo,run):
        sub.add_argument("--output",required=True,type=Path)
        sub.add_argument("--seed",default=42,type=int)
    args=p.parse_args(argv)
    if args.output.exists(): p.error("Output already exists; choose a new directory")
    if args.command=="demo":
        from .demo import benchmark
        args.output.mkdir(parents=True)
        results=benchmark(args.output/"synthetic",args.seed)
    else:
        if args.near_max_comparisons < 1 or args.near_max_matches < 1:
            p.error("Near-duplicate budgets must be positive")
        module,sep,function=args.predictor.partition(":")
        if not sep or not module or not function: p.error("Predictor must be module:function")
        predict=getattr(importlib.import_module(module),function)
        results={"custom_model":audit(load_manifest(args.manifest),predict,args.seed,
            near_duplicates=args.near_duplicates,near_threshold=args.near_threshold,
            near_max_comparisons=args.near_max_comparisons,near_max_matches=args.near_max_matches)}
    write_report(results,args.output)
    print(f"Report: {args.output/'report.html'}")

if __name__=="__main__": main()
