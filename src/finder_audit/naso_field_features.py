"""Private, offline Naso F1 feature extraction, one split per invocation.

Only externally pinned pre-extraction review and separate stage approval are
accepted. This interface does not create attestations, train, score, establish
scientific truth or grant permission to use real data. Paths are private-root
relative, no URL/image discovery; only requested split representative pixels.
"""
import argparse
import os
from pathlib import Path, PurePosixPath
import secrets
import stat
import tempfile

import numpy as np

from . import naso_field_head as h
from . import naso_field_fit as f
from . import naso_field_eval as ev
from .naso_field_manifest import audit_naso_field_manifest

SPLITS = ("train", "validation", "test")
HELDOUT_SCHEMA = "finder-naso-field-heldout-features-v1"
SOURCE_REVIEW_SCHEMA = "finder-naso-field-feature-input-review-v1"
INDEX_SCHEMA = "finder-naso-field-feature-input-index-v1"
APPROVAL_SCHEMA = "finder-naso-field-feature-stage-approval-v1"
TEST_APPROVAL_SCHEMA = "finder-naso-field-feature-test-stage-approval-v2"
TEST_GATE_PATHS = ("calibration", "fit_review", "fit_receipt", "head", "train_features", "test_approval_evidence")
MAX_INDEX = 16 * 1024 * 1024
MAX_APPROVAL = 64_000
MAX_OUTPUT = f.MAX_FEATURES
MAX_FEATURE_ROWS = 4096
VIEWS = ("full_frame", "fish_only", "background_only")
SOURCE_REVIEW_FIELDS = ("schema", "plan_sha256", "rationale_sha256",
                        "manifest_sha256", "evidence_sha256", "assets",
                        *f.REVIEW_FLAGS)
APPROVAL_FIELDS = ("schema", "split", "source_review_sha256", "index_sha256",
                   "evidence_sha256", "backbone_sha256", "preprocess",
                   "feature_extraction_approved")
TEST_APPROVAL_FIELDS = (*APPROVAL_FIELDS, "calibration_sha256", "fit_review_sha256",
                        "fit_receipt_sha256", "head_sha256", "test_approval_evidence_sha256",
                        "partition_not_previously_inspected_for_selection")


def _error():
    return h.NasoFieldError("Unsafe or unavailable private local path")


def _parts(value):
    if (not isinstance(value, str) or not value or "\\" in value
            or "\x00" in value or value.startswith("/")
            or any(p in ("", ".", "..", ".git") for p in value.split("/"))
            or str(PurePosixPath(value)) != value):
        raise _error()
    return value.split("/")


def _owner_private(info, directory):
    kind = stat.S_ISDIR if directory else stat.S_ISREG
    if (not kind(info.st_mode) or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) & 0o077
            or (not directory and info.st_nlink != 1)):
        raise _error()


