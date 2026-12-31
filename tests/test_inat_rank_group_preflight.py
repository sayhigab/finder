"""Metadata-only rank preflight: synthetic pages, no API or media access."""
import unittest
from unittest.mock import patch

from experiments import inat_rank_group_preflight as x


def observation(oid,uid,pid,*,genus="Acanthurus",tid=55382,place=6878,name="Acanthurus bahianus"):
    return {"id":oid,"taxon":{"id":250,"name":name,"rank":"species","is_active":True,"ancestor_ids":[tid]},
            "community_taxon_id":250,"quality_grade":"research","captive":False,"wild":True,
            "num_identification_disagreements":0,"place_ids":[place],"observed_on":"2025-01-01",
            "user":{"id":uid},"photos":[{"id":pid,"url":f"https://inaturalist-open-data.s3.amazonaws.com/photos/{pid}/square.jpg",
            "license_code":"cc-by","attribution":"Synthetic credit","hidden":False,"flags":[],
            "original_dimensions":{"width":800,"height":600}}],
            "identifications":[{"current":True,"user":{"id":uid+1000},"taxon":{"id":250}}]}


class RankPreflightTest(unittest.TestCase):
    def test_same_observer_and_shared_photo_not_independent(self):
        c1=x.CELLS[0];c2=x.CELLS[1]
        rows1=[observation(1,11,100),observation(2,11,101),observation(3,12,102)]
        rows2=[observation(4,11,103,genus="Abudefduf",tid=48312,name="Abudefduf saxatilis"),
               observation(5,13,102,genus="Abudefduf",tid=48312,name="Abudefduf saxatilis")]
        s1={r["id"]:x.project(c1,r) for r in rows1};s2={r["id"]:x.project(c2,r) for r in rows2}
        out=x.summarize([c1,c2],{"BR/Acanthurus":s1,"BR/Abudefduf":s2})
        self.assertEqual(out["repeated_photo_ids_across_observations"],1)
        self.assertEqual(out["cells"]["BR/Acanthurus"]["strict_photo_metadata_observations"],2)
        self.assertEqual(out["cells"]["BR/Acanthurus"]["distinct_observers"],1)
        self.assertEqual(out["cells"]["BR/Abudefduf"]["strict_photo_metadata_observations"],1)
        self.assertEqual(out["distinct_observers_across_cells"],1)
        self.assertEqual(out["matched_slots_20_distinct_observer_policy"],1)
        self.assertEqual(out["strata_separately"]["BR"],
                         {"distinct_observers":1,"cell_count":2,
                          "matched_20_of":40,"matched_20_slots":1,
                          "matched_30_of":60,"matched_30_slots":1})
        self.assertFalse(out["scientific_validation"])
        self.assertFalse(out["photo_pixels_accessed"])

    def test_strict_photo_and_species_rejection(self):
        c=x.CELLS[0]
        row=observation(1,11,100)
        self.assertTrue(x.project(c,row)[4])
        row["identifications"].append(dict(row["identifications"][0]))
        self.assertEqual(x.project(c,row)[7],1)
        row["photos"][0]["hidden"]=True
        self.assertEqual(x.project(c,row)[6],())
        row=observation(1,11,100,name="Acanthurus tractus")
        self.assertFalse(x.project(c,row)[4])
        row=observation(1,11,100)
        row["community_taxon_id"]=55382
        self.assertFalse(x.project(c,row)[4])

    def test_scan_order_and_pagination_agree(self):
        rows=[observation(k,10+k,100+k) for k in range(1,4)]
        def fetch(cell,page,size,order):
            ordered=rows if order=="asc" else list(reversed(rows))
            return {"total_results":len(rows),"results":ordered[(page-1)*size:page*size]}
        self.assertEqual(x.scan(x.CELLS[0],fetch,2,"asc"),x.scan(x.CELLS[0],fetch,1,"desc"))
        with self.assertRaises(ValueError):
            x.scan(x.CELLS[0],lambda cell,page,size,order:{"total_results":3,"results":rows[:1]},2,"asc")
        with self.assertRaises(ValueError):
            x.scan(x.CELLS[0],lambda cell,page,size,order:{"total_results":601,"results":[]},100,"asc")

    def test_fixed_gbr_region_set_runs_only_same_family_cells(self):
        names={"Acanthurus":"Acanthurus triostegus","Naso":"Naso unicornis","Zebrasoma":"Zebrasoma velifer"}
        calls=[]
        def fetch(cell,page,size,order):
            calls.append((cell,page,size,order))
            index=x.GBR_CELLS.index(cell)
            row=observation(10+index,20+index,30+index,genus=cell[1],tid=cell[2],place=cell[3],name=names[cell[1]])
            return {"total_results":1,"results":[row]}
        with patch.object(x,"fetch",side_effect=fetch),patch.object(x.time,"sleep"):
            out=x.run(cells=x.GBR_CELLS)
        self.assertEqual({c[0] for c in calls},set(x.GBR_CELLS))
        self.assertEqual(len(calls),6)
        self.assertEqual(set(out["cells"]),{"GBR/Acanthurus","GBR/Naso","GBR/Zebrasoma"})
        self.assertEqual(out["strata_separately"]["GBR"]["distinct_observers"],3)

    def test_matching_finds_augmenting_path_not_greedy(self):
        self.assertEqual(x.match_capacity({"a":{1,2},"b":{1}},1),2)
        self.assertEqual(x.match_capacity({"a":{1,2},"b":{1}},2),2)


if __name__=="__main__":
    unittest.main()
