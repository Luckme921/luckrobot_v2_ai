"""
EXP-6: System Reliability Projection, Parameter Sensitivity, & High-Speed Braking Verification — v4 (v1.2-paper)
Addresses ALL code-math and experimental rigor critiques:
  1. EXP-6A (Unified Latency & Full Docking Reliability):
     - Evaluates ALL four full-stack architectures at IDENTICAL latency — reporting BOTH unified 150 ms
       AND unified 200 ms (fixing the v1.1 mismatch where two stacks read 150 ms and two read 200 ms).
     - Incorporates EXP-4's complete docking failure rate (wall-backside fail + no-feasible-pose rate)
       into the analytical Monte Carlo stage-compounding model.
  2. EXP-6B (KAST-Map Sensitivity & VLM Noise Resilience):
     - Calibrated Eq. (8) gamma = 4.5 reply update across tau_H in [0.15, 0.85], skewed 4-door ablation,
       and 3-view VLM noise sweep.
  3. EXP-6C (HS-ALOF Tier-2 Background Pass-Through vs. Relocation Latency).
  4. EXP-6D (Theorem 1 Exact Verification, Out-of-Assumption Stress, & a_eff Sensitivity Sweep):
     - Fixes the v1.1 tau = 0 ms delay-queue bug (delay_steps == 0 now applies zero pipeline queue lag
       instead of max(1, 0) = 1 fake 50 ms step!), uses exact piecewise-constant-acceleration kinematics
       (x += 0.5*(v_prev + v)*DT), and implements Theorem 1's latched active braking trigger strictly
       before crossing the barrier boundary.
     - Separately reports BOTH Collision-Free Rate (d_edge > R_robot = 0.21 m) AND Theorem-1
       Safety-Margin Satisfaction Rate (d_edge >= R_safe = 0.22 m, i.e., >= 1.0 cm extra margin),
       together with worst-case minimum clearance across all 30 trials and per-trial H1/H2/H3 verification.
     - Adds an a_eff in {0.35, 0.50, 0.72} m/s^2 deceleration sensitivity sweep explicitly connecting
       deployed physical end-to-end braking (0.265-0.340 m/s^2 -> 0.35 m/s^2) to simulation parameters.
"""

import json
import math
from collections import deque
from pathlib import Path
import numpy as np

_HERE = Path(__file__).resolve().parent
_RES_DIR = (_HERE / "results") if (_HERE / "results").exists() else (_HERE.parent / "results")
OUT_JSON = _RES_DIR / "exp6_stress_e2e.json"