class PrivateTree:
    """Descriptor-relative reads, no symlink following at any component.

    Require POSIX owner-private input root, nested directories and regular
    files; reject Git worktrees (including .git pointer files) in ancestor or
    traversed directories. The output is a new private file in that tree.
    """
    def __init__(self, root):
        if os.name != "posix" or not hasattr(os, "O_NOFOLLOW"):
            raise _error()
        raw = os.fspath(root)
        if not isinstance(raw, str) or not raw.startswith("/") or raw == "/":
            raise _error()
        parts = _parts(raw[1:])
        fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY)
        try:
            self._no_git(fd)
            for part in parts:
                child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                os.close(fd)
                fd = child
                self._no_git(fd)
            _owner_private(os.fstat(fd), True)
        except (OSError, h.NasoFieldError):
            os.close(fd)
            raise _error() from None
        self.fd = fd

    @staticmethod
    def _no_git(fd):
        def exists(name):
            try:
                os.stat(name, dir_fd=fd, follow_symlinks=False)
                return True
            except FileNotFoundError:
                return False
        # Bare repositories have HEAD/objects/refs without a .git marker.
        if exists(".git") or all(exists(n) for n in ("HEAD", "objects", "refs")):
            raise _error()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        os.close(self.fd)

    def _parent(self, relative):
        parts = _parts(relative)
        fd = os.dup(self.fd)
        try:
            self._no_git(fd)
            for part in parts[:-1]:
                child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
                os.close(fd)
                fd = child
                _owner_private(os.fstat(fd), True)
                self._no_git(fd)
            return fd, parts[-1]
        except (OSError, h.NasoFieldError):
            os.close(fd)
            raise _error() from None

    def read(self, relative, maximum):
        parent, name = self._parent(relative)
        try:
            # O_NONBLOCK prevents blocking on a malicious FIFO before fstat.
            fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
            with os.fdopen(fd, "rb") as stream:
                before = os.fstat(stream.fileno())
                _owner_private(before, False)
                if not 0 < before.st_size <= maximum:
                    raise _error()
                result = stream.read(maximum + 1)
                after = os.fstat(stream.fileno())
                if (len(result) != before.st_size or len(result) > maximum
                        or (before.st_size, before.st_mtime_ns, before.st_ctime_ns)
                        != (after.st_size, after.st_mtime_ns, after.st_ctime_ns)):
                    raise _error()
                return result
        except (OSError, h.NasoFieldError):
            raise _error() from None
        finally:
            os.close(parent)

    def require_new(self, relative):
        """Fail early before opening encoder/pixels; atomic_new still closes races."""
        parent, name = self._parent(relative)
        try:
            try:
                os.stat(name, dir_fd=parent, follow_symlinks=False)
            except FileNotFoundError:
                return
            raise _error()
        except OSError:
            raise _error() from None
        finally:
            os.close(parent)

    def atomic_new(self, relative, data):
        """Publish a complete bounded file once (no overwrites), via link."""
        parent, name = self._parent(relative)
        temporary = ".finder-feature-" + secrets.token_hex(16)
        created = False
        published = False
        try:
            fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                         0o600, dir_fd=parent)
            created = True
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            # link() cannot replace an existing file, including symlinks.
            os.link(temporary, name, src_dir_fd=parent, dst_dir_fd=parent,
                    follow_symlinks=False)
            published = True
            os.unlink(temporary, dir_fd=parent)
            created = False
            os.fsync(parent)
        except OSError:
            if published:
                os.unlink(name, dir_fd=parent)
            raise _error() from None
        finally:
            if created:
                os.unlink(temporary, dir_fd=parent)
            os.close(parent)


def _pinned(tree, path, maximum, digest):
    if not h._sha(digest):
        raise h.NasoFieldError("Private input requires independently pinned SHA-256")
    data = tree.read(path, maximum)
    if h._digest(data) != digest:
        raise h.NasoFieldError("Private input digest mismatch")
    return data


def _metadata(plan, rationale, manifest):
    """Audit immutable snapshots; never pass original mutable paths to audit."""
    with tempfile.TemporaryDirectory(prefix="finder-feature-metadata-") as folder:
        paths = [Path(folder) / name for name in ("plan.json", "rationale.json", "manifest.csv")]
        for path, data in zip(paths, (plan, rationale, manifest)):
            with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as stream:
                stream.write(data)
        targets, plan_hash, rationale_hash = h._registration(paths[0], paths[1])
        audit = audit_naso_field_manifest(paths[2], paths[0], paths[1])
    if (audit["metadata_gate"] != "ready_for_private_pixel_review"
            or not audit["metadata_contract_ok"] or not audit["declared_support_ok"]
            or audit["declared_group_graph"]["cross_partition_components"]
            or not audit["test_matched_views"]["declared_complete_review"]):
        raise h.NasoFieldError("Private metadata support or paired-view gate blocked")
    return targets, plan_hash, rationale_hash


def _selected(rows, att, split):
    # Fitter's global asset metadata validator verifies flags/duplicate digests,
    # one prereviewed primary per capture and paired view declaration. It reads
    # no pixels and returns the train representative set, not features.
    primary = f._review_rows(att, rows)
    selected = {}
    for record in att["assets"]:
        token = record["asset_id"]
        row = rows[token]
        if row["split"] != split or not record["primary_for_capture"]:
            continue
        if split == "train" and token not in primary:
            raise h.NasoFieldError("Heldout control cannot enter training")
        views = VIEWS if split == "test" and row["label_kind"] != "nonfish" else ("full_frame",)
        selected[token] = (row, record, views)
    if not selected:
        raise h.NasoFieldError("Requested split has no prereviewed representatives")
    if sum(len(entry[2]) for entry in selected.values()) > MAX_FEATURE_ROWS:
        raise h.NasoFieldError("Requested split exceeds bounded feature row count")
    return selected


