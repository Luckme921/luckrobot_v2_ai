# LuckRobot `v1.3-paper` Reproducibility & Deployment-Status Matrix

This release (`v1.3-paper`) archives all cross-platform reproducible simulation harnesses (zero external dependencies beyond `numpy`), deterministic benchmark outputs, per-query disambiguation logs (`results/exp4_kast_map_logs.json`), the complete **16-bag (`6,590.6 s` / `530.5 m` / `6,487 s tegrastats` / `98,416` camera frames)** physical closed-loop navigation & braking audit manifest (`results/exp7_physical_jetson_audit.json`), and a transparent **Physical Hardware vs. Simulation vs. Pending Campaign** breakdown for our *Autonomous Robots* manuscript:

> **LuckRobot: Language-Guided Semantic Navigation with Active Disambiguation and Physically Decoupled Safe Autonomy for Domestic Service Robots**

## What Changed in `v1.3-paper` (Full Physical 16-Bag Nav Audit + Code/Math Precision Polish)
1. **Exact Zero-Delay Queue & Mean/Worst Clearance in `EXP-3` (`exp3_topp_cbf.py`)**: Fixed `max(1, delay_steps)` at `tau = 0 ms` (previously injected a 50 ms queue lag at 0 ms, depressing DWB from `100.0% / 1.33 cm` to `33.3% / 10.21 cm`) and exported both `mean_min_clear_cm` (`16.48 cm`) and `worst_min_clear_cm` (`9.70 cm` across all 15 runs at `250 ms`).
2. **Normalized Independent Slot Extraction, Natural-Language Stress, & Spoken Read-Back Confirmation (`exp4_kast_map.py`)**: Added case-folding, punctuation/stopword stripping, shared category-noun exclusion, and colloquial canonicalization so terse and full conversational replies (`"bedroom."`, `"the bedroom"`, `"the bedroom door"`, `"I mean the bedroom door."`, `"Take me to the bedroom door, please!"`) all achieve `100.0%` 1-round accuracy (`S1–S2`); evaluated strict colloquial-only repeats with zero Round-2 room-name hints (`S3`: `1R 67.0% → 2R 99.0%`, `0.0%` wrong); and introduced a spoken read-back confirmation gate (`KAST-Full-2R+Readback`) that cuts 15% cross-target ASR mishearing wrong dispatches by `92.3%` (`13.0% → 1.0%`, `99.0%` correct) at `+1.00` interaction turn.
3. **Unified Theorem 1 Trigger-Instant ($t_0 \rightarrow t_{\text{trig}}$) & Exact Obstacle-Surface Distance Audit (`exp6_stress_e2e.py`)**: Unified Theorem 1's pre-trigger feasibility $[t_0, t_{\text{trig}})$ and immediate $\le 1$-cycle active braking latch at $t_{\text{trig}}$ (`pre_trig_h3_met = 180/180`, `latch_at_trig_met = 180/180`, `h1_h2_h3_met = 180/180`), explicitly separated initial obstacle-surface distance (`[0.86, 0.98] m` In-Assumption, `[0.74, 0.86] m` Stress) from obstacle-center coordinates (`+0.16 m`), and strictly framed `0.35 m/s²` as the deployed `LuckFollowPath` controller deceleration parameter.
4. **Complete 16-Bag Physical Closed-Loop Indoor Navigation Audit (`audit_physical_jetson_data.py`, `exp7_physical_jetson_audit.json`)**: Audited all 16 real Oct 23–25, 2026 ROS 2 closed-loop navigation bags (`6,590.6 s` / `1.83 h`, `530.5 m` wheel path, `2,570` global `/plan` cycles, `98,416` `/scan_camera_safety` frames with `99.998%` continuity across `15/16` zero-drop bags, `6,487 s` 1 Hz `tegrastats` with `72.5–77.5%` CPU $p_{50}$ and candid reporting of a single `99.5%` CPU burst anomaly in `custom_nav_20261024_223400.tar.gz`).

## 1. Transparent Module Deployment Status (Physical vs. Simulation vs. Pending)

