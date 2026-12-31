"""Synthetic preview-first integration; no network or real source labels."""
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
from experiments import diodon_development_intake_acquire as acq
from experiments import diodon_development_preview_intake as preview
from experiments import diodon_development_wave2_plan as wave2
from finder_audit import source_photo_preview_gate as gate
from tests.test_diodon_development_intake import fake_row,make_plan

class PreviewFirstTests(unittest.TestCase):
    def setup_plans(self,root):
        oldroot=root/'old';oldroot.mkdir(mode=0o700);old,oldpin=make_plan(oldroot)
        newroot=root/'new';newroot.mkdir(mode=0o700)
        rows=[fake_row(n,c,1000+k,2000+k) for k,(n,c) in enumerate((n,c) for n in wave2.first.SPECIES for c in ('a','b','c'))]
        obj={'schema':acq.SCHEMA_V2,'usage':'exploratory development only, no training or evaluation',
             'rows':rows,'modality_proxy':acq.MODE_V2,'wave1_plan_sha256':oldpin,
             'future_structural_capacity_after':{'structurally_feasible':True},
             'scientific_validation':False,'split_created':False,'pixels_fetched':False}
        f=newroot/'plan.private.json';raw=json.dumps(obj).encode();f.write_bytes(raw);f.chmod(0o600)
        return old,f,hashlib.sha256(raw).hexdigest()

    def test_only_reproduced_v2_accepted_originals_are_fetched(self):
        with tempfile.TemporaryDirectory() as d:
            prior,plan,pin=self.setup_plans(Path(d))
            def jpeg(row,derivative=True):
                s=io.BytesIO();size=(600,450) if derivative else (row['width'],row['height'])
                Image.new('RGB',size,(((row['photo']%7)*35)%256,32,100)).save(s,'JPEG');return s.getvalue()
            with patch.object(acq,'revalidate',return_value=True):
                p=preview.acquire_previews(plan,pin,prior,fetch=jpeg,metadata=lambda _: {})
            self.assertEqual(p['previews_acquired'],6);self.assertFalse((plan.parent/'originals').exists())
            m=json.loads((plan.parent/'preview-review-map.private.json').read_bytes())
            root=plan.parent/'preview-review';rows=[];accepted_index=m['rows'][0]['source_index']
            for i,x in enumerate(m['rows']):
                fields={'focal':'unambiguous','pose':'lateral','box':[100,100,900,900],'visible_label_or_marker':False,
                        'environment':'natural_underwater' if i==0 else 'emersed_uncontrolled','condition':'apparently_intact','handling':'none_observed'}
                rows.append({'record_id':x['record_id'],'preview_file':x['blind_file'],'preview_sha256':x['preview_sha256'],
                            'preview_bytes':x['preview_bytes'],'reviews':[{'reviewer':r,**fields} for r in ('A','B')]})
            b=json.dumps({'schema':gate.SCHEMA_V2,'usage':gate.r.USAGE,'rows':rows}).encode()
            acq.exclusive(root/'manifest.private.json',b);gp=hashlib.sha256(b).hexdigest()
            # Reproduce actual gate selection from exact bytes.
            selected=[]
            for row in rows:
                raw=(root/row['preview_file']).read_bytes()
                reason,box=gate.assess(gate.v._image(raw),row['reviews'])
                if reason=='accepted_preview':selected.append({'record_id':row['record_id'],'preview_sha256':row['preview_sha256'],'box':box})
            b=json.dumps(gate.selection_manifest(gp,selected,gate.SCHEMA_V2)).encode()
            acq.exclusive(root/'selection.private.json',b);sp=hashlib.sha256(b).hexdigest()
            pins=(p['preview_acquisition_sha256'],p['preview_map_sha256'],gp,sp)
            calls=[]
            def original(row):calls.append(row['photo']);return jpeg(row,False)
            with self.assertRaises(ValueError):
                acq.acquire(plan,pin,fetch=original,metadata=lambda _: {},prior_plan=prior)
            with self.assertRaises(ValueError):
                acq.acquire(plan,pin,fetch=original,metadata=lambda _: {},prior_plan=prior,
                            preview_pins=(pins[0],pins[1],gp,'0'*64))
            self.assertEqual(calls,[]);self.assertFalse((plan.parent/'originals').exists())
            with patch.object(acq,'revalidate',return_value=True):
                out=acq.acquire(plan,pin,fetch=original,metadata=lambda _: {},prior_plan=prior,preview_pins=pins)
            self.assertEqual(out['originals_acquired'],1)
            self.assertEqual(out['not_retrieved_preview_not_accepted'],5)
            self.assertEqual(calls,[json.loads(plan.read_bytes())['rows'][accepted_index-1]['photo']])
            self.assertTrue(out['all_planned_groups_treated_as_exposed'])

    def test_reject_derivative_enlargement_or_crop(self):
        row=fake_row(wave2.first.SPECIES[0],'a',1,20)
        for size in ((800,800),(1400,1050)):
            stream=io.BytesIO();Image.new('RGB',size).save(stream,'JPEG')
            with self.assertRaises(ValueError):preview.decoded_derivative(stream.getvalue(),row)
