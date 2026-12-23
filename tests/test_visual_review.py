import base64
import csv
import json
from io import BytesIO
from pathlib import Path
import re
import tempfile
import unittest

from PIL import Image

from finder_audit.cli import main
from finder_audit.provenance import file_sha256
from finder_audit.review import summarize_review


class VisualReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.manifest = self.root/"manifest.csv"
        rows = ["image,label,split,group,sequence,x0,y0,x1,y1"]
        for i in range(3):
            # Same flat dHash, but different file bytes.
            im = Image.new("RGB", (40,40), (i*30, 100, 80))
            exif = Image.Exif()
            exif[270] = "PRIVATE EXIF"
            im.save(self.root/f"secret-{i}.jpg", exif=exif)
            rows.append(f"secret-{i}.jpg,private-label,{'train' if i==0 else 'test'},private-group-{i},s{i},0,0,40,40")
        self.manifest.write_text("\n".join(rows)+"\n",encoding="utf-8")
        self.scan = self.root/"scan"
        main(["scan","--manifest",str(self.manifest),"--output",str(self.scan)])

    def page(self, name="visual", more=()):
        output = self.root/name
        main(["visual-review","--manifest",str(self.manifest),"--run",str(self.scan),
              "--output",str(output),"--include-images",*more])
        return output

    def payload(self, output):
        html = (output/"visual_review.html").read_text(encoding="utf-8")
        return html, json.loads(re.search(r'<script type="application/json" id="queue">(.*?)</script>',html,re.S).group(1))

    def test_private_page_bounded_and_complete_csv(self):
        original = file_sha256(self.scan/"scan.json")
        output = self.page(more=("--locale","pt-BR","--limit","1","--offset","1"))
        html, data = self.payload(output)
        self.assertIn("Candidatas 2–2 de 2",html)
        self.assertEqual(html.count('class="card"'),1)
        self.assertEqual(len(data["rows"]),2)
        self.assertNotIn("secret-",html)
        self.assertNotIn("private-group",html)
        self.assertNotIn("private-label",html)
        self.assertIn("default-src 'none'",html)
        img = re.search(r'src="data:image/jpeg;base64,([^"]+)',html).group(1)
        with Image.open(BytesIO(base64.b64decode(img))) as im:
            self.assertFalse(im.getexif())
        review = output/"roundtrip.csv"
        with review.open("w",newline="",encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(data["columns"])
            data["rows"][1][-2] = "duplicate"
            w.writerows(data["rows"])
        self.assertEqual(summarize_review(self.scan/"scan.json",review)["reviewed_count"],1)
        self.assertEqual(file_sha256(self.scan/"scan.json"),original)
        record=json.loads((output/"run.json").read_text())
        self.assertIn("visual_review.html",record["artifacts"])

    def test_resume_preserves_notes_and_escapes_script(self):
        prior = self.root/"prior.csv"
        with (self.scan/"review.csv").open(newline="",encoding="utf-8") as f:
            records = list(csv.DictReader(f))
        records[0]["decision"]="distinct"
        records[0]["notes"]='</script><script>alert("x")</script>'
        with prior.open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=records[0].keys());w.writeheader();w.writerows(records)
        html,data = self.payload(self.page(more=("--previous-review",str(prior))))
        self.assertNotIn(records[0]["notes"],html)
        self.assertEqual(data["rows"][0][-2:],["distinct",records[0]["notes"]])
        records[0]["second_sample"]="100"
        with prior.open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=records[0].keys());w.writeheader();w.writerows(records)
        with self.assertRaisesRegex(ValueError,"changed or repeated"):
            self.page("invalid",("--previous-review",str(prior)))
        self.assertFalse((self.root/"invalid/visual_review.html").exists())

    def test_changed_manifest_or_images_or_scan_refused(self):
        m = self.manifest.read_bytes()
        self.manifest.write_bytes(m+b"\n")
        with self.assertRaisesRegex(ValueError,"Manifest differs"):
            self.page("manifest-changed")
        self.manifest.write_bytes(m)
        path=self.root/"secret-0.jpg"
        original=path.read_bytes()
        path.write_bytes(original+b"\n")
        with self.assertRaisesRegex(ValueError,"Image bytes differ"):
            self.page("image-changed")
        path.write_bytes(original)
        scan=self.scan/"scan.json"
        scan.write_bytes(scan.read_bytes()+b"\n")
        with self.assertRaisesRegex(ValueError,"Scan artifact integrity"):
            self.page("scan-changed")

    def test_old_scan_and_out_of_range_refused(self):
        with self.assertRaisesRegex(ValueError,"Offset outside"):
            self.page("offset",("--offset","2"))
        rec=self.scan/"run.json"
        d=json.loads(rec.read_text())
        del d["ordered_image_sha256_digest"]
        rec.write_text(json.dumps(d))
        with self.assertRaisesRegex(ValueError,"rerun scan"):
            self.page("old")

    def test_partial_scan_warning_and_empty_page(self):
        partial=self.root/"partial"
        main(["scan","--manifest",str(self.manifest),"--output",str(partial),"--near-max-matches","1"])
        out=self.root/"partial-visual"
        main(["visual-review","--manifest",str(self.manifest),"--run",str(partial),
              "--output",str(out),"--include-images"])
        html,data=self.payload(out)
        self.assertIn("The search was incomplete.",html)
        self.assertEqual(len(data["rows"]),1)
        # Use an explicit empty queue fixture for rendering without images.
        from finder_audit.visual_review import _render, TEXT
        empty=_render(["decision","notes"],[],[],0,50,TEXT["en"],"en",True)
        self.assertIn("No candidates returned",empty)
        self.assertNotIn('class="card"',empty)