def _index(index, selected, split):
    f._keys(index, ("schema", "split", "assets"), "split-specific image index")
    if index["schema"] != INDEX_SCHEMA or index["split"] != split:
        raise h.NasoFieldError("Wrong split-specific image index")
    records = index["assets"]
    if not isinstance(records, list) or len(records) != len(selected):
        raise h.NasoFieldError("Image index differs from requested representative set")
    result, used = {}, set()
    for record in records:
        f._keys(record, ("asset_id", "original", *VIEWS), "split-specific image index record")
        token = record["asset_id"]
        if not h._sha(token) or token not in selected or token in result:
            raise h.NasoFieldError("Unexpected, repeated or heldout image index token")
        _, review, views = selected[token]
        local = set()
        for field in ("original", *VIEWS):
            value = record[field]
            if field not in ("original", *views):
                if value is not None:
                    raise h.NasoFieldError("Unexpected view for requested split")
                continue
            parts = _parts(value)
            if len(parts) < 2 or parts[0] != split:
                raise h.NasoFieldError("Image path outside requested split directory")
            if value in used or (value in local and not (
                    field == "full_frame" and value == record["original"]
                    and review["original_sha256"] == review["full_frame_sha256"])):
                raise h.NasoFieldError("Repeated image path")
            local.add(value)
        used.update(local)
        result[token] = record
    return result


def _verify_frozen_test_gate(tree, paths, stage, source_review, plan, rationale, manifest, evidence):
    """Use evaluator's exact context/freeze checks on immutable private snapshots.

    No loader call, fit, validation feature read, test feature read or test
    pixel read is permitted in this gate. External approval remains essential.
    """
    _pinned(tree, paths["test_approval_evidence"], f.MAX_EVIDENCE,
            stage["test_approval_evidence_sha256"])
    if stage["test_approval_evidence_sha256"] == source_review["evidence_sha256"]:
        raise h.NasoFieldError("Separate post-freeze test extraction approval evidence required")
    calibration = _pinned(tree, paths["calibration"], ev.MAX_ARTIFACT, stage["calibration_sha256"])
    fit_review = _pinned(tree, paths["fit_review"], f.MAX_REVIEW, stage["fit_review_sha256"])
    receipt = _pinned(tree, paths["fit_receipt"], ev.MAX_ARTIFACT, stage["fit_receipt_sha256"])
    head = _pinned(tree, paths["head"], h.MAX_JSON, stage["head_sha256"])
    fit_review_obj = h._json(fit_review, "fit review")
    receipt_obj = h._json(receipt, "fit receipt")
    f._keys(fit_review_obj, ("schema", "plan_sha256", "rationale_sha256", "manifest_sha256",
                           "evidence_sha256", "features_sha256", "fit_spec", "runtime_versions",
                           "assets", *f.REVIEW_FLAGS), "fit review")
    f._keys(receipt_obj, ("schema", "head_sha256", "review_sha256", "manifest_sha256",
                        "features_sha256", "evidence_sha256", "plan_sha256", "rationale_sha256",
                        "fit_spec", "runtime_versions", "status", "threshold"), "fit receipt")
    f._review_rows(fit_review_obj, f._read_rows(manifest))
    # Both source review and post-extraction fit review must describe the
    # identical independently reviewed population and all view byte digests.
    common = ("plan_sha256", "rationale_sha256", "manifest_sha256", "evidence_sha256", *f.REVIEW_FLAGS)
    f._check_equal({k: fit_review_obj[k] for k in common},
                   {k: source_review[k] for k in common}, "source and fit review binding")
    f._check_equal(sorted(fit_review_obj["assets"], key=lambda a:a["asset_id"]),
                   sorted(source_review["assets"], key=lambda a:a["asset_id"]),
                   "source and fit reviewed assets")
    if receipt_obj.get("head_sha256") != stage["head_sha256"]:
        raise h.NasoFieldError("Test approval head differs from fit receipt")
    train_features = _pinned(tree, paths["train_features"], f.MAX_FEATURES,
                             receipt_obj.get("features_sha256"))
    snapshots = {"plan": plan, "rationale": rationale, "manifest": manifest, "evidence": evidence,
                 "review": fit_review, "receipt": receipt, "head": head,
                 "train_features": train_features, "calibration": calibration}
    with tempfile.TemporaryDirectory(prefix="finder-test-frozen-") as folder:
        local = {}
        for name, data in snapshots.items():
            path = Path(folder) / name
            with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as stream:
                stream.write(data)
            local[name] = path
        ctx = ev._context(**{k:local[k] for k in local if k!="calibration"},
                          review_sha256=stage["fit_review_sha256"],
                          receipt_sha256=stage["fit_receipt_sha256"])
        ev._frozen_calibration(local["calibration"], stage["calibration_sha256"], ctx)


