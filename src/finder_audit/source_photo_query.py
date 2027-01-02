"""Offline nominal suggestions from previously-viewed source photos; always abstains."""
import argparse
import json
from pathlib import Path
import socket
import sys
from unittest.mock import patch

import numpy as np

from . import fish_dev_retrieval as d
from . import naso_field_head as h
from . import naso_field_views as v
from . import source_photo_registry as r
from . import source_photo_retrieval as s
from . import source_photo_components as c
from . import source_photo_query_copy_guard as guard

CONFIG_SHA256 = "1809f83e3bdb1609a501a610ad4a742f4fd8ae44d72ca4aa0df52d1f2ac8628d"
MIN_TARGET_LABELS = 2
MAX_K = 4


def query_crop(im, box):
    if box is None:
        return None
    if (not isinstance(box, (tuple, list)) or len(box) != 4
            or any(type(x) is not int for x in box)
            or not (0 <= box[0] < box[2] <= 1000 and 0 <= box[1] < box[3] <= 1000)
            or s.area(box) < 50_000):
        r.fail("Invalid normalized manual query box")
    return s.crop_image(im, box)


def known_related(rows, query_pin):
    # Join declared digital identities transitively across the entire registry,
    # including excluded and quarantined rows. No missing identity is invented.
    parent = list(range(len(rows)))
    seen = {}
    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i, row in enumerate(rows):
        keys = [("sha", row["sha256"]), r.locator(row)]
        for field in ("duplicate_group", "capture_group", "voucher"):
            if row[field] is not None:
                keys.append((field, row[field]))
        for key in keys:
            if key in seen:
                parent[find(i)] = find(seen[key])
            else:
                seen[key] = i
    matching = {find(i) for i, row in enumerate(rows) if row["sha256"] == query_pin}
    return [row for i, row in enumerate(rows) if find(i) in matching]


def filter_gallery(all_rows, gallery, query_pin):
    # The old one-hop event/credit exclusion could miss a bridge through
    # another registry row. Join the full declared provenance component,
    # including a common document and excluded/held/contextual records.
    known = c.related(all_rows, query_pin)
    if known and any(row["source_event"] is None or row["photo_credit"] is None for row in known):
        return [], "known_bytes_provenance_missing"
    excluded_ids = {row["record_id"] for row in known}
    events = {row["source_event"] for row in known}
    credits = {s.norm(row["photo_credit"]) for row in known}
    result = [row for row in gallery
              if row["sha256"] != query_pin and row["record_id"] not in excluded_ids
              and row["source_event"] is not None and row["photo_credit"] is not None
              and row["source_event"] not in events and s.norm(row["photo_credit"]) not in credits]
    return result, ("known_bytes_source_groups_excluded" if known else "unknown_not_certified")


def supported_gallery(rows, all_rows=None):
    # Two differently credited/event-declared references per target taxon.
    # They must also belong to distinct declared transitive components.
    # This is not a claim of independent capture or sufficient coverage.
    mapping = c.components(rows if all_rows is None else all_rows, c.CURRENT_POLICY)
    def distinct(a, b):
        return (s.allowed(a,b) and
                mapping[a["record_id"]] != mapping[b["record_id"]])
    targets = set()
    for label in s.TARGETS:
        group = [row for row in rows if row["taxon"]["name"] == label]
        if any(distinct(a, b) for i, a in enumerate(group) for b in group[i+1:]):
            targets.add(label)
    target_rows = [row for row in rows if row["taxon"]["name"] in targets]
    controls = [row for row in rows if row["taxon"]["name"] == s.CONTROL
                and any(distinct(row, other) for other in target_rows)]
    return target_rows + controls, len(targets), len(controls)


def rank_nominal(query, rows, features, top_k):
    # Score is private cosine geometry, not a probability or confidence.
    # If a manual query crop exists, average two views of the SAME reference.
    best = {}
    for row, f in zip(rows, features):
        score = float(np.dot(query["whole"], f["whole"]))
        if "crop" in query:
            score = .5 * (score + float(np.dot(query["crop"], f["crop"])))
        if not np.isfinite(score):
            r.fail("Invalid similarity")
        label = row["taxon"]["name"]
        key = (-score, row["sha256"])
        if label not in best or key < best[label]:
            best[label] = key
    labels = sorted(best, key=lambda label: (*best[label], label))[:top_k]
    return [{"taxon_name": label, "rank": "species",
             "role": "control_distractor" if label == s.CONTROL else "target_nominal"}
            for label in labels]


