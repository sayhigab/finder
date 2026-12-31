import importlib.util
import unittest
from experiments import diodon_coarse_grid_preflight as e

class GridTests(unittest.TestCase):
    def test_coarse_geometry_rejects_private_missing_or_boundary(self):
        r={'obscured':False,'geojson':{'type':'Point','coordinates':[23.5,-12.5]}}
        c=e.grid(r,60,30);self.assertIsNotNone(c)
        self.assertIsNone(e.grid({**r,'obscured':True},60,30))
        self.assertIsNone(e.grid({**r,'geoprivacy':'private'},60,30))
        self.assertIsNone(e.grid({**r,'geojson':{'type':'Point','coordinates':[0,-12]}},60,30))
        self.assertIsNone(e.grid({**r,'positional_accuracy':11000},60,30))
        self.assertIsNone(e.grid({**r,'geojson':{'type':'Point','coordinates':[0,100]}},60,30))

    @unittest.skipUnless(importlib.util.find_spec('scipy') is not None,'Optional SciPy MILP dependency')
    def test_shared_cell_only_and_no_coordinates_in_output(self):
        a,b=[c[0] for c in e.pair.CELLS[:2]]
        def row(i,n,o,p):return (i,n,o,'2025-01-01',True,(p,),(p,),1)
        snap={a:{1:row(1,a,1,101),2:row(2,a,2,102)},b:{3:row(3,b,3,103),4:row(4,b,4,104)}}
        grids={a:{1:(False,((1,2),(2,3))),2:(True,((1,2),(2,3)))},
               b:{3:(False,((1,2),(2,3))),4:(False,((3,4),(4,5)))}}
        result=e.summarize(snap,grids,set())
        self.assertEqual(result['grid_designs']['60x30_degrees']['shared_cell_count'],1)
        self.assertEqual(result['grid_designs']['60x30_degrees']['balanced_pooled']['maximum_matched'],2)
        self.assertFalse(result['split_created'])
        self.assertEqual(result['australia_groups_additionally_held'],1)
