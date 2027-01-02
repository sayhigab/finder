import sys
from pathlib import Path
import unittest
import json

sys.path.insert(0,str(Path(__file__).parents[1]/"experiments"))
import acanthurus_smithsonian_open_media as audit
sys.path.pop(0)


def fixture(record="one",country="Haiti"):
    return {"content":{
        "descriptiveNonRepeating":{
            "record_ID":record,"unit_code":"NMNHFISHES","guid":f"urn:test:{record}",
            "title":{"content":"Acanthurus coeruleus"},
            "online_media":{"mediaCount":1,"media":[{"id":"media:synthetic_RAD42_001",
                "guid":"urn:test:media","type":"Images","usage":{"access":"CC0"}}]}},
        "indexedStructured":{"scientific_name":["Acanthurus coeruleus"],
            "geoLocation":[{"L2":{"type":"Country","content":country}}]},
        "freetext":{"publisher":[{"label":"Published Name","content":"Acanthurus coeruleus"}]}
    }}


class TestSmithsonian(unittest.TestCase):
    def test_two_records_one_media(self):
        a=audit.aggregate([fixture("a"),fixture("b")])
        self.assertEqual(a["matched_records"],2)
        self.assertEqual(a["country_brazil_records"],0)
        self.assertEqual(a["unique_cc0_media"],1)
        self.assertEqual(a["duplicated_cc0_media_links"],1)
        self.assertEqual(a["unique_rad_name_media"],1)

    def test_rights_do_not_follow_record(self):
        r=fixture(country="Brazil")
        r["content"]["descriptiveNonRepeating"]["online_media"]["media"][0]["usage"]["access"]="Not determined"
        countries,ids,rad=audit.project(r)
        self.assertEqual(countries,{"Brazil"})
        self.assertFalse(ids)
        self.assertFalse(rad)

    def test_original_identity_matches_and_conflict_blocks(self):
        raw=json.dumps(fixture()).encode()
        c={"record_id":"one","unit_code":"NMNHFISHES","guid":"urn:test:one","title":"Acanthurus coeruleus"}
        self.assertEqual(audit.match_record(raw,c),fixture())
        c["title"]="Acanthurus bahianus"
        with self.assertRaisesRegex(ValueError,"differ"):
            audit.match_record(raw,c)

    def test_mirror_partition_domain_and_path(self):
        prefix="https://source.coop/harvard-lil/smithsonian-open-access/metadata/edan/"
        self.assertEqual(audit.partition_path({"metadata_url":prefix+"nmnhfishes/d7.txt"}),"nmnhfishes/d7.txt")
        with self.assertRaises(ValueError):
            audit.partition_path({"metadata_url":"https://example.org/nmnhfishes/d7.txt"})
