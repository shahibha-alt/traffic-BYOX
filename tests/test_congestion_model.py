"""Unit tests for src/analytics/congestion_model.py."""

import unittest

from src.analytics.congestion_model import (
    classify_congestion_level,
    compute_weighted_demand,
    evaluate_frame_congestion,
    step_queue_dynamics,
)


class CongestionModelTests(unittest.TestCase):
    def test_missing_or_uncalibrated_input_returns_no_data(self) -> None:
        self.assertEqual(evaluate_frame_congestion(None).level, "No Data")
        zero_area = {"available_road_area_px": 0, "counts_by_class": {}, "detections": []}
        result = evaluate_frame_congestion(zero_area)
        self.assertEqual(result.level, "No Data")
        self.assertIsNone(result.congestion_index)

    def test_classification_thresholds(self) -> None:
        self.assertEqual(classify_congestion_level(None), "No Data")
        self.assertEqual(classify_congestion_level(0.15), "Free Flow")
        self.assertEqual(classify_congestion_level(0.45), "Moderate")
        self.assertEqual(classify_congestion_level(0.65), "Heavy")
        self.assertEqual(classify_congestion_level(0.85), "Severe")

    def test_weighted_demand_and_dominant_class(self) -> None:
        demand, dominant = compute_weighted_demand({"cars": 4, "scooters": 2, "people": 4})
        # cars: 4*1.5=6.0, scooters: 2*0.5=1.0, people: 4*0.25=1.0 -> total 8.0
        self.assertAlmostEqual(demand, 8.0)
        self.assertEqual(dominant, "cars")

    def test_evaluate_frame_congestion_clips_at_one(self) -> None:
        record = {
            "available_road_area_px": 10_000.0,
            "counts_by_class": {"cars": 10},
            "detections": [{"label": "cars", "area_px": 15_000}],
        }
        metrics = evaluate_frame_congestion(record, queue_pcu=30.0, buffer_capacity_pcu=15.0)
        self.assertEqual(metrics.congestion_index, 1.0)
        self.assertEqual(metrics.level, "Severe")

    def test_queue_dynamics_under_dropoff_dwell(self) -> None:
        next_q, eff_clear = step_queue_dynamics(
            current_queue_pcu=4.0,
            arrival_pcu_per_min=10.0,
            base_clearance_pcu_per_min=12.0,
            dropoff_dwell_sec=30.0,
            active_lanes=1,
        )
        # dwell_penalty = 2.0 -> eff_clear = 6.0 -> queue = 4 + 10 - 6 = 8.0
        self.assertAlmostEqual(eff_clear, 6.0)
        self.assertAlmostEqual(next_q, 8.0)


if __name__ == "__main__":
    unittest.main()
