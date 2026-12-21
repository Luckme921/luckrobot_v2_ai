# LuckRobot `v1.2-paper` Reproducibility & Deployment-Status Matrix

This release (`v1.2-paper`) archives all cross-platform reproducible simulation harnesses (zero external dependencies beyond `numpy`), deterministic benchmark outputs, per-query disambiguation logs (`results/exp4_kast_map_logs.json`), real Jetson physical field-audit summaries (`results/exp7_physical_jetson_audit.json`, including the 16-bag / 6,582 s physical braking audit), and a transparent **Physical Hardware vs. Simulation vs. Pending Campaign** breakdown for our *Autonomous Robots* manuscript:

> **LuckRobot: Language-Guided Semantic Navigation with Active Disambiguation and Physically Decoupled Safe Autonomy for Domestic Service Robots**

## What Changed in `v1.2-paper` (Full Re-Audit & Adversarial Stress Upgrade)
1. **Full 355-Query Docking Denominator (`exp4_kast_map.py`)**: Fixed Table 8 Pillar C denominator accounting so all 8/355 unreachable-corner queries are included explicitly (`KAST-Docking`: `97.75%` overall valid docking = `347/355`, `100.0%` conditional validity = `347/347`, `0.0%` wall-backside failures, `2.25%` safe no-feasible-pose aborts), plus exact query-composition accounting (`167` ambiguous = `140` door + `27` table; `188` unambiguous = `119` unique + `69` qualified).
2. **True `0 ms` Kinematics, Theorem 1 Safety-Margin Audit, & $a_{\text{eff}}$ Sweep (`exp6_stress_e2e.py`)**: Fixed the `0 ms` delay-queue bug (`max(1, delay_steps)` previously injected a 50 ms lag at `0 ms`), upgraded to exact step kinematics ($x_{k+1} = x_k + \frac{1}{2}(v_k+v_{k+1})\Delta t$) and latched braking with next-step H3 clamping, separated **Collision-Free ($d > 0.21\text{ m}$)** from **Theorem 1 Safety-Margin ($d \ge R_{\text{safe}} = 0.22\text{ m}$)**, audited trajectory-wide H1&H2&H3 (`180/180` / `30/30` per $\tau$; `100%` CF & Margin, `+10.74–+11.40 cm` worst clearance, `2.35×–3.42×` faster than `RPP-Tuned`; Out-of-Assumption `100%/100%`, `+2.92 cm` worst), and added an $a_{\text{eff}} \in \{0.35, 0.50, 0.72\}\text{ m/s}^2$ sweep bridging deployed physical end-to-end braking (`0.265–0.340 m/s²`) to simulation (`0.72 m/s²`).
3. **Unified Latency & Full Docking Failures in `EXP-6A` (`exp6_stress_e2e.py`)**: Evaluated all 4 stacks under strictly unified latency (`150 ms` and `200 ms`) while propagating `KAST-Docking`'s `2.25%` no-feasible-pose aborts (`LuckRobot-Full`: `93.5%` projected compound reliability at both `150 ms` and `200 ms`, vs. `38.5%/29.0%` w/o AED-SC, `27.5%` HOV-SG+Voxel, and `0.0%` Nav2+Blind).
4. **Slot-Aware Reply Matching, Open-Set Near-Miss ROC (`EXP-4B`), & 400-Query Reply Stress (`EXP-4C-Stress`) (`exp4_kast_map.py`)**: Added slot-aware reply similarity so terse single-word replies (`"Bedroom."`) resolve `100.0%` in 1 round, replaced synthetic `EXP-4B` counters with a 250-query open-set near-miss ROC sweep ($\tau_{\text{reject}} \in [0.40, 0.75]$; at `0.55`: `100%` unrelated reject, `96%` hard near-miss reject / `4%` FAR reaching `100%` at `0.60`, `0%` valid FRR), and added `EXP-4C-Stress` (400 queries: short room-only `100%`, colloquial synonym `1R 26% → 2R 100%`, 15% ASR room garble `1R 88% → 2R 95%` with `0%` wrong, and candidly `13.0%` irreducible wrong dispatches under 15% cross-target ASR swap).
5. **Severe Loop-Closure Warp & Merge Stress Benchmark (`EXP-2B` in `exp2_lit_explore.py`)**: 100 severe warps (`0.60–0.90 m` global shift, 55% partial room over-absorption, unexplored-pocket merge, `±1.5`-cell portal jitter + 5% spurious portals) showing spatial-proximity portal Jaccard lifts room-matching accuracy `87.4% → 99.4%` (`+12.0 pp`) and Frontier-Presence Override cuts merged false-`COVERED` leakage `100.0% → 0.0%`.

## 1. Transparent Module Deployment Status (Physical vs. Simulation vs. Pending)

