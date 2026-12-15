"""Interactive Streamlit presentation dashboard for CampusFlow (traffic-BYOX) P1.

Run from the repository root:
    streamlit run src/frontend/app.py
"""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile

import cv2
import matplotlib.pyplot as plt
import streamlit as st

# Ensure repository root is importable when launched via `streamlit run`.
REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.analytics.data_model import CONGESTION_USE_CASES
from src.analytics.simulator import (
    simulate_density_trend_use_case,
    simulate_from_detection_batch,
)
from src.frontend.presenter import run_what_if_scenario
from src.vision.static_detector import (
    CLASS_COLORS,
    StaticObjectDetector,
    generate_demo_images,
)

PRIORITY_BADGE = {
    "NONE": "success",
    "LOW": "info",
    "MEDIUM": "warning",
    "HIGH": "error",
    "CRITICAL": "error",
}


def _render_recommendation_banner(priority: str, action_code: str, summary: str) -> None:
    level = PRIORITY_BADGE.get(priority, "info")
    message = f"**[{priority}] `{action_code}`** — {summary}"
    getattr(st, level)(message)


def _plot_trend_series(steps, title: str) -> plt.Figure:
    fig, ax = plt.subplots(figsize=(9, 3.8))
    xs = [s.timestamp_sec for s in steps]
    ys = [s.density_index if s.density_index is not None else 0.0 for s in steps]
    ax.plot(xs, ys, marker="o", linewidth=2.2, color="#1f77b4", label="Density Index")
    ax.axhspan(0.56, 0.75, color="#f0ad4e", alpha=0.18, label="Heavy (0.56-0.75)")
    ax.axhspan(0.75, 1.05, color="#d9534f", alpha=0.18, label="Severe (>0.75)")
    ax.set_xlabel("Snapshot Time (s) — 15 images/min (4 s interval)")
    ax.set_ylabel("Fixed-Viewport Density (0-1)")
    ax.set_ylim(0, 1.05)
    ax.set_title(title)
    ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout()
    return fig


def _render_use_case_tab() -> None:
    st.subheader("1. Congestion Use-Case Simulator (15 Images/Min Cadence)")
    selected_case = st.selectbox(
        "Choose congestion scenario:",
        options=list(CONGESTION_USE_CASES.keys()),
        format_func=lambda cid: f"{cid} — {CONGESTION_USE_CASES[cid]}",
    )
    interval_sec = st.slider("Sampling interval (seconds)", min_value=2.0, max_value=10.0, value=4.0, step=1.0)
    steps = simulate_density_trend_use_case(selected_case, interval_sec=interval_sec, steps=15)
    last = steps[-1]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Density Index", f"{last.density_index:.2f}" if last.density_index is not None else "No Data")
    c2.metric("Congestion Level", last.level)
    c3.metric("Trend State", last.trend_state)
    c4.metric("Stagnation Ratio", f"{last.stagnation_ratio:.2f}")

    _render_recommendation_banner(last.priority, last.action_code, last.recommendation)
    fig = _plot_trend_series(steps, f"Use Case: {selected_case}")
    st.pyplot(fig)
    plt.close(fig)

    with st.expander("View timestamped snapshot table"):
        st.dataframe([s.__dict__ for s in steps], use_container_width=True)


def _render_what_if_tab() -> None:
    st.subheader("2. Live What-If Gate Playground (Stagnant vs. Steady Flow)")
    st.caption(
        "Adjust vehicle counts and toggle whether vehicles move between 4-second snapshots "
        "to demonstrate stagnant gridlock vs. steady equilibrium at identical density."
    )

    col_a, col_b, col_c, col_d = st.columns(4)
    cars = col_a.slider("Cars", 0, 14, 6)
    motorbikes = col_b.slider("Motorbikes", 0, 14, 4)
    scooters = col_c.slider("Scooters", 0, 14, 4)
    people = col_d.slider("People", 0, 20, 6)

    stationary = st.toggle("Vehicles stationary across 2-3 frames (Stagnant)", value=True)
    steps, rec = run_what_if_scenario(
        cars=cars,
        motorbikes=motorbikes,
        scooters=scooters,
        people=people,
        stationary=stationary,
    )
    last = steps[-1]

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Density Index", f"{last.density_index:.2f}" if last.density_index is not None else "No Data")
    m2.metric("Level", last.level)
    m3.metric("Trend State", last.trend_state)
    m4.metric("Stagnation Ratio", f"{last.stagnation_ratio:.2f}")

    _render_recommendation_banner(rec.priority, rec.action_code, rec.summary)
    st.write("**Decision Rationale:**", " | ".join(rec.reasons))


def _render_picture_pipeline_tab() -> None:
    st.subheader("3. OpenCV Static Picture Adapter (10 Sample Images -> Analytics)")
    st.caption(
        "Loads sample gate images from data/sample_images/ (or generates 10 demo frames), "
        "runs OpenCV detection with PRD per-class BGR box colors, and feeds FrameSnapshots into the analytics engine."
    )

    use_demo = st.checkbox("Use generated demo frames if data/sample_images/ has no photos", value=True)
    sample_dir = REPO_ROOT / "data" / "sample_images"
    out_dir = REPO_ROOT / "outputs" / "detections"

    if st.button("Run Static Picture Detection & Analytics", type="primary"):
        with tempfile.TemporaryDirectory() as tmp_dir:
            existing_imgs = [
                p for p in sample_dir.iterdir()
                if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp"}
            ] if sample_dir.is_dir() else []

            active_input = sample_dir if existing_imgs else Path(tmp_dir)
            if not existing_imgs:
                if not use_demo:
                    st.warning("No images found in data/sample_images/. Enable demo frames or add sample photos.")
                    return
                generate_demo_images(active_input, count=10)

            detector = StaticObjectDetector(cascade_dir=REPO_ROOT / "models" / "cascades")
            summary = detector.process_batch(active_input, out_dir, limit=10)
            trend_steps = simulate_from_detection_batch(out_dir / "batch_summary.json", interval_sec=4.0)
            last = trend_steps[-1]

            st.success(f"Processed {summary['total_images']} snapshot(s) from {active_input}")
            _render_recommendation_banner(last.priority, last.action_code, last.recommendation)

            cols = st.columns(2)
            for idx, record in enumerate(summary["images"][:4]):
                img_path = out_dir / record["annotated_image"]
                bgr = cv2.imread(str(img_path))
                if bgr is not None:
                    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                    cols[idx % 2].image(rgb, caption=f"{record['image']} — {record['counts_by_class']}")

            st.markdown("**PRD Per-Class BGR Colors:** " + ", ".join(f"`{k}`={v}" for k, v in CLASS_COLORS.items()))


def main() -> None:
    st.set_page_config(page_title="CampusFlow (traffic-BYOX) P1 Demo", layout="wide")
    st.title("CampusFlow (`traffic-BYOX`) — Atria Gate Congestion Analytics Demo")
    st.caption(
        "Fixed-viewport density | 5-10 s delta & 30 s-2 min trend | "
        "2-3 frame stagnation disambiguation | Fast deterministic gate decisions"
    )

    tab1, tab2, tab3 = st.tabs(
        ["Use-Case Simulator", "What-If Playground", "Picture Detection Pipeline"]
    )
    with tab1:
        _render_use_case_tab()
    with tab2:
        _render_what_if_tab()
    with tab3:
        _render_picture_pipeline_tab()


if __name__ == "__main__":
    main()
