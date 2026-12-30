"""Synthetic image contract tests; no real Naso photos or learned masks."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageOps

from finder_audit import naso_field_views as v
from finder_audit import naso_field_head as h


@unittest.skipUnless(os.name=="posix" and hasattr(os,"O_NOFOLLOW"), "POSIX owner-only I/O")
class ViewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.root.chmod(0o700)
        self.original = self.root/"PRIVATE_ORIGINAL.png"
        self.mask = self.root/"PRIVATE_MASK.png"
        self.approval = self.root/"PRIVATE_APPROVAL.json"
        self.evidence = self.root/"PRIVATE_EVIDENCE.txt"
        self.rgb = np.arange(36,dtype=np.uint8).reshape(3,4,3)
        self.binary = np.array([[0,0,255,255],[255,0,0,255],[0,255,255,0]],dtype=np.uint8)
        self.write_image(self.original, Image.fromarray(self.rgb))
        self.write_image(self.mask, Image.fromarray(self.binary))
        self.evidence.write_text("Synthetic fixture only, not actual human review.")
        self.evidence.chmod(0o600)
        self.app = {"schema":v.APPROVAL_SCHEMA,"rule":v.RULE,"asset_id":"a"*64,
                    "split":"test","label_kind":"target",
                    "manual_binary_mask_reviewed":True,
                    "selected_test_fish_before_model_output":True,
                    "approval_effective":True}
        self.pin()

    def write_image(self,path,image,**kwargs):
        image.save(path,**kwargs)
        path.chmod(0o600)

    def pin(self):
        self.app.update(original_sha256=h._digest(self.original.read_bytes()),
                        mask_sha256=h._digest(self.mask.read_bytes()),
                        selection_review_evidence_sha256=h._digest(self.evidence.read_bytes()))
        self.approval.write_text(json.dumps(self.app))
        self.approval.chmod(0o600)
        self.args = {"private_root":self.root,"approval":self.approval.name,
                     "approval_sha256":h._digest(self.approval.read_bytes()),
                     "approval_evidence":self.evidence.name,"original":self.original.name,
                     "mask":self.mask.name,"private_output":"private_views"}

    def prepare(self):
        result = v.prepare(**self.args)
        output = self.root/self.args["private_output"]
        receipt = json.loads((output/"receipt.json").read_text())
        return result, output, receipt

    def blocked(self, **changes):
        with self.assertRaises(h.NasoFieldError):
            v.prepare(**dict(self.args,**changes))
        self.assertFalse((self.root/"private_views").exists())

    def test_exact_pixels_complementary_views_and_receipt(self):
        result,out,receipt=self.prepare()
        self.assertEqual(result["status"],"prepared_for_private_output_review")
        self.assertFalse(receipt["model_eligible"])
        self.assertFalse(receipt["output_view_review_completed"])
        self.assertEqual(receipt["original_sha256"],h._digest(self.original.read_bytes()))
        self.assertEqual(receipt["mask_sha256"],h._digest(self.mask.read_bytes()))
        expected = {
            "full_frame":self.rgb,
            "fish_only":np.where(self.binary[:,:,None]==255,self.rgb,np.array(h.FILL,dtype=np.uint8)),
            "background_only":np.where(self.binary[:,:,None]==0,self.rgb,np.array(h.FILL,dtype=np.uint8))}
        for key,array in expected.items():
            path=out/(key+".png")
            self.assertEqual(receipt[key+"_sha256"],h._digest(path.read_bytes()))
            self.assertEqual(path.stat().st_mode & 0o777,0o600)
            with Image.open(path) as im:
                self.assertEqual(im.mode,"RGB")
                self.assertEqual(im.size,(4,3))
                self.assertFalse(im.getexif())
                self.assertEqual(im.info,{})
                np.testing.assert_array_equal(np.asarray(im),array)
        self.assertEqual(out.stat().st_mode & 0o777,0o700)
        self.assertNotIn("PRIVATE_",json.dumps(result))
        self.assertNotIn(self.app["asset_id"],json.dumps(result))
        self.assertEqual(receipt["fish_mask_pixels"],int(np.count_nonzero(self.binary)))

    def test_deterministic_and_never_overwrite(self):
        _,out,_=self.prepare()
        before={p.name:p.read_bytes() for p in out.iterdir()}
        with self.assertRaises(h.NasoFieldError):
            v.prepare(**self.args)
        self.assertEqual(before,{p.name:p.read_bytes() for p in out.iterdir()})
        self.args["private_output"]="private_views2"
        _,out2,_=self.prepare()
        self.assertEqual(before,{p.name:p.read_bytes() for p in out2.iterdir()})

    def test_exif_orientation_and_already_oriented_mask(self):
        self.original=self.root/"PRIVATE_ORIGINAL.jpg"
        exif=Image.Exif();exif[274]=6
        self.write_image(self.original,Image.fromarray(self.rgb),exif=exif,quality=90)
        with Image.open(self.original) as im:
            expected=np.asarray(ImageOps.exif_transpose(im)).copy()
        rotated=np.rot90(self.binary,k=-1).copy()
        self.write_image(self.mask,Image.fromarray(rotated))
        self.pin()
        _,out,receipt=self.prepare()
        self.assertEqual((receipt["oriented_width"],receipt["oriented_height"]),(3,4))
        with Image.open(out/"full_frame.png") as im:
            np.testing.assert_array_equal(np.asarray(im),expected)
        with Image.open(out/"fish_only.png") as im:
            np.testing.assert_array_equal(np.asarray(im),np.where(rotated[:,:,None]==255,expected,h.FILL))

    def test_mask_one_bit_supported(self):
        self.write_image(self.mask,Image.fromarray(self.binary).convert("1"))
        self.pin()
        _,out,_=self.prepare()
        with Image.open(out/"fish_only.png") as im:
            np.testing.assert_array_equal(np.asarray(im),np.where(self.binary[:,:,None]==255,self.rgb,h.FILL))

    def test_mask_empty_total_nonbinary_wrong_shape_or_mode(self):
        cases=(np.zeros_like(self.binary),np.full_like(self.binary,255),np.full_like(self.binary,128),
               np.array([[0,255]],dtype=np.uint8),np.zeros((3,4,3),dtype=np.uint8))
        for array in cases:
            with self.subTest(shape=array.shape):
                self.write_image(self.mask,Image.fromarray(array))
                self.pin();self.blocked()

    def test_mask_exif_rejected(self):
        exif=Image.Exif();exif[274]=6
        self.write_image(self.mask,Image.fromarray(self.binary),exif=exif)
        self.pin();self.blocked()

    def test_invalid_original_mode_or_degenerate_view(self):
        self.write_image(self.original,Image.new("RGBA",(4,3),(1,2,3,20)))
        self.pin();self.blocked()
        self.write_image(self.original,Image.new("RGB",(4,3),h.FILL))
        self.pin();self.blocked()

    def test_bad_approval_stops_before_source_reads(self):
        self.app["manual_binary_mask_reviewed"]=False
        self.pin()
        with patch.object(v,"_private_read",wraps=v._private_read) as spy:
            self.blocked()
            self.assertEqual([c.args[-1] for c in spy.call_args_list],["view approval"])
        self.app["manual_binary_mask_reviewed"]=True
        self.app["label_kind"]="nonfish"
        self.pin();self.blocked()
        self.app["label_kind"]="target"
        self.app["split"]="train"
        self.pin();self.blocked()

    def test_wrong_pin_and_mutated_inputs(self):
        self.blocked(approval_sha256="0"*64)
        self.mask.write_bytes(self.mask.read_bytes()+b"changed")
        self.blocked()
        self.pin()
        self.evidence.write_text("different")
        self.blocked()

    def test_rule_pin_and_original_sha(self):
        self.app["rule"]=dict(v.RULE,fill_RGB=[0,0,0])
        self.pin();self.blocked()
        self.app["rule"]=v.RULE
        self.pin()
        self.original.write_bytes(self.original.read_bytes()+b"extra")
        self.blocked()

    def test_private_mode_and_hardlink_and_symlink(self):
        self.original.chmod(0o644)
        self.blocked()
        self.original.chmod(0o600)
        link=self.root/"hardlink.png"
        os.link(self.original,link)
        self.blocked()
        link.unlink()
        symlink=self.root/"link.png"
        symlink.symlink_to(self.original)
        self.blocked(original=symlink.name)

    def test_root_symlink_unsafe_mode_git_and_unsafe_names(self):
        with tempfile.TemporaryDirectory() as td:
            link=Path(td)/"link"
            link.symlink_to(self.root,target_is_directory=True)
            self.blocked(private_root=link)
        self.root.chmod(0o755)
        self.blocked()
        self.root.chmod(0o700)
        (self.root/".git").write_text("gitdir: elsewhere")
        self.blocked()
        (self.root/".git").unlink()
        with tempfile.TemporaryDirectory() as outer:
            outer=Path(outer)
            (outer/".git").mkdir()
            nested=outer/"private"
            nested.mkdir(mode=0o700)
            self.blocked(private_root=nested)
        for name in ("../outside","/absolute",".git","dir/file"):
            self.blocked(private_output=name)

    def test_cli_only_safe_summary_and_no_overwrite(self):
        flags=[]
        for key,value in self.args.items():
            flags.extend(("--"+key.replace("_","-"),str(value)))
        cmd=[sys.executable,"-m","finder_audit.naso_field_views",*flags]
        p=subprocess.run(cmd,capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertFalse(json.loads(p.stdout)["model_eligible"])
        self.assertNotIn("PRIVATE_",p.stdout)
        self.assertNotIn(self.app["asset_id"],p.stdout)
        again=subprocess.run(cmd,capture_output=True,text=True)
        self.assertEqual(again.returncode,2)
        self.assertNotIn("PRIVATE_",again.stderr)

if __name__=="__main__":
    unittest.main()
