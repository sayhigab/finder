import hashlib
import importlib.util
import json
import os
import subprocess
import sys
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
            (root/"BR_COASTAL_DOCUMENTARY_SOURCE_TRIAGE.md").write_text(
                "https://doi.org/10.2345/mazzei",encoding="utf-8")
            (root/"SOURCE_PHOTO_TEST.md").write_text(
                "https://example.org/photo",encoding="utf-8")
            (root/"OTHER.md").write_text("10.9876/ignored",encoding="utf-8")
            got=study.lookup(root,["doi:10.1234/abc(1)",
                "https://example.org/path?x=1#plate","https://example.org/path?x=2",
                "10.9876/example-a","10.9876/example-a2","10.9876/ignored",
                "10.2345/mazzei","https://example.org/photo"])
            self.assertEqual(got["schema"], "finder-fish-research-source-lookup-v2")
            self.assertEqual(got["documents_scanned"],4)
            self.assertEqual([r["review_lead"] for r in got["results"]],
                             [True,True,False,True,False,False,True,True])
            self.assertNotIn("private_registry_records", got["results"][0])
            self.assertEqual(got["results"][0]["normalized_source_mentions"],
                [("ACANTHURUS_TEST.md",1),("reports/SUP-NASO-X.md",1)])
            self.assertFalse(got["results"][0]["literal_mentions"])
            self.assertEqual(got["results"][3]["normalized_source_mentions"],
                             [("ACANTHURUS_TEST.md",3)])
            self.assertEqual(len(got["results"][3]["literal_mentions"]),2)
            for k in ("source_accessed","media_identity_certified","licence_certified",
                      "independent_group_certified"):
                self.assertFalse(got[k])

    @unittest.skipUnless(os.name == "posix", "Private manifest requires POSIX")
    def test_private_manifest_cli_counts_and_no_leaks(self):
        # No private original images are needed; only a synthetic manifest
        # conforming to the manifest reader's schema.
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as private:
            root, private_root = Path(d), Path(private).resolve()
            (root/"ACANTHURUS_TEST.md").write_text("Public remark", encoding="utf-8")
            def row(i, **changes):
                base = {"record_id":f"SECRET-ID-{i}", "file":f"SECRET-FILE-{i}.jpg",
                    "sha256":"a"*64, "bytes":1, "source_page":"https://example.invalid/source",
                    "asset_url":"https://secret.invalid/asset", "document_url":None,
                    "document_sha256":None, "document_page":None, "panel":None,
                    "photo_credit":"SECRET CREDIT", "license":"CC-BY-4.0",
                    "license_url":"https://creativecommons.org/licenses/by/4.0/",
                    "license_evidence":"10.7777/secret-licence",
                    "rights_evidence_url":"https://secret.invalid/rights",
                    "rights_state":"verified_declared",
                    "taxon":{"name":"Acanthurus coeruleus","rank":"species",
                             "reference":"Daros 2012 DOI 10.15560/8.3.349","basis":"article_label"},
                    "modality":"controlled_preserved","source_event":"SECRET EVENT",
                    "voucher":"SECRET VOUCHER","capture_group":None,"duplicate_group":None,
                    "reviews":[{"reviewer":"SECRET REVIEWER","method":"human",
                                "observations":"10.7777/private-annotation","unknowns":[]}]}
                base.update(changes)
                return base
            rows = [row(1, source_page="https://doi.org/10.15560/8.3.349",
                        asset_url="https://example.invalid/asset?x=1"),
                    row(2, source_page="https://example.invalid/article",
                        asset_url=None,document_url="https://example.invalid/document",
                        document_sha256="b"*64,document_page=1,panel="SECRET PANEL"),
                    row(3, taxon={"name":"Acanthurus coeruleus","rank":"species",
                                  "reference":"10.15560/8.3.349.s001","basis":"article_label"})]
            raw = json.dumps({"schema":"finder-source-photo-registry-v1",
                "usage":"development_only_not_independent","rows":rows,
                "audit":{"extra":"SECRET AUDIT"}}).encode()
            manifest = private_root/"SECRET-manifest.json"
            manifest.write_bytes(raw)
            manifest.chmod(0o600)
            pin = hashlib.sha256(raw).hexdigest()
            queries = ["doi:10.15560/8.3.349", "https://doi.org/10.15560/8.3.349#plate",
                "10.15560/8.3.349.s001","10.15560/8.3.34",
                "https://example.invalid/asset?x=1#ignored",
                "https://example.invalid/asset?x=12","https://example.invalid/document",
                "https://example.invalid/article", "https://creativecommons.org/licenses/by/4.0/",
                "10.7777/secret-licence","10.7777/private-annotation"]
            flags = ["--private-root",str(private_root),"--registry",manifest.name,
                     "--registry-sha256",pin]
            repo = Path(__file__).resolve().parents[1]
            command = [sys.executable, str(SPEC.origin), "--docs-root", str(root)]
            for q in queries:
                command.extend(["--query",q])
            env = {**os.environ, "PYTHONPATH":str(repo/"src")}
            def cli(args):
                return subprocess.run([*command,*args], env=env, capture_output=True,
                                      text=True, check=False)
            proc = cli(flags)
            self.assertEqual(proc.returncode, 0, proc.stderr)
            result = json.loads(proc.stdout)
            expected = [2,2,1,0,1,0,1,1,0,0,0]
            self.assertEqual([r["private_registry_records"] for r in result["results"]],expected)
            self.assertEqual([r["private_registry_review_lead"] for r in result["results"]],
                             [n > 0 for n in expected])
            self.assertEqual([r["review_lead"] for r in result["results"]], [n > 0 for n in expected])
            for r in result["results"]:
                self.assertFalse(r["normalized_source_mentions"])
                self.assertFalse(r["literal_mentions"])
            for value in ("SECRET",str(private_root),pin,"secret.invalid"):
                self.assertNotIn(value,proc.stdout+proc.stderr)
            for invalid in (flags[:-2],flags[:2],flags[2:],flags[:4]+["--registry-sha256","0"*64]):
                proc = cli(invalid)
                self.assertNotEqual(proc.returncode,0)
                self.assertFalse(proc.stdout)
                for value in ("SECRET",str(private_root),pin,"secret.invalid"):
                    self.assertNotIn(value,proc.stderr)

    def test_markdown_destinations_do_not_include_following_punctuation(self):
        self.assertEqual(study.source_keys(
            "[BaMBa](https://marinebiodiversity.lncc.br/): arquivo"),
            {("url", "https://marinebiodiversity.lncc.br/")})
        self.assertEqual(study.source_keys(
            "[paper](https://doi.org/10.1234/abc(1)): text"),
            {("url", "https://doi.org/10.1234/abc(1)"), ("doi", "10.1234/abc(1)")})
        self.assertEqual(study.source_keys(
            "[encoded](https://dx.doi.org/10.1234/ABC%281%29):"),
            {("url", "https://dx.doi.org/10.1234/ABC%281%29"), ("doi", "10.1234/abc(1)")})
        self.assertEqual(study.source_keys(
            "[query](https://doi.org/10.1234/abc?x=1):"),
            {("url", "https://doi.org/10.1234/abc?x=1")})
        self.assertEqual(study.source_keys(
            "[a](https://example.org/a)[b](https://example.org/b)"),
            {("url", "https://example.org/a"), ("url", "https://example.org/b")})
        self.assertEqual(study.source_keys(
            "[true colon](https://example.org/path?x=v:):"),
            {("url", "https://example.org/path?x=v:")})
        self.assertEqual(study.source_keys("https://example.org/path:"),
            {("url", "https://example.org/path:")})
        self.assertNotEqual(study.query_keys("https://example.org/path?x=v:"),
                            study.query_keys("https://example.org/path?x=v"))
        self.assertEqual(study.source_keys(
            "doi:10.1234/bare(1); [supplement](https://doi.org/10.1234/bare(1).s001):"),
            {("doi", "10.1234/bare(1)"), ("url", "https://doi.org/10.1234/bare(1).s001"),
             ("doi", "10.1234/bare(1).s001")})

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
