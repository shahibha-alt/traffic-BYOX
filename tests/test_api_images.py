from __future__ import annotations

import asyncio
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cv2
import numpy as np
from fastapi import HTTPException, UploadFile

from src.api import functions, main


class ApiImageEndpointTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp_root = Path(self._tmp.name)
        self.uploads_dir = self.tmp_root / "data" / "uploads"
        self.images_dir = self.uploads_dir / "images"
        self.db_path = self.tmp_root / "data" / "campusflow.db"

        self.patchers = [
            patch.object(functions, "PROJECT_ROOT", self.tmp_root),
            patch.object(functions, "UPLOADS_DIR", self.uploads_dir),
            patch.object(functions, "IMAGES_DIR", self.images_dir),
            patch.object(functions, "DB_PATH", self.db_path),
        ]
        for p in self.patchers:
            p.start()
        functions.init_db()

    def tearDown(self) -> None:
        for p in reversed(self.patchers):
            p.stop()
        self._tmp.cleanup()

    @staticmethod
    def _make_png_bytes() -> bytes:
        img = np.zeros((120, 160, 3), dtype=np.uint8)
        ok, buf = cv2.imencode(".png", img)
        if not ok:
            raise RuntimeError("Failed to encode test PNG")
        return buf.tobytes()

    def test_upload_list_get_and_serve_image(self) -> None:
        png_bytes = self._make_png_bytes()
        upload = UploadFile(filename="gate_snapshot.png", file=io.BytesIO(png_bytes))

        created = asyncio.run(main.upload_image(file=upload, category="traffic"))
        self.assertEqual(created["filename"], "gate_snapshot.png")
        self.assertEqual(created["category"], "traffic")
        self.assertEqual(created["status"], "uploaded")
        image_id = created["image_id"]

        listed = main.get_images(category="traffic")
        self.assertEqual(listed["count"], 1)
        self.assertEqual(listed["images"][0]["image_id"], image_id)

        details = main.get_image(image_id)
        self.assertEqual(details["image_id"], image_id)
        self.assertIsNone(details["traffic_analytics"])

        file_response = main.get_image_file(image_id)
        self.assertTrue(Path(file_response.path).exists())

    def test_rejects_invalid_extension_and_empty_image(self) -> None:
        bad_ext = UploadFile(filename="notes.txt", file=io.BytesIO(b"hello"))
        with self.assertRaises(HTTPException) as ctx_ext:
            asyncio.run(main.upload_image(file=bad_ext, category=None))
        self.assertEqual(ctx_ext.exception.status_code, 400)

        empty_img = UploadFile(filename="empty.jpg", file=io.BytesIO(b""))
        with self.assertRaises(HTTPException) as ctx_empty:
            asyncio.run(main.upload_image(file=empty_img, category=None))
        self.assertEqual(ctx_empty.exception.status_code, 400)

    def test_rejects_oversized_image(self) -> None:
        oversized = UploadFile(
            filename="big.jpg",
            file=io.BytesIO(b"x" * (functions.MAX_IMAGE_BYTES + 1)),
        )
        with self.assertRaises(HTTPException) as ctx:
            asyncio.run(main.upload_image(file=oversized, category=None))
        self.assertEqual(ctx.exception.status_code, 413)

    def test_process_traffic_image_persists_analytics(self) -> None:
        png_bytes = self._make_png_bytes()
        upload = UploadFile(filename="gate.jpg", file=io.BytesIO(png_bytes))
        created = asyncio.run(main.upload_image(file=upload, category="traffic"))
        image_id = created["image_id"]

        fake_metrics = {
            "total_vehicles": 4,
            "vehicle_classification": {
                "cars": 2,
                "motorcycles": 1,
                "buses": 1,
                "trucks": 0,
            },
            "traffic_density": 4.0,
            "congestion_level": "Moderate",
            "detections": [
                {"bbox": [10.0, 10.0, 50.0, 50.0], "category": "cars", "confidence": 0.9}
            ],
            "engine": "yolo",
        }
        with patch.object(
            functions, "analyze_traffic_image", return_value=fake_metrics
        ):
            result = main.process_traffic_image(image_id)

        self.assertEqual(result["total_vehicles"], 4)
        self.assertEqual(result["congestion_level"], "Moderate")

        details = main.get_image(image_id)
        self.assertEqual(details["status"], "processed")
        self.assertIsNotNone(details["traffic_analytics"])
        self.assertEqual(details["traffic_analytics"]["total_vehicles"], 4)

    def test_upload_batch_images_handles_valid_and_invalid_files(self) -> None:
        png_bytes = self._make_png_bytes()
        files = [
            UploadFile(filename="sample_01.png", file=io.BytesIO(png_bytes)),
            UploadFile(filename="sample_02.jpg", file=io.BytesIO(png_bytes)),
            UploadFile(filename="bad.txt", file=io.BytesIO(b"not an image")),
        ]

        res = asyncio.run(main.upload_images_batch(files=files, category="traffic"))
        self.assertEqual(res["uploaded_count"], 2)
        self.assertEqual(res["error_count"], 1)
        self.assertEqual(res["errors"][0]["filename"], "bad.txt")

        listed = main.get_images(category="traffic")
        self.assertEqual(listed["count"], 2)

    def test_annotated_image_and_analytics_summary_endpoints(self) -> None:
        png_bytes = self._make_png_bytes()
        upload = UploadFile(filename="gate_sample.png", file=io.BytesIO(png_bytes))
        created = asyncio.run(main.upload_image(file=upload, category="traffic"))
        image_id = created["image_id"]

        fake_metrics = {
            "total_vehicles": 2,
            "vehicle_classification": {"cars": 2, "motorcycles": 0, "buses": 0, "trucks": 0},
            "traffic_density": 3.0,
            "weighted_demand_pcu": 3.0,
            "congestion_index": 0.32,
            "congestion_level": "Moderate",
            "queue_length_pcu": 2.1,
            "queue_length_vehicles": 1.4,
            "queue_length_meters": 9.5,
            "image_width": 160,
            "image_height": 120,
            "detections": [
                {"bbox": [10.0, 20.0, 60.0, 50.0], "category": "cars", "confidence": 0.91},
                {"bbox": [80.0, 20.0, 130.0, 50.0], "category": "cars", "confidence": 0.89},
            ],
            "engine": "opencv_fallback",
        }
        with patch.object(functions, "analyze_traffic_image", return_value=fake_metrics):
            main.process_traffic_image(image_id)

        annotated_resp = main.get_annotated_image(image_id)
        self.assertTrue(Path(annotated_resp.path).exists())

        summary = main.analytics_summary()
        self.assertEqual(summary["data_source"], "computed")
        self.assertEqual(summary["processed_image_count"], 1)
        self.assertEqual(summary["image_timeline"][0]["total_vehicles"], 2)
