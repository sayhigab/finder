"""Synthetic documentary contracts and read-only authority chain, no classification."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from finder_audit import taxonomic_reconcile as t

# Invented taxonomy and observations solely to verify software contracts.
NODES={
    1:("superdomain","Synthetic biota",None),2:("order","Synthetic order",1),
    3:("family","Synthetic family",2),4:("family","Other synthetic family",2),
    5:("genus","Synthetic genus",3),6:("genus","Second synthetic genus",3),
    7:("species","Synthetic genus alpha",5),8:("species","Synthetic genus beta",5),
    9:("species","Second synthetic gamma",6),10:("genus","Other synthetic genus",4),
    11:("species","Other synthetic delta",10),
}
def ref(i):
    rank,name,_=NODES[i]
    return {"aphia_id":i,"accepted_name":name,"rank":rank}
def record(i, species=False):
    rank,name,_=NODES[i]
    row={"name_in_source":name,"accepted_name":name,"accepted_aphia_id":i,
         "name_source":"https://example.invalid/name"}
    if species:
        return dict(row,aphia_id_in_source=i,status="accepted",report="TEST",source="https://example.invalid/lineage")
    return dict(row,source_aphia_id=i,source_rank=rank,accepted_rank=rank,nomenclatural_status="accepted",
                reports=["TEST"],lineage_source="https://example.invalid/lineage",inference_eligible=False)
def ledgers():
    common={"schema_version":"1.0","retrieved_on":"2026-12-27",
            "authority":"World Register of Marine Species (WoRMS) synthetic test fixture only",
            "citation":"Synthetic fixture, not WoRMS data",
            "nodes_by_aphia_id":{str(i):{"rank":r,"name":n,"parent_id":p} for i,(r,n,p) in NODES.items()}}
    s=copy.deepcopy(common)
    s["species_mappings"]=[record(i,True) for i in (7,8,9,11)]
    historical=dict(record(7,True),name_in_source="Historical alpha old",aphia_id_in_source=99,status="historical_combination")
    s["species_mappings"].append(historical)
    r=copy.deepcopy(common)
    r["rank_mappings"]=[record(i) for i in (2,3,4,5,6,10)]
    return s,r
def request(candidates=(7,8), observations=()):
    return {"schema":t.SCHEMA,"authority":"WoRMS","retrieved_on":"2026-12-27",
            "candidate_list_exhaustive":False,"unknowns_outside_catalog_possible":True,
            "known_authority_conflict":False,"candidates":[ref(i) for i in candidates],
            "unresolved_candidates":[],"observations":list(observations),
            "historical_references":[],"limitations":["Synthetic fixture; not independent real observation."]}
def obs(i,assessment="supports",state="observed_value",group=None):
    return {"observation_id":f"obs-{i}-{assessment}-{state}","independence_group":group or f"g-{i}",
            "target":ref(i),"state":state,"observed_value":"synthetic-observed-value",
            "character":"synthetic character","modality":"synthetic modality",
            "source_reference":"Synthetic independent review fixture","assessment":assessment,
            "basis":"external_rank_specific_review","evidence_kind":"direct_observed_character","rank_specific_independent":True,
            "externally_reviewed":True,"limitations":["Synthetic only"]}


class ReconcileTests(unittest.TestCase):
    def setUp(self):
        self.species,self.ranks=ledgers()
        self.ledger=t.WoRMSLedger(self.species,self.ranks,"a"*64,"b"*64)

    def test_common_ancestor_alone_abstains(self):
        result=t.reconcile(request(),self.ledger)
        self.assertEqual(result["identification_status"],"abstain")
        self.assertIsNone(result["taxon"])
        self.assertIsNone(result["calibrated_confidence"])

    def test_independent_genus_support_and_species_ambiguity(self):
        result=t.reconcile(request(observations=[obs(5),obs(7)]),self.ledger)
        self.assertEqual(result["identification_status"],"tentative_rank")
        self.assertEqual(result["taxon"]["aphia_id"],5)
        self.assertEqual(result["taxon"]["rank"],"genus")
        self.assertEqual(result["supporting_observations"],[obs(5)])
        self.assertEqual(result["other_rank_support_observations"],[obs(7)])
        self.assertFalse(result["scientific_validation"])
        self.assertIsNone(result["calibrated_confidence"])

    def test_no_auto_parent_or_child_transfer(self):
        # Two species remain plausible. Evidence for either is not for genus.
        result=t.reconcile(request(observations=[obs(7)]),self.ledger)
        self.assertEqual(result["identification_status"],"abstain")
        result=t.reconcile(request((7,),[obs(3)]),self.ledger)
        self.assertEqual(result["taxon"]["aphia_id"],3)

    def test_family_order_require_own_evidence(self):
        result=t.reconcile(request((7,9),[obs(3),obs(2)]),self.ledger)
        self.assertEqual(result["taxon"]["aphia_id"],3)
        result=t.reconcile(request((7,11),[obs(3),obs(2)]),self.ledger)
        self.assertEqual(result["taxon"]["aphia_id"],2)
        self.assertEqual(t.reconcile(request((7,11),[obs(3)]),self.ledger)["identification_status"],"abstain")

    def test_contradictions_block_rank_and_descendants_not_ancestors(self):
        result=t.reconcile(request((7,),[obs(7),obs(5,"contradicts"),obs(3)]),self.ledger)
        self.assertEqual(result["taxon"]["aphia_id"],3)
        result=t.reconcile(request((7,),[obs(7),obs(5,"contradicts")]),self.ledger)
        self.assertEqual(result["identification_status"],"abstain")
        result=t.reconcile(request((7,),[obs(3),obs(3,"contradicts")]),self.ledger)
        self.assertEqual(result["identification_status"],"abstain")

    def test_unknown_and_nonobservable_not_absence(self):
        missing=[]
        for state in ("unknown","not_observable"):
            o=obs(5,state=state)
            o.update(observed_value=None,assessment="unassessed",basis="unassessed",
                     rank_specific_independent=False,independence_group=None)
            missing.append(o)
        result=t.reconcile(request(observations=missing),self.ledger)
        self.assertEqual(result["missing_observations"],missing)
        self.assertEqual(result["identification_status"],"abstain")
        bad=copy.deepcopy(missing[0]);bad["observed_value"]="absent"
        with self.assertRaises(t.ReconcileError):
            t.reconcile(request(observations=[bad]),self.ledger)
        bad=obs(5,state="not_observable")
        with self.assertRaises(t.ReconcileError):
            t.reconcile(request(observations=[bad]),self.ledger)

    def test_observed_absence_requires_explicit_review(self):
        o=obs(5,state="observed_absent");o["observed_value"]="absent"
        self.assertEqual(t.reconcile(request(observations=[o]),self.ledger)["identification_status"],"tentative_rank")
        o["externally_reviewed"]=False
        with self.assertRaises(t.ReconcileError):
            t.reconcile(request(observations=[o]),self.ledger)

    def test_nonexhaustive_and_unresolved_or_authority_conflict(self):
        r=request(observations=[obs(5)])
        r["unresolved_candidates"]=["Unresolved plausible alternative"]
        self.assertEqual(t.reconcile(r,self.ledger)["identification_status"],"abstain")
        r["unresolved_candidates"]=[];r["known_authority_conflict"]=True
        self.assertEqual(t.reconcile(r,self.ledger)["identification_status"],"abstain")
        r["candidate_list_exhaustive"]=True
        with self.assertRaises(t.ReconcileError):t.reconcile(r,self.ledger)

    def test_rank_independence_and_closed_set_logits_rejected(self):
        with self.assertRaises(t.ReconcileError):
            t.reconcile(request(observations=[obs(5,group="same"),obs(3,group="same")]),self.ledger)
        r=request();r["candidates"][0]["raw_logit"]=12
        with self.assertRaises(t.ReconcileError):t.reconcile(r,self.ledger)

    def test_geography_sample_ranges_and_model_scores_are_context_only(self):
        for kind in ("geography_context","literature_sample_interval","historical_context","model_score_context"):
            o=obs(5);o["evidence_kind"]=kind
            with self.assertRaises(t.ReconcileError):
                t.reconcile(request(observations=[o]),self.ledger)
            o.update(assessment="unassessed",basis="unassessed",rank_specific_independent=False,independence_group=None)
            result=t.reconcile(request(observations=[o]),self.ledger)
            self.assertEqual(result["identification_status"],"abstain")
            self.assertEqual(result["unassessed_observations"],[o])

    def test_historical_label_not_reassigned(self):
        r=request();r["historical_references"]=[{"source_aphia_id":99,
            "source_rank":"not_explicit_in_species_crosswalk","name_in_source":"Historical alpha old","report":"TEST"}]
        x=t.reconcile(r,self.ledger)
        self.assertEqual(x["identification_status"],"abstain")
        self.assertFalse(x["historical_context"][0]["inference_eligible"])
        self.assertEqual(x["historical_context"][0]["nomenclatural_records"][0]["name_in_source"],"Historical alpha old")
        r["historical_references"][0]["source_rank"]="species"
        with self.assertRaises(t.ReconcileError):t.reconcile(r,self.ledger)

    def test_malformed_ledger_and_unaccepted_ref(self):
        r=copy.deepcopy(self.ranks);r["retrieved_on"]="2026-12-28"
        with self.assertRaises(t.ReconcileError):t.WoRMSLedger(self.species,r,"a"*64,"b"*64)
        r=copy.deepcopy(self.ranks);r["nodes_by_aphia_id"]["5"]["parent_id"]=6
        with self.assertRaises(t.ReconcileError):t.WoRMSLedger(self.species,r,"a"*64,"b"*64)
        x=request();x["candidates"][0]["accepted_name"]="Old name"
        with self.assertRaises(t.ReconcileError):t.reconcile(x,self.ledger)
        x=request();x["candidates"][0]["aphia_id"]=99
        with self.assertRaises(t.ReconcileError):t.reconcile(x,self.ledger)

    def test_cli_and_pinned_ledger(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);s=root/"s";r=root/"r";q=root/"q"
            s.write_text(json.dumps(self.species));r.write_text(json.dumps(self.ranks));q.write_text(json.dumps(request()))
            sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
            cmd=[sys.executable,"-m","finder_audit.taxonomic_reconcile","--species-ledger",str(s),
                 "--species-sha256",sha(s),"--rank-ledger",str(r),"--rank-sha256",sha(r),"--request",str(q)]
            p=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertEqual(json.loads(p.stdout)["identification_status"],"abstain")
            s.write_text(s.read_text()+" ")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)


class RealLedgerChainOnly(unittest.TestCase):
    def test_frozen_naso_chain_and_later_accepted_status_records(self):
        root=Path(__file__).resolve().parent.parent/"docs/fish-keys/knowledge"
        s=root/"taxonomy-identities.json";r=root/"taxonomy-rank-identities.json"
        a=root/"taxonomy-naso-accepted-status-supplement.json"
        sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
        ledger=t.WoRMSLedger.load(s,r,sha(s),sha(r))
        chain=ledger.chain(219671)
        self.assertEqual([n["aphia_id"] for n in chain[:4]],[219671,205230,125515,1517548])
        self.assertFalse(ledger.describe(125515)["direct_accepted_name_verified"])
        self.assertFalse(ledger.describe(1517548)["direct_accepted_name_verified"])
        self.assertEqual(sha(a),"4af69a45d61f0129a8f1948577e695a953b579d588f16ceb87477c24b2586ad0")
        with self.assertRaises(t.ReconcileError):
            ledger.add_accepted_supplement(a,"0"*64)
        ledger.add_accepted_supplement(a,sha(a))
        self.assertEqual(ledger.chain(219671),chain)
        self.assertEqual(ledger.snapshot,"2026-12-27")
        self.assertTrue(ledger.describe(125515)["direct_accepted_name_verified"])
        self.assertTrue(ledger.describe(1517548)["direct_accepted_name_verified"])
        self.assertEqual(ledger.provenance["accepted_status_supplement"]["retrieved_on"],"2026-12-30")
        self.assertFalse(ledger.provenance["accepted_status_supplement"]["parent_relationships_updated"])

if __name__=="__main__":
    unittest.main()
