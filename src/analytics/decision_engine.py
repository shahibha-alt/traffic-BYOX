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


def recommend_gate_actions(
    metrics: CongestionMetrics,
    queue_pcu: float,
    dropoff_dwell_sec: float,
    buffer_capacity_pcu: float = 15.0,
) -> DecisionRecommendation:
    """Produce a fast deterministic action recommendation for Atria's gate."""
    # Missing measurements should trigger a data-quality check, not a traffic action.
    if metrics.congestion_index is None or metrics.level == "No Data":
        return DecisionRecommendation(
            action_code="CHECK_INPUT_SOURCE",
            priority="HIGH",
            summary="No valid gate frame or road area calibration available.",
            reasons=["Congestion metrics returned 'No Data'."],
        )
    # Keep the measured context with every recommendation for operator review.
    reasons: List[str] = [
        f"Congestion Index={metrics.congestion_index:.2f} ({metrics.level})",
        f"Queue={queue_pcu:.1f}/{buffer_capacity_pcu:.1f} PCU",
    ]

    # Severe density or a full buffer requires a critical action regardless of class.
    if metrics.level == "Severe" or queue_pcu >= buffer_capacity_pcu:
        reasons.append(f"Dominant pressure={metrics.dominant_class}, dwell={dropoff_dwell_sec:.0f}s")
        # Long dwell or car-dominated pressure is handled by moving drop-offs away from the gate.
        if dropoff_dwell_sec >= 20.0 or metrics.dominant_class == "cars":
            return DecisionRecommendation(
                action_code="DIVERT_DROP_OFF_BEFORE_GATE",
                priority="CRITICAL",
                summary="Divert car drop-offs 50m ahead of gate and open overflow lane.",
                reasons=reasons,
            )
        # Otherwise prioritize keeping smaller two-wheelers moving through a bypass.
        return DecisionRecommendation(
            action_code="HOLD_HEAVY_ENTRY_AND_OPEN_2W_BYPASS",
            priority="CRITICAL",
            summary="Open emergency 2-wheeler bypass and meter gate entry until queue clears.",
            reasons=reasons,
        )
    if metrics.level == "Heavy":
        # Match the intervention to the largest demand class where possible.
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
        # For other heavy traffic, short, actively managed drop-offs reduce blockage.
        return DecisionRecommendation(
            action_code="ENFORCE_15S_DROP_OFF_MARSHAL",
            priority="HIGH",
            summary="Deploy gate marshal to enforce <=15s vehicle drop-off clearance.",
            reasons=reasons,
        )
    if metrics.level == "Moderate":
        # A long dwell time can turn moderate demand into a gate-throat obstruction.
        if dropoff_dwell_sec >= 20.0:
            reasons.append(f"Elevated drop-off dwell={dropoff_dwell_sec:.0f}s")
            return DecisionRecommendation(
                action_code="KEEP_DROP_OFF_ZONE_MOVING",
                priority="MEDIUM",
                summary="Wave drop-off cars forward to keep gate throat clear before surge peaks.",
                reasons=reasons,
            )
        # Without a dwell issue, monitor and prepare rather than divert traffic early.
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


