"""Synthetic private acquisition planning; no source URLs or original media."""
import contextlib
import io
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

from finder_audit import source_photo_acquisition_plan as a
import test_source_photo_preview_gate as fixture


class PlanTest(unittest.TestCase):
    setUp = fixture.PreviewTest.setUp
    put = fixture.PreviewTest.put
    row = fixture.PreviewTest.row
    flags = fixture.PreviewTest.flags

    def setup_case(self, rows, groups=None):
        flags=self.flags(rows)
        pin=flags[flags.index("--manifest-sha256")+1]
        # Produce a genuine selection from the actual gate, not a fixture of
        # an unvalidated downstream declaration.
        selection=self.root/"selection.json"
        if selection.exists(): selection.unlink()
        a.p.run(self.root,"manifest.json",pin,a.r.USAGE,"selection.json")
        sp=a.h._digest(selection.read_bytes())
        records=[{"record_id":row["record_id"],"group_token":f"{i:064x}","role":"gallery",
                  "original_width":1000,"original_height":500} for i,row in enumerate(rows,1)]
        if groups: groups(records)
        plan={"schema":a.SCHEMA,"usage":a.r.USAGE,"preview_manifest_sha256":pin,"rows":records}
        pp=self.put("plan.json",json.dumps(plan).encode())
        flags+=["--selection","selection.json","--selection-sha256",sp,"--plan","plan.json","--plan-sha256",pp,
                "--output","priority.json"]
        return flags,plan

    def call(self, flags, expect=0, subprocess_cli=False):
        if subprocess_cli:
            proc=subprocess.run([sys.executable,"-m","finder_audit.source_photo_acquisition_plan",*flags],capture_output=True,text=True)
            code,out,err=proc.returncode,proc.stdout,proc.stderr
        else:
            stdout,stderr=io.StringIO(),io.StringIO()
            # Offline code must not access network APIs.
            with patch("socket.create_connection",side_effect=AssertionError("network")), \
                    patch("socket.socket.connect",side_effect=AssertionError("network")), \
                    contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr): code=a.main(flags)
            out,err=stdout.getvalue(),stderr.getvalue()
        self.assertEqual(code,expect,err)
        for secret in (str(self.root),"private-record","private-preview","private reader","group_token"):
            self.assertNotIn(secret,out+err)
        if expect:
            self.assertEqual(out,"");return None
        return json.loads(out)

    def test_actual_cli_one_accepted_group_and_ties(self):
        rows=[self.row(i) for i in (3,2,1,4,5)]
        rows[0]["reviews"][1]["visible_label_or_marker"]=True
        def groups(p):
            p[0]["group_token"]=p[1]["group_token"]=p[2]["group_token"]
            p[0]["original_width"]=4000  # rejected despite largest dimensions
            p[3]["original_width"]=2000
            p[3]["role"]="challenge"
            p[4]["role"]="development"
        flags,plan=self.setup_case(rows,groups)
        result=self.call(flags,subprocess_cli=True)
        dest=self.root/"priority.json"
        private=json.loads(dest.read_bytes())
        self.assertEqual(dest.stat().st_mode&0o777,0o600)
        self.assertEqual(result["output_sha256"],a.h._digest(dest.read_bytes()))
        self.assertEqual((result["accepted_previews"],result["selected_original_candidates"],result["same_group_candidates_not_selected"]),(4,3,1))
        self.assertEqual([row["record_id"] for row in private["rows"]],[rows[3]["record_id"],rows[2]["record_id"],rows[4]["record_id"]])
        self.assertEqual([row["priority"] for row in private["rows"]],[1,2,3])
        for obj in (result,private):
            self.assertTrue(obj["group_proxy_only"])
            for flag in ("acquisition_authorized","rights_verified","declared_dimensions_verified","scientific_validation","independence_certified"):
                self.assertFalse(obj[flag])
        prior=dest.read_bytes();self.call(flags,2);self.assertEqual(dest.read_bytes(),prior)

    def test_invalid_plan_and_role_conflict_even_rejected(self):
        rows=[self.row(1),self.row(2)]
        rows[0]["reviews"][0]["visible_label_or_marker"]=True
        def conflict(p): p[0].update(group_token=p[1]["group_token"],role="challenge")
        flags,_=self.setup_case(rows,conflict);self.call(flags,2)
        for change in ({"original_width":True},{"original_height":0},{"original_width":100000000},
                       {"role":"test"},{"group_token":"raw-observer"},{"record_id":"unlisted"},{"score":1}):
            def mutate(p): p[0].update(change)
            flags,_=self.setup_case(rows,mutate);self.call(flags,2)
        self.assertFalse((self.root/"priority.json").exists())

    def test_selection_pin_and_nonreproducible_repinned_selection(self):
        rows=[self.row(1),self.row(2)]
        flags,_=self.setup_case(rows)
        sp=flags.index("--selection-sha256")+1
        bad=flags.copy();bad[sp]="a"*64;self.call(bad,2)
        for change in ("missing","box","flag","order"):
            flags,_=self.setup_case(rows)
            obj=json.loads((self.root/"selection.json").read_bytes())
            if change=="missing":obj["rows"].pop()
            elif change=="box":obj["rows"][0]["box"]=[0,0,1000,1000]
            elif change=="flag":obj["independence_certified"]=True
            else:obj["rows"].reverse()
            flags[sp]=self.put("selection.json",json.dumps(obj).encode());self.call(flags,2)
        flags,_=self.setup_case(rows);self.put(rows[1]["preview_file"],b"tampered");self.call(flags,2)
        self.assertFalse((self.root/"priority.json").exists())

if __name__ == "__main__":
    unittest.main()
