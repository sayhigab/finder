"""Synthetic-only development extraction contract tests, mock encoder."""
import contextlib
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

from finder_audit import stegastes_dev_extractor as e
from finder_audit import stegastes_reference as r


class ExtractorTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve() / e.ROOT_NAME
        self.root.mkdir(mode=0o700)

    def put(self, name, data):
        dest = self.root / name
        dest.write_bytes(data)
        dest.chmod(0o600)
        return r.h._digest(data)

    def put_json(self, name, obj):
        return self.put(name, e.json_bytes(obj))

    def fixture(self, change=None):
        rows = []
        for i in range(40):
            def token(key):
                return r.h._digest(f"fixture-{i}-{key}".encode())
            row = {k: token(k) for k in ("asset", "source_asset", *r.GROUPS)}
            name = "dev-" + row["asset"] + ".png"
            buffer = io.BytesIO()
            Image.new("RGB", (4, 3), (i, 40, 80)).save(buffer, "PNG")
            img = buffer.getvalue()
            row.update(label=r.LABELS[i//20], source="synthetic-fixture", date="2023-12-31",
                       country="BR", image_sha256=self.put(name, img), image_bytes=len(img), image=name,
                       role="development", family="Pomacentridae",
                       genus="Stegastes" if i<20 else "Abudefduf", genus_reference="synthetic-not-reviewed")
            row.update(dict.fromkeys(e.IMAGE_FLAGS, True))
            rows.append(row)
        source = {"schema":e.PREFIX+"source-v1", "stage":"development", "protocol":r.SPEC,
                  "rule":e.RULE, "group_domain":r.h._digest(b"fake-domain"),
                  "external_collection":False, "rows":rows, **dict.fromkeys(e.MANIFEST_FLAGS,True)}
        if change:
            change(source)
        source_pin = self.put_json("dev-source.json", source)
        evidence_pin = self.put("dev-evidence.txt", b"SYNTHETIC fixture only, not scientific evidence")
        approval_pin = self.put_json("dev-approval.json", {"schema":e.PREFIX+"approval-v1", "stage":"development",
                                                          "rule":e.RULE, "protocol":r.SPEC,
                                                          "source_manifest_sha256":source_pin,
                                                          "evidence_sha256":evidence_pin,
                                                          "approval_effective":True, "independent_review":True,
                                                          "feature_extraction_approved":True,
                                                          "development_only_no_reserved_access":True})
        self.put("dev-weights.safetensors",b"synthetic dummy - no weights")
        self.put("dev-config.json",b"synthetic dummy - no config")
        flags = ["--private-root",str(self.root),"--approval","dev-approval.json",
                 "--approval-sha256",approval_pin,"--source-manifest","dev-source.json",
                 "--evidence","dev-evidence.txt","--weights","dev-weights.safetensors",
                 "--config","dev-config.json","--output","dev-output"]
        return flags, source

    @staticmethod
    def fake_encoder(model, raw):
        with unittest.TestCase().assertRaises(RuntimeError):
            socket.create_connection(("127.0.0.1", 1))
        vector = np.zeros((384,),dtype=np.float32)
        vector[:32] = np.array(list(bytes.fromhex(r.h._digest(raw))),dtype=np.float32)
        return vector

    def call(self, flags, encoder=None):
        stdout, stderr = io.StringIO(), io.StringIO()
        with patch.object(e.h, "load_backbone_bytes", return_value=object()) as load, \
             patch.object(e.h,"encode_image_bytes",side_effect=encoder or self.fake_encoder) as encode, \
             contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = e.main(flags)
        return status, json.loads(stdout.getvalue()) if not status else stderr.getvalue(), load, encode

    def test_compatible_products_mocked_encoder(self):
        flags, source = self.fixture()
        status, out, load, encode = self.call(flags)
        self.assertEqual(status,0,out)
        self.assertEqual(load.call_count,1)
        self.assertEqual(encode.call_count,40)
        self.assertFalse(out["model_eligible"])
        self.assertFalse(out["reference_approval_created"])
        self.assertIsNone(out["confidence"])
        self.assertNotIn(source["rows"][0]["asset"],json.dumps(out))
        self.assertNotIn("synthetic-fixture",json.dumps(out))
        folder = self.root/"dev-output"
        self.assertEqual({x.name for x in folder.iterdir()},{"dev-features.json","dev-manifest.json"})
        self.assertEqual(folder.stat().st_mode & 0o777,0o700)
        manifest, features = [folder/n for n in ("dev-manifest.json","dev-features.json")]
        for p in (manifest,features):
            self.assertEqual(p.stat().st_mode & 0o777,0o600)
            self.assertEqual(p.stat().st_nlink,1)
        self.assertEqual(r.h._digest(manifest.read_bytes()),out["manifest_sha256"])
        self.assertEqual(r.h._digest(features.read_bytes()),out["features_sha256"])
        parsed = r.read_manifest(manifest.read_bytes(),"development")
        self.assertEqual(len(r.read_features(features.read_bytes(),parsed,out["manifest_sha256"])),40)
        self.assertEqual(self.call(flags)[0],2)

    def test_wrong_roles_dates_and_reviews_no_encoder(self):
        for update in ({"role":"test"},{"date":"2024-01-01"},{"natural_focal_reviewed":False},
                       {"genus":"Stegastes","label":"other_pomacentridae"},{"family":"Labridae"},
                       {"image":"reserved.png"}):
            flags,_ = self.fixture(lambda obj:obj["rows"][0].update(update))
            status,_,load,encode = self.call(flags)
            self.assertEqual(status,2)
            load.assert_not_called()
            encode.assert_not_called()
        flags,_ = self.fixture(lambda obj:obj.update(stage="validation"))
        self.assertEqual(self.call(flags)[0],2)

    def test_duplicate_source_and_focal_conflict(self):
        def dup(obj):
            obj["rows"][1]["source_asset"] = obj["rows"][0]["source_asset"]
        flags,_ = self.fixture(dup)
        self.assertEqual(self.call(flags)[0],2)
        def focal(obj):
            a,b = obj["rows"][0],obj["rows"][20]
            b.update(asset_group=a["asset_group"], event=a["event"])
        flags,_ = self.fixture(focal)
        self.assertEqual(self.call(flags)[0],2)

    def test_image_digest_alpha_and_exif(self):
        for mode, add_exif in (("RGBA",False),("RGB",True)):
            def modify(obj):
                row=obj["rows"][0]
                buf=io.BytesIO()
                img=Image.new(mode,(5,4))
                if add_exif:
                    exif=Image.Exif()
                    exif[274]=1
                    img.save(buf,"PNG",exif=exif)
                else:
                    img.save(buf,"PNG")
                raw=buf.getvalue()
                row.update(image_sha256=self.put(row["image"],raw),image_bytes=len(raw))
            flags,_=self.fixture(modify)
            status, _, _, encode=self.call(flags)
            self.assertEqual(status,2)
            encode.assert_not_called()
            self.assertFalse((self.root/"dev-output").exists())
        flags, source=self.fixture()
        self.put(source["rows"][0]["image"],b"changed")
        status,_,_,encode=self.call(flags)
        self.assertEqual(status,2)
        encode.assert_not_called()

    def test_bad_vector_shape_and_nonfinite(self):
        flags,_=self.fixture()
        for vector in (np.ones(383,dtype=np.float32),np.zeros(384,dtype=np.float32),
                       np.full(384,np.nan,dtype=np.float32),np.ones(384,dtype=np.float64)):
            self.assertEqual(self.call(flags,lambda *_:vector)[0],2)
            self.assertFalse((self.root/"dev-output").exists())

    def test_reserved_paths_and_pin_blocked_actual_process(self):
        flags, _ = self.fixture()
        cmd = [sys.executable,"-m","finder_audit.stegastes_dev_extractor",*flags]
        # Actual CLI can't load synthetic dummy config/weights, fails closed.
        proc=subprocess.run(cmd,capture_output=True,text=True)
        self.assertEqual(proc.returncode,2)
        self.assertFalse(proc.stdout)
        self.assertFalse((self.root/"dev-output").exists())
        for field,value in (("--source-manifest","dev-reserved.json"),("--approval","../test.json"),
                            ("--private-root",str(self.root.parent)),("--weights","validation.safetensors"),
                            ("--approval-sha256","a"*64)):
            wrong=flags.copy()
            wrong[wrong.index(field)+1]=value
            status,_,load,encode=self.call(wrong)
            self.assertEqual(status,2)
            load.assert_not_called()
            encode.assert_not_called()

    def test_symlink_and_existing_output_before_encoder(self):
        flags,_=self.fixture()
        target=self.root/"dev-config.json"
        target.unlink()
        target.symlink_to(self.root/"dev-evidence.txt")
        status,_,load,encode=self.call(flags)
        self.assertEqual(status,2)
        load.assert_not_called()
        encode.assert_not_called()
        target.unlink()
        self.put("dev-config.json",b"fake")
        (self.root/"dev-output").mkdir(mode=0o700)
        status,_,load,encode=self.call(flags)
        self.assertEqual(status,2)
        load.assert_not_called()
        encode.assert_not_called()


if __name__=="__main__":
    unittest.main()