def recommend_from_trend(result: DensityTrendResult) -> DecisionRecommendation:
    """Translate fixed-viewport density, trend state, and stagnation into gate actions."""
    # Avoid inferring a trend or action when the viewport could not be measured.
    if result.density_index is None or result.level == "No Data":
        return DecisionRecommendation(
            action_code="CHECK_INPUT_SOURCE",
            priority="HIGH",
            summary="No valid gate frame or road area calibration available.",
            reasons=["Density analysis returned 'No Data'."],
        )

    # Include available trend evidence so staff can understand why the rule fired.
    reasons: List[str] = [
        f"Density Index={result.density_index:.2f} ({result.level})",
        f"Trend={result.trend_state}",
        f"Stagnation={result.stagnation_ratio:.2f}",
        f"Dominant={result.dominant_class}",
    ]
    if result.delta_density is not None:
        reasons.append(f"Delta={result.delta_density:+.2f}")
    if result.trend_slope_per_min is not None:
        reasons.append(f"Slope={result.trend_slope_per_min:+.2f}/min")

    # Stagnation takes precedence over trend direction because stationary traffic needs action.
    if result.trend_state == "STAGNANT":
        # Escalate more strongly when the stationary queue is already heavy or severe.
        priority = "CRITICAL" if result.level in ("Heavy", "Severe") else "HIGH"
        return DecisionRecommendation(
            action_code="CLEAR_STAGNANT_OBSTRUCTION",
            priority=priority,
            summary="Stationary vehicles detected across consecutive frames; dispatch marshal to clear gate throat.",
            reasons=reasons,
        )

    if result.trend_state == "CLEARING":
        # Return to normal operations only once density is back to Free Flow.
        if result.level == "Free Flow":
            return DecisionRecommendation(
                action_code="MAINTAIN_NORMAL_OPS",
                priority="NONE",
                summary="Queue has cleared to Free Flow; return to normal single-lane operations.",
                reasons=reasons,
            )
        return DecisionRecommendation(
            action_code="MAINTAIN_ACTIVE_DIVERSION_UNTIL_CLEAR",
            priority="LOW",
            summary="Traffic density is declining; hold active diversion until gate reaches Free Flow.",
            reasons=reasons,
        )

    if result.trend_state == "BUILDING_UP":
        # At high density, use the leading class and severity to choose an intervention.
        if result.level in ("Heavy", "Severe"):
            if result.dominant_class in ("motorbikes", "scooters"):
                return DecisionRecommendation(
                    action_code="OPEN_DEDICATED_2W_LANE",
                    priority="HIGH",
                    summary="Rising two-wheeler surge; open dedicated left two-wheeler bypass lane.",
                    reasons=reasons,
                )
            if result.dominant_class == "people":
                return DecisionRecommendation(
                    action_code="SEPARATE_PEDESTRIAN_CORRIDOR",
                    priority="HIGH",
                    summary="Rising pedestrian crowd at gate; channel walkers along side corridor.",
                    reasons=reasons,
                )
            # A severe non-specialized surge calls for upstream diversion.
            if result.level == "Severe":
                return DecisionRecommendation(
                    action_code="DIVERT_DROP_OFF_BEFORE_GATE",
                    priority="CRITICAL",
                    summary="Severe density buildup; divert car drop-offs 50m ahead of main gate.",
                    reasons=reasons,
                )
            # Heavy non-severe buildup defaults to active drop-off management.
            return DecisionRecommendation(
                action_code="ENFORCE_15S_DROP_OFF_MARSHAL",
                priority="HIGH",
                summary="Heavy buildup led by cars; deploy marshal for <=15s drop-off clearance.",
                reasons=reasons,
            )
        if result.level == "Moderate":
            # Stage capacity early when the trend rises but has not reached heavy density.
            return DecisionRecommendation(
                action_code="MONITOR_PEAK_SURGE",
                priority="MEDIUM",
                summary="Moderate density building up; stage cones for secondary two-wheeler lane.",
                reasons=reasons,
            )

    if result.trend_state == "STEADY_FLOW":
        # Stable density is not necessarily safe to ignore if it is already high.
        if result.level == "Free Flow":
            return DecisionRecommendation(
                action_code="MAINTAIN_NORMAL_OPS",
                priority="NONE",
                summary="Gate flow is steady and uncongested; maintain normal operations.",
                reasons=reasons,
            )
        priority = "MEDIUM" if result.level in ("Heavy", "Severe") else "LOW"
        return DecisionRecommendation(
            action_code="MONITOR_EQUILIBRIUM_FLOW",
            priority=priority,
            summary="High but moving equilibrium flow; monitor without halting moving lanes.",
            reasons=reasons,
        )

    # For initial or insufficient-history snapshots, wait for more evidence before escalating.
    if result.level == "Free Flow":
        return DecisionRecommendation(
            action_code="MAINTAIN_NORMAL_OPS",
            priority="NONE",
            summary="Initial snapshot in Free Flow; awaiting additional frames for trend confirmation.",
            reasons=reasons,
        )
    return DecisionRecommendation(
        action_code="MONITOR_PEAK_SURGE",
        priority="LOW",
        summary="Awaiting 2-3 frames to confirm whether density is building or clearing.",
        reasons=reasons,
    )
