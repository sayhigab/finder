import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
from finder_audit.camtrap_import import import_camtrap_dp
from finder_audit.camtrap_dp import PROFILE_ROOT, GBIF_PROFILE, GBIF_SCHEMA_ROOT
from finder_audit.core import load_manifest
from test_camtrap_dp import csv_write, deployment, media, obs


class ImportTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.package=self.root/"datapackage.json"
        self.package.write_text(json.dumps({"profile":PROFILE_ROOT+"camtrap-dp-profile.json",
            "resources":[{"name":name,"schema":PROFILE_ROOT+name+"-table-schema.json","path":name+".csv"}
                         for name in ("deployments","media","observations")]}))
        self.deployments=[deployment("d1"),deployment("d2",location="PRIVATE_LOC2")]
        self.media=[media("m1","d1"),media("m2","d2")]
        self.observations=[obs("o1","d1","m1",event="e1"),obs("o2","d2","m2",event="e2")]
        self.splits=self.root/"splits.csv"
        csv_write(self.splits,[{"deploymentID":"d1","split":"train"},{"deploymentID":"d2","split":"test"}])
        self.images=self.root/"local"
        self.images.mkdir()
        self.map=self.root/"map.csv"
        self.bindings=[{"mediaID":"m1","image":"one.jpg"},{"mediaID":"m2","image":"two.jpg"}]
        self.out=self.root/"out"
        for file, color in (("one.jpg","red"),("two.jpg","blue")):
            Image.new("RGB",(101,53),color).save(self.images/file)
        self.write()

    def write(self):
        for name in ("deployments","media","observations"):
            csv_write(self.root/(name+".csv"),getattr(self,name))
        csv_write(self.map,self.bindings)

    def convert(self):
        self.out.mkdir(exist_ok=True)
        with patch("urllib.request.urlopen",side_effect=AssertionError("No network")):
            return import_camtrap_dp(self.package,self.splits,self.map,self.images,self.out)

    def test_explicit_binding_preserves_bytes_and_rounds_boxes(self):
        result=self.convert()
        manifest=self.out/"dataset"/"manifest.csv"
        samples=load_manifest(manifest)
        self.assertEqual([s.box for s in samples],[(10,5,31,16)]*2)
        self.assertEqual([s.split for s in samples],["train","test"])
        self.assertEqual([s.label for s in samples],["PRIVATE_TAXON"]*2)
        self.assertEqual(result["selected_support"]["candidate_images"],2)
        self.assertEqual(result["selected_support"]["categories"],1)
        self.assertEqual(result["selected_support"]["by_split"]["test"]["categories_absent_from_train"],0)
        self.assertEqual(len({s.group for s in samples}),2)
        self.assertEqual(samples[0].path.read_bytes(),(self.images/"one.jpg").read_bytes())
        payload=json.dumps(result)
        for raw in ("PRIVATE_","one.jpg","two.jpg","private.invalid"):
            self.assertNotIn(raw,payload)
        self.assertEqual(result["manifest_sha256"],hashlib.sha256(manifest.read_bytes()).hexdigest())
        with self.assertRaisesRegex(ValueError,"fresh"):
            self.convert()

    def test_gbif_explicit_local_import_keeps_same_candidate_gates(self):
        descriptor=json.loads(self.package.read_text())
        descriptor["profile"]=GBIF_PROFILE
        for resource in descriptor["resources"]:
            resource["schema"]="http://"+GBIF_SCHEMA_ROOT+resource["name"]+".json"
        self.package.write_text(json.dumps(descriptor))
        self.media[1]["filePublic"]="false"
        self.write()
        with self.assertRaisesRegex(ValueError,"candidate"):
            self.convert()
        self.assertFalse((self.out/"dataset").exists())
        self.media[1]["filePublic"]="true"
        self.observations[1]["eventID"]=""
        self.write()
        with self.assertRaisesRegex(ValueError,"candidate"):
            self.convert()
        self.observations[1]["eventID"]="e2"
        self.write()
        result=self.convert()
        self.assertEqual((result["profile_family"],result["profile_version"]),("gbif","1.0"))
        self.assertEqual(result["selected_images"],2)
        self.assertEqual(result["source_sha256"]["datapackage"],hashlib.sha256(self.package.read_bytes()).hexdigest())

    def test_rejects_unsafe_unknown_duplicate_and_no_test_maps(self):
        original=self.bindings.copy()
        for mutation in ([{"mediaID":"missing","image":"one.jpg"}],
                         original[:1],
                         original+[original[0]],
                         [original[0],{"mediaID":"m2","image":"one.jpg"}],
                         [original[0],{"mediaID":"m2","image":"../outside.jpg"}],
                         [original[0],{"mediaID":"m2","image":"https://private.invalid/a.jpg"}]):
            self.bindings=mutation
            self.write()
            with self.assertRaises(ValueError):
                self.convert()
            self.assertFalse((self.out/"dataset").exists())

    def test_symlink_escape(self):
        outside=self.root/"outside.jpg"
        outside.write_bytes((self.images/"two.jpg").read_bytes())
        (self.images/"escape.jpg").symlink_to(outside)
        self.bindings[1]["image"]="escape.jpg"
        self.write()
        with self.assertRaisesRegex(ValueError,"inside image root"):
            self.convert()
        self.assertFalse((self.out/"dataset").exists())

    def test_rejects_nonpublic_event_level_missing_location_and_human(self):
        self.media[1]["filePublic"]="false"
        self.write()
        with self.assertRaisesRegex(ValueError,"candidate"):
            self.convert()
        self.media[1]["filePublic"]="true"
        self.deployments[1]["locationID"]=""
        self.write()
        with self.assertRaisesRegex(ValueError,"locationID"):
            self.convert()
        self.deployments[1]["locationID"]="loc2"
        self.observations[1]["observationLevel"]="event"
        self.observations[1]["mediaID"]=""
        self.write()
        with self.assertRaisesRegex(ValueError,"candidate"):
            self.convert()
        self.observations[1]=obs("o2","d2","m2",event="e2")
        self.observations.append(obs("o3","d2",event="e2",level="event",kind="human"))
        self.write()
        with self.assertRaisesRegex(ValueError,"candidate"):
            self.convert()
        self.assertFalse((self.out/"dataset").exists())

    def test_valid_png_verified_and_decoded(self):
        path=self.images/"two.jpg"
        Image.new("RGB",(101,53),"blue").save(path,format="PNG")
        self.media[1]["fileMediatype"]="image/png"
        self.write()
        self.convert()
        samples=load_manifest(self.out/"dataset/manifest.csv")
        self.assertEqual(samples[1].path.suffix,".png")
        self.assertEqual(samples[1].path.read_bytes(),path.read_bytes())

    def test_decode_mime_and_orientation_failure_cleanup(self):
        path=self.images/"two.jpg"
        for kind in ("corrupt","wrong-mime","orientation"):
            if kind=="corrupt":
                path.write_bytes(b"not an image")
            elif kind=="wrong-mime":
                Image.new("RGB",(20,20)).save(path,format="PNG")
            else:
                exif=Image.Exif()
                exif[274]=6
                Image.new("RGB",(20,20)).save(path,exif=exif)
            with self.assertRaises((ValueError,OSError)):
                self.convert()
            self.assertEqual(list(self.out.iterdir()),[])

    def test_import_limits_and_deterministic_selected_bytes(self):
        for target, limit in (("MAX_IMAGES",1),("MAX_IMAGE_BYTES",10),
                              ("MAX_TOTAL_BYTES",10),("MAX_PIXELS",20)):
            with patch("finder_audit.camtrap_import."+target,limit):
                with self.assertRaises(ValueError):
                    self.convert()
                self.assertFalse((self.out/"dataset").exists())
        first=self.convert()
        self.out=self.root/"another"
        second=self.convert()
        self.assertEqual(first,second)

    def test_exact_bounds_not_clipped(self):
        self.observations[1]["bboxX"]="0.9000000001"
        self.observations[1]["bboxWidth"]="0.1"
        self.write()
        from finder_audit.camtrap_dp import audit_camtrap_dp
        report=audit_camtrap_dp(self.package,self.splits)
        self.assertEqual(report["box_rows"],{"valid":1,"invalid":1})
        self.assertEqual(report["box_validation_details"]["out_of_bounds"],1)
        self.assertEqual(report["image_readiness"]["public_single_animal_box_event_candidates"],1)
        with patch("finder_audit.camtrap_import._image_details",side_effect=AssertionError("Must reject before decoding")):
            with self.assertRaisesRegex(ValueError,"exact normalized bounds"):
                self.convert()
        self.assertFalse((self.out/"dataset").exists())

    def test_repeated_content_flag_and_locations_preserved(self):
        (self.images/"two.jpg").write_bytes((self.images/"one.jpg").read_bytes())
        self.deployments[1]["locationID"]=self.deployments[0]["locationID"]
        self.write()
        result=self.convert()
        self.assertEqual(result["selected_repeated_byte_hashes"],1)
        self.assertEqual(result["selected_location_groups"],1)
        self.assertEqual(result["package_split_preflight"]["cross_split_location_ids"],1)

    def test_cli_import_then_scan_and_failed_record(self):
        repo=Path(__file__).resolve().parents[1]
        env={**os.environ,"PYTHONPATH":str(repo/"src")}
        command=[sys.executable,"-m","finder_audit"]
        def call(args):
            return subprocess.run(command+args,cwd=repo,env=env,capture_output=True,text=True)
        import_args=["import-camtrap-dp","--package",str(self.package),"--split-plan",str(self.splits),
                     "--image-map",str(self.map),"--image-root",str(self.images)]
        run=call(import_args+["--output",str(self.out)])
        self.assertEqual(run.returncode,0,run.stderr)
        record=json.loads((self.out/"run.json").read_text())
        report=json.loads((self.out/"camtrap_import.json").read_text())
        self.assertEqual(record["status"],"FINISHED")
        self.assertEqual(record["artifacts"]["dataset/manifest.csv"]["sha256"],report["manifest_sha256"])
        scan=self.root/"scan"
        run=call(["scan","--manifest",str(self.out/"dataset"/"manifest.csv"),"--output",str(scan)])
        self.assertEqual(run.returncode,0,run.stderr)
        self.assertTrue((scan/"scan.json").exists())
        self.bindings=self.bindings[:1]
        self.write()
        failed=self.root/"failed"
        run=call(import_args+["--output",str(failed)])
        self.assertNotEqual(run.returncode,0)
        self.assertEqual(json.loads((failed/"run.json").read_text())["status"],"FAILED")
        self.assertFalse((failed/"dataset").exists())
