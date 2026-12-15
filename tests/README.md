# Automated Tests (`tests/`)

## Purpose
Automated unit and integration tests for `src/analytics/` (`data_model`, `congestion_model`, `decision_engine`, `simulator`) and `src/vision/` (`static_detector`, `video_reader`).

- Full SDLC test case matrix: [TEST_CASES.md](TEST_CASES.md)

## How to Run (Quality Gate)
From the repository root (`traffic-BYOX/`):

```powershell
python -m unittest discover -s tests -v
```

Or with `pytest` (if installed):

```powershell
pytest tests -v
```
