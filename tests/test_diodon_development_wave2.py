import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from experiments import diodon_development_wave2_plan as w
from experiments import diodon_development_intake_acquire as a
from tests.test_diodon_development_intake import fake_row,make_plan

class Wave2Tests(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec('scipy') is not None,'Optional exact capacity solver')
    def test_six_distinct_candidates_in_three_common_cells(self):
        broad={n:{} for n in w.first.SPECIES};positive={n:{} for n in w.first.SPECIES}
        for k,n in enumerate(w.first.SPECIES):
            for j,c in enumerate(('a','b','c')):
                broad[n][c]={k*1000+j*100+i+1:fake_row(n,c,k*1000+j*100+i+1,k*1000+j*100+i+101) for i in range(25)}
                positive[n][c]=dict(list(broad[n][c].items())[:3])
        rows,before,after=w.select(positive,broad)
        self.assertEqual(len(rows),6);self.assertEqual(len({r['observer'] for r in rows}),6)
        self.assertEqual(len({r['cell'] for r in rows}),3)
        self.assertTrue(before['structurally_feasible']);self.assertTrue(after['structurally_feasible'])
        for r in rows:self.assertIn(r['observer'],positive[r['name']][r['cell']])

    def test_v2_requires_earlier_plan_and_no_overlap(self):
        with tempfile.TemporaryDirectory() as d:
            oldroot=Path(d)/'old';oldroot.mkdir(mode=0o700)
            old,oldpin=make_plan(oldroot)
            newroot=Path(d)/'new';newroot.mkdir(mode=0o700)
            rows=[fake_row(n,c,1000+k,k+2000) for k,(n,c) in enumerate((n,c) for n in w.first.SPECIES for c in ('a','b','c'))]
            obj={'schema':a.SCHEMA_V2,'usage':'exploratory development only, no training or evaluation',
                 'rows':rows,'modality_proxy':a.MODE_V2,'wave1_plan_sha256':oldpin,
                 'future_structural_capacity_after':{'structurally_feasible':True},'scientific_validation':False,
                 'split_created':False,'pixels_fetched':False}
            f=newroot/'plan.private.json'
            def save():
                data=json.dumps(obj).encode();f.write_bytes(data);f.chmod(0o600)
                return hashlib.sha256(data).hexdigest()
            pin=save()
            self.assertEqual(len(a.read_plan(f,pin)['rows']),6)
            with self.assertRaises(ValueError):a.acquire(f,pin)
            obj['rows'][0]['observer']=10;pin=save()
            with self.assertRaises(ValueError):a.acquire(f,pin,prior_plan=old)
            self.assertFalse((newroot/'originals').exists())
            obj['rows'][0]['observer']=1000;pin=save()
            from experiments import diodon_development_preview_intake as preview
            with patch.object(a,'revalidate',return_value=True) as check,patch.object(preview,'authorized_originals',return_value=set(range(1,7))):
                out=a.acquire(f,pin,fetch=lambda _:b'fixture',metadata=lambda _: {},prior_plan=old,preview_pins=('x','y','z','w'))
            self.assertEqual(out['originals_acquired'],6)
            self.assertEqual(check.call_count,6)
            self.assertTrue(all(c.args[2]==a.MODE_V2 for c in check.call_args_list))
    def test_revalidation_rejects_dead_even_matching_other_fields(self):
        r=fake_row(w.first.SPECIES[0],'a',11,101)
        projection=(r['observation'],r['name'],r['observer'],r['day'],True,(r['photo'],),(r['photo'],),1)
        ident={k:v for k,v in r.items() if k!='cell'}
        with patch.object(a.pair,'project',return_value=(projection,False)),patch.object(a.plan,'photo_info',return_value=[ident]):
            with self.assertRaises(ValueError):
                a.revalidate(r,{'description':'found dead on beach'},a.MODE_V2)
            self.assertTrue(a.revalidate(r,{'description':'underwater dive'},a.MODE_V2))

    def test_review_cross_checks_all_previous_development_originals(self):
        import io
        from PIL import Image
        from experiments import diodon_development_review_preflight as review
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);oldroot=root/'old';oldroot.mkdir(mode=0o700)
            old,oldpin=make_plan(oldroot)
            newroot=root/'new';newroot.mkdir(mode=0o700)
            rows=[fake_row(n,c,1000+k,k+2000) for k,(n,c) in enumerate((n,c) for n in w.first.SPECIES for c in ('a','b','c'))]
            obj={'schema':a.SCHEMA_V2,'usage':'exploratory development only, no training or evaluation',
                 'rows':rows,'modality_proxy':a.MODE_V2,'wave1_plan_sha256':oldpin,
                 'future_structural_capacity_after':{'structurally_feasible':True},'scientific_validation':False,
                 'split_created':False,'pixels_fetched':False}
            f=newroot/'plan.private.json';b=json.dumps(obj).encode();f.write_bytes(b);f.chmod(0o600)
            pin=hashlib.sha256(b).hexdigest()
            def jpg(r):
                s=io.BytesIO();Image.new('RGB',(r['width'],r['height']),(r['photo']%256,20,50)).save(s,'JPEG');return s.getvalue()
            from experiments import diodon_development_preview_intake as preview
            with patch.object(a,'revalidate',return_value=True),patch.object(preview,'authorized_originals',return_value=set(range(1,7))):
                ao=a.acquire(old,oldpin,fetch=jpg,metadata=lambda _: {})
                an=a.acquire(f,pin,fetch=jpg,metadata=lambda _: {},prior_plan=old,preview_pins=('x','y','z','w'))
            with patch.object(review,'DOCS',{}):
                with self.assertRaises(ValueError):
                    review.run(newroot,pin,an['acquisition_sha256'],root)
                self.assertFalse((newroot/'review').exists())
                out=review.run(newroot,pin,an['acquisition_sha256'],root,oldroot,oldpin,ao['acquisition_sha256'])
            self.assertEqual(out['review_assets'],6)
            self.assertEqual(out['new_new_pairs'],15)
            self.assertEqual(out['new_prior_development_pairs'],48)
            self.assertFalse(out['scientific_validation'])
