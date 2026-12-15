"""Tests for src/frontend/presenter.py and clean import of src/frontend/app.py."""

import importlib
import unittest

from src.frontend.presenter import run_what_if_scenario


class FrontendPresenterTests(unittest.TestCase):
    def test_what_if_stationary_vs_moving_disambiguation(self) -> None:
        stagnant_steps, stagnant_rec = run_what_if_scenario(
            cars=8, motorbikes=4, scooters=4, people=6, stationary=True
        )
        steady_steps, steady_rec = run_what_if_scenario(
            cars=8, motorbikes=4, scooters=4, people=6, stationary=False
        )

        self.assertEqual(stagnant_steps[-1].trend_state, "STAGNANT")
        self.assertEqual(stagnant_rec.action_code, "CLEAR_STAGNANT_OBSTRUCTION")

        self.assertEqual(steady_steps[-1].trend_state, "STEADY_FLOW")
        self.assertNotEqual(steady_rec.action_code, "CLEAR_STAGNANT_OBSTRUCTION")

    def test_what_if_zero_counts_is_free_flow(self) -> None:
        steps, rec = run_what_if_scenario(
            cars=0, motorbikes=0, scooters=0, people=0, stationary=False
        )
        self.assertEqual(steps[-1].level, "Free Flow")
        self.assertEqual(rec.action_code, "MAINTAIN_NORMAL_OPS")

    def test_streamlit_app_module_imports_cleanly(self) -> None:
        module = importlib.import_module("src.frontend.app")
        self.assertTrue(hasattr(module, "main"))


if __name__ == "__main__":
    unittest.main()