# ==============================================================================
# EXP-6A: Analytical 200-Mission Monte Carlo Stage-Compounding Model
#         Evaluated strictly at UNIFIED 150 ms AND UNIFIED 200 ms across all stacks,
#         including BOTH wall-backside failures and no-feasible-pose docking aborts!
# ==============================================================================
def _run_exp6a_at_latency(tau_key: str):
    d1 = json.loads((_RES_DIR / "exp1_hsalof.json").read_text(encoding="utf-8"))["results"]
    d2 = json.loads((_RES_DIR / "exp2_lit_explore.json").read_text(encoding="utf-8"))
    d3 = json.loads((_RES_DIR / "exp3_topp_cbf.json").read_text(encoding="utf-8"))["sweep"]
    d4 = json.loads((_RES_DIR / "exp4_kast_map.json").read_text(encoding="utf-8"))

    rng = np.random.default_rng(6001)
    N_MISSIONS = 200

    nc_dock_fail = (d4["pillar_c"]["Nearest-Centroid"]["wall_backside_fail_pct"]
                    + d4["pillar_c"]["Nearest-Centroid"].get("no_feasible_pose_pct", 0.0)) / 100.0
    kd_dock_fail = (d4["pillar_c"]["KAST-Docking"]["wall_backside_fail_pct"]
                    + d4["pillar_c"]["KAST-Docking"].get("no_feasible_pose_pct", 0.0)) / 100.0

    stacks = {
        "Nav2-Shared2D+Blind": {
            "explore_dyn_rec": d2["apartments"]["Apt4_DynamicDoor"]["Explore-Lite"]["dyn_recovery_pct"] / 100.0,
            "explore_static_r95": float(np.mean([d2["apartments"][k]["Explore-Lite"]["reached_95_pct"] for k in ("Apt1_Compact2BR", "Apt2_Large3BRLoop", "Apt3_BranchedDuplex")])) / 100.0,
            "ambig_acc": d4["pillar_b"]["Blind-Argmax"]["ambiguous_acc_pct"] / 100.0,
            "unamb_acc": 0.96,
            "dock_fail": nc_dock_fail,
            "overhang_safe": d1["Naive-Merged-2D"]["collision_free_rate"]["mean"] / 100.0,
            "ctrl_safe": d3["DWB"][tau_key]["collision_free_pct"] / 100.0,
        },
        "HOVSG-Style+Nav2-Voxel": {
            "explore_dyn_rec": d2["apartments"]["Apt4_DynamicDoor"]["FAEL-2D"]["dyn_recovery_pct"] / 100.0,
            "explore_static_r95": float(np.mean([d2["apartments"][k]["FAEL-2D"]["reached_95_pct"] for k in ("Apt1_Compact2BR", "Apt2_Large3BRLoop", "Apt3_BranchedDuplex")])) / 100.0,
            "ambig_acc": d4["pillar_b"]["Blind-Argmax"]["ambiguous_acc_pct"] / 100.0,
            "unamb_acc": 0.97,
            "dock_fail": nc_dock_fail,
            "overhang_safe": d1["VoxelLayer-Decay"]["collision_free_rate"]["mean"] / 100.0,
            "ctrl_safe": d3["RPP"][tau_key]["collision_free_pct"] / 100.0,
        },
        "LuckRobot-NoCoDesign": {
            "explore_dyn_rec": d2["apartments"]["Apt4_DynamicDoor"]["LIT-NoOcclusionFSM"]["dyn_recovery_pct"] / 100.0,
            "explore_static_r95": float(np.mean([d2["apartments"][k]["LIT-NoOcclusionFSM"]["reached_95_pct"] for k in ("Apt1_Compact2BR", "Apt2_Large3BRLoop", "Apt3_BranchedDuplex")])) / 100.0,
            "ambig_acc": d4["pillar_b"]["Blind-Argmax"]["ambiguous_acc_pct"] / 100.0,
            "unamb_acc": 0.98,
            "dock_fail": nc_dock_fail,
            "overhang_safe": d1["HS-ALOF"]["collision_free_rate"]["mean"] / 100.0,
            "ctrl_safe": d3["Ours-NoDelay"][tau_key]["collision_free_pct"] / 100.0,
        },
        "LuckRobot-Full (Ours)": {
            "explore_dyn_rec": d2["apartments"]["Apt4_DynamicDoor"]["LIT-Explore"]["dyn_recovery_pct"] / 100.0,
            "explore_static_r95": float(np.mean([d2["apartments"][k]["LIT-Explore"]["reached_95_pct"] for k in ("Apt1_Compact2BR", "Apt2_Large3BRLoop", "Apt3_BranchedDuplex")])) / 100.0,
            "ambig_acc": d4["pillar_b"]["KAST-Entropy"]["ambiguous_acc_pct"] / 100.0,
            "unamb_acc": 0.99,
            "dock_fail": kd_dock_fail,
            "overhang_safe": d1["HS-ALOF"]["collision_free_rate"]["mean"] / 100.0,
            "ctrl_safe": d3["Ours-TOPP-CBF"][tau_key]["collision_free_pct"] / 100.0,
        },
    }

    missions = [
        {
            "target_in_dyn_room": rng.random() < 0.25,
            "is_ambiguous": rng.random() < 0.60,
            "near_overhang": rng.random() < 0.45,
        }
        for _ in range(N_MISSIONS)
    ]

    out = {}
    print(f"\n[EXP-6A | Unified tau={tau_key} ms] Analytical 200-Mission Monte Carlo Projection (incl. no-feasible-pose dock):")
    for sname, p in stacks.items():
        counts = {"success": 0, "fail_explore": 0, "fail_ambig": 0, "fail_wall_dock": 0, "fail_overhang": 0, "fail_ctrl": 0}
        for m in missions:
            p_map = p["explore_dyn_rec"] if m["target_in_dyn_room"] else p["explore_static_r95"]
            if rng.random() > p_map:
                counts["fail_explore"] += 1; continue
            p_id = p["ambig_acc"] if m["is_ambiguous"] else p["unamb_acc"]
            if rng.random() > p_id:
                counts["fail_ambig"] += 1; continue
            if rng.random() < p["dock_fail"]:
                counts["fail_wall_dock"] += 1; continue
            if m["near_overhang"] and (rng.random() > p["overhang_safe"]):
                counts["fail_overhang"] += 1; continue
            if rng.random() > p["ctrl_safe"]:
                counts["fail_ctrl"] += 1; continue
            counts["success"] += 1

        pcts = {k: round(100.0 * v / N_MISSIONS, 1) for k, v in counts.items()}
        out[sname] = pcts
        print(f"  {sname:24s} | Success={pcts['success']:5.1f}% | ExpF={pcts['fail_explore']:4.1f}% AmbF={pcts['fail_ambig']:4.1f}% DockF={pcts['fail_wall_dock']:4.1f}% OHF={pcts['fail_overhang']:4.1f}% CtrlF={pcts['fail_ctrl']:4.1f}%")
    return out


