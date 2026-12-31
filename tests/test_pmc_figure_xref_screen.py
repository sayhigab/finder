import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.pmc_figure_xref_screen import figure_leads, screen


class FigureXrefTest(unittest.TestCase):
    def test_cooccurrence_not_label_and_excludes_direct_caption_match(self):
        raw = b'''<article xmlns:xlink="http://www.w3.org/1999/xlink"><body>
        <sec><p>Acanthurus chirurgus and A. bahianus in this study.
          <xref ref-type="fig" rid="a b c missing">figures 1-3</xref></p>
          <p>Again A. chirurgus <xref ref-type="fig" rid="a">fig 1</xref>.</p>
          <fig id="a"><caption><p>Fish feeding.</p></caption><graphic xlink:href="a.jpg"/></fig>
          <fig id="b"><caption><p>Acanthurus chirurgus.</p></caption></fig>
          <fig id="c"><caption><p>A chart.</p></caption></fig>
          <table-wrap><caption><p>Acanthurus bahianus <xref ref-type="fig" rid="d">Figure 4</xref></p></caption></table-wrap>
          <fig id="d"><caption><p>Map.</p></caption></fig>
          <p>Acanthurus bahianus <xref ref-type="bibr" rid="d">reference</xref></p>
        </sec></body><back><ref-list><p>Acanthurus bahianus <xref ref-type="fig" rid="d"/></p></ref-list></back></article>'''
        rows = figure_leads(raw, 'Acanthurus', ['chirurgus', 'bahianus'])
        self.assertEqual([x['figure_id'] for x in rows], ['a', 'c'])
        self.assertEqual(rows[0]['paragraph_name_hits'], ['bahianus', 'chirurgus'])
        self.assertEqual(len(rows[0]['paragraph_sha256']), 2)
        self.assertEqual(rows[0]['graphics'], ['a.jpg'])
        for row in rows:
            self.assertFalse(row['label_inferred'])
            self.assertFalse(row['photo_verified'])
            self.assertFalse(row['figure_rights_verified'])
            self.assertFalse(row['independence_certified'])

    def test_generic_genus_and_ambiguous_figure_id(self):
        raw = b'''<article><body><p>Mugil liza <xref ref-type="fig" rid="x y"/></p>
        <fig id="x"/><fig id="x"/><fig id="y"/></body></article>'''
        self.assertEqual([r['figure_id'] for r in figure_leads(raw,'Mugil',['liza'])], ['y'])
        with self.assertRaises(ValueError):
            figure_leads(raw, 'Mugil.*', ['liza'])
        with self.assertRaises(ValueError):
            figure_leads(raw, 'Mugil', ['liza', 'liza'])

    def test_manifest_license_and_missing_file(self):
        with TemporaryDirectory() as d:
            p = Path(d)
            (p/'PMC1.xml').write_text('<article><body><p>Mugil liza <xref ref-type="fig" rid="x"/></p><fig id="x"/></body></article>')
            m = {k: {'pmcid':k,'licenses':lic} for k,lic in [('PMC1',['cc by']),('PMC2',['cc by-nc']),('PMC3',['cc0'])]}
            result = screen(m,p,'Mugil',['liza'])
            self.assertEqual(result['counts']['context_leads'],1)
            self.assertEqual(result['counts']['metadata_license_excluded'],1)
            self.assertEqual(result['counts']['xml_unavailable_or_invalid'],1)
            self.assertFalse(result['scientific_validation'])
