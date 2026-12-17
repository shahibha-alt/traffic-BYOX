
"""Traffic video analysis pipeline for CampusFlow."""

from __future__ import annotations

from typing import Any

import cv2

from src.analytics.congestion_model import (
    compute_weighted_demand,
    estimate_queue_metrics,
    evaluate_frame_congestion,
)
from src.vision.yolo_detector import VehicleDetector
from src.vision.tracker import VehicleTracker


def _empty_classification() -> dict[str, int]:
    return {
        "cars": 0,
        "motorcycles": 0,
        "rickshaws": 0,
        "buses": 0,
        "trucks": 0,
    }


def _build_detection_record(
    detections: list[dict[str, Any]],
    frame_width: int,
    frame_height: int,
) -> tuple[dict[str, int], dict[str, Any]]:

    classification = _empty_classification()
    model_detections: list[dict[str, Any]] = []

    for det in detections:

        category = det.get("category", "")

        if category in classification:
            classification[category] += 1

        x1, y1, x2, y2 = det.get(
            "bbox",
            [0.0, 0.0, 0.0, 0.0],
        )

        area_px = (
            max(0.0, float(x2 - x1))
            * max(0.0, float(y2 - y1))
        )

        model_detections.append({
            "label": category,
            "area_px": area_px,
        })

    road_area_px = max(
        1.0,
        float(frame_width)
        * float(frame_height)
        * 0.495,
    )

    record = {
        "available_road_area_px": road_area_px,
        "counts_by_class": classification,
        "detections": model_detections,
    }

    return classification, record


def _compute_frame_analytics(
    detections: list[dict[str, Any]],
    frame_width: int,
    frame_height: int,
) -> dict[str, Any]:

    classification, record = _build_detection_record(
        detections,
        frame_width,
        frame_height,
    )

    total_vehicles = len(detections)

    weighted_pcu, dominant_class = compute_weighted_demand(
        classification
    )

    initial_metrics = evaluate_frame_congestion(
        record,
        queue_pcu=0.0,
        buffer_capacity_pcu=15.0,
    )

    queue_info = estimate_queue_metrics(
        weighted_demand_pcu=weighted_pcu,
        area_occupancy_ratio=initial_metrics.area_occupancy_ratio,
        total_vehicles=total_vehicles,
        buffer_capacity_pcu=15.0,
    )

    final_metrics = evaluate_frame_congestion(
        record,
        queue_pcu=queue_info["queue_length_pcu"],
        buffer_capacity_pcu=15.0,
    )

    return {
        "total_vehicles": total_vehicles,
        "vehicle_classification": classification,
        "traffic_density": weighted_pcu,
        "weighted_demand_pcu": weighted_pcu,
        "congestion_index": final_metrics.congestion_index or 0.0,
        "congestion_level": final_metrics.level,
        "area_occupancy_ratio": final_metrics.area_occupancy_ratio,
        "queue_pressure_ratio": final_metrics.queue_pressure_ratio,
        "dominant_class": dominant_class,
        **queue_info,
    }


def analyze_traffic_image(
    image_path: str,
) -> dict[str, Any]:

    frame = cv2.imread(image_path)

    if frame is None:
        raise ValueError(
            f"Unable to open image file: {image_path}"
        )

    frame_height, frame_width = frame.shape[:2]

    detector = VehicleDetector()

    detections = detector.detect(
        frame,
        is_static=True,
    )

    computed = _compute_frame_analytics(
        detections,
        frame_width,
        frame_height,
    )

    return {
        **computed,
        "image_width": int(frame_width),
        "image_height": int(frame_height),
        "detections": detections,
        "engine": detector.engine,
    }


