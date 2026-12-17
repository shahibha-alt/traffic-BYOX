from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

# Only moving road users contribute to demand; gates and roads are scene infrastructure.
DEMAND_CLASSES: Tuple[str, ...] = ("people", "scooters", "motorbikes", "cars")

# Typical box areas used to build synthetic placements when only counts are available.
DEFAULT_BOX_AREA_PX: Dict[str, float] = {
    "people": 1_800.0,
    "scooters": 2_600.0,
    "motorbikes": 3_000.0,
    "cars": 7_500.0,
}

CONGESTION_USE_CASES: Dict[str, str] = {
    "FREE_FLOW_STEADY": "Light morning traffic moving cleanly through the gate.",
    "MORNING_SURGE_BUILDING_UP": "8:15 AM wave causing rapid frame-to-frame density buildup.",
    "DROPOFF_STAGNANT_GRIDLOCK": "Constant high density with stationary cars blocking the gate across 3+ frames.",
    "STEADY_EQUILIBRIUM_FLOW": "Constant moderate density where inflow equals outflow and vehicles keep moving.",
    "CLEARING_AFTER_INTERVENTION": "Density declining steadily after opening a two-wheeler bypass lane.",
    "NO_DATA_UNCALIBRATED": "Missing or zero-area viewport input flagged safely as No Data.",
}


@dataclass(frozen=True)
class VehiclePlacement:
    """One detected road user represented in a fixed camera viewport.

    ``center_xy`` uses normalized coordinates from 0 to 1 so positions can be
    compared across frames without depending on the input image resolution.
    """
    label: str
    center_xy: Tuple[float, float]  # Normalized (cx, cy) in [0.0, 1.0]
    area_px: float = 0.0
    bbox: Optional[Tuple[int, int, int, int]] = None


