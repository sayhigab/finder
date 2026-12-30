"""Only synthetic private fixtures. No images, weights or real labels."""
import contextlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from finder_audit import stegastes_reference as r


class ReferenceTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()

    def put(self, name, obj):
        data = (r.h._canonical(obj) + "\n").encode()
        path = self.root / name
        path.write_bytes(data)
        path.chmod(0o600)
        return r.h._digest(data)

    @staticmethod
    def token(value):
        return r.h._digest(value.encode())

    def fixture(self, stage, count=20, prior=None, modify=None):
        rows, features = [], []
        for k, label in enumerate(r.LABELS):
            for j in range(count):
                unique = f"{stage}-{k}-{j}"
                vector = [0.0] * 384
                vector[k] = 1.0
                vector[2] = j / 1000 + (r.STAGES.index(stage) + 1) / 10
                row = {f: self.token(unique + f) for f in (*r.DIGESTS, *r.GROUPS)}
                row.update(label=label, source="fixture-source",
                           date="2024-02-01" if stage == "test" else "2023-12-31", country="BR")
                row["embedding_sha256"] = self.token(r.h._canonical(vector))
                rows.append(row)
                features.append({"asset": row["asset"], "image_sha256": row["image_sha256"], "vector": vector})
        obj = {"schema": r.PREFIX+"manifest-v1", "stage": stage, "protocol": r.SPEC,
               "group_domain": self.token("fixture-domain"), "rows": rows, "independently_reviewed": True,
               "before_scores": True, "groups_complete": True, "licenses_checked": True,
               "labels_reviewed": True, "external_collection": stage == "test"}
        if modify:
            modify(obj, features)
        m = self.put(stage+"-m.json", obj)
        f = self.put(stage+"-f.json", {"schema":r.PREFIX+"features-v1", "manifest_sha256":m,
                                      "encoder":r.SPEC["encoder"], "rows":features})
        e = self.put(stage+"-e.json", {"synthetic_fixture_only":True})
        a = self.put(stage+"-a.json", {"schema": r.PREFIX+"approval-v1", "stage":stage, "protocol":r.SPEC,
                                      "manifest_sha256":m, "features_sha256":f, "evidence_sha256":e,
                                      "previous":prior or {}, "approval_effective":True,
                                      "independent_review": True, "partition_not_used_for_selection":True})
        flags = [stage, "--private-root", str(self.root), "--approval", stage+"-a.json",
                 "--approval-sha256", a, "--evidence", stage+"-e.json",
                 "--manifest", stage+"-m.json", "--features", stage+"-f.json"]
        if stage != "test":
            flags += ["--output", stage+"-receipt.json"]
        return flags, obj

    def call(self, flags):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = r.main(flags)
        return code, json.loads(stdout.getvalue()) if code == 0 else stderr.getvalue()

    def gallery(self):
        flags, obj = self.fixture("development", 21)
        code, out = self.call(flags)
        self.assertEqual(code, 0, out)
        sha = out["gallery_receipt_sha256"]
        self.assertEqual(out["support"]["representatives_by_label"], dict.fromkeys(r.LABELS, 20))
        return {"gallery_sha256":sha}, ["--gallery", "development-receipt.json", "--gallery-sha256", sha,
                                     "--gallery-manifest", "development-m.json",
                                     "--gallery-features", "development-f.json"], obj

    def calibration(self):
        prior, gallery_flags, _ = self.gallery()
        flags, _ = self.fixture("validation", 10, prior)
        code, out = self.call(flags + gallery_flags)
        self.assertEqual(code, 0, out)
        sha = out["calibration_receipt_sha256"]
        prior["calibration_sha256"] = sha
        self.assertGreater(out["threshold"], 0)
        return prior, gallery_flags + ["--calibration", "validation-receipt.json",
                                       "--calibration-sha256", sha,
                                       "--calibration-manifest", "validation-m.json"]

    def test_end_to_end_entrypoint(self):
        prior, flags = self.calibration()
        test, _ = self.fixture("test", 20, prior)
        command = [sys.executable, "-m", "finder_audit.stegastes_reference", *test, *flags]
        proc = subprocess.run(command, capture_output=True, text=True, check=True)
        out = json.loads(proc.stdout)
        self.assertEqual(out["metrics"]["n_event_label_representatives"], 40)
        self.assertEqual(out["support"]["components"], 40)
        self.assertFalse(out["model_eligible"])
        self.assertFalse(out["scientific_validation"])
        self.assertIsNone(out["confidence"])
        self.assertFalse(any(t in proc.stdout for t in ("fixture-source", "image_sha256", self.token("test-0-0asset"))))
        self.assertEqual((self.root/"development-receipt.json").stat().st_mode & 0o777, 0o600)

    def test_cross_split_rejected_before_feature_read(self):
        prior, flags, development = self.gallery()
        def modify(obj, features):
            obj["rows"][0]["observer"] = development["rows"][0]["observer"]
        test, _ = self.fixture("validation", 10, prior, modify)
        reads = []
        old = r.pin_read
        def monitor(fd, filename, *args, **kw):
            reads.append(filename)
            return old(fd, filename, *args, **kw)
        with patch.object(r, "pin_read", monitor):
            code, _ = self.call(test + flags)
        self.assertEqual(code, 2)
        self.assertNotIn("validation-f.json", reads)

    def test_unapproved_test_never_reads_vectors(self):
        prior, flags = self.calibration()
        prior["calibration_sha256"] = "f" * 64
        test, _ = self.fixture("test", 20, prior)
        reads = []
        old = r.pin_read
        def monitor(fd, filename, *args, **kw):
            reads.append(filename)
            return old(fd, filename, *args, **kw)
        with patch.object(r, "pin_read", monitor):
            code, _ = self.call(test + flags)
        self.assertEqual(code, 2)
        self.assertNotIn("test-f.json", reads)

    def test_within_split_shared_event_transitive_mixed_labels(self):
        def modify(obj, features):
            rows = obj["rows"]
            rows[1]["event"] = rows[0]["event"]
            rows[2]["site"] = rows[1]["site"]
            rows[23]["credit"] = rows[2]["credit"]
        flags, obj = self.fixture("development", 23, modify=modify)
        code, out = self.call(flags)
        self.assertEqual(code, 0, out)
        self.assertEqual(out["support"]["components"], 43)
        self.assertEqual(out["support"]["mixed_label_components"], 1)
        self.assertEqual(out["support"]["representatives_by_label"], dict.fromkeys(r.LABELS,20))
        selected, stats = r.representatives(obj,"development")
        obj["rows"].reverse()
        selected2, stats2 = r.representatives(obj,"development")
        self.assertEqual(selected, selected2)
        self.assertEqual(stats, stats2)

    def test_test_shared_component_across_labels(self):
        prior, flags = self.calibration()
        def modify(obj, _):
            obj["rows"][0]["event"] = obj["rows"][20]["event"]
        test, _ = self.fixture("test", 20, prior, modify)
        code, out = self.call(test+flags)
        self.assertEqual(code,0,out)
        self.assertEqual(out["support"]["selected_components"],39)
        self.assertEqual(out["support"]["selected_mixed_label_components"],1)
        self.assertEqual(out["metrics"]["n_event_label_representatives"],40)

    def test_events_not_components_gallery_and_calibration(self):
        def modify(obj, _):
            for row in obj["rows"]:
                row["observer"] = self.token(obj["stage"] + "-one-observer")
        dev, _ = self.fixture("development", 20, modify=modify)
        code, out = self.call(dev)
        self.assertEqual(code, 0, out)
        self.assertEqual(out["support"]["selected_components"], 1)
        self.assertEqual(out["support"]["selected_events"], 40)
        sha = out["gallery_receipt_sha256"]
        val, _ = self.fixture("validation", 10, {"gallery_sha256": sha}, modify)
        flags = ["--gallery", "development-receipt.json", "--gallery-sha256", sha,
                 "--gallery-manifest", "development-m.json", "--gallery-features", "development-f.json"]
        code, out = self.call(val + flags)
        self.assertEqual(code, 0, out)
        self.assertEqual(out["support"]["selected_components"], 1)
        self.assertEqual(out["support"]["selected_events"], 20)

    def test_test_diversity_floor(self):
        prior, flags = self.calibration()
        def clustered(obj, _):
            # Every class has twenty event proxies, but only FIVE components.
            # Each component has a different site, observer and credit token.
            for i, row in enumerate(obj["rows"]):
                bucket = i % 5
                for field in ("site", "observer", "credit"):
                    row[field] = self.token(f"test-{field}-{bucket}")
        test, _ = self.fixture("test", 20, prior, clustered)
        code, out = self.call(test + flags)
        self.assertEqual(code, 0, out)
        self.assertEqual(out["support"]["selected_components"], 5)
        self.assertEqual(out["support"]["selected_mixed_label_components"], 5)
        self.assertEqual(out["support"]["selected_components_by_label"], dict.fromkeys(r.LABELS, 5))
        self.assertEqual(out["support"]["selected_events"], 40)
        for field in ("site", "credit", "observer"):
            def fail_floor(obj, features):
                clustered(obj, features)
                # Merge two transitive clusters, leaving 4 clusters even when
                # observer and site diversity individually pass.
                obj["rows"][0][field] = obj["rows"][1][field]
            test, _ = self.fixture("test", 20, prior, fail_floor)
            self.assertEqual(self.call(test + flags)[0], 2)

    def test_focal_asset_group_cannot_cross_events(self):
        def bad(obj, _):
            obj["rows"][1]["asset_group"] = obj["rows"][0]["asset_group"]
        dev, _ = self.fixture("development", 21, modify=bad)
        self.assertEqual(self.call(dev)[0], 2)
        def same_event(obj, _):
            bad(obj, _)
            obj["rows"][1]["event"] = obj["rows"][0]["event"]
        dev, _ = self.fixture("development", 21, modify=same_event)
        code, out = self.call(dev)
        self.assertEqual(code, 0, out)
        self.assertEqual(out["support"]["events_by_label"][r.LABELS[0]], 20)

    def test_reserve_recent_records_and_cross_cohort(self):
        flags, _ = self.fixture("development", modify=lambda obj,_: obj["rows"][0].update(date="2024-01-01"))
        self.assertEqual(self.call(flags)[0], 2)
        prior, flags, development = self.gallery()
        val, _ = self.fixture("validation", 10, prior,
                              modify=lambda obj,_: obj["rows"][0].update(date="2024-01-01"))
        self.assertEqual(self.call(val + flags)[0], 2)
        val, _ = self.fixture("validation", 10, prior,
                              modify=lambda obj,_: obj["rows"][0].update(cohort=development["rows"][0]["cohort"]))
        self.assertEqual(self.call(val + flags)[0], 2)

    def test_focal_conflicting_label_same_event(self):
        def modify(obj, _):
            first, second = obj["rows"][0], obj["rows"][20]
            second["asset_group"] = first["asset_group"]
            second["event"] = first["event"]
        dev, _ = self.fixture("development", 20, modify=modify)
        self.assertEqual(self.call(dev)[0], 2)

    def test_invalid_feature_zero_and_shape(self):
        for vector in ([0.0]*384,[0.0]*383,[False]*384):
            def modify(obj, features):
                features[0]["vector"] = vector
                obj["rows"][0]["embedding_sha256"] = self.token(r.h._canonical(vector))
            flags, _ = self.fixture("development", modify=modify)
            self.assertEqual(self.call(flags)[0], 2)
        with self.assertRaises(r.h.NasoFieldError):
            r.h._array([float("nan")]*384,(384,))

    def test_bad_scope_or_support(self):
        prior, flags = self.calibration()
        for field, value in (("country","US"),("date","2023-12-31")):
            def modify(obj, features):
                obj["rows"][0][field] = value
            test, _ = self.fixture("test", 20, prior, modify)
            self.assertEqual(self.call(test+flags)[0],2)
        test, _ = self.fixture("test", 19, prior)
        self.assertEqual(self.call(test+flags)[0],2)

    def test_path_guards_and_existing_output(self):
        flags, _ = self.fixture("development")
        self.assertEqual(self.call(flags)[0],0)
        self.assertEqual(self.call(flags)[0],2)
        os.remove(self.root/"development-receipt.json")
        (self.root/"link").symlink_to(self.root/"development-f.json")
        flags[flags.index("--features")+1]="link"
        self.assertEqual(self.call(flags)[0],2)

    def test_calibration_ties_abstentions(self):
        a,b = r.LABELS
        scored = [(a,a,.3),(a,b,.1),(b,b,.4),(b,b,0)]
        threshold, m = r.calibrate(scored)
        self.assertEqual(threshold,.3)
        self.assertEqual(m["macro_recall"],.5)
        self.assertEqual(m["micro_recall"],.5)
        self.assertEqual(m["coverage"],.5)
        self.assertEqual(m["abstained_by_label"],{a:1,b:1})
        self.assertIsNone(r.calibrate([(a,b,1),(b,a,1)])[0])

    def test_manifest_no_duplicate_digest_and_review(self):
        def modify(obj, features):
            obj["rows"][1]["image_sha256"]=obj["rows"][0]["image_sha256"]
        flags,_=self.fixture("development",modify=modify)
        self.assertEqual(self.call(flags)[0],2)
        flags,_=self.fixture("development",modify=lambda obj,_: obj.update(labels_reviewed=False))
        self.assertEqual(self.call(flags)[0],2)

if __name__ == "__main__":
    unittest.main()