| Module / Experiment | Status in Public Repos | Evidence Type in Manuscript | Repository / Artifact |
|---|---|---|---|
| Dual-Orin Hardware & Camera–LiDAR Joint Calibration | **Physical Hardware Deployed** | Physical Prototype (Table 2, Suite 1; `3.481 mm` RMS) | `luckrobot_v2` |
| HS-ALOF 2.5D Cross-Layer Costmap Retention | **Physical Hardware Deployed** + 2D A\* 3D-Swept Ablation | Physical `322.1 s` (Table 2, Suite 2; `99.94%` retention) + `EXP-1` / `EXP-1B` (`92.3%` 2D A\* 3D-swept safe) | `luckrobot_v2` + `benchmarks/exp1_hsalof.py` |
| DDSM115 RS485 Bus, Ramp 50→10 & 16-Bag Braking Audit | **Physical Hardware Deployed** *(16 Oct 23–25 bags, `6,582.1 s`)* | Physical 829 bus samples + 22 stops $\ge 0.25\text{ m/s}$ (`0.656–0.871 m/s²` transient peak 200 ms motor decel, `0.265–0.340 m/s²` e2e, 2 CM cuts; Table 2 Suites 3 & 9) | `luckrobot_v2` + `results/exp7_physical_jetson_audit.json` |
| 50 Hz Wheel+IMU EKF + SLAM Toolbox Corridor Tracking | **Physical Hardware Deployed** | Physical `>1,310 s` baseline runs (Table 2, Suite 4) | `luckrobot_v2` |
| LIT-Explore Anti-Premature-Termination Exploration | **Physical Field Tested** + Multi-Apt & Warp Stress | Physical `16/17` goals (Table 2, Suite 5) + `EXP-2` (`100.0%` $R_{95}$, `100.0%` DynRec) + `EXP-2B` (`99.4%` match, `0.0%` false-covered leak) | `luckrobot_v2` + `benchmarks/exp2_lit_explore.py` |
| cuVSLAM Covariance-Gated Shadow Safeguard | **Physical Hardware Deployed** | Physical `535 s` / `2,728` fault frames rejected (Table 2, Suite 6) | `luckrobot_v2` |
| Edge Speech Front-End, Streaming TTS, ToolBatch | **Physical Hardware Deployed** + Concurrency Bench | Physical timing (Table 2, Suite 7) + `EXP-5` (`1.32–1.90×`, `−41.6%` TTFA) | `luckrobot_v2_ai` + `benchmarks/exp5_cerebrum_bench.py` |
| UDP 4 MiB Depth Fix, 54-Episode Indoor Nav (`0.40 m/s`) & `2,374 s` Jetson `tegrastats` | **Physical Hardware Deployed** *(Oct 24–25, 2026 ROS 2 bags)* | Physical 6 runs / `2,399.6 s` (`0/36,042` drops `>0.35 s`, `48/54` reached, `20/20` Run 4, `74.0–77.5%` CPU p50, `96.3%` peak; Table 2 Suites 8–9, Sec. 6.8, Fig. 11, Table 13) | `luckrobot_v2` + `results/exp7_physical_jetson_audit.json` |
| On-Jetson Passive RGB-D Semantic Perception Probe (`YOLO11s-seg` / `YOLOE-11s-seg`) & ROS 2 Bridge | **Physical Hardware Deployed** *(passive perception + Cerebellum supervisor/feedback; voice→wheel closed-loop bags pending)* | Physical Gemini 336L `0.019–0.020 ms` RGB-D sync, `84.6–87.3%` valid `<3 m`, `/robot/system/*` & `/robot/feedback/*` live (Table 2 Suite 10, Sec. 6.8, Fig. 11d) | `luckrobot_v2` + `results/exp7_physical_jetson_audit.json` |
| KAST-Map Vertex Anchoring, Active Disambiguation (`EXP-4/4B/4C/4C-Stress`) & Dijkstra LOS Docking | **Simulation Benchmark Validated** *(base `luckrobot_v2_ai/tool_router.py` retains a mock ROS 2 navigation stub pending archived closed-loop logs)* | Controlled 4-floorplan benchmarks (`1,505` queries: `EXP-4` 355 + `4B` 250 + `4C` 500 + `4C-Stress` 400; `2.11 MB` / `4.7 KB` JSON, `97.75%` valid dock = `347/355`, `0.0%` wall fail) | `benchmarks/exp4_kast_map.py` + `results/exp4_kast_map_logs.json` |
| VP-DBSF Delay-Aware Braking Filter (`EXP-3`, `EXP-6D`) | **Simulation Benchmark Validated** *(paired with 16-bag real braking audit & $a_{\text{eff}}\in\{0.35,0.50,0.72\}$ sweep)* | Unified latency sweeps (`EXP-3`, `EXP-6D` In-Assumption `180/180` CF & Margin + Stress + $a_{\text{eff}}$ sweep) | `benchmarks/exp3_topp_cbf.py`, `benchmarks/exp6_stress_e2e.py` |
| Multi-Stage Reliability Sensitivity (`EXP-6A`) | **Analytical Monte Carlo Model** | Unified 150 ms & 200 ms stage-compounding sensitivity (`EXP-6A`: `93.5%` vs. `27.5%` HOV-SG+Voxel, `38.5%/29.0%` w/o AED-SC) | `benchmarks/exp6_stress_e2e.py` |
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

## 3. Re-Auditing Real Physical Jetson Logs (Suites 8–10, Fig. 11 & Table 13)

All real physical Jetson metrics (including the 16-bag / 6,582 s physical braking audit) are archived in `results/exp7_physical_jetson_audit.json` with SHA-256 prefixes of the source ROS 2 bag archives. When the raw bag archives are present locally in `diagnostics/20261023_handoff/`, regenerate via:

```bash
python benchmarks/audit_physical_jetson_data.py --jetson-root /path/to/luckrobot_v2
```

All pre-computed deterministic outputs are archived in `results/` with integrity checksums verified in `SHA256SUMS.txt`.
