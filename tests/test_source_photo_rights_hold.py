"""Synthetic rights hold filter; no real sources, model, or network."""
import contextlib
import io
import json
import subprocess
import sys
import unittest

from finder_audit import source_photo_rights_hold as h
import test_source_photo_retrieval as fixture


class HoldTest(unittest.TestCase):
    setUp = fixture.RetrievalTest.setUp
    put = fixture.RetrievalTest.put
    jsonfile = fixture.RetrievalTest.jsonfile
    row = fixture.RetrievalTest.row
    box = fixture.RetrievalTest.box
    setup_case = fixture.RetrievalTest.setup_case

    def hold(self, row):
        return {"record_id": row["record_id"], "original_sha256": row["sha256"], "reason": "conflicting_license",
                "evidence_urls": ["https://museum.invalid/private-rights"], "note": "Private evidence note"}

    def flags(self, rows, selected, boxes=None, modify=None):
        flags, reg, original = self.setup_case(rows, boxes)
        obj = {"schema": h.SCHEMA, "usage": h.r.USAGE, "registry_sha256": flags[flags.index("--registry-sha256")+1],
               "holds": selected}
        if modify: obj.update(modify)
        return flags+["--holds","hold.json","--holds-sha256",self.jsonfile("hold.json",obj),
                      "--output","filtered.json","--usage",h.r.USAGE], reg, original

    def call(self, flags, expect=0, subprocess_cli=False):
        if subprocess_cli:
            proc=subprocess.run([sys.executable,"-m","finder_audit.source_photo_rights_hold",*flags],capture_output=True,text=True)
            status,out,err=proc.returncode,proc.stdout,proc.stderr
        else:
            stdout,stderr=io.StringIO(),io.StringIO()
            with contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr): status=h.main(flags)
            out,err=stdout.getvalue(),stderr.getvalue()
        self.assertEqual(status,expect,err)
        for secret in (str(self.root),"private1","private2","private3","private-rights","Private evidence note","photo1.png"):
            self.assertNotIn(secret,out+err)
        if expect:
            self.assertEqual(out,"");return None
        return json.loads(out)

    def test_actual_cli_preserves_registry_and_unrelated_boxes(self):
        a,b,c=[self.row(i) for i in range(1,4)]
        flags, reg, original=self.flags([a,b,c],[self.hold(a),self.hold(c)],boxes=[self.box(a),self.box(b)])
        before={name:(self.root/name).read_bytes() for name in ("registry.json","boxes.json","hold.json")}
        out=self.call(flags,subprocess_cli=True)
        self.assertEqual((out["held_records"],out["box_rows_removed"],out["held_non_gallery_records"],out["box_rows_after"]),(2,1,1,1))
        self.assertFalse(out["rights_authority_certified"])
        for name,data in before.items(): self.assertEqual((self.root/name).read_bytes(),data)
        dest=self.root/"filtered.json"
        expected=dict(original); expected["rows"]=[self.box(b)]
        self.assertEqual(json.loads(dest.read_bytes()),expected)
        self.assertEqual(dest.stat().st_mode&0o777,0o600)
        self.assertEqual(h.h._digest(dest.read_bytes()),out["filtered_boxes_sha256"])
        with h.v._root_fd(self.root) as fd:
            _,gallery,_,_=h.s.reviewed_gallery(fd,"registry.json",out["registry_sha256"],"filtered.json",out["filtered_boxes_sha256"], ["registry.json","filtered.json"])
        self.assertEqual([row["record_id"] for row in gallery],[b["record_id"]])
        prior=dest.read_bytes();self.call(flags,2);self.assertEqual(dest.read_bytes(),prior)

    def test_malformed_unknown_duplicate_mismatched_holds_fail_closed(self):
        a,b=self.row(1),self.row(2)
        for change in ({"record_id":"unknown"},{"original_sha256":"0"*64},{"reason":"invalid"},
                       {"evidence_urls":[]},{"evidence_urls":["http://museum.invalid"]},
                       {"evidence_urls":["https://user@museum.invalid"]},{"note":"bad\nline"},{"note":"x"*1001},
                       {"extra":True}):
            hold=self.hold(a);hold.update(change)
            flags,_,_=self.flags([a,b],[hold]);self.call(flags,2)
        flags,_,_=self.flags([a,b],[self.hold(a),self.hold(a)]);self.call(flags,2)
        flags,_,_=self.flags([a,b],[self.hold(a)],modify={"registry_sha256":"a"*64});self.call(flags,2)
        for param in ("--registry-sha256","--boxes-sha256","--holds-sha256"):
            flags,_,_=self.flags([a,b],[self.hold(a)]);flags[flags.index(param)+1]="a"*64
            self.call(flags,2)
        self.assertFalse((self.root/"filtered.json").exists())

    def test_tampered_original_even_non_gallery_or_bad_boxes_block(self):
        a,b=self.row(1),self.row(2)
        flags,_,_=self.flags([a,b],[self.hold(a)],boxes=[self.box(a)])
        self.put(b["file"],b"tampered");self.call(flags,2)
        b=self.row(2);bad=self.box(a);bad["readings"][1]["visible_label_or_marker"]=True
        flags,_,_=self.flags([a,b],[self.hold(a)],boxes=[bad]);self.call(flags,2)
        self.assertFalse((self.root/"filtered.json").exists())

    def test_linked_digital_alias_must_be_explicitly_held(self):
        # Test the guard in isolation: historical registry already suppresses
        # duplicate aliases but the held alias may not be the representative.
        a,b,c=self.row(1),self.row(2),self.row(3)
        b["sha256"]=a["sha256"]
        b["duplicate_group"]=c["duplicate_group"]="f"*64
        with self.assertRaises(h.h.NasoFieldError):
            h.require_all_linked_gallery_held([a,b,c],{a["record_id"]},{c["record_id"]})
        h.require_all_linked_gallery_held([a,b,c],{a["record_id"],c["record_id"]},{c["record_id"]})

if __name__ == "__main__":
    unittest.main()
