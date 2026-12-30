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
         "name_source":f"https://www.marinespecies.org/rest/AphiaRecordByAphiaID/{i}"}
    if species:
        return dict(row,aphia_id_in_source=i,status="accepted",report="TEST",source=f"https://www.marinespecies.org/rest/AphiaClassificationByAphiaID/{i}")
    return dict(row,source_aphia_id=i,source_rank=rank,accepted_rank=rank,nomenclatural_status="accepted",
                reports=["TEST"],lineage_source=f"https://www.marinespecies.org/rest/AphiaClassificationByAphiaID/{i}",inference_eligible=False)
def ledgers():
    common={"schema_version":"1.0","retrieved_on":"2026-12-27",
            "citation":t._ledger_citation("2026-12-27"),
            "nodes_by_aphia_id":{str(i):{"rank":r,"name":n,"parent_id":p} for i,(r,n,p) in NODES.items()}}
    s=copy.deepcopy(common)
    s["authority"]=t.SPECIES_LEDGER_AUTHORITY
    s["species_mappings"]=[record(i,True) for i in (7,8,9,11)]
    historical=dict(record(7,True),name_in_source="Historical alpha old",aphia_id_in_source=99,status="historical_combination",
                    name_source="https://www.marinespecies.org/rest/AphiaRecordByAphiaID/99")
    s["species_mappings"].append(historical)
    r=copy.deepcopy(common)
    r["authority"]=t.RANK_LEDGER_AUTHORITY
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

    def test_authority_labels_and_citations_fail_closed(self):
        variants = (
            ("authority", "Catalog of Fishes merged with World Register of Marine Species (WoRMS)"),
            ("authority", "World Register of Marine Species (WoRMS) unofficial mirror"),
            ("authority", t.SPECIES_LEDGER_AUTHORITY),
            ("citation", "A non-WoRMS authority"),
            ("citation", t._ledger_citation("2026-12-28")),
        )
        for field,value in variants:
            with self.subTest(field=field,value=value):
                r=copy.deepcopy(self.ranks);r[field]=value
                with self.assertRaises(t.ReconcileError):
                    t.WoRMSLedger(self.species,r,"a"*64,"b"*64)
        s=copy.deepcopy(self.species);r=copy.deepcopy(self.ranks)
        s["citation"]=r["citation"]=t._ledger_citation("2026-12-28")
        with self.assertRaises(t.ReconcileError):
            t.WoRMSLedger(s,r,"a"*64,"b"*64)

    def test_worms_reference_paths_and_ids_fail_closed(self):
        base="https://www.marinespecies.org/rest/"
        bad_name=(
            "https://example.invalid/rest/AphiaRecordByAphiaID/2",
            "https://www.marinespecies.org.example.invalid/rest/AphiaRecordByAphiaID/2",
            "https://wrong@www.marinespecies.org/rest/AphiaRecordByAphiaID/2",
            base+"AphiaRecordByAphiaID/3",
            base+"AphiaRecordByAphiaID/2?other=true",
            base+"AphiaRecordsByNames?scientificnames%5B%5D=&like=false&marine_only=false",
            base+"AphiaRecordsByNames?scientificnames%5B%5D=Test&like=true&marine_only=false",
            base+"AphiaRecordsByName/%2Fwrong?like=false&marine_only=true",
            base+"AphiaRecordsByName/Test?like=false&marine_only=true&redirect=wrong",
            base+"otherEndpoint?like=false&marine_only=false",
        )
        bad_lineage=(
            "https://example.invalid/rest/AphiaClassificationByAphiaID/2",
            base+"AphiaClassificationByAphiaID/3",
            base+"AphiaClassificationByAphiaID/2?other=true",
            base+"AphiaRecordByAphiaID/2",
        )
        for field,values in (("name_source",bad_name),("lineage_source",bad_lineage)):
            for value in values:
                with self.subTest(field=field,value=value):
                    r=copy.deepcopy(self.ranks);r["rank_mappings"][0][field]=value
                    with self.assertRaises(t.ReconcileError):
                        t.WoRMSLedger(self.species,r,"a"*64,"b"*64)

    def test_worms_accepted_name_query_forms(self):
        base="https://www.marinespecies.org/rest/"
        # Source name may differ from the accepted name; exact lineage ID is
        # still enforced. These are fictional query values, not live lookups.
        for url in (
                base+"AphiaRecordsByName/Original%20name?like=false&marine_only=true",
                base+"AphiaRecordsByName/Original%20name?like=false&marine_only=false",
                base+"AphiaRecordsByNames?scientificnames%5B%5D=Original+name&scientificnames%5B%5D=Other&like=false&marine_only=false"):
            with self.subTest(url=url):
                r=copy.deepcopy(self.ranks);r["rank_mappings"][0]["name_source"]=url
                t.WoRMSLedger(self.species,r,"a"*64,"b"*64)

    def test_supplement_authority_date_citation_and_source(self):
        q={"schema":"finder-worms-direct-accepted-supplement-v1","authority":"WoRMS",
           "retrieved_on":"2026-12-30","lineage_snapshot":"2026-12-27",
           "citation":"WoRMS Editorial Board (2026), World Register of Marine Species, VLIZ, DOI 10.14284/170. Synthetic queries on 2026-12-30 with frozen 2026-12-27 lineage only.",
           "records":[dict(ref(3),status="accepted",valid_aphia_id=3,
                           source="https://www.marinespecies.org/rest/AphiaRecordByAphiaID/3",
                           parent_relationship_revalidated=False)]}
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"supplement"
            for field,value in (("authority","WoRMS + CAS"),
                                ("retrieved_on","2026-12-31"),
                                ("lineage_snapshot","2026-12-28"),
                                ("citation","Unknown authority"),
                                ("source","https://example.invalid/rest/AphiaRecordByAphiaID/3"),
                                ("source","https://www.marinespecies.org/rest/AphiaRecordByAphiaID/4")):
                with self.subTest(field=field,value=value):
                    bad=copy.deepcopy(q)
                    if field=="source":
                        bad["records"][0][field]=value
                    else:
                        bad[field]=value
                    p.write_text(json.dumps(bad))
                    with self.assertRaises(t.ReconcileError):
                        self.ledger.add_accepted_supplement(p,hashlib.sha256(p.read_bytes()).hexdigest())
                    self.assertNotIn("accepted_status_supplement",self.ledger.provenance)
                    self.assertEqual(self.ledger.accepted_supplement.get(3,[]),[])
            p.write_text(json.dumps(q))
            self.ledger.add_accepted_supplement(p,hashlib.sha256(p.read_bytes()).hexdigest())
            self.assertEqual(self.ledger.provenance["accepted_status_supplement"]["retrieved_on"],"2026-12-30")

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
            bad=copy.deepcopy(self.species);bad["authority"]="PRIVATE_TEST_MARKER World Register of Marine Species (WoRMS)"
            s.write_text(json.dumps(bad))
            cmd[cmd.index("--species-sha256")+1]=sha(s)
            p=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(p.returncode,2)
            self.assertEqual(p.stdout,"")
            self.assertNotIn("PRIVATE_TEST_MARKER",p.stderr)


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
