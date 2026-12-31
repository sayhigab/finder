"""Synthetic geometric coverage checks; no anatomical ground truth or model."""
import contextlib
import io
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

from PIL import Image
from finder_audit import source_photo_landmark_gate as x
import test_source_photo_preview_gate as fixture


class LandmarkTest(unittest.TestCase):
    setUp=fixture.PreviewTest.setUp
    put=fixture.PreviewTest.put

    def row(self,i,size=(300,400),mode="RGB"):
        buf=io.BytesIO();Image.new(mode,size,(i,3,4) if mode=="RGB" else (i,3,4,255)).save(buf,format="PNG")
        data=buf.getvalue();name=f"private-focal-{i}.png"
        regions={}
        for region,keys in x.LANDMARKS.items():
            regions[region]=[{"reviewer":name,"visibility":"observable","visible_label_or_marker":False,"box":[100,100,900,900],
                              "landmarks":{key:{"visibility":"observable","visible_label_or_marker":False,"point":[100+j*10,150]} for j,key in enumerate(keys)}}
                             for name in ("private reader A","private reader B")]
        return {"record_id":f"private-record-{i}","focal_file":name,"focal_sha256":self.put(name,data),"focal_bytes":len(data),
                "focal_width":size[0],"focal_height":size[1],"regions":regions}

    def flags(self,rows):
        pin=self.put("manifest.json",json.dumps({"schema":x.SCHEMA,"usage":x.r.USAGE,"rows":rows}).encode())
        return ["--private-root",str(self.root),"--manifest","manifest.json","--manifest-sha256",pin,"--usage",x.r.USAGE]

    def call(self,flags,expect=0,subprocess_cli=False):
        if subprocess_cli:
            proc=subprocess.run([sys.executable,"-m","finder_audit.source_photo_landmark_gate",*flags],capture_output=True,text=True)
            code,out,err=proc.returncode,proc.stdout,proc.stderr
        else:
            stdout,stderr=io.StringIO(),io.StringIO()
            with patch("socket.create_connection",side_effect=AssertionError("network")), \
                    patch("socket.socket.connect",side_effect=AssertionError("network")), \
                    contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):code=x.main(flags)
            out,err=stdout.getvalue(),stderr.getvalue()
        self.assertEqual(code,expect,err)
        for secret in (str(self.root),"private-record","private-focal","private reader"):
            self.assertNotIn(secret,out+err)
        if expect:self.assertEqual(out,"");return None
        return json.loads(out)

    def test_actual_cli_exact_threshold_and_independent_dorsal_missing(self):
        row=self.row(1);tail=row["regions"]["caudal_posterior"]
        tail[1]["landmarks"]["dorsal_distal_tip"]["point"][0]+=25 # exactly 5% of 500 diagonal
        dorsal=row["regions"]["dorsal_margin"]
        dorsal[1]["landmarks"]["anterior_visible_free_edge"].update(visibility="indeterminate",point=None)
        # Midpoint incorrectly present is unavailable, not silently used.
        result=self.call(self.flags([row]),subprocess_cli=True)
        caudal=result["regions"]["caudal_posterior"];d=result["regions"]["dorsal_margin"]
        self.assertEqual(caudal["both_agree"],1)
        self.assertEqual(d["box_only_agrees"],1)
        self.assertEqual(d["point_agreement_counts"]["outer_margin_x_midpoint"],{"unavailable_or_marked":1})
        self.assertFalse(result["anatomy_verified"])
        tail[1]["landmarks"]["dorsal_distal_tip"]["point"][0]+=1
        result=self.call(self.flags([row]));self.assertEqual(result["regions"]["caudal_posterior"]["box_only_agrees"],1)

    def test_box_failure_does_not_equate_to_point_failure(self):
        row=self.row(1)
        row["regions"]["caudal_posterior"][1]["box"]=[0,0,100,100]
        row["regions"]["dorsal_margin"][1]["reviewer"]="PRIVATE READER A"
        result=self.call(self.flags([row]))
        self.assertEqual(result["regions"]["caudal_posterior"]["landmarks_only_agree"],1)
        self.assertEqual(result["regions"]["dorsal_margin"]["neither_agrees"],1)
        self.assertEqual(result["regions"]["dorsal_margin"]["landmark_reason_counts"],{"same_reviewer":1})
        row=self.row(1)
        row["regions"]["caudal_posterior"][0]["box"]=None
        row["regions"]["caudal_posterior"][1]["landmarks"]["deepest_concavity"]["visible_label_or_marker"]=True
        self.assertEqual(self.call(self.flags([row]))["regions"]["caudal_posterior"]["neither_agrees"],1)

    def test_malformed_pins_dimensions_and_rgba_fail_closed(self):
        for point in ([False,150],[300,150],[-1,150],None,[1.5,150]):
            row=self.row(1);row["regions"]["caudal_posterior"][0]["landmarks"]["deepest_concavity"]["point"]=point
            self.call(self.flags([row]),2)
        row=self.row(1);row["focal_width"]+=1;self.call(self.flags([row]),2)
        self.call(self.flags([self.row(1,mode="RGBA")]),2)
        row=self.row(1);flags=self.flags([row]);flags[flags.index("--manifest-sha256")+1]="a"*64;self.call(flags,2)
        row=self.row(1);flags=self.flags([row]);self.put(row["focal_file"],b"tampered");self.call(flags,2)
        row=self.row(1);self.call(self.flags([row,row]),2)

if __name__=="__main__":unittest.main()
