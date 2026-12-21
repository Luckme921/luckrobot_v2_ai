# LuckRobot `v1.4-paper` Reproducibility & Deployment-Status Matrix

This release (`v1.4-paper`) archives all cross-platform reproducible simulation harnesses (zero external dependencies beyond `numpy`), deterministic benchmark outputs, per-query disambiguation logs (`results/exp4_kast_map_logs.json`), the complete **16-bag live onboard ROS 2 physical closed-loop navigation & braking audit manifest** (`results/exp7_physical_jetson_audit.json` — 100% real hardware telemetry recorded on the 9.5 kg Jetson Orin Nano Super chassis: `6,590.6 s` / `1.83 h`, `530.52 m`, `2,570` global plans, `177/203 = 87.2%` episodes reached, `98,398/98,400 = 99.998%` adjacent depth-interval compliance with `0` active-motion gaps, `6,487 s` `tegrastats`, unified `33,858/101,501` Collision Monitor accounting, full 22-stop braking distribution, and `223400` cold-start forensics), and a transparent **Physical Hardware vs. Simulation vs. Pending Campaign** breakdown for our *Autonomous Robots* manuscript:

> **LuckRobot: Language-Guided Semantic Navigation with Active Disambiguation and Physically Decoupled Safe Autonomy for Domestic Service Robots**

## What Changed in `v1.4-paper` (Air-Tight Theorem 1 Proof, 4-State Negation/Correction, & Full Live-Bag Forensics)
1. **Closed-Form One-Step Lookahead Theorem 1 Proof + 1,000-Trial Adversarial Tight-Boundary Audit (`exp6_stress_e2e.py`)**: Closed the zero-delay accelerating single-step displacement gap ($\Delta x_k \le \hat{v}_k \Delta t \le \bar{v}_k \Delta t$ with $\hat{v}_k = \max(v_{\text{pipe}}(t_k), u_k)$ explicitly including the newly emitted command $u_k$ and exact discrete trapezoidal final-step bound $\epsilon_{\text{trap}} = \frac{1}{8}a_{\text{eff}}\Delta t^2 = 0.225\,\text{mm}$). Verified **`0/931`** pre-trigger displacement or inductive invariant $I(k)$ violations across all 180 In-Assumption trials (`2.41×–3.50×` faster than `RPP-Tuned`) AND **`0/1,000`** violations across a dedicated 1,000-trial adversarial tight-boundary audit (400 zero-delay accelerating + 200 exact H3-equality `0.000 mm` slack trials, worst clearance `+12.58 mm`).
2. **4-State Negation/Correction Parser (`S6`) + Conditional Read-Back Catch-Rate Sensitivity Sweep (`exp4_kast_map.py`)**: Upgraded reply understanding to 4 explicit semantic states (`POSITIVE_TARGET`, `EXCLUDED_TARGET`, `TARGET_CORRECTION`, `UNRESOLVED_AMBIGUITY`). Added `S6_Negation_And_Correction` (100 queries: 1R `50.0% / 0.0% / 50.0%` safe exclusion pause → 2R `100.0% / 0.0% / 0.0%`) plus a 500-trial 5-phrase negation unit audit (`100/100` each on `"the bedroom door"`, `"not the bedroom door"`, `"anything except the bedroom door"`, `"I don't mean the bedroom door"`, `"not the bedroom door, the study door"`). Framed `S5 + Readback` honestly as a conditional simulation projection across $p_{\text{catch}} \in \{0\%, 50\%, 80\%, 95\%\}$ (analytical expected wrong rate `12.0% → 6.0% → 2.4% → 0.6%`; simulated `12.0% → 9.0% → 4.0% → 0.0%`).
3. **Full Live-Bag Provenance, `223400` `8.247 s` Cold-Start Forensics, Unified Collision Monitor, & 22-Stop Distribution (`audit_physical_jetson_data.py`, `exp7_physical_jetson_audit.json`)**: Clarified that all 16 ROS 2 bags are 100% live onboard physical robot recordings; audited all **203 real closed-loop navigation episodes** across all 16 bags (`177/203 = 87.2%` reached, `154/167 = 92.2%` Oct 24–25, median `|CTE|` $p_{90} = 3.17\,\text{cm}$); unified Collision Monitor accounting (`/cmd_vel -> /cmd_vel_safe`, $\le 80\,\text{ms}$, $>10^{-4}$: **`33,858/101,501 = 33.4%`** all 16 bags, strictly containing **`9,566/24,303 = 39.4%`** Oct 25); reported exact adjacent inter-frame compliance (**`98,398/98,400 = 99.998%`**) and proved forensically that `223400`'s `8.247 s` + `0.424 s` intervals occurred strictly during `0.000 m` stationary cold-start bringup (>11 s before first goal/motion, gated by `/motion_freshness_guard`, `0` active-motion gaps across all 16 bags); and exported the full 22-stop braking distribution (peak-200 ms median `0.261`, IQR `[0.237, 0.305]`, range `[0.212, 0.871] m/s²`, explicitly labeling `0.656–0.871 m/s²` as top-2 steepest abrupt step-stops).

