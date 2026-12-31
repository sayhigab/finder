import json
import unittest
from unittest.mock import patch
from experiments import diodon_bold_pair_preflight as p

class DiodonBoldTests(unittest.TestCase):
    def test_exact_taxon_and_region_queries(self):
        def fetch(url,q):
            name=q['name'];key=p.SPECIES[name]
            return json.dumps({'scientificName':name+' Linnaeus, 1758','matchType':'EXACT','status':'ACCEPTED','rank':'SPECIES','usageKey':key}).encode()
        with patch.object(p.bold,'run_cell',side_effect=lambda read,name,key,region:{'name':name,'region':region}) as run:
            out=p.run(fetch)
        self.assertEqual(run.call_count,4)
        self.assertEqual(len(out['cells']),4)
        self.assertFalse(out['model_eligible'])
        self.assertFalse(out['pixels_fetched'])

    def test_invalid_match_prevents_source_query(self):
        with patch.object(p.bold,'run_cell') as run:
            with self.assertRaises(ValueError):p.run(lambda u,q:b'{"matchType":"FUZZY"}')
        run.assert_not_called()