def _prepare(tree, *, split, plan, rationale, manifest, source_review, source_review_sha256,
             evidence, approval, approval_sha256, index, test_gate=None):
    review_data = _pinned(tree, source_review, f.MAX_REVIEW, source_review_sha256)
    review = h._json(review_data, "private pre-extraction review")
    f._keys(review, SOURCE_REVIEW_FIELDS, "private pre-extraction review")
    if review["schema"] != SOURCE_REVIEW_SCHEMA or any(review[flag] is not True for flag in f.REVIEW_FLAGS):
        raise h.NasoFieldError("External pre-extraction review is incomplete")
    approval_data = _pinned(tree, approval, MAX_APPROVAL, approval_sha256)
    stage = h._json(approval_data, "private stage approval")
    f._keys(stage, TEST_APPROVAL_FIELDS if split == "test" else APPROVAL_FIELDS,
            "private stage approval")
    f._check_equal({k: stage[k] for k in ("schema", "split", "source_review_sha256",
                   "backbone_sha256", "preprocess", "feature_extraction_approved")},
                   {"schema": TEST_APPROVAL_SCHEMA if split == "test" else APPROVAL_SCHEMA, "split": split,
                    "source_review_sha256": source_review_sha256,
                    "backbone_sha256": h.BACKBONE_SHA256, "preprocess": h.PREPROCESS,
                    "feature_extraction_approved": True}, "external split approval")
    p = _pinned(tree, plan, h.MAX_REGISTRATION, review["plan_sha256"])
    r = _pinned(tree, rationale, h.MAX_REGISTRATION, review["rationale_sha256"])
    m = _pinned(tree, manifest, f.MAX_MANIFEST, review["manifest_sha256"])
    e = _pinned(tree, evidence, f.MAX_EVIDENCE, review["evidence_sha256"])
    if stage["evidence_sha256"] != review["evidence_sha256"]:
        raise h.NasoFieldError("Stage approval differs from external review evidence")
    _, plan_hash, rationale_hash = _metadata(p, r, m)
    if (plan_hash, rationale_hash) != (review["plan_sha256"], review["rationale_sha256"]):
        raise h.NasoFieldError("Private preregistration changed")
    rows = f._read_rows(m)
    selected = _selected(rows, review, split)
    index_data = _pinned(tree, index, MAX_INDEX, stage["index_sha256"])
    result = _index(h._json(index_data, "private image index"), selected, split)
    if split == "test":
        if test_gate is None or stage["partition_not_previously_inspected_for_selection"] is not True:
            raise h.NasoFieldError("Test extraction requires independently approved frozen calibration")
        _verify_frozen_test_gate(tree, test_gate, stage, review, p, r, m, e)
    return selected, result


def _feature(vector):
    a = np.asarray(vector)
    if (a.shape != (h.FEATURES,) or a.dtype.kind not in "fiu"
            or not np.isfinite(a).all() or (a > h.MAX_NUMERIC).any()
            or (a < -h.MAX_NUMERIC).any()):
        raise h.NasoFieldError("Invalid encoder feature")
    return a.astype(np.float64).tolist()


