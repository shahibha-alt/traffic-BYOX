from __future__ import annotations
from dataclasses import dataclass
import math
from typing import Any, Dict, List, Optional, Sequence, Tuple
from src.analytics.data_model import DensityTrendResult, FrameSnapshot, VehiclePlacement

# Relative road-space footprint weights for demand classes (excludes gates/roads).
DEMAND_WEIGHTS: Dict[str, float] = {
    "people": 0.25,
    "scooters": 0.50,
    "motorbikes": 0.60,
    "motorcycles": 0.60,
    "cars": 1.50,
    "buses": 2.50,
    "trucks": 2.50,
}

# Pixel-area impact multipliers when computing effective occupied road area.
AREA_IMPACT_MULTIPLIERS: Dict[str, float] = {
    "people": 0.60,
    "scooters": 0.90,
    "motorbikes": 1.00,
    "motorcycles": 1.00,
    "cars": 1.25,
    "buses": 1.45,
    "trucks": 1.45,
}

# Approximate average queued road length represented by one passenger-car unit.
AVERAGE_METERS_PER_PCU: float = 4.5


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
    """Map Congestion Index / Density Index in [0.0, 1.0] to a discrete traffic state."""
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
        # Ignore negative counts and convert inputs to integers before weighting.
        count = max(0, int(counts_by_class.get(cls, 0)))
        contribution = count * weight
        contributions[cls] = contribution
        total_pcu += contribution
    if total_pcu <= 0.0:
        return 0.0, "none"
    # Report the class that contributes the most PCU demand, not just the most objects.
    dominant = max(contributions.items(), key=lambda item: item[1])[0]
    return round(total_pcu, 4), dominant


def compute_frame_density(
    snapshot: Optional[FrameSnapshot],
    viewport_capacity_pcu: float = 18.0,
    area_weight: float = 0.45,
    count_weight: float = 0.55,
) -> Tuple[Optional[float], float, str]:
    """Combine occupied-area and weighted-count ratios for one viewport snapshot."""
    if snapshot is None or snapshot.viewport_area_px <= 0.0 or viewport_capacity_pcu <= 0.0:
        return None, 0.0, "none"
    weighted_pcu, dominant_class = compute_weighted_demand(snapshot.counts_by_class)
    # Normalize demand against configured viewport capacity and cap saturation at 100%.
    count_ratio = min(1.0, weighted_pcu / float(viewport_capacity_pcu))
    weighted_area_px = 0.0
    for placement in snapshot.placements:
        # Class-specific multipliers account for different effective road-space footprints.
        mult = AREA_IMPACT_MULTIPLIERS.get(placement.label, 0.0)
        weighted_area_px += max(0.0, placement.area_px) * mult
    area_ratio = min(1.0, weighted_area_px / float(snapshot.viewport_area_px))
    # Normalize the weights so their proportions still sum to one if callers customize them.
    w_sum = area_weight + count_weight
    norm_a = area_weight / w_sum if w_sum > 0 else 0.45
    norm_c = count_weight / w_sum if w_sum > 0 else 0.55
    # Keep the final score in [0, 1] and round for stable reports.
    density = round(min(1.0, max(0.0, norm_a * area_ratio + norm_c * count_ratio)), 4)
    return density, weighted_pcu, dominant_class


def _nearest_displacement(
    target: VehiclePlacement,
    candidates: Sequence[VehiclePlacement],
) -> Optional[float]:
    """Find minimum Euclidean distance in normalized viewport coordinates for same class."""
    same_class = [c for c in candidates if c.label == target.label]
    if not same_class:
        return None
    tx, ty = target.center_xy
    return min(math.hypot(tx - c.center_xy[0], ty - c.center_xy[1]) for c in same_class)


def estimate_stagnation_ratio(
    snapshots: Sequence[FrameSnapshot],
    lookback_frames: int = 3,
    displacement_threshold: float = 0.03,
) -> float:
    """Measure the share of latest-frame objects with little same-class movement."""
    if len(snapshots) < 2:
        return 0.0
    # Include the latest snapshot and at least one earlier frame in the comparison window.
    window = snapshots[-max(2, lookback_frames) :]
    latest = window[-1]
    if not latest.placements:
        return 0.0
    prior_frames = window[:-1]
    stagnant_count = 0
    for placement in latest.placements:
        # Match by class and nearest position because detections may not retain object IDs.
        displacements = [
            _nearest_displacement(placement, prev.placements)
            for prev in prior_frames
        ]
        # Vehicle is stagnant only if it stayed within threshold in every checked prior frame.
        if all(d is not None and d <= displacement_threshold for d in displacements):
            stagnant_count += 1
    return round(stagnant_count / len(latest.placements), 4)


