import argparse
import importlib
from pathlib import Path
from .core import audit,load_manifest
from . import __version__
from .report import write_report
from .provenance import record_run,stable_digest,file_sha256,load_completed_audit,scan_inputs,verify_scan_inputs
import inspect
import json

def main(argv=None):
    p=argparse.ArgumentParser(prog="finder-audit")
    p.add_argument("--version",action="version",version=f"%(prog)s {__version__}")
    subs=p.add_subparsers(dest="command",required=True)
    demo=subs.add_parser("demo",help="Train two classifiers on synthetic images")
    run=subs.add_parser("audit",help="Evaluate a manifest using a trusted local classifier")
    run.add_argument("--manifest",required=True,type=Path)
    source=run.add_mutually_exclusive_group(required=True)
    source.add_argument("--predictor",help="Trusted importable module:function")
    source.add_argument("--onnx-model",type=Path,help="Trusted local ONNX file, CPU inference")
    source.add_argument("--torchscript-model",type=Path,help="Trusted legacy TorchScript file, CPU inference (PyTorch <2.16)")
    source.add_argument("--torch-export-model",type=Path,help="Trusted local torch.export .pt2 file, CPU inference")
    run.add_argument("--model-config",type=Path,help="Required JSON config for built-in model adapters")
    run.add_argument("--model-artifact",type=Path,help="Optional local model file to hash for run provenance")
    run.add_argument("--near-duplicates",action="store_true",help="Find bounded perceptual cross-split candidates")
    position=subs.add_parser("position-audit",help="Compare complete test events after controlled whole-content translations")
    position.add_argument("--manifest",required=True,type=Path)
    position_source=position.add_mutually_exclusive_group(required=True)
    position_source.add_argument("--predictor",help="Trusted importable module:function returning full class probabilities")
    position_source.add_argument("--onnx-model",type=Path,help="Trusted local ONNX file, CPU inference")
    position_source.add_argument("--torchscript-model",type=Path,help="Trusted legacy TorchScript file (PyTorch <2.16)")
    position_source.add_argument("--torch-export-model",type=Path,help="Trusted local torch.export .pt2 file")
    position.add_argument("--model-config",type=Path)
    position.add_argument("--model-artifact",type=Path)
    position.add_argument("--canvas",required=True,nargs=2,type=int,metavar=("WIDTH","HEIGHT"))
    position.add_argument("--shift",required=True,nargs=2,type=int,metavar=("X","Y"))
    position.add_argument("--fill",required=True,type=int,help="Explicit grayscale padding value 0–255")
    position.add_argument("--max-inferences",type=int,default=6000)
    scan=subs.add_parser("scan",help="Audit split integrity without a model and export a review queue")
    scan.add_argument("--manifest",required=True,type=Path)
    geometry=subs.add_parser("scan-geometry",help="Find shared local image regions across splits (optional geometry extra)")
    geometry.add_argument("--manifest",required=True,type=Path)
    geometry.add_argument("--max-pairs",type=int,default=10_000)
    geometry.add_argument("--max-matches",type=int,default=1000)
    geometry.add_argument("--exclude-region",nargs=4,action="append",type=float,default=[],
                          metavar=("X0","Y0","X1","Y1"),
                          help="Explicit normalized rectangle applied to all geometry images; repeat up to four times")
    wilds=subs.add_parser("iwildcam",help="Audit official WILDS iWildCam metadata (no photos needed)")
    wilds.add_argument("--metadata",required=True,type=Path)
    cct=subs.add_parser("coco-camtrap",help="Audit local COCO Camera Traps metadata and optional split")
    cct.add_argument("--metadata",required=True,type=Path)
    cct.add_argument("--split-plan",type=Path,help="Optional image_id,split CSV")
    camtrap=subs.add_parser("camtrap-dp",help="Preflight local TDWG/GBIF Camtrap DP metadata; no images")
    camtrap.add_argument("--package",required=True,type=Path,help="Local datapackage.json")
    camtrap.add_argument("--split-plan",type=Path,help="Optional CSV assigning each deploymentID to a split")
    temporal_components=subs.add_parser("event-temporal-components",help="Group nearby events transitively for review; never assign or remove records")
    temporal_components.add_argument("--metadata",required=True,type=Path)
    temporal_components.add_argument("--gap-seconds",required=True,type=int,help="Explicit inclusive gap; no default")
    temporal_components.add_argument("--private-review",action="store_true",help="Write a private, linkable input-row-ordinal review CSV")
    chronology=subs.add_parser("event-chronology",help="Audit training support before an unchanged declared test window")
    chronology.add_argument("--metadata",required=True,type=Path)
    chronology.add_argument("--labels",type=Path,help="Optional exact event_id,label CSV (blank for unknown)")
    chronology.add_argument("--gap-seconds",required=True,type=int,action="append",help="Inclusive exclusion gap; repeat up to 32 times")
    temporal=subs.add_parser("event-temporal",help="Audit declared event interval proximity across partitions; no photos")
    temporal.add_argument("--metadata",required=True,type=Path,help="Event/group/split and explicit clock interval CSV")
    paired_events=subs.add_parser("paired-event-predictions",help="Compare two complete prediction files on exactly one fixed event test set")
    paired_events.add_argument("--metadata",required=True,type=Path,help="Fixed event_id,stratum,label CSV")
    paired_events.add_argument("--first",required=True,type=Path,help="First event_id,prediction CSV")
    paired_events.add_argument("--second",required=True,type=Path,help="Second event_id,prediction CSV")
    paired_events.add_argument("--class-support",action="store_true",help="Include anonymous class-balanced recall and prediction support")
    paired_sequences=subs.add_parser("paired-sequence-scores",help="Compare two complete frame probability exports on fixed test events")
    paired_sequences.add_argument("--metadata",required=True,type=Path,help="Declared event/group/split/label CSV")
    paired_sequences.add_argument("--frames",required=True,type=Path,help="Complete frame/event membership CSV")
    paired_sequences.add_argument("--first",required=True,type=Path,help="First complete frame probability CSV")
    paired_sequences.add_argument("--second",required=True,type=Path,help="Second complete frame probability CSV")
    paired_sequences.add_argument("--class-order",required=True,type=Path,help="Shared explicit JSON class order")
    paired_sequences.add_argument("--class-support",action="store_true",help="Include anonymous class-balanced recall and prediction support by test scope")
    paired_sequences.add_argument("--calibration",action="store_true",help="Include descriptive pooled event probability quality by test scope")
    sequence_scores=subs.add_parser("sequence-scores",help="Evaluate event labels from complete local frame probability vectors")
    sequence_scores.add_argument("--metadata",required=True,type=Path,help="Event labels CSV")
    sequence_scores.add_argument("--frames",required=True,type=Path,help="Complete frame/event membership CSV")
    sequence_scores.add_argument("--scores",required=True,type=Path,help="Frame probability vectors CSV")
    sequence_scores.add_argument("--class-order",required=True,type=Path,help="Explicit JSON class order")
    sequence_scores.add_argument("--calibration",action="store_true",help="Include descriptive pooled event probability quality by partition")
    microscopy=subs.add_parser("microscopy-wells",help="Audit declared microscopy well, plate and batch splits; no images")
    microscopy.add_argument("--metadata",required=True,type=Path)
    acquisition=subs.add_parser("microscopy-acquisition",help="Audit declared acquisition order and session-label overlap; no images")
    acquisition.add_argument("--metadata",required=True,type=Path)
    sites=subs.add_parser("microscopy-sites",help="Audit declared well/site/channel file inventory; no images")
    sites.add_argument("--metadata",required=True,type=Path,help="Declared well plan CSV")
    sites.add_argument("--inventory",required=True,type=Path)
    sites.add_argument("--channels",required=True,type=Path,help="Explicit expected channel IDs CSV")
    tiffs=subs.add_parser("microscopy-tiffs",help="Decode explicitly selected local TIFF channels without conversion")
    tiffs.add_argument("--metadata",required=True,type=Path,help="Selected local TIFF manifest")
    tiffs.add_argument("--channels",required=True,type=Path)
    tiffs.add_argument("--image-root",required=True,type=Path)
    tensors=subs.add_parser("microscopy-tensors",help="Validate explicit local multichannel float32 tensor preparation")
    tensors.add_argument("--metadata",required=True,type=Path,help="Selected local TIFF manifest")
    tensors.add_argument("--contract",required=True,type=Path,help="Ordered channel and scaling contract JSON")
    tensors.add_argument("--image-root",required=True,type=Path)
    micro_model=subs.add_parser("microscopy-onnx",help="Check a trusted local ONNX classifier on prepared multichannel tensors")
    micro_model.add_argument("--metadata",required=True,type=Path)
    micro_model.add_argument("--contract",required=True,type=Path)
    micro_model.add_argument("--image-root",required=True,type=Path)
    micro_model.add_argument("--onnx-model",required=True,type=Path)
    micro_model.add_argument("--model-config",required=True,type=Path)
    micro_model.add_argument("--trusted-local-model",action="store_true",required=True)
    ablation=subs.add_parser("microscopy-ablation",help="Paired sensitivity to declared single-channel replacement on a trusted local model")
    ablation.add_argument("--metadata",required=True,type=Path)
    ablation.add_argument("--contract",required=True,type=Path)
    ablation.add_argument("--image-root",required=True,type=Path)
    ablation.add_argument("--onnx-model",required=True,type=Path)
    ablation.add_argument("--model-config",required=True,type=Path)
    ablation.add_argument("--baseline",required=True,type=Path)
    ablation.add_argument("--max-inferences",type=int,default=4096)
    ablation.add_argument("--trusted-local-model",action="store_true",required=True)
    importer=subs.add_parser("import-camtrap-dp",help="Convert explicitly mapped local Camtrap DP images")
    importer.add_argument("--package",required=True,type=Path)
    importer.add_argument("--split-plan",required=True,type=Path)
    importer.add_argument("--image-map",required=True,type=Path,help="Reviewed CSV: mediaID,image")
    importer.add_argument("--image-root",required=True,type=Path,help="Root of trusted local images")
    cct_import=subs.add_parser("import-coco-camtrap",help="Convert explicitly reviewed local CCT images")
    cct_import.add_argument("--metadata",required=True,type=Path)
    cct_import.add_argument("--split-plan",required=True,type=Path)
    cct_import.add_argument("--image-map",required=True,type=Path,help="Reviewed CSV: image_id,image,category_id")
    cct_import.add_argument("--image-root",required=True,type=Path)
    cct_import.add_argument("--reviewed-local-images",action="store_true",required=True,
                            help="Confirm local use permission and animal-only image/label review")
    cct_import.add_argument("--allow-verified-primary-mpo",action="store_true",
                            help="Allow reviewed MPO with tagged primary and smaller thumbnail; retain original bytes")
    review=subs.add_parser("review",help="Validate human decisions against the original scan")
    review.add_argument("--scan",required=True,type=Path)
    review.add_argument("--review",required=True,type=Path)
    candidate_support=subs.add_parser("candidate-support",help="Summarize verified cross-split candidates by declared event")
    candidate_support.add_argument("--run",required=True,type=Path)
    candidate_support.add_argument("--manifest",required=True,type=Path)
    candidate_support.add_argument("--review",type=Path,help="Optional complete queue with supplied review decisions")
    candidate_support.add_argument("--clock",type=Path,help="Optional complete scoped event clock CSV")
    candidate_support.add_argument("--output",required=True,type=Path)
    candidate_support.add_argument("--report-locale",choices=("en","pt-BR"),default="en")
    visual=subs.add_parser("visual-review",help="Create a private offline candidate review page with image thumbnails")
    visual.add_argument("--run",required=True,type=Path)
    visual.add_argument("--manifest",required=True,type=Path)
    visual.add_argument("--output",required=True,type=Path)
    visual.add_argument("--include-images",action="store_true",required=True,
                        help="Acknowledge that the HTML will contain private image content")
    visual.add_argument("--locale",choices=("en","pt-BR"),default="en")
    visual.add_argument("--offset",type=int,default=0)
    visual.add_argument("--limit",type=int,default=50)
    visual.add_argument("--previous-review",type=Path)
    export=subs.add_parser("export-mlflow",help="Export verified aggregate audit metrics to a local MLflow database")
    export.add_argument("--run",required=True,type=Path,help="Existing finished Finder audit/demo directory")
    export.add_argument("--store",required=True,type=Path,help="Separate local folder for the SQLite database")
    render=subs.add_parser("render-report",help="Re-render a finished audit without loading a model")
    render.add_argument("--run",required=True,type=Path,help="Existing finished audit/demo directory")
    render.add_argument("--output",required=True,type=Path)
    mrender=subs.add_parser("render-metadata-report",help="Re-render a completed metadata audit without reopening source data")
    mrender.add_argument("--run",required=True,type=Path)
    mrender.add_argument("--output",required=True,type=Path)
    for sub in (position,wilds,cct,camtrap,temporal,temporal_components,chronology,paired_events,paired_sequences,sequence_scores,microscopy,acquisition,sites,tiffs,tensors,micro_model,ablation,mrender):
        sub.add_argument("--report-locale",choices=("en","pt-BR"),default="en")
    for sub in (demo,run,render):
        sub.add_argument("--report-locale",choices=("en","pt-BR"),default="en",
                         help="Offline HTML language; JSON keys are unchanged")
        sub.add_argument("--report-summary-only",action="store_true",
                         help="Hide per-camera and per-class breakdowns in HTML only")
    for sub in (run,scan):
        sub.add_argument("--near-threshold",type=int,choices=range(9),default=6,
                         help="Maximum Hamming distance (0–8, default 6)")
        sub.add_argument("--near-max-comparisons",type=int,default=2_000_000)
        sub.add_argument("--near-max-matches",type=int,default=1000)
        sub.add_argument("--near-method",choices=("dhash","phash"),default="dhash")
        sub.add_argument("--near-rank-secondary",action="store_true",
                         help="Rank candidates with a second hash (does not filter primary matches)")
    for sub in (demo,run,position,scan,geometry,wilds,cct,camtrap,temporal,temporal_components,chronology,paired_events,paired_sequences,sequence_scores,microscopy,acquisition,sites,tiffs,tensors,micro_model,ablation,importer,cct_import,review):
        sub.add_argument("--output",required=True,type=Path)
        sub.add_argument("--seed",default=42,type=int)
    naso=subs.add_parser("naso-manifest",help="Audit the private Naso preregistration and metadata; no images")
    naso.add_argument("--manifest",required=True,type=Path)
    naso.add_argument("--plan",required=True,type=Path)
    naso.add_argument("--output",required=True,type=Path)
    acanthurus=subs.add_parser("acanthurus-manifest",help="Audit prospective Acanthurus BR metadata; no images")
    acanthurus.add_argument("--manifest",required=True,type=Path)
    acanthurus.add_argument("--plan",required=True,type=Path)
    acanthurus.add_argument("--output",required=True,type=Path)
    naso_reconcile=subs.add_parser("naso-reconcile",help="Compare private blind reader declarations; aggregate counts only")
    naso_reconcile.add_argument("--reader-a",required=True,type=Path)
    naso_reconcile.add_argument("--reader-b",required=True,type=Path)
    naso_reconcile.add_argument("--output",required=True,type=Path)
    naso_field=subs.add_parser("naso-field-manifest",help="Audit prospective field-only Naso metadata; no images")
    naso_field.add_argument("--manifest",required=True,type=Path)
    naso_field.add_argument("--plan",required=True,type=Path)
    naso_field.add_argument("--rationale",required=True,type=Path)
    naso_field.add_argument("--output",required=True,type=Path)
    naso_witness=subs.add_parser("naso-field-witness",help="Reproduce the 15-bank metadata witness; no images")
    witness_source=naso_witness.add_mutually_exclusive_group(required=True)
    witness_source.add_argument("--metadata",type=Path)
    witness_source.add_argument("--fetch-public-metadata",action="store_true")
    naso_witness.add_argument("--allow-snapshot-drift",action="store_true")
    naso_witness.add_argument("--private-manifest",type=Path)
    naso_witness.add_argument("--hmac-key",type=Path)
    naso_witness.add_argument("--output",required=True,type=Path)
    from .naso_field_head import add_arguments as add_field_head_args
    naso_head=subs.add_parser("naso-field-head",help="Offline unvalidated Naso F1 score inspection; always abstains")
    add_field_head_args(naso_head)
    from .taxonomic_context import add_arguments as add_taxonomic_context_args
    taxonomic_context=subs.add_parser("taxonomic-context",help="Read-only documentary context for exact accepted species")
    add_taxonomic_context_args(taxonomic_context)
    from .taxonomic_compare import add_arguments as add_taxonomic_compare_args
    taxonomic_compare=subs.add_parser("taxonomic-compare",help="Manual observation versus exact documentary value; not identification")
    add_taxonomic_compare_args(taxonomic_compare)
    args=p.parse_args(argv)
    if args.command=="taxonomic-compare":
        from .taxonomic_compare import run_cli
        run_cli(taxonomic_compare,args)
        return
    if args.command=="taxonomic-context":
        from .taxonomic_context import run_cli
        run_cli(taxonomic_context,args)
        return
    if args.command=="naso-field-head":
        from .naso_field_head import run_cli
        run_cli(naso_head,args)
        return
    if args.command=="export-mlflow":
        from .mlflow_export import export_mlflow
        ids=export_mlflow(args.run,args.store)
        print(f"Local MLflow exports: {len(ids)} run(s); database: {args.store/'finder.db'}")
        return
    if args.output.exists(): p.error("Output already exists; choose a new directory")
    if args.command=="acanthurus-manifest":
        from .acanthurus_manifest import audit_acanthurus_manifest
        try:
            config={"command":args.command,"plan_sha256":file_sha256(args.plan)}
            with record_run(args.output,config,manifest=args.manifest) as record:
                result=audit_acanthurus_manifest(args.manifest,args.plan)
                if (file_sha256(args.manifest)!=record["manifest_sha256"]
                        or file_sha256(args.plan)!=config["plan_sha256"]):
                    raise ValueError("Acanthurus manifest or plan changed during audit")
                (args.output/"acanthurus_manifest.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
        except OSError:
            raise ValueError("Cannot read or write private Acanthurus audit files") from None
        print(f"Acanthurus metadata gate: {result['metadata_gate']}; aggregate report written")
        return
    if args.command=="naso-manifest":
        from .naso_manifest import audit_naso_manifest
        config={"command":args.command,"plan_sha256":file_sha256(args.plan)}
        with record_run(args.output,config,manifest=args.manifest) as record:
            result=audit_naso_manifest(args.manifest,args.plan)
            if (file_sha256(args.manifest)!=record["manifest_sha256"]
                    or file_sha256(args.plan)!=config["plan_sha256"]):
                raise ValueError("Naso manifest or plan changed during audit")
            (args.output/"naso_manifest.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
        print(f"Naso metadata gate: {result['metadata_gate']}; aggregate report written")
        return
    if args.command=="naso-field-witness":
        from .naso_field_witness import (load_local_snapshot,fetch_public_snapshot,audit_witness,
                                         validate_private_paths,write_private_candidate_manifest)
        if (args.private_manifest is None)!=(args.hmac_key is None):
            p.error("Private manifest and separate HMAC key paths must be provided together")
        if args.private_manifest is not None:
            validate_private_paths(args.private_manifest,args.hmac_key,args.output)
        config={"command":args.command,"source":"fetch_public_metadata" if args.fetch_public_metadata else "local_snapshot",
                "allow_snapshot_drift":args.allow_snapshot_drift,
                "private_candidate_export_requested":args.private_manifest is not None}
        with record_run(args.output,config,manifest=args.metadata) as record:
            snapshot=fetch_public_snapshot() if args.fetch_public_metadata else load_local_snapshot(args.metadata)
            report,graph,assignment=audit_witness(snapshot,allow_snapshot_drift=args.allow_snapshot_drift)
            record["metadata_snapshot_sha256"]=report["snapshot_sha256"]
            if args.metadata is not None and file_sha256(args.metadata)!=record["manifest_sha256"]:
                raise ValueError("Local snapshot changed during witness audit")
            if args.private_manifest is not None and report["private_candidate_export_eligible"]:
                write_private_candidate_manifest(graph,assignment,args.private_manifest,args.hmac_key,args.output)
                report["private_manifest_written"]=True
            (args.output/"naso_field_witness.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
        print("Naso field witness: aggregate metadata report written")
        return
    if args.command=="naso-field-manifest":
        from .naso_field_manifest import audit_naso_field_manifest
        config={"command":args.command,"plan_sha256":file_sha256(args.plan),
                "rationale_sha256":file_sha256(args.rationale)}
        with record_run(args.output,config,manifest=args.manifest) as record:
            result=audit_naso_field_manifest(args.manifest,args.plan,args.rationale)
            if (file_sha256(args.manifest)!=record["manifest_sha256"]
                    or file_sha256(args.plan)!=config["plan_sha256"]
                    or file_sha256(args.rationale)!=config["rationale_sha256"]):
                raise ValueError("Field-only manifest, plan or rationale changed during audit")
            (args.output/"naso_field_manifest.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
        print(f"Naso field-only metadata gate: {result['metadata_gate']}; aggregate report written")
        return
    if args.command=="naso-reconcile":
        from .naso_reconcile import reconcile_naso_readers
        config={"command":args.command,"reader_a_sha256":file_sha256(args.reader_a),
                "reader_b_sha256":file_sha256(args.reader_b)}
        with record_run(args.output,config,manifest=args.reader_a) as record:
            record["manifest_scope"]="Private reader A JSONL bytes; reader B hash in config. No image bytes."
            result=reconcile_naso_readers(args.reader_a,args.reader_b)
            if (file_sha256(args.reader_a)!=config["reader_a_sha256"]
                    or record["manifest_sha256"]!=config["reader_a_sha256"]
                    or file_sha256(args.reader_b)!=config["reader_b_sha256"]):
                raise ValueError("Reader files changed during reconciliation")
            (args.output/"naso_reconciliation.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
        print("Naso qualitative reconciliation: aggregate report written")
        return
    if args.command=="candidate-support":
        from .candidate_support import audit_candidate_support
        from .metadata_report import write_metadata_report
        if args.run.resolve() in args.output.resolve().parents:
            p.error("Choose an output outside the original scan")
        config={"command":args.command,"report_locale":args.report_locale,
                "review_supplied":args.review is not None,"clock_supplied":args.clock is not None}
        with record_run(args.output,config,manifest=args.manifest) as record:
            result=audit_candidate_support(args.run,args.manifest,args.review,args.clock)
            if result["source_sha256"]["manifest"]!=record["manifest_sha256"]:
                raise ValueError("Manifest differs from current run")
            record["metadata_source_sha256"]=result["source_sha256"]
            record["manifest_scope"]="Verified scan manifest and ordered image bytes; aggregate event support only"
            (args.output/"candidate_support.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            write_metadata_report(result,args.command,args.output,args.report_locale)
        print(f"Candidate event support: {args.output/'candidate_support.json'}")
        return
    if args.command=="visual-review":
        from .visual_review import write_visual_review
        if args.run.resolve() in args.output.resolve().parents:
            p.error("Choose an output outside the original scan")
        config={"command":"visual-review","locale":args.locale,"offset":args.offset,
                "limit":args.limit,"includes_private_images":True,
                "previous_review_sha256":file_sha256(args.previous_review) if args.previous_review else None}
        with record_run(args.output,config,manifest=args.manifest) as record:
            record["visual_review"]=write_visual_review(args.run,args.manifest,args.output,
                locale=args.locale,offset=args.offset,limit=args.limit,previous=args.previous_review)
        print(f"Private visual review: {args.output/'visual_review.html'}")
        return
    if args.command=="render-metadata-report":
        from .metadata_report import load_completed_metadata,write_metadata_report,FORMATS
        source=args.run.resolve()
        if source in args.output.resolve().parents:
            p.error("Choose an output outside the original metadata audit")
        original,result=load_completed_metadata(source)
        command=original["config"]["command"]
        config={"command":"render-metadata-report","source_run_id":original["run_id"],
                "source_config_sha256":original["config_sha256"],
                "source_metadata_report_sha256":original["artifacts"][FORMATS[command][1]]["sha256"],
                "report_locale":args.report_locale}
        with record_run(args.output,config):
            write_metadata_report(result,command,args.output,args.report_locale)
        print(f"Metadata report: {args.output/'report.html'}")
        return
    if args.command=="render-report":
        source=args.run.resolve()
        if source in args.output.resolve().parents:
            p.error("Choose an output outside the original audit")
        original,results=load_completed_audit(source)
        config={"command":"render-report","source_run_id":original["run_id"],
                "source_config_sha256":original["config_sha256"],
                "source_audit_sha256":original["artifacts"]["audit.json"]["sha256"],
                "report_locale":args.report_locale,"report_summary_only":args.report_summary_only}
        with record_run(args.output,config):
            write_report(results,args.output,locale=args.report_locale,summary_only=args.report_summary_only,
                         synthetic=original["config"]["command"]=="demo",include_json=False)
        print(f"Report: {args.output/'report.html'}")
        return
    if args.command in ("audit","scan") and (args.near_max_comparisons<1 or args.near_max_matches<1):
        p.error("Near-duplicate budgets must be positive")
    config={"command":args.command,"seed":args.seed}
    if args.command in ("demo","audit"):
        config.update({"report_locale":args.report_locale,"report_summary_only":args.report_summary_only})
    if args.command in ("audit","scan"):
        config.update({"near_threshold":args.near_threshold,
            "near_method":args.near_method,"near_rank_secondary":args.near_rank_secondary,
            "near_max_comparisons":args.near_max_comparisons,"near_max_matches":args.near_max_matches})
    if args.command in ("audit","position-audit"):
        if args.command=="audit":
            config["near_duplicates"]=args.near_duplicates
        else:
            config.update({"canvas":args.canvas,"shift":args.shift,"fill":args.fill,
                           "max_inferences":args.max_inferences,"report_locale":args.report_locale})
        if args.predictor:
            if args.model_config: p.error("--model-config is for built-in model adapters")
            module,sep,function=args.predictor.partition(":")
            if not sep or not module or not function: p.error("Predictor must be module:function")
            config.update({"predictor_backend":"python",
                           "predictor_identifier_sha256":stable_digest(args.predictor)})
        else:
            if not args.model_config: p.error("Built-in model adapters require --model-config")
            if args.model_artifact: p.error("Built-in model adapters hash their model directly; omit --model-artifact")
            args.model_artifact=args.onnx_model or args.torchscript_model or args.torch_export_model
            config.update({"predictor_backend":"onnx" if args.onnx_model else "torchscript" if args.torchscript_model else "torch_export",
                           "model_config_sha256":file_sha256(args.model_config)})
    if args.command=="scan-geometry":
        from .geometric_duplicates import normalize_regions
        try:
            args.exclude_region=normalize_regions(args.exclude_region)
        except ValueError as error:
            p.error(str(error))
        config.update({"max_pairs":args.max_pairs,"max_matches":args.max_matches})
        if args.exclude_region:
            config["exclude_regions"]=args.exclude_region
    if args.command=="review": config["review_sha256"]=file_sha256(args.review)
    if args.command=="import-coco-camtrap":
        config["reviewed_local_images"]=args.reviewed_local_images
        config["allow_verified_primary_mpo"]=args.allow_verified_primary_mpo
    if args.command in ("iwildcam","camtrap-dp","coco-camtrap","event-temporal","event-temporal-components","event-chronology","paired-event-predictions","paired-sequence-scores","sequence-scores","microscopy-wells","microscopy-acquisition","microscopy-sites","microscopy-tiffs","microscopy-tensors","microscopy-onnx","microscopy-ablation"):
        config["report_locale"]=args.report_locale
    if args.command in ("microscopy-onnx","microscopy-ablation"):
        config.update({"predictor_backend":"onnx_cpu","trusted_local_model":args.trusted_local_model})
    if args.command in ("paired-event-predictions","paired-sequence-scores") and args.class_support: config["class_support"]=True
    if args.command in ("sequence-scores","paired-sequence-scores") and args.calibration: config["calibration"]=True
    if args.command=="event-chronology": config["gap_seconds"]=sorted(args.gap_seconds)
    if args.command=="event-temporal-components":
        config.update({"gap_seconds":args.gap_seconds,"private_review":args.private_review})
    if args.command=="microscopy-ablation": config["max_inferences"]=args.max_inferences
    if args.command in ("camtrap-dp","coco-camtrap"): config["split_plan_supplied"]=args.split_plan is not None
    with record_run(args.output,config,manifest=getattr(args,"manifest",getattr(args,"metadata",getattr(args,"package",getattr(args,"scan",None)))),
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
            if file_sha256(args.metadata)!=record["manifest_sha256"]:
                raise ValueError("iWildCam metadata changed during audit")
            record["manifest_scope"]="Local iWildCam metadata; no image bytes"
            (args.output/"iwildcam.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            from .metadata_report import write_metadata_report
            write_metadata_report(result,args.command,args.output,args.report_locale)
            print(f"Metadata audit: {args.output/'iwildcam.json'}")
            print(f"Metadata report: {args.output/'report.html'}")
            return
        elif args.command=="coco-camtrap":
            from .coco_camtrap import audit_coco_camtrap
            result=audit_coco_camtrap(args.metadata,args.split_plan)
            if record["manifest_sha256"]!=result["source_sha256"]["metadata"]:
                raise ValueError("CCT metadata changed during preflight")
            record["metadata_source_sha256"]=result["source_sha256"]
            record["manifest_scope"]="Local CCT metadata; no image bytes"
            (args.output/"coco_camtrap.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            from .metadata_report import write_metadata_report
            write_metadata_report(result,args.command,args.output,args.report_locale)
            print(f"Metadata preflight: {args.output/'coco_camtrap.json'}")
            print(f"Metadata report: {args.output/'report.html'}")
            return
        elif args.command=="event-chronology":
            from .event_chronology import audit_event_chronology
            result=audit_event_chronology(args.metadata,args.gap_seconds,args.labels)
            if args.labels is not None and file_sha256(args.labels)!=result["source_sha256"]["labels"]:
                raise ValueError("Chronology labels changed during audit")
            if record["manifest_sha256"]!=result["source_sha256"]["metadata"] or file_sha256(args.metadata)!=result["source_sha256"]["metadata"]:
                raise ValueError("Chronology metadata changed during audit")
            record["metadata_source_sha256"]=result["source_sha256"]
            record["manifest_scope"]="Declared fixed train/test event intervals; metadata only"
            (args.output/"event_chronology.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            from .metadata_report import write_metadata_report
            write_metadata_report(result,args.command,args.output,args.report_locale)
            print(f"Fixed-test chronology: {args.output/'event_chronology.json'}")
            return
        elif args.command=="event-temporal-components":
            from .temporal_components import audit_temporal_components
            result,review=audit_temporal_components(args.metadata,args.gap_seconds,include_private_review=args.private_review)
            if record["manifest_sha256"]!=result["source_sha256"]["metadata"] or file_sha256(args.metadata)!=result["source_sha256"]["metadata"]:
                raise ValueError("Temporal metadata changed during component review")
            record["metadata_source_sha256"]=result["source_sha256"]
            record["manifest_scope"]="Explicit event/group/clock intervals; review only; no split assignment"
            (args.output/"temporal_components.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            if review is not None:
                import csv
                with (args.output/"temporal_component_review.csv").open("x",encoding="utf-8",newline="") as f:
                    w=csv.writer(f);w.writerow(("input_data_row","component_number","current_split","review_status"));w.writerows(review)
                print(f"Private review (linkable row ordinals): {args.output/'temporal_component_review.csv'}")
            from .metadata_report import write_metadata_report
            write_metadata_report(result,args.command,args.output,args.report_locale)
            print(f"Temporal components: {args.output/'temporal_components.json'}")
            print(f"Metadata report: {args.output/'report.html'}")
            return
        elif args.command=="event-temporal":
            from .event_temporal import audit_event_temporal
            result=audit_event_temporal(args.metadata)
            if record["manifest_sha256"]!=result["source_sha256"]["metadata"] or file_sha256(args.metadata)!=result["source_sha256"]["metadata"]:
                raise ValueError("Temporal metadata changed during audit")
            record["metadata_source_sha256"]=result["source_sha256"]
            record["manifest_scope"]="Explicit event/group/clock intervals; no images or model"
            (args.output/"event_temporal.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            from .metadata_report import write_metadata_report
            write_metadata_report(result,args.command,args.output,args.report_locale)
            print(f"Temporal audit: {args.output/'event_temporal.json'}")
            print(f"Metadata report: {args.output/'report.html'}")
            return
        elif args.command=="paired-sequence-scores":
            from .paired_sequence_scores import audit_paired_sequence_scores
            result=audit_paired_sequence_scores(args.metadata,args.frames,args.first,args.second,args.class_order,class_support=args.class_support,calibration=args.calibration)
            paths={"metadata":args.metadata,"frames":args.frames,"first_scores":args.first,"second_scores":args.second,"class_order":args.class_order}
            if record["manifest_sha256"]!=result["source_sha256"]["metadata"] or any(
                file_sha256(path)!=result["source_sha256"][key] for key,path in paths.items()):
                raise ValueError("Paired sequence input changed during evaluation")
            record["metadata_source_sha256"]=result["source_sha256"]
            record["manifest_scope"]="Explicit event labels, frame membership, common class order and two complete supplied probability exports"
            (args.output/"paired_sequence_scores.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            from .metadata_report import write_metadata_report
            write_metadata_report(result,args.command,args.output,args.report_locale)
            print(f"Paired sequence scores: {args.output/'paired_sequence_scores.json'}")
            return
        elif args.command=="paired-event-predictions":
            from .paired_event_predictions import audit_paired_event_predictions
            result=audit_paired_event_predictions(args.metadata,args.first,args.second,class_support=args.class_support)
            paths={"metadata":args.metadata,"first":args.first,"second":args.second}
            if record["manifest_sha256"]!=result["source_sha256"]["metadata"] or any(
                file_sha256(path)!=result["source_sha256"][key] for key,path in paths.items()):
                raise ValueError("Paired event input changed during evaluation")
            record["metadata_source_sha256"]=result["source_sha256"]
            record["manifest_scope"]="Fixed declared test event labels and two supplied predictions; no images or model"
            (args.output/"paired_event_predictions.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            from .metadata_report import write_metadata_report
            write_metadata_report(result,args.command,args.output,args.report_locale)
            print(f"Paired event predictions: {args.output/'paired_event_predictions.json'}")
            return
        elif args.command=="sequence-scores":
            from .sequence_scores import audit_sequence_scores
            result=audit_sequence_scores(args.metadata,args.frames,args.scores,args.class_order,args.seed,calibration=args.calibration)
            paths={"metadata":args.metadata,"frames":args.frames,"scores":args.scores,"class_order":args.class_order}
            if record["manifest_sha256"]!=result["source_sha256"]["metadata"] or any(
                file_sha256(path)!=result["source_sha256"][key] for key,path in paths.items()):
                raise ValueError("Sequence input changed during evaluation")
            record["metadata_source_sha256"]=result["source_sha256"]
            record["manifest_scope"]="Explicit event labels, frame membership and supplied probabilities; no images or model"
            (args.output/"sequence_scores.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            from .metadata_report import write_metadata_report
            write_metadata_report(result,args.command,args.output,args.report_locale)
            print(f"Sequence score audit: {args.output/'sequence_scores.json'}")
            print(f"Sequence report: {args.output/'report.html'}")
            return
        elif args.command=="microscopy-wells":
            from .microscopy import audit_microscopy_wells
            result=audit_microscopy_wells(args.metadata)
            if record["manifest_sha256"]!=result["source_sha256"]["metadata"]:
                raise ValueError("Microscopy metadata changed during preflight")
            record["metadata_source_sha256"]=result["source_sha256"]
            record["manifest_scope"]="Explicit local microscopy well metadata; no image bytes"
            (args.output/"microscopy_wells.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            from .metadata_report import write_metadata_report
            write_metadata_report(result,args.command,args.output,args.report_locale)
            print(f"Metadata preflight: {args.output/'microscopy_wells.json'}")
            print(f"Metadata report: {args.output/'report.html'}")
            return
        elif args.command=="microscopy-acquisition":
            from .microscopy_acquisition import audit_microscopy_acquisition
            result=audit_microscopy_acquisition(args.metadata)
            if record["manifest_sha256"]!=result["source_sha256"]["metadata"]:
                raise ValueError("Acquisition metadata changed during preflight")
            record["metadata_source_sha256"]=result["source_sha256"]
            record["manifest_scope"]="Explicit local acquisition order metadata; no images"
            (args.output/"microscopy_acquisition.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            from .metadata_report import write_metadata_report
            write_metadata_report(result,args.command,args.output,args.report_locale)
            print(f"Metadata preflight: {args.output/'microscopy_acquisition.json'}")
            print(f"Metadata report: {args.output/'report.html'}")
            return
        elif args.command=="microscopy-sites":
            from .microscopy_sites import audit_microscopy_sites
            result=audit_microscopy_sites(args.metadata,args.inventory,args.channels)
            if record["manifest_sha256"]!=result["source_sha256"]["metadata"] or any(
                file_sha256(path)!=result["source_sha256"][key]
                for key,path in (("inventory",args.inventory),("channels",args.channels))):
                raise ValueError("Microscopy inventory changed during preflight")
            record["metadata_source_sha256"]=result["source_sha256"]
            record["manifest_scope"]="Explicit microscopy file inventory; no image bytes"
            (args.output/"microscopy_sites.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            from .metadata_report import write_metadata_report
            write_metadata_report(result,args.command,args.output,args.report_locale)
            print(f"Metadata preflight: {args.output/'microscopy_sites.json'}")
            print(f"Metadata report: {args.output/'report.html'}")
            return
        elif args.command=="microscopy-tiffs":
            from .microscopy_tiffs import audit_microscopy_tiffs
            result=audit_microscopy_tiffs(args.metadata,args.channels,args.image_root)
            if record["manifest_sha256"]!=result["source_sha256"]["metadata"] or file_sha256(args.channels)!=result["source_sha256"]["channels"]:
                raise ValueError("TIFF manifest or channel contract changed during audit")
            record["metadata_source_sha256"]=result["source_sha256"]
            record["manifest_scope"]="Explicit local TIFF manifest; selected grayscale pixels decoded without conversion"
            (args.output/"microscopy_tiffs.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            from .metadata_report import write_metadata_report
            write_metadata_report(result,args.command,args.output,args.report_locale)
            print(f"TIFF preflight: {args.output/'microscopy_tiffs.json'}")
            print(f"TIFF report: {args.output/'report.html'}")
            return
        elif args.command=="microscopy-tensors":
            from .microscopy_tensors import audit_microscopy_tensors
            result=audit_microscopy_tensors(args.metadata,args.contract,args.image_root)
            if record["manifest_sha256"]!=result["source_sha256"]["metadata"] or file_sha256(args.contract)!=result["source_sha256"]["contract"]:
                raise ValueError("TIFF manifest or tensor contract changed during audit")
            record["metadata_source_sha256"]=result["source_sha256"]
            record["manifest_scope"]="Explicit local TIFF manifest and multichannel tensor contract; no model"
            (args.output/"microscopy_tensors.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            from .metadata_report import write_metadata_report
            write_metadata_report(result,args.command,args.output,args.report_locale)
            print(f"Tensor preflight: {args.output/'microscopy_tensors.json'}")
            print(f"Tensor report: {args.output/'report.html'}")
            return
        elif args.command=="microscopy-onnx":
            from .microscopy_onnx import audit_microscopy_onnx
            result=audit_microscopy_onnx(args.metadata,args.contract,args.image_root,args.onnx_model,args.model_config,
                                         trusted=args.trusted_local_model)
            hashes=result["source_sha256"]
            if record["manifest_sha256"]!=hashes["metadata"] or any(
                file_sha256(path)!=hashes[key] for path,key in ((args.contract,"contract"),(args.model_config,"model_config"),(args.onnx_model,"model"))):
                raise ValueError("Microscopy classifier inputs changed during preflight")
            record["metadata_source_sha256"]=hashes
            record["model_artifact_sha256"]=hashes["model"]
            record["manifest_scope"]="Selected local TIFF channels with explicitly trusted local ONNX compatibility check; no ground truth"
            (args.output/"microscopy_onnx.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            from .metadata_report import write_metadata_report
            write_metadata_report(result,args.command,args.output,args.report_locale)
            print(f"ONNX preflight: {args.output/'microscopy_onnx.json'}")
            print(f"ONNX report: {args.output/'report.html'}")
            return
        elif args.command=="microscopy-ablation":
            from .microscopy_ablation import audit_microscopy_ablation
            result=audit_microscopy_ablation(args.metadata,args.contract,args.image_root,args.onnx_model,
                                             args.model_config,args.baseline,trusted=args.trusted_local_model,
                                             max_inferences=args.max_inferences)
            hashes=result["source_sha256"]
            if record["manifest_sha256"]!=hashes["metadata"] or any(
                file_sha256(path)!=hashes[key] for path,key in ((args.contract,"contract"),(args.model_config,"model_config"),
                                                             (args.onnx_model,"model"),(args.baseline,"baseline"))):
                raise ValueError("Microscopy ablation inputs changed during audit")
            record["metadata_source_sha256"]=hashes
            record["model_artifact_sha256"]=hashes["model"]
            record["manifest_scope"]="Paired local channel replacement sensitivity; fixed original top class; no ground truth"
            (args.output/"microscopy_ablation.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            from .metadata_report import write_metadata_report
            write_metadata_report(result,args.command,args.output,args.report_locale)
            print(f"Ablation audit: {args.output/'microscopy_ablation.json'}")
            print(f"Ablation report: {args.output/'report.html'}")
            return
        elif args.command=="camtrap-dp":
            from .camtrap_dp import audit_camtrap_dp
            result=audit_camtrap_dp(args.package,args.split_plan)
            if record["manifest_sha256"]!=result["source_sha256"]["datapackage"]:
                raise ValueError("Package descriptor changed during preflight")
            record["metadata_source_sha256"]=result["source_sha256"]
            record["manifest_scope"]="Local package descriptor; separate metadata resource digests; no image bytes."
            (args.output/"camtrap_dp.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            from .metadata_report import write_metadata_report
            write_metadata_report(result,args.command,args.output,args.report_locale)
            print(f"Metadata preflight: {args.output/'camtrap_dp.json'}")
            print(f"Metadata report: {args.output/'report.html'}")
            return
        elif args.command=="import-camtrap-dp":
            from .camtrap_import import import_camtrap_dp
            result=import_camtrap_dp(args.package,args.split_plan,args.image_map,args.image_root,args.output,
                                     expected_descriptor=record["manifest_sha256"])
            record["metadata_source_sha256"]=result["source_sha256"]
            record["manifest_scope"]="Package descriptor; output manifest and ordered image-byte digest recorded separately."
            (args.output/"camtrap_import.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            print(f"Private dataset: {args.output/'dataset'/'manifest.csv'}")
            return
        elif args.command=="import-coco-camtrap":
            from .coco_import import import_coco_camtrap
            result=import_coco_camtrap(args.metadata,args.split_plan,args.image_map,args.image_root,args.output,
                                       reviewed=args.reviewed_local_images,expected_metadata=record["manifest_sha256"],
                                       allow_verified_primary_mpo=args.allow_verified_primary_mpo)
            record["metadata_source_sha256"]=result["source_sha256"]
            record["manifest_scope"]="CCT metadata; output manifest and ordered image-byte digest recorded separately."
            record["ordered_image_sha256_digest"]=result["ordered_image_sha256_digest"]
            (args.output/"coco_import.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
            print(f"Private dataset: {args.output/'dataset'/'manifest.csv'}")
            return
        elif args.command=="scan-geometry":
            from .dataset_scan import scan_geometry,write_scan
            samples=scan_inputs(args.manifest,record,load_manifest)
            result=scan_geometry(samples,max_pairs=args.max_pairs,
                                 max_matches=args.max_matches,exclude_regions=args.exclude_region)
            verify_scan_inputs(args.manifest,samples,record)
            print(f"Geometry scan: {write_scan(result,args.output)}")
            print(f"Manual review: {args.output/'review.csv'}")
            return
        elif args.command=="scan":
            from .dataset_scan import scan_dataset,write_scan
            samples=scan_inputs(args.manifest,record,load_manifest)
            result=scan_dataset(samples,method=args.near_method,
                threshold=args.near_threshold,rank_secondary=args.near_rank_secondary,
                max_comparisons=args.near_max_comparisons,max_matches=args.near_max_matches)
            verify_scan_inputs(args.manifest,samples,record)
            print(f"Dataset scan: {write_scan(result,args.output)}")
            print(f"Manual review: {args.output/'review.csv'}")
            return
        else:
            if args.command=="position-audit":
                from .position_audit import audit_position,load_position_manifest
                samples=scan_inputs(args.manifest,record,load_position_manifest)
            else:
                samples=load_manifest(args.manifest)
            if args.predictor:
                predict=getattr(importlib.import_module(module),function)
                try: source_file=inspect.getsourcefile(predict)
                except TypeError: source_file=None
            else:
                from .model_adapters import ModelConfig,onnx_predictor,torchscript_predictor,torch_export_predictor
                model_config=ModelConfig.load(args.model_config)
                if any(sample.label not in model_config.labels for sample in samples):
                    raise ValueError("Manifest contains labels absent from model config")
                factory={"onnx":onnx_predictor,"torchscript":torchscript_predictor,
                         "torch_export":torch_export_predictor}[config["predictor_backend"]]
                predict=factory(args.model_artifact,model_config)
                source_file=inspect.getsourcefile(factory)
                record["model_provenance"]="Local model file and model config checksums; external weights, training history and preprocessing correctness are not established."
            if source_file and Path(source_file).is_file():
                record["predictor_source_sha256"]=file_sha256(source_file)
            if args.command=="position-audit":
                result=audit_position(samples,predict,canvas_size=args.canvas,shift=args.shift,
                                      fill=args.fill,max_inferences=args.max_inferences)
                verify_scan_inputs(args.manifest,samples,record)
                if args.model_artifact is not None and file_sha256(args.model_artifact)!=record["model_artifact_sha256"]:
                    raise ValueError("Model artifact changed during position audit")
                if args.model_config is not None and file_sha256(args.model_config)!=config["model_config_sha256"]:
                    raise ValueError("Model config changed during position audit")
                if record["predictor_source_sha256"] is not None and file_sha256(source_file)!=record["predictor_source_sha256"]:
                    raise ValueError("Predictor source changed during position audit")
                record["manifest_scope"]="Declared test events, ordered local image bytes, controlled fixed-canvas inference"
                from .metadata_report import write_metadata_report
                (args.output/"position_audit.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf-8")
                write_metadata_report(result,args.command,args.output,args.report_locale)
                print(f"Position audit: {args.output/'report.html'}")
                return
            results={"custom_model":audit(samples,predict,args.seed,
                near_duplicates=args.near_duplicates,near_threshold=args.near_threshold,
                near_max_comparisons=args.near_max_comparisons,near_max_matches=args.near_max_matches,
                near_method=args.near_method,near_rank_secondary=args.near_rank_secondary)}
        write_report(results,args.output,locale=args.report_locale,
                     summary_only=args.report_summary_only,synthetic=args.command=="demo")
        print(f"Report: {args.output/'report.html'}")

if __name__=="__main__": main()