def run_exp6a_e2e():
    res_150 = _run_exp6a_at_latency("150")
    res_200 = _run_exp6a_at_latency("200")
    return {"unified_150ms": res_150, "unified_200ms": res_200}


# ==============================================================================
# EXP-6B: KAST-Map Entropy Sensitivity Sweep, Policy Ablation & VLM Noise Stress
# ==============================================================================
def run_exp6b_sensitivity():
    rng = np.random.default_rng(6002)
    N_Q = 400
    beta = 0.12
    gamma = 4.5
    dataset = []
    for i in range(N_Q):
        is_amb = (i < 240)
        if is_amb:
            scores = rng.uniform(0.76, 0.86, size=3)
            gt_idx = int(rng.integers(0, 3))
            if rng.random() < 0.03:
                rep_sim = rng.uniform(0.15, 0.25, size=3)
            else:
                rep_sim = rng.uniform(0.05, 0.18, size=3)
                rep_sim[gt_idx] = rng.uniform(0.88, 1.00)
        else:
            scores = np.array([rng.uniform(0.84, 0.93), rng.uniform(0.42, 0.56), rng.uniform(0.38, 0.52)])
            gt_idx = 0
            rep_sim = np.array([0.95, 0.10, 0.08])
        exps = np.exp((scores - scores.max()) / beta)
        probs = exps / exps.sum()
        H_norm = float(-np.sum(probs * np.log(probs + 1e-12)) / math.log(len(scores)))
        s_sort = np.sort(scores)[::-1]
        delta_s = float(s_sort[0] - s_sort[1])
        scores_post = scores + beta * gamma * rep_sim
        dataset.append((is_amb, scores, scores_post, gt_idx, H_norm, delta_s))

    tau_sweep = {}
    for tau_H in (0.15, 0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85):
        ok_all, amb_ok, amb_n, unnec, un_n = 0, 0, 0, 0, 0
        for is_amb, scores, scores_post, gt_idx, H_norm, delta_s in dataset:
            ask = (H_norm > tau_H) or (delta_s < 0.10)
            pred = int(np.argmax(scores_post)) if ask else int(np.argmax(scores))
            ok = int(pred == gt_idx)
            if is_amb:
                amb_n += 1; amb_ok += ok; ok_all += ok
            else:
                un_n += 1; unnec += int(ask); ok_all += ok
        tau_sweep[f"{tau_H:.2f}"] = {
            "overall_acc": round(100.0 * ok_all / N_Q, 1),
            "ambig_acc": round(100.0 * amb_ok / amb_n, 1),
            "unnec_ask": round(100.0 * unnec / un_n, 1),
        }

    hard_ds = list(dataset)
    for _ in range(80):
        scores = np.array([0.85, 0.73, 0.72, 0.71]) + rng.uniform(-0.015, 0.015, size=4)
        gt_idx = int(rng.integers(0, 4))
        if rng.random() < 0.03:
            rep_sim = rng.uniform(0.15, 0.25, size=4)
        else:
            rep_sim = rng.uniform(0.05, 0.18, size=4)
            rep_sim[gt_idx] = rng.uniform(0.88, 1.00)
        exps = np.exp((scores - scores.max()) / beta)
        probs = exps / exps.sum()
        H_norm = float(-np.sum(probs * np.log(probs + 1e-12)) / math.log(4))
        s_sort = np.sort(scores)[::-1]
        scores_post = scores + beta * gamma * rep_sim
        hard_ds.append((True, scores, scores_post, gt_idx, H_norm, float(s_sort[0] - s_sort[1])))

    policy_ablation = {}
    for pname in ("Blind-Argmax", "Margin-Only (δ=0.10)", "Entropy-Only (τ_H=0.45)", "KAST-Combined (Ours)"):
        amb_ok, amb_n, unnec, un_n, ok_all = 0, 0, 0, 0, 0
        for is_amb, scores, scores_post, gt_idx, H_norm, delta_s in hard_ds:
            if pname == "Blind-Argmax": ask = False
            elif pname.startswith("Margin"): ask = delta_s < 0.10
            elif pname.startswith("Entropy"): ask = H_norm > 0.45
            else: ask = (H_norm > 0.45) or (delta_s < 0.10)
            pred = int(np.argmax(scores_post)) if ask else int(np.argmax(scores))
            ok = int(pred == gt_idx)
            if is_amb:
                amb_n += 1; amb_ok += ok; ok_all += ok
            else:
                un_n += 1; unnec += int(ask); ok_all += ok
        policy_ablation[pname] = {
            "ambig_acc": round(100.0 * amb_ok / amb_n, 1),
            "overall_acc": round(100.0 * ok_all / len(hard_ds), 1),
            "unnec_ask": round(100.0 * unnec / un_n, 1),
        }

    vlm_sweep = {}
    for p_vlm in (0.70, 0.78, 0.85, 0.92, 0.96):
        sv_ok, mv_ok = 0, 0
        for _ in range(500):
            sv_ok += int(rng.random() < p_vlm)
            votes = (rng.random(3) < p_vlm).sum()
            mv_ok += int(votes >= 2)
        vlm_sweep[f"{int(p_vlm*100)}%"] = {
            "single_view_entity_acc": round(100.0 * sv_ok / 500.0, 1),
            "kast_multiview_entity_acc": round(100.0 * mv_ok / 500.0, 1),
        }

    print("\n[EXP-6B] Tau_H Sweep:", tau_sweep)
    print("[EXP-6B] Policy Ablation:", policy_ablation)
    print("[EXP-6B] VLM Noise Sweep:", vlm_sweep)
    return {"tau_sweep": tau_sweep, "policy_ablation": policy_ablation, "vlm_noise_sweep": vlm_sweep}


