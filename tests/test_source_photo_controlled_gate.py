"""Synthetic regressions for explicitly separate controlled-lateral triage."""
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from PIL import Image
from finder_audit import source_photo_controlled_gate as g
from finder_audit import source_photo_preview_gate as p


class ControlledGateTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)

    def put(self, name, data):
        path=self.root/name;path.write_bytes(data);path.chmod(0o600)
        return hashlib.sha256(data).hexdigest()

    def row(self,i):
        b=io.BytesIO();Image.new('RGB',(400,300),(i,2,3)).save(b,'PNG');data=b.getvalue();name=f'preview{i}.png'
        return {'record_id':f'row{i}','preview_file':name,'preview_sha256':self.put(name,data),'preview_bytes':len(data),
                'reviews':[{'reviewer':rev,'environment':'controlled','condition':'apparently_intact',
                            'handling':'none_observed','focal':'unambiguous','pose':'lateral','box':[100,180,900,700],
                            'marker_status':'localized_complete','marker_boxes':[[0,0,1000,100],[0,850,1000,1000]]}
                           for rev in ('reader-a','reader-b')]}

    def run_rows(self,rows,output='selection.json'):
        raw=json.dumps({'schema':g.SCHEMA,'usage':g.r.USAGE,'rows':rows}).encode()
        pin=self.put('manifest.json',raw)
        return g.run(self.root,'manifest.json',pin,g.r.USAGE,output)

    def test_spatial_clearance_and_strict_pose_modality(self):
        rows=[self.row(i) for i in range(1,10)]
        rows[1]['reviews'][1]['marker_boxes'].append([800,705,900,800]) # fixed margin
        rows[2]['reviews'][0]['marker_boxes'].append([300,200,500,300]) # on subject
        rows[3]['reviews'][1]['environment']='natural_underwater'
        rows[4]['reviews'][1]['pose']='oblique'
        rows[5]['reviews'][1]['condition']='unknown'
        rows[6]['reviews'][1]['handling']='held_or_handled'
        rows[7]['reviews'][1]['marker_status']='unknown_or_unlocalized'
        rows[8]['reviews'][1]['marker_status']='none_visible';rows[8]['reviews'][1]['marker_boxes']=[]
        out=self.run_rows(rows)
        self.assertEqual(out['primary_reason_counts'],{'accepted_controlled_preview':1,'quarantine_marker_near_focal':2,
            'context_environment':1,'context_pose':1,'context_condition':1,'context_handling':1,
            'quarantine_unknown_marker':1,'quarantine_marker_disagreement':1})
        sel=json.loads((self.root/'selection.json').read_bytes())
        self.assertEqual(sel['schema'],g.SELECTION);self.assertEqual(len(sel['rows']),1)
        self.assertFalse(sel['model_eligible']);self.assertFalse(sel['marker_absence_certified']);self.assertFalse(sel['preservation_verified'])
        self.assertEqual((self.root/'selection.json').stat().st_mode&0o777,0o600)
        # The controlled schema can never be parsed by the natural field gate.
        with self.assertRaises(g.h.NasoFieldError):p.manifest((self.root/'manifest.json').read_bytes())

    def test_none_visible_geometry_and_tamper(self):
        rows=[self.row(i) for i in range(1,5)]
        for x in rows[0]['reviews']: x['marker_status']='none_visible';x['marker_boxes']=[]
        rows[1]['reviews'][1]['reviewer']='READER-A'
        rows[2]['reviews'][1]['box']=[0,0,200,200]
        rows[3]['reviews'][0]['box']=None
        out=self.run_rows(rows)
        self.assertEqual(out['primary_reason_counts'],{'accepted_controlled_preview':1,'quarantine_same_reviewer':1,'context_iou':1,'context_missing_box':1})
        m=(self.root/'manifest.json').read_bytes();pin=hashlib.sha256(m).hexdigest()
        with self.assertRaises(g.h.NasoFieldError):g.run(self.root,'manifest.json','0'*64,g.r.USAGE,'other.json')
        self.put(rows[0]['preview_file'],b'tamper')
        with self.assertRaises(g.h.NasoFieldError):g.run(self.root,'manifest.json',pin,g.r.USAGE,'other.json')
        self.assertFalse((self.root/'other.json').exists())

    def test_invalid_marker_declarations_and_bounds(self):
        for kind,boxes in [('none_visible',[[0,0,1,1]]),('localized_complete',[]),('localized_complete',[[False,0,1,1]]),
                           ('localized_complete',[[0,0,1001,1000]]),('localized_complete',[[0,0,1,1]]*33)]:
            row=self.row(1);row['reviews'][0]['marker_status']=kind;row['reviews'][0]['marker_boxes']=boxes
            with self.assertRaises(g.h.NasoFieldError):self.run_rows([row],None)

    def test_independent_condition_and_marker_guards(self):
        # A known handled-documentary preview had both uncertain tail
        # condition and a near-subject measurement tool. A forgotten marker
        # must not turn that uncertain outline into an accepted preview, and
        # assuming intactness must not bypass its spatial marker guard.
        rows=[self.row(i) for i in range(1,4)]
        for row in rows:
            for review in row['reviews']:
                review['condition']='unknown'
                review['marker_boxes']=[[50,10,820,350]]
        for review in rows[1]['reviews']:
            review['marker_status']='none_visible';review['marker_boxes']=[]
        for review in rows[2]['reviews']:
            review['condition']='apparently_intact'
        out=self.run_rows(rows)
        self.assertEqual(out['primary_reason_counts'],
                         {'context_condition':2,'quarantine_marker_near_focal':1})
        self.assertEqual(out['accepted_previews'],0)
        selection=json.loads((self.root/'selection.json').read_bytes())
        self.assertEqual(selection['rows'],[])
        self.assertFalse(selection['model_eligible'])

    def test_pixel_rounding_boundary(self):
        self.assertEqual(g.pixel_rect([1,1,999,999],(401,301)),(0,0,401,301))
        self.assertTrue(g.intersect_or_touch((0,0,10,10),(10,10,20,20)))
        self.assertFalse(g.intersect_or_touch((0,0,10,10),(11,0,20,20)))


if __name__=='__main__':unittest.main()
