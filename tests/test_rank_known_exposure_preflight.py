import tempfile
import unittest
from pathlib import Path
from experiments import rank_known_exposure_preflight as e

class TestKnownExposure(unittest.TestCase):
    def test_archive_pin_precedes_read(self):
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);(p/next(iter(e.ARCHIVES))).write_bytes(b'bad bytes')
            with self.assertRaises(ValueError):e.exposed_rows(p)

    def test_exact_source_resolution_and_quarantine_both_users(self):
        rows=[(1,101,11),(2,102,None)]
        def fetch(ids,order):
            return {'total_results':len(ids),'results':[
                {'id':i,'user':{'id':20+i},'photos':[{'id':100+i}]} for i in ids]}
        a,known,mismatch=e.resolve(rows,fetch,'asc',1)
        b,known2,mismatch2=e.resolve(rows,fetch,'desc',2)
        self.assertEqual(a,b);self.assertEqual(known,{11,21,22});self.assertEqual(known,known2)
        self.assertEqual(mismatch,1);self.assertEqual(mismatch,mismatch2)
        with self.assertRaises(ValueError):e.resolve([(1,999,None)],fetch,'asc',1)
        with self.assertRaises(ValueError):e.resolve(rows,lambda *_:{'total_results':0,'results':[]},'asc',2)

    def test_direct_source_overlap_expands_global_exclusion(self):
        rows=[(1,101,11)]
        snapshots={'HI/Acanthurus':{2:(2,'Acanthurus a',33,'2025-01-01',True,(101,102),(102,),1)},
                   'GBR/Naso':{1:(1,'Naso b',44,'2025-01-02',True,(103,),(103,),1)}}
        self.assertEqual(e.excluded_observers(rows,{11,22},snapshots),{11,22,33,44})