def extract(*, private_root, split, output, backbone, backbone_config,
            calibration=None, fit_review=None, fit_receipt=None, head=None,
            train_features=None, test_approval_evidence=None, **metadata):
    """Build split-specific features from verified bytes, no real-data approval."""
    if split not in SPLITS:
        raise h.NasoFieldError("Unknown extraction split")
    # Prevent an output being confused with a split input.
    parts = _parts(output)
    if parts != ["features", split + ".json"]:
        raise h.NasoFieldError("Output must be the new private JSON for the requested split")
    # Metadata/config/index path roles prevent accidental heldout pixel reads
    # even when a caller supplies the wrong input path to a metadata option.
    for name in ("plan", "rationale", "manifest", "source_review", "evidence"):
        parts = _parts(metadata[name])
        if len(parts) != 2 or parts[0] != "metadata":
            raise h.NasoFieldError("Review inputs must be in private metadata directory")
    for name in ("approval", "index"):
        parts = _parts(metadata[name])
        if len(parts) != 3 or parts[:2] != ["metadata", split]:
            raise h.NasoFieldError("Stage inputs must be in requested split metadata directory")
    for path in (backbone, backbone_config):
        parts = _parts(path)
        if len(parts) != 2 or parts[0] != "encoder":
            raise h.NasoFieldError("Encoder inputs must be in private encoder directory")
    test_gate = dict(calibration=calibration, fit_review=fit_review, fit_receipt=fit_receipt,
                     head=head, train_features=train_features, test_approval_evidence=test_approval_evidence)
    if split == "test":
        for name, value in test_gate.items():
            parts = _parts(value)
            expected = (["metadata", "validation"] if name == "calibration" else
                        ["metadata", "test"] if name == "test_approval_evidence" else
                        ["metadata", "train"])
            if name == "train_features":
                if parts != ["features", "train.json"]:
                    raise h.NasoFieldError("Test gate requires exact private train feature artifact")
            elif len(parts) != 3 or parts[:2] != expected:
                raise h.NasoFieldError("Test gate inputs must be in their designated private roles")
        if len(set(test_gate.values()) | set(metadata[n] for n in ("approval", "index"))) != len(test_gate)+2:
            raise h.NasoFieldError("Test gate input paths must be distinct")
    elif any(value is not None for value in test_gate.values()):
        raise h.NasoFieldError("Training and validation extraction must not access test gate inputs")
    else:
        test_gate = None
    with PrivateTree(private_root) as tree:
        tree.require_new(output)
        selected, index = _prepare(tree, split=split, test_gate=test_gate, **metadata)
        # Validate immutable local checkpoints before optional imports or encoding.
        config = tree.read(backbone_config, h.MAX_CONFIG)
        weights = tree.read(backbone, h.BACKBONE_BYTES)
        model = h.load_backbone_bytes(weights, config)
        del weights, config
        import torch
        torch.set_num_threads(1)
        result = []
        for token in sorted(selected):
            row, review, views = selected[token]
            paths = index[token]
            original = _pinned(tree, paths["original"], h.MAX_IMAGE_BYTES, review["original_sha256"])
            # Also require original itself to be a bounded decodable image even
            # where full-frame is separately reviewed; original never encoded twice.
            h._decode_rgb_bytes(original)
            for view in views:
                digest = review[view + "_sha256"]
                data = (original if paths[view] == paths["original"] else
                        _pinned(tree, paths[view], h.MAX_IMAGE_BYTES, digest))
                if h._digest(data) != digest:
                    raise h.NasoFieldError("Reviewed image digest mismatch")
                item = {"asset_id": token, "split": split,
                        "aphia_id": None if row["label_kind"] == "nonfish" else int(row["aphia_id"]),
                        "image_sha256": digest, "feature": _feature(h.encode_image_bytes(model, data))}
                if split != "train":
                    item.update(view=view, label_kind=row["label_kind"])
                result.append(item)
            del original, data
        payload = {"schema": f.FEATURE_SCHEMA if split == "train" else HELDOUT_SCHEMA,
                   "backbone": h.BACKBONE, "backbone_revision": h.BACKBONE_REVISION,
                   "backbone_sha256": h.BACKBONE_SHA256, "preprocess": h.PREPROCESS,
                   "feature_dimension": h.FEATURES, "rows": result}
        data = (h._canonical(payload) + "\n").encode()
        if not 0 < len(data) <= MAX_OUTPUT:
            raise h.NasoFieldError("Feature output exceeds private artifact limit")
        tree.atomic_new(output, data)
    return {"status": "private_unvalidated_features", "split": split,
            "representatives": len(selected), "feature_rows": len(result),
            "features_sha256": h._digest(data), "scientific_validation": False,
            "scientific_accuracy_measured": False, "review_truth_verified": False,
            "training_authorized_by_interface": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="split", required=True)
    for split in SPLITS:
        command = sub.add_parser(split)
        command.add_argument("--private-root", required=True)
        for name in ("plan", "rationale", "manifest", "source_review", "evidence",
                     "approval", "index", "backbone", "backbone_config", "output",
                     "source_review_sha256", "approval_sha256"):
            command.add_argument("--" + name.replace("_", "-"), required=True)
        if split == "test":
            for name in TEST_GATE_PATHS:
                command.add_argument("--" + name.replace("_", "-"), required=True)
    args = vars(parser.parse_args(argv))
    try:
        summary = extract(**args)
    except (h.NasoFieldError, ValueError, RuntimeError, OSError, TypeError, ImportError,
            RecursionError, OverflowError, KeyError):
        parser.exit(2, "Naso field extraction blocked: invalid private inputs, stage approval, bytes or output.\n")
    print(h._canonical(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
