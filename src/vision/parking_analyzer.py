"""Parking occupancy analysis pipeline for CampusFlow."""

from __future__ import annotations
from typing import Any
import cv2
from src.vision.yolo_detector import VehicleDetector


def _build_default_zones(
    width: int, height: int, rows: int = 2, cols: int = 5
) -> list[tuple[float, float, float, float]]:
    """Divide the frame into a grid of parking-space bounding boxes."""
    cell_w = width / cols
    cell_h = height / rows
    zones: list[tuple[float, float, float, float]] = []
    for r in range(rows):
        for c in range(cols):
            zones.append(
                (c * cell_w, r * cell_h, (c + 1) * cell_w, (r + 1) * cell_h)
            )
    return zones


def _point_in_zone(
    cx: float, cy: float, zone: tuple[float, float, float, float]
) -> bool:
    x1, y1, x2, y2 = zone
    return x1 <= cx <= x2 and y1 <= cy <= y2


def _build_zones_for_dimensions(
    width: int, height: int, total_spaces: int
) -> list[tuple[float, float, float, float]]:
    cols = max(1, min(total_spaces, 5))
    rows = max(1, (total_spaces + cols - 1) // cols)
    return _build_default_zones(width, height, rows=rows, cols=cols)[:total_spaces]


def _frame_zone_occupancy(
    detections: list[dict[str, Any]],
    zones: list[tuple[float, float, float, float]],
) -> list[bool]:
    frame_occupied = [False] * len(zones)
    for det in detections:
        x1, y1, x2, y2 = det["bbox"]
        cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
        for idx, zone in enumerate(zones):
            if _point_in_zone(cx, cy, zone):
                frame_occupied[idx] = True
    return frame_occupied


def _summarize_parking_counts(
    occupied_counts_per_zone: list[int],
    zones: list[tuple[float, float, float, float]],
    frames_processed: int,
    engine: str,
) -> dict[str, Any]:
    threshold = max(1, frames_processed // 3)
    occupied_spaces = sum(1 for c in occupied_counts_per_zone if c >= threshold)
    occupied_spaces = min(occupied_spaces, len(zones))
    available_spaces = max(0, len(zones) - occupied_spaces)
    occupancy_percentage = (
        round((occupied_spaces / len(zones)) * 100.0, 2) if zones else 0.0
    )

    return {
        "total_spaces": len(zones),
        "occupied_spaces": occupied_spaces,
        "available_spaces": available_spaces,
        "occupancy_percentage": occupancy_percentage,
        "frames_processed": frames_processed,
        "engine": engine,
    }


def analyze_parking_image(
    image_path: str, total_spaces: int = 10
) -> dict[str, Any]:
    """Process a single parking image and return occupied, available spaces, and occupancy %."""
    frame = cv2.imread(image_path)
    if frame is None:
        raise ValueError(f"Unable to open image file: {image_path}")
    detector = VehicleDetector()
    height, width = frame.shape[:2]
    zones = _build_zones_for_dimensions(width or 1280, height or 720, total_spaces)
    detections = detector.detect(frame)
    frame_occupied = _frame_zone_occupancy(detections, zones)
    occupied_counts_per_zone = [1 if is_occ else 0 for is_occ in frame_occupied]
    return _summarize_parking_counts(
        occupied_counts_per_zone, zones, frames_processed=1, engine=detector.engine
    )


def analyze_parking_video(
    video_path: str,
    total_spaces: int = 10,
    frame_stride: int = 15,
    max_frames: int = 120,
) -> dict[str, Any]:
    """Process a parking video and return total, occupied, available spaces, and occupancy %."""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        raise ValueError(f"Unable to open video file: {video_path}")
    detector = VehicleDetector()
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)) or 1280
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 720
    zones = _build_zones_for_dimensions(width, height, total_spaces)
    occupied_counts_per_zone = [0] * len(zones)
    frames_read = 0
    frames_processed = 0
    try:
        while frames_processed < max_frames:
            success, frame = cap.read()
            if not success:
                break

            if frames_read % frame_stride == 0:
                detections = detector.detect(frame)
                frames_processed += 1
                frame_occupied = _frame_zone_occupancy(detections, zones)
                for idx, is_occ in enumerate(frame_occupied):
                    if is_occ:
                        occupied_counts_per_zone[idx] += 1

            frames_read += 1
    finally:
        cap.release()

    return _summarize_parking_counts(
        occupied_counts_per_zone, zones, frames_processed, detector.engine
    )
