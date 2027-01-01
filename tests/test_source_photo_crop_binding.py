"""Crop relation, pinned source context and dispatch; synthetic imagery only."""
import io
import json
import unittest
from unittest.mock import patch
from PIL import Image
from finder_audit import source_photo_upload as u
from finder_audit import source_photo_crop_binding as b
import test_source_photo_upload as fixture
import test_source_photo_retrieval as retrieval


class CropBindingTest(unittest.TestCase):
    setUp=fixture.UploadTest.setUp
    corpus=fixture.UploadTest.corpus
    options=fixture.UploadTest.options

    def metadata(self, image, *, school=False, hold=False,registered_crop=None,linked=False,digital_alias=False, context=False, taxon_conflict=False):
        opt=self.options()
        # Reuse the synthetic schema fixture without needing its image on disk.
        class RowFixture:
            root=self.private
            put=retrieval.RetrievalTest.put
        row=retrieval.RetrievalTest.row(RowFixture(),1,modality=u.r.UNLINKED_CONTEXT if context else ("natural_underwater_school_context" if school else "natural_underwater"))
        row.update(sha256=u.h._digest(image),bytes=len(image))
        if taxon_conflict:
            row["reviews"][0]["source_taxon_conflict"]=True
        def put(name,obj):
            p=self.private/name; data=json.dumps(obj).encode();p.write_bytes(data);p.chmod(0o600)
            return u.h._digest(data)
        rows=[row]
        if registered_crop is not None:
            other=retrieval.RetrievalTest.row(RowFixture(),2)
            other.update(sha256=u.h._digest(registered_crop),bytes=len(registered_crop))
            if linked:other['source_event']=row['source_event']
            if digital_alias:other['asset_url']=row['asset_url']
            rows.append(other)
        rp=put("registry.json",{"schema":u.r.REGISTRY,"usage":u.r.USAGE,"rows":rows,"audit":{}})
        held=[{"record_id":row['record_id'],"original_sha256":row['sha256'],"reason":"conflicting_license",
               "evidence_urls":["https://museum.invalid/rights"],"note":"synthetic"}] if hold else []
        hp=put("hold.json",{"schema":b.rights.SCHEMA,"usage":u.r.USAGE,"registry_sha256":rp,"holds":held})
        return dict(opt,registry_pin=rp,holds_pin=hp)

    def source(self, rect):
        im=Image.new("RGB",(1000,1000),(55,80,100));im.putpixel((rect[0]+1,rect[1]+1),(150,40,10))
        buf=io.BytesIO();im.save(buf,"PNG")
        raw=buf.getvalue();buf=io.BytesIO();im.crop(rect).save(buf,"PNG")
        return raw,buf.getvalue()

    def run_bound(self, source, crop, rect, opt, **kw):
        args=dict(source_raw=source,source_pin=u.h._digest(source),source_rect=rect,source_focal="unambiguous")
        args.update(kw)
        return u.run(crop,"unambiguous","lateral","absent",[0,0,1000,1000],**opt,**args)

    def test_positive_forwards_original_identity_and_mapped_focal(self):
        rect=[100,100,600,600];source,crop=self.source(rect);opt=self.metadata(source)
        receipt=fixture.fixture.dual();receipt["reason"]="unknown_rejection_not_validated"
        with patch.object(u.dual,"run",return_value=receipt) as infer, patch.object(u.context,"from_receipt_bytes",return_value={"status":"abstain"}):
            out=self.run_bound(source,crop,rect,opt)
        self.assertEqual(out["intake"]["source_crop_provenance"],"exact_native_crop_verified")
        self.assertEqual(out["intake"]["status"],"declaration_passed")
        self.assertEqual(infer.call_args.args[6],u.h._digest(source))
        self.assertEqual(infer.call_args.args[13],(100,100,600,600))
        self.assertEqual(infer.call_args.args[-3],source)
        self.assertFalse(out["scientific_validation"])

    def test_small_native_crop_and_context_before_ranker(self):
        rect=[100,100,300,220];source,crop=self.source(rect);opt=self.metadata(source)
        with patch.object(u.dual,"run") as infer:
            self.assertEqual(self.run_bound(source,crop,rect,opt)["reason"],"source_native_focal_geometry_invalid_or_small")
            self.assertEqual(self.run_bound(source,crop,rect,opt,source_focal="context_only")["reason"],"source_scene_focal_unclear_or_contextual")
            school=self.metadata(source,school=True)
            self.assertEqual(self.run_bound(source,crop,rect,school)["reason"],"source_scene_focal_unclear_or_contextual")
        infer.assert_not_called()

    def test_tamper_and_partial_fail_closed(self):
        rect=[100,100,600,600];source,crop=self.source(rect);opt=self.metadata(source)
        with patch.object(u.dual,"run") as infer:
            for change in ({"source_pin":"a"*64},{"source_rect":[101,100,601,600]},{"source_rect":None},{"source_focal":None}):
                with self.assertRaises(u.h.NasoFieldError):self.run_bound(source,crop,rect,opt,**change)
            with self.assertRaises(u.h.NasoFieldError):self.run_bound(source,fixture.image((500,500)),rect,opt)
        infer.assert_not_called()

    def test_held_source_blocks_before_pixel_decode(self):
        rect=[100,100,600,600];source,crop=self.source(rect);opt=self.metadata(source,hold=True)
        with patch.object(u.v,"_image",side_effect=AssertionError("held image decoded")), patch.object(u.dual,"run") as infer:
            with self.assertRaises(u.h.NasoFieldError):self.run_bound(source,crop,rect,opt)
        infer.assert_not_called()

    def test_disputed_source_and_bound_crop_block_before_decode(self):
        rect=[100,100,600,600];source,crop=self.source(rect);opt=self.metadata(source,taxon_conflict=True)
        with patch.object(u.v,"_image",side_effect=AssertionError("disputed source decoded")), patch.object(u.dual,"run") as infer:
            with self.assertRaisesRegex(u.h.NasoFieldError,"unresolved source taxon conflict"):
                self.run_bound(source,crop,rect,opt)
            with self.assertRaisesRegex(u.h.NasoFieldError,"unresolved source taxon conflict"):
                u.run(source,"unambiguous","lateral","absent",[0,0,1000,1000],**opt)
        infer.assert_not_called()

    def test_registered_crop_component_cannot_disappear(self):
        rect=[100,100,600,600];source,crop=self.source(rect)
        opt=self.metadata(source,registered_crop=crop)
        with patch.object(u.dual,"run") as infer:
            with self.assertRaises(u.h.NasoFieldError):self.run_bound(source,crop,rect,opt)
        infer.assert_not_called()
        opt=self.metadata(source,registered_crop=crop,linked=True)
        self.assertFalse(b.source_policy(opt['root'],opt['registry'],opt['registry_pin'],opt['holds_file'],opt['holds_pin'],u.h._digest(source),u.h._digest(crop)))

    def test_exact_native_area_not_rescued_by_rounding(self):
        # Area is 4.999%; outward normalization could otherwise reach 5%.
        self.assertIsNone(b.map_focal([0,0,1000,1000],(1001,1000),(250,200),(1,1,251,201)))
        self.assertEqual(b.map_focal([0,0,1000,1000],(1000,1000),(250,200),(1,1,251,201)),(1,1,251,201))

    def test_unbound_exact_held_and_known_context_block_before_decode(self):
        source,_=self.source([100,100,600,600])
        for school,held in ((False,True),(True,False)):
            opt=self.metadata(source,school=school,hold=held)
            with patch.object(u.v,"_image",side_effect=AssertionError("unexpected image decode")), patch.object(u.dual,"run") as infer:
                if held:
                    with self.assertRaises(u.h.NasoFieldError):
                        u.run(source,"unambiguous","lateral","absent",[0,0,1000,1000],**opt)
                else:
                    out=u.run(source,"unambiguous","lateral","absent",[0,0,1000,1000],**opt)
                    self.assertEqual(out["reason"],"source_scene_focal_unclear_or_contextual")
                    self.assertTrue(out["intake"]["query_rights_preflight_checked"])
                    self.assertIsNone(out["query"])
                infer.assert_not_called()

    def test_documentary_caption_cannot_be_overridden_by_operator(self):
        source,crop=self.source([100,100,600,600])
        opt=self.metadata(source,context=True)
        with patch.object(u.v,"_image",side_effect=AssertionError("unexpected image decode")), patch.object(u.dual,"run") as infer:
            out=u.run(source,"unambiguous","lateral","absent",[0,0,1000,1000],**opt)
            self.assertEqual(out["reason"],"source_scene_focal_unclear_or_contextual")
            self.assertIsNone(out["query"])
            infer.assert_not_called()
        with patch.object(u.dual,"run") as infer:
            out=self.run_bound(source,crop,[100,100,600,600],opt)
            self.assertEqual(out["reason"],"source_scene_focal_unclear_or_contextual")
            infer.assert_not_called()

    def test_unbound_invalid_hold_pin_prevents_decode(self):
        source,_=self.source([100,100,600,600]);opt=self.metadata(source)
        opt["holds_pin"]="0"*64
        with patch.object(u.v,"_image",side_effect=AssertionError("unexpected decode")):
            with self.assertRaises(u.h.NasoFieldError):
                u.run(source,"unambiguous","lateral","absent",[0,0,1000,1000],**opt)


    def test_unbound_declared_same_asset_alias_not_a_context_escape(self):
        source,crop=self.source([100,100,600,600])
        opt=self.metadata(source,school=True,registered_crop=crop,digital_alias=True)
        with patch.object(u.v,"_image",side_effect=AssertionError("unexpected decode")), patch.object(u.dual,"run") as infer:
            out=u.run(crop,"unambiguous","lateral","absent",[0,0,1000,1000],**opt)
            self.assertEqual(out["reason"],"source_scene_focal_unclear_or_contextual")
        infer.assert_not_called()
        opt=self.metadata(source,hold=True,registered_crop=crop,digital_alias=True)
        with patch.object(u.v,"_image",side_effect=AssertionError("unexpected decode")):
            with self.assertRaises(u.h.NasoFieldError):
                u.run(crop,"unambiguous","lateral","absent",[0,0,1000,1000],**opt)
