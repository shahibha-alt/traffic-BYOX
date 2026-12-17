# How-To Guide & Presentation Runbook — CampusFlow (`traffic-BYOX`)

**Scope:** Prerequisites, installation, running the CLI/dashboard/tests, inputs & outputs, troubleshooting, and Monday presentation walkthrough.

---

## 1. Prerequisites
- **OS:** Windows 10/11, macOS, or Linux (single laptop; no GPU cluster required).
- **Python:** Python `3.11+` (verified on Python `3.13.1`).
- **Packages:** Listed in [requirements.txt](../requirements.txt) (`opencv-python`, `numpy`, `matplotlib`, `streamlit`, `pytest`).

---

## 2. Installation
From the repository root (`traffic-BYOX/`):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

*(If your global Python environment already has `opencv-python`, `numpy`, `matplotlib`, and `streamlit` installed, you can run directly without recreating `.venv`.)*

---

## 3. Running the Project

### A. Automated Quality Gate (Tests)
```powershell
python -m unittest discover -s tests -v
```
- **Input:** Test fixtures in `tests/` (`test_*.py`).
- **Expected Output:** `Ran 34 tests ... OK` (all `unittest` cases pass with 0 failures).

### B. Core Density-Trend Simulation (All Congestion Use Cases)
```powershell
python -m src.analytics.simulator --use-case all --output-dir outputs/simulation
```
- **Inputs:** Built-in timestamped `FrameSnapshot` scenarios at `4.0 s` cadence (`15 images/minute`).
- **Outputs (written to `outputs/simulation/`):**
  - `density_trend_report.csv` — step-by-step density, 5–10 s delta, slope, trend state, stagnation ratio, and recommended action.
  - `density_trend_summary.json` — per-use-case final summary + step history.
  - `density_trend_plot.png` — comparison plot across congestion use cases.

### C. Interactive Presentation Dashboard (Streamlit)
```powershell
streamlit run src/frontend/app.py
```
- Opens a browser UI with three live demo tabs:
  1. **Use-Case Simulator:** Explore all 6 congestion scenarios and sampling interval slider.
  2. **What-If Playground:** Vary vehicle counts and toggle stationary vs. moving vehicles live.
  3. **Picture Detection Pipeline:** Run OpenCV static detection on 10 sample gate images (or demo frames) and feed them straight into the analytics engine.

### D. OpenCV Static Image Detection (10 Sample Images)
Put up to 10 `.jpg`/`.png` gate photos in `data/sample_images/` (or pass `--generate-demo` for offline testing):
```powershell
python -m src.vision.static_detector --input-dir data/sample_images --output-dir outputs/detections
```
Then feed the detections into the density-trend simulator:
```powershell
python -m src.analytics.simulator --batch-json outputs/detections/batch_summary.json --output-dir outputs/batch_sim
```

---

## 4. Troubleshooting

| Issue | Likely Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'src'` | Command run from wrong directory | `cd` into `traffic-BYOX/` before running `python -m ...` |
| `No supported images found in data/sample_images` | No `.jpg`/`.png` files added yet | Add real gate photos to `data/sample_images/` or pass `--generate-demo` |
| `streamlit` not recognized | Virtual environment not activated | Run `.\.venv\Scripts\Activate.ps1` or `python -m streamlit run src/frontend/app.py` |
| `No module named pytest` | `pytest` not installed globally | Run `python -m unittest discover -s tests -v` or `pip install -r requirements.txt` |
| `density_index` shows `None` / `No Data` | `viewport_area_px <= 0` or missing snapshot | Provide valid road ROI / positive `viewport_area_px` |
