"""Synthetic checks of the frozen trait comparison's data and counting rules."""
import hashlib
from io import BytesIO
from pathlib import Path
import sys
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
try:
    import acanthurus_biocap_trait_compare as t
finally:
    sys.path.pop(0)


class TraitCompareTest(unittest.TestCase):
    def test_unknown_and_other_never_become_nominal_matches(self):
        for state in ("unknown", "other"):
            c = t.tally("caudal_posterior", (state, state), "yellow_orange", "yellow_orange")
            self.assertEqual(c["applicable_agreement"], 0)
            self.assertEqual(c["agreed_" + state], 1)
            self.assertEqual(c["old_ranked"], 1)
            self.assertEqual(c["biocap_ranked"], 1)
            self.assertEqual(c["biocap_nominal_matches"], 0)

    def test_only_agreement_on_applicable_colour_is_comparable(self):
        c = t.tally("dorsal_margin", ("orange_or_red_margin", "light_blue_or_white_margin"),
                    "orange_red", "light_blue_white")
        self.assertEqual(c["discordance"], 1)
        self.assertEqual(c["applicable_agreement"], 0)
        c = t.tally("dorsal_margin", ("orange_or_red_margin", "orange_or_red_margin"),
                    "light_blue_white", "orange_red")
        self.assertEqual(c["applicable_agreement"], 1)
        self.assertEqual(c["biocap_nominal_matches"], 1)
        self.assertEqual(c["old_nominal_matches"], 0)
        with self.assertRaises(t.h.NasoFieldError):
            t.tally("caudal_posterior", ("orange_or_red_margin", "orange_or_red_margin"), None, None)

    def test_archival_list_requires_exact_pin_and_unique_keys(self):
        content = b'[{"state":"unknown"}]'
        duplicate = b'[{"state":"other","state":"unknown"}]'
        buf = BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("valid.json", content)
            z.writestr("duplicate.json", duplicate)
        with zipfile.ZipFile(buf) as z:
            pin = hashlib.sha256(content).hexdigest()
            self.assertEqual(t.read_json_member(z, "valid.json", pin, array=True), [{"state":"unknown"}])
            with self.assertRaises(t.h.NasoFieldError):
                t.read_json_member(z, "valid.json", "0"*64, array=True)
            with self.assertRaises(t.h.NasoFieldError):
                t.read_json_member(z, "valid.json", pin)
            with self.assertRaises(ValueError):
                t.read_json_member(z, "duplicate.json", hashlib.sha256(duplicate).hexdigest(), array=True)


if __name__ == "__main__":
    unittest.main()
