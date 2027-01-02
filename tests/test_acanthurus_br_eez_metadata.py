import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location("eez_audit",Path(__file__).parents[1]/"experiments/acanthurus_br_eez_metadata.py")
eez=importlib.util.module_from_spec(spec)
spec.loader.exec_module(eez)
try:
    from shapely.geometry import box
except ImportError:
    box=None


def fixture():
    return {"id":1,"taxon":{"name":"Acanthurus bahianus","id":1032318,"rank":"species","is_active":True},
            "community_taxon_id":1032318,"quality_grade":"research","captive":False,
            "num_identification_disagreements":0,"user":{"id":2},"observed_on":"2025-03-01",
            "photos":[{"id":10,"license_code":"cc-by","attribution":"author",
                       "hidden":False,"flags":[]}],
            "obscured":False,"geojson":{"type":"Point","coordinates":[-35,-8]},
            "positional_accuracy":100}


class TestEEZ(unittest.TestCase):
    def test_strict_photo_label(self):
        row=fixture()
        self.assertTrue(eez.projection(row,"Acanthurus bahianus",1032318)[0])
        row["photos"][0]["license_code"]="cc-by-nc"
        self.assertFalse(eez.projection(row,"Acanthurus bahianus",1032318)[0])
        row["photos"][0]["license_code"]="cc-by"
        row["num_identification_disagreements"]=1
        self.assertFalse(eez.projection(row,"Acanthurus bahianus",1032318)[0])

    @unittest.skipIf(box is None,"optional spatial diagnostic dependency")
    def test_uncertainty_and_privacy(self):
        area=box(-36,-9,-34,-7)
        row=fixture()
        self.assertEqual(eez.geography(row,area),"bounded_inside_eez")
        row["obscured"]=True
        self.assertEqual(eez.geography(row,area),"privacy_or_unknown")
        row["obscured"]=False;row["positional_accuracy"]=None
        self.assertEqual(eez.geography(row,area),"point_only_or_accuracy_unknown")
        row["positional_accuracy"]=1000;row["geojson"]["coordinates"]=[-36.001,-8]
        self.assertEqual(eez.geography(row,area),"outside_eez")
        row["geojson"]["coordinates"]=[-35.999,-8]
        self.assertEqual(eez.geography(row,area),"uncertainty_crosses_eez")

    @unittest.skipIf(box is None,"optional spatial diagnostic dependency")
    def test_photo_id_not_added_twice(self):
        row=fixture()
        result=eez.summary({1:row},"Acanthurus bahianus",1032318,box(-36,-9,-34,-7),{10})
        self.assertEqual(result["new_permissive_photo_ids"],0)
        self.assertEqual(result["geography_counts"]["all_permissive_photos_already_in_place"],1)
