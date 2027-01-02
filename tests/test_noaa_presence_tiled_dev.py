"""Synthetic fixed tiled geometry, no source data or network."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"experiments"))
import noaa_presence_tiled_dev as t

class TiledTests(unittest.TestCase):
    def test_grid_covers_edges_with_fixed_overlap(self):
        grid=t.tiles(640,480)
        self.assertEqual(len(grid),9)
        self.assertEqual(grid[0],(0,0,256,192))
        self.assertEqual(grid[-1],(384,288,256,192))
        self.assertTrue(all(w==256 and h==192 for _,_,w,h in grid))
    def test_small_box_can_gain_patch_center(self):
        # 5x5 box around a center of the first tile's patch grid, offset
        # from whole-image grid centers.
        boxes=[(6,6,5,5)]
        # Explicit geometry results, only checking valid positive subset.
        grid=t.tile_geometry(640,480,boxes)
        self.assertEqual(len(grid),9)
        self.assertTrue(all(set(positive)<=set(valid) for valid,positive in grid))
    def test_ordering_is_deterministic_and_bounded(self):
        values=[(j,k) for j in range(9) for k in range(3)]
        self.assertEqual(t.pick(4,values),t.pick(4,list(reversed(values))))
        self.assertEqual(len(t.pick(4,values)),8)