def query_input(fd, filename, pin, input_bytes=None):
    if input_bytes is None:
        if filename is None or pin is None:
            r.fail("Pinned private query basename required")
        raw = v._private_read(fd, filename, h.MAX_IMAGE_BYTES, "development query")
    else:
        if filename is not None or type(input_bytes) is not bytes or not 0 < len(input_bytes) <= h.MAX_IMAGE_BYTES:
            r.fail("A single bounded query byte stream is required")
        raw = input_bytes
        # A computed pin describes the bytes received in this development
        # query, not an independent acquisition attestation.
        if pin is None:
            pin = h._digest(raw)
    v._pin(raw, pin, "development query")
    return raw, pin


def query_arguments(parser, args):
    """Read stdin only when explicitly requested, never write a query file."""
    if args.query_stdin:
        if sys.stdin.isatty():
            parser.error("Provide one JPEG or PNG through binary stdin")
        raw = sys.stdin.buffer.read(h.MAX_IMAGE_BYTES + 1)
        if type(raw) is not bytes or not 0 < len(raw) <= h.MAX_IMAGE_BYTES:
            r.fail("A single bounded query byte stream is required")
        mode = args.copy_guard if args.copy_guard is not None else "hash_geometry"
    else:
        if args.query_sha256 is None:
            parser.error("--query requires --query-sha256")
        raw = None
        mode = args.copy_guard if args.copy_guard is not None else "off"
    return raw, mode


def add_query_arguments(parser):
    query = parser.add_mutually_exclusive_group(required=True)
    query.add_argument("--query", help="Private-root photo basename; pin required")
    query.add_argument("--query-stdin", action="store_true",
                       help="Read one local JPEG/PNG from stdin; no query file written")
    parser.add_argument("--query-sha256", help="Required file pin; optional independent stdin pin")
    parser.add_argument("--copy-guard", choices=guard.MODES,
                        help="Defaults to hash_geometry for stdin, off for legacy file queries")


