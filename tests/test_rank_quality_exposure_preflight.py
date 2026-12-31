import tempfile
import unittest
from pathlib import Path
from experiments import rank_quality_exposure_preflight as e

class TestRankQualityExposure(unittest.TestCase):
    def test_reconstruction_pin_precedes_read(self):
        with tempfile.TemporaryDirectory() as r:
            p=Path(r);(p/e.RECON).write_bytes(b'wrong')
            with self.assertRaises(ValueError):e.reconstructed(p)

    def test_larger_photo_gate_and_moderation(self):
        row=(1,'Naso x',2,'2025-01-01',True,(11,12,13,14),(11,12,13),1)
        obs={'photos':[{'id':11,'original_dimensions':{'width':800,'height':1200}},
                       {'id':12,'original_dimensions':{'width':799,'height':2000}},
                       {'id':13,'original_dimensions':{'width':900,'height':900},'moderator_actions':[1]},
                       {'id':14,'original_dimensions':{'width':1000,'height':1000}}]}
        self.assertEqual(e.larger_photos(obs,row),(11,))

    def test_quality_projection_keeps_original_collision_ids(self):
        a=(1,'Naso x',2,'2025-01-01',True,(11,12),(11,12),1)
        b=(2,'Naso x',3,'2025-01-02',True,(11,13),(11,13),0)
        s={'HI/Naso':{1:(a,(12,)),2:(b,(13,))}};standard,large=e.quality_snapshots(s)
        self.assertEqual(large['HI/Naso'][1][5],(11,12));self.assertEqual(large['HI/Naso'][1][6],(12,))
        self.assertFalse(standard['HI/Naso'][2][4]);self.assertFalse(large['HI/Naso'][2][4])
        # Original collision remains excluded even if the eligible large views
        # share no photo IDs.
        self.assertEqual(e.joint.groups(large)[0]['HI/Naso'],set())