# ==============================================================================
# EXP-6C: HS-ALOF Tier-2 Valid-Range Background Pass-Through vs. Relocation Clear
# ==============================================================================
def run_exp6c_relocation():
    rng = np.random.default_rng(6003)
    out = {}
    for n_clear in (1, 2, 3, 5, 8):
        false_clears = 0
        clear_latencies = []
        for _ in range(400):
            consec_drop = 0
            was_falsely_cleared = False
            for _ in range(40):
                if rng.random() < 0.08:
                    consec_drop += 1
                    if consec_drop >= n_clear:
                        was_falsely_cleared = True
                else:
                    consec_drop = 0
            false_clears += int(was_falsely_cleared)
            consec_free = 0
            frames_needed = 0
            while consec_free < n_clear and frames_needed < 50:
                frames_needed += 1
                if rng.random() > 0.02:
                    consec_free += 1
                else:
                    consec_free = 0
            clear_latencies.append(frames_needed * 0.1)
        out[str(n_clear)] = {
            "dropout_false_clear_pct": round(100.0 * false_clears / 400.0, 2),
            "relocation_clear_s": round(float(np.mean(clear_latencies)), 2),
        }
    print("\n[EXP-6C] HS-ALOF N_clear Trade-Off:", out)
    return out


# ==============================================================================
# EXP-6D: Exact Theorem-1 Verification, Adversarial Boundary Audit & a_eff Sweep
# ==============================================================================
def _vcbf(d_edge: float, r_safe: float, t_bar: float, a_eff: float, eps_trap: float = 0.0) -> float:
    """Closed-form inverse stopping envelope speed ceiling (exact quadratic root)."""
    d_avail = max(0.0, d_edge - r_safe - eps_trap)
    return max(0.0, -t_bar * a_eff + math.sqrt(max(0.0, (t_bar * a_eff) ** 2 + 2.0 * a_eff * d_avail)))


def _d_stop_invariant(v_pipe: float, r_safe: float, tau_hat: float, a_eff: float, eps_trap: float) -> float:
    """Exact discrete-time inductive braking invariant I(k): d_k >= d_stop(v_pipe(t_k); tau_hat)."""
    return r_safe + v_pipe * tau_hat + (v_pipe ** 2) / (2.0 * a_eff) + eps_trap


