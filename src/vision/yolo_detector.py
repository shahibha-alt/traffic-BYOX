"""Vehicle detection module using YOLO with an OpenCV motion-contour fallback."""

from __future__ import annotations

from typing import Any

import cv2
import numpy as np

# COCO vehicle class IDs mapped to CampusFlow categories
VEHICLE_CLASS_MAP: dict[int, str] = {
    2: "cars",
    3: "motorcycles",
    5: "buses",
    7: "trucks",
}


class VehicleDetector:
    """Detects and classifies vehicles in video frames."""

    def __init__(self, model_path: str = "yolo11n.pt") -> None:
        self.model_path = model_path
        self.model: Any = None
        self.engine = "opencv_fallback"
        self._bg_subtractor = cv2.createBackgroundSubtractorMOG2(
            history=200, varThreshold=40, detectShadows=False
        )
        self._try_load_yolo()

    def _try_load_yolo(self) -> None:
        """Load Ultralytics YOLO model when the package and weights are available."""
        try:
            from ultralytics import YOLO

            self.model = YOLO(self.model_path)
            self.engine = "yolo"
        except Exception:
            self.model = None
            self.engine = "opencv_fallback"

    def detect(self, frame: np.ndarray) -> list[dict[str, Any]]:
        """Return detections as dicts with bbox [x1, y1, x2, y2], category, and confidence."""
        if self.model is not None:
            return self._detect_yolo(frame)
        return self._detect_opencv(frame)

    def _detect_yolo(self, frame: np.ndarray) -> list[dict[str, Any]]:
        results = self.model(frame, verbose=False)
        detections: list[dict[str, Any]] = []
        if not results:
            return detections

        boxes = results[0].boxes
        if boxes is None:
            return detections

        for box in boxes:
            cls_id = int(box.cls[0])
            if cls_id not in VEHICLE_CLASS_MAP:
                continue
            x1, y1, x2, y2 = [float(v) for v in box.xyxy[0].tolist()]
            detections.append(
                {
                    "bbox": [x1, y1, x2, y2],
                    "category": VEHICLE_CLASS_MAP[cls_id],
                    "confidence": float(box.conf[0]),
                }
            )
        return detections

    def _detect_opencv(self, frame: np.ndarray) -> list[dict[str, Any]]:
        fg_mask = self._bg_subtractor.apply(frame)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        cleaned = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)
        cleaned = cv2.dilate(cleaned, kernel, iterations=2)

        contours, _ = cv2.findContours(
            cleaned, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        detections: list[dict[str, Any]] = []
        for contour in contours:
            area = cv2.contourArea(contour)
            if area < 900:
                continue
            x, y, w, h = cv2.boundingRect(contour)
            category = self._classify_by_area(area)
            detections.append(
                {
                    "bbox": [float(x), float(y), float(x + w), float(y + h)],
                    "category": category,
                    "confidence": 0.5,
                }
            )
        return detections

    @staticmethod
    def _classify_by_area(area: float) -> str:
        if area < 2500:
            return "motorcycles"
        if area < 12000:
            return "cars"
        if area < 25000:
            return "trucks"
        return "buses"
