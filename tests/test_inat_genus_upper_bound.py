"""Regression tests of a metadata-only upper-bound screen."""
import json
import unittest
from experiments.inat_genus_upper_bound import scan, reconcile


def row(i, name, count, rank='species'):
    return {'taxon': {'id': i, 'name': name, 'rank': rank}, 'count': count}


def response(total, *rows):
    return json.dumps({'total_results': total, 'results': list(rows)}).encode()


class InatGenusUpperBoundTests(unittest.TestCase):
    def test_separate_query_sizes_and_subfloor(self):
        a, b, c, d = row(1, 'Acanthurus bahianus', 24), row(2, 'Acanthurus chirurgus', 20), row(3, 'Stegastes fuscus', 19), row(4, 'Stegastes variabilis', 4)
        first = scan(lambda page, size: response(4, a, b, c, d), floor=20, page_size=4)
        second = scan(lambda page, size: response(4, *[a, b, c, d][(page-1)*size:page*size]), floor=20, page_size=2)
        self.assertEqual(first['candidates'], second['candidates'])
        result = reconcile(first, second)
        self.assertEqual(result['candidate_species'], 2)
        self.assertEqual(set(result['genera_with_2_plus_nominal_candidates']), {'Acanthurus'})
        self.assertFalse(result['captures_verified'])
        self.assertFalse(result['model_eligible'])

    def test_repeated_taxa_or_sort_violation_not_complete(self):
        a, b = row(1, 'Acanthurus bahianus', 21), row(2, 'Acanthurus chirurgus', 22)
        for bad in ((a,a), (a,b)):
            with self.assertRaises(ValueError):
                scan(lambda page, size: response(2,*bad), floor=20,page_size=2)

    def test_changed_total_or_truncated_page(self):
        a = row(1, 'Acanthurus bahianus', 23)
        with self.assertRaises(ValueError):
            scan(lambda page, size: response(3,a),floor=20,page_size=2)
        with self.assertRaises(ValueError):
            scan(lambda page, size: response(page+2,a),floor=20,page_size=1)

    def test_rank_and_query_conflicts(self):
        a, b = row(1, 'Acanthurus', 40, 'genus'), row(2, 'Acanthurus bahianus', 20)
        first=scan(lambda page,size:response(2,a,b),floor=20,page_size=2)
        self.assertEqual(len(first['candidates']),1)
        second=scan(lambda page,size:response(2,a,row(2,'Acanthurus bahianus',21)),floor=20,page_size=2)
        with self.assertRaises(ValueError): reconcile(first,second)


if __name__ == '__main__': unittest.main()