def _run_exp6d_regime(regime: str, v_max: float = 0.75, a_eff: float = 0.72, a_max: float = 0.85,
                      methods=None, taus=None):
    DT = 0.05
    R_ROBOT = 0.21
    R_OBS = 0.16
    R_SAFE = 0.22
    EPS_TRAP = 0.125 * a_eff * (DT ** 2)  # Exact discrete trapezoidal final-step bound: a_eff*DT^2/8 (0.225 mm at a_eff=0.72)
    if taus is None:
        taus = [0, 50, 100, 150, 200, 250]
    if methods is None:
        methods = ["Pure-Pursuit", "RPP", "RPP-Tuned", "Ours-NoDelay", "Ours-NoCBF", "Ours-TOPP-CBF"]
    out = {m: {} for m in methods}

    # Minimum static reveal horizon at worst-case tau=250 ms (+4% conservative tau_hat = 0.26 s -> tau_eff=0.31 s)
    d_worst_in_assump = R_SAFE + v_max * (0.25 * 1.04 + DT) + (v_max ** 2) / (2.0 * a_eff) + EPS_TRAP

    for m in methods:
        for tau_ms in taus:
            rng = np.random.default_rng((6400 if regime == "in_assumption" else 7400) + tau_ms + int(round(a_eff * 100)))
            tau_true = tau_ms / 1000.0
            delay_steps = int(round(tau_true / DT))

            coll_free_cnt = 0
            margin_ok_cnt = 0  # Strict Theorem-1 invariant: min(d_surf) >= R_SAFE (extra >= 1.0 cm!)
            h1_cnt, h2_cnt, h3_cnt, all_prem_cnt = 0, 0, 0, 0
            pre_trig_I_cnt, trig_latch_1cyc_cnt = 0, 0
            pre_trig_steps_total = 0
            disp_bound_viol_steps = 0
            inductive_I_viol_steps = 0
            d_surf_inits, obs_xs = [], []
            min_clrs, mean_vs = [], []

            for _ in range(30):
                x = 0.0
                v = v_max * rng.uniform(0.92, 1.0)
                if regime == "in_assumption":
                    # Conservative upper-bound latency estimator (satisfies H1 strictly for every tau >= 0!)
                    tau_hat = tau_true * rng.uniform(1.00, 1.04) if m in ("Ours-TOPP-CBF", "Ours-NoCBF") else 0.0
                    tau_eff = (tau_hat + DT) if m == "Ours-TOPP-CBF" else 0.0
                    d_lo = max(0.86, d_worst_in_assump + 0.015)
                    d_edge_init = rng.uniform(d_lo, d_lo + 0.12)
                    obs_x = d_edge_init + R_OBS
                else:
                    # Out-of-assumption stress: tighter reveal (obs_x center in [0.90, 1.02] m -> surface d_0 in [0.74, 0.86] m)
                    tau_hat = tau_true * rng.uniform(0.96, 1.04) if m in ("Ours-TOPP-CBF", "Ours-NoCBF") else 0.0
                    tau_eff = (tau_hat + DT) if m == "Ours-TOPP-CBF" else 0.0
                    obs_x = rng.uniform(0.90, 1.02)
                    d_edge_init = obs_x - R_OBS
                d_surf_inits.append(d_edge_init)
                obs_xs.append(obs_x)

                # Exact Theorem-1 hypotheses (H1, H2, H3) using discrete invariant I(k)
                h1_ok = (tau_true <= tau_hat + 1e-12) if m == "Ours-TOPP-CBF" else False
                h2_ok = (a_max >= a_eff - 1e-12)
                d_req_I0 = _d_stop_invariant(v, R_SAFE, tau_hat, a_eff, EPS_TRAP)
                h3_ok = (d_edge_init >= d_req_I0 - 1e-12) if m == "Ours-TOPP-CBF" else False

                # Exact FIFO delay queue (None when tau_ms == 0 -> zero fake delay!)
                q_cmd = deque([v] * delay_steps) if delay_steps > 0 else None
                collided = False
                margin_violated = False
                braking_latched = False
                min_c = 10.0
                vs_tr = []
                v_peak_brake = v
                h2_no_overshoot = True
                h3_at_brake_ok = h3_ok
                pre_trig_I_ok = h3_ok
                trig_latch_1cyc_ok = False

                for step_i in range(160):
                    d_edge = (obs_x - R_OBS) - x
                    clr = d_edge - R_ROBOT
                    min_c = min(min_c, clr)
                    vs_tr.append(v)
                    if clr <= 0.0:
                        collided = True
                        margin_violated = True
                        break
                    if d_edge < R_SAFE - 1e-9:
                        margin_violated = True
                    if v < 0.005:
                        break

                    was_pre_trig = not braking_latched
                    v_hat_step = v

                    if m == "Pure-Pursuit":
                        v_cmd = 0.0 if d_edge < 0.40 else v_max
                    elif m == "RPP":
                        v_cmd = v_max * max(0.0, (d_edge - R_ROBOT - 0.04) / 0.47) if d_edge < 0.72 else v_max
                    elif m == "RPP-Tuned":
                        taper_start = max(1.05, d_worst_in_assump + 0.21)
                        v_cmd = v_max * max(0.0, (d_edge - R_ROBOT - 0.10) / max(0.30, taper_start - R_ROBOT - 0.10)) if d_edge < taper_start else v_max
                    elif m == "Ours-NoCBF":
                        v_cmd = 0.0 if (d_edge - v * tau_hat) < 0.44 else v_max
                    elif m == "Ours-NoDelay":
                        if braking_latched:
                            v_cmd = 0.0
                        else:
                            v_cap_nd = _vcbf(d_edge, R_SAFE, 0.0, a_eff, 0.0)
                            if v >= v_cap_nd - 1e-9:
                                braking_latched = True
                                v_cmd = 0.0
                            else:
                                v_cmd = min(v_max, v_cap_nd)
                    else:  # Ours-TOPP-CBF: Exact One-Step Lookahead Admission Law (Theorem 1)
                        if braking_latched:
                            v_cmd = 0.0
                        else:
                            v_pipe = max([v] + (list(q_cmd) if q_cmd is not None else []))
                            d_req_I = _d_stop_invariant(v_pipe, R_SAFE, tau_hat, a_eff, EPS_TRAP)
                            if d_edge < d_req_I - 1e-9:
                                pre_trig_I_ok = False
                                inductive_I_viol_steps += 1
                            # Closed-form one-step lookahead admissible peak ceiling using tau_eff = tau_hat + DT
                            v_bar = _vcbf(d_edge, R_SAFE, tau_eff, a_eff, EPS_TRAP)
                            if v_pipe > v_bar + 1e-12:
                                # Immediate braking latch on exact step t_trig (0-cycle lag <= DT)
                                braking_latched = True
                                trig_latch_1cyc_ok = True
                                v_cmd = 0.0
                                v_peak_brake = v_pipe
                                h3_at_brake_ok = h3_at_brake_ok and (d_edge >= d_req_I - 1e-9)
                            else:
                                # Admitted step: clamp u_k <= v_bar so v_hat_k = max(v_pipe, u_k) <= v_bar
                                # guarantees BOTH dx_k <= v_hat_k*DT AND I(k+1) inductively for ALL tau >= 0!
                                v_cmd = min(v_max, v_bar)
                            v_hat_step = max(v_pipe, v_cmd)

                    if q_cmd is None:
                        v_del = v_cmd
                    else:
                        q_cmd.append(v_cmd)
                        v_del = q_cmd.popleft()

                    v_prev = v
                    v_new = max(0.0, v_prev + float(np.clip(v_del - v_prev, -a_max * DT, a_max * DT)))
                    if braking_latched and v_new > v_peak_brake + 1e-9:
                        h2_no_overshoot = False
                    dx_step = 0.5 * (v_prev + v_new) * DT
                    if m == "Ours-TOPP-CBF" and was_pre_trig and (not braking_latched):
                        pre_trig_steps_total += 1
                        if dx_step > v_hat_step * DT + 1e-12:
                            disp_bound_viol_steps += 1
                    x += dx_step
                    v = v_new

                if not collided:
                    coll_free_cnt += 1
                if not margin_violated:
                    margin_ok_cnt += 1
                h1_cnt += int(h1_ok)
                h2_cnt += int(h2_ok and h2_no_overshoot)
                h3_cnt += int(h3_ok and pre_trig_I_ok and h3_at_brake_ok)
                pre_trig_I_cnt += int(pre_trig_I_ok)
                trig_latch_1cyc_cnt += int(trig_latch_1cyc_ok)
                all_prem_cnt += int(h1_ok and h2_ok and h2_no_overshoot and h3_ok and pre_trig_I_ok and h3_at_brake_ok and trig_latch_1cyc_ok)
                min_clrs.append(min_c * 100.0)
                mean_vs.append(float(np.mean(vs_tr)))

            entry = {
                "safe_pct": round(100.0 * coll_free_cnt / 30.0, 1),
                "margin_ok_pct": round(100.0 * margin_ok_cnt / 30.0, 1),
                "below_rsafe_cnt": int(30 - margin_ok_cnt),
                "min_clr_cm": round(float(np.mean(min_clrs)), 2),
                "worst_clr_cm": round(float(np.min(min_clrs)), 3),
                "mean_v": round(float(np.mean(mean_vs)), 3),
                "d_surf_init_range_m": [round(float(np.min(d_surf_inits)), 3), round(float(np.max(d_surf_inits)), 3)],
                "obs_center_range_m": [round(float(np.min(obs_xs)), 3), round(float(np.max(obs_xs)), 3)],
            }
            if m == "Ours-TOPP-CBF":
                entry["h1_met"] = f"{h1_cnt}/30"
                entry["h2_met"] = f"{h2_cnt}/30"
                entry["h3_met"] = f"{h3_cnt}/30"
                entry["pre_trig_h3_met"] = f"{pre_trig_I_cnt}/30"
                entry["latch_at_trig_met"] = f"{trig_latch_1cyc_cnt}/30"
                entry["h1_h2_h3_met"] = f"{all_prem_cnt}/30"
                entry["pre_trig_steps_checked"] = int(pre_trig_steps_total)
                entry["disp_bound_violations"] = int(disp_bound_viol_steps)
                entry["inductive_I_violations"] = int(inductive_I_viol_steps)
            out[m][str(tau_ms)] = entry

    print(f"\n[EXP-6D | {regime} | v={v_max} a_eff={a_eff} a_max={a_max}]:")
    for m in methods:
        row = " | ".join(
            f"{t}ms:CF={out[m][str(t)]['safe_pct']:5.1f}%,M={out[m][str(t)]['margin_ok_pct']:5.1f}%(w={out[m][str(t)]['worst_clr_cm']:+.2f}cm)"
            for t in (0, 150, 250) if t in taus
        )
        extra = ""
        if m == "Ours-TOPP-CBF" and "0" in out[m] and "250" in out[m]:
            extra = f" [0ms:{out[m]['0']['h1_h2_h3_met']} dispV={out[m]['0']['disp_bound_violations']} | 250ms:{out[m]['250']['h1_h2_h3_met']} dispV={out[m]['250']['disp_bound_violations']}]"
        print(f"  {m:15s}: {row}{extra}")
    return out


