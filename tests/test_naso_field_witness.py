"""Private-free synthetic graph and witness tests, no actual API access."""
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from finder_audit.naso_manifest import NASO
from finder_audit.naso_field_witness import (
    LABELS, build_proxy_graph, evaluate_assignment, search_banks, audit_witness,
    private_candidate_rows, write_private_candidate_manifest, validate_private_paths,
    load_local_snapshot, _verify_search_objective, _compare_witness,
    EXPECTED_WITNESS, EXPECTED_RESTARTS, fetch_public_snapshot,
)


def photo(i,license="cc-by"):
    return {"id":i,"license_code":license,"attribution":"PRIVATE_SYNTHETIC_ATTRIBUTION",
            "url":f"https://example.invalid/{i}/PRIVATE_SYNTHETIC_URL"}


def obs(i,user,day,loc,sp="Naso lituratus",photos=None):
    return {"id":i,"taxon":{"id":42,"name":sp,"rank":"species"},"community_taxon_id":42,
            "quality_grade":"research","captive":False,"num_identification_disagreements":0,
            "identification_disagreements_count":0,"user":{"id":user},"observed_on":day,
            "obscured":False,"geoprivacy":"open","taxon_geoprivacy":"open",
            "geojson":{"type":"Point","coordinates":loc},"public_positional_accuracy":100,
            "photos":[photo(900000+i)] if photos is None else photos}


def snapshot(rows):
    return {"schema_version":1,"worms":[{"AphiaID":i,"scientificname":name,"status":"accepted"}
                                        for i,name in NASO.items()],
            "pages":[{"total_results":len(rows),"results":rows}]}


def graph_fixture():
    return build_proxy_graph(snapshot([
        obs(1,70001,"2023-01-01",[0.11,0.11],LABELS[0]),
        obs(2,70001,"2023-01-02",[2.11,2.11],LABELS[1]),
        obs(3,70002,"2023-01-01",[0.11,0.11],LABELS[4]),
        obs(4,70003,"2023-01-01",[2.11,2.11],LABELS[2]),
        obs(5,70004,"2026-01-01",[4.11,4.11],LABELS[3]),
        obs(6,70004,"2023-01-01",[4.11,4.11],LABELS[3]),
    ]))


def assignment_fixture(g):
    return [{70001:0,70002:0,70003:1,70004:10}[v] if k=="u"
            else {720:0,728:1,736:10}[v[0]] for k,v in g.nodes]


