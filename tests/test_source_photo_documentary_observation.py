"""Synthetic documentary hue comparison using actual local corpus query."""
import contextlib
import copy
import hashlib
import io
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

from finder_audit import source_photo_documentary_observation as x
import test_taxonomic_context as fixture


TAIL="caudal_posterior_margin_colour"
DORSAL="dorsal_margin_colour"


def fact(char, value, name="Example alpha", **updates):
    row = fixture.fact(character_id=char,name=name,unit="categorical",observation="lateral",operator="equals",value=value,**updates)
    row.pop("min");row.pop("max")
    return row


def reads(category="warm_yellow_orange", uncertain=False):
    return [{"reviewer":who,"visibility":"observable","visible_label_or_marker":False,"box":[100,100,900,900],
             "appearance":category,"illumination_uncertain":uncertain,"acquisition_uncertain":False} for who in ("private reader A","private reader B")]


class ObservationTests(unittest.TestCase):
    setUp=fixture.ContextTests.setUp
    pin=fixture.ContextTests.pin
    write=fixture.ContextTests.write
    query=fixture.ContextTests.query

    def put(self,name,obj):
        file=self.root/name;file.write_text(json.dumps(obj));file.chmod(0o600)
        return hashlib.sha256(file.read_bytes()).hexdigest()

    def case(self):
        first=fact(TAIL,"yellow")
        second=fact(DORSAL,"white",inference_eligible=True)
        third=fact(TAIL,"blue",name="Example beta")
        rejected=fact(TAIL,"restricted");rejected["source"]["license"]="CC BY-NC 4.0"
        self.write("KEY-1-candidates.jsonl",first,second,third,rejected)
        cp=self.query()["corpus"]["ordered_names_and_bytes_sha256"]
        obs={"schema":x.OBS_SCHEMA,"usage":x.r.USAGE,"rows":[
            {"record_id":"private1","focal_width":300,"focal_height":200,
             "regions":{"caudal_posterior":reads(),"dorsal_margin":reads("light_blue_white")}},
            {"record_id":"private2","focal_width":300,"focal_height":200,
             "regions":{"caudal_posterior":reads("light_blue_white"),"dorsal_margin":reads("other")}},
            {"record_id":"private3","focal_width":300,"focal_height":200,
             "regions":{"caudal_posterior":reads(uncertain=True),"dorsal_margin":None}}]}
        mapping={"schema":x.MAP_SCHEMA,"usage":x.r.USAGE,"ledger_sha256":self.digest,"corpus_sha256":cp,
                 "taxa":[{"aphia_id":10,"name":"Example alpha"},{"aphia_id":11,"name":"Example beta"}],
                 "mappings":[{"aphia_id":10,"character_id":TAIL,"corpus_file":"KEY-1-candidates.jsonl","line":1,
                              "source_url":first["source"]["url"],"source_locator":first["source"]["locator"],
                              "value":"yellow","category":"warm_yellow_orange"}],
                 "cautions":[{"aphia_id":10,"character_id":DORSAL,"evidence":[{"url":"https://example.invalid/conflict","locator":"p. 3"}]}]}
        flags=["--private-root",str(self.root),"--observations","observations.json","--observations-sha256",self.put("observations.json",obs),
               "--mapping","mapping.json","--mapping-sha256",self.put("mapping.json",mapping),"--knowledge",str(self.knowledge),
               "--species-ledger",str(self.ledger),"--ledger-sha256",self.digest,"--corpus-sha256",cp,"--usage",x.r.USAGE]
        return flags,obs,mapping

    def call(self,flags,expect=0,subprocess_cli=False):
        if subprocess_cli:
            proc=subprocess.run([sys.executable,"-m","finder_audit.source_photo_documentary_observation",*flags],capture_output=True,text=True)
            status,out,err=proc.returncode,proc.stdout,proc.stderr
        else:
            stdout,stderr=io.StringIO(),io.StringIO()
            with patch("socket.create_connection",side_effect=AssertionError("unexpected network")), \
                 patch("socket.socket.connect",side_effect=AssertionError("unexpected network")), \
                 contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):status=x.main(flags)
            out,err=stdout.getvalue(),stderr.getvalue()
        self.assertEqual(status,expect,err)
        for private in (str(self.root),"private1","private2","private3","private reader"):
            self.assertNotIn(private,out+err)
        if expect:self.assertEqual(out,"");return None
        return json.loads(out)

    def test_actual_cli_exact_records_uncertainty_conflict_and_missing(self):
        flags,_,_=self.case();out=self.call(flags,subprocess_cli=True)
        self.assertEqual(out["status"],"abstain");self.assertIsNone(out["confidence"])
        self.assertFalse(out["biological_state_confirmed"])
        self.assertEqual(out["apparent_category_counts"][TAIL],{"warm_yellow_orange":2,"light_blue_white":1})
        self.assertEqual(out["apparently_agreed_but_uncertain_counts"][TAIL],{"warm_yellow_orange":1})
        alpha,beta=out["taxa"]
        tail,dorsal=alpha["characters"]
        doc=tail["records"][0]
        self.assertEqual(doc["record"]["fact"]["value"],"yellow")
        self.assertEqual(doc["source_inference_eligibility"],"unspecified_legacy")
        self.assertEqual(doc["comparison_counts"],{"categorical_overlap_only":1,"categorical_difference_not_exclusion":1,"unavailable_or_uncertain":1})
        self.assertEqual(dorsal["records"][0]["comparison_counts"],{"documentary_conflict_caution":3})
        self.assertEqual(beta["characters"][0]["records"][0]["comparison_counts"],{"unmapped_source_literal":2,"unavailable_or_uncertain":1})
        self.assertEqual(beta["characters"][1]["absent_evidence_comparison"],{"unavailable_or_uncertain":3})
        self.assertNotIn("restricted",json.dumps(out))

    def test_geometry_disagreement_and_missing(self):
        for variant in ("disagree","iou","tiny","unknown","missing_dims","marker","acquisition"):
            flags,obs,_=self.case();row=obs["rows"][0];region=row["regions"]["caudal_posterior"]
            if variant=="disagree":region[1]["appearance"]="light_blue_white"
            elif variant=="iou":region[1]["box"]=[0,0,100,100]
            elif variant=="tiny":
                for read in region:read["box"]=[0,0,100,200]
            elif variant=="unknown":region[0]["appearance"]=region[1]["appearance"]="unknown"
            elif variant=="missing_dims":row["focal_width"]=row["focal_height"]=None
            elif variant=="marker":region[1]["visible_label_or_marker"]=True
            else:region[0]["acquisition_uncertain"]=True
            flags[flags.index("--observations-sha256")+1]=self.put("observations.json",obs)
            out=self.call(flags)
            self.assertEqual(out["comparison_ready_category_counts"][TAIL]["unknown"],2)

    def test_repin_wrong_mapping_source_and_pins_fail_no_output(self):
        for change in ({"value":"red"},{"source_url":"https://example.invalid/wrong"},{"source_locator":"wrong"},
                       {"character_id":DORSAL},{"line":4},{"aphia_id":11},{"category":"unknown"}):
            flags,_,mapping=self.case();mapping["mappings"][0].update(change)
            flags[flags.index("--mapping-sha256")+1]=self.put("mapping.json",mapping);self.call(flags,2)
        flags,_,_=self.case();flags[flags.index("--observations-sha256")+1]="a"*64;self.call(flags,2)
        flags,_,mapping=self.case();mapping["taxa"][1]["name"]="Wrong species"
        flags[flags.index("--mapping-sha256")+1]=self.put("mapping.json",mapping);self.call(flags,2)

if __name__=="__main__":unittest.main()