def _run_adversarial_boundary_audit(n_trials: int = 1000, v_max: float = 0.75, a_eff: float = 0.72, a_max: float = 0.85):
    """
    1,000-trial adversarial tight-boundary audit specifically targeting zero-delay acceleration
    and exact H3-equality edge cases across all tau in {0, 50, 100, 150, 200, 250} ms.
    """
    DT = 0.05
    R_ROBOT = 0.21
    R_SAFE = 0.22
    EPS_TRAP = 0.125 * a_eff * (DT ** 2)
    rng = np.random.default_rng(9910)
    taus = [0, 50, 100, 150, 200, 250]

    total_pre_steps = 0
    disp_viols = 0
    inv_viols = 0
    rsafe_viols = 0
    min_inv_margin_mm = 1e9
    min_clr_mm = 1e9

    for ti in range(n_trials):
        tau_ms = 0 if ti < 400 else taus[ti % len(taus)]  # Heavy 400-trial stress on 0 ms accelerating boundary!
        tau_true = tau_ms / 1000.0
        tau_hat = tau_true  # Tightest possible H1 equality: tau_hat == tau_true!
        tau_eff = tau_hat + DT
        delay_steps = int(round(tau_true / DT))
        # Wide initial speed range [0.15, 0.75] so 0 ms trials actively accelerate toward v_max right near boundary!
        v = float(rng.uniform(0.15, v_max))
        d_eq = _d_stop_invariant(v, R_SAFE, tau_hat, a_eff, EPS_TRAP)
        # First 200 trials start on the EXACT equality boundary d_0 = d_eq (0.000 mm slack!); rest add U[0, 40 mm]
        slack = 0.0 if ti < 200 else float(rng.uniform(0.0, 0.04))
        d_edge = d_eq + slack
        q_cmd = deque([v] * delay_steps) if delay_steps > 0 else None
        braking_latched = False

        for _ in range(180):
            min_clr_mm = min(min_clr_mm, (d_edge - R_ROBOT) * 1000.0)
            if d_edge < R_SAFE - 1e-9:
                rsafe_viols += 1
                break
            if v < 1e-6:
                break
            was_pre = not braking_latched
            v_pipe = max([v] + (list(q_cmd) if q_cmd is not None else []))
            if not braking_latched:
                inv_margin = (d_edge - _d_stop_invariant(v_pipe, R_SAFE, tau_hat, a_eff, EPS_TRAP)) * 1000.0
                min_inv_margin_mm = min(min_inv_margin_mm, inv_margin)
                if inv_margin < -1e-6:
                    inv_viols += 1
                v_bar = _vcbf(d_edge, R_SAFE, tau_eff, a_eff, EPS_TRAP)
                if v_pipe > v_bar + 1e-12:
                    braking_latched = True
                    v_cmd = 0.0
                else:
                    v_cmd = min(v_max, v_bar)
                v_hat = max(v_pipe, v_cmd)
            else:
                v_cmd = 0.0
                v_hat = v_pipe

            if q_cmd is None:
                v_del = v_cmd
            else:
                q_cmd.append(v_cmd)
                v_del = q_cmd.popleft()
            v_prev = v
            v_new = max(0.0, v_prev + float(np.clip(v_del - v_prev, -a_max * DT, a_max * DT)))
            dx = 0.5 * (v_prev + v_new) * DT
            if was_pre and (not braking_latched):
                total_pre_steps += 1
                if dx > v_hat * DT + 1e-12:
                    disp_viols += 1
            d_edge -= dx
            v = v_new

    res = {
        "trials": n_trials,
        "zero_ms_accelerating_trials": 400,
        "exact_h3_equality_trials": 200,
        "pre_trigger_steps_checked": int(total_pre_steps),
        "single_step_disp_bound_violations": int(disp_viols),
        "inductive_I_violations": int(inv_viols),
        "rsafe_violations": int(rsafe_viols),
        "min_inductive_margin_mm": round(float(min_inv_margin_mm), 4),
        "worst_robot_surface_clearance_mm": round(float(min_clr_mm), 3),
        "eps_trap_mm": round(EPS_TRAP * 1000.0, 4),
    }
    print(f"\n[EXP-6D Adversarial Boundary Audit ({n_trials} trials)]: {res}")
    return res