def run(root, registry, registry_pin, boxes_file, boxes_pin, query_file, query_pin,
        weights, config, usage, top_k=3, query_box=None, copy_guard="off", input_bytes=None,
        holds_file=None, holds_pin=None, onnx_graph=None):
    if usage != r.USAGE or type(top_k) is not int or not 1 <= top_k <= MAX_K:
        r.fail("Explicit development usage and bounded candidate count required")
    onnx = onnx_graph is not None
    if onnx:
        if weights is not None or config is not None:
            r.fail("Choose only one explicit encoder backend")
        if holds_file is None or holds_pin is None or copy_guard != "hash_geometry":
            r.fail("ONNX query requires a pinned rights hold and hash_geometry copy screen")
        ancillary = [registry, boxes_file, onnx_graph]
    else:
        if weights is None or config is None:
            r.fail("Both pinned Torch encoder files required")
        ancillary = [registry, boxes_file, weights, config]
    if (holds_file is None) != (holds_pin is None):
        r.fail("Both rights hold manifest and independent pin required")
    if holds_file is not None:
        ancillary.append(holds_file)
    if len(set(ancillary)) != len(ancillary) or query_file in ancillary:
        r.fail("Distinct ancillary files required")
    with v._root_fd(root) as fd:
        raw, query_pin = query_input(fd, query_file, query_pin, input_bytes)
        obj, gallery, boxes, _ = s.reviewed_gallery(fd, registry, registry_pin, boxes_file, boxes_pin,
                                                     ancillary, holds_file, holds_pin, query_pin=query_pin)
        query_im = v._image(raw)
        crop = query_crop(query_im, query_box)
        filtered, origin = filter_gallery(obj["rows"], gallery, query_pin)
        selected, n_targets, n_controls = supported_gallery(filtered, obj["rows"])
        copy_screen = guard.screen(fd, query_im, selected, copy_guard)
        context_screen = guard.screen_context(fd, query_im, obj, copy_guard, holds_file, holds_pin, registry_pin,
                                              gallery_rows=selected)
        blocked_copy = (copy_screen["status"] == "review_required" or
                        context_screen is not None and context_screen["status"] == "review_required")
        enough = n_targets >= MIN_TARGET_LABELS and not blocked_copy
        candidates = []
        encoder_meta = {"name": h.BACKBONE, "revision": h.BACKBONE_REVISION,
                        "weights_sha256": h.BACKBONE_SHA256, "config_sha256": CONFIG_SHA256}
        with patch.object(socket.socket, "connect", d._network_blocked), patch.object(socket.socket, "connect_ex", d._network_blocked), patch.object(socket, "create_connection", d._network_blocked):
            if onnx:
                from . import source_photo_dino_onnx as o
                graph_data = v._private_read(fd, onnx_graph, o.GRAPH_BYTES, "verified FP32 graph")
                if len(graph_data) != o.GRAPH_BYTES:
                    r.fail("Exact FP32 graph length required")
                v._pin(graph_data, o.GRAPH_SHA256, "verified FP32 graph")
                encoder_meta.update(backend="onnx_fp32_cpu",
                                    graph_sha256=o.GRAPH_SHA256,
                                    required_runtime_version=o.RUNTIME_VERSION)
                if enough:
                    try:
                        model = o.DinoOnnxEncoder(graph_data)
                    except Exception:
                        r.fail("Exact local ONNX runtime unavailable or invalid")
                    def descriptor(im):
                        try:
                            return model.descriptor(v._png(im))
                        except Exception:
                            r.fail("ONNX descriptor failed its local contract")
            else:
                config_data = v._private_read(fd, config, h.MAX_CONFIG, "encoder config")
                v._pin(config_data, CONFIG_SHA256, "encoder config")
                weight_data = v._private_read(fd, weights, h.BACKBONE_BYTES, "encoder weights")
                h._validate_backbone_config_bytes(config_data)
                h._validate_backbone_weight_bytes(weight_data)
                if enough:
                    import torch
                    d.configure_cpu_threads(torch)
                    model = h.load_backbone_bytes(weight_data, config_data)
                    def descriptor(im):
                        return d._dino_descriptor(model, im)
            if enough:
                query_features = {"whole": descriptor(query_im)}
                if crop is not None:
                    query_features["crop"] = descriptor(crop)
                features = []
                for row in selected:
                    raw = v._private_read(fd, row["file"], h.MAX_IMAGE_BYTES, "development original")
                    if len(raw) != row["bytes"] or h._digest(raw) != row["sha256"]:
                        r.fail("Development original bytes mismatch")
                    im = v._image(raw)
                    feat = {"whole": descriptor(im)}
                    # Check the approved crop geometry even in whole-only mode.
                    approved = s.crop_image(im, boxes[row["record_id"]])
                    if crop is not None:
                        feat["crop"] = descriptor(approved)
                    features.append(feat)
                candidates = rank_nominal(query_features, selected, features, top_k)
    return {"schema": "finder-source-photo-query-v1", "status": "abstain",
            "reason": ("digital_copy_candidate_review_required" if blocked_copy else
                       "unknown_rejection_not_validated" if enough and not n_controls else
                       "unvalidated_nominal_suggestions" if enough else "insufficient_gallery_support"),
            "usage": r.USAGE, "model_eligible": False, "training_performed": False,
            "scientific_validation": False, "independence_certified": False, "confidence": None,
            "origin": origin, "view_rule": "whole_only" if crop is None else "whole_and_manual_crop_equal_weight",
            "registry_sha256": registry_pin, "boxes_sha256": boxes_pin,
            **({} if holds_pin is None else {"rights_hold_manifest_sha256": holds_pin}),
            "encoder": encoder_meta,
            "reviewed_gallery_assets": len(gallery), "excluded_gallery_assets": len(gallery)-len(filtered),
            "supported_target_taxa": n_targets, "control_reference_assets": n_controls,
            "control_missing": not bool(n_controls),
            "candidate_reference_assets": 0 if blocked_copy else len(selected),
            "copy_screen": copy_screen,
            **({} if context_screen is None else {"context_copy_screen": context_screen}),
            "candidates": candidates}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--private-root", type=Path, required=True)
    for name in ("registry", "registry-sha256", "boxes", "boxes-sha256"):
        p.add_argument("--"+name, required=True)
    backend = p.add_mutually_exclusive_group(required=True)
    backend.add_argument("--backbone", help="Pinned local Torch weights; config required")
    backend.add_argument("--onnx-graph", help="Exact parity-checked FP32 CPU graph basename")
    p.add_argument("--backbone-config", help="Pinned config for the Torch backend only")
    p.add_argument("--usage", choices=[r.USAGE], required=True)
    p.add_argument("--top-k", type=int, choices=range(1, MAX_K+1), default=3)
    p.add_argument("--query-box", type=int, nargs=4, metavar=("X0","Y0","X1","Y1"))
    p.add_argument("--holds", help="Current rights hold manifest; required for contextual or disputed sources")
    p.add_argument("--holds-sha256")
    add_query_arguments(p)
    a = p.parse_args(argv)
    try:
        raw, copy_guard = query_arguments(p, a)
        if a.onnx_graph is not None and a.copy_guard is None:
            copy_guard = "hash_geometry"
        result = run(a.private_root, a.registry, a.registry_sha256, a.boxes, a.boxes_sha256,
                     a.query, a.query_sha256, a.backbone, a.backbone_config, a.usage, a.top_k, a.query_box, copy_guard, raw, a.holds, a.holds_sha256,
                     onnx_graph=a.onnx_graph)
    except (h.NasoFieldError, ValueError, TypeError, OSError, ArithmeticError, RuntimeError,
            ImportError, KeyError, Warning, SyntaxError):
        print("Development query blocked: invalid private inputs, pins, crop, or local encoder.", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
