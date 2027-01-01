import importlib.util
from pathlib import Path
import tempfile
import unittest

SPEC=importlib.util.spec_from_file_location("fish_source_research_index",
    Path(__file__).resolve().parents[1]/"experiments"/"fish_source_research_index.py")
study=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(study)


class FishSourceResearchIndexTest(unittest.TestCase):
    def test_doi_and_url_leads_are_not_media_identity(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/"reports").mkdir()
            (root/"ACANTHURUS_TEST.md").write_text(
                "[paper](https://doi.org/10.1234/AbC(1)).\n"
                "See [page](https://Example.org/path?x=1#figure).\n"
                "DOI 10.9876/example-a.\n"
                "See 10.9876/example-a.s001 for the supplement.\n",encoding="utf-8")
            (root/"reports"/"SUP-NASO-X.md").write_text(
                "https://dx.doi.org/10.1234/ABC%281%29\n",encoding="utf-8")
            (root/"OTHER.md").write_text("10.9876/ignored",encoding="utf-8")
            got=study.lookup(root,["doi:10.1234/abc(1)",
                "https://example.org/path?x=1#plate","https://example.org/path?x=2",
                "10.9876/example-a","10.9876/example-a2","10.9876/ignored"])
            self.assertEqual(got["documents_scanned"],2)
            self.assertEqual([r["review_lead"] for r in got["results"]],
                             [True,True,False,True,False,False])
            self.assertEqual(got["results"][0]["normalized_source_mentions"],
                [("ACANTHURUS_TEST.md",1),("reports/SUP-NASO-X.md",1)])
            self.assertFalse(got["results"][0]["literal_mentions"])
            self.assertEqual(got["results"][3]["normalized_source_mentions"],
                             [("ACANTHURUS_TEST.md",3)])
            self.assertEqual(len(got["results"][3]["literal_mentions"]),2)
            for k in ("source_accessed","media_identity_certified","licence_certified",
                      "independent_group_certified"):
                self.assertFalse(got[k])

    def test_different_paths_queries_and_suffixes_remain_distinct(self):
        self.assertNotEqual(study.query_keys("https://example.org/one"),
                            study.query_keys("https://example.org/two"))
        self.assertNotEqual(study.query_keys("https://example.org/one?image=1"),
                            study.query_keys("https://example.org/one?image=2"))
        self.assertNotEqual(study.query_keys("10.1234/article"),
                            study.query_keys("10.1234/article.s001"))
        self.assertEqual(study.query_keys("https://DX.DOI.ORG/10.1234/ABC#figure"),
                         {("url","https://dx.doi.org/10.1234/ABC"),("doi","10.1234/abc")})
        for invalid in ("title only","file:///tmp/x","https://name:secret@example.org/path",
                        "https://example.org:4000/path"):
            with self.assertRaises(ValueError):
                study.query_keys(invalid)


if __name__=="__main__":
    unittest.main()
