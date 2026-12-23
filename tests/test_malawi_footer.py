import json
from pathlib import Path
import random
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
try:
    import malawi_footer as m
finally:
    sys.path.pop(0)


class MalawiFooterTests(unittest.TestCase):
    def test_selection_balanced_deterministic_and_animal_only(self):
        data = {"images": [], "annotations": [],
                "categories": [{"id": k, "name": v} for k, v in m.LABELS.items()]}
        for loc in range(14):
            for c in m.LABELS:
                for day in range(1, 9):
                    for frame in range(2):
                        name = f"{loc}-{c}-{day}-{frame}"
                        data["images"].append({"id": name, "file_name": name+".JPG",
                            "location": str(loc), "datetime": f"2020-01-{day:02d} 12:00:00",
                            "width": 800, "height": 600})
                        data["annotations"].append({"image_id": name, "category_id": c})
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"metadata.zip"
            def selected():
                with zipfile.ZipFile(path, "w") as z:
                    z.writestr("nkhotakota_camera_traps.json", json.dumps(data))
                with patch.object(m, "METADATA_SHA", m.file_sha256(path)):
                    return m.select(path)
            a = selected()
            self.assertEqual(len(a), 48)
            self.assertEqual(len({(r["location"], r["day"]) for r in a}), 48)
            self.assertEqual(sum(r["category"] == 5 for r in a), 24)
            random.Random(1).shuffle(data["images"])
            random.Random(2).shuffle(data["annotations"])
            self.assertEqual(a, selected())
            data["annotations"].append({"image_id": a[0]["id"], "category_id": 1})
            self.assertNotIn(a[0]["id"], {r["id"] for r in selected()})

    def test_primary_raster_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"source.jpg"
            Image.new("RGB", (800,600)).save(path)
            with Image.open(path) as im:
                kind, digest = m.inspect_primary(im, {"width":800, "height":600})
                self.assertEqual(kind, "JPEG")
                self.assertEqual(len(digest), 64)
                with self.assertRaisesRegex(ValueError, "Raster mismatch"):
                    m.inspect_primary(im, {"width":600, "height":800})
