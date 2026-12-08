# Soccer Motion Analysis (`soccer-motion-analysis`)

End-to-end broadcast soccer video analysis pipeline for **player & ball detection, multi-object tracking, camera motion compensation, homography pitch calibration, team/possession assignment, and kinematic quantification** (speed, cumulative distance, and acceleration).

Built for my undergraduate thesis (*"Player Information and Motion Analysis Model Based on YOLOv5"*, Dalian Jiaotong University, 2024) and further refined for accurate real-world kinematics and higher small-object recall.

---

## Key Features

- **High-Resolution Detection & Tuned Tracking (`trackers/`)**
  - Fine-tuned YOLOv5 detector (`player`, `goalkeeper`, `referee`, `ball`) with `960×960` inference (`conf=0.1`, `iou=0.5`) to improve recall on distant players and the ball.
  - Tuned `ByteTrack` (`track_activation_threshold=0.15`, `lost_track_buffer=45`, `minimum_consecutive_frames=2`) with goalkeeper-to-player merging and separate highest-confidence ball tracking + linear interpolation.
- **Static-Background Camera Motion Compensation (`camera_movement_estimator/`)**
  - Shi-Tomasi corners + Lucas-Kanade pyramidal optical flow restricted to static background regions (stands & advertising boards, excluding moving pitch players and scoreboards).
  - Statistical outlier filtering and **cumulative camera displacement compensation** to keep all frames aligned with frame-0 pitch calibration.
- **Calibrated Four-Point Homography (`view_transformer/`)**
  - Maps calibrated pitch landmarks (halfway line to penalty-area line, `36.0 m × 68.0 m` on a standard `105 m × 68 m` pitch) into metric coordinates with planar extrapolation across the full field, horizon filtering, and 50 px inverse-projection validation.
- **Multi-Frame Kinematic Quantification (`speed_and_distance_estimator/`)**
  - Strictly operates in metric space (`position_transformed`, never falling back to pixel coordinates).
  - Short-gap linear interpolation, 7-frame moving-average smoothing, 5-frame centered-difference velocity estimation, 3-frame median spike filtering, and physical step-size bounds (`0.5–40.0 km/h`).
- **Team Assignment, Ball Possession & Analytics (`team_assigner/`, `player_ball_assigner/`, `utils/`)**
  - Two-stage K-means jersey color clustering (background/foreground separation + two-team clustering) with per-ID caching.
  - Real-time ball possession percentage, JSON match report export, and 4-panel kinematic distribution charts.

---

## Results on Broadcast Test Clip (`test4.mp4`, 599 frames / 20.0 s, 1280×720 @ 30 FPS)

| Metric | Baseline | Refined Pipeline |
| :--- | :---: | :---: |
| Players detected / frame (min–max) | 17–23 (avg 20.36) | **19–22 (avg 20.44)** |
| Unique player track IDs (fragmentation) | 57 | **40 (-30%)** |
| Ball detection recall | 28.5% (171/599) | **50.1% (300/599)** |
| Active players mean / median speed | 15.8+ km/h (saturated at 40 km/h) | **8.9 / 10.6 km/h** |
| Max / valid-mean distance (20 s) | 163.6 m / 50.0 m | **128.6 m / 57.1 m** |
| Output video frame rate | 24 FPS | **30 FPS** |

### Kinematic Distribution (`output_analysis/performance_analysis.png`)

![Performance Analysis](output_analysis/performance_analysis.png)

---

## Project Structure

```text
soccer-motion-analysis/
├── main.py                              # End-to-end analysis pipeline
├── config.py                            # Centralized algorithm & visualization parameters
├── trackers/                            # YOLOv5 detection + tuned ByteTrack + ball interpolation
├── camera_movement_estimator/           # Static-background optical flow & cumulative compensation
├── view_transformer/                    # Four-point homography & inverse-projection validation
├── speed_and_distance_estimator/        # Multi-frame windowed velocity & cumulative distance
├── team_assigner/                       # Two-stage K-means jersey color clustering
├── player_ball_assigner/                # Closest-foot ball possession assignment
├── utils/                               # Video I/O, geometry helpers, and statistical visualization
├── models/best.pt                       # Fine-tuned YOLOv5 soccer weights (4 classes)
├── output_analysis/                     # Exported JSON statistics & performance plots
└── requirements.txt
```

---

## Quick Start

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Place an input video** at `input_videos/test4.mp4` (or update the path in `main.py` / `config.py`).

3. **Run the pipeline**
   ```bash
   python main.py
   ```
   Outputs are saved to:
   - `output_videos/output_video.avi` — annotated 30 FPS video with player IDs, team colors, speed, cumulative distance, and possession overlay
   - `output_analysis/match_statistics.json` — structured player/team/ball metrics
   - `output_analysis/performance_analysis.png` — 4-panel kinematic summary chart

> **Note on Caching & New Videos**: `main.py` caches tracking and camera motion under `stubs/*.pkl` (`read_from_stub=True`). When switching to a new video or changing detection settings, delete `stubs/*.pkl` (or pass `read_from_stub=False`) and update `pixel_vertices` and `calibrated_length` in `view_transformer/view_transformer.py` to match the new camera angle.

---

## License

For academic and research use.