@dataclass(frozen=True)
class FrameSnapshot:
    """Timestamped snapshot of fixed-viewport traffic counts and placements."""
    timestamp_sec: float
    viewport_area_px: float
    counts_by_class: Dict[str, int]
    placements: Tuple[VehiclePlacement, ...] = ()

    @classmethod
    def from_detection_record(
        cls,
        record: Dict[str, Any],
        timestamp_sec: float,
    ) -> "FrameSnapshot":
        """Convert a detector JSON record into analytics-ready counts and placements."""
        # Use nonzero fallback dimensions so malformed/missing dimensions cannot divide by zero.
        img_w = max(1.0, float(record.get("width", 1.0)))
        img_h = max(1.0, float(record.get("height", 1.0)))
        viewport_area = float(record.get("available_road_area_px", 0.0))
        # Exclude scene infrastructure and clamp negative counts before analytics.
        counts = {
            k: max(0, int(v))
            for k, v in record.get("counts_by_class", {}).items()
            if k in DEMAND_CLASSES
        }

        placements: List[VehiclePlacement] = []
        for det in record.get("detections", []):
            label = det.get("label", "")
            if label not in DEMAND_CLASSES:
                continue
            # The detector stores boxes as (x, y, width, height); reject malformed boxes.
            bbox = tuple(int(v) for v in det.get("bbox", (0, 0, 0, 0)))
            if len(bbox) != 4:
                continue
            x, y, w, h = bbox
            # Convert the box center to image-size-independent coordinates and keep it in bounds.
            cx = min(1.0, max(0.0, (x + w / 2.0) / img_w))
            cy = min(1.0, max(0.0, (y + h / 2.0) / img_h))
            # Prefer the detector's area value; use width * height if it was not supplied.
            area_px = max(0.0, float(det.get("area_px", w * h)))
            placements.append(
                VehiclePlacement(
                    label=label,
                    center_xy=(round(cx, 4), round(cy, 4)),
                    area_px=area_px,
                    bbox=bbox,
                )
            )
        return cls(
            timestamp_sec=float(timestamp_sec),
            viewport_area_px=viewport_area,
            counts_by_class=counts,
            placements=tuple(placements),
        )

    @classmethod
    def from_traffic_numbers(
        cls,
        timestamp_sec: float,
        counts_by_class: Dict[str, int],
        placements: Sequence[VehiclePlacement] = (),
        viewport_area_px: float = 200_000.0,
    ) -> "FrameSnapshot":
        """Build a snapshot from counts, using supplied or generated object positions."""
        # Keep only positive counts for known demand classes.
        clean_counts = {
            k: max(0, int(counts_by_class.get(k, 0)))
            for k in DEMAND_CLASSES
            if counts_by_class.get(k, 0) > 0
        }
        if placements:
            # Real or caller-provided coordinates are more informative than synthetic ones.
            resolved_placements = tuple(placements)
        else:
            # Synthesize deterministic non-overlapping placements when only counts are supplied.
            generated: List[VehiclePlacement] = []
            slot = 0
            for label in DEMAND_CLASSES:
                for _ in range(clean_counts.get(label, 0)):
                    # Spread objects over a repeatable grid so tests and demos are reproducible.
                    cx = round(0.12 + ((slot * 0.17) % 0.76), 4)
                    cy = round(0.45 + ((slot // 5) * 0.12) % 0.45, 4)
                    generated.append(
                        VehiclePlacement(
                            label=label,
                            center_xy=(cx, cy),
                            area_px=DEFAULT_BOX_AREA_PX[label],
                        )
                    )
                    slot += 1
            resolved_placements = tuple(generated)

        return cls(
            timestamp_sec=float(timestamp_sec),
            viewport_area_px=float(viewport_area_px),
            counts_by_class=clean_counts,
            placements=resolved_placements,
        )


@dataclass(frozen=True)
class DensityTrendResult:
    """Computed density, trend, stagnation, and clearance information for one time step."""
    timestamp_sec: float
    density_index: Optional[float]
    level: str
    weighted_count_pcu: float
    delta_density: Optional[float]
    trend_slope_per_min: Optional[float]
    trend_state: str  # BUILDING_UP, CLEARING, STAGNANT, STEADY_FLOW, INSUFFICIENT_HISTORY
    stagnation_ratio: float
    dominant_class: str
    estimated_clearance_min: Optional[float] = None


def _make_moving_placements(
    counts: Dict[str, int],
    step_idx: int,
) -> Tuple[VehiclePlacement, ...]:
    """Generate placements whose positions shift visibly between snapshots."""
    placements: List[VehiclePlacement] = []
    slot = 0
    for label in DEMAND_CLASSES:
        for _ in range(counts.get(label, 0)):
            # Advance positions with the step index while wrapping them inside the viewport.
            cx = round((0.15 + slot * 0.14 + step_idx * 0.11) % 0.85 + 0.08, 4)
            cy = round(0.45 + ((slot % 3) * 0.15), 4)
            placements.append(
                VehiclePlacement(
                    label=label,
                    center_xy=(cx, cy),
                    area_px=DEFAULT_BOX_AREA_PX[label],
                )
            )
            slot += 1
    return tuple(placements)


def _make_stationary_placements(counts: Dict[str, int]) -> Tuple[VehiclePlacement, ...]:
    """Generate fixed placements representing stagnant, non-moving vehicles."""
    placements: List[VehiclePlacement] = []
    slot = 0
    for label in DEMAND_CLASSES:
        for _ in range(counts.get(label, 0)):
            # Assign fixed grid positions; repeating this for each frame simulates no movement.
            cx = round(0.18 + (slot % 5) * 0.15, 4)
            cy = round(0.48 + (slot // 5) * 0.14, 4)
            placements.append(
                VehiclePlacement(
                    label=label,
                    center_xy=(cx, cy),
                    area_px=DEFAULT_BOX_AREA_PX[label],
                )
            )
            slot += 1
    return tuple(placements)


def build_use_case_snapshots(
    use_case_id: str,
    interval_sec: float = 4.0,
    steps: int = 15,
) -> List[FrameSnapshot]:
    """Generate deterministic timestamped frames for one built-in traffic scenario."""
    if use_case_id not in CONGESTION_USE_CASES:
        raise ValueError(f"Unknown use_case_id: {use_case_id}")

    snapshots: List[FrameSnapshot] = []
    for idx in range(steps):
        # Derive a repeatable timestamp for each sample in the scenario.
        ts = round(idx * interval_sec, 2)

        if use_case_id == "NO_DATA_UNCALIBRATED":
            # A zero-area viewport intentionally exercises the safe No Data path.
            snapshots.append(
                FrameSnapshot.from_traffic_numbers(
                    timestamp_sec=ts,
                    counts_by_class={},
                    viewport_area_px=0.0,
                )
            )
            continue

        if use_case_id == "FREE_FLOW_STEADY":
            # Low, constant demand with moving placements represents uncongested flow.
            counts = {"cars": 1, "scooters": 2, "people": 2}
            placements = _make_moving_placements(counts, idx)
        elif use_case_id == "MORNING_SURGE_BUILDING_UP":
            # Increase arrivals across steps to create a rising density trend.
            counts = {
                "cars": 2 + idx // 2,
                "motorbikes": 2 + idx // 3,
                "scooters": 3 + idx // 2,
                "people": 4 + idx // 2,
            }
            placements = _make_moving_placements(counts, idx)
        elif use_case_id == "DROPOFF_STAGNANT_GRIDLOCK":
            # Keep both the high counts and positions constant to model stalled traffic.
            counts = {"cars": 9, "motorbikes": 4, "scooters": 4, "people": 6}
            placements = _make_stationary_placements(counts)
        elif use_case_id == "STEADY_EQUILIBRIUM_FLOW":
            # Hold demand at a moderate level while vehicles continue moving.
            counts = {"cars": 4, "motorbikes": 3, "scooters": 4, "people": 4}
            placements = _make_moving_placements(counts, idx)
        else:  # CLEARING_AFTER_INTERVENTION
            # Decrease counts in stages, but keep a small baseline of users in the scene.
            drop = idx // 2
            counts = {
                "cars": max(1, 8 - drop),
                "motorbikes": max(1, 5 - drop // 2),
                "scooters": max(1, 6 - drop // 2),
                "people": max(2, 7 - drop // 2),
            }
            placements = _make_moving_placements(counts, idx)

        snapshots.append(
            FrameSnapshot.from_traffic_numbers(
                timestamp_sec=ts,
                counts_by_class=counts,
                placements=placements,
            )
        )

    return snapshots
