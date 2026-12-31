"""Documentary integrity, not verification of any image or biological identity."""
import hashlib
import json
from pathlib import Path
import unittest
from collections import defaultdict

from finder_audit.source_photo_catalog_genus_contrast import catalog


class FiniteGenusCatalogProvenance(unittest.TestCase):
    def test_published_catalog_and_provenance_agree(self):
        root = Path(__file__).resolve().parents[1] / 'docs' / 'fish-keys' / 'knowledge'
        data = (root / 'finder-finite-genus-catalog-noronha-v1.json').read_bytes()
        prov = json.loads((root / 'finder-finite-genus-catalog-noronha-v1.provenance.json').read_text(encoding='utf-8'))
        self.assertEqual(hashlib.sha256(data).hexdigest(), prov['catalog_sha256'])
        self.assertFalse(prov['inference_eligible'])
        rows = catalog(data)
        self.assertEqual(len(rows), 127)
        self.assertEqual(len(prov['source_to_accepted']), 129)
        self.assertEqual(set(prov['excluded_nonmarine']), {'Colossoma', 'Oreochromis', 'Poecilia'})
        self.assertEqual(len(prov['accepted_families']), 69)
        self.assertEqual({r['name'] for r in rows if not r['source_checklists']}, {'Mugil', 'Naso', 'Scarus'})
        canonical = defaultdict(list)
        for source_name, mapping in prov['source_to_accepted'].items():
            self.assertIsInstance(source_name, str)
            canonical[mapping['accepted_genus']].append(mapping)
        self.assertEqual(set(canonical), {r['name'] for r in rows})
        for row in rows:
            name = row['name']
            mappings = canonical[name]
            accepted = prov['accepted_genera'][name]
            family = prov['accepted_families'][row['family_name']]
            self.assertEqual({m['aphia_id'] for m in mappings}, {row['aphia_id']})
            self.assertEqual(row['aphia_id'], accepted['aphia_id'])
            self.assertEqual(row['family_name'], accepted['family'])
            self.assertEqual(row['family_aphia_id'], family['aphia_id'])
            self.assertEqual((accepted['class'], accepted['order']), (family['class'], family['order']))
            self.assertEqual(row['source_checklists'], sorted({s for m in mappings for s in m['source_checklists']}))
            self.assertEqual(row['predeclared_contrast'], any(m['predeclared_control'] for m in mappings))


if __name__ == '__main__':
    unittest.main()
