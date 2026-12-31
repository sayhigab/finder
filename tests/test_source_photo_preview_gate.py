"""Synthetic preview gate tests; no original acquisitions or models."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image
from finder_audit import source_photo_preview_gate as p


class PreviewTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def put(self, name, data):
        dest = self.root/name
        dest.write_bytes(data); dest.chmod(0o600)
        return hashlib.sha256(data).hexdigest()

    def row(self, i, mode="RGB", size=(400,240), box=None):
        name = f"private-preview-{i}.png"
        buf = io.BytesIO()
        Image.new(mode, size, (i,4,6) if mode=="RGB" else (i,4,6,255)).save(buf,format="PNG")
        data = buf.getvalue()
        sha = self.put(name,data)
        return {"record_id": f"private-record-{i}", "preview_file":name,"preview_sha256":sha,"preview_bytes":len(data),
                "reviews":[{"reviewer":reviewer,"focal":"unambiguous","pose":"lateral","box":box or [100,100,900,900],
                            "visible_label_or_marker":False} for reviewer in ("private reader A","private reader B")]}

    def flags(self, rows):
        raw = json.dumps({"schema":p.SCHEMA,"usage":p.r.USAGE,"rows":rows}).encode()
        sha=self.put("manifest.json",raw)
        return ["--private-root",str(self.root),"--manifest","manifest.json","--manifest-sha256",sha,"--usage",p.r.USAGE]

    def call(self, flags, expect=0):
        out,err=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
            status=p.main(flags)
        self.assertEqual(status,expect)
        for secret in (str(self.root),"private-preview","private-record","private reader"):
            self.assertNotIn(secret,out.getvalue()+err.getvalue())
        if expect:
            self.assertEqual(out.getvalue(),"");return None
        return json.loads(out.getvalue())

    def test_aggregate_and_private_selection(self):
        rows=[self.row(i) for i in range(1,7)]
        rows[1]["reviews"][1]["visible_label_or_marker"]=True
        rows[2]["reviews"][0]["focal"]="context_only"
        rows[3]["reviews"][1]["pose"]="unknown"
        rows[4]["reviews"][1]["box"]=None
        rows[5]["reviews"][1]["reviewer"]="PRIVATE READER A"
        flags=self.flags(rows)+["--output","selection.json"]
        result=self.call(flags)
        self.assertEqual((result["accepted_previews"],result["context_previews"],result["quarantined_previews"]),(1,3,2))
        self.assertEqual(result["primary_reason_counts"],dict.fromkeys(["accepted_preview","quarantine_marker","context_focal","context_pose","context_missing_box","quarantine_same_reviewer"],1))
        dest=self.root/"selection.json"
        selection=json.loads(dest.read_text())
        self.assertEqual(dest.stat().st_mode&0o777,0o600)
        self.assertEqual(selection["rows"],[{"record_id":rows[0]["record_id"],"preview_sha256":rows[0]["preview_sha256"],"box":[100,100,900,900]}])
        self.assertFalse(selection["model_eligible"])
        for item in (result, selection):
            self.assertEqual(item["review_status"], "externally_declared_not_authenticated")
            self.assertFalse(item["rights_verified"])
            self.assertFalse(item["original_quality_verified"])
        before=dest.read_bytes();self.call(flags,2);self.assertEqual(dest.read_bytes(),before)

    def test_iou_area_pixel_and_actual_opacity(self):
        rows=[self.row(1),self.row(2,box=[0,0,200,200]),self.row(3,size=(100,80)),self.row(4,mode="RGBA")]
        rows[0]["reviews"][1]["box"]=[0,0,200,200]
        result=self.call(self.flags(rows))
        self.assertEqual(result["accepted_previews"],0)
        self.assertEqual(result["primary_reason_counts"],dict.fromkeys(["context_iou","context_area","context_pixel_floor","quarantine_invalid_image"],1))

    def test_parser_errors_do_not_echo_private_tokens(self):
        err=io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as cm:
            p.main(self.flags([self.row(1)])+["--private-secret-token", "private-sensitive-value"])
        self.assertEqual(cm.exception.code, 2)
        self.assertNotIn("private-secret-token", err.getvalue())
        self.assertNotIn("private-sensitive-value", err.getvalue())

    def test_duplicates_schema_pin_and_tamper_fail_closed(self):
        for key in ("record_id","preview_file","preview_sha256"):
            rows=[self.row(1),self.row(2)];rows[1][key]=rows[0][key]
            self.call(self.flags(rows)+["--output","selection.json"],2)
        row=self.row(1);row["reviews"][0]["box"]=[False,0,1000,1000]
        self.call(self.flags([row]),2)
        row=self.row(1);flags=self.flags([row]);flags[flags.index("--manifest-sha256")+1]="a"*64
        self.call(flags,2)
        flags=self.flags([row])+["--output","selection.json"]
        self.put(row["preview_file"],b"tampered");self.call(flags,2)
        self.assertFalse((self.root/"selection.json").exists())
        row=self.row(1);flags=self.flags([row]);(self.root/row["preview_file"]).chmod(0o644)
        self.call(flags,2)

if __name__ == "__main__":
    unittest.main()
