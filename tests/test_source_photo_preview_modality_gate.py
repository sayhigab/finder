"""Synthetic-only regression tests for the versioned two-reader modality gate."""
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from PIL import Image
from finder_audit import source_photo_preview_gate as p
from finder_audit import source_photo_acquisition_plan as a

class ModalityGateTest(unittest.TestCase):
    def row(self,root,i):
        b=io.BytesIO();Image.new('RGB',(400,240),(i,4,6)).save(b,'PNG');raw=b.getvalue()
        name=f'photo-{i}.png';(root/name).write_bytes(raw);(root/name).chmod(0o600)
        return {'record_id':f'r{i}','preview_file':name,'preview_sha256':hashlib.sha256(raw).hexdigest(),'preview_bytes':len(raw),
            'reviews':[{'reviewer':rev,'focal':'unambiguous','pose':'lateral','box':[100,100,900,900],
                        'visible_label_or_marker':False,'environment':'natural_underwater','condition':'apparently_intact',
                        'handling':'none_observed'} for rev in ('reader A','reader B')]}
    def put(self,root,name,obj):
        raw=json.dumps(obj).encode();p=root/name;p.write_bytes(raw);p.chmod(0o600);return hashlib.sha256(raw).hexdigest()
    def test_non_submerged_deteriorated_or_handled_never_accepted(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);rows=[self.row(root,i) for i in range(1,8)]
            rows[1]['reviews'][0]['environment']='emersed_uncontrolled'
            rows[2]['reviews'][1]['environment']='controlled'
            rows[3]['reviews'][0]['condition']='deteriorated_or_remains'
            rows[4]['reviews'][1]['condition']='unknown'
            rows[5]['reviews'][0]['handling']='held_or_handled'
            rows[6]['reviews'][1]['handling']='unknown'
            pin=self.put(root,'m.json',{'schema':p.SCHEMA_V2,'usage':p.r.USAGE,'rows':rows})
            out=p.run(root,'m.json',pin,p.r.USAGE,'s.json')
            self.assertEqual(out['accepted_previews'],1)
            self.assertEqual(out['primary_reason_counts'],{'accepted_preview':1,'context_environment':2,'context_condition':2,'context_handling':2})
            self.assertFalse(out['modality_verified'])
            s=json.loads((root/'s.json').read_bytes())
            self.assertEqual(s['schema'],p.SELECTION_V2);self.assertEqual(s['rows'][0]['record_id'],'r1')
            self.assertFalse(s['model_eligible'])
            self.assertFalse(s['modality_verified'])
    def test_v2_missing_field_and_v1_extra_field_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);row=self.row(root,1)
            raw=json.dumps({'schema':p.SCHEMA,'usage':p.r.USAGE,'rows':[row]}).encode()
            with self.assertRaises(p.h.NasoFieldError):p.manifest(raw)
            del row['reviews'][1]['handling']
            raw=json.dumps({'schema':p.SCHEMA_V2,'usage':p.r.USAGE,'rows':[row]}).encode()
            with self.assertRaises(p.h.NasoFieldError):p.manifest(raw)
    def test_v2_acquisition_replay_cannot_downgrade_selection(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);row=self.row(root,1);row['reviews'][0]['environment']='emersed_uncontrolled'
            pin=self.put(root,'m.json',{'schema':p.SCHEMA_V2,'usage':p.r.USAGE,'rows':[row]})
            p.run(root,'m.json',pin,p.r.USAGE,'s.json')
            sp=hashlib.sha256((root/'s.json').read_bytes()).hexdigest()
            pp=self.put(root,'plan.json',{'schema':a.SCHEMA,'usage':p.r.USAGE,'preview_manifest_sha256':pin,
                 'rows':[{'record_id':'r1','group_token':'a'*64,'role':'development','original_width':1000,'original_height':800}]})
            out=a.run(root,'m.json',pin,'s.json',sp,'plan.json',pp,'out.json',p.r.USAGE)
            self.assertEqual(out['selected_original_candidates'],0)
            self.assertEqual(out['preview_gate_schema'],p.SCHEMA_V2)
            s=json.loads((root/'s.json').read_bytes());s['schema']=p.SELECTION
            sp2=self.put(root,'s2.json',s)
            with self.assertRaises(p.h.NasoFieldError):
                a.run(root,'m.json',pin,'s2.json',sp2,'plan.json',pp,'out2.json',p.r.USAGE)
