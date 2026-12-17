from __future__ import annotations
import argparse
import csv
from dataclasses import asdict, dataclass
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence
import matplotlib
# Select a file-rendering backend so simulations work without opening a GUI window.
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
from src.analytics.decision_engine import recommend_from_trend, recommend_gate_actions


@dataclass(frozen=True)
class TrendSimulationStep:
    """Single timestamped snapshot evaluated by the density-trend analytics engine."""
    use_case_id: str
    timestamp_sec: float
    density_index: Optional[float]
    level: str
    weighted_count_pcu: float
    delta_density: Optional[float]
    trend_slope_per_min: Optional[float]
    trend_state: str
    stagnation_ratio: float
    dominant_class: str
    estimated_clearance_min: Optional[float]
    action_code: str
    priority: str
    recommendation: str


@dataclass(frozen=True)
class SimulationStep:
    """Single 1-minute simulation snapshot during 8:00-8:45 AM."""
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


def _default_peak_counts(minute_offset: int) -> Dict[str, int]:
    """Synthetic 8:00-8:45 AM bell-shaped arrival profile for demo runs."""
    # Surge peaks between 08:15 and 08:30 (minutes 15..30).
    if 15 <= minute_offset <= 30:
        return {"cars": 6, "motorbikes": 7, "scooters": 8, "people": 12}
    if 8 <= minute_offset <= 38:
        return {"cars": 4, "motorbikes": 4, "scooters": 5, "people": 6}
    return {"cars": 1, "motorbikes": 2, "scooters": 2, "people": 3}


