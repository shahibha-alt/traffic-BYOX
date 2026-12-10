"""Unit and integration tests for decision_engine.py and simulator.py."""

import tempfile
import unittest
from pathlib import Path

from src.analytics.congestion_model import CongestionMetrics
from src.analytics.decision_engine import recommend_gate_actions
from src.analytics.simulator import export_simulation_outputs, simulate_peak_window
from src.vision.static_detector import StaticObjectDetector, generate_demo_images


class DecisionAndSimulatorTests(unittest.TestCase):
    def test_no_data_triggers_input_check(self) -> None:
        metrics = CongestionMetrics(
            congestion_index=None,
            level="No Data",
            area_occupancy_ratio=0.0,
            queue_pressure_ratio=0.0,
            weighted_demand_pcu=0.0,
            dominant_class="none",
        )
        rec = recommend_gate_actions(metrics, queue_pcu=0.0, dropoff_dwell_sec=0.0)
        self.assertEqual(rec.action_code, "CHECK_INPUT_SOURCE")
        self.assertEqual(rec.priority, "HIGH")

    def test_heavy_two_wheeler_surge_opens_dedicated_lane(self) -> None:
        metrics = CongestionMetrics(
            congestion_index=0.68,
            level="Heavy",
            area_occupancy_ratio=0.70,
            queue_pressure_ratio=0.65,
            weighted_demand_pcu=11.0,
            dominant_class="scooters",
        )
        rec = recommend_gate_actions(metrics, queue_pcu=9.0, dropoff_dwell_sec=12.0)
        self.assertEqual(rec.action_code, "OPEN_DEDICATED_2W_LANE")
        self.assertEqual(rec.priority, "HIGH")

    def test_peak_window_simulation_and_export(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "sim"
            steps = simulate_peak_window(duration_minutes=45)
            self.assertEqual(len(steps), 45)
            self.assertEqual(steps[0].clock_time, "08:00")
            self.assertEqual(steps[-1].clock_time, "08:44")

            paths = export_simulation_outputs(steps, out_dir)
            self.assertTrue(paths["csv"].is_file())
            self.assertTrue(paths["json"].is_file())
            self.assertTrue(paths["plot"].is_file())

    def test_end_to_end_vision_batch_to_simulation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            sample_dir = tmp_dir / "samples"
            det_dir = tmp_dir / "detections"
            generate_demo_images(sample_dir, count=4)
            StaticObjectDetector(enable_hog_people=False).process_batch(sample_dir, det_dir, limit=4)

            steps = simulate_peak_window(
                duration_minutes=10,
                batch_summary_path=det_dir / "batch_summary.json",
            )
            self.assertEqual(len(steps), 10)
            self.assertTrue(all(0.0 <= s.congestion_index <= 1.0 for s in steps))


if __name__ == "__main__":
    unittest.main()
