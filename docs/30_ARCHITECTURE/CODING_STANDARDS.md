# Coding Standards — CampusFlow (`traffic-BYOX`)

**Purpose:** Baseline Python and repository engineering standards for all code under `src/` and `tests/`.

---

## 1. Python Style & Structure (PEP 8)
- Follow **PEP 8** naming and formatting (`snake_case` for functions/variables, `PascalCase` for classes, `UPPER_SNAKE_CASE` for constants).
- Keep functions small, single-purpose, and shallowly nested using early returns.
- Add Python **type annotations** on all public function signatures and **concise docstrings** on modules, classes, and public functions.
- Never duplicate domain logic (for example, import `CLASS_COLORS` from `src/vision/static_detector.py` and `analyze_density_trend` from `src/analytics/congestion_model.py`).

## 2. Project-Specific Contracts
- **No perspective distance math:** Compute congestion strictly from fixed-viewport density, 5–10 s delta, 30 s–2 min trend, and 2–3 frame placement stagnation.
- **Safety on missing/uncalibrated inputs:** Return `None` / `"No Data"` whenever `viewport_area_px <= 0` or frames are missing—never report `"Free Flow"` on invalid input.
- **Per-class BGR colors:** Honor the exact color contract in [prd.md](../20_ACTIVE_SPECS/prd.md#3-bounding-box-color-contract-required-for-all-vision-code).
- **Privacy & secrets:** Never store faces or number plates; never commit `.env`, API keys, PII, `*.mp4`/`*.avi`, or `*.pt`/`*.onnx` weights.

## 3. Testing & Git Gate
- Every new function or rule change requires matching `unittest`-compatible tests in `tests/` and documentation in [tests/TEST_CASES.md](../../tests/TEST_CASES.md).
- Run `python -m unittest discover -s tests -v` before committing or opening a PR into `Develop`.
