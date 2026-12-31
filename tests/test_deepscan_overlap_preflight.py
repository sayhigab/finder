import json
import unittest
from experiments import deepscan_overlap_preflight as d

class TestDeepScanOverlap(unittest.TestCase):
    def test_metadata_pin_and_declared_source(self):
        with self.assertRaises(ValueError):d.dataset(b'{}')
        obj={'labels':[{'species_taxon_id':123,'species_scientific_name':'Acanthurus coeruleus'}],
             'data':[{'species_taxon_id':123,'photo_id':456,'observation_id':789,
                      'photo_license':'cc-by','photo_url_original':'https://www.inaturalist.org/photos/456'}],
             'negative_data':[{'source':'inaturalist','meta':{'taxon_scientific_name':'Acanthurus chirurgus',
                 'photo_id':101,'observation_id':202,'photo_license':'cc0','photo_url_original':'https://example.org/x'}}]}
        groups=d.project_external(obj)
        self.assertEqual(groups['pinned','Acanthurus coeruleus'],[(456,789,'cc-by',True)])
        self.assertEqual(groups['unknown_fish','Acanthurus chirurgus'],[(101,202,'cc0',False)])

    def test_source_group_quarantine_across_other_labels(self):
        name='Acanthurus coeruleus'
        # Other taxon in external corpus shares a photo even though it is not a
        # pinned target. A different photo of one observation is still a lead.
        groups={('pinned','Other fish'):[(100,900,'cc0',True)],
                ('pinned',name):[(777,20,'cc-by',True)]}
        rows={10:(10,name,111,'2025-01-01',True,(100,101),(101,),1),
              20:(20,name,222,'2025-01-02',True,(200,),(200,),1),
              30:(30,name,333,'2025-01-03',True,(300,),(300,),1),
              40:(40,name,444,'2025-01-04',True,(400,),(400,),1),
              50:(50,name,555,'2025-01-05',True,(400,),(400,),1)}
        out=d.aggregate(groups,rows); x=out['brazil_recent_species'][name]
        self.assertEqual(x['strict_observations'],3)
        self.assertEqual(x['external_source_observation_overlap'],1)
        self.assertEqual(x['external_declared_photo_overlap'],0)
        self.assertEqual(x['observations_with_any_overlap'],2)
        self.assertEqual(x['remaining_after_exact_source_observation_exclusion'],1)
        self.assertEqual(out['current_source_photo_ids_in_multiple_observations'],1)
        self.assertFalse(out['independence_certified']);self.assertFalse(out['model_exposure_proven'])
        self.assertNotIn('2025-01-01',json.dumps(out));self.assertNotIn('observation_id',json.dumps(out));self.assertNotIn('photo_url_original',json.dumps(out))
