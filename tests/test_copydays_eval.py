import importlib.util
import io
from pathlib import Path
import tarfile
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image

spec=importlib.util.spec_from_file_location("evaluate_copydays",
    Path(__file__).resolve().parents[1]/"experiments/evaluate_copydays.py")
copydays=importlib.util.module_from_spec(spec)
spec.loader.exec_module(copydays)


class CopydaysTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)

    def archive(self,name,members):
        path=self.root/name
        data=io.BytesIO()
        Image.new("RGB",(10,10)).save(data,format="JPEG")
        raw=data.getvalue()
        with tarfile.open(path,"w:gz") as tar:
            for key in members:
                member=tarfile.TarInfo(key)
                member.size=len(raw)
                tar.addfile(member,io.BytesIO(raw))
        return path

    def test_archive_aliases_and_count(self):
        ar=self.archive("one.tar.gz",["200100.jpg","200000.jpg"])
        samples=copydays.read_archive(ar,self.root/"out",2,"train")
        self.assertEqual([s.group for s in samples],["2000","2001"])
        self.assertTrue(all(s.path.name.startswith("image-") for s in samples))
        bad=self.archive("two.tar.gz",["200100.jpg"])
        with self.assertRaisesRegex(ValueError,"number"):
            copydays.read_archive(bad,self.root/"bad",2,"train")

    def test_reject_unsafe_and_duplicate_names(self):
        for i,members in enumerate([["../200100.jpg"],["200100.jpg","200100.jpg"],["other.png"]]):
            ar=self.archive(f"bad{i}.tar.gz",members)
            with self.assertRaisesRegex(ValueError,"unsafe"):
                copydays.read_archive(ar,self.root/f"bad{i}",2,"train")
        self.assertFalse((self.root/"200100.jpg").exists())

    def test_labelled_correspondence(self):
        sample=lambda group:SimpleNamespace(group=group)
        refs=[sample("one"),sample("two")]
        queries=[sample("one"),sample("one"),sample("two")]
        targets=copydays.labelled_pairs(refs,queries)
        self.assertEqual(targets,{(1,3),(1,4),(2,5)})
        result=copydays.measure({(1,3),(2,3),(1,4)},targets,6)
        self.assertEqual(result["labelled_match_candidates"],2)
        self.assertEqual(result["other_reference_candidates"],1)
        self.assertAlmostEqual(result["recall_on_benchmark"],2/3)
        self.assertEqual(result["equal_source_recall"],.5)
        self.assertIsNone(copydays.measure(set(),targets,6)["precision_on_benchmark"])
        with self.assertRaisesRegex(ValueError,"Ambiguous"):
            copydays.labelled_pairs([refs[0],refs[0]],queries)
        with self.assertRaisesRegex(ValueError,"lacks"):
            copydays.labelled_pairs(refs,[sample("three")])

    def test_actual_index_and_exhaustive(self):
        refs=copydays.read_archive(self.archive("ref.tar.gz",["200000.jpg","200100.jpg"]),
                                   self.root/"refs",2,"train")
        queries=copydays.read_archive(self.archive("query.tar.gz",["200001.jpg","200101.jpg"]),
                                      self.root/"queries",2,"test")
        results=copydays.evaluate(refs,queries)
        for method in ("dhash","phash"):
            self.assertTrue(results[method]["index_exact_set_verified"])
            self.assertEqual(results[method]["candidates"],4)
            self.assertEqual(results[method]["precision_on_benchmark"],.5)
        with patch.object(copydays,"brute_force",return_value=set()):
            with self.assertRaisesRegex(ValueError,"differs"):
                copydays.evaluate(refs,queries)

    def test_reject_unpinned_archive(self):
        ar=self.archive("tiny.tar.gz",["200000.jpg"])
        with self.assertRaisesRegex(ValueError,"fixed input"):
            copydays.experiment(ar,ar)