def analyze_traffic_video(
    video_path: str,
    frame_stride: int = 5,
    max_frames: int = 600,
) -> dict[str, Any]:

    if frame_stride < 1:
        raise ValueError("frame_stride must be at least 1")

    if max_frames < 1:
        raise ValueError("max_frames must be at least 1")

    cap = cv2.VideoCapture(video_path)

    if not cap.isOpened():
        raise ValueError(
            f"Unable to open video file: {video_path}"
        )

    detector = VehicleDetector()
    tracker = VehicleTracker(detector)

    frame_width = int(
        cap.get(cv2.CAP_PROP_FRAME_WIDTH)
    ) or 1280

    frame_height = int(
        cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
    ) or 720

    fps = float(
        cap.get(cv2.CAP_PROP_FPS) or 0.0
    )

    if fps <= 0.0:
        fps = 25.0

    midline_y = frame_height / 2.0

    unique_categories: dict[int, str] = {}
    last_y: dict[int, float] = {}

    crossed_ids: set[int] = set()

    incoming_count = 0
    outgoing_count = 0

    frames_read = 0
    frames_processed = 0

    timeline: list[dict[str, Any]] = []

    ci_samples: list[float] = []
    pcu_samples: list[float] = []
    queue_pcu_samples: list[float] = []
    queue_m_samples: list[float] = []
    queue_veh_samples: list[float] = []

    try:

        while frames_processed < max_frames:

            success, frame = cap.read()

            if not success:
                break

            if frames_read % frame_stride == 0:

                tracked = tracker.update(frame)

                frames_processed += 1

                frame_stats = _compute_frame_analytics(
                    tracked,
                    frame_width,
                    frame_height,
                )

                ci_samples.append(
                    frame_stats["congestion_index"]
                )

                pcu_samples.append(
                    frame_stats["weighted_demand_pcu"]
                )

                queue_pcu_samples.append(
                    frame_stats["queue_length_pcu"]
                )

                queue_m_samples.append(
                    frame_stats["queue_length_meters"]
                )

                queue_veh_samples.append(
                    frame_stats["queue_length_vehicles"]
                )

                if len(timeline) < 120:

                    timeline.append({
                        "timestamp_sec": round(
                            frames_read / fps,
                            2,
                        ),
                        "vehicles": frame_stats["total_vehicles"],
                        "weighted_demand_pcu": frame_stats["weighted_demand_pcu"],
                        "congestion_index": frame_stats["congestion_index"],
                        "queue_length_pcu": frame_stats["queue_length_pcu"],
                        "level": frame_stats["congestion_level"],
                    })

                for obj in tracked:

                    tid = obj["track_id"]

                    unique_categories.setdefault(
                        tid,
                        obj["category"],
                    )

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

    avg_ci = (
        round(sum(ci_samples) / len(ci_samples), 4)
        if ci_samples else 0.0
    )

    avg_pcu = (
        round(sum(pcu_samples) / len(pcu_samples), 2)
        if pcu_samples else 0.0
    )

    peak_ci = max(ci_samples) if ci_samples else 0.0

    avg_queue_pcu = (
        round(sum(queue_pcu_samples) / len(queue_pcu_samples), 2)
        if queue_pcu_samples else 0.0
    )

    avg_queue_m = (
        round(sum(queue_m_samples) / len(queue_m_samples), 1)
        if queue_m_samples else 0.0
    )

    avg_queue_veh = (
        round(sum(queue_veh_samples) / len(queue_veh_samples), 1)
        if queue_veh_samples else 0.0
    )

    from src.analytics.congestion_model import (
        classify_congestion_level,
    )

    congestion_level = (
        classify_congestion_level(avg_ci)
        if frames_processed > 0
        else "No Data"
    )

    return {
        "total_unique_vehicles": len(unique_categories),
        "incoming_count": incoming_count,
        "outgoing_count": outgoing_count,
        "vehicle_classification": classification,
        "traffic_density": avg_pcu,
        "weighted_demand_pcu": avg_pcu,
        "congestion_index": avg_ci,
        "peak_congestion_index": round(peak_ci, 4),
        "congestion_level": congestion_level,
        "queue_length_pcu": avg_queue_pcu,
        "queue_length_vehicles": avg_queue_veh,
        "queue_length_meters": avg_queue_m,
        "timeline": timeline,
        "frames_processed": frames_processed,
        "sampling_interval_sec": round(
            frame_stride / fps,
            3,
        ),
        "engine": detector.engine,
    }
