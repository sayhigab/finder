import unittest
from experiments.fish_part_competing_body import classify, count


class CompetingBodyTests(unittest.TestCase):
    def setUp(self):
        self.heads = [(.12,.4,.22,.6)]
        self.tails = [(.75,.4,.95,.6)]
        self.body = (.1,.3,.98,.7)

    def check(self, rival, expected):
        row = classify(self.heads,self.tails,[self.body,rival],(1000,500))[0]
        self.assertTrue(row['C'])
        self.assertEqual((row['D'],row['E'],row['F'],row['category']),expected)

    def test_center_only_veto_possible(self):
        self.check((.84,.49,.86,.51),(False,True,False,'D_only'))

    def test_partial_only_veto(self):
        self.check((.90,.35,.99,.65),(True,False,False,'E_only'))

    def test_both_veto(self):
        self.check((.83,.35,.99,.65),(False,False,False,'both'))

    def test_no_competitor(self):
        self.check((.20,.75,.85,.99),(True,True,True,'F_retained'))

    def test_no_pair_preserved(self):
        rows=classify(self.heads,[],[self.body],(1000,500))
        self.assertIsNone(rows[0]['pair'])
        self.assertEqual(count(rows)['F'],0)
        self.assertEqual(count(rows)['C_refused'],1)

    def test_shared_part_already_refused_in_C(self):
        rows=classify(self.heads,self.tails,[self.body,(.7,.35,.99,.65)],(1000,500))
        self.assertFalse(rows[0]['C'])
        self.assertFalse(rows[0]['F'])


if __name__ == '__main__':
    unittest.main()
