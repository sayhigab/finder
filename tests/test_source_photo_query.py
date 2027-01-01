"""Synthetic-only nominal query tests, no real source photo access."""
import contextlib
import io
import importlib.util
import json
from unittest.mock import patch
from types import SimpleNamespace
import sys
import unittest

import numpy as np
from PIL import Image

from finder_audit import source_photo_query as q
import test_source_photo_retrieval as fixture


class QueryTest(unittest.TestCase):
    # Reuse the original registry fixture constructors without inheriting its tests.
    setUp = fixture.RetrievalTest.setUp
    put = fixture.RetrievalTest.put
    jsonfile = fixture.RetrievalTest.jsonfile
    row = fixture.RetrievalTest.row
    box = fixture.RetrievalTest.box
    setup_case = fixture.RetrievalTest.setup_case

    def fixture(self, rows, known=None, boxes=None):
        f, _, _ = self.setup_case(rows, boxes)
        if known is None:
            buf = io.BytesIO()
            Image.new("RGB",(400,250),(25,33,42)).save(buf,"PNG")
            raw = buf.getvalue()
        else:
            raw = (self.root/known["file"]).read_bytes()
        pin = self.put("query.png", raw)
        cfg = self.put("config.json", b"synthetic config")
        self.put("weights.safetensors", b"synthetic weights")
        f += ["--query","query.png","--query-sha256",pin,
              "--backbone","weights.safetensors","--backbone-config","config.json",
              "--usage",q.r.USAGE]
        return f, cfg

    def call(self, flags, cfg, good=True):
        stdout, stderr = io.StringIO(), io.StringIO()
        def vector(model, im):
            self.assertIsNotNone(model)
            return np.ones(3)/np.sqrt(3)
        torch = SimpleNamespace(get_num_threads=lambda: 1, get_num_interop_threads=lambda: 1, set_num_threads=lambda n: None, set_num_interop_threads=lambda n: None)
        with patch.object(q,"CONFIG_SHA256",cfg), patch.object(q.h,"_validate_backbone_config_bytes"), \
                patch.object(q.h,"_validate_backbone_weight_bytes"), \
                patch.object(q.h,"load_backbone_bytes",return_value=object()) as load, \
                patch.object(q.d,"_dino_descriptor",side_effect=vector) as encode, \
                patch.dict(sys.modules,{"torch":torch}), \
                contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):
            status=q.main(flags)
        self.assertEqual(status,0 if good else 2,stderr.getvalue())
        for secret in ("private1","museum.invalid","Private Credit","query.png","photo1.png"):
            self.assertNotIn(secret,stdout.getvalue()+stderr.getvalue())
        return (json.loads(stdout.getvalue()) if good else stderr.getvalue(), load.call_count, encode.call_count)

    def base(self):
        return [self.row(1),self.row(2),self.row(3,"chirurgus"),self.row(4,"chirurgus")]

    def test_explicit_provenance_excludes_credit_alias_in_query_and_support(self):
        rows = self.base()
        a, b = rows[:2]
        a["photo_credit"] = "Synthetic Photographer"
        b["photo_credit"] = "(c) Synthetic Photographer, some rights reserved (CC BY)"
        a["asset_url"] = "https://inaturalist-open-data.s3.amazonaws.com/photos/201/original.jpg"
        b["asset_url"] = "https://inaturalist-open-data.s3.amazonaws.com/photos/202/original.jpg"
        selected, origin = q.filter_gallery(rows, rows, a["sha256"])
        self.assertEqual(selected, rows[2:])
        self.assertEqual(origin, "known_bytes_source_groups_excluded")
        selected, targets, controls = q.supported_gallery(rows, rows)
        self.assertEqual((selected, targets, controls), (rows[2:], 1, 0))

    def test_stdin_query_without_pin_no_file_write(self):
        rows=self.base()
        flags,cfg=self.fixture(rows,known=rows[0])
        query_path=self.root/"query.png"
        raw=query_path.read_bytes()
        query_path.unlink()
        for option in ("--query","--query-sha256"):
            idx=flags.index(option)
            del flags[idx:idx+2]
        flags += ["--query-stdin","--copy-guard","off"]
        fake=SimpleNamespace(buffer=io.BytesIO(raw),isatty=lambda:False)
        before=set(self.root.iterdir())
        with patch.object(q.sys,"stdin",fake):
            out,_,_=self.call(flags,cfg)
        self.assertEqual(out["origin"],"known_bytes_source_groups_excluded")
        self.assertEqual(set(self.root.iterdir()),before)
        self.assertNotIn("query_sha256",out)
        for bad in (b"",b"invalid image",raw):
            fake=SimpleNamespace(buffer=io.BytesIO(bad),isatty=lambda:False)
            with patch.object(q.sys,"stdin",fake):
                self.call(flags+["--query-sha256","a"*64],cfg,False)

    def test_stdin_defaults_to_geometry_guard_and_bounded_read(self):
        import argparse
        parser=argparse.ArgumentParser()
        q.add_query_arguments(parser)
        fake=SimpleNamespace(buffer=io.BytesIO(b"raw"),isatty=lambda:False)
        with patch.object(q.sys,"stdin",fake):
            raw,mode=q.query_arguments(parser,parser.parse_args(["--query-stdin"]))
        self.assertEqual((raw,mode),(b"raw","hash_geometry"))
        fake=SimpleNamespace(buffer=io.BytesIO(b"abcd"),isatty=lambda:False)
        with patch.object(q.h,"MAX_IMAGE_BYTES",3),patch.object(q.sys,"stdin",fake):
            with self.assertRaises(q.h.NasoFieldError):
                q.query_arguments(parser,parser.parse_args(["--query-stdin"]))

    def test_school_context_requires_current_hold_before_any_decode(self):
        from finder_audit import source_photo_rights_hold as rights
        rows=self.base()+[self.row(5,modality="natural_underwater_school_context")]
        held=rows[-1]
        flags,cfg=self.fixture(rows,boxes=[self.box(row) for row in rows[:-1]])
        with patch.object(q.r,"image_info",wraps=q.r.image_info) as inspect, \
                patch.object(q.v,"_image",wraps=q.v._image) as decode:
            self.assertEqual(self.call(flags,cfg,good=False)[1:],(0,0))
            inspect.assert_not_called()
            decode.assert_not_called()
        hold={"schema":rights.SCHEMA,"usage":q.r.USAGE,
              "registry_sha256":flags[flags.index("--registry-sha256")+1],
              "holds":[{"record_id":held["record_id"],"original_sha256":held["sha256"],
                        "reason":"conflicting_license","evidence_urls":["https://museum.invalid/rights"],
                        "note":"Fixture hold"}]}
        hp=self.jsonfile("hold.json",hold)
        old_inspect,old_decode=q.r.image_info,q.v._image
        def inspect(raw):
            self.assertNotEqual(q.h._digest(raw),held["sha256"])
            return old_inspect(raw)
        def decode(raw):
            self.assertNotEqual(q.h._digest(raw),held["sha256"])
            return old_decode(raw)
        with patch.object(q.r,"image_info",side_effect=inspect),patch.object(q.v,"_image",side_effect=decode):
            out,*calls=self.call(flags+["--holds","hold.json","--holds-sha256",hp],cfg)
        self.assertEqual(calls,[1,5])
        self.assertEqual(out["reviewed_gallery_assets"],4)
        self.assertEqual(out["status"],"abstain")
        self.assertEqual(out["rights_hold_manifest_sha256"],hp)

    @unittest.skipUnless(importlib.util.find_spec("cv2"), "optional geometry extra")
    def test_disputed_transformed_input_withholds_supported_gallery(self):
        from PIL import ImageOps
        from finder_audit import source_photo_rights_hold as rights
        disputed=self.row(5,"tractus")
        image=Image.fromarray(np.random.default_rng(92).integers(0,256,(250,400,3),dtype=np.uint8))
        original=io.BytesIO();image.save(original,"PNG")
        data=original.getvalue()
        disputed.update(sha256=self.put(disputed["file"],data),bytes=len(data))
        disputed["reviews"][0]["source_taxon_conflict"]=True
        rows=self.base()
        flags,cfg=self.fixture(rows+[disputed],boxes=[self.box(row) for row in rows])
        raw=io.BytesIO();ImageOps.mirror(image).save(raw,"JPEG",quality=85)
        flags[flags.index("--query-sha256")+1]=self.put("query.png",raw.getvalue())
        rp=flags[flags.index("--registry-sha256")+1]
        hp=self.jsonfile("holds.json",{"schema":rights.SCHEMA,"usage":q.r.USAGE,
            "registry_sha256":rp,"holds":[]})
        with patch.object(q.r,"image_info",wraps=q.r.image_info) as inspect:
            self.call(flags+["--copy-guard","hash_geometry"],cfg,good=False)
            inspect.assert_not_called()
        for mode in ("off","hash"):
            self.assertEqual(self.call(flags+["--holds","holds.json","--holds-sha256",hp,
                   "--copy-guard",mode],cfg,good=False)[1:],(0,0))
        out,*calls=self.call(flags+["--holds","holds.json","--holds-sha256",hp,
                                   "--copy-guard","hash_geometry"],cfg)
        self.assertEqual(calls,[0,0])
        self.assertEqual(out["supported_target_taxa"],2)
        self.assertEqual(out["copy_screen"]["status"],"no_candidates")
        self.assertEqual(out["context_copy_screen"]["status"],"review_required")
        self.assertEqual(out["candidate_reference_assets"],0)
        self.assertEqual(out["candidates"],[])

    def test_copy_guard_withholds_nominal_suggestions(self):
        from PIL import Image, ImageOps
        rows = self.base()
        flags, pins = self.fixture(rows)
        with Image.open(self.root / rows[0]["file"]) as original:
            buf = io.BytesIO()
            ImageOps.mirror(original).save(buf, format="JPEG", quality=80)
        pin = self.put("query.png", buf.getvalue())
        self.assertNotEqual(pin, rows[0]["sha256"])
        flags[flags.index("--query-sha256") + 1] = pin
        out, *calls = self.call(flags + ["--copy-guard", "hash"], pins)
        self.assertTrue(all(call == 0 for call in calls))
        self.assertEqual(out["reason"], "digital_copy_candidate_review_required")
        self.assertEqual(out["copy_screen"]["status"], "review_required")
        self.assertGreaterEqual(out["copy_screen"]["candidate_reference_assets"], 1)
        self.assertEqual(out["candidate_reference_assets"], 0)
        self.assertEqual(out["status"], "abstain")
        self.assertFalse(out["independence_certified"])
        self.assertEqual(out["candidates"], [])

    def test_no_control_still_abstains_with_nominal_suggestions(self):
        f,cfg=self.fixture(self.base())
        out,load,encode=self.call(f,cfg)
        self.assertEqual(out["status"],"abstain")
        self.assertTrue(out["control_missing"])
        self.assertEqual(out["reason"],"unknown_rejection_not_validated")
        self.assertEqual(out["origin"],"unknown_not_certified")
        self.assertEqual(out["supported_target_taxa"],2)
        self.assertEqual(len(out["candidates"]),2)
        self.assertEqual(load,1); self.assertEqual(encode,5)
        for row in out["candidates"]:
            self.assertEqual(set(row),{"taxon_name","rank","role"})
        for key in ("model_eligible","training_performed","scientific_validation","independence_certified"):
            self.assertFalse(out[key])
        self.assertIsNone(out["confidence"])
        self.assertNotIn("prediction",out)

    def test_crop_comparison_and_control(self):
        rows=self.base()+[self.row(5,"tractus")]
        f,cfg=self.fixture(rows)
        f += ["--top-k","4","--query-box","100","100","900","900"]
        out,_,encode=self.call(f,cfg)
        self.assertFalse(out["control_missing"])
        self.assertEqual(out["view_rule"],"whole_and_manual_crop_equal_weight")
        self.assertEqual(encode,12)
        self.assertEqual(len(out["candidates"]),3)
        self.assertTrue(any(x["role"]=="control_distractor" for x in out["candidates"]))

    def test_pin_tamper_and_invalid_crop(self):
        f,cfg=self.fixture(self.base())
        bad=f.copy();bad[bad.index("--query-sha256")+1]="a"*64
        self.assertEqual(self.call(bad,cfg,False)[1:],(0,0))
        bad=f+["--query-box","0","0","100","100"]
        self.assertEqual(self.call(bad,cfg,False)[1:],(0,0))
        self.assertEqual(self.call(f,"b"*64,False)[1:],(0,0))
        bad=f.copy();bad[bad.index("--boxes-sha256")+1]="c"*64
        self.assertEqual(self.call(bad,cfg,False)[1:],(0,0))

    def test_exact_source_excluded_and_no_support(self):
        rows=self.base()+[self.row(5,"tractus")]
        # Query is identical to row 1, also excludes row 2 by author.
        rows[1]["photo_credit"]="PRIVATE  CREDIT 1"
        f,cfg=self.fixture(rows,known=rows[0])
        out,load,encode=self.call(f,cfg)
        self.assertEqual(out["origin"],"known_bytes_source_groups_excluded")
        self.assertEqual(out["excluded_gallery_assets"],2)
        self.assertEqual(out["supported_target_taxa"],1)
        self.assertEqual(out["reason"],"insufficient_gallery_support")
        self.assertEqual(out["candidates"],[])
        self.assertEqual((load,encode),(0,0))

    def test_known_event_missing_and_unknown_ref_provenance(self):
        rows=self.base()
        rows[0]["source_event"]=None
        f,cfg=self.fixture(rows,known=rows[0])
        out,_,encode=self.call(f,cfg)
        self.assertEqual(out["origin"],"known_bytes_provenance_missing")
        self.assertEqual(out["candidates"],[])
        self.assertEqual(encode,0)
        f,cfg=self.fixture(rows)
        out,_,encode=self.call(f,cfg)
        self.assertEqual(out["origin"],"unknown_not_certified")
        self.assertEqual(out["excluded_gallery_assets"],1)
        self.assertEqual(out["candidates"],[])
        self.assertEqual(encode,0)

    def test_transitive_digital_group_and_shared_event(self):
        a,b,c,d=self.base()
        # Digital link via otherwise unselected row; different bytes and source
        # locators cannot escape an explicitly declared duplicate link.
        a["duplicate_group"]=b["duplicate_group"]="a"*64
        b["capture_group"]=c["capture_group"]="b"*64
        d["source_event"]=c["source_event"]
        related=q.known_related([a,b,c,d],a["sha256"])
        self.assertEqual({x["record_id"] for x in related},{x["record_id"] for x in (a,b,c)})
        filtered,origin=q.filter_gallery([a,b,c,d],[d],a["sha256"])
        self.assertEqual(filtered,[])
        self.assertEqual(origin,"known_bytes_source_groups_excluded")

    def test_transitive_credit_event_document_bridge_excludes_gallery(self):
        a,b,c,d=self.base()
        e=self.row(5,"tractus")
        # Other rows may be contextual or rights-held; the graph must be
        # built before selection, not just from the gallery.
        b["photo_credit"]="  PRIVATE  CREDIT 1 "
        c["source_event"]=b["source_event"]
        for row,panel in ((c,"A"),(d,"B")):
            row.update(asset_url=None,document_url="https://museum.invalid/figure.pdf",
                       document_sha256="d"*64,document_page=1,panel=panel)
        selected,origin=q.filter_gallery([a,b,c,d,e],[d,e],a["sha256"])
        self.assertEqual(selected,[e])
        self.assertEqual(origin,"known_bytes_source_groups_excluded")
        # Missing identity on a bridge must not become a clean singleton.
        b["source_event"]=None
        selected,origin=q.filter_gallery([a,b,c,d,e],[d,e],a["sha256"])
        self.assertEqual(selected,[])
        self.assertEqual(origin,"known_bytes_provenance_missing")

    def test_two_nominal_references_do_not_supply_support_via_hidden_bridge(self):
        a,b,c,d=self.base()
        bridge=self.row(8,"tractus")
        bridge["photo_credit"]=a["photo_credit"]
        bridge["source_event"]=b["source_event"]
        selected,n_targets,_=q.supported_gallery([a,b,c,d],[a,b,c,d,bridge])
        self.assertEqual(n_targets,1)
        self.assertNotIn(a,selected)
        self.assertNotIn(b,selected)
        self.assertEqual(q.supported_gallery([a,b,c,d])[1],2)

    def test_rank_uses_best_same_reference_and_topk(self):
        rows=self.base()
        query={"whole":np.array([1.,0.]),"crop":np.array([1.,0.])}
        # Label A has one strong whole but weak crop; label B's same-reference
        # average wins. Mixing different references would falsely favor label A.
        features=[{"whole":np.array([1.,0.]),"crop":np.array([0.,1.])},
                  {"whole":np.array([0.,1.]),"crop":np.array([1.,0.])},
                  {"whole":np.array([.8,.6]),"crop":np.array([.8,.6])},
                  {"whole":np.array([0.,1.]),"crop":np.array([0.,1.])}]
        result=q.rank_nominal(query,rows,features,1)
        self.assertEqual(result,[{"taxon_name":"Acanthurus chirurgus","rank":"species","role":"target_nominal"}])


if __name__=="__main__":
    unittest.main()
