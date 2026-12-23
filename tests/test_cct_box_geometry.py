import json
from pathlib import Path
import tempfile
import unittest

from finder_audit.coco_camtrap import audit_coco_camtrap, _box_state, _dimension_state


class BoxGeometryTests(unittest.TestCase):
    def test_coordinate_and_dimension_boundaries(self):
        full = {"width": 100, "height": 50}
        cases = [
            ({}, full, "absent"),
            ({"bbox": None, "bbox_relative": [0, 0, 1, 1]}, full, "conflicting_fields"),
            ({"bbox": [0, 0, 100, 50]}, full, "valid_absolute"),
            ({"bbox_relative": [.1, .2, .9, .8]}, full, "valid_relative"),
            ({"bbox_relative": [.1, .2, .900001, .8]}, full, "out_of_bounds"),
            ({"bbox": [99, 49, 2, 1]}, full, "out_of_bounds"),
            ({"bbox": [0, 0, 1, 1]}, {}, "missing_dimensions"),
            ({"bbox": [100, 0, 1, 1]}, {"width": 100}, "out_of_bounds"),
            ({"bbox_relative": [0, 0, 1, 1]}, {}, "relative_without_dimensions"),
            ({"bbox_relative": [0, 0, 2, 1]}, {}, "out_of_bounds"),
            ({"bbox_relative": [0, 0, 1, 1]}, {"width": True}, "invalid_dimensions"),
            ({"bbox": [0, 0, 1, 1]}, {"width": 0, "height": 1}, "invalid_dimensions"),
            ({"bbox": [0, 0, 1, 1]}, {"width": 1.0, "height": 1}, "invalid_dimensions"),
            ({"bbox": [0, 0, 10**400, 1]}, full, "out_of_bounds"),
        ]
        for coords in (None, [], [0,0,1], [0,0,1,1,1], ["0",0,1,1],
                       [False,0,1,1], [-1,0,1,1], [0,0,0,1],
                       [0,0,-1,1], [0,0,float("nan"),1], [0,0,float("inf"),1]):
            cases.append(({"bbox": coords}, full, "invalid_coordinates"))
        for annotation, image, expected in cases:
            with self.subTest(annotation=annotation, image=image):
                self.assertEqual(_box_state(annotation, image, _dimension_state(image)), expected)

    def test_aggregate_preserves_scope_and_never_opens_images(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"meta.json"
            data = {"images": [
                {"id": "a", "file_name": "PRIVATE.jpg", "width": 12, "height": 10},
                {"id": "b", "file_name": "missing.jpg"},
                {"id": "c", "file_name": "PRIVATE2.jpg", "width": 12, "height": 10},
                {"id": "d", "file_name": "invalid.jpg", "width": -1}],
                "categories": [{"id": 1, "name": "PRIVATE_TAXON"}],
                "annotations": [
                    {"id": "1", "image_id": "a", "category_id": 1, "bbox": [0,0,2,2], "sequence_level_annotation": False},
                    {"id": "2", "image_id": "a", "category_id": 1, "bbox": [2,2,2,2], "sequence_level_annotation": False},
                    {"id": "3", "image_id": "c", "category_id": 1, "bbox": [0,0,2,2], "sequence_level_annotation": True},
                    {"id": "4", "image_id": "b", "category_id": 1, "bbox_relative": [0,0,1,1]},
                    {"id": "5", "image_id": "d", "category_id": 1, "bbox": [0,0,1,1]}]}
            p.write_text(json.dumps(data))
            original = p.read_bytes()
            r = audit_coco_camtrap(p)
            g = r["box_geometry"]
            self.assertEqual(g["image_dimensions"], {"declared": 2, "missing": 1, "invalid": 1})
            self.assertEqual(sum(g["annotation_states"].values()), 5)
            self.assertEqual(g["annotation_states"]["valid_absolute"], 3)
            self.assertEqual(g["states_by_annotation_scope"]["sequence"]["valid_absolute"], 1)
            self.assertEqual(g["states_by_annotation_scope"]["unspecified"]["relative_without_dimensions"], 1)
            self.assertEqual(g["images_with_bounded_boxes"], 2)
            self.assertEqual(g["images_with_explicit_image_level_bounded_boxes"], 1)
            self.assertNotIn("PRIVATE", json.dumps(r))
            self.assertEqual(p.read_bytes(), original)