class NasoFieldWitnessTests(unittest.TestCase):
    def test_original_filter_order_and_representative(self):
        rows=[
            obs(1,70001,"2026-01-01",[0.11,0.11],photos=[photo(80),photo(71)]),
            obs(2,70001,"2026-01-01",[0.11,0.11],photos=[photo(75)]),
            obs(3,70002,"2026-01-02",[2.11,2.11],photos=[photo(80)]),
            obs(4,70003,"2026-01-03",[3.11,3.11],photos=[photo(99)]),
            obs(5,70004,"2026-01-04",[4.11,4.11],LABELS[4],photos=[photo(99)]),
            obs(6,70005,"2026-01-05",[5.11,5.11],photos=[photo(101,"cc-by-nc")]),
            obs(7,70006,"2026-01-06",[6.11,6.11],photos=[photo(102)]),
            obs(8,70007,"2026-01-07",[7.11,7.11],photos=[photo(102)]),
        ]
        rows[6]["obscured"]=True # historic reservation precedes geography filter
        g=build_proxy_graph(snapshot(rows))
        self.assertFalse(g.integrity_errors)
        self.assertEqual(g.observed["capture_proxies"],1)
        self.assertEqual(g.observed["geographic_observations"],2)
        self.assertEqual(g.observed["conflicting_photo_ids"],1)
        self.assertEqual(g.filtering_counts["cross_label_photo_collision"],2)
        self.assertEqual(g.filtering_counts["same_photo_reused"],2)
        self.assertEqual(g.filtering_counts["proxy_repeat_removed"],1)
        self.assertEqual(next(iter(g.representatives.values()))["photo_id"],71)

    def test_drift_stops_search_without_network_and_no_private_values(self):
        s=snapshot([obs(1,70001,"2026-01-01",[12.123456,34.123456])])
        with patch("finder_audit.naso_field_witness.search_banks",side_effect=AssertionError("unexpected search")), \
             patch("finder_audit.naso_field_witness.urllib.request.urlopen",side_effect=AssertionError("unexpected network")):
            report,_,a=audit_witness(s)
        self.assertIsNone(a)
        self.assertFalse(report["matches_known_snapshot_invariants"])
        self.assertFalse(report["search_performed"])
        self.assertFalse(report["original_raw_snapshot_identity_verified"])
        self.assertFalse(report["private_candidate_export_eligible"])
        text=json.dumps(report)
        for value in ("70001","12.123456","PRIVATE_SYNTHETIC"):
            self.assertNotIn(value,text)

    def test_invalid_snapshot_blocks_even_explicit_drift(self):
        s=snapshot([obs(2,70001,"2026-01-01",[0,0]),obs(1,70002,"2026-01-01",[1,1])])
        s["pages"][0]["total_results"]=3;s["worms"][0]["AphiaID"]=999
        with patch("finder_audit.naso_field_witness.search_banks",side_effect=AssertionError("unexpected search")):
            report,_,a=audit_witness(s,allow_snapshot_drift=True)
        self.assertIsNone(a)
        self.assertFalse(report["snapshot_integrity_ok"])
        self.assertIn("observation_ids_not_strictly_increasing",report["snapshot_integrity_errors"])
        self.assertIn("inconsistent_or_incomplete_total",report["snapshot_integrity_errors"])
        self.assertFalse(report["pagination"]["accepted_taxonomy_matches_snapshot"])

    def test_graph_cut_within_split_and_exclude_control_train_and_cutoff(self):
        g=graph_fixture();a=assignment_fixture(g)
        r=evaluate_assignment(g,a)
        self.assertEqual(g.observed["initial_components"],2)
        self.assertEqual(r["retained"],5)
        self.assertEqual(r["cut"],1) # intra-split bank bridge
        self.assertEqual(r["retained_components"],3)
        self.assertEqual(r["category_split_support"][LABELS[4]][0],[1,1,1,1])
        self.assertFalse(any(r["cross_split_overlap_counts"].values()))
        self.assertEqual(r["test_post_backbone_cutoff_support"]["per_category"][LABELS[3]]["capture_proxies"],1)
        self.assertEqual(r["category_split_support"][LABELS[3]][2][0],2)
        c=evaluate_assignment(g,a,exclude_train_controls=True)
        self.assertEqual(c["retained"],4)
        self.assertEqual(c["control_assigned_train_excluded"],1)
        self.assertEqual(c["category_split_support"][LABELS[4]][0],[0,0,0,0])
        self.assertFalse(c["all_proxy_support_checks_pass"])

    def test_deterministic_synthetic_search_independent_objective_check(self):
        g=graph_fixture();kwargs=dict(iterations=350,restarts=2,seed=20261230,scopes=(6,5,4))
        r,a,attempts=search_banks(g,**kwargs)
        self.assertEqual((r,a,attempts),search_banks(g,**kwargs))
        self.assertIsNotNone(a)
        w=evaluate_assignment(g,a)
        self.assertTrue(_verify_search_objective(g,a,r,w)["search_objective_matches"])
        self.assertFalse(_verify_search_objective(g,a,dict(r,best_penalty=r["best_penalty"]+1),w)["search_objective_matches"])

    def test_comparison_requires_exact_aggregate_cells_restarts(self):
        w={"retained":1085,"cut":107,"category_split_support":{
            k:[list(cell) for cell in v] for k,v in EXPECTED_WITNESS["category_split_support"].items()}}
        r={"scope":6,"best_penalty":0,"best_retention":1085}
        self.assertTrue(_compare_witness(r,w,EXPECTED_RESTARTS))
        w["category_split_support"][LABELS[0]][0][1]+=1
        self.assertFalse(_compare_witness(r,w,EXPECTED_RESTARTS))

    def test_private_rows_pending_controls_never_train_and_no_raw_identity(self):
        g=graph_fixture();a=assignment_fixture(g)
        rows=list(private_candidate_rows(g,a,b"k"*32))
        self.assertEqual(len(rows),6)
        controls=[r for r in rows if r["exclusion_reason"]=="control_assigned_train"]
        self.assertEqual(len(controls),1)
        self.assertEqual(controls[0]["witness_split"],"train")
        self.assertEqual(controls[0]["proposed_split"],"")
        self.assertEqual(controls[0]["metadata_species_label"],LABELS[4])
        self.assertEqual(sum(r["exclusion_reason"]=="group_bridge_conflict" for r in rows),1)
        for r in rows:
            self.assertRegex(r["observer_proxy_group"],r"^[0-9a-f]{64}$")
            self.assertRegex(r["site_cell_proxy_group"],r"^[0-9a-f]{64}$")
            self.assertFalse(r["model_eligible"])
            self.assertEqual(r["rights_review"],"pending")
            self.assertIn("PRIVATE_SYNTHETIC_URL",r["photo_url"])
            self.assertEqual(r["photo_attribution"],"PRIVATE_SYNTHETIC_ATTRIBUTION")
            for key in ("observed_on","observer_id","geojson","observation_id"):
                self.assertNotIn(key,r)
        self.assertEqual(rows,list(private_candidate_rows(g,a,b"k"*32)))
        self.assertNotEqual(rows[0]["observer_proxy_group"],next(private_candidate_rows(g,a,b"j"*32))["observer_proxy_group"])

    def test_private_community_label_provenance_without_claiming_specialist(self):
        # The first eligible occurrence still represents its capture proxy. Later
        # stronger community counts must not upgrade that selected source.
        raw=[obs(101+i,70001+i,"2026-01-01",[i+0.1,i+0.1]) for i in range(7)]
        for row,value in zip(raw,(0,1,2,5,None,-1,True)):
            if value is not None:
                row["num_identification_agreements"]=value
        repeated=obs(108,70001,"2026-01-01",[0.1,0.1])
        repeated["num_identification_agreements"]=99
        raw.append(repeated)
        g=build_proxy_graph(snapshot(raw))
        self.assertEqual(g.observed["capture_proxies"],7)
        rows=list(private_candidate_rows(g,[0]*len(g.nodes),b"k"*32))
        by_url={v["source_observation_url"]:v for v in rows}
        expected=[(0,"below_two"),(1,"below_two"),(2,"at_least_two_reported"),
                  (5,"at_least_two_reported"),(None,"unknown"),(None,"unknown"),(None,"unknown")]
        for i,(count,flag) in enumerate(expected):
            row=by_url[f"https://www.inaturalist.org/observations/{101+i}"]
            self.assertEqual(row["num_identification_agreements"],count)
            self.assertEqual(row["community_agreement_review_flag"],flag)
            self.assertEqual(row["community_agreement_below_two_or_unknown"],flag!="at_least_two_reported")
            self.assertTrue(row["community_taxon_matches"])
            self.assertEqual(row["identification_disagreements"],0)
            self.assertEqual(row["label_provenance"],"community_consensus_metadata_not_specialist")
            self.assertEqual(row["label_review"],"pending")
            self.assertFalse(row["model_eligible"])
            for key in ("user","observer_id","community_taxon_id","observation_id","geojson","observed_on"):
                self.assertNotIn(key,row)
        self.assertNotIn("https://www.inaturalist.org/observations/108",by_url)

    def test_community_agreement_metadata_does_not_change_graph_or_public_output(self):
        raw=[obs(901,70001,"2026-01-01",[0.11,0.11]),obs(902,70002,"2026-01-02",[2.11,2.11])]
        before=build_proxy_graph(snapshot(raw))
        raw[0]["num_identification_agreements"]=123456
        raw[1]["num_identification_agreements"]="PRIVATE_INVALID_AGREEMENT"
        after=build_proxy_graph(snapshot(raw))
        for key in ("proxies","nodes","edges","weights","observed","filtering_counts"):
            self.assertEqual(getattr(before,key),getattr(after,key))
        report,_,_=audit_witness(snapshot(raw))
        public=json.dumps(report)
        for prohibited in ("source_observation_url","num_identification_agreements",
                           "community_taxon_matches","identification_disagreements",
                           "community_agreement_review_flag","123456","PRIVATE_INVALID_AGREEMENT",
                           "https://www.inaturalist.org/observations/901"):
            self.assertNotIn(prohibited,public)

    @unittest.skipUnless(os.name=="posix","Private export POSIX only")
    def test_private_file_modes_reuse_key_no_overwrite(self):
        g=graph_fixture();a=assignment_fixture(g)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);key=p/"key";manifest=p/"manifest.jsonl";aggregate=p/"aggregate"
            write_private_candidate_manifest(g,a,manifest,key,aggregate)
            self.assertEqual(stat.S_IMODE(key.stat().st_mode),0o600)
            self.assertEqual(stat.S_IMODE(manifest.stat().st_mode),0o600)
            self.assertEqual(len(key.read_bytes()),32)
            content=manifest.read_bytes()
            with self.assertRaisesRegex(ValueError,"must be new"):
                write_private_candidate_manifest(g,a,manifest,key,aggregate)
            self.assertEqual(manifest.read_bytes(),content)
            other=p/"other.jsonl"
            write_private_candidate_manifest(g,a,other,key,aggregate)
            self.assertEqual(other.read_bytes(),content)
            key.chmod(0o644)
            with self.assertRaisesRegex(ValueError,"owner-only"):
                validate_private_paths(p/"third.jsonl",key,aggregate)
            world=p/"world";world.mkdir();world.chmod(0o755)
            with self.assertRaisesRegex(ValueError,"owner-only"):
                validate_private_paths(world/"manifest",p/"newkey",aggregate)

    def test_public_fetch_only_metadata_mock(self):
        s=snapshot([obs(1,70001,"2026-01-01",[0,0])])
        with patch("finder_audit.naso_field_witness._get_public_json",side_effect=[s["worms"],s["pages"][0]]) as get:
            r=fetch_public_snapshot()
        self.assertEqual(r,s)
        self.assertEqual(get.call_count,2)
        self.assertIn("marinespecies.org",get.call_args_list[0].args[0])
        self.assertTrue(get.call_args_list[1].args[0].endswith("&page=1"))

    def test_invalid_local_json_no_private_value_echo(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"private.json"
            for value in ('{"PRIVATE_KEY":1,"PRIVATE_KEY":2}','{"a":NaN}','PRIVATE_TEXT'):
                p.write_text(value)
                with self.assertRaisesRegex(ValueError,"Invalid private metadata snapshot"):
                    load_local_snapshot(p)

    def test_cli_local_drift_aggregate_only_and_no_key_generated(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);metadata=p/"PRIVATE_SNAPSHOT.json"
            metadata.write_text(json.dumps(snapshot([obs(1,70001,"2026-01-01",[0.123456,1.23456])])))
            out=p/"aggregate";private=p/"PRIVATE_CANDIDATES.jsonl";key=p/"PRIVATE_KEY"
            cmd=[sys.executable,"-m","finder_audit","naso-field-witness","--metadata",str(metadata),"--output",str(out)]
            if os.name=="posix":cmd+=["--private-manifest",str(private),"--hmac-key",str(key)]
            src=str(Path(__file__).resolve().parents[1]/"src")
            completed=subprocess.run(cmd,cwd=p,env=dict(os.environ,PYTHONPATH=src),check=True,capture_output=True,text=True)
            report=(out/"naso_field_witness.json").read_text();run=(out/"run.json").read_text()
            self.assertFalse(json.loads(report)["private_manifest_written"])
            self.assertIn("naso_field_witness.json",json.loads(run)["artifacts"])
            self.assertFalse(private.exists());self.assertFalse(key.exists())
            combined=report+run+completed.stdout+completed.stderr
            for v in ("PRIVATE_","70001","0.123456","1.23456",str(p)):
                self.assertNotIn(v,combined)


if __name__=="__main__":unittest.main()
