"""Synthetic pinned archive restore, actual CLI and rollback checks."""
import contextlib
import io
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import unittest
from unittest.mock import patch
import warnings
import zipfile

from finder_audit import source_photo_archive_restore as x
import test_source_photo_retrieval as fixture


class RestoreTest(unittest.TestCase):
    setUp=fixture.RetrievalTest.setUp
    put=fixture.RetrievalTest.put
    jsonfile=fixture.RetrievalTest.jsonfile
    row=fixture.RetrievalTest.row
    box=fixture.RetrievalTest.box
    setup_case=fixture.RetrievalTest.setup_case

    def make_case(self, variant=None):
        output=self.root/"restored";output.mkdir(mode=0o700,exist_ok=True)
        a,b=self.row(1),self.row(2,"chirurgus")
        rows=[a,b]
        if variant=="alias":
            # An exact duplicate in an archived registry can be held while
            # its gallery representative would otherwise remain.
            alias=dict(b,record_id="private3",file="photo3.png")
            self.put(alias["file"],(self.root/b["file"]).read_bytes());rows.append(alias)
        flags,reg,_=self.setup_case(rows,[self.box(a)] if variant!="held" and variant!="alias" else [self.box(b)])
        registry_pin=flags[flags.index("--registry-sha256")+1]
        box_pin=flags[flags.index("--boxes-sha256")+1]
        held=rows[-1] if variant=="alias" else b
        holds={"schema":x.rights.SCHEMA,"usage":x.r.USAGE,"registry_sha256":registry_pin,
               "holds":[{"record_id":held["record_id"],"original_sha256":held["sha256"],"reason":"conflicting_license",
                         "evidence_urls":["https://example.invalid/rights"],"note":"private hold note"}]}
        hold_pin=self.jsonfile("holds.json",holds)
        buffer=io.BytesIO()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore",UserWarning)
            with zipfile.ZipFile(buffer,"w",compression=zipfile.ZIP_DEFLATED) as z:
                z.writestr("originals/",b"")
                for i,row in enumerate(rows):
                    if variant=="missing" and i==0:continue
                    raw=(self.root/row["file"]).read_bytes()
                    if variant=="tampered" and i==0:raw=bytes([raw[0]^1])+raw[1:]
                    z.writestr("originals/"+row["file"],raw)
                if variant=="traversal":z.writestr("../escape.png",b"bad")
                if variant=="duplicate":z.writestr("originals/"+a["file"],b"bad")
                if variant=="symlink":
                    info=zipfile.ZipInfo("link");info.create_system=3;info.external_attr=(stat.S_IFLNK|0o777)<<16
                    z.writestr(info,b"../escape")
        archive=buffer.getvalue();archive_pin=self.put("archive.zip",archive)
        obj={"schema":x.SCHEMA,"usage":x.r.USAGE,"registry":{"file":"registry.json","sha256":registry_pin},
             "boxes":{"file":"boxes.json","sha256":box_pin},"holds":{"file":"holds.json","sha256":hold_pin},
             "archives":[{"file":"archive.zip","sha256":archive_pin,"bytes":len(archive)}],
             "originals":[{"file":row["file"],"archive":"archive.zip","entry":"originals/"+row["file"],
                           "sha256":row["sha256"],"bytes":row["bytes"]} for row in rows]}
        pin=self.jsonfile("restore.json",obj)
        return ["--input-root",str(self.root),"--output-root",str(output),"--manifest","restore.json","--manifest-sha256",pin,
                "--usage",x.r.USAGE],obj,output

    def call(self,flags,expect=0,subprocess_cli=False):
        if subprocess_cli:
            proc=subprocess.run([sys.executable,"-m","finder_audit.source_photo_archive_restore",*flags],capture_output=True,text=True)
            code,out,err=proc.returncode,proc.stdout,proc.stderr
        else:
            stdout,stderr=io.StringIO(),io.StringIO()
            with patch("socket.create_connection",side_effect=AssertionError("network")), \
                    patch("socket.socket.connect",side_effect=AssertionError("network")), \
                    contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):code=x.main(flags)
            out,err=stdout.getvalue(),stderr.getvalue()
        self.assertEqual(code,expect,err)
        for secret in (str(self.root),"private1","private2","private hold note","photo1.png","archive.zip"):
            self.assertNotIn(secret,out+err)
        if expect:self.assertEqual(out,"");return None
        return json.loads(out)

    def test_actual_cli_restores_exact_originals_and_held_not_gallery(self):
        flags,obj,dest=self.make_case()
        expected={entry["file"] for entry in obj["originals"]}|{"registry.json","boxes.json","holds.json"}
        result=self.call(flags,subprocess_cli=True)
        self.assertEqual((result["original_files_restored"],result["reviewed_gallery_assets"],result["held_registry_records"]),(2,1,1))
        self.assertFalse(result["model_eligible"])
        self.assertEqual({p.name for p in dest.iterdir()},expected)
        for name in expected:
            self.assertEqual((dest/name).read_bytes(),(self.root/name).read_bytes())
            self.assertEqual((dest/name).stat().st_mode&0o777,0o600)
            self.assertEqual((dest/name).stat().st_nlink,1)
        self.call(flags,2);self.assertEqual({p.name for p in dest.iterdir()},expected)

    def test_held_archive_asset_is_hashed_but_not_opened_as_image(self):
        flags,obj,dest=self.make_case()
        held=obj["originals"][1]["sha256"]
        inspected=[]
        real=x.r.image_info
        def spy(raw):
            pin=x.h._digest(raw)
            self.assertNotEqual(pin,held)
            inspected.append(pin)
            return real(raw)
        with patch.object(x.r,"image_info",side_effect=spy):
            result=self.call(flags)
        self.assertEqual(result["held_registry_records"],1)
        self.assertEqual(inspected,[obj["originals"][0]["sha256"]])
        self.assertEqual(x.h._digest((dest/obj["originals"][1]["file"]).read_bytes()),held)

    def test_malformed_zip_and_hold_failure_leave_empty_output(self):
        for variant in ("missing","tampered","traversal","duplicate","symlink","held","alias"):
            with self.subTest(variant=variant):
                flags,_,dest=self.make_case(variant)
                self.call(flags,2);self.assertEqual(list(dest.iterdir()),[])

    def test_manifest_pins_coverage_and_unsafe_file_fail(self):
        flags,obj,dest=self.make_case()
        bad=flags.copy();bad[bad.index("--manifest-sha256")+1]="a"*64;self.call(bad,2)
        obj["originals"].pop();flags[flags.index("--manifest-sha256")+1]=self.jsonfile("restore.json",obj)
        self.call(flags,2)
        flags,_,dest=self.make_case();os.link(self.root/"archive.zip",self.root/"link.zip")
        self.call(flags,2);(self.root/"link.zip").unlink()
        self.assertEqual(list(dest.iterdir()),[])
        (dest/"not-empty").write_text("untouched");self.call(flags,2);self.assertEqual((dest/"not-empty").read_text(),"untouched")

    def test_mid_promotion_failure_rolls_back_only_created_files(self):
        flags,_,dest=self.make_case()
        real=os.link
        def fail_second(*args,**kwargs):
            # r.output_file staging uses a temporary .finder-intake name;
            # fail on the second exclusive final promotion instead.
            if args[0]==args[1] and args[0]=="holds.json":raise OSError("synthetic promotion fault")
            return real(*args,**kwargs)
        with patch.object(x.os,"link",side_effect=fail_second):self.call(flags,2)
        self.assertEqual(list(dest.iterdir()),[])

if __name__=="__main__":unittest.main()