def _linear_slope_per_min(points: Sequence[Tuple[float, float]]) -> Optional[float]:
    """Compute ordinary least-squares slope in density units per minute."""
    if len(points) < 2:
        return None
    t0 = points[0][0]
    # Convert timestamps from seconds to minutes so the slope has units of density/minute.
    xs = [(t - t0) / 60.0 for t, _ in points]
    ys = [y for _, y in points]
    mean_x = sum(xs) / len(xs)
    mean_y = sum(ys) / len(ys)
    # The least-squares denominator is zero when all timestamps are identical.
    denom = sum((x - mean_x) ** 2 for x in xs)
    if denom <= 1e-9:
        return 0.0
    slope = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys)) / denom
    return round(slope, 4)


def estimate_clearance_time_min(
    weighted_count_pcu: float,
    trend_state: str,
    base_clearance_pcu_per_min: float = 6.0,
) -> float:
    """Estimate minutes to clear weighted demand using a trend-adjusted rate."""
    if weighted_count_pcu <= 0.0:
        return 0.0
    # Avoid division by zero or implausibly tiny configured clearance rates.
    rate = max(0.5, float(base_clearance_pcu_per_min))
    # Adverse trends reduce the assumed clearance rate and increase estimated time.
    if trend_state == "STAGNANT":
        rate *= 0.45
    elif trend_state == "BUILDING_UP":
        rate *= 0.75
    return round(float(weighted_count_pcu) / rate, 2)


def analyze_density_trend(
    snapshots: Sequence[FrameSnapshot],
    short_lag_sec: float = 8.0,
    trend_window_sec: float = 60.0,
    viewport_capacity_pcu: float = 18.0,
    delta_threshold: float = 0.04,
    slope_threshold_per_min: float = 0.05,
    stagnation_threshold: float = 0.60,
) -> DensityTrendResult:
    """Evaluate fixed-viewport density, 5-10 s delta, 30 s-2 min trend, and stagnation."""
    if not snapshots:
        return DensityTrendResult(
            timestamp_sec=0.0,
            density_index=None,
            level="No Data",
            weighted_count_pcu=0.0,
            delta_density=None,
            trend_slope_per_min=None,
            trend_state="INSUFFICIENT_HISTORY",
            stagnation_ratio=0.0,
            dominant_class="none",
        )
    # Sort defensively so callers do not have to supply snapshots in time order.
    ordered = sorted(snapshots, key=lambda s: s.timestamp_sec)
    latest = ordered[-1]
    latest_density, latest_pcu, dominant_class = compute_frame_density(
        latest, viewport_capacity_pcu=viewport_capacity_pcu
    )
    if latest_density is None:
        return DensityTrendResult(
            timestamp_sec=latest.timestamp_sec,
            density_index=None,
            level="No Data",
            weighted_count_pcu=0.0,
            delta_density=None,
            trend_slope_per_min=None,
            trend_state="INSUFFICIENT_HISTORY",
            stagnation_ratio=0.0,
            dominant_class="none",
        )
    valid_series: List[Tuple[float, float]] = []
    valid_snapshots: List[FrameSnapshot] = []
    for snap in ordered:
        # Skip snapshots with missing/invalid viewport data from trend calculations.
        dens, _, _ = compute_frame_density(snap, viewport_capacity_pcu=viewport_capacity_pcu)
        if dens is not None:
            valid_series.append((snap.timestamp_sec, dens))
            valid_snapshots.append(snap)
    if len(valid_series) < 2:
        return DensityTrendResult(
            timestamp_sec=latest.timestamp_sec,
            density_index=latest_density,
            level=classify_congestion_level(latest_density),
            weighted_count_pcu=latest_pcu,
            delta_density=None,
            trend_slope_per_min=None,
            trend_state="INSUFFICIENT_HISTORY",
            stagnation_ratio=0.0,
            dominant_class=dominant_class,
            estimated_clearance_min=estimate_clearance_time_min(latest_pcu, "INSUFFICIENT_HISTORY"),
        )
    # Pick reference frame closest to short_lag_sec (5-10 s earlier) for delta density.
    target_ref_time = latest.timestamp_sec - short_lag_sec
    prior_points = valid_series[:-1]
    ref_time, ref_density = min(prior_points, key=lambda pt: abs(pt[0] - target_ref_time))
    delta_density = round(latest_density - ref_density, 4)

    # Evaluate rolling trend slope over [t_now - trend_window_sec, t_now] (30 s-2 min).
    window_points = [
        (t, d) for t, d in valid_series if latest.timestamp_sec - t <= trend_window_sec
    ]
    if len(window_points) < 2:
        window_points = valid_series[-2:]
    trend_slope = _linear_slope_per_min(window_points)
    stagnation_ratio = estimate_stagnation_ratio(valid_snapshots, lookback_frames=3)

    # Constant short-term density with stationary vehicles across 2-3 frames indicates gridlock.
    if abs(delta_density) < delta_threshold and latest_pcu > 0.0 and stagnation_ratio >= stagnation_threshold:
        trend_state = "STAGNANT"
    elif delta_density >= delta_threshold or (
        abs(delta_density) < delta_threshold
        and trend_slope is not None
        and trend_slope >= slope_threshold_per_min
    ):
        trend_state = "BUILDING_UP"
    elif delta_density <= -delta_threshold or (
        abs(delta_density) < delta_threshold
        and trend_slope is not None
        and trend_slope <= -slope_threshold_per_min
    ):
        trend_state = "CLEARING"
    else:
        trend_state = "STEADY_FLOW"

    return DensityTrendResult(
        timestamp_sec=latest.timestamp_sec,
        density_index=latest_density,
        level=classify_congestion_level(latest_density),
        weighted_count_pcu=latest_pcu,
        delta_density=delta_density,
        trend_slope_per_min=trend_slope,
        trend_state=trend_state,
        stagnation_ratio=stagnation_ratio,
        dominant_class=dominant_class,
        estimated_clearance_min=estimate_clearance_time_min(latest_pcu, trend_state),
    )


