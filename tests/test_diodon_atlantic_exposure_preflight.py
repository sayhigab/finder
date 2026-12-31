import unittest
from experiments import diodon_atlantic_exposure_preflight as e

class DiodonAtlanticTests(unittest.TestCase):
    def test_prior_exclusion_and_ambiguity_do_not_inflate_place_counts(self):
        a,b=[c[0] for c in e.pair.CELLS[:2]]
        def record(i,name,observer,photo):return (i,name,observer,'2025-01-01',True,(photo,),(photo,),1)
        s={a:{1:record(1,a,10,101),2:record(2,a,20,102),3:record(3,a,30,103)},
           b:{4:record(4,b,40,104),5:record(5,b,20,105)}}
        r={a:{1:('FL',),2:('FL',),3:('FL','BR')},b:{4:('PR',),5:('ABC',)}}
        out=e.summarize(s,r,{10})
        self.assertEqual(out['known_prior_observer_groups_excluded_from_global_pair'],1)
        self.assertEqual(out['observer_proxies_by_place'][a]['FL'],1)
        self.assertEqual(out['observer_proxies_by_place'][a]['BR'],0)
        self.assertEqual(out['global_after_known_exclusion']['maximum_matched'],3)
        self.assertEqual(out['selected_atlantic_places_after_exclusion']['maximum_matched'],2)
        self.assertFalse(out['scientific_validation'])

    def test_original_photo_collision_excludes_entire_observation(self):
        a,b=[c[0] for c in e.pair.CELLS[:2]]
        s={a:{1:(1,a,20,'2025-01-01',True,(101,102),(102,),1)},
           b:{2:(2,b,30,'2025-01-02',True,(101,103),(103,),1)}}
        r={a:{1:('FL',)},b:{2:('PR',)}}
        out=e.summarize(s,r,set())
        self.assertEqual(out['photo_id_collisions'],1)
        self.assertEqual(out['selected_atlantic_places_after_exclusion']['maximum_matched'],0)
