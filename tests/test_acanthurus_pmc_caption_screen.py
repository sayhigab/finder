from pathlib import Path
import tempfile
import unittest
from experiments.acanthurus_pmc_caption_screen import figure_candidates, screen


class CaptionScreenTest(unittest.TestCase):
    def test_name_hits_not_images_or_rights(self):
        raw = b'''<article xmlns:xlink="http://www.w3.org/1999/xlink"><body>
<fig id="A"><caption><p><italic>Acanthurus</italic> <italic>chirurgus</italic> and A. bahianus.</p></caption><graphic xlink:href="figure.png"/><attrib>Other contributor</attrib></fig>
<fig id="B"><caption><p>Acanthurus chirurguslike is not a full epithet.</p></caption></fig>
<fig id="C"><caption><p>Chromosomes of A. coeruleus.</p></caption><graphic xlink:href="chromosomes.png"/></fig>
</body></article>'''
        count, hits = figure_candidates(raw)
        self.assertEqual(count, 3)
        self.assertEqual(len(hits), 2)
        self.assertEqual(hits[0]['species_name_hits'], ['bahianus', 'chirurgus'])
        self.assertEqual(hits[0]['full_binomial_hits'], ['chirurgus'])
        self.assertEqual(hits[0]['graphics'], ['figure.png'])
        self.assertTrue(hits[0]['explicit_credit_or_permissions_node'])
        for hit in hits:
            self.assertFalse(hit['photo_verified'])
            self.assertFalse(hit['figure_rights_verified'])
            self.assertFalse(hit['independence_certified'])

    def test_metadata_exclusions_and_missing_xml(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p/'PMC1.xml').write_text('<article><fig><caption>Acanthurus bahianus</caption></fig></article>')
            (p/'PMC2.xml').write_text('<article><fig><caption>Acanthurus bahianus</caption></fig></article>')
            records = {k: {'pmcid': k, 'licenses': lic} for k, lic in [('PMC1', ['cc by']), ('PMC2', ['cc by-nc']), ('PMC3', ['cc0']), ('PMC4', ['cc by', 'cc by-nc'])]}
            result = screen(records, p)
            self.assertEqual(result['counts']['metadata_license_excluded'], 2)
            self.assertEqual(result['counts']['xml_unavailable_or_invalid'], 1)
            self.assertEqual(result['counts']['caption_candidates'], 1)
            self.assertFalse(result['scientific_validation'])

    def test_bad_article_or_locator(self):
        with self.assertRaises(ValueError):
            figure_candidates(b'<html/>')
        with self.assertRaises(ValueError):
            screen({'../other': {'pmcid': '../other', 'licenses': ['cc by']}}, Path('.'))


if __name__ == '__main__':
    unittest.main()
