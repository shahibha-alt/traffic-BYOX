"""Automated tests for M1-M5: data model, density-trend, stagnation, and use-case simulation."""

import tempfile
import unittest
from pathlib import Path

from src.analytics.congestion_model import (
    analyze_density_trend,
    compute_frame_density,
    estimate_stagnation_ratio,
)
from src.analytics.data_model import (
    CONGESTION_USE_CASES,
    FrameSnapshot,
    VehiclePlacement,
    build_use_case_snapshots,
)
from src.analytics.decision_engine import recommend_from_trend
from src.analytics.simulator import (
    export_trend_outputs,
    simulate_density_trend_use_case,
    simulate_from_detection_batch,
)
from src.vision.static_detector import StaticObjectDetector, generate_demo_images


class DataModelAndDensityTrendTests(unittest.TestCase):
    def test_from_traffic_numbers_builds_snapshot(self) -> None:
        snap = FrameSnapshot.from_traffic_numbers(
            timestamp_sec=4.0,
            counts_by_class={"cars": 2, "scooters": 3, "people": 1},
        )
        self.assertEqual(snap.timestamp_sec, 4.0)
        self.assertEqual(len(snap.placements), 6)
        for placement in snap.placements:
            self.assertTrue(0.0 <= placement.center_xy[0] <= 1.0)
            self.assertTrue(0.0 <= placement.center_xy[1] <= 1.0)

    def test_from_detection_record_converts_vision_json(self) -> None:
        record = {
            "width": 640,
            "height": 480,
            "available_road_area_px": 150_000,
            "counts_by_class": {"roads": 1, "gates": 1, "cars": 2, "people": 1},
            "detections": [
                {"label": "roads", "bbox": [0, 200, 640, 280], "area_px": 179_200},
                {"label": "gates", "bbox": [200, 100, 200, 100], "area_px": 20_000},
                {"label": "cars", "bbox": [100, 250, 80, 60], "area_px": 4_800},
                {"label": "cars", "bbox": [300, 260, 80, 60], "area_px": 4_800},
                {"label": "people", "bbox": [50, 220, 30, 80], "area_px": 2_400},
            ],
        }
        snap = FrameSnapshot.from_detection_record(record, timestamp_sec=8.0)
        self.assertEqual(snap.viewport_area_px, 150_000)
        self.assertEqual(snap.counts_by_class, {"cars": 2, "people": 1})
        self.assertEqual(len(snap.placements), 3)

    def test_unknown_use_case_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            build_use_case_snapshots("UNKNOWN_CASE")

    def test_no_data_on_missing_or_zero_viewport(self) -> None:
        density, _, _ = compute_frame_density(None)
        self.assertIsNone(density)

        zero_snap = FrameSnapshot.from_traffic_numbers(
            timestamp_sec=0.0, counts_by_class={"cars": 3}, viewport_area_px=0.0
        )
        res = analyze_density_trend([zero_snap])
        self.assertEqual(res.level, "No Data")
        self.assertEqual(res.trend_state, "INSUFFICIENT_HISTORY")

    def test_fixed_viewport_density_scales_with_counts(self) -> None:
        light = FrameSnapshot.from_traffic_numbers(0.0, {"cars": 1, "scooters": 1})
        heavy = FrameSnapshot.from_traffic_numbers(4.0, {"cars": 8, "motorbikes": 4})
        d_light, _, _ = compute_frame_density(light)
        d_heavy, _, _ = compute_frame_density(heavy)
        self.assertIsNotNone(d_light)
        self.assertIsNotNone(d_heavy)
        self.assertLess(d_light, d_heavy)
        self.assertLessEqual(d_heavy, 1.0)

    def test_single_snapshot_returns_insufficient_history(self) -> None:
        snap = FrameSnapshot.from_traffic_numbers(0.0, {"cars": 2})
        res = analyze_density_trend([snap])
        self.assertEqual(res.trend_state, "INSUFFICIENT_HISTORY")
        self.assertIsNone(res.delta_density)

    def test_morning_surge_detected_as_building_up(self) -> None:
        snapshots = build_use_case_snapshots("MORNING_SURGE_BUILDING_UP", interval_sec=4.0, steps=12)
        res = analyze_density_trend(snapshots)
        self.assertEqual(res.trend_state, "BUILDING_UP")
        self.assertGreater(res.delta_density or 0.0, 0.0)
        self.assertGreater(res.trend_slope_per_min or 0.0, 0.0)

    def test_clearing_traffic_detected_as_clearing(self) -> None:
        snapshots = build_use_case_snapshots("CLEARING_AFTER_INTERVENTION", interval_sec=4.0, steps=15)
        res = analyze_density_trend(snapshots)
        self.assertEqual(res.trend_state, "CLEARING")
        self.assertLess(res.delta_density or 0.0, 0.0)
        self.assertLess(res.trend_slope_per_min or 0.0, 0.0)

    def test_constant_stationary_frames_detected_as_stagnant(self) -> None:
        snapshots = build_use_case_snapshots("DROPOFF_STAGNANT_GRIDLOCK", interval_sec=4.0, steps=6)
        stag_ratio = estimate_stagnation_ratio(snapshots, lookback_frames=3)
        self.assertGreaterEqual(stag_ratio, 0.9)
        res = analyze_density_trend(snapshots)
        self.assertEqual(res.trend_state, "STAGNANT")
        self.assertIn(res.level, ("Heavy", "Severe"))

        rec = recommend_from_trend(res)
        self.assertEqual(rec.action_code, "CLEAR_STAGNANT_OBSTRUCTION")
        self.assertEqual(rec.priority, "CRITICAL")

    def test_constant_moving_frames_detected_as_steady_flow(self) -> None:
        snapshots = build_use_case_snapshots("STEADY_EQUILIBRIUM_FLOW", interval_sec=4.0, steps=6)
        res = analyze_density_trend(snapshots)
        self.assertLess(res.stagnation_ratio, 0.6)
        self.assertEqual(res.trend_state, "STEADY_FLOW")

        rec = recommend_from_trend(res)
        self.assertEqual(rec.action_code, "MONITOR_EQUILIBRIUM_FLOW")

    def test_building_two_wheeler_surge_opens_2w_lane(self) -> None:
        s0 = FrameSnapshot.from_traffic_numbers(0.0, {"scooters": 2, "motorbikes": 1})
        s1 = FrameSnapshot.from_traffic_numbers(4.0, {"scooters": 10, "motorbikes": 8})
        s2 = FrameSnapshot.from_traffic_numbers(8.0, {"scooters": 18, "motorbikes": 12})
        res = analyze_density_trend([s0, s1, s2])
        self.assertIn(res.level, ("Heavy", "Severe"))
        self.assertEqual(res.trend_state, "BUILDING_UP")
        self.assertIn(res.dominant_class, ("scooters", "motorbikes"))
        rec = recommend_from_trend(res)
        self.assertEqual(rec.action_code, "OPEN_DEDICATED_2W_LANE")
        self.assertEqual(rec.priority, "HIGH")

    def test_clearing_holds_diversion_without_escalating(self) -> None:
        s0 = FrameSnapshot.from_traffic_numbers(0.0, {"cars": 8, "scooters": 6})
        s1 = FrameSnapshot.from_traffic_numbers(4.0, {"cars": 6, "scooters": 4})
        s2 = FrameSnapshot.from_traffic_numbers(8.0, {"cars": 4, "scooters": 3})
        res = analyze_density_trend([s0, s1, s2])
        self.assertEqual(res.trend_state, "CLEARING")
        rec = recommend_from_trend(res)
        self.assertEqual(rec.action_code, "MAINTAIN_ACTIVE_DIVERSION_UNTIL_CLEAR")

    def test_free_flow_steady_maintains_normal_ops(self) -> None:
        snapshots = build_use_case_snapshots("FREE_FLOW_STEADY", interval_sec=4.0, steps=6)
        res = analyze_density_trend(snapshots)
        self.assertEqual(res.level, "Free Flow")
        self.assertEqual(res.trend_state, "STEADY_FLOW")
        rec = recommend_from_trend(res)
        self.assertEqual(rec.action_code, "MAINTAIN_NORMAL_OPS")
        self.assertEqual(rec.priority, "NONE")

    def test_simulate_all_use_cases_and_export_plots(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "trend_sim"
            results = {
                cid: simulate_density_trend_use_case(cid, interval_sec=4.0, steps=15)
                for cid in CONGESTION_USE_CASES
            }
            paths = export_trend_outputs(results, out_dir)
            self.assertTrue(paths["csv"].is_file())
            self.assertTrue(paths["json"].is_file())
            self.assertTrue(paths["plot"].is_file())

    def test_picture_batch_feeds_density_trend_simulator(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            sample_dir = tmp_dir / "samples"
            det_dir = tmp_dir / "detections"
            generate_demo_images(sample_dir, count=10)
            StaticObjectDetector(enable_hog_people=False).process_batch(sample_dir, det_dir, limit=10)

            steps = simulate_from_detection_batch(det_dir / "batch_summary.json", interval_sec=4.0)
            self.assertEqual(len(steps), 10)
            self.assertEqual(steps[-1].timestamp_sec, 36.0)


if __name__ == "__main__":
    unittest.main()