| Module / Experiment | Status in Public Repos | Evidence Type in Manuscript | Repository / Artifact |
|---|---|---|---|
| Dual-Orin Hardware & Camera–LiDAR Joint Calibration | **Physical Hardware Deployed** | Physical Prototype (Table 2, Suite 1; `3.481 mm` RMS) | `luckrobot_v2` |
| HS-ALOF 2.5D Cross-Layer Costmap Retention | **Physical Hardware Deployed** + 2D A\* 3D-Swept Ablation | Physical `322.1 s` (Table 2, Suite 2; `99.94%` retention) + `EXP-1` / `EXP-1B` (`92.3%` 2D A\* 3D-swept safe) | `luckrobot_v2` + `benchmarks/exp1_hsalof.py` |
| DDSM115 RS485 Bus, Ramp 50→10 & 16-Bag Braking Audit | **Physical Hardware Deployed** *(16 Oct 23–25 bags, `6,590.6 s`)* | Physical 829 bus samples + 22 stops $\ge 0.25\text{ m/s}$ (`0.656–0.871 m/s²` transient peak 200 ms motor decel, `0.265–0.340 m/s²` e2e, 2 CM cuts; Table 2 Suites 3 & 9) | `luckrobot_v2` + `results/exp7_physical_jetson_audit.json` |
| 50 Hz Wheel+IMU EKF + SLAM Toolbox Corridor Tracking | **Physical Hardware Deployed** | Physical `>1,310 s` baseline runs (Table 2, Suite 4) | `luckrobot_v2` |
| LIT-Explore Anti-Premature-Termination Exploration | **Physical Field Tested** + Multi-Apt & Warp Stress | Physical `16/17` goals (Table 2, Suite 5) + `EXP-2` (`100.0%` $R_{95}$, `100.0%` DynRec) + `EXP-2B` (`99.4%` match, `0.0%` false-covered leak) | `luckrobot_v2` + `benchmarks/exp2_lit_explore.py` |
| cuVSLAM Covariance-Gated Shadow Safeguard | **Physical Hardware Deployed** | Physical `535 s` / `2,728` fault frames rejected (Table 2, Suite 6) | `luckrobot_v2` |
| Edge Speech Front-End, Streaming TTS, ToolBatch | **Physical Hardware Deployed** + Concurrency Bench | Physical timing (Table 2, Suite 7) + `EXP-5` (`1.32–1.90×`, `−41.6%` TTFA) | `luckrobot_v2_ai` + `benchmarks/exp5_cerebrum_bench.py` |
| 16-Bag Closed-Loop Indoor Nav (`6,590.6 s` / `530.5 m`), UDP 4 MiB Fix & `6,487 s` `tegrastats` | **Physical Hardware Deployed** *(16 Oct 23–25, 2026 ROS 2 bags)* | Physical 16 bags (`530.5 m`, `2,570` `/plan`s, `98,414/98,416` = `99.998%` camera continuity, `48/54` Oct 25 reached, `20/20` Run 4, `72.5–77.5%` CPU p50, `99.5%` peak in `223400`; Table 2 Suites 8–9, Sec. 6.8, Fig. 11, Table 13) | `luckrobot_v2` + `results/exp7_physical_jetson_audit.json` |
| On-Jetson Passive RGB-D Semantic Perception Probe (`YOLO11s-seg` / `YOLOE-11s-seg`) & ROS 2 Bridge | **Physical Hardware Deployed** *(passive perception + Cerebellum supervisor/feedback; voice→wheel closed-loop bags pending)* | Physical Gemini 336L `0.019–0.020 ms` RGB-D sync, `84.6–87.3%` valid `<3 m`, `/robot/system/*` & `/robot/feedback/*` live (Table 2 Suite 10, Sec. 6.8, Fig. 11d) | `luckrobot_v2` + `results/exp7_physical_jetson_audit.json` |
| KAST-Map Vertex Anchoring, Active Disambiguation (`EXP-4/4B/4C/4C-Stress`) & Dijkstra LOS Docking | **Simulation Benchmark Validated** *(base `luckrobot_v2_ai/tool_router.py` retains a mock ROS 2 navigation stub pending archived closed-loop logs)* | Controlled 4-floorplan benchmarks (`1,605` queries: `EXP-4` 355 + `4B` 250 + `4C` 500 + `4C-Stress` 500; `2.11 MB` / `4.7 KB` JSON, `97.75%` valid dock = `347/355`, `0.0%` wall fail, `2R+Readback` `1.0%` wrong under 15% cross-target ASR) | `benchmarks/exp4_kast_map.py` + `results/exp4_kast_map_logs.json` |
| VP-DBSF Delay-Aware Braking Filter (`EXP-3`, `EXP-6D`) | **Simulation Benchmark Validated** *(paired with 16-bag real braking audit & $a_{\text{eff}}\in\{0.35,0.50,0.72\}$ sweep)* | Exact zero-delay `EXP-3` (`16.48 cm` mean / `9.70 cm` worst clearance @ 250 ms) & `EXP-6D` (`180/180` CF, Margin, Pre-Trig H3 & Trigger Latch) | `benchmarks/exp3_topp_cbf.py`, `benchmarks/exp6_stress_e2e.py` |
| Multi-Stage Reliability Sensitivity (`EXP-6A`) | **Analytical Monte Carlo Model** *(joint algorithmic + architectural co-design; not isolated dual-board decoupling)* | Unified 150 ms & 200 ms stage-compounding sensitivity (`EXP-6A`: `93.5%` vs. `27.5%` HOV-SG+Voxel, `38.5%/29.0%` w/o AED-SC) | `benchmarks/exp6_stress_e2e.py` |
| Archived Closed-Loop Voice → KAST-Map → Nav2 Physical Trials (`EXP-7`) & Single-vs-Dual Orin Fault Injection (`EXP-8`) | **Pending Archived Physical Campaigns** *(explicitly distinguished from validated suites; never fabricated)* | Future work roadmap (Sec. 6.8 & Sec. 7) | Planned next hardware archive |

## 2. One-Command Cross-Platform Reproduction (`EXP-1` through `EXP-6D`)

All scripts use relative paths (`Path(__file__).resolve()`) and require **only Python 3.10+ and `numpy`** (zero `scipy` or hardcoded OS paths):

```bash
pip install numpy
python benchmarks/exp1_hsalof.py
python benchmarks/exp2_lit_explore.py
python benchmarks/exp3_topp_cbf.py
python benchmarks/exp4_kast_map.py
python benchmarks/exp5_cerebrum_bench.py
python benchmarks/exp6_stress_e2e.py
python benchmarks/print_verified_tables.py
```

## 3. Re-Auditing Real Physical Jetson Logs (All 16 Bags, Suites 8–10, Fig. 11 & Table 13)

All real physical Jetson metrics (all 16 closed-loop navigation bags totaling `6,590.6 s` / `530.5 m` / `6,487 s tegrastats` / `98,416` camera frames + braking audit) are archived in `results/exp7_physical_jetson_audit.json` with SHA-256 prefixes of the source ROS 2 bag archives. When the raw bag archives are present locally in `diagnostics/20261023_handoff/`, regenerate via:

```bash
python benchmarks/audit_physical_jetson_data.py --jetson-root /path/to/luckrobot_v2
```

All pre-computed deterministic outputs are archived in `results/` with integrity checksums verified in `SHA256SUMS.txt`.
