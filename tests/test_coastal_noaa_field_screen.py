import unittest
from experiments.coastal_contingency.noaa_field_screen import HEADER, summarize


class CoastalNOAAFieldTest(unittest.TestCase):
    def test_station_is_not_frame_or_file_and_genus_cannot_be_species(self):
        labels = ['LUTJANUS-159791', 'LUTJANUSANALIS-159792']
        rows = [HEADER, ('a.csv', labels[0], 's1', 900),
                ('a.csv', labels[1], 's1', 17),
                ('b.csv', labels[1], 's1', 31),
                ('c.csv', labels[1], 's2', 1)]
        got = summarize(rows, labels, ('Lutjanus analis', 'Lutjanus jocu'))
        self.assertEqual(got['candidates']['Lutjanus analis'],
                         dict(exact_label=labels[1], annotations=49, files=3, station_field_proxies=2))
        self.assertEqual(got['candidates']['Lutjanus jocu'],
                         dict(exact_label=None, annotations=0, files=0, station_field_proxies=0))
        self.assertFalse(got['independence_certified'])
        self.assertEqual(got['brazilian_groups_verified'], 0)

    def test_duplicate_and_bad_counts_fail_closed(self):
        label = 'LUTJANUSANALIS-159792'
        row = ('a.csv', label, 's1', 1)
        for rows in ([HEADER, row, row], [HEADER, ('a.csv', label, 's1', 1.5)],
                     [HEADER, ('a.csv', label, None, 1)], [('wrong',), row]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                summarize(rows, [label], ('Lutjanus analis',))
        with self.assertRaises(ValueError):
            summarize([HEADER, row], [label, 'LUTJANUSANALIS-1'], ('Lutjanus analis',))
