import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location("obis_media",Path(__file__).parents[1]/"experiments/acanthurus_br_obis_media.py")
obis=importlib.util.module_from_spec(spec);spec.loader.exec_module(obis)


class TestOBIS(unittest.TestCase):
    def test_pages_and_media_field_count(self):
        items=[
            {"total":2,"results":[{"id":"a","scientificName":"Acanthurus bahianus","dataset_id":"dataset"}]},
            {"total":2,"results":[{"id":"b","scientificName":"Acanthurus bahianus","dataset_id":"dataset",
                                   "associatedMedia":"https://example.test/photo|https://example.test/another"}]}]
        def get(q):
            self.assertEqual(q["areaid"],"26")
            self.assertEqual(q.get("after"),None if len(items)==2 else "a")
            return items.pop(0)
        result=obis.scan(159578,"Acanthurus bahianus",get)
        self.assertEqual(result["total"],2);self.assertEqual(result["pages"],2)
        self.assertEqual(result["counts"],{"nonempty_associatedMedia":1})
        self.assertEqual(result["media_hosts"],{"example.test":2})

    def test_duplicate_source_blocks(self):
        data={"total":2,"results":[{"id":"a","scientificName":"Acanthurus bahianus"}]}
        with self.assertRaisesRegex(ValueError,"duplicate"):
            obis.scan(159578,"Acanthurus bahianus",lambda _:data)

    def test_partial_count_blocks(self):
        with self.assertRaisesRegex(ValueError,"incomplete"):
            obis.scan(159578,"Acanthurus bahianus",lambda _:{"total":2,"results":[]})
