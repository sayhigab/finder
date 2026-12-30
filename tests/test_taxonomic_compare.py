"""Synthetic manual comparison fixtures, plus public documentary query only."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from finder_audit import taxonomic_compare as compare
from finder_audit import taxonomic_context as context
import test_taxonomic_context as fixture


def observation(**updates):
    result = {
        "schema": compare.REQUEST_SCHEMA, "accepted_aphia_id": 10,
        "character_id": "body_depth", "unit": "percent_SL",
        "modality": "calibrated_lateral", "state": "observed", "value": 15,
        "examination_confirmed": True, "measurement_method": "Synthetic caliper measurement",
        "denominator": "SL", "conditions": None,
    }
    result.update(updates)
    return result


def digest_knowledge(path):
    """Independent canonical receipt of the same local public files."""
    sha = hashlib.sha256()
    for file in sorted(path.glob("*.jsonl"), key=lambda p:p.name):
        sha.update(file.name.encode("ascii") + b"\0" + hashlib.sha256(file.read_bytes()).digest())
    return sha.hexdigest()


class ComparatorTests(unittest.TestCase):
    def setUp(self):
        self.f = fixture.ContextTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)

    def compare(self, obs=None, **kwargs):
        pin = kwargs.pop("corpus_sha256", digest_knowledge(self.f.knowledge))
        ledger = kwargs.pop("ledger_sha256", self.f.digest)
        return compare.compare(self.f.knowledge, self.f.ledger, ledger, pin,
                               observation() if obs is None else obs, **kwargs)

    def relations(self, obs=None, **kwargs):
        return [r["comparison"]["relation"] for r in self.compare(obs,**kwargs)["records"]]

    def test_numeric_interval_inclusive_and_operators_exact(self):
        interval = fixture.fact()
        equals = fixture.fact(operator="equals",value=10)
        gte = fixture.fact(operator="gte",value=10)
        lt = fixture.fact(operator="lt",value=10)
        for fact in (equals,gte,lt):
            fact.pop("min");fact.pop("max")
        self.f.write("KEY-1-data.jsonl",interval,equals,gte,lt)
        for value,wanted in (
            (10,("within","within","within","outside")),
            (20,("within","outside","within","outside")),
            (9,("outside","outside","outside","within")),
            (21,("outside","outside","within","outside")),
        ):
            self.assertEqual(self.relations(observation(value=value)),
                             [v+"_documented_value" for v in wanted])
        out = self.compare()
        self.assertEqual(out["records"][0]["fact"],interval)
        self.assertFalse(out["subject_identity_verified"])
        self.assertFalse(out["scientific_validation"])
        self.assertTrue(out["documentary_only"])
        self.assertFalse(out["taxonomic_inference_performed"])
        self.assertFalse(out["records"][0]["comparison"]["source_scope_equivalence_verified"])

    def test_exact_keys_modalities_units_and_no_assumed_conversion(self):
        self.f.write("KEY-1-data.jsonl",fixture.fact(),fixture.fact(unit="percent_HL"),
                     fixture.fact(character_id="body_depth_extra"),fixture.fact(observation="lateral"))
        self.assertEqual(self.relations(),["within_documented_value","not_comparable"])
        for change in ({"denominator":"HL"},{"denominator":None},
                       {"measurement_method":None},{"unit":"mm","denominator":None}):
            self.assertTrue(all(r=="not_comparable" for r in self.relations(observation(**change))))
        self.assertEqual(self.relations(observation(character_id="BODY_DEPTH")),[])
        self.assertEqual(self.relations(observation(modality="macro_lateral")),[])

    def test_literal_categorical_exact_not_semantic(self):
        fact = fixture.fact(unit="categorical",observation="lateral",operator="equals",value="castanho claro")
        fact.pop("min");fact.pop("max")
        self.f.write("KEY-1-data.jsonl",fact)
        kw={"unit":"categorical","modality":"lateral","denominator":None,"measurement_method":None}
        self.assertEqual(self.relations(observation(value="castanho claro",**kw)),["within_documented_value"])
        for value in ("Castanho claro"," castanho claro","marrom claro"):
            self.assertEqual(self.relations(observation(value=value,**kw)),["outside_documented_value"])
        self.assertEqual(self.relations(observation(value="castanho claro",**{**kw,"denominator":"SL"})),["not_comparable"])

    def test_nonvalue_states_never_equated_with_absence_or_zero(self):
        fact = fixture.fact(unit="count",operator="equals",value=0)
        fact.pop("min");fact.pop("max")
        self.f.write("KEY-1-data.jsonl",fact)
        for state in ("not_observable","indeterminate","confirmed_absent"):
            self.assertEqual(self.relations(observation(unit="count",denominator=None,state=state,value=None)),
                             ["not_comparable"])
            with self.assertRaises(compare.ComparisonError):
                self.compare(observation(unit="count",denominator=None,state=state,value=0))
        with self.assertRaises(compare.ComparisonError):
            self.compare(observation(unit="count",denominator=None,state="confirmed_absent",value=None,
                                     examination_confirmed=False))
        self.assertEqual(self.relations(observation(unit="count",denominator=None,value=0)),["within_documented_value"])

    def test_scale_rows_preserve_documented_half_row_increments(self):
        self.f.write("KEY-1-data.jsonl", fixture.fact(unit="scale_rows",min=7.5,max=8))
        self.assertEqual(self.relations(observation(unit="scale_rows",denominator=None,value=7.5)),
                         ["within_documented_value"])
        self.assertEqual(self.relations(observation(unit="scale_rows",denominator=None,value=8.5)),
                         ["outside_documented_value"])
        with self.assertRaises(compare.ComparisonError):
            self.compare(observation(unit="scale_rows",denominator=None,value=7.25))
        self.f.write("KEY-1-data.jsonl", fixture.fact(unit="scale_rows",min=7.25,max=8))
        self.assertEqual(self.relations(observation(unit="scale_rows",denominator=None,value=7.5)),
                         ["not_comparable"])

    def test_method_and_ratio_denominator_must_be_explicit(self):
        self.f.write("KEY-1-data.jsonl",fixture.fact(unit="ratio",min=2,max=3),
                     fixture.fact(unit="ratio",min=2,max=3,denominator="body depth"),
                     fixture.fact(unit="ratio",min=2,max=3,denominator="head length"),
                     fixture.fact(unit="ratio",min=2,max=3,denominator="body depth",
                                  measurement_method="Different synthetic method"))
        obs=observation(unit="ratio",value=2.5,denominator="body depth")
        self.assertEqual(self.relations(obs),
                         ["not_comparable","within_documented_value","not_comparable","not_comparable"])
        self.assertTrue(all(x=="not_comparable" for x in self.relations({**obs,"denominator":None})))
        self.f.write("KEY-1-data.jsonl",fixture.fact(unit="count",min=2,max=3,denominator="unexpected"))
        self.assertEqual(self.relations(observation(unit="count",value=2,denominator=None)),["not_comparable"])

    def test_invalid_values_and_noncurrent_records_never_used(self):
        self.f.write("KEY-1-data.jsonl",fixture.fact(min=20,max=10),fixture.fact(min="10",max="20"),
                     fixture.fact(min=True,max=20),fixture.fact(inference_eligible=False),
                     fixture.fact(name="Old alpha"),fixture.fact(status="historical_context"),
                     fixture.fact(evidence_kind="historical_description"))
        out=self.compare()
        self.assertEqual([r["comparison"]["relation"] for r in out["records"]],["not_comparable"]*3)
        self.assertEqual(out["additional_noncurrent_records_excluded_on_page"],2)
        self.assertEqual(out["context_query_exclusions"]["explicitly_ineligible"],1)
        self.assertEqual(out["context_query_exclusions"]["identity_not_exact"],1)
        for bad in (True,float("inf"),float("nan"),-1,10**13,"15"):
            with self.assertRaises(compare.ComparisonError):
                self.compare(observation(value=bad))
        with self.assertRaises(compare.ComparisonError):
            self.compare(observation(examination_confirmed=False))
        with self.assertRaises(compare.ComparisonError):
            self.compare(observation(unit="count",denominator=None,value=1.5))

    def test_pins_pagination_and_request_schema(self):
        self.f.write("KEY-1-data.jsonl",fixture.fact(),fixture.fact(min=30,max=40))
        page=self.compare(limit=1)
        self.assertEqual(page["context_query_pagination"]["next_offset"],1)
        self.assertEqual(self.relations(limit=1,offset=1),["outside_documented_value"])
        self.assertEqual(self.relations(offset=25),[])
        for kw in ({"corpus_sha256":"0"*64},{"ledger_sha256":"0"*64},{"limit":201}):
            with self.assertRaises(ValueError):
                self.compare(**kw)
        for obs in (observation(accepted_aphia_id=99),observation(accepted_aphia_id=True),
                    observation(character_id=""),observation(modality="image"),
                    observation(score=100),observation(state="unknown")):
            with self.assertRaises(ValueError):
                self.compare(obs)

    def test_cli_bounded_and_path_free(self):
        self.f.write("KEY-1-data.jsonl",fixture.fact())
        obs=self.f.root/"PRIVATE_OBSERVATION.json"
        obs.write_text(json.dumps(observation()))
        cmd=[sys.executable,"-m","finder_audit.taxonomic_compare","--knowledge",str(self.f.knowledge),
             "--species-ledger",str(self.f.ledger),"--ledger-sha256",self.f.digest,
             "--corpus-sha256",digest_knowledge(self.f.knowledge),"--observation",str(obs)]
        p=subprocess.run(cmd,capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout)["records"][0]["comparison"]["relation"],"within_documented_value")
        self.assertEqual(json.loads(p.stdout)["observation_request_sha256"],hashlib.sha256(obs.read_bytes()).hexdigest())
        integrated=subprocess.run([sys.executable,"-m","finder_audit.cli","taxonomic-compare",*cmd[3:]],
                                  capture_output=True,text=True)
        self.assertEqual(integrated.returncode,0,integrated.stderr)
        self.assertEqual(json.loads(integrated.stdout),json.loads(p.stdout))
        for raw in ('{"state":"observed","state":"confirmed_absent"}'," "*20000):
            obs.write_text(raw)
            p=subprocess.run(cmd,capture_output=True,text=True)
            self.assertEqual(p.returncode,2)
            self.assertEqual(p.stdout,"")
            self.assertNotIn("PRIVATE_OBSERVATION",p.stderr)
            self.assertNotIn(str(self.f.root),p.stderr)


class PublicLiteratureOnly(unittest.TestCase):
    def test_naso_literal_public_fact_without_live_observation(self):
        # Pure engineering fixture: a synthetic literal against a public
        # documentary statement; not an observed fish or diagnostic result.
        root=Path(__file__).resolve().parent.parent/"docs/fish-keys/knowledge"
        ledger=root/"taxonomy-identities.json"
        obs=observation(accepted_aphia_id=219671,character_id="flank_lines",
                        modality="lateral",unit="categorical",value="verticais escuras",
                        measurement_method=None,denominator=None,
                        conditions="Synthetic engineering example, no fish observed")
        result=compare.compare(root,ledger,hashlib.sha256(ledger.read_bytes()).hexdigest(),
                               digest_knowledge(root),obs)
        self.assertTrue(any(r["comparison"]["relation"]=="within_documented_value" for r in result["records"]))
        self.assertFalse(result["scientific_validation"])
        self.assertFalse(result["subject_identity_verified"])


if __name__ == "__main__":
    unittest.main()
