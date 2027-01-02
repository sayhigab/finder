"""Synthetic-only candidate-context CLI fixtures; no photos or encoder imports."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from finder_audit import source_photo_candidate_context as x
from finder_audit.taxonomic_reconcile import SPECIES_LEDGER_AUTHORITY,_ledger_citation


def mapping(name, target):
    return {"report":"KEY-1","name_in_source":name,"aphia_id_in_source":target,
            "accepted_name":name,"accepted_aphia_id":target,"status":"accepted",
            "name_source":f"https://www.marinespecies.org/rest/AphiaRecordByAphiaID/{target}",
            "source":f"https://www.marinespecies.org/rest/AphiaClassificationByAphiaID/{target}"}


def fact(name, character="caudal_posterior_margin_colour", **updates):
    row={"schema_version":"1.0","taxon":name,"taxon_source":"Synthetic source name",
         "character_id":character,"label_pt":"Fixture","unit":"categorical","observation":"extended_lateral",
         "scope":"Synthetic scope A","evidence_kind":"published_diagnostic",
         "source":{"url":"https://example.invalid/reference","locator":"Table 1","license":"CC BY 4.0",
                   "attribution":"Fixture authors"},
         "status":"literature_not_model_validated","operator":"equals","value":"fixture yellow"}
    row.update(updates)
    return row


def candidate(name):
    return {"taxon_name":name,"rank":"species",
            "role":"control_distractor" if name==x.CONTROL else "target_nominal"}


def dual():
    return {"schema":x.SCHEMA,"usage":x.USAGE,"status":"abstain","reason":"unknown_rejection_not_validated",
            "model_eligible":False,"training_performed":False,"scientific_validation":False,
            "independence_certified":False,"confidence":None,"unknown_rejection_validated":False,
            "supported_taxonomic_rank":None,"identified_taxon":None,"pretraining_overlap":"unknown_not_certified",
            "origin":"unknown_not_certified","view_rule":"whole_only","registry_sha256":"a"*64,"boxes_sha256":"b"*64,
            "encoders":{"dinov2_frozen":{"name":"facebook/dinov2-small","revision":"c"*40,
                        "weights_sha256":"d"*64,"config_sha256":"e"*64},
                        "bioclip_frozen":{"name":"imageomics/bioclip","revision":"f"*40,
                         "weights_sha256":"a"*64,"config_sha256":"b"*64,"weights_bytes":123,
                         "torch_version":"fixture","openclip_version":"fixture","torchvision_version":"fixture"}},
            "reviewed_gallery_assets":8,"excluded_gallery_assets":1,"supported_target_taxa":3,
            "control_reference_assets":1,"control_missing":False,"candidate_reference_assets":7,
            "candidates":{"dinov2_frozen":[candidate("Acanthurus chirurgus"),candidate("Acanthurus bahianus")],
                          "bioclip_frozen":[candidate("Acanthurus tractus"),candidate("Acanthurus coeruleus")]},
            "agreement":{"status":"top_nominal_different","shared_nominal_candidates_count":0}}


def onnx():
    obj=dual()
    names=obj["candidates"]["dinov2_frozen"]
    for key in x.SINGLE_EXCLUDED:
        obj.pop(key)
    obj.update(schema=x.ONNX_SCHEMA, reason="unvalidated_nominal_suggestions",
               encoder=dict(x.ONNX_ENCODER), candidates=names,
               rights_hold_manifest_sha256="a"*64,
               copy_screen={"mode":"hash_geometry","status":"no_candidates",
                            "compared_reference_assets":7,"hash_candidates":0,
                            "geometry_candidates":0,"geometry_featureless_pairs":0,
                            "candidate_reference_assets":0,"confirmed_duplicates":False,
                            "independence_certified":False})
    return obj


class ContextTest(unittest.TestCase):
    def setUp(self):
        directory=tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root=Path(directory.name).resolve()
        self.private=self.root/"private"
        self.private.mkdir(mode=0o700)
        self.knowledge=self.root/"knowledge"
        self.knowledge.mkdir()
        self.ledger=self.root/"ledger.json"
        payload={"schema_version":"1.0","retrieved_on":"2026-12-27","authority":SPECIES_LEDGER_AUTHORITY,
                 "citation":_ledger_citation("2026-12-27"),
                 "nodes_by_aphia_id":{str(i):{"rank":"species","name":name} for name,i in x.NAMES.items()},
                 "species_mappings":[mapping(name,i) for name,i in x.NAMES.items()]}
        self.ledger.write_text(json.dumps(payload),encoding="utf-8")
        self.ledger_pin=hashlib.sha256(self.ledger.read_bytes()).hexdigest()

    def corpus(self, rows):
        path=self.knowledge/"KEY-1-source.jsonl"
        path.write_text("".join(json.dumps(row)+"\n" for row in rows),encoding="utf-8")
        self.corpus_pin=hashlib.sha256(path.name.encode("ascii")+b"\0"+hashlib.sha256(path.read_bytes()).digest()).hexdigest()

    def flags(self,obj):
        path=self.private/"dual.json"
        path.write_text(json.dumps(obj),encoding="utf-8")
        path.chmod(0o600)
        pin=hashlib.sha256(path.read_bytes()).hexdigest()
        return ["--private-root",str(self.private),"--dual-query","dual.json","--dual-query-sha256",pin,
                "--knowledge",str(self.knowledge),"--species-ledger",str(self.ledger),
                "--ledger-sha256",self.ledger_pin,"--corpus-sha256",self.corpus_pin]

    def cli(self,flags,good=True):
        p=subprocess.run([sys.executable,"-m","finder_audit.source_photo_candidate_context",*flags],
                         capture_output=True,text=True)
        self.assertEqual(p.returncode,0 if good else 2,p.stderr)
        self.assertNotIn(str(self.private),p.stdout+p.stderr)
        if not good:
            self.assertEqual(p.stdout,"")
            return
        return json.loads(p.stdout)

    def test_onnx_context_is_a_distinct_strict_single_list(self):
        self.corpus([fact("Acanthurus bahianus")])
        def read(obj):
            raw=json.dumps(obj).encode()
            return x.from_onnx_receipt_bytes(raw,hashlib.sha256(raw).hexdigest(),
                                            self.knowledge,self.ledger,self.ledger_pin,self.corpus_pin)
        obj=onnx()
        out=read(obj)
        self.assertEqual(out["schema"],"finder-source-photo-candidate-context-onnx-v1")
        self.assertIn("onnx_query_sha256",out)
        self.assertNotIn("dual_query_sha256",out)
        self.assertEqual([row["taxon_name"] for row in out["candidates"]],
                         ["Acanthurus bahianus","Acanthurus chirurgus"])
        self.assertFalse(out["unknown_rejection_validated"])
        self.assertIsNone(out["identified_taxon"])
        self.assertIsNone(out["candidates"][0]["characters"][0]["observed_in_query_photo"])
        for change in ("wrong_graph","missing_hold","weak_guard","dual_agreement","duplicate","wrong_reason"):
            bad=copy.deepcopy(obj)
            if change=="wrong_graph": bad["encoder"]["graph_sha256"]="0"*64
            if change=="missing_hold": bad.pop("rights_hold_manifest_sha256")
            if change=="weak_guard": bad["copy_screen"]["mode"]="hash"
            if change=="dual_agreement": bad["agreement"]={}
            if change=="duplicate": bad["candidates"].append(bad["candidates"][0])
            if change=="wrong_reason": bad["reason"]="unknown_rejection_not_validated"
            with self.subTest(change=change), self.assertRaises(ValueError):
                read(bad)
        blocked=copy.deepcopy(obj)
        blocked.update(reason="digital_copy_candidate_review_required",candidate_reference_assets=0,candidates=[])
        blocked["copy_screen"].update(status="review_required",hash_candidates=1,candidate_reference_assets=1)
        self.assertEqual(read(blocked)["candidates"],[])
        self.assertEqual(read(blocked)["copy_screen_status"],"review_required")
        # Existing dual readers must not silently interpret the new schema.
        raw=json.dumps(obj).encode()
        with self.assertRaises(ValueError):
            x.from_receipt_bytes(raw,hashlib.sha256(raw).hexdigest(),self.knowledge,
                                 self.ledger,self.ledger_pin,self.corpus_pin)

    def test_union_unranked_and_exact_source_specific_facts(self):
        name="Acanthurus bahianus"
        legacy=fact(name)
        explicit=fact(name,value="fixture blue",scope="Synthetic scope B",inference_eligible=True)
        denied=fact(name,value="never emit this excluded case",inference_eligible=False)
        restricted=fact(name,value="never emit restricted")
        restricted["source"]["license"]="CC BY-NC"
        rows=[legacy,explicit,denied,restricted,
              fact(name,"not_on_whitelist",value="never emit off-list"),
              fact(name,observation="specimen_exam",value="never emit lab"),
              fact(name,unit="count",value=12),
              fact(name,rank="genus"),
              fact("Acanthurus chirurgus","vertical_body_bars",observation="lateral"),
              fact("Acanthurus tractus","body_profile")]
        self.corpus(rows)
        out=self.cli(self.flags(dual()))
        self.assertEqual([k["taxon_name"] for k in out["candidates"]],sorted(x.NAMES))
        self.assertEqual(out["status"],"abstain")
        self.assertIsNone(out["identified_taxon"])
        self.assertIsNone(out["supported_taxonomic_rank"])
        self.assertFalse(out["inference_eligible"])
        self.assertFalse(out["unknown_rejection_validated"])
        b=out["candidates"][0]
        first=b["characters"][0]
        self.assertIsNone(first["observed_in_query_photo"])
        self.assertEqual(first["evidence_status"],"source_specific_documentary")
        self.assertEqual([r["fact"] for r in first["records"]],[legacy,explicit])
        self.assertEqual([r["source_inference_eligibility"] for r in first["records"]],
                         ["unspecified_legacy","explicit_true"])
        self.assertEqual(b["characters"][1]["records"],[])
        self.assertEqual(b["characters"][1]["evidence_status"],"not_retrieved_unknown")
        self.assertNotIn("never emit",json.dumps(out))
        self.assertEqual(out["candidates"][-1]["role"],"control_distractor")

    def test_new_copy_screen_consistency_and_abstention(self):
        self.corpus([fact("Acanthurus bahianus")])
        obj=dual()
        screen={"mode":"hash_geometry","status":"no_candidates","compared_reference_assets":7,
                "hash_candidates":0,"geometry_candidates":0,"geometry_featureless_pairs":1,
                "candidate_reference_assets":0,"confirmed_duplicates":False,"independence_certified":False}
        obj["copy_screen"]=screen
        out=self.cli(self.flags(obj))
        self.assertEqual(len(out["candidates"]),4)
        self.assertEqual(out["copy_screen_status"],"no_candidates")
        blocked=copy.deepcopy(obj)
        blocked["copy_screen"].update(status="review_required",hash_candidates=1,
                                      geometry_candidates=1,candidate_reference_assets=1)
        blocked.update(reason="digital_copy_candidate_review_required",candidate_reference_assets=0,
                       candidates={"dinov2_frozen":[],"bioclip_frozen":[]},
                       agreement={"status":"not_applicable","shared_nominal_candidates_count":None})
        out=self.cli(self.flags(blocked))
        self.assertEqual(out["candidates"],[])
        self.assertEqual(out["dual_query_reason"], "digital_copy_candidate_review_required")
        self.assertEqual(out["copy_screen_status"],"review_required")
        for field,value in (("confirmed_duplicates",True),("independence_certified",True),
                            ("compared_reference_assets",6),("candidate_reference_assets",0),
                            ("geometry_candidates",2),("mode","off"),("status","no_candidates")):
            mutant=copy.deepcopy(blocked)
            mutant["copy_screen"][field]=value
            with self.subTest(field=field):
                self.cli(self.flags(mutant),False)
        mutant=copy.deepcopy(blocked)
        mutant["candidates"]=obj["candidates"]
        self.cli(self.flags(mutant),False)
        mutant=copy.deepcopy(blocked)
        del mutant["copy_screen"]
        self.cli(self.flags(mutant),False)

    def test_context_copy_screen_blocks_when_gallery_does_not_match(self):
        self.corpus([fact("Acanthurus bahianus")])
        obj=dual()
        obj["copy_screen"]={"mode":"hash_geometry","status":"no_candidates","compared_reference_assets":7,
                            "hash_candidates":0,"geometry_candidates":0,"geometry_featureless_pairs":0,
                            "candidate_reference_assets":0,"confirmed_duplicates":False,"independence_certified":False}
        obj["context_copy_screen"]=dict(obj["copy_screen"],status="review_required",compared_reference_assets=2,
                                       geometry_candidates=1,candidate_reference_assets=1)
        obj.update(reason="digital_copy_candidate_review_required",candidate_reference_assets=0,
                   candidates={"dinov2_frozen":[],"bioclip_frozen":[]},
                   agreement={"status":"not_applicable","shared_nominal_candidates_count":None})
        out=self.cli(self.flags(obj))
        self.assertEqual(out["context_copy_screen_status"],"review_required")
        self.assertEqual(out["copy_screen_status"],"no_candidates")
        self.assertEqual(out["candidates"],[])
        for key,val in (("mode","hash"),("candidate_reference_assets",0),("compared_reference_assets",0),
                        ("independence_certified",True)):
            mutant=copy.deepcopy(obj);mutant["context_copy_screen"][key]=val
            self.cli(self.flags(mutant), False)

    def test_optional_rights_manifest_pin_preserved_without_certification(self):
        self.corpus([fact("Acanthurus bahianus")])
        obj=dual()
        legacy=self.cli(self.flags(obj))
        self.assertNotIn("rights_hold_manifest_sha256",legacy)
        pin="1"*64
        obj["rights_hold_manifest_sha256"]=pin
        out=self.cli(self.flags(obj))
        self.assertEqual(out["rights_hold_manifest_sha256"],pin)
        self.assertEqual(legacy["candidates"],out["candidates"])
        self.assertFalse(out["scientific_validation"])
        self.assertFalse(out["independence_certified"])
        for invalid in (None, True, "1"*63, "Z"*64, {}):
            obj["rights_hold_manifest_sha256"]=invalid
            self.cli(self.flags(obj),False)

    def test_legacy_and_explicit_off_are_distinct(self):
        self.corpus([fact("Acanthurus bahianus")])
        obj=dual()
        out=self.cli(self.flags(obj))
        self.assertEqual(out["copy_screen_status"],"legacy_not_reported")
        obj["copy_screen"]={"mode":"off","status":"not_run","compared_reference_assets":0,
                            "hash_candidates":0,"geometry_candidates":0,"geometry_featureless_pairs":0,
                            "candidate_reference_assets":0,"confirmed_duplicates":False,"independence_certified":False}
        out=self.cli(self.flags(obj))
        self.assertEqual(out["copy_screen_status"],"not_run")
        obj["copy_screen"]["hash_candidates"]=1
        self.cli(self.flags(obj),False)

    def test_forbid_all_inference_flags_ranks_and_names(self):
        self.corpus([fact("Acanthurus bahianus")])
        for field,value in (("status","identified"),("model_eligible",True),("confidence",0),
                            ("training_performed",True),("scientific_validation",True),
                            ("independence_certified",True),("unknown_rejection_validated",True),
                            ("identified_taxon","Acanthurus bahianus"),("supported_taxonomic_rank","genus")):
            obj=dual();obj[field]=value
            with self.subTest(field=field):
                self.cli(self.flags(obj),False)
        for change in ("name","role","duplicates","rank","agreement","control"):
            obj=dual()
            if change=="name": obj["candidates"]["dinov2_frozen"][0]["taxon_name"]="Acanthurus monroviae"
            elif change=="role": obj["candidates"]["bioclip_frozen"][0]["role"]="target_nominal"
            elif change=="duplicates": obj["candidates"]["dinov2_frozen"][1]=obj["candidates"]["dinov2_frozen"][0]
            elif change=="rank": obj["candidates"]["dinov2_frozen"][0]["rank"]="genus"
            elif change=="agreement": obj["agreement"]["status"]="top_nominal_same"
            elif change=="control": obj["control_missing"]=True
            with self.subTest(change=change):
                self.cli(self.flags(obj),False)

    def test_independent_pins_and_unexpected_pagination(self):
        self.corpus([fact("Acanthurus bahianus")])
        flags=self.flags(dual())
        for param in ("--dual-query-sha256","--corpus-sha256","--ledger-sha256"):
            bad=flags.copy();bad[bad.index(param)+1]="f"*64
            self.cli(bad,False)
        self.corpus([fact("Acanthurus bahianus",scope=f"Sample {i}") for i in range(201)])
        self.cli(self.flags(dual()),False)

    def test_empty_candidates_verify_pins_no_facts_emitted(self):
        self.corpus([fact("Acanthurus bahianus")])
        obj=dual()
        obj.update(reason="insufficient_gallery_support",supported_target_taxa=0,
                   control_reference_assets=0,control_missing=True,candidate_reference_assets=0,
                   candidates={"dinov2_frozen":[],"bioclip_frozen":[]},
                   agreement={"status":"not_applicable","shared_nominal_candidates_count":None})
        flags=self.flags(obj)
        out=self.cli(flags)
        self.assertEqual(out["candidates"],[])
        bad=flags.copy();bad[bad.index("--corpus-sha256")+1]="e"*64
        self.cli(bad,False)

    def test_query_file_owner_only_link_and_tamper(self):
        self.corpus([fact("Acanthurus bahianus")])
        flags=self.flags(dual())
        p=self.private/"dual.json"
        p.chmod(0o644)
        self.cli(flags,False)
        p.chmod(0o600)
        p.rename(self.private/"original.json")
        p.symlink_to("original.json")
        self.cli(flags,False)
        p.unlink()
        os.link(self.private/"original.json",p)
        self.cli(flags,False)
        p.unlink()
        (self.private/"original.json").rename(p)
        p.write_text("{}")
        self.cli(flags,False)


if __name__=="__main__":
    unittest.main()
