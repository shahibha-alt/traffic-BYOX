"""8:00-8:45 AM Atria Main Gate congestion & decision simulation CLI.

Demonstrates the mathematical congestion model + Type One decision engine
across a 45-minute peak arrival window (or driven by a detection batch JSON)
and exports CSV, JSON, and a visual Matplotlib summary plot.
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
    evaluate_frame_congestion,
    step_queue_dynamics,
)
from src.analytics.decision_engine import recommend_gate_actions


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
    """Simulate the 8:00-8:45 AM gate congestion curve and recommended actions."""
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
            counts = record.get("counts_by_class", {})
        else:
            counts = _default_peak_counts(minute)
            record = _synthesize_record_from_counts(counts)

        # Peak drop-off dwell climbs during 8:15-8:30 surge.
        dwell_sec = 26.0 if 15 <= minute <= 30 else 14.0
        # Open an extra virtual lane once recommended in the previous minute.
        active_lanes = 2 if (steps and steps[-1].priority in ("HIGH", "CRITICAL")) else 1

        # Evaluate pre-step congestion and advance queue.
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
    parser = argparse.ArgumentParser(description="CampusFlow 8:00-8:45 AM Gate Congestion Simulator")
    parser.add_argument("--output-dir", default="outputs/simulation", help="Directory for CSV, JSON, and PNG plot")
    parser.add_argument("--batch-json", default=None, help="Optional detection batch_summary.json from static_detector")
    args = parser.parse_args()

    steps = simulate_peak_window(batch_summary_path=args.batch_json)
    paths = export_simulation_outputs(steps, args.output_dir)
    peak_ci = max(s.congestion_index for s in steps)
    peak_q = max(s.queue_pcu for s in steps)
    print(f"Simulated {len(steps)} min | Peak CI={peak_ci:.2f} | Peak Queue={peak_q:.1f} PCU")
    print(f"Artifacts written: {paths['csv']}, {paths['json']}, {paths['plot']}")


if __name__ == "__main__":
    main()