## 1. Transparent Module Deployment Status (Physical vs. Simulation vs. Pending)

| Module / Experiment | Status in Public Repos | Evidence Type in Manuscript | Repository / Artifact |
|---|---|---|---|
| Dual-Orin Hardware & Camera–LiDAR Joint Calibration | **Physical Hardware Deployed** | Physical Prototype (Table 2, Suite 1; `3.481 mm` RMS) | `luckrobot_v2` |
| HS-ALOF 2.5D Cross-Layer Costmap Retention | **Physical Hardware Deployed** + 2D A\* 3D-Swept Ablation | Physical `322.1 s` (Table 2, Suite 2; `99.94%` retention) + `EXP-1` / `EXP-1B` (`92.3%` 2D A\* 3D-swept safe) | `luckrobot_v2` + `benchmarks/exp1_hsalof.py` |
| DDSM115 RS485 Bus, Ramp 50→10 & 16-Bag Braking Distribution | **Physical Hardware Deployed** *(16 live Oct 23–25 ROS 2 bags, `6,590.6 s`)* | Physical 829 bus samples + all 22 stops $\ge 0.25\text{ m/s}$ (peak-200 ms med `0.261`, IQR `[0.237, 0.305]`, top-2 abrupt `0.656–0.871 m/s²`; e2e med `0.160`, top-2 `0.265–0.340 m/s²`; Table 2 Suites 3 & 9) | `luckrobot_v2` + `results/exp7_physical_jetson_audit.json` |
| 50 Hz Wheel+IMU EKF + SLAM Toolbox Corridor Tracking | **Physical Hardware Deployed** | Physical `>1,310 s` baseline runs (Table 2, Suite 4) | `luckrobot_v2` |
| LIT-Explore Anti-Premature-Termination Exploration | **Physical Field Tested** + Multi-Apt & Warp Stress | Physical `16/17` goals (Table 2, Suite 5) + `EXP-2` (`100.0%` $R_{95}$, `100.0%` DynRec) + `EXP-2B` (`99.4%` match, `0.0%` false-covered leak) | `luckrobot_v2` + `benchmarks/exp2_lit_explore.py` |
| cuVSLAM Covariance-Gated Shadow Safeguard | **Physical Hardware Deployed** | Physical `535 s` / `2,728` fault frames rejected (Table 2, Suite 6) | `luckrobot_v2` |
| Edge Speech Front-End, Streaming TTS, ToolBatch | **Physical Hardware Deployed** + Concurrency Bench | Physical timing (Table 2, Suite 7) + `EXP-5` (`1.32–1.90×`, `−41.6%` TTFA) | `luckrobot_v2_ai` + `benchmarks/exp5_cerebrum_bench.py` |
| 16-Bag Live ROS 2 Closed-Loop Indoor Nav (`6,590.6 s` / `530.5 m` / `203` Ep.), UDP 4 MiB Fix & `6,487 s` `tegrastats` | **Physical Hardware Deployed** *(16 live Oct 23–25, 2026 ROS 2 bags; zero simulated traces)* | Physical 16 bags (`177/203 = 87.2%` reached, `154/167 = 92.2%` Oct 24–25, med `|CTE|` $p_{90} = 3.17\,\text{cm}$, `530.52 m`, `2,570` `/plan`s, `98,398/98,400 = 99.998%` compliant depth intervals, `0` active-motion gaps, `33,858/101,501 = 33.4%` unified CM edits, `72.5–77.5%` CPU p50, `223400` startup forensics; Table 2 Suites 8–9, Sec. 6.8, Fig. 11, Table 13) | `luckrobot_v2` + `results/exp7_physical_jetson_audit.json` |
| On-Jetson Passive RGB-D Semantic Perception Probe (`YOLO11s-seg` / `YOLOE-11s-seg`) & ROS 2 Bridge | **Physical Hardware Deployed** *(passive perception + Cerebellum supervisor/feedback; voice→wheel closed-loop bags pending)* | Physical Gemini 336L `0.019–0.020 ms` RGB-D sync, `84.6–87.3%` valid `<3 m`, `/robot/system/*` & `/robot/feedback/*` live (Table 2 Suite 10, Sec. 6.8, Fig. 11d) | `luckrobot_v2` + `results/exp7_physical_jetson_audit.json` |
| KAST-Map Vertex Anchoring, 4-State Active Disambiguation (`EXP-4/4B/4C/4C-Stress`) & Dijkstra LOS Docking | **Simulation Benchmark Validated** *(base `luckrobot_v2_ai/tool_router.py` retains a mock ROS 2 navigation stub pending archived closed-loop logs)* | Controlled 4-floorplan benchmarks (`1,705` queries + `500` negation unit checks: `2.11 MB` / `4.7 KB` JSON, `97.75%` valid dock = `347/355`, `0.0%` wall fail, `S6` negation/correction `100.0%` 2R, `S5` conditional read-back catch-rate sweep) | `benchmarks/exp4_kast_map.py` + `results/exp4_kast_map_logs.json` |
| VP-DBSF Delay-Aware Braking Filter (`EXP-3`, `EXP-6D`) | **Simulation Benchmark Validated** *(paired with 16-bag real braking distribution & $a_{\text{eff}}\in\{0.35,0.50,0.72\}$ sweep)* | Exact zero-delay `EXP-3` (`16.48 cm` mean / `9.70 cm` worst clearance @ 250 ms) & `EXP-6D` (`180/180` CF/Margin/H1–H3, `0/931` disp. viol., `1,000/1,000` adversarial boundary audit) | `benchmarks/exp3_topp_cbf.py`, `benchmarks/exp6_stress_e2e.py` |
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

## 3. Re-Auditing Real Physical Jetson Logs (All 16 Live ROS 2 Bags, Suites 8–10, Fig. 11 & Table 13)

All real physical Jetson metrics (all 16 live onboard closed-loop navigation bags totaling `6,590.6 s` / `530.52 m` / `203` episodes / `6,487 s tegrastats` / `98,400` adjacent camera intervals + full 22-stop braking distribution + `223400` cold-start forensics) are archived in `results/exp7_physical_jetson_audit.json` with SHA-256 prefixes of the source ROS 2 bag archives. When the raw bag archives are present locally in `diagnostics/20261023_handoff/`, regenerate via:

```bash
python benchmarks/audit_physical_jetson_data.py --jetson-root /path/to/luckrobot_v2
```

All pre-computed deterministic outputs are archived in `results/` with integrity checksums verified in `SHA256SUMS.txt`.
