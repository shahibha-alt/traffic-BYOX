"""Traffic video analysis pipeline for CampusFlow."""

from __future__ import annotations

from typing import Any

import cv2

from src.vision.yolo_detector import VehicleDetector
from src.vision.tracker import VehicleTracker


def _classify_congestion(traffic_density: float) -> str:
    if traffic_density < 3.0:
        return "Low"
    if traffic_density < 8.0:
        return "Moderate"
    return "High"


def _empty_classification() -> dict[str, int]:
    return {"cars": 0, "motorcycles": 0, "buses": 0, "trucks": 0}


def analyze_traffic_image(image_path: str) -> dict[str, Any]:
    """Run vehicle detection on a single traffic image and compute density/congestion."""
    frame = cv2.imread(image_path)
    if frame is None:
        raise ValueError(f"Unable to open image file: {image_path}")

    detector = VehicleDetector()
    detections = detector.detect(frame)

    classification = _empty_classification()
    for det in detections:
        category = det.get("category", "")
        if category in classification:
            classification[category] += 1

    total_vehicles = len(detections)
    traffic_density = float(total_vehicles)
    congestion_level = _classify_congestion(traffic_density)

    return {
        "total_vehicles": total_vehicles,
        "vehicle_classification": classification,
        "traffic_density": traffic_density,
        "congestion_level": congestion_level,
        "detections": detections,
        "engine": detector.engine,
    }


def analyze_traffic_video(
    video_path: str, frame_stride: int = 5, max_frames: int = 600
) -> dict[str, Any]:
    """Process a traffic video and return counts, classification, density, and congestion."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"Unable to open video file: {video_path}")

    detector = VehicleDetector()
    tracker = VehicleTracker(detector)

    frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 720
    midline_y = frame_height / 2.0

    unique_categories: dict[int, str] = {}
    last_y: dict[int, float] = {}
    crossed_ids: set[int] = set()
    incoming_count = 0
    outgoing_count = 0

    frames_read = 0
    frames_processed = 0
    total_detections_in_processed = 0

    try:
        while frames_processed < max_frames:
            success, frame = cap.read()
            if not success:
                break

            if frames_read % frame_stride == 0:
                tracked = tracker.update(frame)
                frames_processed += 1
                total_detections_in_processed += len(tracked)

                for obj in tracked:
                    tid = obj["track_id"]
                    unique_categories.setdefault(tid, obj["category"])
                    cy = obj["centroid"][1]

                    if tid in last_y and tid not in crossed_ids:
                        prev_y = last_y[tid]
                        if prev_y < midline_y <= cy:
                            incoming_count += 1
                            crossed_ids.add(tid)
                        elif prev_y > midline_y >= cy:
                            outgoing_count += 1
                            crossed_ids.add(tid)

                    last_y[tid] = cy

            frames_read += 1
    finally:
        cap.release()

    classification = _empty_classification()
    for category in unique_categories.values():
        if category in classification:
            classification[category] += 1

    traffic_density = (
        round(total_detections_in_processed / frames_processed, 2)
        if frames_processed > 0
        else 0.0
    )
    congestion_level = _classify_congestion(traffic_density)

    return {
        "total_unique_vehicles": len(unique_categories),
        "incoming_count": incoming_count,
        "outgoing_count": outgoing_count,
        "vehicle_classification": classification,
        "traffic_density": traffic_density,
        "congestion_level": congestion_level,
        "frames_processed": frames_processed,
        "engine": detector.engine,
    }
