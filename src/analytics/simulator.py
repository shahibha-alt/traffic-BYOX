"""Density-trend simulation & plotting CLI for CampusFlow P1.

Simulates congestion use cases using timestamped FrameSnapshot records
(~15 images/minute at 4.0 s interval) and pure traffic numbers, or ingests
detection batch JSON from src/vision/static_detector.py.
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.analytics.congestion_model import (
    analyze_density_trend,
    evaluate_frame_congestion,
    step_queue_dynamics,
)
from src.analytics.data_model import (
    CONGESTION_USE_CASES,
    FrameSnapshot,
    build_use_case_snapshots,
)
from src.analytics.decision_engine import (
    recommend_from_trend,
    recommend_gate_actions,
)


@dataclass(frozen=True)
class TrendSimulationStep:
    """Single timestamped snapshot evaluation inside a density-trend simulation."""

    use_case: str
    timestamp_sec: float
    density_index: Optional[float]
    level: str
    delta_density: Optional[float]
    trend_slope_per_min: Optional[float]
    trend_state: str
    stagnation_ratio: float
    action_code: str
    priority: str
    recommendation: str


@dataclass(frozen=True)
class SimulationStep:
    """Legacy 45-minute queue simulation snapshot retained for compatibility."""

    minute_offset: int
    clock_time: str
    arrival_pcu: float
    effective_clearance_pcu: float
    queue_pcu: float
    congestion_index: float
    level: str
    action_code: str
    priority: str
    recommendation: str


def evaluate_snapshot_series(
    use_case_name: str,
    snapshots: List[FrameSnapshot],
    short_lag_sec: float = 8.0,
    trend_window_sec: float = 60.0,
) -> List[TrendSimulationStep]:
    """Step sequentially through timestamped snapshots to mirror live 15-img/min arrival."""
    results: List[TrendSimulationStep] = []
    for idx in range(len(snapshots)):
        history = snapshots[: idx + 1]
        trend = analyze_density_trend(
            history,
            short_lag_sec=short_lag_sec,
            trend_window_sec=trend_window_sec,
        )
        decision = recommend_from_trend(trend)
        results.append(
            TrendSimulationStep(
                use_case=use_case_name,
                timestamp_sec=trend.timestamp_sec,
                density_index=trend.density_index,
                level=trend.level,
                delta_density=trend.delta_density,
                trend_slope_per_min=trend.trend_slope_per_min,
                trend_state=trend.trend_state,
                stagnation_ratio=trend.stagnation_ratio,
                action_code=decision.action_code,
                priority=decision.priority,
                recommendation=decision.summary,
            )
        )
    return results


def simulate_density_trend_use_case(
    use_case_id: str,
    interval_sec: float = 4.0,
    steps: int = 15,
) -> List[TrendSimulationStep]:
    """Run one named congestion use case at the configured snapshot cadence."""
    snapshots = build_use_case_snapshots(
        use_case_id=use_case_id,
        interval_sec=interval_sec,
        steps=steps,
    )
    return evaluate_snapshot_series(use_case_id, snapshots)


def simulate_from_detection_batch(
    batch_summary_path: str | Path,
    interval_sec: float = 4.0,
) -> List[TrendSimulationStep]:
    """Convert a ``static_detector.py`` ``batch_summary.json`` into trend steps."""
    summary_file = Path(batch_summary_path)
    if not summary_file.is_file():
        raise FileNotFoundError(f"Batch summary not found: {summary_file}")

    payload = json.loads(summary_file.read_text(encoding="utf-8"))
    images = payload.get("images", [])
    snapshots = [
        FrameSnapshot.from_detection_record(record, timestamp_sec=idx * interval_sec)
        for idx, record in enumerate(images)
    ]
    return evaluate_snapshot_series("PICTURE_BATCH", snapshots)


def export_trend_outputs(
    steps_by_case: Dict[str, List[TrendSimulationStep]],
    output_dir: str | Path,
) -> Dict[str, Path]:
    """Export combined CSV, JSON summary, and density-trend PNG plot."""
    dest = Path(output_dir)
    dest.mkdir(parents=True, exist_ok=True)

    all_steps = [step for case_steps in steps_by_case.values() for step in case_steps]

    csv_path = dest / "density_trend_report.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        if all_steps:
            writer = csv.DictWriter(handle, fieldnames=list(asdict(all_steps[0]).keys()))
            writer.writeheader()
            for step in all_steps:
                writer.writerow(asdict(step))

    json_path = dest / "density_trend_summary.json"
    summary = {
        case_id: {
            "total_snapshots": len(case_steps),
            "final_level": case_steps[-1].level if case_steps else "No Data",
            "final_trend_state": case_steps[-1].trend_state if case_steps else "INSUFFICIENT_HISTORY",
            "final_action_code": case_steps[-1].action_code if case_steps else "CHECK_INPUT_SOURCE",
            "steps": [asdict(s) for s in case_steps],
        }
        for case_id, case_steps in steps_by_case.items()
    }
    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    plot_path = dest / "density_trend_plot.png"
    fig, ax = plt.subplots(figsize=(10, 5))
    for case_id, case_steps in steps_by_case.items():
        if case_id == "NO_DATA_UNCALIBRATED":
            continue
        xs = [s.timestamp_sec for s in case_steps]
        ys = [s.density_index if s.density_index is not None else 0.0 for s in case_steps]
        final_state = case_steps[-1].trend_state if case_steps else ""
        ax.plot(xs, ys, marker="o", linewidth=2, label=f"{case_id} ({final_state})")

    ax.axhspan(0.56, 0.75, color="#f0ad4e", alpha=0.14, label="Heavy Band")
    ax.axhspan(0.75, 1.05, color="#d9534f", alpha=0.14, label="Severe Band")
    ax.set_xlabel("Snapshot Time (seconds, 15 images/min = 4 s interval)")
    ax.set_ylabel("Fixed-Viewport Density Index (0-1)")
    ax.set_ylim(0, 1.05)
    ax.set_title("CampusFlow P1: Density-Trend Congestion Use Cases")
    ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout()
    fig.savefig(plot_path, dpi=150)
    plt.close(fig)

    return {"csv": csv_path, "json": json_path, "plot": plot_path}


def _default_peak_counts(minute_offset: int) -> Dict[str, int]:
    if 15 <= minute_offset <= 30:
        return {"cars": 6, "motorbikes": 7, "scooters": 8, "people": 12}
    if 8 <= minute_offset <= 38:
        return {"cars": 4, "motorbikes": 4, "scooters": 5, "people": 6}
    return {"cars": 1, "motorbikes": 2, "scooters": 2, "people": 3}


def _synthesize_record_from_counts(counts: Dict[str, int], road_area_px: float = 200_000.0) -> Dict[str, Any]:
    avg_box_px = {"cars": 7_500, "motorbikes": 3_000, "scooters": 2_600, "people": 1_800}
    detections = []
    for label, count in counts.items():
        box_area = avg_box_px.get(label, 0)
        for _ in range(max(0, count)):
            detections.append({"label": label, "area_px": box_area})
    return {
        "available_road_area_px": road_area_px,
        "counts_by_class": counts,
        "detections": detections,
    }


def simulate_peak_window(
    duration_minutes: int = 45,
    buffer_capacity_pcu: float = 15.0,
    base_clearance_pcu_per_min: float = 14.0,
    batch_summary_path: Optional[str | Path] = None,
) -> List[SimulationStep]:
    """Simulate a 45-minute 08:00-08:45 AM gate queue window."""
    batch_records: List[Dict[str, Any]] = []
    if batch_summary_path is not None:
        summary_file = Path(batch_summary_path)
        if summary_file.is_file():
            payload = json.loads(summary_file.read_text(encoding="utf-8"))
            batch_records = list(payload.get("images", []))

    queue_pcu = 0.0
    steps: List[SimulationStep] = []

    for minute in range(duration_minutes):
        if batch_records:
            record = batch_records[minute % len(batch_records)]
        else:
            record = _synthesize_record_from_counts(_default_peak_counts(minute))

        dwell_sec = 26.0 if 15 <= minute <= 30 else 14.0
        active_lanes = 2 if (steps and steps[-1].priority in ("HIGH", "CRITICAL")) else 1

        temp_metrics = evaluate_frame_congestion(
            record,
            queue_pcu=queue_pcu,
            buffer_capacity_pcu=buffer_capacity_pcu,
        )
        arrival_pcu = temp_metrics.weighted_demand_pcu
        queue_pcu, effective_clearance = step_queue_dynamics(
            current_queue_pcu=queue_pcu,
            arrival_pcu_per_min=arrival_pcu,
            base_clearance_pcu_per_min=base_clearance_pcu_per_min,
            dropoff_dwell_sec=dwell_sec,
            active_lanes=active_lanes,
        )
        metrics = evaluate_frame_congestion(
            record,
            queue_pcu=queue_pcu,
            buffer_capacity_pcu=buffer_capacity_pcu,
        )
        decision = recommend_gate_actions(
            metrics=metrics,
            queue_pcu=queue_pcu,
            dropoff_dwell_sec=dwell_sec,
            buffer_capacity_pcu=buffer_capacity_pcu,
        )

        steps.append(
            SimulationStep(
                minute_offset=minute,
                clock_time=f"08:{minute:02d}",
                arrival_pcu=arrival_pcu,
                effective_clearance_pcu=effective_clearance,
                queue_pcu=queue_pcu,
                congestion_index=metrics.congestion_index if metrics.congestion_index is not None else 0.0,
                level=metrics.level,
                action_code=decision.action_code,
                priority=decision.priority,
                recommendation=decision.summary,
            )
        )

    return steps


def export_simulation_outputs(steps: List[SimulationStep], output_dir: str | Path) -> Dict[str, Path]:
    """Write CSV report, JSON summary, and Matplotlib plot for peak-window simulation."""
    dest = Path(output_dir)
    dest.mkdir(parents=True, exist_ok=True)

    csv_path = dest / "simulation_report.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(asdict(steps[0]).keys()) if steps else [])
        if steps:
            writer.writeheader()
            for step in steps:
                writer.writerow(asdict(step))

    json_path = dest / "simulation_summary.json"
    summary_payload = {
        "total_minutes": len(steps),
        "peak_congestion_index": max((s.congestion_index for s in steps), default=0.0),
        "peak_queue_pcu": max((s.queue_pcu for s in steps), default=0.0),
        "steps": [asdict(s) for s in steps],
    }
    json_path.write_text(json.dumps(summary_payload, indent=2), encoding="utf-8")

    plot_path = dest / "simulation_plot.png"
    minutes = [s.minute_offset for s in steps]
    ci_vals = [s.congestion_index for s in steps]
    queue_vals = [s.queue_pcu for s in steps]

    fig, ax1 = plt.subplots(figsize=(10, 4.5))
    ax1.plot(minutes, ci_vals, color="#d9534f", linewidth=2, label="Congestion Index (0-1)")
    ax1.set_xlabel("Minutes after 08:00 AM")
    ax1.set_ylabel("Congestion Index", color="#d9534f")
    ax1.set_ylim(0, 1.05)
    ax1.axhspan(0.56, 0.75, color="#f0ad4e", alpha=0.15, label="Heavy Band")
    ax1.axhspan(0.75, 1.05, color="#d9534f", alpha=0.15, label="Severe Band")

    ax2 = ax1.twinx()
    ax2.plot(minutes, queue_vals, color="#0275d8", linestyle="--", linewidth=2, label="Queue (PCU)")
    ax2.set_ylabel("Queue Length (PCU)", color="#0275d8")

    plt.title("CampusFlow P1 Simulation: Atria Main Gate (08:00 - 08:45 AM)")
    fig.tight_layout()
    fig.savefig(plot_path, dpi=150)
    plt.close(fig)

    return {"csv": csv_path, "json": json_path, "plot": plot_path}


def main() -> None:
    parser = argparse.ArgumentParser(description="CampusFlow P1 Density-Trend & Gate Congestion Simulator")
    parser.add_argument("--use-case", default="all", help="Use case ID, 'all', or 'peak'")
    parser.add_argument("--interval-sec", type=float, default=4.0, help="Snapshot interval (4.0 s = 15 img/min)")
    parser.add_argument("--steps", type=int, default=15, help="Snapshots per use case")
    parser.add_argument("--output-dir", default="outputs/simulation", help="Directory for CSV, JSON, and PNG plot")
    parser.add_argument("--batch-json", default=None, help="Optional detection batch_summary.json from static_detector")
    args = parser.parse_args()

    if args.batch_json:
        batch_steps = simulate_from_detection_batch(args.batch_json, interval_sec=args.interval_sec)
        paths = export_trend_outputs({"PICTURE_BATCH": batch_steps}, args.output_dir)
        last = batch_steps[-1]
        print(f"Batch simulated ({len(batch_steps)} frames) | Final: {last.level} / {last.trend_state} -> {last.action_code}")
        print(f"Artifacts written: {paths['csv']}, {paths['json']}, {paths['plot']}")
        return

    if args.use_case == "peak":
        steps = simulate_peak_window()
        paths = export_simulation_outputs(steps, args.output_dir)
        print(f"Simulated {len(steps)} min | Peak CI={max(s.congestion_index for s in steps):.2f}")
        print(f"Artifacts written: {paths['csv']}, {paths['json']}, {paths['plot']}")
        return

    case_ids = list(CONGESTION_USE_CASES.keys()) if args.use_case == "all" else [args.use_case]
    results = {
        cid: simulate_density_trend_use_case(cid, interval_sec=args.interval_sec, steps=args.steps)
        for cid in case_ids
    }
    paths = export_trend_outputs(results, args.output_dir)
    for cid, csteps in results.items():
        last = csteps[-1]
        print(f"{cid}: density={last.density_index} ({last.level}) | trend={last.trend_state} | action={last.action_code}")
    print(f"Artifacts written: {paths['csv']}, {paths['json']}, {paths['plot']}")


if __name__ == "__main__":
    main()
