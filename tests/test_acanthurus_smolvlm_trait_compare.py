"""Unit guards for the fixed VLM response and appearance comparison."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
try:
    import acanthurus_smolvlm_trait_compare as t
finally:
    sys.path.pop(0)


class SmolVlmTraitComparisonTests(unittest.TestCase):
    def test_counterbalanced_answer_order(self):
        for part in t.p.REGIONS:
            _, first = t.prompt(part)
            _, second = t.prompt(part, True)
            self.assertEqual(first['A'], second['B'])
            self.assertEqual(first['B'], second['A'])
            self.assertEqual(t.settle(t.parse_answer('A', first), t.parse_answer('B', second)), first['A'])
            self.assertEqual(t.settle(t.parse_answer('A', first), t.parse_answer('A', second)), 'order_disagreement')
            self.assertEqual(t.settle(t.parse_answer('D', first), t.parse_answer('D', second)), 'unknown')

    def test_nonliteral_response_fails_closed(self):
        _, mapping = t.prompt('caudal_posterior')
        for answer in ('A.', 'A because it is yellow', 'a', 'A\nB', ''):
            self.assertEqual(t.parse_answer(answer, mapping), 'invalid')
        self.assertEqual(t.settle('invalid', 'yellow_orange'), 'invalid')

    def test_agreement_and_unknown_are_not_species_labels(self):
        c = t.metrics_one('caudal_posterior', ('unknown','unknown'), 'yellow_orange', 'yellow_orange', 'yellow_orange')
        self.assertEqual(c['applicable_agreement'], 0)
        self.assertEqual(c['colour_choice_with_unresolved_state'], 1)
        self.assertEqual(c['vlm_nominal_matches'], 0)
        c = t.metrics_one('dorsal_margin', ('light_blue_or_white_margin', 'light_blue_or_white_margin'),
                          'orange_red', 'light_blue_white', 'light_blue_white')
        self.assertEqual(c['applicable_agreement'], 1)
        self.assertEqual(c['vlm_nominal_matches'], 1)
        self.assertEqual(c['baseline_nominal_matches'], 0)
        c = t.metrics_one('caudal_posterior', ('yellow_or_orange_edge', 'other'),
                          'yellow_orange', 'yellow_orange', 'unknown')
        self.assertEqual(c['reader_disagreement'], 1)
        self.assertEqual(c['order_disagreement'], 1)
        self.assertEqual(c['applicable_agreement'], 0)

if __name__ == '__main__':
    unittest.main()
