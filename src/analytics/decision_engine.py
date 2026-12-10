"""Fast deterministic ('Type One') gate decision recommendation engine.

Translates CongestionMetrics and queue/dwell state into immediate,
explainable operational recommendations without slow LLM round-trips.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

from src.analytics.congestion_model import CongestionMetrics


@dataclass(frozen=True)
class DecisionRecommendation:
    """Targeted gate-management recommendation with priority and rationale."""

    action_code: str
    priority: str  # NONE, LOW, MEDIUM, HIGH, CRITICAL
    summary: str
    reasons: List[str]


def recommend_gate_actions(
    metrics: CongestionMetrics,
    queue_pcu: float,
    dropoff_dwell_sec: float,
    buffer_capacity_pcu: float = 15.0,
) -> DecisionRecommendation:
    """Produce a fast deterministic action recommendation for Atria's gate."""
    if metrics.congestion_index is None or metrics.level == "No Data":
        return DecisionRecommendation(
            action_code="CHECK_INPUT_SOURCE",
            priority="HIGH",
            summary="No valid gate frame or road area calibration available.",
            reasons=["Congestion metrics returned 'No Data'."],
        )

    reasons: List[str] = [
        f"Congestion Index={metrics.congestion_index:.2f} ({metrics.level})",
        f"Queue={queue_pcu:.1f}/{buffer_capacity_pcu:.1f} PCU",
    ]

    if metrics.level == "Severe" or queue_pcu >= buffer_capacity_pcu:
        reasons.append(f"Dominant pressure={metrics.dominant_class}, dwell={dropoff_dwell_sec:.0f}s")
        if dropoff_dwell_sec >= 20.0 or metrics.dominant_class == "cars":
            return DecisionRecommendation(
                action_code="DIVERT_DROP_OFF_BEFORE_GATE",
                priority="CRITICAL",
                summary="Divert car drop-offs 50m ahead of gate and open overflow lane.",
                reasons=reasons,
            )
        return DecisionRecommendation(
            action_code="HOLD_HEAVY_ENTRY_AND_OPEN_2W_BYPASS",
            priority="CRITICAL",
            summary="Open emergency 2-wheeler bypass and meter gate entry until queue clears.",
            reasons=reasons,
        )

    if metrics.level == "Heavy":
        reasons.append(f"Dominant class={metrics.dominant_class}")
        if metrics.dominant_class in ("motorbikes", "scooters"):
            return DecisionRecommendation(
                action_code="OPEN_DEDICATED_2W_LANE",
                priority="HIGH",
                summary="Separate two-wheelers into dedicated left gate lane to restore flow.",
                reasons=reasons,
            )
        if metrics.dominant_class == "people":
            return DecisionRecommendation(
                action_code="SEPARATE_PEDESTRIAN_CORRIDOR",
                priority="HIGH",
                summary="Channel pedestrians along side walkway away from vehicle gate throat.",
                reasons=reasons,
            )
        return DecisionRecommendation(
            action_code="ENFORCE_15S_DROP_OFF_MARSHAL",
            priority="HIGH",
            summary="Deploy gate marshal to enforce <=15s vehicle drop-off clearance.",
            reasons=reasons,
        )

    if metrics.level == "Moderate":
        if dropoff_dwell_sec >= 20.0:
            reasons.append(f"Elevated drop-off dwell={dropoff_dwell_sec:.0f}s")
            return DecisionRecommendation(
                action_code="KEEP_DROP_OFF_ZONE_MOVING",
                priority="MEDIUM",
                summary="Wave drop-off cars forward to keep gate throat clear before surge peaks.",
                reasons=reasons,
            )
        return DecisionRecommendation(
            action_code="MONITOR_PEAK_SURGE",
            priority="LOW",
            summary="Prepare secondary two-wheeler cone lane as morning arrivals build.",
            reasons=reasons,
        )

    return DecisionRecommendation(
        action_code="MAINTAIN_NORMAL_OPS",
        priority="NONE",
        summary="Gate flow is healthy; maintain standard single-lane operations.",
        reasons=reasons,
    )
