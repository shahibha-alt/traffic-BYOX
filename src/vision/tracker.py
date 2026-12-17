"""Vehicle tracking module using ByteTrack (via Ultralytics) with centroid IoU fallback."""

from __future__ import annotations
import math
from typing import Any
import numpy as np
from src.vision.yolo_detector import VEHICLE_CLASS_MAP, VehicleDetector


def _bbox_centroid(bbox: list[float]) -> tuple[float, float]:
    x1, y1, x2, y2 = bbox
    return ((x1 + x2) / 2.0, (y1 + y2) / 2.0)


class VehicleTracker:
    """Assigns persistent tracking IDs to detected vehicles across video frames."""

    def __init__(self, detector: VehicleDetector | None = None) -> None:
        self.detector = detector or VehicleDetector()
        self._next_id = 1
        # track_id -> {"centroid": (cx, cy), "missed": int, "category": str}
        self._tracks: dict[int, dict[str, Any]] = {}
        self.max_distance = 80.0
        self.max_missed = 10

    def update(self, frame: np.ndarray) -> list[dict[str, Any]]:
        """Run detection + tracking on a frame and return tracked vehicle objects."""
        if self.detector.model is not None:
            return self._track_with_bytetrack(frame)
        img_h, img_w = frame.shape[:2]
        self.max_distance = max(80.0, 0.08 * math.hypot(img_w, img_h))
        detections = self.detector.detect(frame, is_static=False)
        return self._track_with_centroids(detections)

    def _track_with_bytetrack(self, frame: np.ndarray) -> list[dict[str, Any]]:
        results = self.detector.model.track(
            frame, persist=True, tracker="bytetrack.yaml", verbose=False
        )
        tracked: list[dict[str, Any]] = []
        if not results or results[0].boxes is None:
            return tracked

        boxes = results[0].boxes
        for box in boxes:
            cls_id = int(box.cls[0])
            if cls_id not in VEHICLE_CLASS_MAP:
                continue
            track_id = int(box.id[0]) if box.id is not None else self._allocate_id()
            bbox = [float(v) for v in box.xyxy[0].tolist()]
            tracked.append(
                {
                    "track_id": track_id,
                    "bbox": bbox,
                    "centroid": _bbox_centroid(bbox),
                    "category": VEHICLE_CLASS_MAP[cls_id],
                    "confidence": float(box.conf[0]),
                }
            )
        return tracked

    def _track_with_centroids(
        self, detections: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        tracked: list[dict[str, Any]] = []
        matched_ids: set[int] = set()

        for det in detections:
            cx, cy = _bbox_centroid(det["bbox"])
            best_id = None
            best_dist = self.max_distance

            for tid, state in self._tracks.items():
                if tid in matched_ids:
                    continue
                px, py = state["centroid"]
                dist = math.hypot(cx - px, cy - py)
                # Slightly penalize category switches so nearby distinct classes don't swap IDs.
                effective_dist = dist if state["category"] == det["category"] else dist * 1.35
                if dist < self.max_distance and effective_dist < best_dist:
                    best_dist = effective_dist
                    best_id = tid

            if best_id is None:
                best_id = self._allocate_id()

            self._tracks[best_id] = {
                "centroid": (cx, cy),
                "missed": 0,
                "category": det["category"],
            }
            matched_ids.add(best_id)
            tracked.append(
                {
                    "track_id": best_id,
                    "bbox": det["bbox"],
                    "centroid": (cx, cy),
                    "category": det["category"],
                    "confidence": det["confidence"],
                }
            )

        stale_ids = []
        for tid, state in self._tracks.items():
            if tid not in matched_ids:
                state["missed"] += 1
                if state["missed"] > self.max_missed:
                    stale_ids.append(tid)
        for tid in stale_ids:
            del self._tracks[tid]

        return tracked

    def _allocate_id(self) -> int:
        tid = self._next_id
        self._next_id += 1
        return tid
