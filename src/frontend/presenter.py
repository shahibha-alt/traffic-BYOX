"""Pure-Python presentation helpers shared by the Streamlit dashboard and tests."""

from __future__ import annotations

from typing import Dict, List, Tuple

from src.analytics.congestion_model import analyze_density_trend
from src.analytics.data_model import (
    FrameSnapshot,
    VehiclePlacement,
    _make_moving_placements,
    _make_stationary_placements,
)
from src.analytics.decision_engine import DecisionRecommendation, recommend_from_trend
from src.analytics.simulator import TrendSimulationStep, evaluate_snapshot_series


def run_what_if_scenario(
    cars: int,
    motorbikes: int,
    scooters: int,
    people: int,
    stationary: bool,
    interval_sec: float = 4.0,
    steps: int = 4,
    viewport_area_px: float = 200_000.0,
) -> Tuple[List[TrendSimulationStep], DecisionRecommendation]:
    """Build a short snapshot sequence from interactive counts & movement mode.

    Lets presenters demonstrate live how identical vehicle counts produce
    ``STAGNANT`` when stationary across 2-3 frames versus ``STEADY_FLOW`` when
    vehicles continue moving.
    """
    counts: Dict[str, int] = {
        "cars": max(0, int(cars)),
        "motorbikes": max(0, int(motorbikes)),
        "scooters": max(0, int(scooters)),
        "people": max(0, int(people)),
    }

    snapshots: List[FrameSnapshot] = []
    for idx in range(max(2, steps)):
        placements: Tuple[VehiclePlacement, ...] = (
            _make_stationary_placements(counts)
            if stationary
            else _make_moving_placements(counts, idx)
        )
        snapshots.append(
            FrameSnapshot.from_traffic_numbers(
                timestamp_sec=idx * interval_sec,
                counts_by_class=counts,
                placements=placements,
                viewport_area_px=viewport_area_px,
            )
        )

    evaluated = evaluate_snapshot_series("WHAT_IF", snapshots)
    latest_trend = analyze_density_trend(snapshots)
    recommendation = recommend_from_trend(latest_trend)
    return evaluated, recommendation
