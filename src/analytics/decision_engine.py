"""Fast deterministic ('Type One') gate decision recommendation engine.

Translates DensityTrendResult (fixed-viewport density, 5-10 s delta, 30 s-2 min
trend, and 2-3 frame stagnation state) or CongestionMetrics into immediate,
explainable gate recommendations without LLM latency.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

from src.analytics.congestion_model import CongestionMetrics
from src.analytics.data_model import DensityTrendResult


@dataclass(frozen=True)
class DecisionRecommendation:
    """Targeted gate-management recommendation with priority and rationale."""

    action_code: str
    priority: str  # NONE, LOW, MEDIUM, HIGH, CRITICAL
    summary: str
    reasons: List[str]


def recommend_from_trend(trend: DensityTrendResult) -> DecisionRecommendation:
    """Produce a fast deterministic recommendation from density + trend + stagnation."""
    if trend.density_index is None or trend.level == "No Data":
        return DecisionRecommendation(
            action_code="CHECK_INPUT_SOURCE",
            priority="HIGH",
            summary="No valid snapshot or fixed-viewport area available.",
            reasons=["Density analysis returned 'No Data'."],
        )

    reasons: List[str] = [
        f"Density={trend.density_index:.2f} ({trend.level})",
        f"Trend={trend.trend_state}, Stagnation={trend.stagnation_ratio:.2f}",
    ]
    if trend.delta_density is not None:
        reasons.append(f"Delta(5-10s)={trend.delta_density:+.2f}")

    # 1. Stagnant vehicles across 2-3 frames indicate physical blockage / dwell stall.
    if trend.trend_state == "STAGNANT":
        if trend.level in ("Heavy", "Severe"):
            return DecisionRecommendation(
                action_code="CLEAR_STAGNANT_OBSTRUCTION",
                priority="CRITICAL",
                summary="Clear stationary drop-off vehicles blocking the gate and divert incoming cars.",
                reasons=reasons + [f"Dominant class={trend.dominant_class}"],
            )
        return DecisionRecommendation(
            action_code="DEPLOY_GATE_MARSHAL_ON_STAGNATION",
            priority="HIGH",
            summary="Vehicles stationary across 2-3 snapshots; dispatch marshal to clear gate throat.",
            reasons=reasons,
        )

    # 2. Rising density requires proactive lane or drop-off diversion.
    if trend.trend_state == "BUILDING_UP":
        reasons.append(f"Dominant class={trend.dominant_class}")
        if trend.level in ("Heavy", "Severe"):
            if trend.dominant_class in ("motorbikes", "scooters"):
                return DecisionRecommendation(
                    action_code="OPEN_DEDICATED_2W_LANE",
                    priority="HIGH",
                    summary="Open dedicated two-wheeler bypass lane to relieve rising gate load.",
                    reasons=reasons,
                )
            if trend.dominant_class == "people":
                return DecisionRecommendation(
                    action_code="SEPARATE_PEDESTRIAN_CORRIDOR",
                    priority="HIGH",
                    summary="Channel pedestrians onto side walkway as gate density rises.",
                    reasons=reasons,
                )
            return DecisionRecommendation(
                action_code="DIVERT_DROP_OFF_BEFORE_GATE",
                priority="CRITICAL" if trend.level == "Severe" else "HIGH",
                summary="Shift car drop-offs 50m ahead of gate before stagnant queue locks up.",
                reasons=reasons,
            )
        return DecisionRecommendation(
            action_code="PREPARE_SECONDARY_LANE",
            priority="MEDIUM",
            summary="Density trending upward; stage cones for secondary two-wheeler lane.",
            reasons=reasons,
        )

    # 3. Falling density should hold current mitigation without over-escalating.
    if trend.trend_state == "CLEARING":
        priority = "LOW" if trend.level in ("Moderate", "Heavy", "Severe") else "NONE"
        return DecisionRecommendation(
            action_code="MAINTAIN_ACTIVE_DIVERSION_UNTIL_CLEAR",
            priority=priority,
            summary="Congestion is clearing; keep active lane split until density reaches Free Flow.",
            reasons=reasons,
        )

    # 4. Constant density with moving vehicles = steady inflow/outflow equilibrium.
    if trend.trend_state == "STEADY_FLOW":
        if trend.level in ("Heavy", "Severe"):
            return DecisionRecommendation(
                action_code="MONITOR_HIGH_THROUGHPUT_EQUILIBRIUM",
                priority="MEDIUM",
                summary="High throughput equilibrium (inflow ~= outflow); keep gate marshals alert.",
                reasons=reasons,
            )
        if trend.level == "Moderate":
            return DecisionRecommendation(
                action_code="MONITOR_EQUILIBRIUM_FLOW",
                priority="LOW",
                summary="Moderate steady flow; continue sampling every 4s without intervention.",
                reasons=reasons,
            )
        return DecisionRecommendation(
            action_code="MAINTAIN_NORMAL_OPS",
            priority="NONE",
            summary="Free-flow steady traffic; maintain standard gate operations.",
            reasons=reasons,
        )

    return DecisionRecommendation(
        action_code="COLLECT_NEXT_SNAPSHOT",
        priority="LOW",
        summary="Awaiting 2+ snapshots (5-10s apart) to establish density trend.",
        reasons=reasons,
    )


def recommend_gate_actions(
    metrics: CongestionMetrics,
    queue_pcu: float,
    dropoff_dwell_sec: float,
    buffer_capacity_pcu: float = 15.0,
) -> DecisionRecommendation:
    """Legacy CongestionMetrics recommendation helper retained for compatibility."""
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