def evaluate_frame_congestion(
    detection_record: Optional[Dict[str, Any]],
    queue_pcu: float = 0.0,
    buffer_capacity_pcu: float = 15.0,
    area_weight: float = 0.6,
    queue_weight: float = 0.4,
) -> CongestionMetrics:
    """Compute a single-frame index by combining road occupancy and queue pressure."""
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
    weighted_area_px = 0.0
    for det in detection_record.get("detections", []):
        label = det.get("label", "")
        if label in AREA_IMPACT_MULTIPLIERS:
            # Infrastructure classes and unknown labels do not add vehicle demand area.
            weighted_area_px += max(0.0, float(det.get("area_px", 0.0))) * AREA_IMPACT_MULTIPLIERS[label]
    area_ratio = min(1.0, weighted_area_px / available_area)
    queue_ratio = min(1.0, max(0.0, float(queue_pcu)) / float(buffer_capacity_pcu))
    # Renormalize user-provided weights, then clamp the combined index to its valid range.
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
    """Advance gate queue by 1 minute under drop-off dwell slowdown."""
    # Longer dwell time slows departures; each active lane contributes to clearance capacity.
    dwell_penalty = 1.0 + max(0.0, dropoff_dwell_sec) / 30.0
    effective_clearance = (max(0.1, base_clearance_pcu_per_min) * max(1, active_lanes)) / dwell_penalty
    # Queue cannot fall below zero even when clearance exceeds arrivals.
    next_queue = max(0.0, float(current_queue_pcu) + float(arrival_pcu_per_min) - effective_clearance)
    return round(next_queue, 4), round(effective_clearance, 4)


def estimate_queue_metrics(
    weighted_demand_pcu: float,
    area_occupancy_ratio: float,
    total_vehicles: int,
    buffer_capacity_pcu: float = 15.0,
    stagnation_ratio: float = 0.0,
) -> Dict[str, float]:
    """Estimate instantaneous queue length in PCU, vehicle count, and meters."""
    if weighted_demand_pcu <= 0.0 or total_vehicles <= 0:
        return {
            "queue_length_pcu": 0.0,
            "queue_length_vehicles": 0.0,
            "queue_length_meters": 0.0,
        }

    # Combine visible PCU load, spatial road occupancy pressure, and stagnation factor.
    saturation = min(1.5, max(0.0, float(area_occupancy_ratio)) * 1.35)
    stagnation_boost = 1.0 + 0.5 * min(1.0, max(0.0, float(stagnation_ratio)))
    pressure_factor = min(1.5, max(0.35, 0.55 + 0.45 * saturation))
    # Bound the estimate to twice buffer capacity to avoid runaway values.
    queue_pcu = min(
        float(buffer_capacity_pcu) * 2.0,
        float(weighted_demand_pcu) * pressure_factor * stagnation_boost,
    )
    # Convert PCU to approximate vehicles using the observed mix, then to road length.
    avg_pcu_per_vehicle = max(0.4, float(weighted_demand_pcu) / max(1, int(total_vehicles)))
    queue_vehicles = queue_pcu / avg_pcu_per_vehicle
    queue_meters = queue_pcu * AVERAGE_METERS_PER_PCU
    return {
        "queue_length_pcu": round(queue_pcu, 2),
        "queue_length_vehicles": round(queue_vehicles, 1),
        "queue_length_meters": round(queue_meters, 1),
    }
