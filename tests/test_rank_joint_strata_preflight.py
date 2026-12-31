import json
import unittest
from experiments import rank_joint_strata_preflight as j

class TestJointRankStrata(unittest.TestCase):
    def test_capacity_hall_margin_and_cross_group_conflict(self):
        g={'a':{1,2,3},'b':{3,4,5},'c':{6,7,8}}
        out=j.capacity(g,{'a':2,'b':2,'c':2})
        self.assertEqual(out['maximum_matched'],6)
        self.assertEqual(out['minimum_hall_slack'],1)
        self.assertEqual(out['arbitrary_observer_removals_guaranteed_by_bound'],1)
        g={'a':{1,2},'b':{1,2}};out=j.capacity(g,{'a':2,'b':2})
        self.assertEqual(out['maximum_matched'],2);self.assertEqual(out['minimum_hall_slack'],-2)
        self.assertIsNone(out['arbitrary_observer_removals_guaranteed_by_bound'])
        self.assertFalse(out['structurally_feasible'])

    def test_duplicate_source_photo_and_observation_quarantined(self):
        one=(100,'Acanthurus one',10,'2025-01-01',True,(4,),(4,),1)
        two=(200,'Naso two',20,'2025-01-02',True,(4,),(4,),1)
        three=(300,'Acanthurus one',30,'2025-01-03',True,(6,),(6,),1)
        four=(400,'Acanthurus one',40,'2025-01-04',True,(7,),(7,),1)
        g,stats,p,o=j.groups({'HI/Acanthurus':{100:one,300:three,400:four},'GBR/Naso':{200:two,300:three}})
        self.assertEqual(p,1);self.assertEqual(o,1)
        self.assertEqual(g['HI/Acanthurus'],{40});self.assertEqual(g['GBR/Naso'],set())
        self.assertEqual(stats['HI/Acanthurus']['strict_metadata_observations'],1)
        self.assertNotIn('2025-01-04',json.dumps(stats))

    def test_empty_quotas_are_rejected(self):
        with self.assertRaises(ValueError):j.capacity({'a':{1}}, {})
        with self.assertRaises(ValueError):j.capacity({'a':{1}}, {'a':0})