def run_exp6d_highspeed_cbf():
    in_assump = _run_exp6d_regime("in_assumption", v_max=0.75, a_eff=0.72, a_max=0.85)
    out_stress = _run_exp6d_regime("out_of_assumption_stress", v_max=0.75, a_eff=0.72, a_max=0.85)
    adv_audit = _run_adversarial_boundary_audit(n_trials=1000, v_max=0.75, a_eff=0.72, a_max=0.85)

    # Deceleration sensitivity sweep bridging deployed LuckFollowPath controller decel parameter (0.35 m/s^2 @ 0.40 m/s) to sim 0.72 m/s^2 (v=0.75 m/s)
    aeff_sweep = {}
    configs = [
        ("ctrl_0.35_at_0.40mps", 0.40, 0.35, 0.42),
        ("smoother_0.50_at_0.75mps", 0.75, 0.50, 0.60),
        ("sim_0.72_at_0.75mps", 0.75, 0.72, 0.85),
    ]
    for label, vmax, aeff, amax in configs:
        sub = _run_exp6d_regime("in_assumption", v_max=vmax, a_eff=aeff, a_max=amax,
                                methods=["RPP-Tuned", "Ours-TOPP-CBF"], taus=[0, 150, 250])
        eps_t = 0.125 * aeff * (0.05 ** 2)
        d_req_250 = round(0.22 + vmax * (0.25 * 1.04 + 0.05) + (vmax ** 2) / (2.0 * aeff) + eps_t, 3)
        aeff_sweep[label] = {
            "v_max_mps": vmax, "a_eff_ms2": aeff, "a_max_ms2": amax,
            "d_sense_stat_250ms_m": d_req_250,
            "results": sub,
        }

    return {
        "unified_params": {"DT": 0.05, "R_ROBOT": 0.21, "R_OBS": 0.16, "R_SAFE": 0.22, "V_MAX": 0.75, "A_MAX": 0.85, "A_EFF": 0.72, "EPS_TRAP_MM": round(0.125 * 0.72 * (0.05 ** 2) * 1000.0, 4)},
        "in_assumption_H1_H3": in_assump,
        "out_of_assumption_stress": out_stress,
        "adversarial_boundary_1000": adv_audit,
        "aeff_sensitivity_sweep": aeff_sweep,
    }


def main():
    e6a = run_exp6a_e2e()
    e6b = run_exp6b_sensitivity()
    e6c = run_exp6c_relocation()
    e6d = run_exp6d_highspeed_cbf()
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(json.dumps({
        "exp6a_e2e": e6a,
        "exp6b_sensitivity": e6b,
        "exp6c_relocation": e6c,
        "exp6d_highspeed_cbf": e6d,
    }, indent=2), encoding="utf-8")
    print(f"\nSaved {OUT_JSON}")


if __name__ == "__main__":
    main()
