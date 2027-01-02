import sys
from pathlib import Path
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).parents[1]/"experiments"))
import acanthurus_br_sibbr_media as audit
sys.path.pop(0)


def index_row(oid=1,**kw):
    url=f"https://www.inaturalist.org/observations/{oid}"
    return {"occurrenceID":url,"references":url,"raw_catalogNumber":str(oid),
            "raw_institutionCode":"iNaturalist","dataResourceUid":"dr1536",
            "license":"CC-BY-NC 4.0 (Int)","country":"Brazil",
            "basisOfRecord":"HUMAN_OBSERVATION","images":["synthetic-image"],
            **kw}


def source_row(oid=1):
    return {"id":oid,"taxon":{"name":"Acanthurus bahianus","id":1032318,"rank":"species","is_active":True},
            "community_taxon_id":1032318,"quality_grade":"research","captive":False,
            "num_identification_disagreements":0,"user":{"id":2},"observed_on":"2025-03-01",
            "photos":[{"id":10,"license_code":"cc-by","attribution":"author","hidden":False,"flags":[]}]}


class TestSiBBr(unittest.TestCase):
    def test_origin_id_requires_consistent_link(self):
        row=index_row()
        self.assertEqual(audit.origin_id(row),1)
        row["references"]="https://www.inaturalist.org/observations/2"
        self.assertIsNone(audit.origin_id(row))

    def test_nc_record_can_contain_permissive_photo_but_is_not_new(self):
        row=index_row()
        result=audit.aggregate({"a":row},{1:source_row()},{1:source_row()},{1},
                               "Acanthurus bahianus",1032318)["counts"]
        self.assertEqual(result["nc_index_with_permissive_source_photo"],1)
        self.assertEqual(result["strict_current_source_metadata"],1)
        self.assertEqual(result["gbif_original_overlap"],1)
        self.assertEqual(result["strict_source_outside_bbox_and_gbif"],0)

    def test_non_source_index_not_promoted(self):
        row=index_row(raw_institutionCode="unverified institution")
        result=audit.aggregate({"a":row},{},{},set(),"Acanthurus bahianus",1032318)["counts"]
        self.assertEqual(result["unresolved_original"],1)
        self.assertEqual(result["unique_inat_originals"],0)

    def test_incomplete_media_page_fails(self):
        facet={"totalRecords":2,"facetResults":[{"fieldName":"multimedia","fieldResult":[{"label":"Image","count":2}]}]}
        with patch.object(audit,"get",side_effect=[facet,{"totalRecords":2,"occurrences":[]}]):
            with self.assertRaisesRegex(ValueError,"Incomplete|incomplete"):
                audit.indexed_media("q","g","name","asc")
