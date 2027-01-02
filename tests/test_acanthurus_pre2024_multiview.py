import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).parents[1]/'experiments'))
import acanthurus_pre2024_multiview as m
sys.path.pop(0)


def row(blind,flags=(),modality='underwater',focal='yes',pose='lateral'):
    return {'blind':blind,'modality':modality,'focal':focal,'pose':pose,**{k:int(k in flags) for k in m.FLAGS}}


def review(rows):
    return {'schema':'finder-acan-multiview-blind-review-v1','rule_sha256':m.RULES,'blind_map_sha256':m.MAPPING,'reader':'single_ai_assisted_sequential_reader','rows':rows}


class MultiviewTests(unittest.TestCase):
    def test_block_inconsistent_focal_spine_full(self):
        b=[{'blind':'R01','token':'a'}]
        for r in (row('R01',('head_eye',),modality='surface_uncertain'),row('R01',('spine_groove',)),row('R01',('full_lateral',),pose='oblique')):
            with self.assertRaises(ValueError):m.review_rows(review([r]),b)
    def test_duplicate_and_incomplete_review(self):
        b=[{'blind':'R01','token':'a'},{'blind':'R02','token':'b'}]
        with self.assertRaises(ValueError):m.review_rows(review([row('R01'),row('R01')]),b)
        with self.assertRaises(ValueError):m.review_rows(review([row('R01')]),b)
        self.assertEqual(len(m.review_rows(review([row('R01'),row('R02')]),b)),2)
    def test_complementary_vis_not_double_count(self):
        g=[{'species':'x','group':1,'views':[{'token':t,'ordinal':i+1} for i,t in enumerate(('a','b','c'))]}]
        media={'a':{'status':'available','sha256':'h1'},'b':{'status':'available','sha256':'h1'},'c':{'status':'available','sha256':'h2'}}
        r={'h1':row('R01',('head_eye',)),'h2':row('R02',('caudal_margin',))}
        d=m.summarize(g,r,media)
        self.assertEqual(d['totals']['first_two']['distinct_views'],1)
        self.assertEqual(d['gains']['all_added_flags_vs_primary'],1)
        self.assertEqual(d['gains']['all_union_more_than_best_single_groups'],1)
    def test_unavailable_primary_not_substituted(self):
        g=[{'species':'x','group':1,'views':[{'token':'a','ordinal':1},{'token':'b','ordinal':2}]}]
        d=m.summarize(g,{'h2':row('R02',('head_eye',))},{'a':{'status':'hold'},'b':{'status':'available','sha256':'h2'}})
        self.assertEqual(d['totals']['primary']['groups'],1);self.assertEqual(d['totals']['primary']['usable_group'],0);self.assertEqual(d['totals']['first_two']['usable_group'],1)
    def test_hash_screen_group_and_mirror(self):
        g=[{'group':1,'views':[{'token':'a'},{'token':'b'}]},{'group':2,'views':[{'token':'c'}]}]
        x=m.pair_screen({'a':[(0,0),(11,11)],'b':[(2**64-1,2**64-1),(11,11)],'c':[(2**64-1,0),(2**64-1,0)]},g)
        self.assertEqual(x['within_observation_candidates'],1);self.assertEqual(x['between_observations_pairs'],2)
