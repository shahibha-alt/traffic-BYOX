# Sample Gate Images (`data/sample_images/`)

Place up to **10 static sample images** (`.jpg` or `.png`) from Atria University's main gate here (named e.g. `atria_gate_20261210_sample_01.jpg` through `sample_10.jpg`).

Run static OpenCV detection across the folder:

```powershell
python -m src.vision.static_detector --input-dir data/sample_images --output-dir outputs/detections
```

To verify the pipeline locally before real photos are added, pass `--generate-demo`:

```powershell
python -m src.vision.static_detector --generate-demo --output-dir outputs/detections
```
