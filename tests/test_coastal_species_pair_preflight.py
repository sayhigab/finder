import unittest
from unittest.mock import patch
from experiments import coastal_species_pair_preflight as e

class CoastalPairTests(unittest.TestCase):
    def test_exact_taxon_corroboration_and_resolution(self):
        cell=e.CELLS[0]
        name,tid,genus,_=cell
        row={'id':1,'taxon':{'id':tid,'name':name,'rank':'species','is_active':True,'ancestor_ids':[genus,tid]},
             'user':{'id':10},'community_taxon_id':tid,'quality_grade':'research','captive':False,
             'num_identification_disagreements':0,'observed_on':'2025-01-02','place_ids':[e.BR],
             'identifications':[{'current':True,'user':{'id':20},'taxon':{'id':tid}}],
             'photos':[{'id':201,'original_dimensions':{'width':800,'height':950}},
                       {'id':202,'original_dimensions':{'width':799,'height':950}}]}
        with patch.object(e.rank,'permitted',return_value=True):
            projected,br=e.project(cell,row)
            self.assertTrue(br);self.assertTrue(projected[4]);self.assertEqual(projected[6],(201,));self.assertEqual(projected[5],(201,202))
            row['identifications'][0]['user']['id']=10
            self.assertFalse(e.project(cell,row)[0][4])
            row['identifications'][0]['user']['id']=20
            row['community_taxon_id']=tid+1
            self.assertFalse(e.project(cell,row)[0][4])

    def test_collision_excluded_from_both_global_and_brazil(self):
        a,b=e.CELLS[:2];a=a[0];b=b[0]
        r1=(1,a,1,'2025-01-01',True,(1,2),(2,),1)
        r2=(2,b,2,'2025-01-02',True,(1,3),(3,),1)
        r3=(3,b,3,'2025-01-03',True,(4,),(4,),1)
        result=e.summarize({a:{1:(r1,True)},b:{2:(r2,False),3:(r3,True)}})
        self.assertEqual(result['cross_observation_photo_collisions'],1)
        self.assertEqual(result['species'][a]['observer_proxies'],0)
        self.assertEqual(result['species'][a]['BR_observer_proxies'],0)
        self.assertEqual(result['pair_designs']['Diodon']['global']['maximum_matched'],1)
        self.assertFalse(result['scientific_validation'])

    def test_shared_observer_cannot_fill_two_species(self):
        a,b=[c[0] for c in e.CELLS[:2]]
        snap={a:{1:((1,a,10,'2025-01-01',True,(1,),(1,),1),True)},
              b:{2:((2,b,10,'2025-01-02',True,(2,),(2,),1),True)}}
        result=e.summarize(snap)
        self.assertEqual(result['pair_designs']['Diodon']['global']['maximum_matched'],1)
