"""Synthetic-only source-photo registry tests."""
import contextlib
import copy
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

from finder_audit import source_photo_registry as r


class IntakeTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()

    def put(self, name, raw):
        p = self.root/name
        p.write_bytes(raw)
        p.chmod(0o600)
        return r.h._digest(raw)

    def image(self, i):
        buf=io.BytesIO()
        Image.new("RGB",(4,3),(i,2,3)).save(buf,"PNG")
        return buf.getvalue()

    def row(self, i=1):
        raw=self.image(i)
        sha=self.put(f"photo{i}.png",raw)
        return {"record_id":f"r{i}","file":f"photo{i}.png","sha256":sha,"bytes":len(raw),
                "source_page":"https://museum.invalid/source","asset_url":f"https://museum.invalid/asset{i}.png",
                "document_url":None,"document_sha256":None,"document_page":None,"panel":None,
                "photo_credit":"fixture credit","license":"CC-BY-4.0",
                "license_url":"https://creativecommons.org/licenses/by/4.0/",
                "license_evidence":"synthetic fixture only","rights_evidence_url":"https://museum.invalid/source",
                "rights_state":"verified_declared","taxon":{"name":"Mugil liza","rank":"species",
                    "reference":None,"basis":"museum_label"},"modality":"controlled_preserved",
                "source_event":None,"voucher":None,"capture_group":None,"duplicate_group":None,"reviews":[]}

    def flags(self, rows, output="registry.json", previous=None, usage=r.USAGE):
        raw=(r.h._canonical({"schema":r.BATCH,"usage":usage,"rows":rows})+"\n").encode()
        pin=self.put("batch.json",raw)
        flags=["--private-root",str(self.root),"--batch","batch.json","--batch-sha256",pin,"--output",output]
        if previous:
            flags.extend(["--previous",previous,"--previous-sha256",r.h._digest((self.root/previous).read_bytes())])
        return flags

    def run_cli(self, flags):
        out,err=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
            status=r.main(flags)
        return status,json.loads(out.getvalue()) if status==0 else err.getvalue()

    def test_incremental_article_and_append_review_actual_cli(self):
        a=self.row()
        flags=self.flags([a])
        status,out=self.run_cli(flags)
        self.assertEqual(status,0,out)
        self.assertEqual(out["states"],{"candidate":1})
        self.assertEqual(out["assets_without_capture_group"],1)
        rev=copy.deepcopy(a)
        rev["reviews"].append({"reviewer":"blind-reader","method":"ai_assisted",
                               "observations":"lateral silhouette","unknowns":["spine count","voucher"]})
        b=self.row(2)
        b.update(asset_url=None,document_url="https://journal.invalid/paper.pdf",
                 document_sha256="a"*64,document_page=3,panel="5",
                 taxon={"name":"Mugil liza","rank":"species","reference":"https://doi.org/10.0/example",
                        "basis":"article_label"})
        flags=self.flags([rev,b],"registry2.json","registry.json")
        p=subprocess.run([sys.executable,"-m","finder_audit.source_photo_registry",*flags],
                         capture_output=True,text=True,check=True)
        out=json.loads(p.stdout)
        self.assertEqual(out["states"],{"candidate":1,"dev_visual_reviewed":1})
        self.assertEqual(out["records"],2)
        self.assertFalse(out["model_eligible"])
        self.assertNotIn("museum.invalid",p.stdout)
        self.assertNotIn("blind-reader",p.stdout)
        self.assertEqual((self.root/"registry2.json").stat().st_mode & 0o777,0o600)
        self.assertEqual((self.root/"registry2.json").stat().st_nlink,1)

    def test_official_jpeg_plate_distinct_panels_duplicate_and_unknown_capture(self):
        # Two actual synthetic extracts of a single JPEG container. The
        # registry verifies the extracted bytes, not the documentary source.
        plate = Image.new("RGB", (8, 3), (230, 0, 0))
        plate.paste((0, 0, 230), (4, 0, 8, 3))
        buf = io.BytesIO()
        plate.save(buf, "JPEG", quality=95, subsampling=0)
        plate_bytes = buf.getvalue()
        plate_pin = self.put("plate.jpg", plate_bytes)
        rows = []
        with Image.open(io.BytesIO(plate_bytes)) as decoded:
            for i, letter, box in ((1, "A", (0, 0, 4, 3)), (2, "B", (4, 0, 8, 3))):
                row = self.row(i)
                crop = io.BytesIO()
                decoded.crop(box).save(crop, "PNG")
                raw = crop.getvalue()
                row.update(sha256=self.put(row["file"], raw), bytes=len(raw),
                           source_page="https://journal.invalid/article",
                           asset_url=None, document_url="https://journal.invalid/figure1.jpg",
                           document_sha256=plate_pin, document_page=1,
                           panel=f"JPEG Fig 1{letter} xyxy={box} half-open; crop RGB to PNG, no resize",
                           source_event="same synthetic study/source series, focal unknown",
                           capture_group=None)
                row["taxon"]["basis"] = "article_label"
                rows.append(row)
        a, b = rows
        self.assertNotEqual(a["sha256"], b["sha256"])
        self.assertNotEqual(r.locator(a), r.locator(b))
        alias = copy.deepcopy(a)
        alias["record_id"] = "r3"
        self.assertEqual(r.locator(a), r.locator(alias))
        status, out = self.run_cli(self.flags([a, b, alias]))
        self.assertEqual(status, 0, out)
        self.assertEqual(out["states"], {"candidate": 2, "duplicate": 1})
        self.assertEqual(out["unique_development_assets"], 2)
        self.assertEqual(out["shared_source_event_labels"], 1)
        self.assertEqual(out["known_focal_capture_groups"], 0)
        self.assertEqual(out["assets_without_capture_group"], 2)
        self.assertFalse(out["independence_certified"])
        self.assertFalse(out["model_eligible"])
        self.assertEqual(r.h._digest((self.root / "plate.jpg").read_bytes()), plate_pin)

        # A second byte sequence falsely declared as the same panel/locator
        # must not increase the active assets. The distinct panel stays active.
        conflict = self.row(4)
        conflict.update({k: a[k] for k in ("source_page", "asset_url", "document_url",
                         "document_sha256", "document_page", "panel", "source_event",
                         "capture_group", "taxon")})
        self.assertEqual(r.locator(conflict), r.locator(a))
        self.assertNotEqual(conflict["sha256"], a["sha256"])
        status, out = self.run_cli(self.flags([conflict], "next.json", "registry.json"))
        self.assertEqual(status, 0, out)
        self.assertEqual(out["states"], {"candidate": 1, "quarantined": 3})
        self.assertEqual(out["quarantine_reasons"]["source_asset_bytes_conflict"], 3)
        self.assertEqual(out["known_focal_capture_groups"], 0)
        self.assertFalse(out["independence_certified"])

    def test_bytes_duplicate_and_conflicting_license(self):
        a=self.row()
        b=copy.deepcopy(a);b.update(record_id="alias",asset_url="https://other.invalid/photo")
        status,out=self.run_cli(self.flags([a,b]))
        self.assertEqual(status,0,out)
        self.assertEqual(out["states"],{"candidate":1,"duplicate":1})
        c=copy.deepcopy(a);c.update(record_id="bad",license="CC-BY-NC-4.0",
                                   license_url="https://creativecommons.org/licenses/by-nc/4.0/")
        status,out=self.run_cli(self.flags([c],"next.json","registry.json"))
        self.assertEqual(status,0,out)
        self.assertEqual(out["states"],{"quarantined":3})
        self.assertEqual(out["quarantine_reasons"]["duplicate_metadata_conflict"],3)

    def test_taxon_conflict_append_only_and_focal_closure(self):
        a, b, c, d = [self.row(i) for i in range(1, 5)]
        # All four are from one campaign but only the first three share an
        # explicitly declared focal chain. No campaign-wide quarantine.
        for row in (a, b, c, d):
            row["source_event"] = "same expedition"
        a["duplicate_group"] = b["duplicate_group"] = "a"*64
        b["capture_group"] = c["capture_group"] = "b"*64
        status, out = self.run_cli(self.flags([a, b, c, d]))
        self.assertEqual(status, 0, out)
        self.assertEqual(out["states"], {"candidate": 3, "duplicate": 1})
        conflict = copy.deepcopy(a)
        conflict["reviews"].append({"reviewer":"reader-a","method":"ai_assisted",
            "observations":"source identity conflicts with visible features",
            "unknowns":["exact species"],"source_taxon_conflict":True})
        status, out = self.run_cli(self.flags([conflict], "next.json", "registry.json"))
        self.assertEqual(status, 0, out)
        self.assertEqual(out["states"], {"quarantined": 3, "candidate":1})
        self.assertEqual(out["quarantine_reasons"]["review_source_taxon_conflict"],1)
        self.assertEqual(out["quarantine_reasons"]["linked_source_taxon_conflict"],2)
        reg = json.loads((self.root/"next.json").read_bytes())
        self.assertEqual(reg["rows"][0]["taxon"], a["taxon"])
        for row in (a,b,c):
            with self.assertRaisesRegex(r.h.NasoFieldError, "unresolved source taxon conflict"):
                r.reject_source_taxon_conflict(reg["rows"], row["sha256"])
        r.reject_source_taxon_conflict(reg["rows"], d["sha256"])
        # A later compatible review cannot clear an unresolved declaration.
        later = copy.deepcopy(conflict)
        later["reviews"].append({"reviewer":"reader-b","method":"human",
            "observations":"another interpretation","unknowns":["identity"]})
        status, out = self.run_cli(self.flags([later], "later.json", "next.json"))
        self.assertEqual(status, 0, out)
        self.assertEqual(out["states"], {"quarantined":3,"candidate":1})
        status, _ = self.run_cli(self.flags([a], "removed.json", "next.json"))
        self.assertNotEqual(status, 0)

    def test_taxon_conflict_flag_is_not_a_clearance(self):
        a = self.row()
        review={"reviewer":"reader-a","method":"ai_assisted",
                "observations":"source taxon unclear","unknowns":["identity"]}
        for value in (False, None, 1, "true"):
            a["reviews"]=[dict(review, source_taxon_conflict=value)]
            self.assertNotEqual(self.run_cli(self.flags([a]))[0], 0)
        a["reviews"]=[review]
        self.assertEqual(self.run_cli(self.flags([a]))[0], 0)

    def test_taxon_conflict_links_recognized_photo_id_and_voucher_not_observation(self):
        a,b,c,d=[self.row(i) for i in range(1,5)]
        a["asset_url"]="https://inaturalist-open-data.s3.amazonaws.com/photos/42/original.jpg"
        b["source_page"]="https://www.inaturalist.org/photos/42"
        b["voucher"]=c["voucher"]="synthetic shared museum voucher"
        a["source_page"]=d["source_page"]="https://www.inaturalist.org/observations/123"
        a["reviews"]=[{"reviewer":"reader","method":"human",
            "observations":"disputed source identification","unknowns":["identity"],
            "source_taxon_conflict":True}]
        status,out=self.run_cli(self.flags([a,b,c,d]))
        self.assertEqual(status,0,out)
        self.assertEqual(out["states"],{"quarantined":3,"candidate":1})

    def test_locator_conflict_and_capture_conflict(self):
        a,b=self.row(1),self.row(2)
        b["asset_url"]=a["asset_url"]
        status,out=self.run_cli(self.flags([a,b]))
        self.assertEqual(status,0,out)
        self.assertEqual(out["quarantine_reasons"]["source_asset_bytes_conflict"],2)
        a,b=self.row(1),self.row(2)
        a["capture_group"]=b["capture_group"]="b"*64
        b["taxon"]["name"]="Mugil curema"
        status,out=self.run_cli(self.flags([a,b],"other.json"))
        self.assertEqual(status,0,out)
        self.assertEqual(out["quarantine_reasons"]["capture_label_conflict"],2)

    def test_duplicate_focal_and_modality_conflict(self):
        a=self.row()
        b=copy.deepcopy(a);b.update(record_id="alias",capture_group="b"*64)
        a["capture_group"]="a"*64
        status,out=self.run_cli(self.flags([a,b]))
        self.assertEqual(status,0,out)
        self.assertEqual(out["quarantine_reasons"]["duplicate_focal_identity_conflict"],2)
        b["capture_group"]=a["capture_group"]
        b["modality"]="natural_underwater_school_context"
        status,out=self.run_cli(self.flags([a,b],"other.json"))
        self.assertEqual(status,0,out)
        self.assertEqual(out["quarantine_reasons"]["duplicate_metadata_conflict"],2)

    def test_unsupported_unknown_and_voucher(self):
        a,b,c,d=self.row(1),self.row(2),self.row(3),self.row(4)
        a["rights_state"]="unknown"
        b["photo_credit"]=None
        c["voucher"]=d["voucher"]="CAS:ICH:fixture"
        c["capture_group"]="a"*64;d["capture_group"]="b"*64
        status,out=self.run_cli(self.flags([a,b,c,d]))
        self.assertEqual(status,0,out)
        self.assertEqual(out["states"],{"quarantined":4})
        self.assertEqual(out["quarantine_reasons"]["voucher_capture_or_label_conflict"],2)

    def test_tiff_school_and_source_series_not_focal(self):
        a,b=self.row(1),self.row(2)
        buf=io.BytesIO()
        Image.new("RGB",(4,3),(7,2,4)).save(buf,"TIFF")
        raw=buf.getvalue()
        a.update(file="article.tif",sha256=self.put("article.tif",raw),bytes=len(raw),
                 modality="controlled_fresh",source_event="shared study, focal unknown")
        b.update(modality="natural_underwater_school_context",source_event=a["source_event"])
        status,out=self.run_cli(self.flags([a,b]))
        self.assertEqual(status,0,out)
        self.assertEqual(out["states"],{"candidate":1,"contextual_candidate":1})
        self.assertEqual(out["unique_development_assets"],2)
        self.assertEqual(out["unique_candidate_or_reviewed_assets"],1)
        self.assertEqual(out["unique_contextual_assets"],1)
        self.assertEqual(out["shared_source_event_labels"],1)
        self.assertEqual(out["known_focal_capture_groups"],0)

    def test_no_heldout_and_wrong_pin_or_original(self):
        a=self.row()
        self.assertEqual(self.run_cli(self.flags([a],usage="test"))[0],2)
        flags=self.flags([a])
        flags[flags.index("--batch-sha256")+1]="a"*64
        self.assertEqual(self.run_cli(flags)[0],2)
        flags=self.flags([a])
        self.put(a["file"],b"wrong")
        self.assertEqual(self.run_cli(flags)[0],2)

    def test_immutability_and_no_overwrite(self):
        a=self.row()
        flags=self.flags([a])
        self.assertEqual(self.run_cli(flags)[0],0)
        self.assertEqual(self.run_cli(flags)[0],2)
        a["photo_credit"]="other credit"
        self.assertEqual(self.run_cli(self.flags([a],"next.json","registry.json"))[0],2)

    def test_symlink(self):
        a=self.row()
        p=self.root/a["file"]
        p.rename(self.root/"real.png")
        p.symlink_to(self.root/"real.png")
        self.assertEqual(self.run_cli(self.flags([a]))[0],2)


if __name__=="__main__":
    unittest.main()
