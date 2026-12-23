import unittest

from finder_audit.split_components import summarize_components


class ComponentTests(unittest.TestCase):
    def test_empty_and_no_media(self):
        empty = summarize_components({}, {}, {})
        self.assertEqual(empty["component_count"], 0)
        self.assertIsNone(empty["largest_component_media_fraction"])
        self.assertEqual(empty["split_plan"]["cross_split_components"], 0)
        no_media = summarize_components({"a": {"locationID": "A", "cameraID": "X"}}, {})
        self.assertEqual(no_media["component_count"], 1)
        self.assertEqual(no_media["components_with_images"], 0)
        self.assertIsNone(no_media["largest_component_image_fraction"])

    def test_iterative_union_handles_long_chain(self):
        # 10,000 deployments alternating reused locations and devices.
        deployments = {
            str(i): {"locationID": str(i//2), "cameraID": str((i+1)//2)}
            for i in range(10000)
        }
        r = summarize_components(deployments, {})
        self.assertEqual(r["component_count"], 1)
        self.assertEqual(r["largest_component_deployments"], 10000)
        self.assertEqual(r["deployments_missing_location_or_device_id"], 0)
