import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from experiments import diodon_development_intake_plan as p
from experiments import diodon_development_intake_acquire as a

def fake_row(n,cell,o,i,w=1200,h=900):
    return {'name':n,'cell':cell,'observer':o,'observation':i+1000,'photo':i,'day':'2025-01-01',
            'width':w,'height':h,'license':'cc-by','attribution':'Fixture attribution CC BY',
            'original_url':f'https://inaturalist-open-data.s3.amazonaws.com/photos/{i}/original.jpg'}
def make_plan(root):
    rows=[fake_row(n,c,10+k,k+100) for k,(n,c) in enumerate((n,c) for n in p.SPECIES for c in ('a','a','b','b'))]
    obj={'schema':p.SCHEMA,'usage':'exploratory development only, no training or evaluation','rows':rows,
         'future_structural_capacity_after':{'structurally_feasible':True},'scientific_validation':False,'split_created':False,'pixels_fetched':False}
    data=json.dumps(obj).encode();f=root/'plan.private.json';f.write_bytes(data);f.chmod(0o600)
    return f,hashlib.sha256(data).hexdigest()

class IntakePlanTests(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec('scipy') is not None,'Optional exact capacity solver')
    def test_balanced_wave_leaves_future_capacity(self):
        by={n:{} for n in p.SPECIES}
        for k,n in enumerate(p.SPECIES):
            for j,c in enumerate(('a','b','c')):
                by[n][c]={1000*k+100*j+i+1:fake_row(n,c,1000*k+100*j+i+1,1000*k+100*j+i+101) for i in range(25)}
        rows,before,after=p.choose(by)
        self.assertEqual(len(rows),8);self.assertEqual(len({r['observer'] for r in rows}),8)
        self.assertEqual(len({r['cell'] for r in rows}),2)
        self.assertTrue(before['structurally_feasible']);self.assertTrue(after['structurally_feasible'])

    def test_insufficient_distinct_observer_wave(self):
        n1,n2=p.SPECIES
        by={n:{c:{1:fake_row(n,c,1,3)} for c in ('a','b')} for n in (n1,n2)}
        self.assertIsNone(p.fill(('a','b'),by))

    def test_declared_dimension_order_tie_break(self):
        x=fake_row(p.SPECIES[0],'a',2,5,1000,1000);y=fake_row(p.SPECIES[0],'a',1,6,2000,900)
        self.assertLess(p.priority(x),p.priority(y))

class AcquireTests(unittest.TestCase):
    def test_private_plan_hash_and_no_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            f,pin=make_plan(Path(d))
            self.assertEqual(len(a.read_plan(f,pin)['rows']),8)
            with self.assertRaises(ValueError):a.read_plan(f,'0'*64)
            calls=[]
            def fetch(row):
                calls.append(row['photo'])
                if len(calls)==1:raise ValueError('failed')
                return b'fake original'
            with patch.object(a,'revalidate',return_value=True):
                out=a.acquire(f,pin,fetch,lambda row:{})
            self.assertEqual(len(calls),8)
            self.assertEqual(out['originals_acquired'],7)
            self.assertEqual(out['blocked'],1)
            self.assertTrue(out['all_planned_groups_treated_as_exposed'])
            self.assertFalse(out['training_eligible'])
            self.assertTrue((Path(d)/'acquisition.private.json').exists())

    def test_current_photo_license_change_is_blocked(self):
        r=fake_row(p.SPECIES[0],'a',10,100)
        projection=(r['observation'],r['name'],r['observer'],r['day'],True,(r['photo'],),(r['photo'],),1)
        wrong={k:v for k,v in r.items() if k!='cell'};wrong['license']='cc0'
        with patch.object(a.pair,'project',return_value=(projection,False)),patch.object(a.plan,'photo_info',return_value=[wrong]):
            with self.assertRaises(ValueError):a.revalidate(r,{})
