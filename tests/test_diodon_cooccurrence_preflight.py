import importlib.util
import unittest
from experiments import diodon_cooccurrence_preflight as e

@unittest.skipUnless(importlib.util.find_spec('scipy') is not None,'Optional SciPy MILP experiment dependency')
class CooccurrenceTests(unittest.TestCase):
    def test_equal_place_role_requires_same_counts(self):
        a={'H':set(range(1,5)),'P':set(range(5,8))}
        b={'H':set(range(8,10)),'P':set(range(10,15))}
        r=e.equal_capacity({'A':a,'B':b})
        self.assertEqual(r['maximum_matched'],10)
        self.assertTrue(r['equal_per_species_per_place_per_role'])
        self.assertFalse(r['structurally_feasible'])
        self.assertEqual(e.equal_capacity({'A':a,'B':b},2,True)['maximum_matched'],10)

    def test_shared_observer_cannot_fill_both_species(self):
        per={'A':{'H':{1,2},'P':{3,4}},'B':{'H':{1,2},'P':{3,4}}}
        self.assertEqual(e.equal_capacity(per)['maximum_matched'],4)
        self.assertTrue(e.equal_capacity(per,2,True)['minimum_region_condition_infeasible'])

    def test_full_equal_design(self):
        per={'A':{'H':set(range(1,31)),'P':set(range(31,61))},
             'B':{'H':set(range(61,91)),'P':set(range(91,121))}}
        self.assertTrue(e.equal_capacity(per,2,True)['structurally_feasible'])
        self.assertEqual(e.equal_capacity(per,2,True)['maximum_matched'],60)

    def test_australia_hold_removes_observer_globally(self):
        names=[c[0] for c in e.pair.CELLS[:2]]
        a,b=names
        def row(i,n,o,p):return (i,n,o,'2025-01-01',True,(p,),(p,),1)
        snap={a:{1:row(1,a,1,101),2:row(2,a,2,102)},
              b:{3:row(3,b,1,103),4:row(4,b,4,104)}}
        reg={a:{1:('AU_hold',),2:('HI',)},b:{3:('HI',),4:('HI',)}}
        r=e.summarize(snap,reg,set())
        self.assertEqual(r['australia_observer_groups_additionally_held'],1)
        self.assertEqual(r['observer_proxies_by_place'][b]['HI'],1)
        self.assertEqual(r['selected_exact_balanced']['maximum_matched'],2)
