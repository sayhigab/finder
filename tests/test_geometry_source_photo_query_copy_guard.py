"""Synthetic image transformations; no models, data download or real labels."""
import io
import importlib.util
import unittest
from unittest.mock import patch
import numpy as np
from PIL import Image, ImageDraw, ImageOps
from finder_audit import source_photo_query_copy_guard as c
import test_source_photo_retrieval as fixture


class CopyGuardTest(unittest.TestCase):
    setUp = fixture.RetrievalTest.setUp
    put = fixture.RetrievalTest.put

    def image(self, seed):
        rng = np.random.default_rng(seed)
        return Image.fromarray(rng.integers(0, 256, (250, 400, 3), dtype=np.uint8))

    def row(self, im, name):
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        raw = buf.getvalue()
        return {"file": name, "bytes": len(raw), "sha256": self.put(name, raw)}

    def test_transform_hashes_both_directions(self):
        im = self.image(5)
        a = c.fingerprints(im)
        for variant in (ImageOps.mirror(im), im.transpose(Image.Transpose.ROTATE_90),
                        im.crop((40, 25, 360, 225))):
            b = c.fingerprints(variant)
            self.assertTrue(c.hash_candidate(a, b))
            self.assertTrue(c.hash_candidate(b, a))

    def test_candidate_only_aggregate_no_identity_or_certification(self):
        im = self.image(8)
        rows = [self.row(im, "private.png"), self.row(self.image(9), "other.png")]
        with c.v._root_fd(self.root) as fd:
            result = c.screen(fd, ImageOps.mirror(im), rows, "hash")
        self.assertEqual(result["status"], "review_required")
        self.assertEqual(result["compared_reference_assets"], 2)
        self.assertEqual(result["candidate_reference_assets"], 1)
        self.assertFalse(result["confirmed_duplicates"])
        self.assertFalse(result["independence_certified"])
        self.assertNotIn("private", str(result))

    def test_no_candidate_and_off_are_not_independence(self):
        im = self.image(40)
        rows = [self.row(self.image(12), "other.png")]
        with c.v._root_fd(self.root) as fd:
            for mode, status in (("off", "not_run"), ("hash", "no_candidates")):
                result = c.screen(fd, im, rows, mode)
                self.assertEqual(result["status"], status)
                self.assertFalse(result["independence_certified"])

    @unittest.skipUnless(importlib.util.find_spec("cv2"), "optional geometry extra")
    def test_geometry_recovers_offcenter_transformed_copy_without_hash_gate(self):
        rng = np.random.default_rng(17)
        im = Image.new("RGB", (640, 480), (25, 34, 42))
        draw = ImageDraw.Draw(im)
        for _ in range(170):
            x, y = (int(z) for z in rng.integers((5, 5), (600, 445)))
            w, h = (int(z) for z in rng.integers(6, 36, 2))
            color = tuple(int(z) for z in rng.integers(30, 255, 3))
            draw.rectangle((x, y, x+w, y+h), fill=color)
        query = ImageOps.mirror(im.crop((35, 30, 470, 340)))
        row = self.row(im, "private.png")
        with c.v._root_fd(self.root) as fd:
            result = c.screen(fd, query, [row], "hash_geometry")
        self.assertEqual(result["status"], "review_required")
        self.assertEqual(result["geometry_candidates"], 1)
        self.assertEqual(result["candidate_reference_assets"], 1)
        self.assertFalse(result["independence_certified"])

    def test_context_screen_requires_geometry_and_filters_rights_hold(self):
        import json
        from finder_audit import source_photo_rights_hold as rights
        a=fixture.RetrievalTest.row(self,1,modality=c.r.UNLINKED_CONTEXT)
        b=fixture.RetrievalTest.row(self,2,modality=c.r.UNLINKED_CONTEXT)
        # Metadata binding is already reviewed; test selection, not fake geometry.
        with c.v._root_fd(self.root) as fd:
            audit=c.r.summarize(fd,[a,b])
        registry={"rows":[a,b],"audit":audit}
        rp="a"*64
        raw=json.dumps({"schema":rights.SCHEMA,"usage":c.r.USAGE,"registry_sha256":rp,"holds":[
            {"record_id":a["record_id"],"original_sha256":a["sha256"],"reason":"conflicting_license",
             "evidence_urls":["https://museum.invalid/rights"],"note":"synthetic"}]}).encode()
        hp=self.put("holds.json",raw)
        with c.v._root_fd(self.root) as fd, patch.object(c,"screen",return_value={"status":"no_candidates"}) as screen:
            for mode in ("off","hash"):
                with self.assertRaises(c.h.NasoFieldError):
                    c.screen_context(fd,self.image(77),registry,mode,"holds.json",hp,rp)
            with self.assertRaises(c.h.NasoFieldError):
                c.screen_context(fd,self.image(77),registry,"hash_geometry")
            c.screen_context(fd,self.image(77),registry,"hash_geometry","holds.json",hp,rp)
            self.assertEqual(screen.call_count,1)
            self.assertEqual(screen.call_args.args[2],[b])

    def test_school_context_selection_covers_aliases_without_double_comparing_gallery(self):
        import json
        from finder_audit import source_photo_rights_hold as rights
        school = "natural_underwater_school_context"
        a, b, held = [fixture.RetrievalTest.row(self,i,modality=school) for i in (1,2,3)]
        alias, held_alias = [fixture.RetrievalTest.row(self,i) for i in (4,5)]
        for source, other, photo_id in ((a,alias,101),(held,held_alias,102)):
            source["asset_url"] = f"https://inaturalist-open-data.s3.amazonaws.com/photos/{photo_id}/large.jpg"
            other["asset_url"] = f"https://inaturalist-open-data.s3.amazonaws.com/photos/{photo_id}/original.jpg"
        rows=[a,b,held,alias,held_alias]
        with c.v._root_fd(self.root) as fd:
            audit=c.r.summarize(fd,rows)
        rp="a"*64
        hp=self.put("holds.json",json.dumps({"schema":rights.SCHEMA,"usage":c.r.USAGE,
            "registry_sha256":rp,"holds":[{"record_id":held["record_id"],"original_sha256":held["sha256"],
            "reason":"conflicting_license","evidence_urls":["https://museum.invalid/rights"],"note":"synthetic"}]}).encode())
        registry={"rows":rows,"audit":audit}
        with c.v._root_fd(self.root) as fd, patch.object(c,"screen",return_value={"status":"no_candidates"}) as screen:
            # Historical school-only query modes do not claim contextual screening.
            for mode in ("off","hash"):
                self.assertIsNone(c.screen_context(fd,self.image(6),registry,mode,"holds.json",hp,rp))
            screen.assert_not_called()
            with self.assertRaises(c.h.NasoFieldError):
                c.screen_context(fd,self.image(6),registry,"hash_geometry")
            c.screen_context(fd,self.image(6),registry,"hash_geometry","holds.json",hp,rp,gallery_rows=[b])
            self.assertEqual(screen.call_count,1)
            self.assertEqual(screen.call_args.args[2],[a,alias])

    @unittest.skipUnless(importlib.util.find_spec("cv2"), "optional geometry extra")
    def test_school_outside_gallery_copy_is_screened(self):
        import json
        from finder_audit import source_photo_rights_hold as rights
        source=fixture.RetrievalTest.row(self,1,modality="natural_underwater_school_context")
        im=self.image(91)
        source.update(self.row(im,source["file"]))
        with c.v._root_fd(self.root) as fd:
            audit=c.r.summarize(fd,[source])
        rp="a"*64
        hp=self.put("holds.json",json.dumps({"schema":rights.SCHEMA,"usage":c.r.USAGE,
            "registry_sha256":rp,"holds":[]}).encode())
        with c.v._root_fd(self.root) as fd:
            registry={"rows":[source],"audit":audit}
            result=c.screen_context(fd,ImageOps.mirror(im),registry,"hash_geometry","holds.json",hp,rp)
            self.assertEqual(result["status"],"review_required")
            self.assertEqual(result["compared_reference_assets"],1)
            self.assertEqual(result["candidate_reference_assets"],1)
            self.assertFalse(result["confirmed_duplicates"])
            # The same already-screened gallery row must not be inspected twice.
            result=c.screen_context(fd,im,registry,"hash_geometry","holds.json",hp,rp,gallery_rows=[source])
            self.assertEqual(result["status"],"no_references")
            self.assertEqual(result["compared_reference_assets"],0)

    def test_disputed_source_requires_geometry_and_pinned_rights(self):
        from finder_audit import source_photo_rights_hold as rights
        import json
        disputed, related, negative = [fixture.RetrievalTest.row(self,i) for i in (1,2,3)]
        disputed["reviews"][0]["source_taxon_conflict"]=True
        for source in (disputed,related):
            source["capture_group"]="a"*64
        # Same campaign is not a focal or digital identity.
        negative["source_event"]=disputed["source_event"]
        rows=[disputed,related,negative]
        with c.v._root_fd(self.root) as fd:
            audit=c.r.summarize(fd,rows)
        rp="a"*64
        hp=self.put("holds.json",json.dumps({"schema":rights.SCHEMA,"usage":c.r.USAGE,
            "registry_sha256":rp,"holds":[]}).encode())
        registry={"rows":rows,"audit":audit}
        with c.v._root_fd(self.root) as fd, patch.object(c,"screen") as screen:
            for mode in ("off","hash"):
                with self.assertRaises(c.h.NasoFieldError):
                    c.screen_context(fd,self.image(1),registry,mode,"holds.json",hp,rp)
            with self.assertRaises(c.h.NasoFieldError):
                c.screen_context(fd,self.image(1),registry,"hash_geometry")
            with self.assertRaises(c.h.NasoFieldError):
                c.screen_context(fd,self.image(1),registry,"hash_geometry","holds.json","b"*64,rp)
            screen.assert_not_called()
            c.screen_context(fd,self.image(1),registry,"hash_geometry","holds.json",hp,rp)
            self.assertEqual(screen.call_args.args[2],[disputed,related])

    def test_disputed_screen_excludes_held_digital_alias_and_other_quarantines(self):
        from finder_audit import source_photo_rights_hold as rights
        import json
        cleared, held, alias, unclear, unclear_alias = [fixture.RetrievalTest.row(self,i) for i in range(1,6)]
        for row in (cleared,held,unclear):
            row["reviews"][0]["source_taxon_conflict"]=True
        # Exact platform photo ID is an offline metadata relationship only.
        for a,b,pid in ((held,alias,101),(unclear,unclear_alias,102)):
            a["asset_url"]=f"https://inaturalist-open-data.s3.amazonaws.com/photos/{pid}/large.jpg"
            b["asset_url"]=f"https://inaturalist-open-data.s3.amazonaws.com/photos/{pid}/original.jpg"
        unclear["rights_state"]="unknown"
        rows=[cleared,held,alias,unclear,unclear_alias]
        with c.v._root_fd(self.root) as fd:
            audit=c.r.summarize(fd,rows)
        rp="a"*64
        hp=self.put("holds.json",json.dumps({"schema":rights.SCHEMA,"usage":c.r.USAGE,
            "registry_sha256":rp,"holds":[{"record_id":alias["record_id"],"original_sha256":alias["sha256"],
            "reason":"conflicting_license","evidence_urls":["https://museum.invalid/rights"],"note":"synthetic"}]}).encode())
        registry={"rows":rows,"audit":audit}
        with c.v._root_fd(self.root) as fd, patch.object(c,"screen") as screen:
            c.screen_context(fd,self.image(1),registry,"hash_geometry","holds.json",hp,rp)
            self.assertEqual(screen.call_args.args[2],[cleared])

    @unittest.skipUnless(importlib.util.find_spec("cv2"), "optional geometry extra")
    def test_mirrored_disputed_photo_screen_never_nominal(self):
        from finder_audit import source_photo_rights_hold as rights
        import json
        source=fixture.RetrievalTest.row(self,1)
        im=self.image(91)
        source.update(self.row(im,source["file"]))
        source["reviews"][0]["source_taxon_conflict"]=True
        with c.v._root_fd(self.root) as fd:
            audit=c.r.summarize(fd,[source])
        self.assertEqual(audit[source["record_id"]]["state"],"quarantined")
        rp="a"*64
        hp=self.put("holds.json",json.dumps({"schema":rights.SCHEMA,"usage":c.r.USAGE,
            "registry_sha256":rp,"holds":[]}).encode())
        with c.v._root_fd(self.root) as fd:
            result=c.screen_context(fd,ImageOps.mirror(im),{"rows":[source],"audit":audit},
                                    "hash_geometry","holds.json",hp,rp)
        self.assertEqual(result["status"],"review_required")
        self.assertEqual(result["compared_reference_assets"],1)
        self.assertFalse(result["confirmed_duplicates"])

    def test_budget_pin_and_required_geometry_dependency(self):
        im = self.image(8)
        row = self.row(im, "private.png")
        with c.v._root_fd(self.root) as fd:
            with self.assertRaises(c.h.NasoFieldError):
                c.screen(fd, im, [row] * (c.MAX_REFERENCES + 1), "hash")
            with self.assertRaises(c.h.NasoFieldError):
                c.screen(fd, im, [dict(row, sha256="a"*64)], "hash")
            with patch.object(c.g, "_opencv", side_effect=RuntimeError("not installed")):
                with self.assertRaises(RuntimeError):
                    c.screen(fd, im, [row], "hash_geometry")
