"""Unit tests for src/vision/video_reader.py."""

import tempfile
import unittest
from pathlib import Path

import cv2
import numpy as np

from src.vision.video_reader import extract_frames


class VideoReaderTests(unittest.TestCase):
    def test_extract_frames_from_prerecorded_clip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            video_path = tmp_dir / "sample_gate.avi"
            out_dir = tmp_dir / "frames"

            fourcc = cv2.VideoWriter_fourcc(*"MJPG")
            writer = cv2.VideoWriter(str(video_path), fourcc, 10.0, (320, 240))
            self.assertTrue(writer.isOpened())
            try:
                for idx in range(30):
                    frame = np.full((240, 320, 3), (idx * 7 % 255, 100, 150), dtype=np.uint8)
                    writer.write(frame)
            finally:
                writer.release()

            saved = extract_frames(video_path, out_dir, max_frames=3, step_seconds=1.0)
            self.assertEqual(len(saved), 3)
            for path in saved:
                self.assertTrue(path.is_file())
                decoded = cv2.imread(str(path))
                self.assertIsNotNone(decoded)

    def test_missing_video_raises_file_not_found(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                extract_frames(Path(tmp) / "does_not_exist.mp4", tmp)

    def test_invalid_max_frames_raises_value_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                extract_frames("any.mp4", tmp, max_frames=0)


if __name__ == "__main__":
    unittest.main()
