import random
import unittest
from experiments import rank_mixed_capacity_preflight as m
from experiments import rank_joint_strata_preflight as j

class TestMixedCapacity(unittest.TestCase):
    def test_flow_and_forced_cut_match_exhaustive_hall(self):
        rng=random.Random(7341)
        for _ in range(35):
            keys=['g'+str(i) for i in range(4)]
            groups={k:{p for p in range(8) if rng.random()<0.5} for k in keys}
            quota={k:rng.randint(1,3) for k in keys}
            self.assertEqual(m.capacity(groups,quota),j.capacity(groups,quota))

    def test_mixed_slots_require_each_region_in_both_roles(self):
        g={r+'/'+genus:set(range(i*10,(i+1)*10)) for i,(r,genus) in enumerate((r,genus) for r in m.REGIONS for genus in m.GENERA)}
        for minimum in (0,1,2):
            groups,quota=m.expand_design(g,minimum);self.assertEqual(sum(quota.values()),90)
            if minimum:
                for region in m.REGIONS:
                    for genus in m.GENERA:
                        for role in ('calibration','test'):
                            self.assertEqual(quota[f'{role}/{region}/{genus}'],minimum)
            self.assertTrue(m.capacity(groups,quota)['structurally_feasible'])

    def test_exact_public_source_join(self):
        photo=56;record={'key':123,'datasetKey':m.INAT_GBIF,'occurrenceID':'https://www.inaturalist.org/observations/42',
                         'media':[{'identifier':'https://www.inaturalist.org/photos/56'}]}
        self.assertEqual(m.gbif_source(record,123,photo),42)
        for variant in ({**record,'datasetKey':'other'},{**record,'media':[]},{**record,'references':'https://www.inaturalist.org/observations/999'}):
            with self.assertRaises(ValueError):m.gbif_source(variant,123,photo)

    def test_mirrored_photo_can_exclude_group_without_known_observation(self):
        rows=[(42,56,None)];snap={'HI/Naso':{4:(4,'Naso a',99,'2025-01-01',True,(83,),(83,),1)},
                                 'ID/Acanthurus':{42:(42,'Acanthurus b',88,'2025-01-02',True,(77,),(77,),1)}}
        self.assertEqual(m.source_groups(rows,{83},{22},snap),{22,88,99})
