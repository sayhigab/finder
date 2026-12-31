"""Synthetic unit controls; no DeepFish or model bytes required."""
import io
import tarfile
import unittest
from unittest.mock import patch

from experiments import deepfish_presence_dev as d


def make_tar(records):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as archive:
        for name, raw in records:
            member = tarfile.TarInfo(name)
            member.size = len(raw)
            archive.addfile(member, io.BytesIO(raw))
    buf.seek(0)
    return tarfile.open(fileobj=buf, mode="r:")


class DeepFishControlTest(unittest.TestCase):
    def test_paired_summary_and_ties(self):
        scores = {("A","valid"): .8, ("A","empty"): .2,
                  ("B","valid"): .3, ("B","empty"): .3}
        result = d.summarize(scores, {k: True for k in scores})
        self.assertEqual(result["positive_greater_within_habitat"], 1)
        self.assertEqual(result["positive_equal_within_habitat"], 1)
        self.assertEqual(result["descriptive_pooled_pairwise_auc"], .875)
        self.assertEqual(result["nonempty_proposals"], {"empty":2,"valid":2})
        scores[("A","valid")] = None
        with self.assertRaises(ValueError):
            d.summarize(scores, {k:True for k in scores})

    def test_published_csv_matches_all_folders(self):
        base = "DeepFish/Classification/"
        files = {
            "train.csv": b"ID,labels\n/123/valid/a,2\n",
            "val.csv": b"ID,labels\n123/empty/b,0\n",
            "test.csv": b"ID,labels\n123/valid/c,1\n",
        }
        images = {base+"123/valid/a.jpg":"valid",
                  base+"123/empty/b.jpg":"empty",
                  base+"123/valid/c.jpg":"valid"}
        with make_tar([(base+k,v) for k,v in files.items()]) as a:
            members = {m.name.rsplit("/",1)[1]:m for m in a}
            self.assertEqual(d.crosscheck_csv(a,members,images),
                             {"train.csv":1,"val.csv":1,"test.csv":1})
            bad = dict(images)
            bad[base+"123/valid/a.jpg"] = "empty"
            with self.assertRaises(ValueError):
                d.crosscheck_csv(a,members,bad)

    def test_archive_rejects_unsafe_path_and_duplicate(self):
        for records in (
            [("DeepFish/../outside",b"x")],
            [("DeepFish/a",b"x"),("DeepFish/a",b"y")],
            [("/DeepFish/a",b"x")],
        ):
            with make_tar(records) as a, self.assertRaises(ValueError):
                d.index_archive(a)

    def test_fixed_selection_key_is_order_independent(self):
        names = ["DeepFish/Classification/1/valid/a.jpg",
                 "DeepFish/Classification/1/valid/b.jpg"]
        self.assertEqual(min(names,key=d.selection_key),min(reversed(names),key=d.selection_key))

    def test_index_requires_complete_published_counts_before_csv(self):
        with make_tar([("DeepFish/Classification/1/valid/a.jpg",b"x")]) as a:
            with patch.object(d,"crosscheck_csv") as cross, self.assertRaises(ValueError):
                d.index_archive(a)
            cross.assert_not_called()

    def test_complete_index_selects_one_per_class_per_habitat(self):
        base = "DeepFish/Classification/"
        records = []
        csv_rows = {"train.csv": ["ID,labels"], "val.csv": ["ID,labels"],
                    "test.csv": ["ID,labels"]}
        for i in range(20):
            for label in ("empty", "valid"):
                for part in ("a", "b"):
                    relative = f"{i}/{label}/{part}"
                    records.append((base+relative+".jpg",relative.encode()))
                    csv_rows[("train.csv", "val.csv", "test.csv")[i % 3]].append(
                        f"{relative},{int(label == 'valid')}")
        for name, lines in csv_rows.items():
            records.append((base+name, ("\n".join(lines)+"\n").encode()))
        with patch.object(d, "EXPECTED", {"empty":40,"valid":40}):
            with make_tar(records) as a:
                pairs, counts, habitats, splits = d.index_archive(a)
            with make_tar(list(reversed(records))) as a:
                reversed_pairs, *_ = d.index_archive(a)
        self.assertEqual((len(pairs), habitats, sum(splits.values())), (40,20,80))
        self.assertEqual(counts, {"empty":40,"valid":40})
        self.assertEqual({k:v.name for k,v in pairs.items()},
                         {k:v.name for k,v in reversed_pairs.items()})
