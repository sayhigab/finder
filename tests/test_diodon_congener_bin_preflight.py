import unittest,json
from experiments import diodon_congener_bin_preflight as e

class DiodonCongenerTests(unittest.TestCase):
    def test_congener_overlap_disables_automatic_labels(self):
        by={e.NAMES[0]:{'BOLD:A':1},e.NAMES[1]:{'BOLD:B':1},e.NAMES[2]:{'BOLD:B':1},e.NAMES[3]:{'BOLD:A':1}}
        def get(url,params):
            name=params['query'].split(':',2)[2]
            if name not in by:return b'{}'
            return json.dumps({'counts':{'specimens':1},'species':{name:1},'bin_uri':by[name]}).encode()
        r=e.run(get)
        self.assertEqual(r['targets_overlap_with_other_names'][e.NAMES[0]],{e.NAMES[3]:['BOLD:A']})
        self.assertFalse(r['automatic_positive_labels_allowed'])

    def test_bad_summary_rejected(self):
        with self.assertRaises(ValueError):e.read_name(e.NAMES[0],lambda u,p:b'{"counts":{"specimens":2},"species":{"other":2}}')
