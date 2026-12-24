import hashlib
from io import BytesIO
import struct
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
from finder_audit.coco_import import import_coco_camtrap
from finder_audit.core import load_manifest


class CCTImportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.metadata=self.root/"metadata.json"
        self.splits=self.root/"splits.csv"
        self.review=self.root/"review.csv"
        self.local=self.root/"local"
        self.local.mkdir()
        self.out=self.root/"out"
        self.data={"images":[
            {"id":1,"file_name":"PRIVATE_not_read.jpg","location":1,"seq_id":"s1","width":101,"height":53},
            {"id":"b","file_name":"PRIVATE_not_read2.png","location":"1","seq_id":"s2","width":101,"height":53}],
            "annotations":[
                {"id":"a1","image_id":1,"category_id":1,"sequence_level_annotation":False,"bbox_relative":[.1,.1,.2,.2]},
                {"id":"a2","image_id":"b","category_id":1,"sequence_level_annotation":False,"bbox":[10.1,5.3,20.2,10.6]}],
            "categories":[{"id":1,"name":"PRIVATE_TAXON"}]}
        self.splits.write_text("image_id,split\n1,train\nb,test\n")
        self.review.write_text("image_id,image,category_id\n1,one.jpg,1\nb,two.png,1\n")
        Image.new("RGB",(101,53),"red").save(self.local/"one.jpg")
        Image.new("RGB",(101,53),"blue").save(self.local/"two.png")
        self.write()

    def write(self):
        self.metadata.write_text(json.dumps(self.data))

    def convert(self, reviewed=True, **kwargs):
        self.out.mkdir(exist_ok=True)
        with patch("urllib.request.urlopen",side_effect=AssertionError("No network")):
            return import_coco_camtrap(self.metadata,self.splits,self.review,self.local,self.out,reviewed=reviewed,**kwargs)

    def test_preserves_originals_exact_boxes_and_typed_group_identity(self):
        r=self.convert()
        samples=load_manifest(self.out/"dataset/manifest.csv")
        self.assertEqual([s.box for s in samples],[(10,5,31,16)]*2)
        self.assertEqual([s.split for s in samples],["train","test"])
        self.assertEqual(len({s.group for s in samples}),2)
        self.assertEqual(len({s.sequence for s in samples}),2)
        self.assertEqual(samples[0].path.read_bytes(),(self.local/"one.jpg").read_bytes())
        self.assertEqual(samples[1].path.read_bytes(),(self.local/"two.png").read_bytes())
        self.assertNotIn("PRIVATE",json.dumps(r))
        self.assertNotIn("one.jpg",json.dumps(r))
        self.assertEqual(r["manifest_sha256"],hashlib.sha256((self.out/"dataset/manifest.csv").read_bytes()).hexdigest())
        self.assertEqual(r["selected_cross_split_locations"],0)
        with self.assertRaises(ValueError):
            self.convert()

    def test_no_review_or_inexact_scope_no_image_open(self):
        for val in (None,True):
            self.data["annotations"][1]["sequence_level_annotation"]=val
            self.write()
            with patch("finder_audit.coco_import._image_details",side_effect=AssertionError("must not decode")):
                with self.assertRaisesRegex(ValueError,"explicit image-level"):
                    self.convert()
            self.assertFalse((self.out/"dataset").exists())
        with self.assertRaisesRegex(ValueError,"confirmed"):
            self.convert(reviewed=False)

    def test_rejects_invalid_geometry_or_metadata(self):
        import copy
        original=copy.deepcopy(self.data)
        mutations=(
            ("annotations",1,{"bbox":[0,0,102,53]}),
            ("annotations",1,{"bbox_relative":[0,0,1,1]}),
            ("images",1,{"location":None}),
            ("images",1,{"seq_id":"s1"}),
            ("images",1,{"width":None}),
            ("images",1,{"corrupt":True}),
            ("images",1,{"corrupt":0}),
            ("images",1,{"file_name":original["images"][0]["file_name"]}),
            ("categories",0,{"name":"human"}))
        for table,row,mutation in mutations:
            self.data=copy.deepcopy(original)
            self.data[table][row].update(mutation)
            self.write()
            with self.subTest(mutation=mutation):
                with self.assertRaises(ValueError):
                    self.convert()
                self.assertFalse((self.out/"dataset").exists())
        self.data=original
        self.data["annotations"].append(dict(original["annotations"][1],id="another"))
        self.write()
        with self.assertRaisesRegex(ValueError,"exactly one"):
            self.convert()

    def test_rejects_path_ambiguity_and_review_category_mismatch(self):
        for value in (
                "1,one.jpg,1\nb,../escape.png,1\n",
                "1,one.jpg,1\nb,https://example.invalid/image.png,1\n",
                "1,one.jpg,1\nb,one.jpg,1\n",
                "1,one.jpg,1\nb,two.png,2\n",
                "1,one.jpg,1\n",
                "1,one.jpg,1\n1,one.jpg,1\n",
                "1,one.jpg,1\nmissing,two.png,1\n"):
            self.review.write_text("image_id,image,category_id\n"+value)
            with self.assertRaises(ValueError):
                self.convert()
            self.assertFalse((self.out/"dataset").exists())

    @unittest.skipIf(os.name=="nt","Symlink creation can require elevated privileges on Windows")
    def test_rejects_inside_and_outside_symlinks(self):
        outside=self.root/"outside.png"
        outside.write_bytes((self.local/"two.png").read_bytes())
        for target in (outside,self.local/"two.png"):
            link=self.local/"alias.png"
            link.symlink_to(target)
            self.review.write_text("image_id,image,category_id\n1,one.jpg,1\nb,alias.png,1\n")
            with self.assertRaisesRegex(ValueError,"symlinks"):
                self.convert()
            link.unlink()

    def test_dimension_decode_failure_is_atomic(self):
        second=self.local/"two.png"
        for mode in ("wrong-size","not-image","orientation"):
            if mode=="wrong-size":
                Image.new("RGB",(100,53)).save(second)
            elif mode=="not-image":
                second.write_bytes(b"bad")
            else:
                exif=Image.Exif()
                exif[274]=6
                Image.new("RGB",(101,53)).save(second,exif=exif)
            with self.assertRaises((ValueError,OSError)):
                self.convert()
            self.assertEqual(list(self.out.iterdir()),[])

    def test_limits_and_source_digest(self):
        for target,limit in (("MAX_IMAGES",1),("MAX_IMAGE_BYTES",10),("MAX_TOTAL_BYTES",100)):
            with patch("finder_audit.coco_import."+target,limit):
                with self.assertRaises(ValueError):
                    self.convert()
                self.assertFalse((self.out/"dataset").exists())
        with patch("finder_audit.camtrap_import.MAX_PIXELS",20):
            with self.assertRaises(ValueError):
                self.convert()
        with self.assertRaisesRegex(ValueError,"metadata changed"):
            import_coco_camtrap(self.metadata,self.splits,self.review,self.local,self.out,
                                reviewed=True,expected_metadata="incorrect")
        self.assertFalse((self.out/"dataset").exists())

    def test_repeated_content_and_split_overlap_flag(self):
        self.data["images"][1].update(location=1,seq_id="s1")
        self.write()
        (self.local/"two.png").write_bytes((self.local/"one.jpg").read_bytes())
        result=self.convert()
        self.assertEqual(result["selected_cross_split_locations"],1)
        self.assertEqual(result["selected_cross_split_sequences"],1)
        self.assertEqual(result["selected_repeated_byte_hashes"],1)

    def mpo(self, size=(20, 10), *, thumbnail=True, extra=False, rotated=False):
        out=BytesIO()
        first=Image.new("RGB",(101,53),"blue")
        exif=Image.Exif()
        if rotated:
            exif[274]=6
        frames=[Image.new("RGB",size,"green")]
        if extra:
            frames.append(Image.new("RGB",(10,5),"red"))
        first.save(out,format="MPO",save_all=True,append_images=frames,**({"exif":exif} if rotated else {}))
        raw=out.getvalue()
        if thumbnail:
            # Pillow's encoder uses Undefined for later frames. Change only
            # the fixture MP type, not pixels or frame offsets, to a VGA thumbnail.
            with Image.open(BytesIO(raw)) as im:
                entry=im.mpinfo[0xB002][1]
                old=struct.pack("<LLLHH",0,entry["Size"],entry["DataOffset"],0,0)
                self.assertEqual(raw.count(old),1)
                raw=raw.replace(old,struct.pack("<LLLHH",0x010001,entry["Size"],entry["DataOffset"],0,0),1)
        return raw

    def test_single_index_jpeg_remains_supported_even_with_stale_size(self):
        raw=(self.local/"one.jpg").read_bytes()
        # A camera may retain a one-entry MP index after rewriting JPEG.
        directory=(b"II\x2a\x00"+struct.pack("<L",8)+struct.pack("<H",3)
                   +struct.pack("<HHI4s",0xB000,7,4,b"0100")
                   +struct.pack("<HHII",0xB001,4,1,1)
                   +struct.pack("<HHII",0xB002,7,16,50)
                   +struct.pack("<I",0)
                   +struct.pack("<LLLHH",0x030000,len(raw)+123,0,0,0))
        payload=b"MPF\0"+directory
        encoded=raw[:2]+b"\xff\xe2"+struct.pack(">H",len(payload)+2)+payload+raw[2:]
        (self.local/"one.jpg").write_bytes(encoded)
        with Image.open(BytesIO(encoded)) as im:
            self.assertEqual(im.format,"JPEG")
        result=self.convert()
        self.assertEqual(result["selected_source_formats"],{"JPEG":1,"PNG":1,"MPO":0})
        self.assertEqual(load_manifest(self.out/"dataset/manifest.csv")[0].path.read_bytes(),encoded)

    def test_mpo_default_rejected_opt_in_preserves_bytes_and_primary(self):
        raw=self.mpo()
        (self.local/"two.png").write_bytes(raw)
        with self.assertRaisesRegex(ValueError,"explicit primary-frame"):
            self.convert()
        self.assertFalse((self.out/"dataset").exists())
        r=self.convert(allow_verified_primary_mpo=True)
        self.assertEqual(r["selected_source_formats"],{"JPEG":1,"PNG":0,"MPO":1})
        self.assertIs(r["allow_verified_primary_mpo"],True)
        sample=load_manifest(self.out/"dataset/manifest.csv")[1]
        self.assertEqual(sample.path.suffix,".jpg")
        self.assertEqual(sample.path.read_bytes(),raw)
        with Image.open(sample.path) as im:
            self.assertEqual(im.tell(),0)
            self.assertEqual(im.size,(101,53))
            pixel=im.convert("RGB").getpixel((50,25))
            self.assertGreater(pixel[2],pixel[1])
        self.assertEqual(sample.box,(10,5,31,16))

    def test_mpo_rejects_ambiguous_corrupt_and_rotated_frames_atomically(self):
        inputs=[self.mpo((101,53)), self.mpo((20,53)),
                self.mpo(thumbnail=False), self.mpo(extra=True),
                self.mpo(rotated=True), self.mpo()[:-100]]
        for raw in inputs:
            with self.subTest(length=len(raw)):
                (self.local/"two.png").write_bytes(raw)
                with self.assertRaises((ValueError,OSError)):
                    self.convert(allow_verified_primary_mpo=True)
                self.assertFalse((self.out/"dataset").exists())
        (self.local/"two.png").write_bytes(self.mpo())
        self.data["images"][1]["width"]=102
        self.write()
        with self.assertRaisesRegex(ValueError,"primary dimensions"):
            self.convert(allow_verified_primary_mpo=True)
        self.assertFalse((self.out/"dataset").exists())

    def test_mpo_keeps_camtrap_dp_single_frame_rule_and_cli_scans(self):
        from finder_audit.camtrap_import import _image_details
        raw=self.mpo()
        with self.assertRaisesRegex(ValueError,"JPEG/PNG"):
            _image_details(raw,"image/jpeg")
        (self.local/"two.png").write_bytes(raw)
        repo=Path(__file__).resolve().parents[1]
        env={**os.environ,"PYTHONPATH":str(repo/"src")}
        def cli(*args):
            return subprocess.run([sys.executable,"-m","finder_audit",*map(str,args)],
                                  cwd=repo,env=env,capture_output=True,text=True)
        args=("import-coco-camtrap","--metadata",self.metadata,"--split-plan",self.splits,
              "--image-map",self.review,"--image-root",self.local,"--reviewed-local-images")
        failed=cli(*args,"--output",self.root/"bad")
        self.assertNotEqual(failed.returncode,0)
        self.assertFalse((self.root/"bad"/"dataset").exists())
        result=cli(*args,"--allow-verified-primary-mpo","--output",self.out)
        self.assertEqual(result.returncode,0,result.stderr)
        record=json.loads((self.out/"run.json").read_text())
        self.assertIs(record["config"]["allow_verified_primary_mpo"],True)
        result=cli("scan","--manifest",self.out/"dataset/manifest.csv","--output",self.root/"scan")
        self.assertEqual(result.returncode,0,result.stderr)

    def test_cli_import_scan_and_failed_run(self):
        repo=Path(__file__).resolve().parents[1]
        env={**os.environ,"PYTHONPATH":str(repo/"src")}
        def cli(*args):
            return subprocess.run([sys.executable,"-m","finder_audit",*map(str,args)],
                                  cwd=repo,env=env,capture_output=True,text=True)
        args=("import-coco-camtrap","--metadata",self.metadata,"--split-plan",self.splits,
              "--image-map",self.review,"--image-root",self.local)
        result=cli(*args,"--output",self.out)
        self.assertNotEqual(result.returncode,0)
        self.assertFalse(self.out.exists())
        result=cli(*args,"--reviewed-local-images","--output",self.out)
        self.assertEqual(result.returncode,0,result.stderr)
        r=json.loads((self.out/"run.json").read_text())
        self.assertEqual(r["status"],"FINISHED")
        self.assertIs(r["config"]["reviewed_local_images"],True)
        self.assertIs(r["config"]["allow_verified_primary_mpo"],False)
        self.assertEqual(r["ordered_image_sha256_digest"],
                         json.loads((self.out/"coco_import.json").read_text())["ordered_image_sha256_digest"])
        self.assertIn("coco_import.json",r["artifacts"])
        self.assertIn("dataset/manifest.csv",r["artifacts"])
        scan=cli("scan","--manifest",self.out/"dataset/manifest.csv","--output",self.root/"scan")
        self.assertEqual(scan.returncode,0,scan.stderr)
        self.review.write_text("image_id,image,category_id\n1,one.jpg,1\n")
        bad=self.root/"bad"
        result=cli(*args,"--reviewed-local-images","--output",bad)
        self.assertNotEqual(result.returncode,0)
        self.assertEqual(json.loads((bad/"run.json").read_text())["status"],"FAILED")
        self.assertFalse((bad/"dataset").exists())
