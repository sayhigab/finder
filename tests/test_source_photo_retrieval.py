"""Synthetic only: private source-photo retrieval CLI."""
import copy
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image, ImageDraw
from finder_audit import source_photo_retrieval as s


def with_holds(test, flags, rows=()):
    """Explicit current synthetic hold; shared raw fixtures remain unchanged."""
    from finder_audit import source_photo_rights_hold as rights
    pin = test.jsonfile("holds.json", {"schema": rights.SCHEMA, "usage": s.r.USAGE,
        "registry_sha256": flags[flags.index("--registry-sha256")+1],
        "holds": [{"record_id": row["record_id"], "original_sha256": row["sha256"],
                   "reason": "conflicting_license", "evidence_urls": ["https://museum.invalid/rights"],
                   "note": "Synthetic rights hold"} for row in rows]})
    return flags + ["--holds", "holds.json", "--holds-sha256", pin]


class RetrievalTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()

    def put(self, name, data):
        file = self.root / name
        file.write_bytes(data)
        file.chmod(0o600)
        return s.h._digest(data)

    def jsonfile(self, name, data):
        return self.put(name, json.dumps(data).encode())

    def row(self, i, species="bahianus", *, modality="natural_underwater", size=(400, 250)):
        im = Image.new("RGB", size, (10, 30, 80))
        dr = ImageDraw.Draw(im)
        dr.ellipse((60, 40, 330, 210), fill=(100+i, 80, 60))
        buf = io.BytesIO()
        im.save(buf, "PNG")
        data = buf.getvalue()
        file = f"photo{i}.png"
        sha = self.put(file, data)
        return {"record_id":f"private{i}", "file":file, "sha256":sha, "bytes":len(data),
                "source_page":"https://museum.invalid/source", "asset_url":f"https://museum.invalid/{i}.png",
                "document_url":None,"document_sha256":None,"document_page":None,"panel":None,
                "photo_credit":f"Private Credit {i}","license":"CC-BY-4.0",
                "license_url":"https://creativecommons.org/licenses/by/4.0/",
                "license_evidence":"synthetic fixture","rights_evidence_url":"https://museum.invalid/source",
                "rights_state":"verified_declared","taxon":{"name":"Acanthurus "+species,"rank":"species",
                "reference":None,"basis":"museum_label"},"modality":modality,
                "source_event":f"private-event-{i}","voucher":None,"capture_group":None,"duplicate_group":None,
                "reviews":[{"reviewer":"source-reader","method":"ai_assisted","observations":"fixture",
                            "unknowns":["capture"]}]}

    def box(self, row):
        return {"record_id":row["record_id"],"original_sha256":row["sha256"],"readings":[
            {"reviewer":"reader-a","focal":"unambiguous","pose":"lateral","box":[100,100,900,900],
             "visible_label_or_marker":False},
            {"reviewer":"reader-b","focal":"unambiguous","pose":"oblique","box":[110,110,890,890],
             "visible_label_or_marker":False}]}

    def setup_case(self, rows, boxes=None):
        with s.v._root_fd(self.root) as fd:
            audit = s.r.summarize(fd, rows)
        registry = {"schema":s.r.REGISTRY,"usage":s.r.USAGE,"rows":rows,"audit":audit}
        pin = self.jsonfile("registry.json", registry)
        manifest = {"schema":s.SCHEMA,"usage":s.r.USAGE,"exposure":"previously_viewed",
                    "registry_sha256":pin,"crop_rule":s.RULE,"boxes_frozen_before_scores":True,
                    "rows": [self.box(x) for x in rows] if boxes is None else boxes}
        bp = self.jsonfile("boxes.json", manifest)
        flags = ["--private-root",str(self.root),"--registry","registry.json","--registry-sha256",pin,
                 "--boxes","boxes.json","--boxes-sha256",bp]
        return flags, registry, manifest

    def cli(self, flags, good=True):
        if "--holds" not in flags:
            flags = with_holds(self, flags)
        p = subprocess.run([sys.executable,"-m","finder_audit.source_photo_retrieval",*flags],
                           text=True,capture_output=True)
        self.assertEqual(p.returncode,0 if good else 2,p.stderr)
        self.assertNotIn("museum.invalid",p.stdout+p.stderr)
        self.assertNotIn("Private Credit",p.stdout+p.stderr)
        self.assertNotIn("private-event",p.stdout+p.stderr)
        self.assertNotIn("photo1.png",p.stdout+p.stderr)
        return json.loads(p.stdout) if good else p.stderr

    def test_actual_cli_support_and_control(self):
        a,b,c,d = self.row(1), self.row(2), self.row(3,"tractus"), self.row(4,"chirurgus",
            modality="natural_underwater_school_context")
        f,_,_=self.setup_case([a,b,c,d])
        out=self.cli(f)
        self.assertEqual(out["target_assets"],3)
        self.assertEqual(out["control_assets"],1)
        self.assertEqual(out["contextual_assets"],1)
        self.assertEqual(out["supported_queries"],2)
        self.assertEqual(out["unsupported_queries"],1)
        self.assertEqual(out["queries_without_nominal_match"],1)
        for view in ("whole","crop"):
            for method in ("shape","color","combined"):
                self.assertEqual(out["comparisons"][view][method]["supported_queries"],2)
                self.assertLessEqual(out["comparisons"][view][method]["nominal_neighbor_hits"],2)
        self.assertIsNone(out["confidence"])
        self.assertNotIn("accuracy",out)
        for flag in ("model_eligible","training_performed","scientific_validation","independence_certified"):
            self.assertIs(out[flag],False)
        self.assertEqual(out["registry_sha256"],f[f.index("--registry-sha256")+1])
        self.assertEqual(out["boxes_sha256"],f[f.index("--boxes-sha256")+1])
        self.assertIsNone(out["encoder"])
        self.assertEqual(out["rights_hold_manifest_sha256"], s.h._digest((self.root/"holds.json").read_bytes()))

    def test_documentary_caption_never_eligible_even_with_two_boxes(self):
        documentary = self.row(1, modality=s.r.UNLINKED_CONTEXT)
        flags, registry, _ = self.setup_case([documentary], boxes=[])
        self.assertEqual(registry["audit"][documentary["record_id"]]["state"], "contextual_visual_reviewed")
        self.assertEqual(self.cli(flags)["eligible_registry_assets"], 0)
        flags, _, _ = self.setup_case([documentary])
        self.cli(flags, good=False)

    def test_documentary_alias_cannot_enter_gallery_or_direct_query(self):
        from unittest.mock import patch
        documentary = self.row(1, modality=s.r.UNLINKED_CONTEXT)
        alias = self.row(2)
        # Two URL sizes of same previously catalogued digital asset.
        documentary["asset_url"] = "https://inaturalist-open-data.s3.amazonaws.com/photos/3456/large.jpg"
        alias["asset_url"] = "https://inaturalist-open-data.s3.amazonaws.com/photos/3456/original.jpg"
        flags, _, _ = self.setup_case([documentary, alias], boxes=[])
        rp=flags[flags.index("--registry-sha256")+1]
        bp=flags[flags.index("--boxes-sha256")+1]
        self.assertEqual(self.cli(flags)["eligible_registry_assets"], 0)
        with s.v._root_fd(self.root) as fd, patch.object(s.r, "image_info", side_effect=AssertionError("no image inspection")):
            for row in (documentary, alias):
                with self.assertRaisesRegex(s.h.NasoFieldError, "without individual linkage"):
                    s.reviewed_gallery(fd,"registry.json",rp,"boxes.json",bp,["registry.json","boxes.json"],
                                       query_pin=row["sha256"])

    def test_same_credit_and_event_no_support(self):
        a,b,c,d=self.row(1), self.row(2), self.row(3), self.row(4,"tractus")
        b["photo_credit"]="PRIVATE  CREDIT 1"
        c["source_event"]=a["source_event"]
        f,_,_=self.setup_case([a,b,c,d])
        out=self.cli(f)
        # a bridges b and c, so all three are in one declared component.
        self.assertEqual(out["supported_queries"],0)
        self.assertEqual(out["queries_without_nominal_match"],3)
        f,_,_=self.setup_case([a,b])
        out=self.cli(f)
        self.assertEqual(out["supported_queries"],0)
        self.assertEqual(out["queries_without_contrast"],2)

    def test_hidden_bridge_without_box_blocks_nominal_support(self):
        a,b,control,bridge=self.row(1),self.row(2),self.row(3,"tractus"),self.row(4)
        bridge["photo_credit"]=a["photo_credit"]
        bridge["source_event"]=b["source_event"]
        f,_,_=self.setup_case([a,b,control,bridge],[self.box(x) for x in (a,b,control)])
        out=self.cli(f)
        self.assertEqual(out["comparison_rule"],s.COMPARISON_RULE)
        self.assertEqual(out["supported_queries"],0)
        self.assertEqual(out["queries_without_nominal_match"],2)

    def test_incomplete_query_component_blocks_support(self):
        a,b,control,bridge=self.row(1),self.row(2),self.row(3,"tractus"),self.row(4)
        bridge["photo_credit"]=a["photo_credit"]
        bridge["source_event"]=None
        f,_,_=self.setup_case([a,b,control,bridge],[self.box(x) for x in (a,b,control)])
        out=self.cli(f)
        # a cannot be a query because the connected source is incomplete;
        # b retains a as a distinct declared reference with known event/credit.
        self.assertEqual(out["supported_queries"],1)
        self.assertEqual(out["queries_without_nominal_match"],1)
        self.assertEqual(out["queries_without_contrast"],1)

    def test_unknown_event_blocks_pair(self):
        a,b,c = self.row(1),self.row(2),self.row(3,"tractus")
        a["source_event"]=None
        f,_,_=self.setup_case([a,b,c])
        out=self.cli(f)
        self.assertEqual(out["supported_queries"],0)
        self.assertEqual(out["queries_without_nominal_match"],2)
        self.assertEqual(out["queries_without_contrast"],1)

    def test_oriented_box_rounding_and_min(self):
        self.assertEqual(s.crop_image(Image.new("RGB",(400,250)),(101,101,899,899)).size,(320,200))
        self.assertRaises(s.h.NasoFieldError,s.crop_image,Image.new("RGB",(100,90)),(0,0,1000,1000))

    def test_bad_boxes_fail_closed(self):
        a=self.row(1)
        good=self.box(a)
        for mutation in ("extra","iou","small","label","uncertain","reviewer","focal","bool","sha","pose"):
            x=copy.deepcopy(good)
            if mutation=="extra": x["readings"].append(x["readings"][0])
            elif mutation=="iou": x["readings"][1]["box"]=[0,0,200,200]
            elif mutation=="small":
                for q in x["readings"]: q["box"]=[0,0,100,100]
            elif mutation=="label": x["readings"][0]["visible_label_or_marker"]=True
            elif mutation=="uncertain": x["readings"][0]["visible_label_or_marker"]="uncertain"
            elif mutation=="reviewer": x["readings"][1]["reviewer"]="READER-A"
            elif mutation=="focal": x["readings"][1]["focal"]="ambiguous"
            elif mutation=="bool": x["readings"][1]["box"][0]=False
            elif mutation=="sha": x["original_sha256"]="a"*64
            elif mutation=="pose": x["readings"][1]["pose"]="frontal"
            with self.subTest(mutation=mutation):
                f,_,_=self.setup_case([a],[x])
                self.cli(f,False)

    def test_registry_and_manifest_pin_and_selection(self):
        a,b=self.row(1),self.row(2)
        f,reg,manifest=self.setup_case([a,b],[self.box(a)])
        out=self.cli(f)
        self.assertEqual(out["assets_without_box_review"],1)
        self.assertEqual(out["supported_queries"],0)
        bad=f.copy();bad[bad.index("--boxes-sha256")+1]="f"*64
        self.cli(bad,False)
        # Alter audit under independently repinned registry; recomputation blocks.
        reg["audit"][a["record_id"]]["state"]="candidate"
        pin=self.jsonfile("registry.json",reg)
        f[f.index("--registry-sha256")+1]=pin
        manifest["registry_sha256"]=pin
        f[f.index("--boxes-sha256")+1]=self.jsonfile("boxes.json",manifest)
        self.cli(f,False)

    def test_non_reviewed_duplicate_and_controlled_rejected(self):
        a=self.row(1)
        b=self.row(2,modality="controlled_fresh")
        c=self.row(3);c["reviews"]=[]
        d=copy.deepcopy(a);d["record_id"]="zzduplicate"
        for invalid in (b,c,d):
            f,_,_=self.setup_case([a,invalid],[self.box(invalid)])
            self.cli(f,False)

    def test_disputed_taxon_is_ineligible_even_with_agreed_box_and_exact_query(self):
        a,b=self.row(1),self.row(2)
        a["reviews"][0]["source_taxon_conflict"]=True
        flags,_,_=self.setup_case([a,b],[self.box(a)])
        self.cli(flags,False)
        flags,_,_=self.setup_case([a,b],[self.box(b)])
        rp=flags[flags.index("--registry-sha256")+1]
        bp=flags[flags.index("--boxes-sha256")+1]
        with s.v._root_fd(self.root) as fd:
            # A conflicting exact input blocks before any registry-image
            # inspection; the undisputed unrelated asset remains eligible.
            with patch.object(s.r,"summarize",side_effect=AssertionError("images inspected")):
                with self.assertRaisesRegex(s.h.NasoFieldError,"unresolved source taxon conflict"):
                    s.reviewed_gallery(fd,"registry.json",rp,"boxes.json",bp,
                                       ["registry.json","boxes.json"],query_pin=a["sha256"])
            with patch.object(s.r,"summarize",side_effect=AssertionError("images inspected")):
                with self.assertRaisesRegex(s.h.NasoFieldError,"Current rights hold"):
                    s.reviewed_gallery(fd,"registry.json",rp,"boxes.json",bp,
                                       ["registry.json","boxes.json"],query_pin=b["sha256"])
            from finder_audit import source_photo_rights_hold as rights
            hp=self.jsonfile("holds.json",{"schema":rights.SCHEMA,"usage":s.r.USAGE,
                "registry_sha256":rp,"holds":[]})
            _,rows,_,_=s.reviewed_gallery(fd,"registry.json",rp,"boxes.json",bp,
                                         ["registry.json","boxes.json","holds.json"],
                                         "holds.json",hp,query_pin=b["sha256"])
        self.assertEqual(rows,[b])

    def test_tamper_and_link(self):
        a=self.row(1)
        f,_,_=self.setup_case([a])
        p=self.root/a["file"]
        p.rename(self.root/"other.png")
        p.symlink_to("other.png")
        self.cli(f,False)
        p.unlink()
        os.link(self.root/"other.png",p)
        self.cli(f,False)
        p.unlink()
        (self.root/"other.png").rename(p)
        self.put(a["file"],b"tampered")
        self.cli(f,False)


if __name__ == "__main__":
    unittest.main()
