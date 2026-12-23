import tempfile
from pathlib import Path
import unittest
from PIL import Image
from finder_audit.core import Sample,audit
from finder_audit.report import write_report

class FixedScoreIntegrationTests(unittest.TestCase):
    def test_same_target_changes_when_prediction_flips(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            f=p/"sample.png"
            Image.new("RGB",(10,10),"white").save(f)
            def predict(im):
                is_original=im.getpixel((0,0))[0]==255
                return ("cat",.9,{"cat":.9,"dog":.1}) if is_original else ("dog",.9,{"cat":.1,"dog":.9})
            rows=[Sample(f,"cat","test","g","s",(0,0,3,3))]
            r=audit(rows,predict)
            m=r["metrics"]["all_test"]["foreground_masked"]
            self.assertAlmostEqual(m["fixed_true_class_score_drop"]["mean_drop"],.8)
            self.assertEqual(m["prediction_change_rate"],1)
            write_report({"test":r},p/"out")
            page=(p/"out/report.html").read_text()
            self.assertIn("True-class score drop (pp; n)",page)
            self.assertIn("+80.0 (n=1)",page)
