"""Unit tests for src/vision/static_detector.py."""

import json
import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from src.vision.static_detector import (
    CLASS_COLORS,
    TARGET_CLASSES,
    Detection,
    StaticObjectDetector,
    generate_demo_images,
)


class StaticDetectorTests(unittest.TestCase):
    def test_class_colors_match_prd_contract(self) -> None:
        self.assertEqual(set(CLASS_COLORS.keys()), set(TARGET_CLASSES))
        # Every target class must have a unique BGR color tuple.
        self.assertEqual(len(set(CLASS_COLORS.values())), len(TARGET_CLASSES))

    def test_annotate_frame_draws_expected_class_color(self) -> None:
        blank = np.zeros((200, 200, 3), dtype=np.uint8)
        detections = [
            Detection(label="cars", bbox=(20, 40, 60, 40), confidence=0.9, source="test"),
            Detection(label="scooters", bbox=(100, 60, 40, 40), confidence=0.85, source="test"),
        ]
        annotated = StaticObjectDetector.annotate_frame(blank, detections)
        self.assertEqual(tuple(int(c) for c in annotated[40, 20]), CLASS_COLORS["cars"])
        self.assertEqual(tuple(int(c) for c in annotated[60, 100]), CLASS_COLORS["scooters"])

    def test_process_batch_of_10_demo_images(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            input_dir = tmp_dir / "samples"
            output_dir = tmp_dir / "out"

            generated = generate_demo_images(input_dir, count=10)
            self.assertEqual(len(generated), 10)

            detector = StaticObjectDetector()
            summary = detector.process_batch(input_dir, output_dir, limit=10)

            self.assertEqual(summary["total_images"], 10)
            summary_file = output_dir / "batch_summary.json"
            self.assertTrue(summary_file.is_file())
            parsed = json.loads(summary_file.read_text(encoding="utf-8"))
            self.assertEqual(len(parsed["images"]), 10)

            first = parsed["images"][0]
            self.assertGreater(first["available_road_area_px"], 0)
            self.assertTrue((output_dir / first["annotated_image"]).is_file())

    def test_empty_frame_raises_value_error(self) -> None:
        detector = StaticObjectDetector(enable_hog_people=False)
        with self.assertRaises(ValueError):
            detector.detect_frame(np.array([], dtype=np.uint8))


if __name__ == "__main__":
    unittest.main()
