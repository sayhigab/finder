import csv
import io
import math
import unittest

from experiments.mirror_fish_axis_screen import ANCHORS, METHODS, PARTS, VIEWS, compare, parse_csv, summarize, evaluate


def specimen():
    return dict(head=(0.,0.), mid=(5.,0.), tail_neck=(8.,0.), fork=(10.,0.))


class MirrorFishScreenTests(unittest.TestCase):
    def test_axis_rotation_and_oracle_direction(self):
        p = specimen()
        for theta in (0, math.pi/2, math.pi, 0.3):
            c,s=math.cos(theta), math.sin(theta)
            q={k:(x*c-y*s+20,x*s+y*c+20) for k,(x,y) in p.items()}
            self.assertTrue(all(all(out[0]) for out in compare(q).values()))

    def test_bad_tail_neck_is_not_relabelled(self):
        p=specimen();p['tail_neck']=(5.1,0.)
        self.assertTrue(all(not out[0][2] and not out[1] for out in compare(p).values()))

    def test_missing_or_degenerate(self):
        p=specimen();p.pop('fork')
        self.assertIsNone(compare(p))
        p=specimen();p['fork']=p['head']
        self.assertTrue(all(out[1] and not any(out[0]) for out in compare(p).values()))

    def test_axis_tie_not_guessed(self):
        p=dict(zip(ANCHORS,[(0.,0.),(0.,1.),(1.,0.),(1.,1.)]))
        r=compare(p)
        self.assertTrue(r[METHODS[0]][1]);self.assertTrue(r[METHODS[1]][1]);self.assertFalse(r[METHODS[2]][1])

    def test_macro_session_and_view_disagreement(self):
        yes=compare(specimen());p=specimen();p['tail_neck']=(5.,0.);no=compare(p)
        s=summarize([('many',yes)]*10+[('one',no)])
        self.assertEqual(s['methods'][METHODS[0]]['qualified_session_macro'],.5)
        self.assertEqual(s['methods'][METHODS[0]]['qualified_views'],10)
        r=evaluate([('train',{})],[('test',{'main':specimen(),'top':p,'right':{}})])
        self.assertEqual(r['frames_by_eligible_views']['2'],1)
        self.assertEqual(r['frames_with_qualification_disagreement'][METHODS[0]],1)
        with self.assertRaises(ValueError): evaluate([('test',{})],[('test',{})])

    def test_csv_header_and_half_missing(self):
        rows=[['scorer']+['s']*102,['bodyparts']+[f'{p}_{v}' for v in VIEWS for p in PARTS for _ in (0,1)],
              ['coords']+['x','y']*51,['labeled-data/g/img001.png']+['']*102]
        def raw():
            f=io.StringIO();csv.writer(f).writerows(rows);return f.getvalue().encode()
        self.assertEqual(parse_csv(raw(),1),[('g',dict.fromkeys(VIEWS,{}))])
        rows[-1][1]='1'
        with self.assertRaises(ValueError):parse_csv(raw(),1)
        rows[-1][2]='nan'
        with self.assertRaises(ValueError):parse_csv(raw(),1)
        rows[-1][2]='2'
        self.assertEqual(parse_csv(raw(),1)[0][1]['main']['chin_tip'],(1.,2.))

if __name__=='__main__': unittest.main()
