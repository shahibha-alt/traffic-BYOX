"""Mathematical congestion model for CampusFlow P1.

Turns static object detections (or simulated arrivals) into:
1. Object-size and footprint-weighted demand (PCU-equivalent).
2. Weighted average occupancy on available road/gate area.
3. Normalized Congestion Index in [0.0, 1.0] and traffic level.
4. Peak-hour queue buildup dynamics accounting for drop-off dwell time.
"""

>>>>>>> upstream/feature/issue-3-campusflow-mvp
from __future__ import annotations
from dataclasses import dataclass
<<<<<<< HEAD
import math
from typing import Any, Dict, List, Optional, Sequence, Tuple
from src.analytics.data_model import DensityTrendResult, FrameSnapshot, VehiclePlacement
=======
from typing import Any, Dict, Optional, Tuple
>>>>>>> upstream/feature/issue-3-campusflow-mvp

# Relative road-space footprint weights for demand classes (excludes gates/roads).
DEMAND_WEIGHTS: Dict[str, float] = {
    "people": 0.25,
    "scooters": 0.50,
    "motorbikes": 0.60,
    "cars": 1.50,
}

# Pixel-area impact multipliers when computing effective occupied road area.
AREA_IMPACT_MULTIPLIERS: Dict[str, float] = {
    "people": 0.60,
    "scooters": 0.90,
    "motorbikes": 1.00,
    "cars": 1.25,
}


@dataclass(frozen=True)
class CongestionMetrics:
    """Computed congestion indicators for a single frame or time step."""

    congestion_index: Optional[float]
    level: str
    area_occupancy_ratio: float
    queue_pressure_ratio: float
    weighted_demand_pcu: float
    dominant_class: str


def classify_congestion_level(congestion_index: Optional[float]) -> str:
    """Map Congestion Index in [0.0, 1.0] to a discrete traffic state."""
    if congestion_index is None:
        return "No Data"
    if congestion_index <= 0.30:
        return "Free Flow"
    if congestion_index <= 0.55:
        return "Moderate"
    if congestion_index <= 0.75:
        return "Heavy"
    return "Severe"


def compute_weighted_demand(counts_by_class: Dict[str, int]) -> Tuple[float, str]:
    """Compute total PCU-weighted demand and identify the top contributor."""
    total_pcu = 0.0
    contributions: Dict[str, float] = {}

    for cls, weight in DEMAND_WEIGHTS.items():
        count = max(0, int(counts_by_class.get(cls, 0)))
        contribution = count * weight
        contributions[cls] = contribution
        total_pcu += contribution

    if total_pcu <= 0.0:
        return 0.0, "none"

    dominant = max(contributions.items(), key=lambda item: item[1])[0]
    return round(total_pcu, 4), dominant


def evaluate_frame_congestion(
    detection_record: Optional[Dict[str, Any]],
    queue_pcu: float = 0.0,
    buffer_capacity_pcu: float = 15.0,
    area_weight: float = 0.6,
    queue_weight: float = 0.4,
) -> CongestionMetrics:
    """Compute area-weighted Congestion Index from a detection record.

    Returns ``level="No Data"`` if ``detection_record`` is missing or if
    ``available_road_area_px <= 0`` so disconnected/uncalibrated inputs never
    masquerade as ``Free Flow``.
    """
    if not detection_record:
        return CongestionMetrics(
            congestion_index=None,
            level="No Data",
            area_occupancy_ratio=0.0,
            queue_pressure_ratio=0.0,
            weighted_demand_pcu=0.0,
            dominant_class="none",
        )

    available_area = float(detection_record.get("available_road_area_px", 0.0))
    if available_area <= 0.0 or buffer_capacity_pcu <= 0.0:
        return CongestionMetrics(
            congestion_index=None,
            level="No Data",
            area_occupancy_ratio=0.0,
            queue_pressure_ratio=0.0,
            weighted_demand_pcu=0.0,
            dominant_class="none",
        )

    counts = detection_record.get("counts_by_class", {})
    weighted_pcu, dominant_class = compute_weighted_demand(counts)

    # Sum weighted pixel footprint across detected demand objects.
    weighted_area_px = 0.0
    detections = detection_record.get("detections", [])
    for det in detections:
        label = det.get("label", "")
        if label in AREA_IMPACT_MULTIPLIERS:
            weighted_area_px += max(0.0, float(det.get("area_px", 0.0))) * AREA_IMPACT_MULTIPLIERS[label]

    area_ratio = min(1.0, weighted_area_px / available_area)
    queue_ratio = min(1.0, max(0.0, float(queue_pcu)) / float(buffer_capacity_pcu))

    weight_sum = area_weight + queue_weight
    norm_area_w = area_weight / weight_sum if weight_sum > 0 else 0.6
    norm_queue_w = queue_weight / weight_sum if weight_sum > 0 else 0.4

    ci = round(min(1.0, max(0.0, norm_area_w * area_ratio + norm_queue_w * queue_ratio)), 4)
    return CongestionMetrics(
        congestion_index=ci,
        level=classify_congestion_level(ci),
        area_occupancy_ratio=round(area_ratio, 4),
        queue_pressure_ratio=round(queue_ratio, 4),
        weighted_demand_pcu=weighted_pcu,
        dominant_class=dominant_class,
    )


def step_queue_dynamics(
    current_queue_pcu: float,
    arrival_pcu_per_min: float,
    base_clearance_pcu_per_min: float,
    dropoff_dwell_sec: float,
    active_lanes: int = 1,
) -> Tuple[float, float]:
    """Advance gate queue by 1 minute under drop-off dwell slowdown.

    Longer drop-off dwell times temporarily choke effective gate clearance
    capacity: ``effective_clearance = base * lanes / (1 + dwell / 30.0)``.
    """
    dwell_penalty = 1.0 + max(0.0, dropoff_dwell_sec) / 30.0
    effective_clearance = (max(0.1, base_clearance_pcu_per_min) * max(1, active_lanes)) / dwell_penalty
    next_queue = max(0.0, float(current_queue_pcu) + float(arrival_pcu_per_min) - effective_clearance)
    return round(next_queue, 4), round(effective_clearance, 4)