def _synthesize_record_from_counts(counts: Dict[str, int], road_area_px: float = 200_000.0) -> Dict[str, Any]:
    """Build a detection-compatible record from class counts when no batch JSON is given."""
    # Approximate detector box areas let count-only inputs use the same congestion pipeline.
    avg_box_px = {"cars": 7_500, "motorbikes": 3_000, "scooters": 2_600, "people": 1_800}
    detections = []
    for label, count in counts.items():
        box_area = avg_box_px.get(label, 0)
        # Represent each counted object as one detection with a typical class area.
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
    """Simulate the 8:00-8:45 AM gate congestion curve and recommended actions."""
    batch_records: List[Dict[str, Any]] = []
    if batch_summary_path is not None:
        summary_file = Path(batch_summary_path)
        if summary_file.is_file():
            # A detector batch stores its individual frame records under the "images" key.
            payload = json.loads(summary_file.read_text(encoding="utf-8"))
            batch_records = list(payload.get("images", []))
    queue_pcu = 0.0
    steps: List[SimulationStep] = []
    for minute in range(duration_minutes):
        if batch_records:
            # Reuse batch frames cyclically if the requested simulation is longer than the batch.
            record = batch_records[minute % len(batch_records)]
            counts = record.get("counts_by_class", {})
        else:
            counts = _default_peak_counts(minute)
            record = _synthesize_record_from_counts(counts)
        # Peak drop-off dwell climbs during 8:15-8:30 surge.
        dwell_sec = 26.0 if 15 <= minute <= 30 else 14.0
        # Open an extra virtual lane once recommended in the previous minute.
        active_lanes = 2 if (steps and steps[-1].priority in ("HIGH", "CRITICAL")) else 1
        # Calculate arrivals from the current input before updating the queue for this minute.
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

        # Format simulation time as clock minutes after 08:00 and preserve this step's results.
        clock_time = f"08:{minute:02d}"
        steps.append(
            SimulationStep(
                minute_offset=minute,
                clock_time=clock_time,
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
    """Write CSV report, JSON summary, and Matplotlib plot into ``output_dir``."""
    dest = Path(output_dir)
    dest.mkdir(parents=True, exist_ok=True)
    # The CSV is convenient for spreadsheets; omit its header when there are no rows.
    csv_path = dest / "simulation_report.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(asdict(steps[0]).keys()) if steps else [])
        if steps:
            writer.writeheader()
            for step in steps:
                writer.writerow(asdict(step))
    json_path = dest / "simulation_summary.json"
    # Store aggregate peaks alongside the full per-minute history.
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
    # Use separate y-axes because density (0-1) and queue PCU have different units.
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


def evaluate_snapshot_series(
    use_case_id: str,
    snapshots: Sequence[FrameSnapshot],
) -> List[TrendSimulationStep]:
    """Evaluate a chronological FrameSnapshot sequence step-by-step."""
    # Sort input and evaluate prefixes so each step only sees current and earlier frames.
    ordered = sorted(snapshots, key=lambda s: s.timestamp_sec)
    steps: List[TrendSimulationStep] = []
    for idx in range(len(ordered)):
        prefix = ordered[: idx + 1]
        # Recompute trend evidence as each new snapshot becomes available.
        trend = analyze_density_trend(prefix)
        rec = recommend_from_trend(trend)
        steps.append(
            TrendSimulationStep(
                use_case_id=use_case_id,
                timestamp_sec=trend.timestamp_sec,
                density_index=trend.density_index,
                level=trend.level,
                weighted_count_pcu=trend.weighted_count_pcu,
                delta_density=trend.delta_density,
                trend_slope_per_min=trend.trend_slope_per_min,
                trend_state=trend.trend_state,
                stagnation_ratio=trend.stagnation_ratio,
                dominant_class=trend.dominant_class,
                estimated_clearance_min=trend.estimated_clearance_min,
                action_code=rec.action_code,
                priority=rec.priority,
                recommendation=rec.summary,
            )
        )
    return steps


def simulate_density_trend_use_case(
    use_case_id: str,
    interval_sec: float = 4.0,
    steps: int = 15,
) -> List[TrendSimulationStep]:
    """Build and evaluate a named congestion use-case snapshot series."""
    # Reuse the canonical scenario definitions from the data model.
    snapshots = build_use_case_snapshots(
        use_case_id=use_case_id,
        interval_sec=interval_sec,
        steps=steps,
    )
    return evaluate_snapshot_series(use_case_id, snapshots)


def simulate_from_detection_batch(
    batch_summary_path: str | Path,
    interval_sec: float = 4.0,
    use_case_id: str = "BATCH_DETECTIONS",
) -> List[TrendSimulationStep]:
    """Convert a static_detector ``batch_summary.json`` into trend simulation steps."""
    summary_file = Path(batch_summary_path)
    if not summary_file.is_file():
        raise FileNotFoundError(f"Batch summary file not found: {summary_file}")
    # Convert each detector result into a snapshot at the configured sampling cadence.
    payload = json.loads(summary_file.read_text(encoding="utf-8"))
    records = list(payload.get("images", []))
    snapshots = [
        FrameSnapshot.from_detection_record(
            record,
            timestamp_sec=round(idx * float(interval_sec), 2),
        )
        for idx, record in enumerate(records)
    ]
    return evaluate_snapshot_series(use_case_id, snapshots)


def export_trend_outputs(
    results_by_case: Dict[str, List[TrendSimulationStep]],
    output_dir: str | Path,
) -> Dict[str, Path]:
    """Export density-trend CSV, JSON summary, and comparison plot into ``output_dir``."""
    dest = Path(output_dir)
    dest.mkdir(parents=True, exist_ok=True)

    # Flatten scenarios into one table while retaining the use-case ID on each row.
    all_steps: List[TrendSimulationStep] = [
        step for case_steps in results_by_case.values() for step in case_steps
    ]
    csv_path = dest / "density_trend_report.csv"
    # Use dataclass fields for a valid header even when there are no simulation rows.
    fieldnames = list(asdict(all_steps[0]).keys()) if all_steps else list(TrendSimulationStep.__dataclass_fields__.keys())
    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for step in all_steps:
            writer.writerow(asdict(step))

    json_path = dest / "density_trend_summary.json"
    summary_cases: Dict[str, Any] = {}
    for cid, case_steps in results_by_case.items():
        # Keep each use case's final state/action plus its complete step history.
        last = case_steps[-1] if case_steps else None
        summary_cases[cid] = {
            "total_steps": len(case_steps),
            "final_density_index": last.density_index if last else None,
            "final_level": last.level if last else "No Data",
            "final_trend_state": last.trend_state if last else "INSUFFICIENT_HISTORY",
            "final_action_code": last.action_code if last else "CHECK_INPUT_SOURCE",
            "steps": [asdict(s) for s in case_steps],
        }
    json_path.write_text(json.dumps({"use_cases": summary_cases}, indent=2), encoding="utf-8")

    plot_path = dest / "density_trend_plot.png"
    fig, ax = plt.subplots(figsize=(10, 4.8))
    for cid, case_steps in results_by_case.items():
        if not case_steps:
            continue
        # Plot missing density as zero so the line can still be drawn for No Data steps.
        xs = [s.timestamp_sec for s in case_steps]
        ys = [s.density_index if s.density_index is not None else 0.0 for s in case_steps]
        ax.plot(xs, ys, marker="o", markersize=3.5, linewidth=1.8, label=cid)
    ax.axhspan(0.56, 0.75, color="#f0ad4e", alpha=0.12)
    ax.axhspan(0.75, 1.05, color="#d9534f", alpha=0.12)
    ax.set_xlabel("Snapshot Time (s) — 15 images/min (4 s interval)")
    ax.set_ylabel("Fixed-Viewport Density (0-1)")
    ax.set_ylim(0, 1.05)
    ax.set_title("CampusFlow P1 Density-Trend Comparison Across Use Cases")
    if results_by_case:
        ax.legend(loc="upper left", fontsize=7.5, ncol=2)
    fig.tight_layout()
    fig.savefig(plot_path, dpi=150)
    plt.close(fig)
    return {"csv": csv_path, "json": json_path, "plot": plot_path}


def main() -> None:
    """Parse CLI options and run the requested simulation/reporting mode."""
    parser = argparse.ArgumentParser(description="CampusFlow 8:00-8:45 AM Gate Congestion Simulator")
    parser.add_argument("--output-dir", default="outputs/simulation", help="Directory for CSV, JSON, and PNG plot")
    parser.add_argument("--batch-json", default=None, help="Optional detection batch_summary.json from static_detector")
    parser.add_argument(
        "--use-case",
        default=None,
        choices=list(CONGESTION_USE_CASES.keys()) + ["all"],
        help="Run density-trend simulation for one use case or 'all'",
    )
    parser.add_argument("--interval-sec", type=float, default=4.0, help="Sampling interval in seconds (default 4.0)")
    parser.add_argument("--steps", type=int, default=15, help="Number of snapshots per use case (default 15)")
    args = parser.parse_args()

    # Explicit use-case mode runs built-in trend scenarios and exports comparison outputs.
    if args.use_case is not None:
        case_ids = list(CONGESTION_USE_CASES.keys()) if args.use_case == "all" else [args.use_case]
        results = {
            cid: simulate_density_trend_use_case(cid, interval_sec=args.interval_sec, steps=args.steps)
            for cid in case_ids
        }
        paths = export_trend_outputs(results, args.output_dir)
        print(f"Simulated {len(case_ids)} density-trend use case(s) at {args.interval_sec:.1f}s cadence.")
        print(f"Artifacts written: {paths['csv']}, {paths['json']}, {paths['plot']}")
        return

    # Batch mode exports both frame-by-frame trend analysis and the 45-minute queue simulation.
    if args.batch_json is not None:
        trend_steps = simulate_from_detection_batch(args.batch_json, interval_sec=args.interval_sec)
        trend_paths = export_trend_outputs({"BATCH_DETECTIONS": trend_steps}, args.output_dir)
        peak_steps = simulate_peak_window(batch_summary_path=args.batch_json)
        peak_paths = export_simulation_outputs(peak_steps, args.output_dir)
        print(
            f"Simulated batch ({len(trend_steps)} snapshots) + 45-min peak window. "
            f"Artifacts: {trend_paths['plot']}, {peak_paths['plot']}"
        )
        return

    # Default mode runs the synthetic peak-hour profile and exports its reports.
    steps = simulate_peak_window(batch_summary_path=args.batch_json)
    paths = export_simulation_outputs(steps, args.output_dir)
    peak_ci = max(s.congestion_index for s in steps)
    peak_q = max(s.queue_pcu for s in steps)
    print(f"Simulated {len(steps)} min | Peak CI={peak_ci:.2f} | Peak Queue={peak_q:.1f} PCU")
    print(f"Artifacts written: {paths['csv']}, {paths['json']}, {paths['plot']}")


if __name__ == "__main__":
    main()
