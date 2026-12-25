import sys
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
from finder_audit.species_engine import BACKBONE_NAME,BACKBONE_SHA256,FEATURES,LABELS
from finder_audit.species_gate import GATE_SCHEMA,GATE_LABELS,SpeciesGate
from species_gate_train import retained, select_pair, support
from species_gate_selection import pick, OTHER


def payload():
    return {"schema":GATE_SCHEMA,"backbone":BACKBONE_NAME,"backbone_sha256":BACKBONE_SHA256,
            "labels":list(GATE_LABELS),"mean":[0]*FEATURES,"scale":[1]*FEATURES,
            "coef":[[0]*FEATURES for _ in GATE_LABELS],"intercept":[0,5,0],
            "status":"experimental_always_abstain","threshold":None}


class GateTests(unittest.TestCase):
    def test_numeric_gate_and_invalid_artifacts(self):
        f=np.zeros(FEATURES)
        g=SpeciesGate(payload())
        self.assertAlmostEqual(float(g.scores(f).sum()),1)
        self.assertEqual(g.describe(f)["top_group"],"known")
        for bad in ({"threshold":.9},{"status":"validated"},{"labels":list(reversed(GATE_LABELS))},
                    {"scale":[0]*FEATURES},{"coef":[[float("nan")]]}):
            with self.assertRaises(ValueError):
                SpeciesGate(dict(payload(),**bad))
        with self.assertRaises(ValueError):
            g.scores([0])

    def test_review_excludes_both_endpoints_and_train_duplicates(self):
        rows=[{"split":s,"label":LABELS[0]} for s in ("train","train","train","val","test")]
        h=[{"file_sha256":str(i),"pixel_sha256":str(i)} for i in range(5)]
        h[1]["pixel_sha256"]=h[0]["pixel_sha256"]
        d=["visible_annotated_animal_no_person"]*5
        self.assertEqual(retained(rows,d,h,[(3,4)]),([4],[2]))
        with self.assertRaises(ValueError):
            retained(rows,d,h,[(1,2)])
        with self.assertRaises(ValueError):
            retained(rows,d[:-1],h,[])

    def test_known_gate_can_reject_both_negative_types(self):
        rows=[{"label":l,"location":str(i)} for i,l in enumerate((LABELS[0],"empty","puma concolor"))]
        scores=np.array([[.99,.002,.002,.002,.002,.002]]*3)
        gate=np.array([[.01,.98,.01],[.98,.01,.01],[.01,.01,.98]])
        joint,trials=select_pair(rows,scores,gate)
        baseline,_=select_pair(rows,scores,gate,baseline=True)
        self.assertIsNone(baseline)
        self.assertEqual(joint,(.99,.95))
        self.assertTrue(any(t["passes"] for t in trials))
        self.assertIsNone(select_pair(rows,scores,np.tile(gate[0],(3,1)))[0])

    def test_independent_group_support_not_replaced_with_bursts(self):
        rows=[]
        for split in ("train","val","test"):
            for label in (*LABELS,*OTHER[split],"empty"):
                n=24 if split=="train" else 12
                rows.extend({"split":split,"label":label,"location":str(i)} for i in range(n))
        self.assertTrue(all(x["passes"] for x in support(rows,list(range(len(rows)))).values()))
        same=[dict(r,location="single") for r in rows]
        self.assertFalse(support(same,list(range(len(same))))["test"]["passes"])

    def test_event_selection_deterministic_and_cap(self):
        rows=[{"sequence":str(i//2),"image_id":str(i),"location":str(i//4)} for i in range(12)]
        a=pick(rows,100,cap=1)
        self.assertEqual(a,pick(list(reversed(rows)),100,cap=1))
        self.assertEqual(len(a),3)
        self.assertEqual(len({r["sequence"] for r in a}),3)
        self.assertEqual(len({r["location"] for r in a}),3)


class MatchedPresenceTests(unittest.TestCase):
    def test_matched_blanks_never_cross_location_or_reuse_event(self):
        from species_gate_matched import choose_blanks
        def row(i,loc,label,split="train"):
            return {"sequence":str(i),"image_id":str(i),"path":f"{i}.jpg",
                    "location":loc,"label":label,"split":split,"bbox":None}
        animals=[row(1,"known",LABELS[0]),row(2,"other","puma concolor"),
                 row(3,"mixed",LABELS[0]),row(4,"mixed","puma concolor")]
        candidates=[row(5,"known","empty"),row(6,"known","empty"),row(7,"other","empty"),
                    row(8,"mixed","empty"),row(9,"unmatched","empty"),row(10,"other","empty","val")]
        chosen=choose_blanks(candidates,animals,[candidates[0]],(2,2))
        self.assertEqual({r["image_id"] for r in chosen},{"6","7"})
        self.assertEqual({r["matched_group"] for r in chosen},{"known","other"})

    def test_pair_review_and_duplicate_endpoints(self):
        from species_presence_train import pair_rows,without_duplicates
        animals=[{"split":"train","label":LABELS[0],"sequence":"a","image_id":"a","location":"x"},
                 {"split":"train","label":LABELS[1],"sequence":"b","image_id":"b","location":"y"}]
        blanks=[{"split":"train","label":"empty","bbox":None,"sequence":i,"location":loc}
                for i,loc in (("c","x"),("d","y"))]
        decisions=["visible_empty_no_person"]*2
        pairs=pair_rows(animals,blanks,decisions)
        self.assertEqual(len(pairs),2)
        self.assertEqual(len(pair_rows(animals,blanks,["visible_empty_no_person","unclear_or_obscured"])),1)
        hs=lambda x:{"file_sha256":x,"pixel_sha256":x}
        self.assertEqual(without_duplicates(pairs,[(hs("a"),hs("b")),(hs("c"),hs("a"))]),[])
        with self.assertRaises(ValueError):
            pair_rows(animals,blanks[:1],decisions)

    def test_artifacts_bound_and_no_validated_threshold(self):
        import hashlib,json
        from finder_audit.species_gate import load_gate,load_presence
        root=Path(__file__).resolve().parents[1]/"experiments"
        for kind,loader,digest_field in (("GATE_UNMATCHED",load_gate,"gate_sha256"),("PRESENCE",load_presence,"presence_sha256")):
            path=root/f"SPECIES_ENGINE_{kind}_HEAD.json"
            result=json.loads((root/f"SPECIES_ENGINE_{kind}_METRICS.json").read_text())
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), result[digest_field])
            self.assertEqual(result["validation_predictions"],0)
            self.assertEqual(result["test_predictions"],0)
            self.assertEqual(result["automatic_identifications"],0)
            self.assertIsNone(result["threshold"])
            self.assertEqual(loader(path).describe(np.zeros(FEATURES))["status"],"experimental")
        self.assertEqual(json.loads((root/"SPECIES_ENGINE_PRESENCE_METRICS.json").read_text())["train_pairs"],22)

    def test_presence_cli_always_abstains_even_if_ranker_accepts(self):
        import contextlib,io,json
        from finder_audit.species_engine import main
        from unittest.mock import patch
        from test_species_engine import fixture
        from finder_audit.species_engine import SpeciesHead
        from finder_audit.species_gate import load_presence
        path=Path(__file__).resolve().parents[1]/"experiments"/"SPECIES_ENGINE_PRESENCE_HEAD.json"
        output=io.StringIO()
        with patch("sys.argv",["species_engine","--head","fake","--backbone","fake","--image","fake","--presence",str(path)]), \
             patch("finder_audit.species_engine.load_head",return_value=SpeciesHead(fixture())), \
             patch("finder_audit.species_engine.encoder",return_value=lambda path:np.zeros(FEATURES)), \
             contextlib.redirect_stdout(output):
            main()
        result=json.loads(output.getvalue())
        self.assertIsNone(result["scientific_name"])
        self.assertEqual(result["status"],"abstain")
        self.assertIn("presence",result)
