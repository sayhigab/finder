import json
import tempfile
import unittest
from pathlib import Path

from experiments.datacite_media_leads import screen


CC_BY = [{"rightsIdentifier": "cc-by-4.0",
          "rightsUri": "https://creativecommons.org/licenses/by/4.0/legalcode"}]


def row(suffix, rights=None, resource="Image", relation=None, target=None):
    key = "10.1234/" + suffix
    links = [] if not relation else [{"relatedIdentifierType": "DOI",
        "relatedIdentifier": "10.1234/" + target, "relationType": relation}]
    return {"id": key, "attributes": {"doi": key,
        "types": {"resourceTypeGeneral": resource}, "rightsList": rights or [],
        "relatedIdentifiers": links}}


class DataCiteLeadTests(unittest.TestCase):
    def run_screen(self, *pages):
        with tempfile.TemporaryDirectory() as d:
            files = []
            for i, (rows, total) in enumerate(pages):
                p = Path(d) / f"{i}.json"
                p.write_text(json.dumps({"data": rows, "meta": {"total": total}}))
                files.append(p)
            return screen(files)

    def test_version_dedup_and_no_label_promotion(self):
        a = row("a", CC_BY, relation="HasVersion", target="b")
        b = row("b", CC_BY, relation="IsVersionOf", target="a")
        result = self.run_screen(([a, b], 2), ([b], 1))
        self.assertEqual(result["unique_doi_records"], 2)
        self.assertEqual(result["counts"]["permissive_media_metadata_groups"], 1)
        self.assertFalse(result["groups"][0]["gallery_eligible"])
        self.assertFalse(result["groups"][0]["identity_verified"])

    def test_conflicting_license_and_article_relation(self):
        a = row("a", CC_BY, relation="HasVersion", target="b")
        b = row("b", [{"rightsUri": "info:eu-repo/semantics/openAccess"}])
        c = row("c", CC_BY, relation="IsPartOf", target="a")
        result = self.run_screen(([a, b, c], 6))
        self.assertFalse(result["responses"][0]["response_complete"])
        self.assertEqual(result["counts"]["metadata_groups"], 2)
        self.assertFalse(result["groups"][0]["permissive_metadata_only"])
        self.assertEqual(result["counts"]["permissive_media_metadata_groups"], 1)

    def test_invalid_version_link_is_retained_without_inferred_group(self):
        a = row("a", CC_BY)
        a["attributes"]["relatedIdentifiers"] = [{"relatedIdentifierType": "DOI",
            "relatedIdentifier": "", "relationType": "IsVersionOf"}]
        b = row("b", [{"rightsIdentifier": "cc-by-4.0",
            "rightsUri": "https://creativecommons.org/licenses/by/4.0",
            "rights": "Creative Commons Attribution NonCommercial"}])
        result = self.run_screen(([a, b], 2))
        self.assertEqual(result["groups"][0]["invalid_version_link_records"], 1)
        self.assertEqual(result["counts"]["metadata_groups"], 2)
        self.assertFalse(result["groups"][1]["permissive_metadata_only"])

    def test_repeated_metadata_conflicts_and_dataset_type(self):
        a = row("a", CC_BY)
        b = row("a", CC_BY, resource="Dataset")
        c = row("c", [{"rightsIdentifier": "cc-by-4.0",
                        "rightsUri": "https://creativecommons.org/licenses/by-nc/4.0"}],
                relation="HasVersion", target="unseen")
        result = self.run_screen(([a, c], 2), ([b], 1))
        self.assertFalse(result["groups"][0]["metadata_media_only"])
        self.assertFalse(result["groups"][1]["permissive_metadata_only"])
        self.assertEqual(result["groups"][1]["unresolved_version_links"], ["10.1234/unseen"])
        self.assertEqual(result["new_independent_samples"], 0)


if __name__ == "__main__":
    unittest.main()
