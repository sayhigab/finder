import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from PIL import Image

from finder_audit.position_audit import (audit_position, load_position_manifest, placements,
                                        translated_canvas)
from finder_audit.cli import main


class PositionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.manifest = self.root / "manifest.csv"

    def write_manifest(self, rows):
        with self.manifest.open("w",encoding="utf-8",newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["image","label","split","group","sequence"])
            writer.writerows(rows)
        return load_position_manifest(self.manifest)

    def dataset(self):
        rows = []
        for i, (label, group, event, split) in enumerate((
            ("a","one","train","train"),("a","one","same","test"),
            ("a","one","same","test"),("b","two","same","test"),
        )):
            Image.new("RGB",(6,4),(255,0,0) if label=="a" else (0,0,255)).save(self.root/f"{i}.png")
            rows.append((f"{i}.png",label,split,group,event))
        return self.write_manifest(rows)

    def run_audit(self, samples, predictor, **kwargs):
        return audit_position(samples,predictor,**({"canvas_size":(10,8),"shift":(2,2),"fill":127} | kwargs))

    def test_identical_content_and_padding_all_directions(self):
        content=Image.new("RGB",(3,5))
        content.putdata([(i*13,10,255-i) for i in range(15)])
        origins=placements(content.size,(9,11),(3,3))
        self.assertEqual(origins,{"center":(3,3),"left":(0,3),"right":(6,3),"up":(3,0),"down":(3,6)})
        for x,y in origins.values():
            result=translated_canvas(content,(9,11),(x,y),127)
            self.assertEqual(result.crop((x,y,x+3,y+5)).tobytes(),content.tobytes())
            for j in range(11):
                for i in range(9):
                    if not (x<=i<x+3 and y<=j<y+5):
                        self.assertEqual(result.getpixel((i,j)),(127,127,127))

    def test_invariant_predictor_and_event_support(self):
        def invariant(im):
            a=any(pixel==(255,0,0) for _,pixel in im.getcolors(maxcolors=80))
            return ("a",.9,{"a":.9,"b":.1}) if a else ("b",.8,{"a":.2,"b":.8})
        result=self.run_audit(self.dataset(),invariant)
        self.assertEqual((result["test_frames"],result["test_events"],result["inferences"]),(3,2,18))
        scopes=result["metrics_by_scope"]
        self.assertEqual(scopes["test_known_groups"]["events"],1)
        self.assertEqual(scopes["test_new_groups"]["events"],1)
        for v in scopes["all_test"]["variants"].values():
            self.assertEqual(v["event_accuracy"],1)
            self.assertEqual(v["prediction_change_rate"],0)
            self.assertEqual(v["mean_absolute_true_score_difference"],0)
        self.assertEqual(result["repeat_center_max_probability_difference"],0)

    def test_position_sensitive_control_different_support_not_frame_weighted(self):
        # Center and all but right retain foreground at (2,3). Right does not.
        def sensitive(im):
            left=im.getpixel((2,3))!=(127,127,127)
            return ("a",.8,{"a":.8,"b":.2}) if left else ("b",.8,{"a":.2,"b":.8})
        result=self.run_audit(self.dataset(),sensitive)
        right=result["metrics_by_scope"]["all_test"]["variants"]["right"]
        self.assertEqual(right["prediction_change_rate"],1)
        self.assertEqual(right["event_accuracy"],.5)
        self.assertAlmostEqual(right["mean_true_score_difference"],0)
        self.assertAlmostEqual(right["mean_absolute_true_score_difference"],.6)
        self.assertEqual(result["metrics_by_scope"]["test_known_groups"]["variants"]["right"]["event_accuracy"],0)

    def test_preflight_bounds_and_budget_no_calls(self):
        samples=self.dataset(); predict=Mock()
        for kwargs in ({"canvas_size":(9,8)},{"shift":(0,1)},{"fill":256},{"max_inferences":17},
                       {"canvas_size":(100000,100000)}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):
                self.run_audit(samples,predict,**kwargs)
        predict.assert_not_called()
        Image.new("RGBA",(6,4)).save(samples[-1].path)
        with self.assertRaisesRegex(ValueError,"without alpha"):
            self.run_audit(samples,predict)
        predict.assert_not_called()

    def test_reject_partial_or_inconsistent_predictions(self):
        samples=self.dataset()
        for prediction in (("a",.6),("a",.6,{"a":.6,"c":.4})):
            with self.assertRaises(ValueError):
                self.run_audit(samples,lambda _:prediction)
        calls=0
        def drift(_):
            nonlocal calls
            calls+=1
            return ("a",.8,{"a":.8,"b":.2}) if calls!=6 else ("a",.7,{"a":.7,"b":.3})
        with self.assertRaisesRegex(ValueError,"Repeated center control"):
            self.run_audit(samples,drift)
        counter=0
        def changed(_):
            nonlocal counter
            counter+=1
            return ("a",.8,{"a":.8,"b":.2}) if counter==1 else ("a",.8,{"a":.8,"c":.2})
        with self.assertRaisesRegex(ValueError,"Class set changed"):
            self.run_audit(samples,changed)

    def test_manifest_rejects_conflicting_event_or_duplicate_file(self):
        samples=self.dataset()
        with self.assertRaisesRegex(ValueError,"conflicting"):
            self.write_manifest([("0.png","a","train","g","x"),("1.png","a","test","g","x")])
        with self.assertRaisesRegex(ValueError,"unique local"):
            self.write_manifest([("0.png","a","test","g","x"),("0.png","a","test","g","x")])
        with self.assertRaisesRegex(ValueError,"unique local"):
            self.write_manifest([(str(samples[0].path),"a","test","g","x")])

    def test_cli_aggregate_private_and_render(self):
        self.dataset()
        output=self.root/"position"
        class Predictor:
            @staticmethod
            def predict(_):
                return ("a",.6,{"a":.6,"b":.4})
        args=["position-audit","--manifest",str(self.manifest),"--predictor","toy:predict",
              "--canvas","10","8","--shift","2","2","--fill","127","--output",str(output),
              "--report-locale","pt-BR"]
        with patch("importlib.import_module",return_value=Predictor):
            main(args)
        report=(output/"position_audit.json").read_text()
        html=(output/"report.html").read_text()
        self.assertIn("Auditoria controlada de posição",html)
        self.assertNotIn("0.png",report)
        self.assertNotIn('"same"',report)
        self.assertNotIn('"one"',report)
        record=json.loads((output/"run.json").read_text())
        self.assertEqual(record["status"],"FINISHED")
        self.assertIn("position_audit.json",record["artifacts"])
        self.assertTrue(record["ordered_image_sha256_digest"])
        main(["render-metadata-report","--run",str(output),"--output",str(self.root/"render")])
        self.assertIn("Controlled position audit",(self.root/"render/report.html").read_text())

    def test_cli_detects_source_mutation(self):
        samples=self.dataset()
        output=self.root/"position"
        class Predictor:
            @staticmethod
            def predict(_):
                Image.new("RGB",(6,4),color="white").save(samples[0].path)
                return ("a",.6,{"a":.6,"b":.4})
        with patch("importlib.import_module",return_value=Predictor),self.assertRaisesRegex(ValueError,"changed during scan"):
            main(["position-audit","--manifest",str(self.manifest),"--predictor","toy:predict",
                  "--canvas","10","8","--shift","2","2","--fill","127","--output",str(output)])
        self.assertFalse((output/"position_audit.json").exists())
        self.assertEqual(json.loads((output/"run.json").read_text())["status"],"FAILED")


if __name__=="__main__":
    unittest.main()
