import unittest
from finder_audit import f4k_trajectory_preflight as f


def raw(rows):
    return ("file_name,cluster_id\n" + "\n".join(rows) + "\n").encode()


class F4KPreflightTests(unittest.TestCase):
    def test_track_split_preserves_mixed_labels_and_replay(self):
        lines = [f"00000000001_{i:05d},{8 if i%2 else 14}" for i in range(1, 80)]
        lines += [f"{i:011d}_{100+i:05d},8" for i in range(2, 50)]
        data = raw(lines)
        out = f.run(data, f.digest(data))
        self.assertEqual(out["multi_cluster_trajectory_tokens"], 1)
        self.assertEqual(out["rows"], 127)
        self.assertGreater(out["strategies"]["row_hash"]["cross_split_tracks"], 0)
        for k in ("trajectory_hash", "trajectory_class_balanced"):
            s = out["strategies"][k]
            self.assertEqual(s["cross_split_tracks"], 0)
            self.assertEqual(sum(s["tracks_per_split"].values()), out["trajectory_tokens"])
        replay = raw(list(reversed(lines)))
        replay_out = f.run(replay, f.digest(replay))
        self.assertEqual(out["strategies"], replay_out["strategies"])
        self.assertFalse(out["model_eligible"])

    def test_source_has_two_tracking_token_widths(self):
        data = raw(["00000000001_00001,8", "123456789012_00002,14"])
        out = f.run(data, f.digest(data))
        self.assertEqual(out["trajectory_tokens"], 2)

    def test_bad_rows_and_digest(self):
        for lines in (["00000000001_00001,8", "00000000002_00001,8"],
                      ["00000000001_00000,8"], ["00000000001_00001,24"], ["bad,1"]):
            data = raw(lines)
            with self.assertRaises(ValueError):
                f.run(data, f.digest(data))
        with self.assertRaises(ValueError):
            f.run(raw(["00000000001_00001,8"]), "0"*64)


if __name__ == "__main__":
    unittest.main()
